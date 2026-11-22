# Current offline continuation - November 22, 2026

Saved quarterly CIZ data are verified through **September 30, 2026**. November 2 was the request cutoff, not actual source coverage. Do not splice Yahoo observations into CRSP or require another login for saved-data verification, coverage manifests, review or design. See [offline receipt and coverage](../reports/financial_readiness_2026-11-22.md), [XOM evidence](../reports/xom_identity_2026-11-22.md) and [return proposal](RETURN_EXPERIMENT_PROPOSAL.md). Earlier login/extension instructions below are conditional future retrieval steps, not current blockers to offline work. XOM remains excluded pending explicit dated successor/text policy approval.


# WRDS integration runbook

Scope: the existing 12 selected companies, January 1, 2014 through November 2,
2026 inclusive, limited by actual entitlements and provider coverage. This work
does not authorize predictions, new loss comparisons, text admission, or GPU jobs.

## Interactive authentication

Use the CPU environment. The optional dependency is pinned to the official
`wrds==3.5.0` package; install with `.\.venv\Scripts\python.exe -m pip install wrds==3.5.0`.
Version 3.5.0 requires pandas below 2.3; the sprint installed pandas 2.2.3 and ran
the project suite after the change. The GPU environment is untouched.

From the project directory, run in your own PowerShell terminal:

```powershell
.\.venv\Scripts\python.exe scripts/wrds_session.py --output data/market/wrds_2026-11-19_v1 --serve-seconds 1100
```

Enter credentials only at the terminal prompts and complete WRDS/Duo MFA. No
password arguments, environment-variable dumps, screenshots of secrets, or chat
credentials. Password input fails if terminal echo suppression is unavailable.
The wrapper disables credential persistence and the package's fallback credential
prompts. That narrow override targets the installed 3.5.0 implementation and must
be rechecked before upgrading WRDS. Errors save only exception classes. No
connection URL or traceback is printed. The session uses TLS, a 120-second connect
timeout, a 90-second statement timeout, and server-side default read-only mode.

Every invocation needs a new output directory. After discovery the same logged-in
session waits for sequential requests for up to the specified duration. Ctrl+C or
creating a file named `STOP` inside the session output closes it. No background
collector is installed. If authentication fails, restart with a new versioned
directory; retain the stopped manifest.

