# Current research status and evidence ledger

Updated December 3, 2026. Owner: Khalil Alaei. Independent UCLA research project.

## Completed pilot

The desktop run embedded 129 Item 1A filings across six settings and completed 48 annual stability comparisons. At 192 tokens, BGE and Qwen had mean Spearman similarity-rank agreement of 0.971 and mean top-two peer retention of 74.7%, weighting each year equally. The frozen return pilot scored eight matched ridge models on 352 firm-dates across 11 firms and 32 dates. Trailing-price-peer ridge had the lowest mean MSE and its lead over all six text settings survived each single-date omission. See the [pilot report](../reports/crsp_return_pilot_results.md) for methods, limitations and diagnostics.

The 129-document automated cross-check qualified the text for the exploratory pilot under its separate audit scope. The pre-pilot corpus receipt below is retained as a historical milestone.

## Current position: expanded corpus QA and coverage

The desktop run completed four WRDS metadata exports and verified the SQL and export hashes. The candidate frame contains 7,438 distinct eligible securities from January 2016 to August 2023 and 7,198 candidate issuer CIKs with dated primary links. The provisional 100-issuer shortlist currently ends at rank 107 and retains 21 issuers that exited eligibility before the final formation date. Rank 87 is the remaining unresolved candidate ahead of the cutoff. Its identity is corroborated and its first two formation dates lack a prior original 10-K.

| Revised filing queue | Count |
| --- | ---: |
| Verified primary 10-K HTML | 805 |
| Downloaded in the revised run | 619 |
| Reused from verified cache | 186 |
| Item 1A candidates extracted by base parser | 710 |
| Additional candidates recovered in boundary review | 39 |
| Total Item 1A candidates | 749 |
| Issuers with at least one extracted section | 97 |
| Text exceptions | 56 |
| Filings still queued | 0 |

Ranks 29, 45 and 72 have no extracted Item 1A section. The covered-bond registrant at rank 57 was excluded after all seven queued filings explicitly omitted Item 1A. For one accession with an unavailable raw header, the SEC filing detail corroborated the acceptance clock. First public dissemination remains unverified and the expanded-study timing proxy awaits approval.

The next desktop task is to audit the extracted text against the verified source HTML, measure how filing and timing gaps affect usable firm-dates, and benchmark resumable embedding throughput on a representative batch. Use the [expansion runbook](EXPANDED_CRSP_REPLICATION.md). The shortlist and text counts precede expanded corpus qualification. Expanded outcomes remain sealed.

These counts, the matching frozen pilot checksum, and **182 passing tests** are from desktop commit `47d26e7` and its local execution report. GitHub's documentation records the results while the newer implementation commits and underlying licensed evidence remain on the desktop. See [local synchronization](SYNC_LOCAL_PROGRESS.md).

## December 1 integration baseline

The local sprint through `569ac4a3bfce09e8c83d7ef3eb683423a3806af1` is now pushed and integrated with main's documentation. Code, curated receipts, scoped review records and execution logs are inspectable remotely. Original ignored sources, CRSP rows and full model outputs remain on the user's computer; publishing reports is not a fresh independent audit of those raw data.

During integration, all 226 downloaded sprint files matched GitHub blob hashes. The source snapshot passed **153 tests in 7.964 seconds** under Linux/Python 3.12 with the source directory on PYTHONPATH. The existing local Windows receipt reports **157 tests in 18.986 seconds**. Preserve both results; the count difference remains unexplained and the older 157 must not be presented as independently reproduced here. GPU inference and PowerShell runtime checks were not rerun. See [integration report](../reports/github_integration_2026-12-01.md).

## A. Remotely inspectable completed pilot

