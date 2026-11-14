# Local execution log

## 2026-11-14 - RTX 3070 sprint setup

- Deadline and scope reviewed from `AGENTS.md`, `docs/LOCAL_CODEX_HANDOFF.md`, and `docs/THREE_WEEK_SPRINT.md`: December 5, 2026; extraction outputs remain review-pending candidates and no new financial results have been run.
- Preserved the clean transferred worktree and created branch `sprint/2026-11-14-local-rtx3070` from `main`.
- Transferred ignored inputs observed: `data/history/inventory_v1` (104 files, 36.33 MiB), `data/history/headers_v1` (146 files, 5.05 MiB), `data/raw` (24 files, 86.88 MiB), `data/text/extracted_v1` (12 files, 0.83 MiB), and `data/market` (33 files, 1.54 MiB). `data/history/corpus_v1` did not yet exist.
- Manifest checks observed: inventory manifest has 99 source files and 4 derived outputs; header manifest status is `headers_collected_identity_matched_timing_review_pending` with 143 completed records, 143 source files, and 2 derived outputs.
- Disk: `C:` had 602.37 GiB free (350.38 GiB used) at setup.
- GPU/driver: NVIDIA GeForce RTX 3070, 8,192 MiB VRAM, compute capability 8.6; NVIDIA driver/KMD 621.14 and driver-reported CUDA UMD 13.5. Initial `nvidia-smi` usage was 558 MiB with 7,461 MiB free.
- Python was absent. Installed Python 3.11.9 and created fresh `.venv` and `.venv-gpu`; neither environment was transferred or trusted from the old computer.
- CPU environment: editable project install with `brief`, `market`, `extract`, and `report` extras. `pip check` passed.
- GPU environment: editable project install with all preceding extras plus `embed`. Default PyPI selected CPU-only `torch 2.15.0+cpu`, which failed the CUDA gate and was replaced with official `torch 2.14.1+cu130`. `pip check` passed.
- CUDA verification: `torch.cuda.is_available()` true; device `NVIDIA GeForce RTX 3070`; CUDA build 13.0; 8,192 MiB reported VRAM. A real 1024x1024 CUDA matrix multiplication completed with checksum 1024.0 and 16 MiB peak allocated for the check.
- Required tests: `\.venv\Scripts\python.exe -m unittest discover -s tests -q` passed all 112 tests in 19.283 seconds (26.04 seconds measured command wall time). Only existing pandas deprecation warnings were emitted.
- Current blocker: `SEC_USER_AGENT` is absent at process, user, and machine scope, and no local `.env` exists. The live five-document checkpoint has not started because the project requires the user's real contact identity. No `data/history/corpus_v1` output has been created.
- Next step: set the user-provided SEC contact header, run `\.venv\Scripts\python.exe -m secstab.history_corpus --limit 5`, inspect the checkpoint/source maps/flags, and only then resume the remaining records.

## 2026-11-14 - Source checkpoint and resume

- User supplied the actual SEC contact header; set only for the request process, without committing the contact value.
- Five-document checkpoint completed successfully in 27.630861 seconds: 5 sources downloaded, 5 extracted candidates, 0 parser flags, 138 unprocessed, 0 admitted sections; no batch failures.
- Checkpoint scope: BAC filings 2015 through 2019 (accessions ending 15-000008, 16-000137, 17-000013, 18-000009, 19-000012). Candidate word counts: 13,968; 13,221; 12,498; 12,945; 14,495.
- AI-assisted inspection of all five start/following boundary contexts, last retained lines, cleaning counts, rejected TOC spans, and source-map fragment counts found Item 1A Risk Factors through Item 1B Unresolved Staff Comments. Every source/text/map hash passed; regeneration from preserved source bytes reproduced all five candidate texts, and every retained-line output offset matched its text.
- QA exception: BAC 2017 accession `0000070858-17-000013` retains the footer `16 Bank of America 2016`; empty cleaning counts do not imply artifact-free text. Preserve v1 evidence and queue footer cleanup/review. Checkpoint is one-company chronological coverage, not representative corpus QA or independent human review.
- Inspection command initially used Windows default text encoding and failed on UTF-8 text after excessive map output; reran successfully with explicit UTF-8 and concise evidence. No artifact mutation resulted.
- Proceeding with the documented `--resume` path for the remaining 138 records; candidates remain pending review.

