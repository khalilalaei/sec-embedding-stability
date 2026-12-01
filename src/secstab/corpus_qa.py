"""Offline sampled-QA audit and gated text manifest. Never financial admission.

All original artifacts are read-only. Automated reconstruction uses the existing
extractor and is a consistency check, not independent semantic validation.
"""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import time
from zoneinfo import ZoneInfo

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from .extraction import artifact_reason, extract, heading_at, visible_document
from .history_corpus import checked_sources


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def minimum_batch(rows, covered):
    """Exact minimum set cover with mandatory targeted rows; stable tie breaks."""
    required = set().union(*(set(r['strata']) for r in rows)) if rows else set()
    missing = required - set(covered)
    forced = [r for r in rows if r.get('targeted_pending')]
    forced_ids = {r['accession'] for r in forced}
    remaining = missing - set().union(*(set(r['strata']) for r in forced)) if forced else missing
    candidates = sorted((r for r in rows if r['accession'] not in forced_ids and set(r['strata']) & remaining), key=lambda r: r['accession'])
    selected = list(forced)
    if remaining:
        labels = sorted(remaining)
        a = np.array([[int(label in r['strata']) for r in candidates] for label in labels], dtype=float)
        require(len(candidates) > 0 and np.all(a.sum(axis=1) > 0), 'Uncoverable sample strata')
        constraints = [LinearConstraint(a, 1, np.inf)]
        result = milp(np.ones(len(candidates)), integrality=np.ones(len(candidates)), bounds=Bounds(0, 1), constraints=constraints, options={'mip_rel_gap': 0})
        require(result.success, 'Minimum sample optimization failed')
        count = int(round(result.fun))
        # Retain exact cardinality, then lexicographically prefer earlier accessions.
        constraints.append(LinearConstraint(np.ones((1, len(candidates))), count, count))
        if all('cik' in r for r in rows):
            # Among minimum batches, avoid concentrating many sample years in one
            # issuer merely because its accession sorts first.
            issuers = sorted({r['cik'] for r in rows})
            base = Counter(r['cik'] for r in rows if r.get('human_reviews'))
            base.update(r['cik'] for r in forced)
            issuer_a = np.array([[int(r['cik'] == issuer) for r in candidates] for issuer in issuers], dtype=float)
            extended = [LinearConstraint(np.pad(c.A, ((0, 0), (0, 1))), c.lb, c.ub) for c in constraints]
            extended.append(LinearConstraint(np.column_stack((issuer_a, -np.ones(len(issuers)))), -np.inf, [-base[i] for i in issuers]))
            balanced = milp(np.r_[np.zeros(len(candidates)), 1], integrality=np.ones(len(candidates)+1), bounds=Bounds(np.zeros(len(candidates)+1), np.r_[np.ones(len(candidates)), len(rows)+count]), constraints=extended, options={'mip_rel_gap': 0})
            require(balanced.success, 'Sample issuer-balancing optimization failed')
            load = int(round(balanced.fun))
            constraints.append(LinearConstraint(issuer_a, -np.inf, [load-base[i] for i in issuers]))
        lower = np.zeros(len(candidates)); upper = np.ones(len(candidates))
        for i in range(len(candidates)):
            trial = lower.copy(); trial[i] = 1
            fit = milp(np.zeros(len(candidates)), integrality=np.ones(len(candidates)), bounds=Bounds(trial, upper), constraints=constraints)
            if fit.success:
                lower[i] = 1
            else:
                upper[i] = 0
            if int(lower.sum()) == count:
                break
        selected += [r for i, r in enumerate(candidates) if lower[i] == 1]
    return sorted(selected, key=lambda r: (r['filing_date'], r['accession'])), sorted(missing)


def qa_decision(row, sample_complete, quarantined):
    reasons = list(row.get('errors', [])) + list(row.get('policy_exclusions', []))
    if set(row['method_classes']) & set(quarantined):
        reasons.append('method_class_quarantined')
    if row.get('targeted_pending'):
        reasons.append('targeted_review_pending')
    if not sample_complete:
        reasons.append('corpus_sample_criteria_pending')
    return dict(text_qa_included=not reasons, reasons=reasons,
                review_label='individually_reviewed_scoped' if row.get('human_reviews') else 'automated_only',
                financial_use_eligible=False, availability_status='pending_separate_decision')


