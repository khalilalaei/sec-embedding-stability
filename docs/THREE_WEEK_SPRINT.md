> **Navigation update — December 1, 2026:** [RESEARCH_ROADMAP.md](RESEARCH_ROADMAP.md) is the concise current roadmap and [CURRENT_RESEARCH_STATUS.md](CURRENT_RESEARCH_STATUS.md) tracks evidence. The amendments and original plan below remain preserved. The next authorized processing task is provisional historical embeddings with truthful pending-QA labels; no financial outcomes are authorized by this integration.

# Research roadmap: December progress milestone and next quarter

**QA amendment:** project-owner-authorized [sampling policy](CORPUS_QA_POLICY.md) replaces blanket individual review with every-candidate automated checks, targeted anomalies and reproducible issuer/year/method sample coverage. No faculty endorsement. Continue offline preparation without JNJ exhibits/XOM and preserve review labels. Text QA and [proposed acceptance availability](ACCEPTANCE_AVAILABILITY_PROPOSAL.md) are separate; no outcome comparisons until remaining gates. This supersedes conflicting review/next-action wording below; prior file archived in history/pre_sampling_qa_2026-11-22.

Updated November 22, 2026 under faculty direction. **Returns are the primary financial outcome. Volatility is secondary; covariance/correlation is a secondary extension. Robustness across embedding models and processing choices remains central. Research continues next quarter. December 5 is a progress milestone, not a final-paper deadline.**

The [return experiment proposal](RETURN_EXPERIMENT_PROPOSAL.md) supersedes the old risk-first experiment hierarchy, multiplicity plan and rushed evaluation schedule. Previous plans are preserved verbatim in [history](history/THREE_WEEK_SPRINT_superseded_2026-11-22.md) and below; none is evidence of completed work.

| Gate | Work | Completion evidence |
|---|---|---|
| Before December 5 | Verify saved WRDS evidence; document the September 30 endpoint; join inventory, dated mappings and pending text; prepare focused source-linked review and return design | Offline verification receipt, 143-filing manifest, blank review batch, proposed protocol and unresolved decisions |
| December 5 progress discussion | Present sample flow, source/identity exceptions, measured compute feasibility and model/processing robustness design | Progress memo with completed/pending counts; faculty choices on review scope, universe and inspection audit; no requirement for financial results or a final paper |
| Next quarter, gate 1 | Complete human boundary/availability review, resolve identity exceptions, freeze expanded universe and inspected-period ledger | Signed review records, approved dated links, archived selection frame and frozen configuration |
| Next quarter, gate 2 | Implement and synthetically test time-varying filing selection, training-only transforms, chronological purge and dependence-aware evaluation; checkpoint admitted-text embeddings | Timing/leakage tests, input hashes, common arm coverage and reproducible configuration |
| Next quarter, gate 3 | Only after gates, run the locked return experiment and robustness grid; assess secondary volatility; consider covariance extension | Every arm including null/adverse results, uncertainty and limitations; paper schedule agreed separately |

Do not extend CRSP with Yahoo. October-November coverage is unnecessary for current offline feasibility/design work. The 11 resolved companies support pipeline feasibility, not a representative universe or adequately powered confirmatory study. All 143 historical candidates remain pending financial admission. No outcome comparisons are authorized by this update.

## Superseded November 14 sprint (historical text)

# Three-week research sprint

Revised November 14, 2026 after the user set a three-week deadline. Target date: **December 5, 2026**. This replaces the earlier broad 4-8 week scheduling assumption for the immediate deliverable; it does not retrospectively turn planning targets into completed evidence.

## Deliverable and scope

Aim for a defensible, reproducible undergraduate empirical research draft with a precise question, an expanded panel, strong controls, uncertainty, a separately locked evaluation and an honest limitations section. Publication acceptance and positive financial results are not guaranteed.

Primary question: how do model/chunk choices change SEC-text peer groups and the financial conclusions of a fixed covariance/risk task, after controlling for price information, industry and similarity-score level?

Keep the existing three pinned neural families, 192/320 chunk contrasts and TF-IDF. Prioritize executing the pipeline and expanding valid observations over adding more models or tasks. Expected hardware is a desktop i9/RTX 3070; confirm its actual VRAM and benchmark before estimating inference wall time.

