"""Interactive, read-only WRDS session; credentials never enter saved artifacts.

Run in a real terminal. Catalogs and queued SELECT results stay under ignored
data/market. A session waits for numbered JSON requests, permitting schema-led
retrieval without repeated authentication. SQL and PostgreSQL COPY bytes are kept.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from datetime import datetime, timezone
import warnings
from importlib.metadata import version

ROOT = Path(__file__).resolve().parents[1]


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def safe_sql(sql):
    # Read-only server session is the authoritative safeguard, not this check.
    if not re.match(r"^\s*(SELECT|WITH)\b", sql, re.I) or ";" in sql:
        raise ValueError("Requests must contain one SELECT/WITH without semicolons")
    return sql


CATALOG = """SELECT n.nspname AS schema_name, c.relname AS table_name,
 c.relkind, has_schema_privilege(n.oid,'USAGE') AS schema_usage,
 has_table_privilege(c.oid,'SELECT') AS select_privilege,
 obj_description(c.oid,'pg_class') AS description
 FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE c.relkind IN ('r','v','m','f','p')
 AND n.nspname NOT LIKE 'pg_%' AND n.nspname <> 'information_schema'
 AND has_schema_privilege(n.oid,'USAGE')
 ORDER BY 1,2"""

COLUMNS = """SELECT n.nspname AS schema_name, c.relname AS table_name,
 a.attname AS column_name, a.attnum AS ordinal_position,
 format_type(a.atttypid,a.atttypmod) AS data_type,
 col_description(c.oid,a.attnum) AS description
 FROM pg_catalog.pg_attribute a JOIN pg_catalog.pg_class c ON c.oid=a.attrelid
 JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE a.attnum>0 AND NOT a.attisdropped
 AND c.relkind IN ('r','v','m','f','p')
 AND (n.nspname ~* 'crsp|comp|^ff$|fama|french')
 AND has_schema_privilege(n.oid,'USAGE') AND has_table_privilege(c.oid,'SELECT')
 ORDER BY 1,2,4"""


def export_query(db, output, name, sql, manifest, request_metadata=None):
    if not re.fullmatch(r"[a-zA-Z0-9_]+", name):
        raise ValueError("Unsafe artifact name")
    sql = safe_sql(sql)
    query = output / (name + ".sql")
    target = output / (name + ".csv")
    if query.exists() or target.exists():
        raise FileExistsError(name)
    query.write_text(sql + "\n", encoding="utf-8")
    item = {"name": name, "started_at": now(), "sql_sha256": digest(query),
            "status": "started", "null_encoding": "\\N", "format": "PostgreSQL COPY CSV HEADER UTF8"}
    if request_metadata:
        item['request'] = request_metadata
    manifest["queries"].append(item)
    write_json(output / "manifest.json", manifest)
    partial = target.with_suffix(".csv.partial")
    started = time.monotonic()
    try:
        with db.connection.connection.driver_connection.cursor() as cursor:
            with partial.open("wb") as stream:
                cursor.copy_expert("COPY (" + sql + ") TO STDOUT WITH (FORMAT CSV, HEADER TRUE, NULL '\\N', ENCODING 'UTF8')", stream)
        partial.replace(target)
        item.update(status="complete", completed_at=now(), bytes=target.stat().st_size,
                    sha256=digest(target), elapsed_seconds=time.monotonic() - started)
    except Exception as exc:
        # Exception text can include connection URLs/usernames. Save class only.
        item.update(status="failed", completed_at=now(), error_type=type(exc).__name__,
                    elapsed_seconds=time.monotonic() - started)
        print(f"Query {name} failed ({type(exc).__name__}); preserved partial evidence.")
    write_json(output / "manifest.json", manifest)
    print(f"{name}: {item['status']}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--serve-seconds", type=int, default=1100)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if not output.is_relative_to(ROOT / "data" / "market"):
        parser.error("Output must be under ignored data/market")
    if output.exists():
        parser.error("Use a new output directory; existing evidence is never overwritten")
    if not sys.stdin.isatty():
        parser.error("Run interactively in your own terminal; no credentials via chat or pipes")
    import wrds
    class MemoryOnlyConnection(wrds.Connection):
        def create_pgpass_file(self):
            raise RuntimeError("Credential persistence disabled for this session")

        def _Connection__get_user_credentials(self):
            # Fail the first attempt without the package's fallback prompts,
            # which otherwise offer persistence and display a username default.
            raise PermissionError("Authentication failed; restart the terminal command")

    manifest = {"started_at": now(), "status": "awaiting_authentication", "wrds_version": version("wrds"),
                "requested_start": "2014-01-01", "requested_end": "2026-11-02",
                "queries": [], "licensed_data": True, "credentials_saved": False,
                "packages": {name: version(name) for name in ('wrds', 'pandas', 'sqlalchemy', 'psycopg2-binary')}}
    output.mkdir(parents=True)
    (output / "requests").mkdir()
    write_json(output / "manifest.json", manifest)
    db = None
    try:
        username = input("WRDS username (terminal only): ").strip()
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass("WRDS password (hidden; never saved): ")
        print("Connecting; complete your WRDS/Duo MFA if requested.", flush=True)
        db = MemoryOnlyConnection(wrds_username=username, wrds_password=password,
            wrds_hostname="wrds-pgdata.wharton.upenn.edu", verbose=False,
            wrds_connect_args={"sslmode": "require", "connect_timeout": 120,
                "application_name": "secstab_readonly_integration",
                "options": "-c default_transaction_read_only=on -c statement_timeout=90000"})
        del password, username
        manifest.update(status="connected", connected_at=now())
        write_json(output / 'accessible_libraries.json', {'libraries': db.list_libraries(),
            'method': 'official wrds.Connection.load_library_list', 'retrieved_at': now()})
        manifest['libraries_sha256'] = digest(output / 'accessible_libraries.json')
        write_json(output / "manifest.json", manifest)
        export_query(db, output, "catalog_tables", CATALOG, manifest)
        export_query(db, output, "catalog_columns", COLUMNS, manifest)
        print("Discovery saved. Waiting for schema-led read-only requests; Ctrl+C closes safely.", flush=True)
        deadline = time.monotonic() + args.serve_seconds
        handled = set()
        while time.monotonic() < deadline and not (output / "STOP").exists():
            for request in sorted((output / "requests").glob("*.json")):
                if request.name in handled:
                    continue
                handled.add(request.name)
                payload = json.loads(request.read_text(encoding="utf-8"))
                export_query(db, output, payload["name"], payload["sql"], manifest,
                    {key: value for key, value in payload.items() if key != 'sql'})
            time.sleep(2)
        manifest["status"] = "closed"
    except (Exception, KeyboardInterrupt) as exc:
        manifest.update(status="stopped", error_type=type(exc).__name__)
        print(f"Session stopped ({type(exc).__name__}). No error text or credentials saved.", flush=True)
    finally:
        if db is not None:
            try:
                db.close()
            except Exception as exc:
                manifest['close_error_type'] = type(exc).__name__
        manifest["ended_at"] = now()
        write_json(output / "manifest.json", manifest)


if __name__ == "__main__":
    main()
