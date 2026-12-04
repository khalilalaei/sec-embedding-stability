# Research roadmap: robustness and financial outcomes

Current direction after the December CRSP pilot. This supersedes the immediate final-paper schedule in the November 14 three-week sprint. Preserve older plans as historical records.

## Current milestone

The 11-firm return pilot, 129-filing longitudinal stability run, and date-level diagnostics are complete on the desktop sprint. The [results report](../reports/crsp_return_pilot_results.md) records the full pilot findings and scope. The completed milestone entries below preserve the build-up; dataset expansion is now active.

The WRDS metadata and SEC source collection stages are complete. The [expanded CRSP runbook](EXPANDED_CRSP_REPLICATION.md) resumes at corpus QA and formation-date coverage for the provisional 100-issuer shortlist. The matched replication follows cohort qualification and a frozen evaluation design. Expanded outcomes remain sealed.

## Objective

Evaluate whether SEC filing embeddings add information about subsequent financial outcomes beyond standard controls, and whether conclusions survive changes in the embedding pipeline.

| Component | Role | Examples to specify before execution |
| --- | --- | --- |
| Returns | Primary | Return definition, excess-return benchmark, horizon, forecast model and incremental performance |
| Volatility | Secondary | Subsequent realized volatility versus trailing-volatility controls |
| Covariance/risk | Secondary extension | Correlation/covariance accuracy and fixed portfolio-risk diagnostics |
| Robustness | Cross-cutting | Model, chunk budget, score scale, peer count, aggregation and timing assumptions |

These are research directions, not a frozen or executed protocol. Faculty guidance is reported by the researcher; final experiment specifications remain pending.

## Milestone 1: synchronize and establish the executable baseline

- Completed: local sprint through `569ac4a` published and integrated with the documentation, preserving both histories.
- Bring the desktop checkout up to date without overwriting scientific code or QA policies.
- Audit the tracked diff for secrets, raw/provider data, licensed data, environments and model weights.
- Integration source-snapshot verification: 153 Python tests passed; the historical 157-test Windows receipt remains separately attributed. No GPU or PowerShell runtime reproduction is implied.
- Keep the evidence ledger synchronized with completed operations.

## Milestone 2: historical representations

- Preserve the current 143-record inventory and explicit XOM/JNJ exclusions.
- Finish a defensible corpus QA policy and accurate labels; distinguish scoped author review, AI review and automated-only processing.
- Compute provisional embeddings without claiming corpus qualification. Start with the 129 in-scope records under the existing pinned models and conventions.
- Validate source coverage, resume behavior, model revisions, normalization, aggregation and output hashes.
- Use E5/BGE/Qwen at 192 and then 320 tokens; maintain matched spans within each budget. Cache common chunks rather than reconstructing them for each model.
- Respect the local verified 100 W GPU cap, one process/model, float32, batch size 1 and two CPU threads until measured evidence justifies an authorized change.
- Report actual document/chunk counts and end-to-end time, not peak GPU specifications.

## Milestone 3: freeze financial design before comparisons

- Specify one primary return outcome and horizon, simple baseline model, text features and incremental evaluation metrics.
- Resolve availability proxy/lag, historical security mappings, time-varying filings and missing-data treatment.
- Define chronological training/validation/test boundaries, with overlap and label-availability handling.
- Fit vocabulary, scaling, PCA, calibration and any learned representations/transforms only on permitted training information.
- Predeclare dependence-aware uncertainty and multiple-comparison treatment. Repeated monthly use of an annual filing is not new independent textual evidence.
- Retain inspected pilot periods as development evidence. A new split in the same inspected observations is not automatically untouched validation.
- State model-training-cutoff uncertainty and retrospective scope prominently.

## Milestone 4: expand data by a documented rule

Initial planning range: 50–100 companies over approximately eight years. Determine the actual scale from source availability, valid mappings, extraction QA and financial sample requirements. Do not treat a round company count as sufficient statistical power.

Select the universe independently of embedding/financial results. Document historical selection date, eligible security types, industry provenance, delisted firms, successor relationships, and sample flow. Do not describe today's surviving-company list as point-in-time market membership.

September 30, 2026 is the verified endpoint of the retrieved CRSP product; longer coverage requires new authorized retrieval and validation, not proxy splicing.

## Milestone 5: evaluate and write

Execute fixed return tests first, then secondary outcomes and prespecified robustness contrasts. Compare all arms fairly; retain weak/null/adverse findings. Separate exploratory follow-ups from locked evaluation.

Produce a working-paper manuscript, compact model/stability/metric tables, reproducible figures and an appendix covering provenance, exclusions, QA, timing, environments, code versions and limitations. Faculty review and any venue decision follow the evidence; publication is not guaranteed.

## Schedule

December 5 is a **progress milestone**: documented protocol, validated data/infrastructure and accurately labeled completed processing. Research continues next quarter for expanded experiments, robustness analysis and the manuscript. No next-quarter completion date has been agreed in this record.