**Operational target:** 50-100 companies over roughly 8 years, about 400-800 annual sections before exclusions. A 100-company panel is the preferred target; 50 is a scope fallback if a measured data/compute constraint demands it, not a universal research threshold. A larger 100-200 company / ten-year study remains an extension. Do not claim S&P 500 coverage without historical membership evidence. If WRDS remains unavailable, a precisely defined surviving-company cohort can support a narrower conditional retrospective question; label that limitation.

## Calendar and measurable gates

| Days | Work | Exit evidence |
|---|---|---|
| 1-3 | Run the 143-filing source/extraction batch; review flags; benchmark representative documents; write and commit expanded protocol | Source hashes, candidate/exclusion counts, stratified human QA list, measured GPU chunks/sec and VRAM; exact cohort/split/metrics frozen before new loss evaluation |
| 4-9 | Expand to the prespecified 50-100 company cohort; obtain return/identity/industry data; cache common chunks; execute embedding batches | Complete sample-flow ledger, missingness/identifier policy, time-eligible document panel, versioned checkpointed model outputs |
| 10-15 | Evaluate fixed peer/risk contrasts and controls; dependence-aware uncertainty; investigate data exceptions without selecting favorable outcomes | All prespecified results and failures, covariance/portfolio loss panels, industry and text-free controls, date/firm dependence treatment |
| 16-21 | Run the locked evaluation once; reproduce; faculty/independent review; write research draft and figures | Reproduction receipt, report/poster or working-paper draft, limitations and negative findings, appendix and source/experiment references |

Daily progress is measured by source and section counts, reviewed exceptions, successful model jobs, evaluated decision dates and finished figures--not number of chat messages or tests alone. If a gate slips, reduce breadth/secondary tasks transparently and keep scientific validity. Do not rush a full-universe claim.

## Scientific deadline constraints

The current three financial windows and all inspected 2024-2026 data are development evidence. No improvement found by further adapting to those windows is fresh validation. Before running expanded outcomes, define a separately uninspected evaluation panel and lock its methodology. Historic experiments with postdated or unknown-cutoff models remain retrospective. A newly frozen 21-session prospective test cannot be assumed complete inside three calendar weeks; it may be registered as a continuation, not fabricated into the deadline report.

Current results already show important adverse/null evidence: high rank agreement can coexist with peer changes; raw cosine risk targets fail against price-only in three blocks; calibrated covariance gains do not survive the stronger diagonal control. The expanded study can establish how robust that conclusion is; a positive text signal is not required.

## Execution changes now

1. A local Codex session owns terminal execution on the computer containing the data/GPU. This chat can continue research review through the repository; it does not automatically gain the local terminal or inherit local sessions.
2. Source/extraction is one resumable batch: python -m secstab.history_corpus. It reuses verified pilot source bytes, downloads remaining primary documents, writes candidates/maps, and queues extraction flags without stopping the whole batch for a boundary failure. Network/integrity failures stop safely; --resume preserves progress. Candidates are not automatically admitted.
3. Cache shared chunks once per corpus/tokenizer revision/budget before large inference. Existing cli.embed recomputes chunk boundaries per run; that is an explicit scaling task, not already optimized behavior.
4. Batch GPU inputs efficiently, preserve document aggregation/order, checkpoint each document/job, and benchmark on the actual device. Do not infer runtime from peak GPU specifications.
5. Implement the expanded time-varying financial panel: correct security order and latest permitted filing at each decision, with past-only TF-IDF/calibration. Current 12-company financial scripts use a static pilot corpus and must not be reused blindly as a longitudinal backtest.
6. Reserve time for stratified independent human boundary review and all flagged/excluded cases. Machine success is not human audit.

## Resource dependencies

GPU throughput helps inference; historical return/security/industry data, QA and scientific design remain critical. Work on source processing and software while access requests are pending. Do not purchase cloud compute or change external accounts without a specific user instruction. Package jobs so they can move to faculty-sponsored computing if benchmarked local capacity is inadequate.