- Resume completed successfully in 269.054654 seconds: 143/143 sources saved, 139 extracted candidates, 4 parser flags, 0 unprocessed, 0 admitted; manifest failures list empty. Source origins: 131 SEC primary-document downloads and 12 hash-verified pilot reuses. Combined checkpoint/resume command time: 296.685515 seconds; elapsed collection timestamps include the checkpoint inspection gap.
- Final source coverage: 12 filings each for BAC, CAT, CVX, JNJ, JPM, MRK, MSFT, ORCL, TGT, WMT and XOM; 11 for DE, consistent with the inventory cutoff.
- Four extraction flags preserved: JPM `0000019617-15-000272`, JPM `0000019617-16-000902`, JNJ `0000200406-15-000004`, JNJ `0000200406-16-000071`. Each reports zero qualifying unambiguous long Item 1A-to-Item 1B spans. This records parser failure, not a determination that the source lacks risk disclosures.
- Added `scripts/inspect_history_candidates.py` to export QA evidence into a fresh output directory without admission or overwriting. Final invocation: `.venv/Scripts/python.exe scripts/inspect_history_candidates.py --output data/history/qa_complete_v1`.
- Final QA export verified all 143 source hashes, all 139 candidate text/map hashes, and retained-line output offsets. Final manifest SHA-256: `059e4ebdcf1e3648963c3e5086f69e9c256df41e0af116be1b0e3934ef44a4a3`.
- Full local QA packet: `data/history/qa_complete_v1/qa_packet.json`; ledger: `data/history/qa_complete_v1/candidate_ledger.json`. Packet includes all 4 parser exceptions plus the observed BAC footer exception and 52 deterministic samples spanning issuers, accession eras, and shortest/longest candidates. These are prepared review samples, not 52 completed inspections. Human-reviewed count remains 0. Intermediate snapshot preserved at `data/history/qa_checkpoint_v1` (56 outcomes).
- Required tests after adding the QA utility: all 112 passed in 21.142 seconds. Full-corpus execution exercised the utility against actual source/text/map evidence. No extraction code was changed.
- Next gate: independent human boundary/cleanup review of exception cases and stratified samples; record decisions explicitly before admitting expanded text. Any parser repair must create new versioned extraction artifacts. GPU throughput benchmark remains pending reviewed-text availability; no new embeddings or financial evaluations were run during this batch.
- Git: `git diff --check` passed. Focused log/report/utility files were staged, but commit failed because this computer has no Git author identity configured. Staged changes remain preserved on the sprint branch; no global identity was inferred from the SEC contact header.

## 2026-11-14 - Source-supported parser repair and 52-sample QA

- Inspected the full staged diff: only log, QA report and Python inspection utility, no credentials, raw datasets or weights. Git identity now configured; committed these as `e3271a9` on the sprint branch.
- Investigated all four parser failures and the BAC footer issue against original sources. JPM 2015/2016 require colon headings and optional SEC in Item 1B; both now recover. JNJ 2015/2016 contain short explicit Exhibit 99 referrals; preserve both exceptions and the original length gate.
- AI-assisted boundary/cleanup inspection covered all original 52 samples, including source-map/DOM locations and v2 comparison. Found broader year-bearing BAC footers, Microsoft mixed item running headers, and C1 punctuation from numeric HTML references in older DE/MSFT/ORCL filings. Scope is parser-visible source boundary/cleanup inspection, not independent human or browser-layout/full semantic review.
- Added narrow heading/footer/header repairs and HTML5 numeric-reference normalization in extractor `item1a-dom-v2`, plus four focused synthetic regressions. Added offline re-extraction and version-comparison utilities; no prior outputs overwritten.
- Offline full-source rerun: `.venv/Scripts/python.exe scripts/reextract_history.py --output data/history/corpus_v2 --inputs data/history/reextract_v2_inputs`. Completed 143 sources in 172.779088 seconds, zero network requests, 141 candidates, 2 exceptions, 0 admitted. Verified original source/text/map hashes before processing and original manifest preservation afterward.
- V1 manifest SHA-256 unchanged: `059e4ebdcf1e3648963c3e5086f69e9c256df41e0af116be1b0e3934ef44a4a3`; v2: `759b3142e7f5e2e974b7221ac538de48326d0481aaec6157ff638a4ee0126c43`.
- Final v2 hashes/offsets verified. Comparison: 22 existing candidate texts changed (5 BAC, 4 DE, 9 MSFT, 4 ORCL); 2 JPM candidates recovered at 8,924/10,096 words; C1 controls 797 to 0. No targeted residual footers/headers or replacement characters found. Final suite: 116 tests passed in 18.667 seconds (earlier repair suite: 18.808 seconds).
- Curated source-linked comparison/52-sample evidence saved to `results/history_qa_v2_2026-11-14/review_receipt.json`; detailed ignored QA packet/ledger at `data/history/qa_complete_v2`. Both original and corrected artifacts preserved.
- Updated report with source URLs, zero-based visible boundary lines, resolved defects and remaining JNJ referrals. Prepared deterministic 12-document GPU benchmark proposal with pinned models/tokenizers, 192/320 budgets, cache/checkpoint prerequisites, batch/dtype grid and required timing/VRAM metrics in `docs/GPU_BENCHMARK_PROPOSAL.md`.
- Next decisions: independent human review/admission and JNJ exhibit collection versus explicit exclusion. All candidates pending review; no independent human review, new embeddings or financial evaluation claimed. Benchmark remains proposed pending review.
