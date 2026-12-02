# SEC embedding stability research

Independent project owned by Khalil Alaei. Read docs/CURRENT_RESEARCH_STATUS.md, docs/RESEARCH_ROADMAP.md and docs/LOCAL_CODEX_HANDOFF.md before changing the research workflow. docs/THREE_WEEK_SPRINT.md preserves historical plans and amendments. Faculty direction updated November 22, 2026: returns primary, volatility secondary, covariance a secondary extension; robustness across models/processing remains central. December 5 is a progress milestone; research continues next quarter. No guaranteed publication or positive performance.

## Work autonomously within the requested task

Use local code and terminal tools to implement, test and execute authorized reversible research work in batches. Keep a concise progress log. Do not require the user to relay every intermediate command or output. Ask for genuinely missing decisions or access; do not invent results or silently weaken source/review gates to get a green run.

## Scientific and data invariants

- Preserve all original pilot runs, source bytes, manifests and results. New experiments/configs get new versioned outputs; only documented --resume paths may append to incomplete work.
- Raw/provider data, credentials, virtual environments and model caches remain outside Git. data/history and data/market are ignored.
- Extraction candidates are not admitted text. Record flags/exclusions and review scope truthfully. Source provenance and original public availability are distinct from fiscal/report dates.
- Historical QA follows docs/CORPUS_QA_POLICY.md and configs/corpus_qa.sampling_v1.json, authorized by the project owner, not faculty. Run automated checks on every candidate, target unresolved anomalies/exceptional methods, and require reproducible stratified sample coverage before automated-only text inclusion. Preserve scoped-human versus automated-only labels; quarantine defective classes; keep JNJ exhibits/XOM excluded. Text QA never implies financial availability/admission. Prior blanket individual-review instructions are superseded within this policy's scope.
- Historic identifiers, corporate actions and any XOM predecessor/successor assumptions require explicit treatment. Do not claim the selected cohort is representative or point-in-time S&P 500 membership.
- All currently inspected 2024-2026 observations, the earlier risk pilot windows, and the December 11-issuer CRSP evaluation are development evidence. Freeze the expanded design before inspecting new financial losses.
- Unknown model training cutoffs remain unknown. November embeddings on old outcomes are retrospective; timing-clock agreement is not proof against look-ahead.
- Fit TF-IDF vocabulary, calibration, scaling, PCA and all learned transforms using permitted past data only for financial evaluation. For each decision use the exact eligible filing for that company; never apply the latest filing to earlier dates.
- Controls include price-only, extra diagonal shrinkage, past-price constant correlation, industry/sector controls and suitable text-free/score-level controls. Preserve adverse and null results.
- Pair counts, settings and firm-month rows are not independent statistical replications. Use a predeclared dependence-aware inference plan.

## Environment and execution

Windows project currently uses .venv (CPU Python 3.11.9) and .venv-gpu (CUDA). Recreate environments on a new computer; do not assume copied environments are portable. Confirm actual GPU/VRAM with nvidia-smi and torch. Run SEC requests sequentially under the existing delay/contact policy. Do not bypass a provider block.

Preserve the desktop's verified 100 W GPU cap before inference, one model/process, float32, batch size 1 and two CPU threads. Provisional historical embeddings are authorized on explicitly labeled in-scope candidates before financial qualification, without bypassing financial-use gates or mislabeling human review. Check completed jobs before launching work. The historical 129-document run and the frozen 11-issuer return pilot are completed development evidence. Use the expanded CRSP runbook before starting a new cohort.

Run meaningful tests for changed behavior: python -m unittest discover -s tests -q. Use the explicit environment python executable in PowerShell. Do not repeatedly rerun expensive inference unless changes or failures justify it. Use checkpoints/caches and log runtime/chunks/peak VRAM so scale estimates are measured.

## Git workflow

Inspect git status and preserve user changes. Use a dedicated sprint branch for local-agent implementation. Avoid concurrent edits to the same branch from separate sessions. Commit focused changes and maintain docs/LOCAL_EXECUTION_LOG.md. Existing files include private ignored data not present in a new Git clone; verify input folders before executing jobs.
