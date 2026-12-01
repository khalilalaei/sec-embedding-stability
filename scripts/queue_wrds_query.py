"""Queue a read-only query only after its source tables appear in saved discovery."""
import argparse
import csv
import importlib.util
import json
from pathlib import Path
import re

SPEC = importlib.util.spec_from_file_location('wrds_session', Path(__file__).with_name('wrds_session.py'))
SESSION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SESSION)


def queue(session, name, sql_file, tables):
    session, sql_file = Path(session).resolve(), Path(sql_file)
    root = Path(__file__).resolve().parents[1] / 'data' / 'market'
    if not session.is_relative_to(root):
        raise ValueError('Session must be under ignored data/market')
    if not re.fullmatch(r'[a-zA-Z0-9_]+', name):
        raise ValueError('Unsafe artifact name')
    manifest = json.loads((session / 'manifest.json').read_text(encoding='utf-8'))
    catalog = session / 'catalog_tables.csv'
    query_record = next((q for q in manifest['queries'] if q['name'] == 'catalog_tables'), None)
    if not query_record or query_record['status'] != 'complete' or SESSION.digest(catalog) != query_record['sha256']:
        raise ValueError('Discovery table catalog is incomplete or changed')
    with catalog.open(encoding='utf-8', newline='') as stream:
        observed = {r['schema_name'] + '.' + r['table_name'] for r in csv.DictReader(stream)
                    if r['schema_usage'] in ('t', 'true', 'True') and r['select_privilege'] in ('t', 'true', 'True')}
    if not tables or not set(tables).issubset(observed):
        raise ValueError('Requested source tables are not in the observed accessible catalog')
    sql = SESSION.safe_sql(sql_file.read_text(encoding='utf-8').strip())
    target = session / 'requests' / (name + '.json')
    if target.exists() or (session / (name + '.sql')).exists():
        raise FileExistsError('Use a new query name')
    payload = {'name': name, 'sql': sql, 'source_tables': tables,
        'catalog_sha256': SESSION.digest(catalog), 'created_at': SESSION.now()}
    # Atomic publish prevents the live session from seeing a partial JSON file.
    SESSION.write_json(target, payload)
    print('Queued', name, 'using discovered tables:', ', '.join(tables))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session', required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--sql-file', required=True)
    parser.add_argument('--tables', nargs='+', required=True)
    args = parser.parse_args()
    queue(args.session, args.name, args.sql_file, args.tables)
