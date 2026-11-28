# Current research status and evidence ledger

Updated November 27, 2026. Owner: Khalil Alaei. Independent UCLA research project.

## Evidence levels and synchronization

This update separates (A) artifacts already present in GitHub at commit `73c1dfc0f38e6e6442ebcfdcd625441e24771bc7`, (B) later local execution reports supplied by the researcher, and (C) planned work. It does not manufacture missing local files or rerun experiments.

At documentation refresh, GitHub exposed only `main`; the local sprint branch and commit `569ac4a` were not available remotely. The local code, logs, QA receipts and review records must be pushed before a fresh clone reproduces the later work. Local Windows paths in chat are not GitHub artifact links.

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

## B. Later completed work reported from local execution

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

- Desktop RTX 3070 verified with 8 GB VRAM, Python 3.11.9 and CUDA execution.
- Resumable GPU inference at an enforced 100 W cap, float32, batch size 1 and two CPU threads.
- Complete MSFT pilot E5 run: 82 chunks, 16 reused and 66 newly encoded; new inference 0.832 s, total completion 31.412 s. Sampled maxima: 51.76 W, 49.03 C; 1,413 MiB total GPU memory, 433.01 MiB CUDA peak allocated.
- A short checkpoint does not establish sustained performance or electrical safety.
- Python sandbox-access issue resolved without dependency changes; both environments' pip checks passed.
- Latest reported suite: **157 tests passed in 18.986 seconds**. This was run locally, not rerun as part of this documentation refresh.

### Local commit / artifact locator

These short SHAs were supplied by the local session and are not yet resolvable GitHub links:

| Commit | Reported milestone |
| --- | --- |
| e3271a9, 9521a16 | Source batch and extraction QA repairs |
| 55fcbac | Small power-capped checkpoint |
| fdd72a4 | Complete MSFT E5 document |
| 9a81a9f | WRDS integration preparation |
| 363a656 | CRSP retrieval and validation |
| 0f75a19 | Return-first roadmap and coverage manifest |
| 359271e | Environment restoration and focused review packet |
| b0f0665 | Scoped JPM 2015 author review |
| aaf8959 | Five-review evidence and timing analysis |
| 569ac4a | Sampling policy and current corpus QA audit |

Expected local reports include `reports/wrds_retrieval_2026-11-19.md`, `reports/pilot_document_100w_2026-11-14.md`, `docs/LOCAL_EXECUTION_LOG.md`, `docs/CORPUS_QA_POLICY.md` and versioned review/QA receipts. Their contents have not been fetched remotely during this update.

## C. Approved direction and unexecuted work

The researcher reported faculty guidance to prioritize returns, keep volatility/covariance secondary, and continue into next quarter. No final target, split, authorship agreement or completed manuscript is inferred.

The researcher explicitly reported not entering the latest processing prompt. Therefore:
- 129-document historical inference is **not started / not confirmed complete**.
- Expanded historical stability is not complete.
- New CRSP return, volatility and covariance outcome experiments have not run.
- Expansion beyond the original 12 requested companies has not occurred.
- 50–100 firms over roughly eight years is a planning scope, not a completed dataset or fixed research standard.

Next authorized processing task: compute provisional embeddings for the 129 in-scope candidates, starting E5/192 then BGE/Qwen after validation, preserving qualification labels and excluding unresolved cases. Computation must not silently promote data to financial eligibility. See [roadmap](RESEARCH_ROADMAP.md).

## Remaining decisions

1. Corpus sampling coverage/qualification criteria and targeted exception treatment.
2. Acceptance timestamp as availability proxy, timezone evidence and lag convention; numerical agreement alone is not dissemination certification.
3. JNJ exhibit inclusion policy and XOM dated mapping/carryover policy, if these cases are to be included.
4. Return target/horizon, controls, feature construction, chronology, dependence-aware uncertainty and multiple-testing treatment.
5. Historical universe/industry provenance, selection rule and survivorship limitations.
6. Design freeze before new outcome comparisons; past-only learned preprocessing.
7. Ownership/authorship expectations if not yet agreed.

Unknown model training cutoffs remain unknown. Historic financial evaluation is retrospective; no investable forecasting, financial superiority, publication or institutional certification is claimed.
