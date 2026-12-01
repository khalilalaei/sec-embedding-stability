# WRDS initial historical retrieval

Completed account-authenticated retrieval in `data/market/wrds_2026-11-19_v2`.
Preserved all prior runs and failed queries. The session closed cleanly after
collection; no credentials or licensed query outputs enter Git.

## Verified access and coverage

Catalog SELECT flags did not establish effective entitlement: monthly-update
`crspm` CIZ history, returns, metadata and market queries failed with
`InsufficientPrivilege`. Those attempts remain recorded. Separate bounded reads
from `crsp`, `crsp_a_stock` and `crsp_q_stock` succeeded. Full retrieval used the
separately accessible quarterly product, not a workaround to access the denied
monthly product.

Observed source tables: `comp.company`, `comp.security`,
`crsp.ccmxpf_linktable`, `crsp_q_stock.stksecurityinfohist`,
`crsp_q_stock.stkdlysecuritydata`, `crsp_q_stock.metaiteminfo`,
`crsp_q_stock.metaflagcoverage`, `crsp_q_stock.wrds_dailyindexret_query`, and
`ff.factors_daily`. Actual column names/types/descriptions were inspected first.
The returns are CIZ: `dlycaldt`, `dlyret`, and original return/delisting flags.

Retrieved **38,460 daily rows for 12 candidate securities**, each with **3,205
observations from 2014-01-02 through 2026-09-30**. The requested end was November
2, 2026; the accessible quarterly stock/market and factor products stop September
30. The retrieved market source has overall dates 1925-12-31 through 2026-09-30;
factors have overall dates 1926-07-01 through 2026-09-30. Candidate-specific full
source bounds are preserved locally; these are not claims about denied products.

There are **23 requested XNYS sessions after September 30** without source data.
No Yahoo substitution, forward fill or implied completeness through November 2.

## Company coverage and mapping decisions

All rows below have the same observed dates stated above and zero missing
`dlyret` values. Counts refer to raw retrieved candidates; XOM is excluded from
the resolved panel.

| Company | Raw daily rows | Mapping disposition |
|---|---:|---|
| MSFT | 3,205 | resolved for integration |
| ORCL | 3,205 | resolved for integration |
| JPM | 3,205 | resolved for integration |
| BAC | 3,205 | resolved for integration |
| XOM | 3,205 | unresolved entity/successor case; excluded |
| CVX | 3,205 | resolved for integration |
| JNJ | 3,205 | resolved for integration |
| MRK | 3,205 | resolved for integration |
| CAT | 3,205 | resolved for integration |
| DE | 3,205 | resolved for integration |
| WMT | 3,205 | resolved for integration |
| TGT | 3,205 | resolved for integration |

The downstream panel contains **35,255 rows for 11 companies/securities**.
Resolution is AI-assisted data-integration review, not independent human review,
text admission or financial-evaluation approval. Explicit local decisions require
one exact filing-CIK/Compustat company match, a unique in-window primary CCM
LC/LU issue link, corroborating issue/CUSIP, and contiguous dated CIZ histories
showing corporate common equity. Primary issue selection follows the source link;
all 78 competing/current Compustat security records, 43 CCM records and 173 CIZ
history records are preserved. No ticker-only join is admitted. The source history
contains 18 candidate permanent identifiers; 12 have observations in this window.

XOM's original filing CIK has no exact match in the retrieved Compustat company
records. Ticker discovery instead returns a different current holding-company
CIK. CIZ changes the name and CUSIP on July 2, 2026 while retaining its permanent
security identifier. Those facts flag a continuity question; they do not establish
legal entity continuity or authorize stitching. All XOM returns remain raw-only
pending explicit predecessor/successor evidence and a dated issuer decision.

## Validation, definitions and provenance

- Zero duplicate security/date keys, invalid PERMNOs, missing/non-numeric returns,
  returns below -1, nonfinite returns, or absolute returns at least 0.5. The 0.5
  threshold is a review flag, not a deletion rule. No extremes were removed.
- All 12 candidate date sets exactly equal the 3,205 retrieved CRSP market trading
  dates: zero missing or extra dates within available coverage. The source calendar
  has no dates outside the independent XNYS calendar. Requested XNYS sessions total
  3,228, leaving the 23-session provider-coverage gap explicitly recorded.
- Every resolved row lies within its dated CCM/CIZ mapping intersection. Source
  return flags are retained: all observed missing flags are `NA` (source definition:
  Not Applicable), duration flags are D1-D4, and delisting flags are N. The numeric
  return fields are daily decimal total returns; 0.01 represents 1%.
- Retrieved **3,205 market rows** with no missing fields. Value/equal-weighted total
  and price returns are retained separately, along with source counts/values and
  S&P fields. Retrieved **3,205 factor rows** with no missing fields: market excess
  return (`mktrf`), SMB, HML, risk-free return (`rf`, source label references a
  one-month Treasury bill), and momentum (`umd`). Raw WRDS factor values are kept
  without a percent conversion. Decimal interpretation is supported by the official
  WRDS macro's direct use of these factors alongside CRSP returns, rather than
  inferred only from magnitudes. Market excess return is not market total return.
- CIZ delisting observations belong to the main series; no separate delisting
  return is added. Provider metadata and the [official WRDS CIZ macro](https://wrds-www.wharton.upenn.edu/pages/wrds-research/macros/run-an-event-study-ciz-format-macro/)
  support the definitions/treatment. The [WRDS CCM macro](https://wrds-www.wharton.upenn.edu/pages/wrds-research/macros/wrds-macro-ccm/)
  documents primary-link use with LC/LU links. No macro experiment was executed.
- Original COPY bytes, SQL, declared source tables, UTC times, hashes, successful
  and denied attempts, metadata definitions and all mapping decisions stay under
  ignored paths. Daily COPY took 92.437 seconds; full candidate source bounds took
  68.937 seconds. Explicit-ID fallback requests were deferred without execution
  after the original full query succeeded, preserving their request evidence.

Final local artifacts: `data/market/wrds_validation_2026-11-19_v2/coverage.csv`,
`validation_summary.json`, `reviewed_mapping.json`, `return_contract.json`,
`retrieval_manifest_snapshot.json`, `output_hashes.json`, and
`panel/resolved_panel.csv`. Earlier validation v1 is preserved. The final manifest
records completed source-calendar QA and the remaining requested-date gap.

Final CPU suite: **142 tests passed in 21.137 seconds**; actual source-backed
integration and final offline validation also completed. No predictive experiments,
new financial loss comparisons, Yahoo reconciliation, historical text admission or
GPU work ran. Existing Yahoo data is unchanged.

Remaining blockers: monthly-update entitlement or another explicitly authorized
documented source for October-November coverage; XOM successor/entity review;
independent scientific/source review and the existing frozen-design gates before
any financial evaluation. A future terminal connection must use a new directory:

```powershell
.\.venv\Scripts\python.exe scripts/wrds_session.py --output data/market/wrds_2026-11-19_v3 --serve-seconds 1100
```
