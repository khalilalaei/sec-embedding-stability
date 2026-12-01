"""Preserve the existing 12-issuer filing identity inputs without assigning PERMNOs."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare(output):
    output = Path(output).resolve()
    if not output.is_relative_to(ROOT / 'data' / 'market'):
        raise ValueError('Use ignored data/market')
    if output.exists():
        raise FileExistsError('Use a new versioned output')
    universe_path = ROOT / 'configs/universe.json'
    corpus_path = ROOT / 'data/corpus_extracted_v1.json'
    universe = json.loads(universe_path.read_text(encoding='utf-8'))
    corpus = json.loads(corpus_path.read_text(encoding='utf-8'))
    companies = universe['companies']
    if len(companies) != 12 or len({r['ticker'] for r in companies}) != 12:
        raise ValueError('Expected the existing 12-company cohort')
    indexed = {r['ticker']: r for r in corpus}
    rows, mapping = [], []
    for company in companies:
        ticker = company['ticker']
        filing = indexed[ticker]
        if company['cik'] != filing['cik']:
            raise ValueError('Universe/filing CIK mismatch: ' + ticker)
        for field in ('raw', 'submissions'):
            if sha(ROOT / filing[field + '_path']) != filing[field + '_sha256']:
                raise ValueError('Original source hash mismatch: ' + ticker)
        rows.append({**company, **{key: filing[key] for key in ('sec_name', 'sec_tickers', 'accession',
            'source_url', 'raw_path', 'raw_sha256', 'submissions_path', 'submissions_sha256')},
            'security_mapping_status': 'unresolved',
            'identity_flags': ['dated issuer/security and common-share class review required'] +
                (['XOM predecessor/successor assumptions require explicit source-supported treatment',
                  'preserved SEC ticker list is empty'] if ticker == 'XOM' else [])})
        mapping.append({'ticker': ticker, 'cik': company['cik'], 'status': 'unresolved',
            'permno': None, 'valid_from': None, 'valid_to': None,
            'entity_evidence': None, 'security_evidence': None, 'share_class_decision': None,
            'corporate_action_review': None, 'reviewer': None, 'reviewed_at': None})
    output.mkdir(parents=True)
    def save(name, value):
        (output / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    save('filing_identity_inputs.json', {'companies': rows})
    save('mapping_review_template.json', mapping)
    save('preparation_manifest.json', {'created_at': datetime.now(timezone.utc).isoformat(),
        'universe_sha256': sha(universe_path), 'corpus_sha256': sha(corpus_path),
        'requested_start': '2014-01-01', 'requested_end': '2026-11-02',
        'companies': len(rows), 'original_source_hashes_verified': 24,
        'resolved_mappings': 0, 'wrds_access_verified': False, 'financial_rows_retrieved': 0,
        'files': {name: sha(output / name) for name in ('filing_identity_inputs.json', 'mapping_review_template.json')}})
    print('Prepared 12 unresolved issuer records; verified 24 preserved original source hashes. No PERMNOs assigned.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    prepare(parser.parse_args().output)
