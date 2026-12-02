"""Plan or execute the gated, exploratory 11-company matched CRSP return pilot."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
import hashlib
from importlib.metadata import version
import json
from pathlib import Path

import numpy as np
from secstab import corpus_qa, dataset_prepare, return_pilot, wrds_panel
from secstab.cli import now
from secstab.corpus_qa import read, require, sha
from secstab.dataset_prepare import acceptance_anchor, latest_conditional, mapping_coverage
from secstab.return_pilot import K, SPLITS, Slot, build_sections, evaluate, windows
from run_historical_embeddings import DIMENSIONS, MODELS, OUTPUT, QA, load_checkpoint, verified_inputs
import run_historical_embeddings


INDEX = Path('data/market/sampling_preparation_2026-11-22_v2')
MARKET = Path('data/market/wrds_2026-11-19_v2/130_080_market.csv')
VALIDATION = Path('data/market/wrds_validation_2026-11-19_v2')
PANEL = VALIDATION / 'panel/resolved_panel.csv'
UNIVERSE = Path('configs/universe.json')
PROPOSAL = Path('docs/RETURN_EXPERIMENT_PROPOSAL.md')
ARMS = tuple(f'{key}_{budget}' for budget in (192, 320) for key in DIMENSIONS)
SCOPE = 'exploratory 11-company retrospective feasibility pilot'
DECISIONS = {
    'availability': 'acceptance_et_next_xnys_date_close',
    'dated_identity': 'accept_saved_integration_mapping_for_this_pilot',
    'design': 'approve_frozen_six_neural_arm_feasibility_design',
    'inspection': 'authorize_exploratory_reserved_use_without_untouched_holdout_claim',
    'outcome_access': 'authorize_first_real_crsp_run',
}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def checkpoint_metadata(rows, qa_digest):
    """Read NPZ records lazily. Vector entries stay unopened in metadata mode."""
    specs = read(MODELS)['models']
    metadata, manifests, shared = {}, {}, {}
    for arm in ARMS:
        key, budget = arm.split('_')
        folder = OUTPUT / arm
        path = folder / 'manifest.json'
        manifest = read(path)
        require(manifest['qa_receipt_sha256'] == qa_digest and manifest['specs'] == specs
                and (manifest['model'], manifest['budget']) == (key, int(budget)), f'Embedding contract differs for {arm}')
        manifests[arm] = sha(path)
        metadata[arm] = {}
        for row in rows:
            accession = row['accession']
            with np.load(folder / f'{accession}.npz', allow_pickle=False) as payload:
                record = json.loads(str(payload['record'].item()))
            expected = dict(contract=manifests[arm], accession=accession, ticker=row['ticker'],
                            candidate_sha256=row['candidate_sha256'])
            require(all(record.get(k) == v for k, v in expected.items()) and record['chunks'] > 0,
                    f'Checkpoint metadata changed for {arm}/{accession}')
            chunk = record['chunk_plan_sha256']
            require(shared.setdefault((budget, accession), chunk) == chunk, f'Different source spans for {accession}')
            metadata[arm][accession] = record
    return metadata, manifests


def read_sessions():
    with MARKET.open(encoding='utf-8-sig', newline='') as stream:
        # The saved COPY contract puts the ISO date first. Leave all market values unparsed.
        require(next(stream).partition(',')[0] == 'dlycaldt', 'Expected first-column calendar date')
        sessions = [line.partition(',')[0] for line in stream]
    require(all(date.fromisoformat(d).isoformat() == d for d in sessions), 'Noncanonical session date')
    require(sessions[-1] == '2026-09-30' and len(sessions) == 3205, 'Unexpected saved market calendar')
    return sessions


def prepare_plan(formations, rows, tickers, mapping, coverage, assignments, verify_conditional):
    by_ticker = defaultdict(list)
    for row in rows:
        by_ticker[row['ticker']].append(row)
    available = {(r['ticker'], r['formation_close_date']): r for r in assignments}
    require(len(available) == len(assignments), 'Duplicate conditional assignment')
    intervals = defaultdict(list)
    for row in mapping:
        intervals[row['ticker']].append(':'.join(map(str, (row['permno'], row['valid_from'], row['valid_to']))))
    plan, exclusions, potential = [], [], defaultdict(list)
    for formation, window in formations.items():
        slots = []
        date_possible = []
        for ticker in tickers:
            candidate = latest_conditional(by_ticker[ticker], formation)
            old = available[ticker, formation]
            if verify_conditional:
                require(old['next_session'] == window.label[0] and
                        (old['accession'], old['candidate_sha256'], old['proposed_eligibility_close']) ==
                        tuple(candidate[k] if candidate else None
                              for k in ('accession', 'candidate_sha256', 'proposed_eligibility_close')),
                        f'Conditional selection differs for {ticker}/{formation}')
            if candidate is None:
                exclusions.append((formation, ticker, 'no_time_eligible_filing'))
                continue
            spans = ';'.join(intervals[ticker])
            past_mapped, permno = mapping_coverage(spans, window.past)
            both_mapped, both = mapping_coverage(spans, window.past + window.label)
            require(not both_mapped or (past_mapped and both == permno), 'Inconsistent mapping coverage')
            if verify_conditional:
                require((both_mapped, both) == (old['mapping_covers_required_sessions'], old['conditional_permno']),
                        f'Conditional mapping differs for {ticker}/{formation}')
            if not past_mapped:
                exclusions.append((formation, ticker, 'incomplete_trailing_mapping'))
                continue
            slots.append(Slot(ticker, int(permno), candidate['accession'], both_mapped))
            earlier, later = window.past[0], window.label[-1]
            if both_mapped and coverage[ticker]['first_date'] <= earlier and later <= coverage[ticker]['last_date']:
                date_possible.append(ticker)
        require(len({s.permno for s in slots}) == len(slots), f'Duplicate dated PERMNO at {formation}')
        plan.append((window, slots))
        if len(date_possible) > K:
            potential[window.split].append((formation, date_possible))
    return plan, exclusions, potential


def prepare(qualified_qa=None):
    candidates, qa_digest = verified_inputs()
    index = read(INDEX / 'receipt.json')
    require(index['audit_receipt_sha256'] == qa_digest, 'Conditional index did not use this candidate ledger')
    for name, expected in index['output_hashes'].items():
        require(sha(INDEX / name) == expected, f'Changed conditional index {name}')
    assignments = read(INDEX / 'conditional_monthly_assignments.json')
    require(all(not r['financial_use_eligible'] and not r['availability_approved'] for r in assignments),
            'Expected unchanged conditional assignments')
    sessions = read_sessions()
    formations, purged = windows(sessions)
    by_accession = {r['accession']: r for r in read(INDEX / 'filing_index.json')}
    eligible = candidates
    qa_fingerprint = qa_digest
    if qualified_qa is not None:
        original_policy = read(Path(read(QA / 'receipt.json')['policy_path']))
        audit = read(qualified_qa / 'receipt.json')
        approved_policy = read(Path(audit['policy_path']))
        key = 'human_review_records'
        require({k: v for k, v in original_policy.items() if k != key}
                == {k: v for k, v in approved_policy.items() if k != key}
                and set(original_policy[key]) <= set(approved_policy[key]),
                'Require unchanged sampling policy and original review evidence')
        eligible = corpus_qa.load_qualified(Path.cwd(), qualified_qa)
        qa_fingerprint = sha(qualified_qa / 'receipt.json')
        require(eligible, 'No qualified text')
    original = {r['accession']: r for r in candidates}
    rows = []
    for r in eligible:
        accession = r['accession']
        require(accession in original, f'Requires new embedding scope for {accession}')
        indexed = by_accession[accession]
        fields = ('ticker', 'cik', 'candidate_sha256', 'source_map_sha256', 'source_sha256',
                  'acceptance_api', 'acceptance_clock_unzoned')
        require(all(r[k] == indexed[k] == original[accession][k] for k in fields),
                f'Requires refreshed timing or embeddings for {accession}')
        anchor = acceptance_anchor(r['acceptance_clock_unzoned'], r['acceptance_api'], sessions)
        require(anchor == indexed['proposed_eligibility_close'], f'Availability anchor differs for {accession}')
        rows.append(dict(r, proposed_eligibility_close=anchor))
    metadata, manifests = checkpoint_metadata(candidates, qa_digest)
    mapping_path = VALIDATION / 'reviewed_mapping.json'
    manifest_path = VALIDATION / 'panel/manifest.json'
    manifest = read(manifest_path)
    require(manifest['mapping_sha256'] == sha(mapping_path) and manifest['cohort_sha256'] == sha(UNIVERSE),
            'Saved panel mapping or cohort evidence changed')
    contract = manifest['contract']
    require(tuple(contract[k] for k in ('format', 'date_column', 'return_column', 'units', 'delisting_treatment')) ==
            ('CIZ', 'dlycaldt', 'dlyret', 'decimal', 'included_in_dlyret_no_addition'), 'Unexpected CRSP return contract')
    require(PANEL.is_file(), 'Saved CRSP panel is absent')
    require(manifest['calendar_gap_check']['missing'] == manifest['calendar_gap_check']['extra'] == 0,
            'Saved panel date coverage incomplete')
    mapping = wrds_panel.check_mapping(read(mapping_path), read(UNIVERSE)['companies'])
    coverage = {row['ticker']: row for row in manifest['coverage']}
    tickers = sorted({r['ticker'] for r in candidates})
    plan, exclusions, potential = prepare_plan(formations, rows, tickers, mapping, coverage, assignments,
                                               verify_conditional=qualified_qa is None)
    split_counts = {}
    for split in SPLITS:
        dates = potential[split]
        split_counts[split] = dict(firms=len({t for _, firms in dates for t in firms}), formation_dates=len(dates),
                                   rows=sum(len(firms) for _, firms in dates), purged_dates=purged.get(split, 0))
    freeze = dict(scope=SCOPE, arms=ARMS, splits=SPLITS, penalties=return_pilot.PENALTIES,
                  decisions=DECISIONS, qa_receipt=qa_fingerprint, embedding_qa_receipt=qa_digest,
                  calendar_dates=digest(sessions), availability_proposal=sha(Path('docs/ACCEPTANCE_AVAILABILITY_PROPOSAL.md')),
                  conditional_index=sha(INDEX / 'receipt.json'), panel_manifest=sha(manifest_path),
                  sealed_panel_expected_sha256=manifest['files']['resolved_panel.csv'],
                  model_lock=sha(MODELS), embeddings=manifests, checkpoint_records=digest(metadata),
                  proposal=sha(PROPOSAL),
                  code={Path(mod.__file__).stem: sha(mod.__file__) for mod in
                        (corpus_qa, dataset_prepare, return_pilot, wrds_panel, run_historical_embeddings)},
                  packages={name: version(name) for name in ('numpy', 'scipy', 'pandas')},
                  runner=sha(__file__))
    report = dict(scope=SCOPE, qualified_qa_checked=qualified_qa is not None, returns_opened=False,
                  current_financial_approval=False, split_counts=split_counts,
                  matched_row_counts_are_conditional=True, formation_exclusions=dict(Counter(r[2] for r in exclusions)),
                  contract_sha256=digest(freeze), freeze=freeze)
    return report, plan, metadata, exclusions


def authorize(approval, report):
    require(report['qualified_qa_checked'], 'Completed sampled QA required before outcome access')
    require(approval.get('scope') == SCOPE and approval.get('contract_sha256') == report['contract_sha256'],
            'Approval must match the frozen qualified design')
    require(approval.get('decisions') == DECISIONS, 'Explicit timing, identity, design and outcome approvals required')
    require(isinstance(approval.get('approved_by'), str) and approval['approved_by'].strip(),
            'Record approving authority')
    date.fromisoformat(approval['approved_on'])


def load_analysis_vectors(metadata):
    vectors = {}
    for arm, records in metadata.items():
        vectors[arm] = {}
        for accession, record in records.items():
            key = arm.split('_')[0]
            _, vector = load_checkpoint(OUTPUT / arm / f'{accession}.npz', record, DIMENSIONS[key])
            vectors[arm][accession] = vector[0]
    return vectors


def load_sealed_returns(path, expected_hash, plan):
    """Call only after the exact design is authorized and recorded."""
    require(sha(path) == expected_hash, 'Saved resolved panel checksum changed')
    needed = {(slot.permno, day) for window, slots in plan for slot in slots
              for day in window.past + (window.label if slot.dated_label_mapping else ())}
    returns = {}
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            key = (int(row['permno']), row['date'])
            if key not in needed:
                continue
            require(key not in returns, 'Duplicate saved CRSP security/date key')
            returns[key] = float(row['total_return']) if row['total_return'] else np.nan
    return returns


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def run(args):
    require(args.qualified_qa is not None and args.qualified_qa.resolve().is_relative_to(Path('data/history').resolve()),
            'Use a completed versioned QA audit under data/history')
    require(args.approval.resolve().is_relative_to(Path('data/market').resolve()), 'Keep the approval under data/market')
    output = args.output.resolve()
    require(output.is_relative_to(Path('data/market').resolve()) and output != Path('data/market').resolve()
            and not output.exists(), 'Choose a new ignored outcome output under data/market')
    report, plan, metadata, excluded = prepare(args.qualified_qa)
    approval = read(args.approval)
    authorize(approval, report)
    vectors = load_analysis_vectors(metadata)
    output.mkdir(parents=True)
    write_json(output / 'freeze.json', dict(report, authorized_at=now(), current_financial_approval=True, approval=approval,
                                           approval_sha256=sha(args.approval)))
    returns = load_sealed_returns(PANEL, report['freeze']['sealed_panel_expected_sha256'], plan)
    sections, failures = build_sections(plan, returns, vectors)
    write_json(output / 'exclusions.json', excluded + failures)
    peer_rows = []
    last = {}
    for section in sections:
        for i, slot in enumerate(section.slots):
            for arm, indices in section.peers.items():
                peers = indices[i].tolist()
                key = (arm, slot.permno)
                prior = last.get(key)
                changes = None if prior is None else K-len(set(prior[1]) & set(peers))
                last[key] = (section.window.formation, peers)
                peer_rows.append(dict(formation=section.window.formation, ticker=slot.ticker, permno=slot.permno,
                    accession=slot.accession, arm=arm, peers=peers, changed_memberships=changes,
                    prior_matched_formation=prior[0] if prior else None,
                    mean_peer_21_return=float(section.design[arm][i, -2]),
                    mean_peer_252_variance=float(section.design[arm][i, -1])))
    write_json(output / 'peer_features.json', peer_rows)
    results = evaluate(sections)
    splits = {}
    for split in SPLITS:
        group = [s for s in sections if s.window.split == split]
        splits[split] = dict(firms=len({row.ticker for s in group for row in s.slots}), formation_dates=len(group),
                             rows=sum(len(s.slots) for s in group))
    write_json(output / 'results.json', dict(scope=SCOPE, matched_splits=splits, **results))
    print(f'Wrote gated exploratory results to {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    metadata = modes.add_parser('metadata')
    metadata.add_argument('--qualified-qa', type=Path)
    real = modes.add_parser('run')
    real.add_argument('--qualified-qa', type=Path, required=True)
    real.add_argument('--approval', type=Path, required=True)
    real.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.mode == 'metadata':
        report, _, _, _ = prepare(args.qualified_qa)
        print(json.dumps(report, indent=2))
    else:
        run(args)


if __name__ == '__main__':
    main()