- Independent pipeline for 12 deliberately selected companies: MSFT, ORCL, JPM, BAC, XOM, CVX, JNJ, MRK, CAT, DE, WMT, TGT.
- Original 10-K Item 1A sources, provenance and extraction audit for the pilot.
- Pinned E5/BGE/Qwen representations at 192 and 320 total-token budgets; TF–IDF lexical baseline.
- Matched full-section chunk coverage and documented aggregation, with per-run manifests.
- Spearman similarity-rank correlation, top-k overlap/Jaccard, ranking margins and changed peers.
- E5 CPU/GPU-environment diagnostic; package environments differ, so this is not a strictly isolated hardware experiment.
- Complete chunk sensitivity: 3/12 changed peer sets for E5, 2/12 BGE, 1/12 Qwen.
- Neural-family Spearman correlations 0.9683–0.9839; retained directed top-2 memberships 19–21 of 24.
- Exploratory k=1,2,3,5 sensitivity; original k=2 remains primary.
- Yahoo proxy return audit, retrospective risk snapshot and three subsequent-window risk diagnostics.
- Post-inspection training-only calibration extension and text-free controls; no fresh validation claim.
- Audited 143-filing metadata/header inventory and initial resumable historical source/extraction implementation.

Evidence:
- [Pilot stability](../reports/pilot_stability_2026-11-03.md)
- [Frozen comparison table](../results/pilot_2026-11-03_complete/comparison_summary.csv)
- [Risk accuracy](../reports/risk_accuracy_2026-11-14.md)
- [Score-level controls](../reports/score_level_comparison_2026-11-14.md)
- [Calibration](../reports/risk_calibration_2026-11-14.md)
- [Inventory audit](../reports/history_inventory_audit_2026-11-14.md)
- [Header audit](../reports/history_headers_audit_2026-11-14.md)

The three risk windows contain only 63 evaluation dates. None of the primary calibrated representations beat the text-free diagonal target on aggregate portfolio/covariance loss. This is a small exploratory finding, not proof that text is universally uninformative.

## B. Historical data and engineering: committed execution reports

### Source processing and quality control

- 143 original filing sources preserved: 131 downloaded, 12 hash-verified cached sources reused.
- V1: 139 extraction candidates/four exceptions. V2: 141 candidates/two exceptions; recovered JPM headings and corrected BAC footers, MSFT running headers and numeric-character references.
- Later QA audit reports 143 candidate records, including the two separately handled JNJ exhibit cases. Do not confuse those records with 143 qualified primary Item 1A sections.
- Latest audit: 143 automated-check passes; 12 XOM mapping exclusions and two unresolved JNJ exhibit exclusions; **129 in-scope candidates**.
- Six filings have scoped human-author review: JPM 2015 plus CVX, TGT, DE, WMT and BAC 2015. The five-filing statement was recorded verbatim; do not infer unreported checks.
- The other 123 in-scope candidates are automated-only. AI-assisted inspection of 52 samples is distinct from human review; overlapping queues are not additive counts.
- The November sampling QA receipt recorded **zero qualified historical text inclusions and zero financial admissions**. The later automated qualification applied to the exploratory return pilot only.
- A sampling-based QA policy now documents every-candidate checks, targeted exceptions, scoped samples, quarantine/recheck and accurate review labels. The local policy selected 11 further reviews under issuer/year/method coverage criteria; this is a policy-derived requirement, not a universal scientific minimum or faculty endorsement.

### WRDS / CRSP

| Output | Rows |
| --- | ---: |
| Daily observations for 12 candidate securities | 38,460 |
| Resolved daily panel for 11 issuers | 35,255 |
| Market-return observations | 3,205 |
| Daily-factor observations | 3,205 |

Coverage: **2014-01-02–2026-09-30**. The quarterly-updated product contains daily data. The local validation reported no duplicate keys, missing returns or gaps in the available calendar. XOM remains excluded pending dated entity/successor mapping; raw rows are retained.

There are 23 requested sessions through November 2 outside available coverage; monthly-product access was denied. The missing tail is not filled with Yahoo returns. Licensed query outputs stay ignored.

143-filing coverage manifest: 131 mapped filings, 12 XOM exclusions. Offline preparation reports 1,012 conditional month-end slots, of which 999 pass the candidate/calendar/mapping-window checks; 13 early JNJ slots remain empty. These are conditional slots, not eligible observations, independent samples, or model results.

### Execution

