"""Offline CRSP quality checks with explicit, effective-dated issuer decisions.

No prediction, loss computation, return imputation, or automatic identity match.
Raw CSV is PostgreSQL COPY with NULL encoded as \\N; keep_default_na is disabled.
Only documented CIZ total returns can currently create the downstream panel.
Legacy input is deliberately blocked pending a separate delisting-date contract.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_copy(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_filter=False)


def check_mapping(mapping, cohort):
    """Require evidence and disjoint company/security intervals; no ticker joins."""
    known = {r['ticker']: str(r['cik']).zfill(10) for r in cohort}
    resolved = []
    for row in mapping:
        if row['ticker'] not in known or str(row['cik']).zfill(10) != known[row['ticker']]:
            raise ValueError('Mapping does not match filing entity')
        if row['status'] not in ('resolved', 'unresolved', 'excluded'):
            raise ValueError('Unknown mapping status')
        if row['status'] != 'resolved':
            continue
        if not str(row['permno']).isdigit() or int(row['permno']) <= 0:
            raise ValueError('Invalid permanent security identifier')
        start, end = date.fromisoformat(row['valid_from']), date.fromisoformat(row['valid_to'])
        if start.isoformat() != row['valid_from'] or end.isoformat() != row['valid_to']:
            raise ValueError('Use canonical YYYY-MM-DD mapping dates')
        if start > end:
            raise ValueError('Reversed mapping interval')
        for field in ('entity_evidence', 'security_evidence', 'share_class_decision', 'corporate_action_review',
                      'reviewer', 'reviewed_at'):
            if not row.get(field):
                raise ValueError('Resolved mapping requires ' + field)
        for previous in resolved:
            overlap = max(row['valid_from'], previous['valid_from']) <= min(row['valid_to'], previous['valid_to'])
            if overlap and (row['ticker'] == previous['ticker'] or str(row['permno']) == str(previous['permno'])):
                raise ValueError('Overlapping issuer/security assignments')
        resolved.append(row)
    return resolved


def validate_panel(raw, contract, mapping, cohort):
    if contract.get('format') != 'CIZ':
        raise ValueError('Legacy downstream blocked: document delisting events and effective-date treatment first')
    if contract.get('return_column') != 'dlyret' or contract.get('delisting_treatment') != 'included_in_dlyret_no_addition':
        raise ValueError('Require documented CIZ daily total return; do not add delisting returns')
    if contract.get('units') != 'decimal' or not contract.get('definition_source'):
        raise ValueError('Document return units and definition source')
    resolved = check_mapping(mapping, cohort)
    columns = ['permno', contract['date_column'], contract['return_column']]
    if not set(columns).issubset(raw.columns):
        raise ValueError('Missing observed source columns')
    frame = raw.copy()
    frame['date'] = pd.to_datetime(frame[contract['date_column']], format='%Y-%m-%d', errors='raise')
    if not frame['permno'].str.fullmatch(r'[1-9][0-9]*').all():
        raise ValueError('Invalid PERMNO in source')
    if frame.duplicated(['permno', 'date']).any():
        raise ValueError('Duplicate security/date keys; no downstream output permitted')
    start, end = pd.Timestamp(contract['start']), pd.Timestamp(contract['end'])
    if start > end or not frame['date'].between(start, end).all():
        raise ValueError('Source date outside requested interval')
    field = frame[contract['return_column']]
    numeric = pd.to_numeric(field, errors='coerce')
    frame['return_missing'] = field.isin(['', '\\N'])
    frame['return_non_numeric_code'] = numeric.isna() & ~frame['return_missing']
    frame['return_invalid_numeric'] = numeric.notna() & (~np.isfinite(numeric) | (numeric < -1))
    frame['return_extreme'] = numeric.notna() & np.isfinite(numeric) & (numeric >= -1) & (numeric.abs() >= .5)
    frame['total_return'] = numeric.mask(frame['return_missing'] | frame['return_non_numeric_code'] | frame['return_invalid_numeric'])
    selected, coverage = [], []
    for company in cohort:
        ticker = company['ticker']
        intervals = [r for r in resolved if r['ticker'] == ticker]
        parts = []
        for row in intervals:
            part = frame[(frame['permno'] == str(row['permno'])) & frame['date'].between(row['valid_from'], row['valid_to'])].copy()
            part['ticker'], part['cik'] = ticker, str(company['cik']).zfill(10)
            part['mapping_valid_from'], part['mapping_valid_to'] = row['valid_from'], row['valid_to']
            parts.append(part)
        matched = pd.concat(parts, ignore_index=True) if parts else frame.iloc[:0]
        if len(matched):
            selected.append(matched)
        coverage.append({'ticker': ticker, 'cik': str(company['cik']).zfill(10),
            'mapping_status': 'resolved' if intervals else 'unresolved',
            'permnos': sorted({r['permno'] for r in intervals}), 'observations': len(matched),
            'first_date': matched['date'].min().strftime('%Y-%m-%d') if len(matched) else None,
            'last_date': matched['date'].max().strftime('%Y-%m-%d') if len(matched) else None,
            **{k: int(matched[k].sum()) for k in ('return_missing', 'return_non_numeric_code', 'return_invalid_numeric', 'return_extreme')}})
    panel = pd.concat(selected, ignore_index=True) if selected else pd.DataFrame()
    if len(panel) and panel.duplicated(['ticker', 'date']).any():
        raise ValueError('Multiple resolved securities for company/date')
    # Preserve every raw observation and all flags, including unmatched securities.
    flags = frame[frame[['return_missing', 'return_non_numeric_code', 'return_invalid_numeric', 'return_extreme']].any(axis=1)]
    return panel, coverage, flags


def build(args):
    source, mapping_path, contract_path = map(Path, [args.raw, args.mapping, args.contract])
    contract = json.loads(contract_path.read_text(encoding='utf-8'))
    mapping = json.loads(mapping_path.read_text(encoding='utf-8'))
    cohort_path = Path(args.cohort)
    cohort = json.loads(cohort_path.read_text(encoding='utf-8'))['companies']
    if sha(source) != contract['raw_sha256']:
        raise ValueError('Source hash mismatch')
    receipt_path = Path(contract['retrieval_manifest'])
    if sha(receipt_path) != contract['retrieval_manifest_sha256']:
        raise ValueError('Retrieval manifest changed; preserve a final snapshot')
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    query_name = contract['query_name']
    query = next((q for q in receipt['queries'] if q['name'] == query_name), None)
    if (not query or query['status'] != 'complete' or query['sha256'] != sha(source)
            or source.resolve() != (receipt_path.parent / (query_name + '.csv')).resolve()):
        raise ValueError('Require the original complete retrieval output')
    sql_path = receipt_path.parent / (query_name + '.sql')
    if sha(sql_path) != query['sql_sha256']:
        raise ValueError('Retrieval SQL changed')
    if contract['source_table'] not in query.get('request', {}).get('source_tables', []):
        raise ValueError('Source table absent from retrieval provenance')
    evidence_hashes = contract.get('evidence_files', {})
    for row in mapping:
        if row['status'] == 'resolved':
            for field in ('entity_evidence', 'security_evidence'):
                path = row[field]
                if path not in evidence_hashes or sha(path) != evidence_hashes[path]:
                    raise ValueError('Missing or changed mapping source evidence')
    output = Path(args.output).resolve()
    root = Path(__file__).resolve().parents[2] / 'data' / 'market'
    if not output.is_relative_to(root):
        raise ValueError('Licensed downstream output must remain under ignored data/market')
    if output.exists():
        raise FileExistsError('Use a new versioned output')
    raw = read_copy(source)
    panel, coverage, flags = validate_panel(raw, contract, mapping, cohort)
    output.mkdir(parents=True)
    pd.DataFrame(coverage).to_csv(output / 'coverage.csv', index=False)
    flags.to_csv(output / 'quality_flags.csv', index=False)
    if len(panel):
        panel.to_csv(output / 'resolved_panel.csv', index=False, float_format='%.17g')
    manifest = {'created_at': datetime.now(timezone.utc).isoformat(), 'contract': contract,
        'raw_path': str(source), 'mapping_sha256': sha(mapping_path), 'contract_sha256': sha(contract_path),
        'cohort_sha256': sha(cohort_path), 'coverage': coverage, 'resolved_rows': len(panel),
        'source_rows': len(raw),
        'excluded_source_rows': len(raw) - len(panel),
        'exclusion_reason': 'No resolved issuer assignment valid on source observation date',
        'quality_flag_rows': len(flags), 'inference_or_loss_comparisons': False,
        'calendar_gap_check': 'pending source trading calendar; date bounds alone do not establish completeness',
        'source_missing_codes': 'Original COPY fields retained; no imputation; invalid numeric values masked only in derived column',
        'files': {p.name: sha(p) for p in output.iterdir() if p.is_file()}}
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'resolved_rows': len(panel), 'companies_resolved': sum(r['mapping_status'] == 'resolved' for r in coverage)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('raw', 'mapping', 'contract', 'output'):
        parser.add_argument('--' + key, required=True)
    parser.add_argument('--cohort', default='configs/universe.json')
    build(parser.parse_args())


if __name__ == '__main__':
    main()