def targeted_review_complete(reviews):
    return any(r['kind'] == 'boundary_cleanup' or r.get('targeted_boundary_cleanup_checked') is True for r in reviews)


def review_index(root, policy):
    result = {}; evidence = {}; reported_defects = set()
    for name in policy['human_review_records']:
        path = root / name; record = read(path); evidence[name] = sha(path)
        if record.get('evidence_packet_path'):
            packet = root / record['evidence_packet_path']
            require(sha(packet) == record['evidence_packet_sha256'], 'Reviewed packet bytes changed')
            evidence[record['evidence_packet_path']] = sha(packet)
        if record.get('decision') == 'defect_reported':
            require(bool(record.get('reviewer')) and bool(record.get('reviewed_on')) and bool(record.get('scope')), 'Defect provenance missing')
            reported_defects.update(record.get('affected_method_classes') or ['extractor:item1a-dom-v2'])
            continue
        entries = record.get('entries', [record])
        for entry in entries:
            accession = entry['accession']
            require(bool(record.get('reviewer')) and bool(record.get('reviewed_on')), 'Review provenance missing')
            if 'entries' in record:
                require(record['decision'] == 'no_issues_reported', 'Unresolved sample finding')
                require(record.get('sample_evidence_scope') == 'source_evidence_packet', 'Sample review scope must be explicitly recorded')
                scope = record['scope']; kind = 'source_evidence_packet'
            else:
                require(record.get('section_boundary_decision') == 'approved' and record.get('cleanup_decision') == 'approved', 'Incomplete targeted review')
                scope = record['section_boundary_scope'] + ' ' + record['cleanup_scope']; kind = 'boundary_cleanup'
            result.setdefault(accession, []).append(dict(record_path=name, candidate_sha256=entry['candidate_sha256'], source_map_sha256=entry['source_map_sha256'], scope=scope, kind=kind, reviewer=record['reviewer'], reviewer_role=record['reviewer_role'], reviewed_on=record['reviewed_on'], character_conversion_checked=record.get('character_conversion_checked') is True, targeted_boundary_cleanup_checked=entry.get('targeted_boundary_cleanup_checked') is True))
    return result, evidence, reported_defects