The newly published report also confirms complete BGE and Qwen runs on the same MSFT section, 82 shared chunks each, at 192 total tokens and 100 W. BGE full process time was 25.509 s; Qwen 31.090 s. Sampled maxima were 51.38/75.50 W and 1,395/3,391 MiB respectively. These one-document timings do not establish corpus-scale throughput. Native pooling/prefix semantics and no-inference complete resume were checked. [Detailed report](../reports/pilot_bge_qwen_100w_2026-11-14.md).

- Desktop RTX 3070 verified with 8 GB VRAM, Python 3.11.9 and CUDA execution.
- Resumable GPU inference at an enforced 100 W cap, float32, batch size 1 and two CPU threads.
- Complete MSFT pilot E5 run: 82 chunks, 16 reused and 66 newly encoded; new inference 0.832 s, total completion 31.412 s. Sampled maxima: 51.76 W, 49.03 C; 1,413 MiB total GPU memory, 433.01 MiB CUDA peak allocated.
- A short checkpoint does not establish sustained performance or electrical safety.
- Python sandbox-access issue resolved without dependency changes; both environments' pip checks passed.
- Historical Windows suite: **157 tests passed in 18.986 seconds**, as recorded in the QA receipt. Integration verification separately reproduced **153 passing tests** from the pushed snapshot; see the evidence-level note above.

### Commit / artifact locator

These execution commits are now reachable from GitHub history:

| Commit | Reported milestone |
| --- | --- |
| [e3271a9](https://github.com/khalilalaei/sec-embedding-stability/commit/e3271a9), [9521a16](https://github.com/khalilalaei/sec-embedding-stability/commit/9521a16) | Source batch and extraction QA repairs |
| [55fcbac](https://github.com/khalilalaei/sec-embedding-stability/commit/55fcbac) | Small power-capped checkpoint |
| [fdd72a4](https://github.com/khalilalaei/sec-embedding-stability/commit/fdd72a4) | Complete MSFT E5 document |
| [9a81a9f](https://github.com/khalilalaei/sec-embedding-stability/commit/9a81a9f) | WRDS integration preparation |
| [363a656](https://github.com/khalilalaei/sec-embedding-stability/commit/363a656) | CRSP retrieval and validation |
| [0f75a19](https://github.com/khalilalaei/sec-embedding-stability/commit/0f75a19) | Return-first roadmap and coverage manifest |
| [359271e](https://github.com/khalilalaei/sec-embedding-stability/commit/359271e) | Environment restoration and focused review packet |
| [b0f0665](https://github.com/khalilalaei/sec-embedding-stability/commit/b0f0665) | Scoped JPM 2015 author review |
| [aaf8959](https://github.com/khalilalaei/sec-embedding-stability/commit/aaf8959) | Five-review evidence and timing analysis |
| [569ac4a](https://github.com/khalilalaei/sec-embedding-stability/commit/569ac4a) | Sampling policy and current corpus QA audit |

Published evidence: [WRDS retrieval](../reports/wrds_retrieval_2026-11-19.md), [E5 document](../reports/pilot_document_100w_2026-11-14.md), [BGE/Qwen documents](../reports/pilot_bge_qwen_100w_2026-11-14.md), [execution log](LOCAL_EXECUTION_LOG.md), [QA policy](CORPUS_QA_POLICY.md), [final QA summary receipt](../results/sampling_qa_2026-11-22_v2/receipt.json), and [scoped review records](../results/human_review_2026-11-22/).

## Open decisions for the expanded study

1. Close the remaining cohort entry and filing-coverage cases and document industry provenance. Record formation-date coverage, exclusions, and any unresolved successor and exhibit cases.
2. Record expanded corpus QA coverage and the availability proxy and lag under the updated scope. Timestamp agreement supports the proxy without establishing public dissemination.
3. Freeze horizon, controls, chronology, eligible dates, dependence-aware uncertainty and multiplicity before scoring. The completed CRSP pilot dates are now inspected for the pilot firms.
4. Implement comparable volatility and covariance experiments after returns. Ownership and authorship arrangements remain to be documented if unresolved.

Current evidence is retrospective and conditional on the cohort, time window, information rules and model representations. It supports an exploratory comparison of forecast losses.
