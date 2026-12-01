"""Queue the initial cohort retrieval using inspected CIZ/CCM/Compustat schemas.

Candidate retrieval is deliberately broader than resolved issuer assignments.
No security is admitted by ticker alone. Each selected table/column must exist in
the completed actual session catalog before any request is published.
"""
import argparse
import csv
import json
from pathlib import Path

from queue_wrds_query import queue


def initial(session, stock_schema, prefix='', skip=()):
    session = Path(session)
    universe = json.loads(Path('configs/universe.json').read_text(encoding='utf-8'))['companies']
    tickers = ','.join("'" + r['ticker'] + "'" for r in universe)
    ciks = ','.join("'" + str(int(r['cik'])) + "'" for r in universe)
    # Schema identifier is validated by observed columns, then used only as a quoted identifier.
    with (session / 'catalog_columns.csv').open(encoding='utf-8', newline='') as stream:
        columns = {(r['schema_name'], r['table_name'], r['column_name']) for r in csv.DictReader(stream)}
    required = {stock_schema: {'stkdlysecuritydata': ['permno', 'dlycaldt', 'dlyret', 'dlydelflg'],
        'stksecurityinfohist': ['permno', 'ticker', 'secinfostartdt', 'secinfoenddt'],
        'metaiteminfo': ['itemname', 'itemdef'], 'metaflagcoverage': ['filename', 'itemname'],
        'wrds_dailyindexret_query': ['dlycaldt', 'vwretd', 'ewretd']},
        'comp': {'company': ['gvkey', 'cik', 'conm'], 'security': ['gvkey', 'tic', 'cusip']},
        'crsp': {'ccmxpf_linktable': ['gvkey', 'lpermno', 'linkdt', 'linkenddt']},
        'ff': {'factors_daily': ['date', 'mktrf', 'rf']}}
    for schema, tables in required.items():
        for table, fields in tables.items():
            for field in fields:
                if (schema, table, field) not in columns:
                    raise ValueError(f'Absent observed schema field: {schema}.{table}.{field}')
    stock = '"' + stock_schema.replace('"', '""') + '"'
    company_where = f"ltrim(c.cik,'0') IN ({ciks})"
    candidates = f"""SELECT h.permno FROM {stock}.stksecurityinfohist h WHERE upper(trim(h.ticker)) IN ({tickers})
        UNION SELECT l.lpermno FROM crsp.ccmxpf_linktable l JOIN comp.company c ON c.gvkey=l.gvkey
        WHERE {company_where} AND l.lpermno IS NOT NULL"""
    tasks = [
        ('010_company', f'SELECT c.* FROM comp.company c WHERE {company_where} ORDER BY c.gvkey', ['comp.company']),
        ('020_comp_security', f"SELECT c.cik,c.conm,s.* FROM comp.security s JOIN comp.company c ON c.gvkey=s.gvkey WHERE {company_where} OR upper(trim(s.tic)) IN ({tickers}) ORDER BY s.gvkey,s.iid", ['comp.company','comp.security']),
        ('030_ccm', f'SELECT c.cik,c.conm,l.* FROM crsp.ccmxpf_linktable l JOIN comp.company c ON c.gvkey=l.gvkey WHERE {company_where} ORDER BY l.gvkey,l.linkdt,l.lpermno', ['crsp.ccmxpf_linktable','comp.company']),
        ('040_security_history', f'SELECT h.* FROM {stock}.stksecurityinfohist h WHERE h.permno IN ({candidates}) ORDER BY h.permno,h.secinfostartdt', [stock_schema+'.stksecurityinfohist','crsp.ccmxpf_linktable','comp.company']),
        ('050_daily_candidates', f"SELECT d.* FROM {stock}.stkdlysecuritydata d WHERE d.permno IN ({candidates}) AND d.dlycaldt BETWEEN DATE '2014-01-01' AND DATE '2026-11-02' ORDER BY d.permno,d.dlycaldt", [stock_schema+'.stkdlysecuritydata',stock_schema+'.stksecurityinfohist','crsp.ccmxpf_linktable','comp.company']),
        ('060_return_definitions', f"SELECT * FROM {stock}.metaiteminfo WHERE lower(itemname) IN ('dlyret','dlyretx','dlyreti','dlydelflg','dlyretmissflg','dlyretdurflg','dlydistretflg','dlytotret','secinfostartdt','secinfoenddt','shareclass','securitytype','securitysubtype','sharetype','issuertype','conditionaltype') ORDER BY itemname", [stock_schema+'.metaiteminfo']),
        ('070_flag_definitions', f"SELECT * FROM {stock}.metaflagcoverage WHERE lower(filename) IN ('stkdlysecuritydata','stksecurityinfohist') ORDER BY filename,itemname,flagvalue", [stock_schema+'.metaflagcoverage']),
        ('080_market', f"SELECT * FROM {stock}.wrds_dailyindexret_query WHERE dlycaldt BETWEEN DATE '2014-01-01' AND DATE '2026-11-02' ORDER BY dlycaldt", [stock_schema+'.wrds_dailyindexret_query']),
        ('090_factors', "SELECT * FROM ff.factors_daily WHERE date BETWEEN DATE '2014-01-01' AND DATE '2026-11-02' ORDER BY date", ['ff.factors_daily']),
        ('100_candidate_source_bounds', f'SELECT d.permno,min(d.dlycaldt) AS first_available,max(d.dlycaldt) AS last_available,count(*) AS observations FROM {stock}.stkdlysecuritydata d WHERE d.permno IN ({candidates}) GROUP BY d.permno ORDER BY d.permno', [stock_schema+'.stkdlysecuritydata',stock_schema+'.stksecurityinfohist','crsp.ccmxpf_linktable','comp.company']),
        ('110_market_factor_bounds', f"SELECT 'market' AS series,min(dlycaldt) AS first_available,max(dlycaldt) AS last_available,count(*) AS observations FROM {stock}.wrds_dailyindexret_query UNION ALL SELECT 'factors',min(date),max(date),count(*) FROM ff.factors_daily", [stock_schema+'.wrds_dailyindexret_query','ff.factors_daily']),
    ]
    sql_dir = session / 'sql_inputs'
    sql_dir.mkdir(exist_ok=True)
    for name, sql, tables in tasks:
        if name in skip:
            continue
        name = prefix + name
        path = sql_dir / (name + '.sql')
        if path.exists():
            raise FileExistsError(path)
        path.write_text(sql + '\n', encoding='utf-8')
        queue(session, name, path, tables)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session', required=True)
    parser.add_argument('--stock-schema', required=True)
    parser.add_argument('--prefix', default='')
    parser.add_argument('--skip', nargs='*', default=[])
    args = parser.parse_args()
    initial(args.session, args.stock_schema, args.prefix, args.skip)
