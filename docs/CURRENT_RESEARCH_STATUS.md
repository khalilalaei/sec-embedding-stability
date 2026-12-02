# Current research status and evidence ledger

Updated after the December CRSP pilot. Owner: Khalil Alaei. Independent UCLA research project.

## Current position

**The initial return pilot is complete. The project is now preparing an expanded historical cohort.** The desktop run reports 129 Item 1A filings embedded across six settings, 48 provisional annual stability comparisons, and eight matched CRSP forecasting models. The frozen return comparison contains 11 firms on each of 32 evaluation dates. Trailing-price-peer ridge had the lowest MSE. Its advantage over all six text arms survives every single-date omission. The complete [pilot report](../reports/crsp_return_pilot_results.md) records the numerical tables, sample, method, approvals, limitations and diagnostics.

The 129-document automated cross-check approved text for the exploratory pilot under its separate scope. The pre-pilot corpus receipt below is preserved as a historical milestone. The local tests, audit commit `29a4056`, and execution log commit `2009716` are researcher-reported desktop evidence. Those newer objects were absent from the remote branch history at documentation time. Licensed inputs and row-level outputs stay local.

The historical CRSP security and dated-link metadata are verified locally. The revised first 100 preliminary passes end at numeric-CIK rank 107 and retain 20 issuers that exited the eligible frame before the final formation. Ranks 47, 61, 69 and 101 cleared dated review. Rank 57 was excluded because the seven queued covered-bond 10-Ks omit Item 1A. Rank 87 is the sole blocker ahead of the cutoff. Its identity is resolved, but the first two formation dates lack a prior original 10-K under the current form and timing scope. If rank 87 qualifies, it would displace rank 107. Rank 108 is outside the revised cutoff and still has a nine-date gap before the successor's first original 10-K.

The revised provisional queue is complete. All 805 original 10-K primary HTML files and acceptance clocks were verified, including 98 filings before 2016. The base extractor and separate recovery review produced 749 Item 1A candidates across 97 issuers. Fifty-six filings remain logged as text exceptions, and ranks 29, 45 and 72 have no extracted section yet. The candidates cover 7,710 of 8,293 conditional issuer-formation assignments. Expanded filing availability, corpus QA and cohort admission remain pending. Expanded returns remain sealed. See the [expansion runbook](EXPANDED_CRSP_REPLICATION.md).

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
- **Zero currently qualified historical text inclusions and zero financial admissions** in the latest reported QA receipt. Sampling criteria remain incomplete.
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

1. Validate the retrieved historical security frame, CIK mappings and historical industry provenance. Apply feasibility-based inclusion and document all exclusions, including unresolved successor and exhibit cases.
2. Record expanded corpus QA coverage and the availability proxy and lag under the updated scope. Timestamp agreement supports the proxy without establishing public dissemination.
3. Freeze horizon, controls, chronology, eligible dates, dependence-aware uncertainty and multiplicity before scoring. The completed CRSP pilot dates are now inspected for the pilot firms.
4. Implement comparable volatility and covariance experiments after returns. Ownership and authorship arrangements remain to be documented if unresolved.

Current evidence is retrospective and conditional on the cohort, time window, information rules and model representations. It supports an exploratory comparison of forecast losses.
