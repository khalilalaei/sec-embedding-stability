# Financial readiness and offline verification - November 22, 2026

Faculty direction is incorporated in the [roadmap](../docs/THREE_WEEK_SPRINT.md) and [return experiment proposal](../docs/RETURN_EXPERIMENT_PROPOSAL.md). Returns are primary, volatility secondary, covariance a secondary extension. Model/processing robustness remains central. December 5 is a progress milestone and research continues next quarter. Exact previous plans were copied and hash-compared into `docs/history/*_superseded_2026-11-22.md`; historical rationale remains visible under explicit superseded notices.

## Verified saved state

Commit `363a6566c1f077e3fadc1d68230f8932b5f65b29` added the retrieval/validation workflow and report; licensed provider outputs are ignored local artifacts, not Git contents. This offline check links the saved artifacts to their saved manifests/contracts, not a claim that Git independently authenticates uncommitted provider bytes.

The builder verified all ten output hashes in `wrds_validation_2026-11-19_v2/output_hashes.json`, nine contract evidence files, the live retrieval receipt against the saved contract/snapshot, and all 16 completed query CSV and SQL hashes. Failed/deferred requests are preserved and are not called completed. Including historical metadata/header/source/text/map checks, **772 hash checks passed** (repeated references count as repeated checks, not distinct files).

The resolved panel remains **35,255 rows, 11 issuers, 3,205 sessions**, January 2, 2014 through **September 30, 2026**. All issuer date sets exactly match the saved CRSP market calendar, with no duplicate issuer dates. Original raw panel: 38,460 rows/12 securities, including 3,205 excluded XOM rows. Saved market and factor endpoint is September 30. The original requested November 2 endpoint is not actual coverage; the earlier validation documents 23 later requested XNYS sessions uncovered. Current offline work neither needs these dates nor another WRDS login. No Yahoo observations were spliced into CRSP; CIZ delisting treatment and raw fields are preserved.

## Coverage artifacts and meaning

Run from the repository root using explicit Windows PowerShell with `-NoProfile -File scripts/build_financial_coverage.ps1`. The command fails if the destination already exists; select a new version instead of overwriting. Output is restricted to ignored `data/market`.

- [Filing manifest](../data/market/filing_coverage_2026-11-22_v1/filing_coverage.csv): 143 unique accessions; 131 filings for 11 resolved companies; 12 XOM exclusions. Acceptance API and raw header timestamps, dated mapping intervals/evidence, source/text/map hashes, extraction/review state, conditional anchor, trailing/subsequent observation counts and exclusion reasons are explicit.
- [Summary](../data/market/filing_coverage_2026-11-22_v1/summary.json) and [verified inputs](../data/market/filing_coverage_2026-11-22_v1/verified_inputs.json) preserve the offline receipt. No licensed provider rows/mappings are added to Git.
- [Next human review batch](human_review_batch_2026-11-22.md): 23 blank-decision entries, deterministic earliest/latest filings per resolved issuer plus both JNJ referrals and earliest JPM recovered candidate, deduplicated. The prior 70-entry worksheet is preserved. Every source/header and local candidate/map link is supplied. This batch is not all required review and conveys no admission.

SHA-256 of the filing CSV: `4e4e29b7fbd32ccd264b60f0c56008def1d2cf18f1b3c9a37cc024634d9d4c10`; verified-input receipt: `65f4253b19c3759375dcdee9dcbf9cd3a8961623e27830076779f6251e5a05ca`.

Counts are **at each filing's conditional first source-session close strictly after its acceptance local date**, capped at trailing 252 and subsequent 21/63; full available counts are also recorded. They measure date coverage only, not computed returns or monthly experiment observations. Subsequent counts for unresolved XOM are zero because no resolved assignment is authorized, not because raw returns are missing. All 131 mapped filings have full 252 trailing and 21 subsequent sessions at that candidate anchor; 130 have full 63 subsequent sessions. MSFT accession `0001193125-26-323660` has only 43 subsequent sessions and is explicitly excluded from a complete 63-session label at that anchor. Future monthly formations still need their own complete-window check. The clock approximation is conditional on public-availability approval and uses the saved source calendar. All **143 texts remain pending; zero financial text admissions and zero outcome comparisons**.

The [XOM investigation](xom_identity_2026-11-22.md) documents authoritative July 2026 succession evidence and reconciles legal/trading dates with observed CIZ name/CUSIP changes. Legal succession is explained; dated mapping/text carryover approval remains open, so XOM stays excluded.

## Checks and remaining gates

The PowerShell integration check verifies unique joins, 143 ET/API clock agreements, next-session anchors and count boundaries, exclusion/admission invariants, all 23 blank review rows/local links, and no-overwrite behavior. Required Python suite was attempted with the existing CPU venv; its base interpreter under AppData is inaccessible to this session. The GPU venv has the same issue and `py -0p` finds no accessible installed Python. Prior 142-test success belongs to November 19, not this session. No Python source was modified; do not report that suite as passed today.

Remaining research decisions: human boundary/availability approvals and JNJ exhibit scope; XOM mapping policy; historical expanded selection frame and SIC provenance; inspection audit; faculty approval of proposed return target, splits, controls, seven-arm robustness and dependence plan; sample size adequate for inference. Environment access must be repaired before Python implementation/tests. No authentication is needed to review the prepared evidence.

**Exact next action:** human-review JNJ accessions `0000200406-15-000004` and `0000200406-16-000071` in the new batch, recording boundary/cleanup, exhibit-comparability and availability decisions plus reviewer/role/date. Then review the remaining batch and freeze the return configuration/expanded-universe ledger before outcome comparison.
