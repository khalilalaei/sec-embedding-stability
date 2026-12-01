"""Offline conditional filing/date index; never loads return values or labels."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from .corpus_qa import read, require, sha


def acceptance_anchor(raw_clock, api_timestamp, sessions):
    """Proposed next-local-date-close proxy; caller cannot treat as approval."""
    clock = datetime.strptime(raw_clock, '%Y%m%d%H%M%S')
    zone = ZoneInfo('America/New_York')
    require(clock.replace(tzinfo=zone, fold=0).utcoffset() == clock.replace(tzinfo=zone, fold=1).utcoffset(), 'Ambiguous/nonexistent local acceptance clock')
    api = datetime.fromisoformat(api_timestamp.replace('Z', '+00:00'))
    require(api.tzinfo is not None, 'API timestamp must have timezone')
    require(api.astimezone(zone).replace(tzinfo=None) == clock, 'API/header acceptance conflict')
    later = [d for d in sessions if d > clock.date().isoformat()]
    return later[0] if later else None


def latest_conditional(rows, decision):
    eligible = [r for r in rows if not r['policy_exclusions'] and not r['errors'] and r.get('proposed_eligibility_close') and r['proposed_eligibility_close'] <= decision]
    require(len({r['accession'] for r in eligible}) == len(eligible), 'Duplicate filing accession')
    # Eligibility instant/date and accession provide a fixed same-date tie break.
    return max(eligible, key=lambda r: (r['proposed_eligibility_close'], r['acceptance_api'], r['accession'])) if eligible else None


def mapping_coverage(intervals, sessions):
    """Require exactly one dated mapping per session and one security throughout."""
    parsed = [item.split(':') for item in intervals.split(';') if item]
    require(all(len(item) == 3 for item in parsed), 'Malformed dated mapping interval')
    securities = set()
    for date in sessions:
        matches = [security for security, start, end in parsed if start <= date <= end]
        if len(matches) != 1:
            return False, None
        securities.add(matches[0])
    return (True, next(iter(securities))) if sessions and len(securities) == 1 else (False, None)


def prepare(root, audit_directory, output):
    root = Path(root).resolve(); audit_directory = Path(audit_directory).resolve(); output = Path(output).resolve()
    require(not output.exists() and output.is_relative_to(root / 'data/market'), 'Choose a new ignored data/market output')
    receipt = read(audit_directory / 'receipt.json')
    require(sha(root / receipt['policy_path']) == receipt['policy_sha256'], 'QA policy changed')
    for name, expected in receipt['evidence_files'].items():
        require(sha(root / name) == expected, 'QA evidence changed')
    for name, expected in receipt['output_hashes'].items():
        require(sha(audit_directory / name) == expected, 'QA output changed')
    ledger = read(audit_directory / 'candidate_ledger.json')
    calendar = root / 'data/market/wrds_2026-11-19_v2/130_080_market.csv'
    # Read only the session-date column. No financial values are used.
    with calendar.open(encoding='utf-8-sig', newline='') as stream:
        sessions = sorted(row['dlycaldt'] for row in csv.DictReader(stream))
    require(len(set(sessions)) == len(sessions), 'Duplicate calendar sessions')
    coverage_path = root / 'data/market/filing_coverage_2026-11-22_v1/filing_coverage.csv'
    with coverage_path.open(encoding='utf-8-sig', newline='') as stream:
        coverage = {r['accession']: r for r in csv.DictReader(stream)}
    filing_index = []
    for row in ledger:
        row = dict(row)
        try:
            anchor = acceptance_anchor(row['acceptance_clock_unzoned'], row['acceptance_api'], sessions)
            clock_check = 'agrees_under_conditional_ET'
        except ValueError as error:
            anchor = None; clock_check = str(error)
        require(sha(root / row['candidate_path']) == row['candidate_sha256'], 'Candidate changed since audit')
        row.update(proposed_eligibility_close=anchor, acceptance_check=clock_check)
        filing_index.append(row)
    month_ends = {d[:7]: d for d in sessions}
    formations = sorted(d for month, d in month_ends.items() if '2016-01' <= month <= '2023-08')
    tickers = sorted({r['ticker'] for r in filing_index if not r['policy_exclusions'] and not r['errors']})
    assignments = []
    for ticker in tickers:
        issuer_rows = [r for r in filing_index if r['ticker'] == ticker]
        for decision in formations:
            row = latest_conditional(issuer_rows, decision)
            past = [d for d in sessions if d <= decision][-252:]
            future = [d for d in sessions if d > decision][:21]
            mapped, security = mapping_coverage(coverage[row['accession']]['dated_mapping_intervals'], past+future) if row else (False, None)
            assignments.append(dict(ticker=ticker, formation_close_date=decision, accession=row['accession'] if row else None,
                candidate_sha256=row['candidate_sha256'] if row else None,
                proposed_eligibility_close=row['proposed_eligibility_close'] if row else None,
                next_session=next((d for d in sessions if d > decision), None),
                text_qa_included=row['text_qa_included'] if row else False,
                review_label=row['review_label'] if row else 'no_candidate',
                mapping_status=coverage[row['accession']]['mapping_status'] if row else None,
                trailing_session_count=len(past), subsequent_session_count=len(future),
                mapping_covers_required_sessions=mapped, conditional_permno=security,
                availability_approved=False, financial_use_eligible=False,
                purpose='conditional preparation only; not an admitted observation'))
    output.mkdir(parents=True)
    def save(name, obj):
        (output / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    save('filing_index.json', filing_index)
    save('conditional_monthly_assignments.json', assignments)
    summary = dict(filings=len(filing_index), conditional_in_scope=sum(not r['policy_exclusions'] and not r['errors'] for r in filing_index), formations=len(formations), issuers=len(tickers), conditional_assignments=len(assignments), missing_candidate_assignments=sum(r['accession'] is None for r in assignments), mapping_window_pass=sum(r['mapping_covers_required_sessions'] and r['trailing_session_count'] == 252 and r['subsequent_session_count'] == 21 for r in assignments), financial_eligible=0, returns_loaded=False, outcome_comparisons=False)
    save('receipt.json', dict(summary=summary, audit_receipt_sha256=sha(audit_directory / 'receipt.json'), calendar_sha256=sha(calendar), coverage_sha256=sha(coverage_path), code_sha256=sha(__file__), output_hashes={name: sha(output / name) for name in ('filing_index.json', 'conditional_monthly_assignments.json')}, limitations='Timing policy remains proposed; QA sample and financial mapping/design gates remain separate. These assignments must never be treated as approved formation observations. No future returns, labels or loss values were read.'))
    print(json.dumps(summary, indent=2))
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', default='.'); p.add_argument('--qa', required=True); p.add_argument('--output', required=True)
    a = p.parse_args(); prepare(a.root, a.qa, a.output)


if __name__ == '__main__':
    main()