Official implementation references: [Wharton WRDS package](https://github.com/wharton/wrds)
and [connection source](https://github.com/wharton/wrds/blob/main/wrds/sql.py).

## Discover before querying financial data

The session saves the official accessible library list, a catalog of tables with
schema/table privilege flags, and column names/types/descriptions for accessible
CRSP, Compustat and Fama/French-related schemas. Product names and catalog grants
alone do not prove a specific table can be queried. Record successful bounded
queries as access evidence. Failed requests remain failures; never bypass a block.

Inspect `catalog_tables.csv`, `catalog_columns.csv`, and `accessible_libraries.json`.
Choose actual accessible tables and fields. Do not assume `crsp.dsf`, `stocknames`,
or any other legacy alias exists. Distinguish annual/monthly update products,
friendly views, sample products, daily versus monthly observations, and CIZ versus
legacy SIZ. Retrieve metadata/flag definitions and provider date coverage for the
chosen products. Coverage must be observed; November 2026 availability is not
promised by the query end date.

Write each SELECT to an ignored local SQL file and queue it only after inspection:

```powershell
.\.venv\Scripts\python.exe scripts/queue_wrds_query.py --session data/market/wrds_2026-11-19_v1 --name 010_identity --sql-file data/market/identity_query.sql --tables ACTUAL_SCHEMA.ACTUAL_TABLE
```

The placeholders above are intentionally not runnable source names. The queue
helper verifies the catalog hash and SELECT privileges for every declared table.
Its source list is provenance metadata; inspect SQL to ensure the list is complete.
Publish requests atomically. The terminal session processes them sequentially.

Each query keeps SQL text/hash, request source-table metadata, UTC start/completion
timestamps, wall time, raw COPY output/hash and status. COPY uses UTF-8 CSV and
`\N` for server NULL. Keep original fields, flags and sentinels unchanged. These
are exact PostgreSQL query-result bytes, not original CRSP delivery files. If WRDS
has already collapsed SAS special missings into SQL NULL, those distinctions cannot
be reconstructed; document that limitation rather than inventing missing codes.
Failed COPY output is preserved as `.csv.partial` and is never admitted as complete.

## Identity and retrieval gates

Prepare the local filing identity packet without network or text admission:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_wrds_cohort.py --output data/market/wrds_preparation_2026-11-19_v2
```

The sprint already produced v1. Preparation verifies the original pilot filing and
submissions hashes and writes 12 unresolved mapping records. It assigns no PERMNO.
Use CIK/name evidence to connect filing entities to company records, then dated
company/security links and name/ticker/CUSIP/share-class history to permanent
securities. Ticker matching can discover candidates; it cannot resolve identity.
Retrieve all dated history for candidate PERMNOs, including competing classes and
old aliases. Review mergers, predecessor/successor cases, spin-offs and interval
conflicts. In particular, XOM's preserved pilot SEC ticker list is empty and its
predecessor/successor treatment is explicitly unresolved. Do not silently stitch
CIKs, companies or securities. The selected cohort is not historical S&P membership.

For each candidate security retrieve source daily records, full original return,
price/volume/identifier fields and flags for the requested date range; retain raw
rows even for unresolved mappings. Also query actual first/last dates and counts
for the source product and selected securities. Check schema/field definitions
before assigning total-return semantics or units.

The [WRDS CIZ webinar](https://wrds-www.wharton.upenn.edu/documents/2084/Webinar.pdf)
documents delisting observations in the CIZ main daily series. For documented CIZ
`dlyret`, do not add a separate `dlret`. Keep delisting flags. Legacy daily files
require separate event retrieval and an explicit effective-date/missingness
contract; the initial downstream builder deliberately blocks legacy input until
that implementation is supported. This restriction does not prevent preserving
legacy raw observations and metadata.

If accessible, separately retrieve daily market total returns and research factors,
with their actual source tables, date coverage, missingness, value/equal weighting,
dividend treatment, currency and units. Market excess return is not market total
return. Do not infer decimal versus percent from typical magnitudes. Preserve raw
units and document any derived conversion. Never substitute Yahoo for missing CRSP
coverage without an explicit separate proxy designation.

## Offline validation and downstream panel

`secstab.wrds_panel` requires a reviewed effective-dated mapping JSON, raw CSV and
contract JSON. Resolved entries need matching filing CIK, PERMNO, inclusive
`valid_from`/`valid_to`, reviewer/date, entity/security evidence file paths,
share-class decision and corporate-action review. Unresolved/excluded records
remain in the ledger. Evidence paths must have matching hashes in the contract.
Resolve intervals only from actual source history, not an assumed full date range.

The contract contains `format: CIZ`, `date_column` from the observed schema,
`return_column: dlyret`, `delisting_treatment: included_in_dlyret_no_addition`,
`units: decimal`, `definition_source`, inclusive `start`/`end`, `raw_sha256`,
`source_table`, `query_name`, `retrieval_manifest`, `retrieval_manifest_sha256`, and
`evidence_files` (path-to-SHA-256 mapping). Preserve a final retrieval manifest
snapshot after collection closes. The builder verifies complete query status,
original CSV path/hash, SQL hash and source-table provenance against that receipt;
partial or renamed query outputs cannot become downstream input. Source definitions
must support those assertions; passing the validator is not independent review.

```powershell
.\.venv\Scripts\python.exe -m secstab.wrds_panel --raw data/market/SESSION/daily.csv --mapping data/market/SESSION/reviewed_mapping.json --contract data/market/SESSION/return_contract.json --output data/market/wrds_panel_v1
```

Validation blocks duplicate security/date keys, invalid identifiers/dates, source
hash changes, CIK conflicts, overlapping company/security assignments, and dates
outside the request. It retains original source strings. Missing/non-numeric codes,
nonfinite values and returns below -1 are flagged and masked only in the derived
return column. Valid returns with absolute magnitude at least 0.5 are flagged and
retained, including -1; the threshold is a QA trigger, not an exclusion rule.

Outputs stay ignored: coverage CSV, quality flags, resolved panel if nonempty, and
manifest with hashes and source-to-resolved row counts. Unresolved-company coverage
rows count downstream rows, not all raw candidates. Check gaps against the chosen
source trading calendar and identifier intervals separately; bounds and observation
counts alone do not establish complete daily coverage. The manifest explicitly
marks calendar-gap validation pending until that source calendar check is supplied.

Yahoo reconciliation, if later authorized within integration scope, must use
resolved securities and overlapping dates and explain adjusted-price versus CRSP
total-return/corporate-action definitions. It is a data-quality comparison, not a
predictive experiment or an outcome-based sample-selection rule. No reconciliation
was performed while authentication remained pending.

Only code, tests and documentation enter Git. All catalogs, licensed observations,
mapping outputs, source snapshots, partial results and authentication artifacts
stay local under ignored paths; `.pgpass` and `pgpass.conf` are additionally ignored.

## Completed v2 collection and reproducible continuation

The authenticated November 19 continuation is documented in
[the retrieval report](../reports/wrds_retrieval_2026-11-19.md). Quarterly CIZ
retrieval succeeded; the newer monthly product denied effective access. Final
coverage is September 30, 2026, with 11 resolved issuers and XOM excluded pending
entity continuity review. The v2 session closed cleanly, and its raw outputs and
all failures remain untouched.

`queue_wrds_initial_panel.py` verifies observed columns, queues explicit source
tables, and retains all candidate raw fields. The executed quarterly command was:

```powershell
.\.venv\Scripts\python.exe scripts/queue_wrds_initial_panel.py --session data/market/wrds_2026-11-19_v2 --stock-schema crsp_q_stock --prefix 130_ --skip 010_company 020_comp_security 030_ccm 090_factors
```

This command is a receipt, not a resume command: its request names already exist.
New collections need new output directories and inspected entitlements. Preserve
failed attempts; separately entitled annual/quarterly products can be checked
without attempting to evade a denied monthly entitlement.

`validate_wrds_retrieval.py` consumes explicit local analyst decisions and validates
exact CIK, primary CCM links, CUSIPs, dated common-equity history and source hashes.
It adds source/XNYS calendar checks and output hashes. The executed final command:

```powershell
.\.venv\Scripts\python.exe scripts/validate_wrds_retrieval.py --session data/market/wrds_2026-11-19_v2 --decisions data/market/wrds_2026-11-19_v2/analyst_mapping_decisions.json --output data/market/wrds_validation_2026-11-19_v2
```

That output also already exists. The identity decisions are explicitly AI-assisted
integration review; passing them does not approve historical text or a financial
experiment. Integration QA is complete within observed source coverage; October 1
through November 2 and XOM continuity remain unresolved.
