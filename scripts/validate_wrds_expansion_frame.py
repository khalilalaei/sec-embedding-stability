"""Verify metadata receipts and start the local ranked issuer feasibility ledger."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from datetime import date, timedelta
import json
from pathlib import Path
import re

from queue_wrds_expansion_frame import START, END, requests, supporting_requests
from queue_wrds_query import SESSION
from secstab.history_audit import audit_inventory


ROOT = Path(__file__).resolve().parents[1]
MARKET = ROOT / 'data/market'
CODES = dict(securitytype='EQTY', securitysubtype='COM', sharetype='NS', issuertype='CORP')
LOW, HIGH = date.fromisoformat(START), date.fromisoformat(END)
NULL = {'', '\\N', None}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verified_query(session, entries, name, sql=None, sources=None):
    item = entries[name]
    source = session / (name + '.csv')
    query = session / (name + '.sql')
    require(item['status'] == 'complete' and source.stat().st_size == item['bytes']
            and SESSION.digest(source) == item['sha256'] and SESSION.digest(query) == item['sql_sha256'],
            f'Query incomplete or changed: {name}')
    if sql is not None:
        require(query.read_text(encoding='utf-8').strip() == sql.strip()
                and item['request']['source_tables'] == sources
                and item['request']['catalog_sha256'] == entries['catalog_tables']['sha256'],
                f'Unexpected SQL or source catalog: {name}')
    with source.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def identifier(value):
    require(re.fullmatch(r'[1-9][0-9]*', value or ''), 'Invalid permanent security identifier')
    return int(value)


def cik(value):
    s = str(value).strip()
    return s.zfill(10) if re.fullmatch(r'[0-9]{1,10}', s) and int(s) else None


def interval(row, start, end):
    lo = date.fromisoformat(row[start])
    raw_end = row[end]
    hi = date.max if raw_end in NULL or raw_end == 'infinity' else date.fromisoformat(raw_end)
    require(lo <= hi and lo <= HIGH and hi >= LOW, 'Reversed or out-of-window source interval')
    return max(LOW, lo), min(HIGH, hi)


def compact(intervals):
    """Union inclusive intervals without double counting overlapping records."""
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1] + timedelta(days=1):
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def month_counts(items, formations):
    change = [0]*(len(formations)+1)
    for spans in items.values():
        for lo, hi in compact(spans):
            change[bisect_left(formations, lo)] += 1
            change[bisect_right(formations, hi)] -= 1
    count = 0
    counts = []
    for diff in change[:-1]:
        count += diff
        counts.append(count)
    return counts


def by_security(frame):
    history = defaultdict(list)
    for row in frame:
        require(all(row[k] == value for k, value in CODES.items()), 'Ineligible row in security frame')
        key = identifier(row['permno'])
        lo, hi = interval(row, 'secinfostartdt', 'secinfoenddt')
        history[key].append((lo, hi, row['cusip'].strip().upper()))
    require(history, 'Empty historical frame')
    return history


def collision_keys(records, key, identity):
    """Mark keys with overlapping intervals for different proposed identities."""
    groups = defaultdict(list)
    for lo, hi, permno, c in records:
        groups[permno if key == 'permno' else c].append((lo, hi, c if identity == 'cik' else permno))
    return {k for k, spans in groups.items() if any(
        low <= other_high and other_low <= high and value != other_value
        for i, (low, high, value) in enumerate(spans)
        for other_low, other_high, other_value in spans[:i])}


def classify(history, links, issues):
    issue_codes = defaultdict(set)
    for row in issues or []:
        raw = row['issue_cusip'].strip().upper()
        if row['issue_iid'] not in NULL and re.fullmatch(r'[0-9A-Z*@#]{8,9}', raw):
            issue_codes[row['gvkey'], row['liid']].add(raw[:8])
    seen = set()
    best_spans = defaultdict(list)
    ciks_by_permno = defaultdict(set)
    issuer_rows, reason_rows, usable = defaultdict(Counter), [], []
    for row in links:
        p = identifier(row['frame_permno'])
        require(p in history, 'Link refers outside the security frame')
        seen.add(p)
        c = cik(row['candidate_cik'])
        overlaps = []
        corroborated = False
        if row['gvkey'] in NULL:
            reason = 'no_ccm_link'
        else:
            require(identifier(row['lpermno']) == p, 'Wrong PERMNO on CCM link')
            lo, hi = interval(row, 'linkdt', 'linkenddt')
            overlaps = [(max(start, lo), min(end, hi), code) for start, end, code in history[p]
                        if start <= hi and end >= lo]
            if row['linkprim'] not in {'P', 'C'} or row['linktype'] not in {'LC', 'LU'}:
                reason = 'not_primary_lc_lu'
            elif not c:
                reason = 'missing_or_invalid_cik'
            elif not overlaps:
                reason = 'no_overlap_with_eligible_history'
            elif issues is None:
                reason = 'issue_evidence_not_retrieved'
            else:
                codes = issue_codes[row['gvkey'], row['liid']]
                matched = [(a, b) for a, b, code in overlaps if code[:8] in codes]
                corroborated = bool(matched)
                if not codes:
                    reason = 'missing_compustat_issue_cusip'
                elif not matched:
                    reason = 'cusip_disagreement'
                elif len(matched) != len(overlaps):
                    reason = 'partial_dated_cusip_agreement'
                else:
                    reason = 'issue_corroborated_sec_identity_pending'
            if c and overlaps and row['linkprim'] in {'P', 'C'} and row['linktype'] in {'LC', 'LU'}:
                best_spans[c].extend((a, b) for a, b, _ in overlaps)
                ciks_by_permno[p].add(c)
                usable.extend((a, b, p, c) for a, b, _ in overlaps)
        if c:
            issuer_rows[c][reason] += 1
        reason_rows.append(dict(permno=p, cik=c, candidate_name=row.get('candidate_name'), gvkey=row['gvkey'], iid=row['liid'],
                                link_start=row['linkdt'], link_end=row['linkenddt'], linkprim=row['linkprim'],
                                linktype=row['linktype'], eligible_overlap_intervals=';'.join(f'{a}/{b}' for a,b,_ in overlaps),
                                any_issue_cusip_agreement=corroborated, reason=reason))
    require(seen == history.keys(), 'Left join failed to account for eligible securities')
    return (best_spans, issuer_rows, reason_rows, ciks_by_permno,
            collision_keys(usable, 'permno', 'cik'), collision_keys(usable, 'cik', 'permno'))


def read_formations(path):
    with path.open(encoding='utf-8-sig') as stream:
        require(next(stream).partition(',')[0] == 'dlycaldt', 'Expected date-only first field of saved calendar')
        sessions = [date.fromisoformat(line.partition(',')[0]) for line in stream]
    require(sessions == sorted(set(sessions)), 'Unordered or duplicated saved calendar')
    formation = {(d.year, d.month): d for d in sessions if LOW <= d <= HIGH}
    require(len(formation) == 92, 'Unexpected month-end count for 2016–August 2023')
    return list(formation.values())


def write_csv(path, rows):
    require(rows, f'Empty required output: {path.name}')
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def validate(session, output):
    session, output = session.resolve(), output.resolve()
    require(session.is_relative_to(MARKET) and output.is_relative_to(MARKET) and not output.exists(),
            'Use a completed local WRDS session and a new ignored output directory')
    manifest = read(session / 'manifest.json')
    entries = {r['name']: r for r in manifest['queries']}
    require(len(entries) == len(manifest['queries']) and manifest['licensed_data'], 'Invalid WRDS retrieval manifest')
    for name in ('catalog_tables', 'catalog_columns'):
        verified_query(session, entries, name)
    frame, links = (verified_query(session, entries, name, sql, tables) for name, sql, tables in requests())
    support = []
    for name, sql, tables in supporting_requests():
        support.append(verified_query(session, entries, name, sql, tables)
                       if entries.get(name, {}).get('status') == 'complete' else None)
    issues, definitions = support
    if definitions is not None:
        require({(r['itemname'], r['flagvalue']) for r in definitions} == set(CODES.items()),
                'CIZ dictionary did not cover the selected codes')
        require(all(r['flagdesc'] not in NULL or r['flagdef'] not in NULL for r in definitions),
                'Incomplete CIZ flag descriptions')
    history = by_security(frame)
    (spans, issuers, reasons, ciks_by_security, competing_issuers, competing_issues) = classify(history, links, issues)
    for row in reasons:
        row.update(competing_candidate_issuers=row['permno'] in competing_issuers,
                   competing_primary_issues=row['cik'] in competing_issues)
    conflicting_ciks = {r['cik'] for r in reasons if r['permno'] in competing_issuers and r['cik']}
    inventory = ROOT / 'data/history/inventory_v1'
    _, filings = audit_inventory(inventory)
    filings_by_cik = defaultdict(list)
    for row in filings:
        if row['form'] == '10-K' and row['primary_document'] and '2015-01-01' <= row['filing_date'] <= END:
            filings_by_cik[cik(row['cik'])].append(row['filing_date'])
    ranked = []
    for rank, c in enumerate(sorted(issuers, key=int), start=1):
        dated = spans.get(c, [])
        evidence = issuers[c]
        cached = sorted(filings_by_cik[c])
        status = ('xom_successor_policy_unresolved' if c in {'0000034088', '0002115436'} else
                  'no_dated_primary_cik_path' if not dated else
                  'competing_candidate_issuers_review' if c in conflicting_ciks else
                  'competing_primary_issues_review' if c in competing_issues else
                  'sec_identity_and_filing_scope_review' if cached else 'sec_identity_and_inventory_pending')
        ranked.append(dict(rank=rank, cik=c, earliest_primary_overlap=min((a for a, _ in dated), default=None),
                           latest_primary_overlap=max((b for _, b in dated), default=None),
                           cached_original_10ks_2015_to_formation_end=len(cached),
                           first_cached_filing=cached[0] if cached else None,
                           last_cached_filing=cached[-1] if cached else None, status=status,
                           link_status_counts=json.dumps(evidence, sort_keys=True)))
    dates = read_formations(MARKET / 'wrds_2026-11-19_v2/130_080_market.csv')
    daily_spans = {p: [(lo, hi) for lo, hi, _ in entries] for p, entries in history.items()}
    securities = month_counts(daily_spans, dates)
    candidates = month_counts(spans, dates)
    per_date = [dict(formation=d, eligible_securities=n, candidate_primary_ciks=m)
                for d, n, m in zip(dates, securities, candidates)]
    link_counts = Counter(r['reason'] for r in reasons)
    receipt = dict(status='metadata_ranked_initial_ledger', scope='no financial values, final issuer links or cohort admission',
        formation_span=[START, END], codes=CODES, security_history_rows=len(frame),
        distinct_eligible_securities=len(history), open_ended_history_rows=sum(r['secinfoenddt'] in NULL or
            r['secinfoenddt'] == 'infinity' for r in frame),
        securities_with_eligible_interval_gaps=sum(len(compact(r))>1 for r in daily_spans.values()),
        securities_with_overlapping_history=sum(any(b[0] <= a[1] for a, b in zip(s, s[1:]))
            for s in (sorted(r) for r in daily_spans.values())),
        last_formation_eligible_securities=securities[-1],
        securities_exiting_frame_before_last_formation=sum(max(b for _, b in s)<dates[-1] for s in daily_spans.values()),
        monthly_eligible_security_range=[min(securities), max(securities)],
        monthly_dated_primary_candidate_cik_range=[min(candidates), max(candidates)],
        identity_join_rows=len(links), candidate_issuer_ciks=len(issuers),
        candidate_issuer_ciks_with_dated_primary_overlap=len(spans),
        candidate_securities_without_dated_primary_cik=len(history)-len(ciks_by_security),
        securities_with_overlapping_candidate_issuers=len(competing_issuers),
        issuers_with_overlapping_candidate_primary_issues=len(competing_issues),
        unmatched_securities=link_counts['no_ccm_link'],
        link_status_counts=dict(link_counts),
        ranked_ciks_with_cached_original_10k=sum(bool(filings_by_cik[c]) for c in issuers),
        dated_primary_ciks_with_cached_original_10k=sum(bool(filings_by_cik[c]) for c in spans),
        ranked_status_counts=dict(Counter(r['status'] for r in ranked)),
        identity_approved=0, cohort_admitted=0, issue_support_checked=issues is not None,
        provider_code_definitions=definitions, retrieval_manifest_sha256=SESSION.digest(session/'manifest.json'),
        input_receipts={name: entries[name] for name in ('catalog_tables','catalog_columns',
            *(n for n, _, _ in requests()+supporting_requests())) if name in entries},
        cached_inventory_receipt_sha256=SESSION.digest(inventory/'manifest.json'),
        validator_sha256=SESSION.digest(Path(__file__)))
    output.mkdir(parents=True)
    write_csv(output/'formation_coverage.csv', per_date)
    write_csv(output/'identity_review_ledger.csv', reasons)
    write_csv(output/'ranked_issuer_feasibility.csv', ranked)
    receipt['output_sha256'] = {p.name: SESSION.digest(p) for p in sorted(output.glob('*.csv'))}
    SESSION.write_json(output/'receipt.json', receipt)
    print(json.dumps({k: v for k, v in receipt.items() if k not in {'input_receipts', 'provider_code_definitions'}},
                     indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    validate(args.session, args.output)


if __name__ == '__main__':
    main()
