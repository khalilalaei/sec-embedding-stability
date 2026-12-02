# SEC Embedding Stability and Financial Outcomes

Independent quantitative research by **Khalil Alaei**, conducted at UCLA under faculty supervision.

**Research question:** Do SEC filing embeddings provide incremental information about subsequent financial outcomes, and how sensitive are those conclusions to model choice and document processing?

The study connects **models → representation stability → financial outcomes**. Returns are the primary planned financial outcome; volatility and covariance/risk are secondary. The work continues next quarter. **December 5, 2026 is a progress milestone, not a final-paper deadline.**

## Current progress

The exploratory CRSP forecast pilot and historical embedding stability run are complete. The [pilot report](reports/crsp_return_pilot_results.md) records the full results, sample, methodology, audit, and date-level diagnostics. The [research status](docs/CURRENT_RESEARCH_STATUS.md) distinguishes the local evidence from the published repository snapshot.

| Workstream | Completed | Next |
| --- | --- | --- |
| Historical text and embeddings | 143 sources; 129 in scope, embedded with E5, BGE and Qwen at 192 and 320 tokens | Collect and qualify filings for the expanded cohort |
| Historical stability | 48 comparisons across eight annual snapshots | Test stability across more issuers |
| CRSP pilot | 11 firms, 352 evaluation rows across 32 dates; eight matched ridge models | Retrieve and validate a broader historical CRSP frame |
| Pilot finding | Trailing-price-peer ridge had the lowest average MSE, including every single-date omission | Test that ordering on the broader cohort |

**In progress.** The researcher has started the WRDS job for the broader historical security frame and dated issuer links. The expanded sample counts and forecast results are pending. See the [expansion runbook](docs/EXPANDED_CRSP_REPLICATION.md).

**Pilot result.** Trailing-price-peer ridge had an MSE of **0.006910061**, versus **0.006920845** for price-only ridge. All six text variants had higher MSE than trailing-price peers, including after any single date was omitted. The figures are exploratory results from the local run. See the [full model table and date diagnostics](reports/crsp_return_pilot_results.md).

The December pilot code and execution commits are still on the researcher's desktop as of this update. Commit intended code, tests, documentation and permitted aggregate summaries to the sprint branch, then push the branch to GitHub. Keep licensed CRSP data, credentials, model caches, vectors and row-level predictions in ignored local storage. See [local synchronization](docs/SYNC_LOCAL_PROGRESS.md).

## Models and stability measurements

| Representation | Role |
| --- | --- |
| `intfloat/e5-base-v2` | Primary general-purpose encoder |
| `BAAI/bge-base-en-v1.5` | Alternative embedding system |
| `Qwen/Qwen3-Embedding-0.6B` | Instruction-aware LLM-based embedding comparator |
| TF–IDF cosine | Non-neural lexical baseline |

Exact revisions and conventions: [model lock](configs/models.pilot_2026-11-03.lock.json) and [model decisions](docs/MODELS.md).

At each budget, all neural arms use matched source spans that fit every locked tokenizer, including prefixes and special tokens. Document aggregation is the equal mean of normalized chunk vectors followed by document normalization. Models use their documented checkpoint pooling. The symmetric Qwen instruction is a study choice.

Stability outcomes are Spearman correlation of off-diagonal company similarities, top-k overlap/Jaccard, changed peers, and ranking-boundary margins. Pairwise scores and firm-month rows are dependent, not independent replications.

## Completed pilot findings

| Comparison | Similarity-rank Spearman | Top-2 membership retention | Companies with changed top-2 sets |
| --- | ---: | ---: | ---: |
| E5: 192 vs 320 | 0.9916 | 87.5% | 3/12 |
| BGE: 192 vs 320 | 0.9955 | 91.7% | 2/12 |
| Qwen: 192 vs 320 | 0.9900 | 95.8% | 1/12 |
| E5 vs BGE, 192 | 0.9799 | 87.5% | 2/12 |
| E5 vs Qwen, 192 | 0.9683 | 79.2% | 5/12 |
| BGE vs Qwen, 192 | 0.9839 | 79.2% | 4/12 |

**Finding:** high aggregate rank agreement can coexist with changes in specific company peers. These are descriptive results from a deliberately selected 12-company sample, not market-wide estimates or significance tests. Cross-model raw cosine distances have different score scales.

