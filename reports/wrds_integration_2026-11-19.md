# WRDS integration sprint: access pending

Status: transport and software verified; interactive account authentication pending.
No WRDS catalog or financial observations have been retrieved. WRDS/CRSP
entitlement, chosen source format, source date coverage, market returns and factors
are unverified. This is an honest incomplete coverage report, not a provider denial.

The machine reached `wrds-pgdata.wharton.upenn.edu:9737` in a credential-free TCP
check outside the terminal sandbox. The sandbox itself could not connect. A TCP
connection establishes transport only, not account authentication or CRSP access.

Installed official WRDS 3.5.0 in `.venv`, including its pandas 2.2.3 requirement
(previous CPU pandas: 3.1.1). `pip check` passed; the final required CPU suite passed
140 tests in 18.998 seconds after the final provenance gate. No GPU environment changes or GPU work.

| Filing company | Filing CIK | Security mapping | Retrieved financial rows | First/last date; missingness |
|---|---|---|---:|---|
| MSFT | 0000789019 | unresolved | 0 | unavailable |
| ORCL | 0001341439 | unresolved | 0 | unavailable |
| JPM | 0000019617 | unresolved | 0 | unavailable |
| BAC | 0000070858 | unresolved | 0 | unavailable |
| XOM | 0000034088 | unresolved; predecessor/successor review | 0 | unavailable |
| CVX | 0000093410 | unresolved | 0 | unavailable |
| JNJ | 0000200406 | unresolved | 0 | unavailable |
| MRK | 0000310158 | unresolved | 0 | unavailable |
| CAT | 0000018230 | unresolved | 0 | unavailable |
| DE | 0000315189 | unresolved | 0 | unavailable |
| WMT | 0000104169 | unresolved | 0 | unavailable |
| TGT | 0000027419 | unresolved | 0 | unavailable |

Zero retrieved rows means retrieval has not occurred; it does not mean these
companies have zero provider observations. No PERMNOs or security classes were
guessed. The original 12 filing entities agree with the configured CIKs. Verified
all 24 original filing/submissions hashes. Preserved ignored preparation packet:
`data/market/wrds_preparation_2026-11-19_v1/`. Its filing identity records and mapping
template remain explicitly unresolved. XOM has an empty preserved SEC ticker list;
current ticker aliases alone cannot establish historical issuer/security identity.

Implemented terminal-only login, official library/catalog discovery, a sequential
read-only query queue, exact server COPY-result preservation, SQL/result hashes,
UTC timestamps, partial-failure receipts and an offline CIZ panel validator.
Synthetic tests verify raw missing-code preservation, effective-date filtering,
duplicate/CIK/overlap rejection, evidence/catalog hash gates, extreme retention and
single counting of CIZ delisting returns. Synthetic test outputs are not financial
retrieval evidence. Legacy downstream assembly remains blocked pending documented
event-date treatment. Calendar-gap checks still require an actual source calendar.

The next required action is the user's terminal login and MFA using the command
in [the integration runbook](../docs/WRDS_INTEGRATION.md). Then inspect actual
accessible schemas, definitions and product dates; retrieve entity/security/link
histories; resolve source-supported dated mappings; retrieve January 2014 through
November 2, 2026 subject to coverage; and run raw/downstream QA. Market/factor units
must be documented from actual source definitions. No Yahoo reconciliation,
predictive experiment, financial loss comparison or historical text admission was
performed. Existing Yahoo and all prior research outputs remain unchanged.
