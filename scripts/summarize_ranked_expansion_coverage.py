"""Reconcile reviewed ranks and audited filing inventories without refetching."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from review_ranked_expansion_batch import prior_inventories
from validate_wrds_expansion_frame import MARKET, SESSION, read, require, write_csv


NEW_YORK = ZoneInfo('America/New_York')
NAME_EVIDENCE = {
    '0000004187': ('INDUSTRIAL SERVICES OF AM INC',
        'https://www.sec.gov/Archives/edgar/data/4187/000089710119001071/isa192388_8k.htm',
        'Same registrant changed its name upon the December 2019 asset sale. Keep its pre-exit history.'),
    '0000004457': ('AMERCO|U HAUL HOLDING CO',
        'https://www.sec.gov/Archives/edgar/data/4457/000000445722000118/form8a.htm',
        'The continuing AMERCO registrant changed its name. Preserve the exact primary issue and keep the new non-voting issue separate.'),
    '0000005768': ('AMERICAN SCIENCE & ENGR INC',
        'https://www.sec.gov/Archives/edgar/data/5768/000110465916149335/a16-18606_11512b.htm',
        'The registrant and its common stock are identified in the merger and deregistration filing. Retain only the historical eligible span.'),
}


def timely_candidate(filing):
    if not filing['source_url'] or not filing['primary_document'] or not filing['accepted_at_api'] or filing['conflicting_api_timestamps']:
        return None
    accepted = datetime.fromisoformat(filing['accepted_at_api'].replace('Z', '+00:00'))
    if accepted.tzinfo is None:
        return None
    # A later local session is required. A month-end is a saved session.
    # Use the later of filing date and acceptance date for conservative planning.
    return max(accepted.astimezone(NEW_YORK).date().isoformat(), filing['filing_date'])


def summarize(root, output):
    root, output = root.resolve(), output.resolve()
    require(root.is_relative_to(MARKET) and output.is_relative_to(MARKET) and not output.exists(),
            'Use existing ignored batches and a fresh ignored output')
    inventories, _ = prior_inventories(root)
    rows, sources = [], {}
    for path in sorted(root.glob('ranks_*/ordered_review.csv')):
        receipt = read(path.with_name('receipt.json'))
        evidence = path.with_name('dated_identity_evidence.json')
        require(SESSION.digest(path) == receipt['ledger_sha256'] and
                SESSION.digest(evidence) == receipt['evidence_sha256'], 'Changed rank review output')
        identities = read(evidence)
        sources[path.parent.name] = SESSION.digest(path.with_name('receipt.json'))
        with path.open(encoding='utf-8', newline='') as stream:
            for row in csv.DictReader(stream):
                c = row['cik']
                identity = identities[c]
                holdings = inventories.get(c)
                names = NAME_EVIDENCE.get(c)
                reasons = set(filter(None, row['reasons'].split(';')))
                source = decision = ''
                if names and holdings and reasons == {'sec_issuer_name_corroboration_pending'}:
                    expected, url, note = names
                    intervals = identity['intervals']
                    if ({r['issuer'] for r in intervals} == set(expected.split('|')) and
                            all(r['exact_cusip'] for r in intervals) and
                            len({(r['permno'], r['permco'], r['primary_issue']) for r in intervals}) == 1):
                        reasons.clear()
                        source, decision = url, note
                supported = identity['supported_dates']
                dates = [d for f in holdings or [] if (d := timely_candidate(f))]
                covered = [d for d in supported if any(f < d for f in dates)]
                if row['status'] != 'excluded' and holdings and supported and len(covered) < len(supported):
                    reasons.add('formation_dates_without_prior_original_10k_metadata')
                if row['status'] != 'excluded':
                    row['status'] = 'unresolved' if reasons else 'passed_metadata_feasibility'
                row.update(reasons=';'.join(sorted(reasons)),
                           verified_inventory_records=len(holdings) if holdings is not None else '',
                           pre_2016_originals=sum(f['filing_date'] < '2016-01-01' for f in holdings or []),
                           projected_covered_formation_dates=len(covered),
                           first_projected_covered_date=covered[0] if covered else '',
                           last_projected_covered_date=covered[-1] if covered else '',
                           identity_followup_source=source, identity_followup_decision=decision)
                rows.append(row)
    require(rows and [int(r['rank']) for r in rows] == list(range(1,len(rows)+1)),
            'Expected contiguous reviews beginning at rank 1')
    feasible = [r for r in rows if r['status'] == 'passed_metadata_feasibility']
    short = feasible[:100]
    unresolved = [int(r['rank']) for r in rows if r['status'] == 'unresolved']
    output.mkdir(parents=True)
    write_csv(output/'ordered_review.csv', rows)
    if short:
        write_csv(output/'provisional_shortlist.csv', short)
    receipt = dict(scope='original filing metadata and conditional dates only', earliest_unresolved_rank=min(unresolved, default=None),
        reviewed=len(rows), statuses=dict(Counter(r['status'] for r in rows)),
        first_25=dict(Counter(r['status'] for r in rows[:25])),
        first_25_inventory_records=sum(int(r['verified_inventory_records'] or 0) for r in rows[:25]),
        first_25_pre_2016_originals=sum(r['pre_2016_originals'] for r in rows[:25]),
        verified_inventory_issuers=sum(r['verified_inventory_records'] != '' for r in rows),
        recorded_original_filings=sum(int(r['verified_inventory_records'] or 0) for r in rows),
        pre_2016_original_filings=sum(r['pre_2016_originals'] for r in rows),
        reason_counts=dict(Counter(reason for r in rows for reason in filter(None, r['reasons'].split(';')))),
        documented_name_matches=sum(bool(r['identity_followup_source']) for r in rows),
        provisional=True, shortlist_count=len(short), last_provisional_rank=int(short[-1]['rank']) if short else None,
        shortlist_exited_before_final_formation=sum(r['exits_frame_before_end']=='True' for r in short),
        actual_public_availability_approved=False, primary_html_retrieved=False, financial_outcomes_read=False,
        cohort_admitted=0, batch_receipt_sha256=sources,
        output_sha256={p.name:SESSION.digest(p) for p in output.glob('*.csv')})
    SESSION.write_json(output/'receipt.json', receipt)
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batches', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    summarize(args.batches, args.output)
