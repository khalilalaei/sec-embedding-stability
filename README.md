# SEC Embedding Stability and Financial Outcomes

Independent quantitative research by **Khalil Alaei**, conducted at UCLA under faculty supervision.

**Research question:** Do SEC filing embeddings provide incremental information about subsequent financial outcomes, and how sensitive are those conclusions to model choice and document processing?

The study connects **models → representation stability → financial outcomes**. Returns are the primary planned financial outcome; volatility and covariance/risk are secondary. The work continues next quarter. **December 5, 2026 is a progress milestone, not a final-paper deadline.**

## Current progress

Updated November 27, 2026. See the [research status and evidence ledger](docs/CURRENT_RESEARCH_STATUS.md) for provenance, exclusions, local commit references, and pending decisions.

| Workstream | Completed | Remaining |
| --- | --- | --- |
| Pilot representations | 12 company Risk Factors sections; E5, BGE, Qwen and TF–IDF; neural models at 192/320 total-token budgets | Expanded historical inference |
| Pilot stability | Similarity-rank correlations, top-k overlap/Jaccard, peer margins; CPU/GPU-environment diagnostic | Longitudinal stability and uncertainty |
| Historical text, locally reported | 143 filings preserved; 129 in-scope candidates after 12 XOM and two JNJ exclusions | Complete corpus qualification under the sampling QA policy |
| Financial data, locally reported | 35,255 CRSP company-day rows for 11 issuers; 3,205 market-return rows and 3,205 factor rows; Jan. 2, 2014–Sept. 30, 2026 | Availability/design decisions and expanded universe |
| Engineering, locally reported | Resumable capped-GPU inference; latest reported suite: 157 tests passed | Sync local sprint code/evidence to GitHub |
| Formal financial study | Return-first protocol preparation | New CRSP outcome experiments have not run |

**Synchronization note:** GitHub was still at the November 14 implementation when this update was prepared. Later work was committed on the user's local sprint branch through `569ac4a`, but those objects were not available remotely. Later counts above are explicitly local execution reports, not independently revalidated remote artifacts. See [safe synchronization instructions](docs/SYNC_LOCAL_PROGRESS.md). No licensed data, source bundles, environments, credentials, or model weights belong in Git.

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

Earlier Yahoo-based risk diagnostics did **not establish incremental financial value**. In three already-inspected windows, the calibrated text methods did not beat a text-free diagonal-shrinkage control on aggregate portfolio/covariance losses. These are exploratory method-development results, not a fresh holdout. See [risk accuracy](reports/risk_accuracy_2026-11-14.md) and [calibration](reports/risk_calibration_2026-11-14.md).

## Research direction

1. Validate historical text, identifiers and acceptance-based availability assumptions.
2. Compute provisional historical embeddings with truthful QA labels; qualification is separate from computation.
3. Specify the return target, controls, chronological splits and uncertainty treatment before new outcome comparisons.
4. Expand the universe using a documented rule independent of observed performance.
5. Evaluate returns first, then volatility and covariance, repeating fixed experiments across embedding settings.
6. Produce a reproducible working paper, tables, figures and limitations, including null/adverse results.

See the [current roadmap](docs/RESEARCH_ROADMAP.md). Historic evaluation with modern models of unknown training cutoff remains retrospective; filing timestamps alone do not remove model-training look-ahead.

## Repository guide

- [Current research status](docs/CURRENT_RESEARCH_STATUS.md): completed work, evidence levels, exclusions and pending tasks.
- [Research roadmap](docs/RESEARCH_ROADMAP.md): return-first continuation plan.
- [Local synchronization](docs/SYNC_LOCAL_PROGRESS.md): publish the local sprint history safely.
- [Model design](docs/MODELS.md), [original pilot protocol](docs/PROTOCOL.md), [review instructions](docs/DATA_REVIEW.md).
- [Historical inventory](docs/HISTORICAL_INVENTORY.md), [header audit](reports/history_headers_audit_2026-11-14.md), [source batch](docs/HISTORICAL_CORPUS_BATCH.md).
- [Local execution handoff](docs/LOCAL_CODEX_HANDOFF.md).
- The [November 14 sprint](docs/THREE_WEEK_SPRINT.md) and [faculty brief](reports/research_progress_brief_2026-11-14.pdf) are historical snapshots, not the current schedule.

## Installation and reproduction

Python 3.11 is the verified local baseline. From a new checkout:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[embed,extract]"
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\secstab.exe --help
```

These commands install the code present in the checked-out branch; the reported 157-test local suite requires the later sprint code to be synchronized. Dependency ranges are not an exact environment lock. Retain tested package/CUDA snapshots and the pinned model lock; do not silently upgrade models or refit preprocessing on future observations.

Ignored source data and full inference outputs are not supplied by a clone. Use preserved local inputs, manifests and run records. The historical source batch is resumable; incomplete runs must be inspected before resuming. Never relabel pending candidates as reviewed text to bypass analysis checks.

For the affected desktop, the locally tested operating configuration is a verified **100 W GPU cap**, one model/process, float32, batch size 1 and two CPU threads. It is an execution constraint, not an electrical-safety certification or a sustained-throughput guarantee.

## Scope and limitations

This is an independent project built from an empty repository; another student's code, saved embeddings and empirical results are not inputs. The selected cohort is not a point-in-time S&P 500 universe. No return-prediction advantage, trading profitability, formal publication, or 50–100-company completed study is claimed. Preserve full provenance and distinguish automated checks, scoped author review, AI-assisted review and independent review.