Evidence: [pilot report](reports/pilot_stability_2026-11-03.md), [comparison CSV](results/pilot_2026-11-03_complete/comparison_summary.csv), and [peer-count sensitivity](reports/peer_count_2026-11-03.md).

A new [peer economics pilot](reports/pilot_peer_economics_results.md) compares industry recovery, return and variance rank correlations, and subsequent co-movement across all seven representations. TF–IDF recovered all 12 originally designated nearest partners. Trailing return-correlation peers led the text arms on average return rank IC and subsequent co-movement across three previously inspected windows.

Earlier Yahoo-based risk diagnostics did **not establish incremental financial value**. In three already-inspected windows, the calibrated text methods did not beat a text-free diagonal-shrinkage control on aggregate portfolio/covariance losses. These are exploratory method-development results, not a fresh holdout. See [risk accuracy](reports/risk_accuracy_2026-11-14.md) and [calibration](reports/risk_calibration_2026-11-14.md).

## Research direction

1. Build the expansion cohort from dated security history and source/identity feasibility.
2. Qualify new filing and return inputs, preserving pilot artifacts and exclusions.
3. Freeze the expanded return experiment and its uncertainty and timing treatment before scoring.
4. Repeat matched return comparisons across all embedding settings and stronger baselines.
5. Evaluate volatility and covariance as secondary outcomes and prepare the manuscript.

See the [current roadmap](docs/RESEARCH_ROADMAP.md). Historic evaluation with modern models of unknown training cutoff remains retrospective; filing timestamps alone do not remove model-training look-ahead.

## Repository guide

- [Current research status](docs/CURRENT_RESEARCH_STATUS.md): completed work, evidence levels, exclusions and pending tasks.
- [Research roadmap](docs/RESEARCH_ROADMAP.md): return-first continuation plan.
- [Local synchronization](docs/SYNC_LOCAL_PROGRESS.md): bring the desktop checkout up to date safely.
- [Model design](docs/MODELS.md), [original pilot protocol](docs/PROTOCOL.md), [review instructions](docs/DATA_REVIEW.md).
- [Historical inventory](docs/HISTORICAL_INVENTORY.md), [header audit](reports/history_headers_audit_2026-11-14.md), [source batch](docs/HISTORICAL_CORPUS_BATCH.md).
- [Local execution handoff](docs/LOCAL_CODEX_HANDOFF.md) and [execution log](docs/LOCAL_EXECUTION_LOG.md).
- [CRSP retrieval](reports/wrds_retrieval_2026-11-19.md), [corpus QA policy](docs/CORPUS_QA_POLICY.md), [QA receipt](results/sampling_qa_2026-11-22_v2/receipt.json), and [return experiment proposal](docs/RETURN_EXPERIMENT_PROPOSAL.md).
- The [sprint history and amendments](docs/THREE_WEEK_SPRINT.md) and [faculty brief](reports/research_progress_brief_2026-11-14.pdf) are historical snapshots, not the current schedule.

## Installation and reproduction

Python 3.11 is the verified local baseline. From a new checkout:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[embed,extract]"
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\secstab.exe --help
```

These commands install the code present in the checked-out branch. The historical 157-test receipt and the integration's reproduced 153-test result are separately attributed; the count difference has not been reconciled. Dependency ranges are not an exact environment lock. Retain tested package/CUDA snapshots and the pinned model lock; do not silently upgrade models or refit preprocessing on future observations.

Ignored source data and full inference outputs are not supplied by a clone. Use preserved local inputs, manifests and run records. The historical source batch is resumable; incomplete runs must be inspected before resuming. Never relabel pending candidates as reviewed text to bypass analysis checks.

For the affected desktop, the locally tested operating configuration is a verified **100 W GPU cap**, one model/process, float32, batch size 1 and two CPU threads. It is an execution constraint, not an electrical-safety certification or a sustained-throughput guarantee.

## Scope and limitations

This is an independent project built from an empty repository; another student's code, saved embeddings and empirical results are not inputs. The selected cohort is not a point-in-time S&P 500 universe. No return-prediction advantage, trading profitability, formal publication, or 50–100-company completed study is claimed. Preserve full provenance and distinguish automated checks, scoped author review, AI-assisted review and independent review.
