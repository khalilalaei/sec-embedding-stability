"""Review a contiguous ranked cohort batch using SEC and WRDS metadata only."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import os
from pathlib import Path
from types import SimpleNamespace

from queue_wrds_expansion_frame import requests, supporting_requests
from secstab.history_inventory import collect
from validate_wrds_expansion_frame import (
    END, MARKET, ROOT, SESSION, audit_inventory, interval, read, read_formations,
    require, verified_query, write_csv,
)


FRAME = MARKET / 'wrds_expansion_frame_v1'
RANKED = MARKET / 'wrds_expansion_validation_v1'
FIRST_SOURCE_DATE = '2014-01-01'
# Public issuer evidence. Dates identify the newly effective security-history segments.
ACTION_EVIDENCE = {
    '0000002186': {
        'names': {'relm wireless corp', 'b k technologies inc', 'b k technologies corp'},
        'boundaries': {'2018-06-05', '2019-03-29', '2023-04-24'},
        'sources': [
            'https://www.sec.gov/Archives/edgar/data/2186/000165495418006262/rwc_8k.htm',
            'https://www.sec.gov/Archives/edgar/data/2186/000165495419008911/bkti_10q.htm',
            'https://www.sec.gov/Archives/edgar/data/2186/000165495423003704/bkti_8k.htm',
        ],
        'decision': ('Name change, holding-company succession and reverse split explain the CUSIP changes. '
                     'Keep predecessor/successor filing provenance and do not infer availability across the reorganization.'),
    },
    '0000004281': {
        'names': {'arconic inc', 'howmet aerospace inc'},
        'boundaries': {'2020-04-01'},
        'sources': [
            'https://www.sec.gov/Archives/edgar/data/4281/000000428120000038/form10k4q19.htm',
            'https://www.howmet.com/investor-faq/',
        ],
        'decision': ('The continuing Arconic parent became Howmet at the spin-off. Do not join the spun-out issuer. '
                     'The CCM path starts in November 2016. Earlier Alcoa security history remains outside that path.'),
    },
    '0000006955': {
        'names': {'actuant corp', 'enerpac tool group corp'},
        'boundaries': {'2020-01-29'},
        'sources': ['https://www.sec.gov/Archives/edgar/data/6955/000000695520000008/epac130208-k.htm'],
        'decision': 'The same issuer changed the name and CUSIP of its Class A common stock.',
    },
    '0000009346': {
        'names': {'baldwin & lyons inc', 'protective insurance corp'},
        'boundaries': {'2018-08-01'},
        'sources': [
            'https://www.sec.gov/Archives/edgar/data/9346/000000934618000071/form8k.htm',
            'https://www.sec.gov/Archives/edgar/data/9346/000089706919000118/cmw57.htm',
        ],
        'decision': 'The Class B issue continued across the same-issuer name and symbol change.',
    },
    '0000018926': {
        'names': {'centurylink inc', 'lumen techologies inc'},
        'boundaries': {'2021-01-22'},
        'sources': ['https://www.sec.gov/Archives/edgar/data/18926/000119312521017712/d246960d8k.htm'],
        'decision': 'The issuer confirms the new legal name and CUSIP on the continuing common stock.',
    },
    '0000008504': {
        'sources': ['https://www.sec.gov/Archives/edgar/data/8504/000114420418017647/tv489371_8k.htm'],
        'decision': '2018 merger and split documented. A dated security identifier or issue cross-reference is still required.',
    },
    '0000010254': {
        'sources': ['https://www.sec.gov/Archives/edgar/data/10254/000156459017021289/este-10q_20170930.htm'],
        'decision': '2017 transaction documented. Class A and Class B must be distinguished before clearing earlier intervals.',
    },
    '0000012239': {
        'sources': ['https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2016-46',
                    'https://www.sec.gov/Archives/edgar/data/12239/000121390019013493/def14a0719_spherixincorp.htm'],
        'decision': '2016 and 2019 splits have evidence. Other issuer and CUSIP transitions remain unverified.',
    },
    '0000016859': {
        'sources': ['https://www.sec.gov/Archives/edgar/data/16859/000114420419029757/tv522997_6k.htm'],
        'decision': '2019 name change and share consolidation documented. Earlier issuer transitions need dated corroboration.',
    },
    '0000016875': {
        'sources': ['https://www.sec.gov/Archives/edgar/data/16875/000119312523112931/R1.htm'],
        'decision': '2023 name and CUSIP change documented. Earlier disputed issue history still needs evidence.',
    },
}


def source_ledger():
    receipt = read(RANKED / 'receipt.json')
    for name, digest in receipt['output_sha256'].items():
        require(SESSION.digest(RANKED / name) == digest, f'Changed ranked ledger input: {name}')
    with (RANKED / 'ranked_issuer_feasibility.csv').open(encoding='utf-8', newline='') as stream:
        ranks = list(csv.DictReader(stream))
    require([int(r['rank']) for r in ranks] == list(range(1, len(ranks)+1))
            and [int(r['cik']) for r in ranks] == sorted({int(r['cik']) for r in ranks}),
            'Expected original unique numeric CIK ranking')
    entries = receipt['input_receipts']
    frame, links = [verified_query(FRAME, entries, name, sql, tables) for name, sql, tables in requests()]
    name, sql, tables = supporting_requests()[0]
    issues = verified_query(FRAME, entries, name, sql, tables)
    return ranks, frame, links, issues


def review_identity(candidate, securities, links, issue_codes, dates):
    cik = candidate['cik']
    primary = [r for r in links if r['linkprim'] in {'P', 'C'} and r['linktype'] in {'LC', 'LU'}]
    evidence = ACTION_EVIDENCE.get(cik)
    all_dates, identity_dates, mismatched = set(), set(), []
    details, by_date, conflicts = [], defaultdict(set), set()
    for link in primary:
        p = link['lpermno']
        lo, hi = interval(link, 'linkdt', 'linkenddt')
        codes = issue_codes[link['gvkey'], link['liid']]
        for h in securities[p]:
            start, end = interval(h, 'secinfostartdt', 'secinfoenddt')
            all_dates.update(d for d in dates if start <= d <= end)
            clipped_start, clipped_end = max(lo, start), min(hi, end)
            at_dates = {d for d in dates if clipped_start <= d <= clipped_end}
            if not at_dates:
                continue
            matched = h['cusip'][:8].upper() in codes
            if not matched:
                mismatched.append(at_dates)
            for day in at_dates:
                by_date[day].add(p)
            if matched:
                identity_dates.update(at_dates)
            details.append(dict(permno=p, permco=h['permco'], start=str(clipped_start), end=str(clipped_end),
                                issuer=h['issuernm'], cusip=h['cusip'], issue_cusips=sorted(codes),
                                primary_issue=link['liid'], primary_link_type=link['linktype'],
                                formation_dates=len(at_dates), exact_cusip=matched))
    if evidence and 'boundaries' in evidence and mismatched:
        ordered = sorted(details, key=lambda r: (r['start'], r['end']))
        same_security = len({(r['permno'], r['permco']) for r in ordered}) == 1
        names_match = {r['issuer'].lower() for r in ordered} == evidence['names']
        dates_match = {right['start'] for left, right in zip(ordered, ordered[1:])
                       if (left['issuer'], left['cusip']) != (right['issuer'], right['cusip'])} == evidence['boundaries']
        if same_security and names_match and dates_match and identity_dates:
            for detail in details:
                if not detail['exact_cusip']:
                    detail['adjudication'] = 'documented_identifier_change'
            identity_dates.update(set().union(*mismatched))
            mismatched = []
    for day, issues in by_date.items():
        if len(issues) > 1:
            conflicts.add(day)
    identity_dates -= conflicts
    reasons = []
    if cik in {'0000034088', '0002115436'}:
        reasons.append('xom_successor_policy_unresolved')
    if not by_date:
        reasons.append('no_dated_primary_formation_path')
    if conflicts:
        reasons.append('competing_primary_issues')
    if mismatched:
        reasons.append('unresolved_cusip_on_formation_date')
    if all_dates - by_date.keys():
        reasons.append('eligible_history_outside_dated_primary_path')
    return dict(intervals=details, supported_dates=sorted(map(str, identity_dates)),
                eligible_security_dates=len(all_dates), dated_primary_dates=len(by_date),
                supported_identity_dates=len(identity_dates), dates_outside_primary_path=len(all_dates-by_date.keys()),
                unresolved_identity_reasons=reasons,
                public_action_evidence=evidence['sources'] if evidence else [],
                action_note=evidence['decision'] if evidence else None)


def prior_inventories(root):
    paths = [ROOT / 'data/history/inventory_v1']
    paths.extend(sorted(root.glob('*/sec_inventory')))
    inventories, evidence = {}, {}
    for path in paths:
        manifest = read(path/'manifest.json')
        if manifest['status'] != 'metadata_collection_complete_pending_source_review':
            continue
        _, rows = audit_inventory(path)
        for company in manifest['completed_companies']:
            c = company['cik']
            if c not in inventories:
                inventories[c] = []
                evidence[c] = str(path.relative_to(ROOT))
        for row in rows:
            if evidence[row['cik']] == str(path.relative_to(ROOT)):
                inventories[row['cik']].append(row)
    return inventories, evidence


def collect_missing(output, wanted, cached):
    companies = [dict(cik=r['cik'], ticker='CIK'+str(int(r['cik']))) for r in wanted if r['cik'] not in cached]
    if not companies:
        return
    universe, config = output/'sec_universe.json', output/'sec_config.json'
    SESSION.write_json(universe, {'companies':companies})
    SESSION.write_json(config, dict(universe_path=str(universe), filing_start_inclusive=FIRST_SOURCE_DATE,
        filing_end_inclusive=END, form='10-K', scope='expanded filing metadata only, unapproved',
        timestamp_policy='Preserve SEC acceptance values, with expanded timing approval pending'))
    collect(SimpleNamespace(config=config, output=output/'sec_inventory'))


def review_batch(root, start, size, fetch):
    root = root.resolve()
    require(root.is_relative_to(MARKET) and 1 <= size <= 25 and start >= 1, 'Use the local root and batches of at most 25')
    if fetch:
        require('@' in os.environ.get('SEC_USER_AGENT', ''), 'SEC contact User-Agent required before collection')
    ranks, frame, links, issues = source_ledger()
    wanted = ranks[start-1:start+size-1]
    require(len(wanted) == size, 'Requested ranks outside the ledger')
    batch = root/f'ranks_{start:04d}_{start+size-1:04d}'
    cached, inventory_paths = prior_inventories(root)
    batch.mkdir(parents=True, exist_ok=False)
    failed_collection = None
    if fetch:
        try:
            collect_missing(batch, wanted, cached)
        except Exception as error:
            # The standard collector saves partial evidence and stops the batch.
            failed_collection = type(error).__name__
        cached, inventory_paths = prior_inventories(root)
    dates = read_formations(MARKET/'wrds_2026-11-19_v2/130_080_market.csv')
    securities, ccm, issue_codes = defaultdict(list), defaultdict(list), defaultdict(set)
    for row in frame:
        securities[row['permno']].append(row)
    for row in links:
        key = row['candidate_cik'].strip()
        if key.isdigit() and int(key):
            ccm[key.zfill(10)].append(row)
    for row in issues:
        code = row['issue_cusip'].strip().upper()
        if len(code) in (8, 9) and row['issue_iid'] == row['liid']:
            issue_codes[row['gvkey'], row['liid']].add(code[:8])

    rows, identities = [], {}
    for candidate in wanted:
        c = candidate['cik']
        identity = review_identity(candidate, securities, ccm[c], issue_codes, dates)
        identities[c] = identity
        filings = cached.get(c)
        records = [f for f in filings or [] if f['primary_document'] and f['source_url'] and f['filing_date'] <= END]
        name_normalized = lambda name: ''.join(word for word in name.lower() if word.isalnum())
        names = {name_normalized(r['issuer']) for r in identity['intervals']}
        sec_names = {name_normalized(r['current_sec_name']) for r in records}
        corroborated_cik = bool(names & sec_names) or bool(identity['public_action_evidence'] and records)
        first = min(identity['supported_dates'], default=None)
        preliminary_first = [r for r in records if first and r['filing_date'] < first and r['accepted_at_api']
                             and not r['conflicting_api_timestamps']]
        reasons = list(identity['unresolved_identity_reasons'])
        if filings is None:
            reasons.append('sec_inventory_pending')
        elif not records:
            reasons.append('no_original_10k_with_primary_document')
        elif not corroborated_cik:
            reasons.append('sec_issuer_name_corroboration_pending')
        elif not preliminary_first:
            reasons.append('first_formation_pre_period_filing_unverified')
        unreachable = filings == [] or 'no_dated_primary_formation_path' in reasons
        status = 'excluded' if unreachable else 'unresolved' if reasons else 'passed_metadata_feasibility'
        rows.append(dict(rank=int(candidate['rank']), cik=c, status=status, reasons=';'.join(reasons),
                         identity_supported_formation_dates=identity['supported_identity_dates'],
                         eligible_security_formation_dates=identity['eligible_security_dates'],
                         last_eligible_primary_overlap=candidate['latest_primary_overlap'],
                         exits_frame_before_end=bool(candidate['latest_primary_overlap'] and candidate['latest_primary_overlap'] < END),
                         original_10ks=len(records) if filings is not None else '',
                         pre_first_supported_formation_10ks=len(preliminary_first) if filings is not None else '',
                         evidence_inventory=inventory_paths.get(c, '')))
    write_csv(batch/'ordered_review.csv', rows)
    SESSION.write_json(batch/'dated_identity_evidence.json', identities)
    previous = []
    for path in sorted(root.glob('*/ordered_review.csv')):
        with path.open(encoding='utf-8', newline='') as stream:
            previous.extend(csv.DictReader(stream))
    require(len({r['rank'] for r in previous}) == len(previous), 'Duplicate rank in review root')
    cleared = sorted(int(r['rank']) for r in previous if r['status'] == 'passed_metadata_feasibility')
    unresolved = sorted(int(r['rank']) for r in previous if r['status'] == 'unresolved')
    receipt = dict(rank_range=[start,start+size-1], status_counts=dict(Counter(r['status'] for r in rows)),
        reason_counts=dict(Counter(reason for r in rows for reason in r['reasons'].split(';') if reason)),
        exited_before_end=sum(r['exits_frame_before_end'] for r in rows),
        batch_sec_inventories=sum(r['original_10ks'] != '' for r in rows),
        cumulative_reviewed=len(previous), cumulative_passed_metadata=len(cleared), target=100,
        earliest_unresolved_rank=min(unresolved, default=None),
        provisional_shortlist=not cleared or bool(unresolved and unresolved[0] < cleared[-1]),
        sec_collection_error=failed_collection,
        ledger_sha256=SESSION.digest(batch/'ordered_review.csv'),
        evidence_sha256=SESSION.digest(batch/'dated_identity_evidence.json'),
        input_ranked_receipt_sha256=SESSION.digest(RANKED/'receipt.json'),
        processor_sha256=SESSION.digest(Path(__file__)),
        financial_outcomes_opened=False, cohort_admitted=0)
    SESSION.write_json(batch/'receipt.json', receipt)
    print(json.dumps(receipt, indent=2))
    if failed_collection:
        raise SystemExit('SEC collection stopped; partial evidence preserved')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', required=True, type=Path)
    parser.add_argument('--start', type=int, required=True)
    parser.add_argument('--size', type=int, default=25)
    parser.add_argument('--collect-sec', action='store_true')
    args = parser.parse_args()
    review_batch(args.output_root, args.start, args.size, args.collect_sec)