def inspect_primary(raw, text, mapping):
    """Verify byte reconstruction, boundary, partition, cleanup and characters."""
    fresh_text, fresh = extract(raw)
    require(fresh_text == text, 'reconstruction_text_mismatch')
    for field in ('boundary', 'cleaning_counts', 'removed_lines', 'retained_lines', 'visible_document_sha256'):
        require(fresh[field] == mapping[field], 'reconstruction_map_mismatch:' + field)
    b = mapping['boundary']; start, end = b['start_line'], b['end_line']
    # Fresh extraction already parsed the complete source. Reuse its source-mapped
    # lines rather than parsing the same multi-MB document a second time.
    start_lines = [dict(text=x) for x in fresh['start_context']]
    next_lines = [dict(text=x) for x in fresh['following_context']]
    heading_end = heading_at(start_lines, 0, 'A')
    require(heading_end is not None and start + heading_end == b['heading_end_line'] and heading_at(next_lines, 0, 'B') is not None, 'boundary_heading_mismatch')
    indexes = [r['line_index'] for field in ('retained_lines', 'removed_lines') for r in mapping[field]]
    require(sorted(indexes) == list(range(start, end)), 'section_partition_mismatch')
    counts = Counter(line['text'] for field in ('retained_lines', 'removed_lines') for line in fresh[field])
    for row in mapping['removed_lines']:
        require(artifact_reason(row['text'], counts) == row['reason'], 'cleanup_rule_mismatch')
    for row in mapping['retained_lines']:
        require(text[row['output_start']:row['output_end']] == row['text'], 'retained_offset_mismatch')
        require(row['line_index'] <= b['heading_end_line'] or artifact_reason(row['text'], counts) is None, 'residual_known_artifact')
    require('\ufffd' not in text and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', text), 'invalid_character')
    require(len(text) >= 5000, 'short_primary_section')
    return fresh


def method_tags(mapping, raw):
    b = mapping['boundary']; start = mapping['start_heading']
    layout = 'split' if b['heading_end_line'] > b['start_line'] else ('colon' if re.search(r'1\s*A\s*:', start, re.I) else 'combined')
    numeric = any(128 <= int(m.group(1)[1:], 16) <= 159 if m.group(1).lower().startswith(b'x') else 128 <= int(m.group(1)) <= 159 for m in re.finditer(rb'&#(x[0-9a-f]+|[0-9]+);', raw, re.I))
    tags = ['extractor:' + mapping['extractor_version'], 'heading:' + layout, 'character:' + ('html5_c1_numeric' if numeric else 'no_c1_numeric')]
    tags += ['cleanup:' + reason for reason in sorted(mapping['cleaning_counts'])]
    if not mapping['cleaning_counts']:
        tags.append('cleanup:none')
    return tags


def audit(root, output, policy_path):
    root = Path(root).resolve(); output = Path(output).resolve(); policy_path = Path(policy_path).resolve()
    require(not output.exists(), 'Preserve prior audit; choose new output version')
    require(output.is_relative_to(root / 'data/history'), 'Audit output must be under ignored data/history')
    started = time.perf_counter(); policy = read(policy_path)
    proof, inventory, header_hash = checked_sources(root / 'data/history/inventory_v1', root / 'data/history/headers_v1')
    inventory = {x['document_id']: x for x in inventory}
    v1 = read(root / 'data/history/corpus_v1/manifest.json'); v2 = read(root / 'data/history/corpus_v2/manifest.json'); v3 = read(root / 'data/history/corpus_v3/manifest.json')
    require(sha(root / 'data/history/corpus_v2/manifest.json') == v3['v2_manifest_sha256'], 'v2 lineage mismatch')
    require(sha(root / 'data/history/corpus_v3/candidate_catalog.json') == v3['catalog_sha256'], 'catalog lineage mismatch')
    require(sha(root / 'data/history/jnj_exhibits_v1/manifest.json') == v3['exhibit_manifest_sha256'], 'exhibit lineage mismatch')
    catalog = read(root / 'data/history/corpus_v3/candidate_catalog.json')
    require(len(catalog) == len(inventory) and len({x['key'] for x in catalog}) == len(catalog), 'Catalog coverage differs')
    headers = {x['document_id']: x for x in read(root / 'data/history/headers_v1/headers_inventory.json')}
    reviews, review_hashes, reported_defects = review_index(root, policy)
    rows = []; quarantined = set(policy['quarantined_method_classes']) | reported_defects; covered = set()
    for number, candidate in enumerate(catalog, 1):
        key = candidate['key']; accession = key.split('/')[1]; record = inventory[accession]
        source = v2['sources'][key]; raw_path = root / 'data/history/corpus_v2' / source['path']
        row = dict(accession=accession, key=key, ticker=record['ticker'], cik=record['cik'], filing_date=record['filing_date'], source_url=record['source_url'], source_path=str(raw_path.relative_to(root)), candidate_path=candidate['text_path'], candidate_sha256=candidate['text_sha256'], source_sha256=source['sha256'], errors=[], policy_exclusions=[], human_reviews=[], method_classes=[], strata=[])
        if record['ticker'] in policy['excluded_tickers']:
            row['policy_exclusions'].append('XOM_mapping_unresolved')
        exceptional = accession in policy['excluded_accessions']
        if exceptional:
            row['policy_exclusions'].append('JNJ_exhibit_scope_unresolved')
        try:
            require(sha(raw_path) == source['sha256'] == v1['sources'][key]['sha256'], 'source_hash_mismatch')
            require(source['source_url'] == record['source_url'], 'source_identity_url_mismatch')
            require(key == record['cik'] + '/' + record['document_id'], 'candidate_identity_mismatch')
            require(candidate['ticker'] == record['ticker'], 'ticker_mismatch')
            require(sha(root / candidate['text_path']) == candidate['text_sha256'], 'candidate_hash_mismatch')
            text = (root / candidate['text_path']).read_text(encoding='utf-8')
            if exceptional:
                ex, = [x for x in v3['exhibits'] if x['key'] == key]
                map_path = root / ex['source_map_path']; mapping = read(map_path)
                require(sha(map_path) == ex['source_map_sha256'] and sha(root / ex['source']['path']) == ex['source']['sha256'], 'exhibit_hash_mismatch')
                _, primary_lines, _, _ = visible_document(raw_path.read_bytes())
                _, exhibit_lines, _, _ = visible_document((root / ex['source']['path']).read_bytes())
                pb, eb = mapping['primary_boundary'], mapping['exhibit_boundary']
                expected = primary_lines[pb['start_line']:pb['end_line']] + exhibit_lines[eb['start_line']:eb['end_line']]
                require(text == '\n\n'.join(x['text'] for x in expected) + '\n', 'exhibit_boundary_reconstruction_mismatch')
                require(heading_at(primary_lines, pb['start_line'], 'A') is not None and heading_at(primary_lines, pb['end_line'], 'B') is not None, 'exhibit_referral_boundary_mismatch')
                require(eb['end_line'] == len(exhibit_lines) and exhibit_lines[eb['start_line']]['text'] == 'EXHIBIT 99', 'exhibit_eof_boundary_mismatch')
                row['method_classes'] = ['exception:full_exhibit_overlay']
            else:
                outcome = v2['outcomes'][key]; map_path = root / 'data/history/corpus_v2' / outcome['source_map']['path']; mapping = read(map_path)
                require(sha(map_path) == outcome['source_map']['sha256'], 'map_hash_mismatch')
                inspect_primary(raw_path.read_bytes(), text, mapping)
                row['method_classes'] = method_tags(mapping, raw_path.read_bytes())
            require('\ufffd' not in text and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', text), 'invalid_character')
            for line in mapping['retained_lines']:
                require(text[line['output_start']:line['output_end']] == line['text'], 'retained_offset_mismatch')
            row.update(source_map_path=str(map_path.relative_to(root)), source_map_sha256=sha(map_path), words=len(text.split()), automated_checks='passed')
            for review in reviews.get(accession, []):
                require(review['candidate_sha256'] == candidate['text_sha256'] and review['source_map_sha256'] == sha(map_path), 'review_hash_mismatch')
                row['human_reviews'].append(review)
            row['strata'] = ['issuer:' + record['cik'], 'year:' + record['filing_date'][:4]] + row['method_classes']
            row['sample_credit'] = list(row['strata']) if row['human_reviews'] else []
            # Prior records did not explicitly inspect character-conversion fidelity.
            if not any(r['character_conversion_checked'] for r in row['human_reviews']):
                row['sample_credit'] = [x for x in row['sample_credit'] if x != 'character:html5_c1_numeric']
            if not row['policy_exclusions']:
                covered.update(row['sample_credit'])
        except (ValueError, OSError, KeyError, StopIteration) as error:
            row['errors'].append(str(error)); row['automated_checks'] = 'failed'
            # Conservative class quarantine: any reconstruction/cleanup/character failure
            # quarantines its primary extractor class, not only the observed document.
            if not exceptional:
                quarantined.add('extractor:item1a-dom-v2')
        row['targeted_pending'] = accession in policy['targeted_accessions'] and not targeted_review_complete(row['human_reviews'])
        h = headers[accession]
        instant = datetime.fromisoformat(h['accepted_at_api'].replace('Z', '+00:00'))
        row['acceptance_api'] = h['accepted_at_api']; row['acceptance_clock_unzoned'] = h['acceptance_clock_unzoned']
        row['conditional_ET_clock_agrees'] = instant.astimezone(ZoneInfo('America/New_York')).strftime('%Y%m%d%H%M%S') == h['acceptance_clock_unzoned']
        rows.append(row)
        if number % 10 == 0:
            print(f'Checked {number}/{len(catalog)} sources/candidates', flush=True)
    eligible = [r for r in rows if not r['policy_exclusions'] and not r['errors']]
    batch, missing = minimum_batch(eligible, covered)
    sample_complete = not missing and not any(r['targeted_pending'] for r in eligible) and not quarantined
    for row in rows:
        row.update(qa_decision(row, sample_complete, quarantined))
    summary = dict(policy_id=policy['policy_id'], candidates=len(rows), automated_pass=sum(not r['errors'] for r in rows), policy_excluded=sum(bool(r['policy_exclusions']) for r in rows), automated_failed=sum(bool(r['errors']) for r in rows), in_scope=len(eligible), scoped_human_reviewed=sum(bool(r['human_reviews']) for r in eligible), automated_only=sum(not r['human_reviews'] for r in eligible), text_qa_included=sum(r['text_qa_included'] for r in rows), sample_complete=sample_complete, sample_missing_strata=missing, minimum_additional_reviews=len(batch), quarantined_method_classes=sorted(quarantined), financial_admitted=0, runtime_seconds=time.perf_counter()-started)
    output.mkdir(parents=True)
    evidence_files = dict(review_hashes)
    for name in ('data/history/corpus_v1/manifest.json', 'data/history/corpus_v2/manifest.json', 'data/history/corpus_v3/manifest.json', 'data/history/corpus_v3/candidate_catalog.json'):
        evidence_files[name] = sha(root / name)
    def save(name, obj):
        (output / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    save('candidate_ledger.json', rows)
    save('minimum_review_batch.json', dict(selection='Exact minimum set cover conditional on policy/scopes; then minimize maximum issuer review count including existing reviews, then accession tie break. Cardinality proven by MILP.', missing_strata=missing, entries=[dict(accession=r['accession'], ticker=r['ticker'], filing_date=r['filing_date'], source_url=r['source_url'], candidate_path=r['candidate_path'], candidate_sha256=r['candidate_sha256'], source_map_path=r['source_map_path'], source_map_sha256=r['source_map_sha256'], strata=r['strata'], fills=sorted(set(r['strata']) & set(missing)), targeted_pending=r['targeted_pending'], decision='pending', required_review_scope=policy['required_review_scope_for_new_sample']) for r in batch]))
    save('text_qa_corpus.json', [r for r in rows if r['text_qa_included']])
    save('offline_preparation.json', dict(scope='QA-labeled input index only; no prices, features, losses or financial admission', candidates=rows))
    output_hashes = {name: sha(output / name) for name in ('candidate_ledger.json', 'minimum_review_batch.json', 'text_qa_corpus.json', 'offline_preparation.json')}
    save('receipt.json', dict(summary=summary, policy_path=str(policy_path.relative_to(root)), policy_sha256=sha(policy_path), evidence_files=evidence_files, inventory_proof=proof, header_manifest_sha256=header_hash, code_sha256=sha(__file__), output_hashes=output_hashes, limitations='Same-parser reconstruction and documented pattern checks; not independent semantic verification. Sample coverage is a quality gate, not statistical proof of document correctness. Original manifests/admission states are unchanged.'))
    print(json.dumps(summary, indent=2), flush=True)
    return summary


def load_qualified(root, audit_directory):
    """Only read a completed qualified corpus; revalidate all gating evidence."""
    root = Path(root); directory = Path(audit_directory); receipt = read(directory / 'receipt.json')
    require(sha(root / receipt['policy_path']) == receipt['policy_sha256'], 'QA policy changed; rerun audit')
    require(sha(__file__) == receipt['code_sha256'], 'QA code changed; rerun audit')
    for name, expected in receipt['evidence_files'].items():
        require(sha(root / name) == expected, 'QA evidence changed; rerun audit')
    for name, expected in receipt['output_hashes'].items():
        require(sha(directory / name) == expected, 'QA output changed; rerun audit')
    require(receipt['summary']['sample_complete'], 'Corpus sample criteria incomplete')
    rows = read(directory / 'text_qa_corpus.json')
    require(len(rows) == receipt['summary']['text_qa_included'], 'QA corpus count changed')
    policy = read(root / receipt['policy_path'])
    for row in rows:
        require(row['text_qa_included'] and row['automated_checks'] == 'passed' and not row['policy_exclusions'] and not row['errors'], 'Unqualified corpus row')
        require(row['ticker'] not in policy['excluded_tickers'] and row['accession'] not in policy['excluded_accessions'], 'Policy-excluded corpus row')
        for path_key, hash_key in [('candidate_path','candidate_sha256'), ('source_map_path','source_map_sha256'), ('source_path','source_sha256')]:
            require(sha(root / row[path_key]) == row[hash_key], 'Qualified bytes changed')
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', default='.'); p.add_argument('--output', required=True)
    p.add_argument('--policy', default='configs/corpus_qa.sampling_v1.json')
    a = p.parse_args(); audit(a.root, a.output, a.policy)


if __name__ == '__main__':
    main()
