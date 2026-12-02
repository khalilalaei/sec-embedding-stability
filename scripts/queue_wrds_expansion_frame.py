"""Queue the historical CIZ security frame and candidate identity links.

Run against the completed discovery catalog of an authenticated WRDS session.
Outputs are licensed metadata and contain no daily returns or prediction losses.
"""
import argparse
import csv
import json
from pathlib import Path

from queue_wrds_query import SESSION, queue

START = "2016-01-01"
END = "2023-08-31"
SCHEMA = "crsp_q_stock"
HISTORY = f"{SCHEMA}.stksecurityinfohist"
CCM = "crsp.ccmxpf_linktable"
COMPANY = "comp.company"
REQUIRED = {
    HISTORY: {"permno", "secinfostartdt", "secinfoenddt", "securitytype",
              "securitysubtype", "sharetype", "issuertype", "cusip", "ticker"},
    CCM: {"gvkey", "lpermno", "linkdt", "linkenddt", "linkprim", "linktype"},
    COMPANY: {"gvkey", "cik", "conm"},
}


def requests():
    frame = f"""SELECT h.* FROM {HISTORY} h
WHERE h.secinfostartdt <= DATE '{END}'
  AND COALESCE(h.secinfoenddt, DATE '{END}') >= DATE '{START}'
  AND h.securitytype = 'EQTY'
  AND h.securitysubtype = 'COM'
  AND h.sharetype = 'NS'
  AND h.issuertype = 'CORP'"""
    return [
        ("210_historical_security_frame", f"{frame}\nORDER BY h.permno, h.secinfostartdt, h.secinfoenddt",
         [HISTORY]),
        ("220_candidate_identity_links", f"""WITH frame AS ({frame})
SELECT p.permno AS frame_permno, l.*, c.cik AS candidate_cik, c.conm AS candidate_name
FROM (SELECT DISTINCT permno FROM frame) p
LEFT JOIN {CCM} l
  ON l.lpermno = p.permno
  AND l.linkdt <= DATE '{END}'
  AND COALESCE(l.linkenddt, DATE '{END}') >= DATE '{START}'
LEFT JOIN {COMPANY} c ON c.gvkey = l.gvkey
ORDER BY p.permno, l.linkdt, l.linkenddt, l.gvkey, l.linkprim, l.linktype""",
         [HISTORY, CCM, COMPANY]),
    ]


def queue_expansion(session):
    session = session.resolve()
    root = Path(__file__).resolve().parents[1] / "data" / "market"
    if not session.is_relative_to(root):
        raise ValueError("Session must be under ignored data/market")
    manifest = json.loads((session / "manifest.json").read_text(encoding="utf-8"))
    catalog = session / "catalog_columns.csv"
    entry = next((row for row in manifest["queries"] if row["name"] == "catalog_columns"), None)
    if not entry or entry["status"] != "complete" or SESSION.digest(catalog) != entry["sha256"]:
        raise ValueError("Discovery column catalog is incomplete or changed")
    with catalog.open(encoding="utf-8", newline="") as stream:
        available = {
            (f"{row['schema_name']}.{row['table_name']}", row["column_name"])
            for row in csv.DictReader(stream)
        }
    missing = sorted(f"{table}.{name}" for table, fields in REQUIRED.items()
                     for name in fields if (table, name) not in available)
    if missing:
        raise ValueError("Missing catalog fields: " + ", ".join(missing))
    sql_dir = session / "sql_inputs"
    sql_dir.mkdir(exist_ok=True)
    for name, sql, tables in requests():
        path = sql_dir / f"{name}.sql"
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(sql + "\n")
        queue(session, name, path, tables)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", required=True, type=Path)
    queue_expansion(parser.parse_args().session)


if __name__ == "__main__":
    main()
