"""Build a source-gated integration panel from explicit analyst mapping decisions.

Decisions are local evidence, never inferred from returns. This utility checks
CIK/CCM/current CUSIP and each dated CIZ common-equity record. It does not perform
prediction, loss evaluation, independent review, or successor stitching.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from secstab.wrds_panel import build, read_copy, sha


def validate(session, decisions_path, output):
    session, output = Path(session).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError(output)
    root = Path(__file__).resolve().parents[1]
    if not output.is_relative_to(root / 'data/market'):
        raise ValueError('Use ignored data/market')
    decisions = json.loads(Path(decisions_path).read_text(encoding='utf-8'))
    cohort = json.loads((root / 'configs/universe.json').read_text(encoding='utf-8'))['companies']
    tables = {'company': '010_company', 'security': '020_comp_security', 'ccm': '030_ccm',
        'history': '130_040_security_history', 'daily': '130_050_daily_candidates',
        'definitions': '130_060_return_definitions', 'flags': '130_070_flag_definitions',
        'market': '130_080_market', 'factors': '090_factors'}
    receipt_path = session / 'manifest.json'
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    frames, evidence = {}, {}
    for key, name in tables.items():
        path = session / (name + '.csv')
        item = next(q for q in receipt['queries'] if q['name'] == name)
        if item['status'] != 'complete' or item['sha256'] != sha(path):
            raise ValueError('Incomplete/changed retrieval: ' + name)
        frames[key] = read_copy(path)
        evidence[str(path)] = sha(path)
    available_end = min('2026-11-02', frames['daily'].dlycaldt.max())
    mappings, ledger = [], []
    for company in cohort:
        ticker, cik = company['ticker'], company['cik']
        decision = decisions[ticker]
        ledger.append({'ticker': ticker, 'cik': cik, **decision})
        if decision['status'] != 'resolved':
            mappings.append({'ticker': ticker, 'cik': cik, **decision})
            continue
        permno = str(decision['permno'])
        entities = frames['company'][frames['company'].cik.str.zfill(10) == cik]
        if len(entities) != 1:
            raise ValueError('Nonunique/missing filing CIK company match: ' + ticker)
        gvkey = entities.iloc[0].gvkey
        links = frames['ccm'][(frames['ccm'].gvkey == gvkey) & frames['ccm'].linktype.isin(['LC', 'LU'])
            & (frames['ccm'].linkprim == 'P') & (frames['ccm'].linkdt <= available_end)
            & ((frames['ccm'].linkenddt == '\\N') | (frames['ccm'].linkenddt >= '2014-01-01'))]
        if len(links) != 1 or links.iloc[0].lpermno != permno:
            raise ValueError('Ambiguous/nonmatching dated primary CCM link: ' + ticker)
        link = links.iloc[0]
        securities = frames['security'][(frames['security'].gvkey == gvkey)
            & (frames['security'].iid == link.liid) & (frames['security'].tic == ticker)]
        if len(securities) != 1:
            raise ValueError('Missing exact Compustat issue/CUSIP: ' + ticker)
        cusip = securities.iloc[0].cusip[:8]
        hist = frames['history'][(frames['history'].permno == permno)
            & (frames['history'].secinfoenddt >= '2014-01-01')
            & (frames['history'].secinfostartdt <= available_end)].sort_values('secinfostartdt')
        if hist.empty or not ((hist.securitytype == 'EQTY') & (hist.securitysubtype == 'COM')
            & (hist.sharetype == 'NS') & (hist.issuertype == 'CORP') & (hist.ticker == ticker)
            & (hist.cusip == cusip)).all():
            raise ValueError('Common-equity identity/CUSIP history conflict: ' + ticker)
        last_end = None
        for _, record in hist.iterrows():
            begin = max('2014-01-01', record.secinfostartdt, link.linkdt)
            end = min(available_end, record.secinfoenddt,
                link.linkenddt if link.linkenddt != '\\N' else available_end)
            if begin > end:
                continue
            if last_end is not None and pd.Timestamp(begin) != pd.Timestamp(last_end) + pd.Timedelta(days=1):
                raise ValueError('Gap/overlap in dated security history: ' + ticker)
            last_end = end
            mappings.append({'ticker': ticker, 'cik': cik, 'permno': permno, 'status': 'resolved',
                'valid_from': begin, 'valid_to': end, 'entity_evidence': str(session / '010_company.csv'),
                'security_evidence': str(session / '130_040_security_history.csv'),
                'reviewer': 'Codex AI-assisted identity evidence review; not independent human review',
                'reviewed_at': datetime.now(timezone.utc).isoformat(),
                'share_class_decision': decision['share_class_decision'],
                'corporate_action_review': decision['corporate_action_review'],
                'gvkey': gvkey, 'ccm_linktype': link.linktype, 'ccm_linkprim': link.linkprim,
                'ccm_liid': link.liid, 'cusip8': cusip, 'security_name': record.securitynm,
                'review_scope': 'data integration identity only; no text/financial evaluation approval'})
    # Keep the live receipt immutable for this build even if its session continues.
    output.mkdir(parents=True)
    snapshot = output / 'retrieval_manifest_snapshot.json'
    snapshot.write_bytes(receipt_path.read_bytes())
    # Builder requires original result beside its receipt. Collection is closed
    # before validation; the immutable snapshot additionally archives that receipt.
    mapping_path = output / 'reviewed_mapping.json'
    mapping_path.write_text(json.dumps(mappings, indent=2) + '\n', encoding='utf-8')
    (output / 'decision_ledger.json').write_text(json.dumps(ledger, indent=2) + '\n', encoding='utf-8')
    contract = {'format': 'CIZ', 'date_column': 'dlycaldt', 'return_column': 'dlyret',
        'delisting_treatment': 'included_in_dlyret_no_addition', 'units': 'decimal',
        'definition_source': 'crsp_q_stock.metaiteminfo + metaflagcoverage; WRDS CIZ event-study macro',
        'definition_url': 'https://wrds-www.wharton.upenn.edu/pages/wrds-research/macros/run-an-event-study-ciz-format-macro/',
        'start': '2014-01-01', 'end': '2026-11-02', 'source_table': 'crsp_q_stock.stkdlysecuritydata',
        'query_name': tables['daily'], 'raw_sha256': sha(session / (tables['daily'] + '.csv')),
        'retrieval_manifest': str(receipt_path), 'retrieval_manifest_sha256': sha(receipt_path),
        'evidence_files': evidence, 'retrieval_snapshot_sha256': sha(snapshot)}
    contract_path = output / 'return_contract.json'
    contract_path.write_text(json.dumps(contract, indent=2) + '\n', encoding='utf-8')
    build(SimpleNamespace(raw=session / (tables['daily'] + '.csv'), mapping=mapping_path, contract=contract_path,
        cohort=root / 'configs/universe.json', output=output / 'panel'))
    panel_path = output / 'panel/resolved_panel.csv'
    panel = read_copy(panel_path)
    market, factors, daily = frames['market'], frames['factors'], frames['daily']
    if market.dlycaldt.duplicated().any() or factors.date.duplicated().any():
        raise ValueError('Duplicate market/factor dates')
    calendar = set(market.dlycaldt)
    checks, coverage = [], []
    for permno, group in daily.groupby('permno'):
        checks.append({'permno': permno, 'rows': len(group), 'first': group.dlycaldt.min(),
            'last': group.dlycaldt.max(), 'missing_source_calendar_dates': sorted(calendar - set(group.dlycaldt)),
            'extra_source_calendar_dates': sorted(set(group.dlycaldt) - calendar)})
    for company in cohort:
        decision = decisions[company['ticker']]
        group = daily[daily.permno == str(decision.get('permno', ''))]
        coverage.append({'ticker': company['ticker'], 'cik': company['cik'], 'status': decision['status'],
            'candidate_permno': decision.get('permno'), 'raw_rows': len(group),
            'first': group.dlycaldt.min() if len(group) else None, 'last': group.dlycaldt.max() if len(group) else None,
            'missing_returns': int(group.dlyret.isin(['\\N', '']).sum()), 'reason': decision['reason']})
    summary = {'created_at': datetime.now(timezone.utc).isoformat(), 'daily_rows': len(daily),
        'daily_securities': daily.permno.nunique(), 'resolved_companies': panel.ticker.nunique(),
        'resolved_rows': len(panel), 'coverage': coverage, 'calendar_checks': checks,
        'market_rows': len(market), 'market_first': market.dlycaldt.min(), 'market_last': market.dlycaldt.max(),
        'factor_rows': len(factors), 'factor_first': factors.date.min(), 'factor_last': factors.date.max(),
        'market_missingness': {c: int(market[c].isin(['\\N', '']).sum()) for c in market if c != 'dlycaldt'},
        'factor_missingness': {c: int(factors[c].isin(['\\N', '']).sum()) for c in factors if c != 'date'},
        'return_flag_counts': daily.groupby(['dlyretmissflg','dlyretdurflg','dlydelflg']).size().reset_index(name='rows').to_dict('records'),
        'source_hashes': evidence, 'financial_experiments': False,
        'factor_units': 'Raw WRDS values retained; decimal interpretation supported by official WRDS macro using ff factors directly alongside CRSP returns; no conversion applied',
        'source_format': 'CIZ daily total returns; no extra delisting adjustment',
        'calendar_scope': 'Exact equality with retrieved quarterly CRSP market trading dates; not a claim of coverage after its last date'}
    import exchange_calendars as xcals
    expected = set(xcals.get_calendar('XNYS').sessions_in_range('2014-01-01', '2026-11-02').strftime('%Y-%m-%d'))
    summary['requested_XNYS_sessions'] = len(expected)
    summary['target_dates_absent_from_source_calendar'] = sorted(expected - calendar)
    summary['source_calendar_dates_absent_from_XNYS'] = sorted(calendar - expected)
    summary['decisions_sha256'] = sha(decisions_path)
    panel_manifest_path = output / 'panel/manifest.json'
    panel_manifest = json.loads(panel_manifest_path.read_text(encoding='utf-8'))
    panel_manifest['calendar_gap_check'] = {
        'method': 'Every raw security date set compared with retrieved source market calendar',
        'missing': sum(len(c['missing_source_calendar_dates']) for c in checks),
        'extra': sum(len(c['extra_source_calendar_dates']) for c in checks),
        'requested_target_dates_not_covered': len(expected - calendar)}
    panel_manifest_path.write_text(json.dumps(panel_manifest, indent=2) + '\n', encoding='utf-8')
    pd.DataFrame(coverage).to_csv(output / 'coverage.csv', index=False)
    (output / 'validation_summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    (output / 'output_hashes.json').write_text(json.dumps({str(p.relative_to(output)): sha(p)
        for p in output.rglob('*') if p.is_file()}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: summary[k] for k in ('daily_rows','daily_securities','resolved_companies','resolved_rows','market_rows','market_last','factor_rows','factor_last')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('session', 'decisions', 'output'):
        parser.add_argument('--' + field, required=True)
    args = parser.parse_args()
    validate(args.session, args.decisions, args.output)
