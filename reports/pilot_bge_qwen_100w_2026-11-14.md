# BGE and Qwen: one pilot document at 100 W

Completed only the existing MSFT Item 1A Risk Factors pilot section, accession `0001193125-26-323660`, filing date July 29, 2026. BGE and Qwen each encoded all **82 shared chunks**, sequentially in separate processes. These are descriptive engineering results, not a historical-corpus run or financial evidence. No admission status changed.

| Configuration | BGE | Qwen |
|---|---|---|
| Model | BAAI/bge-base-en-v1.5 | Qwen/Qwen3-Embedding-0.6B |
| Pinned revision | `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a` | `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3` |
| Prefix | Empty | Exact locked symmetric Instruct/Query prefix |
| Checkpoint pooling | CLS | Last token, includes prompt |
| Dimensions | 768 | 1,024 |
| Output | `runs/pilot_bge_document_100w_2026-11-14_v2` | `runs/pilot_qwen_document_100w_2026-11-14_v1` |

Both use the existing E5 document run's shared 192-total-token cache, with exact prefixed/special-token counts revalidated against each verified pinned tokenizer and no truncation. Inference is float32, batch size 1, two CPU compute threads; tokenizer workers and TF32 disabled. Chunk vectors are L2 normalized; document vectors are equal means in float64 followed by L2 normalization, matching the original pilot aggregation convention. The native checkpoint Transformer/Pooling/Normalize modules are preserved. Runtime pooling semantics were checked, not replaced. See the [pinned Qwen pooling configuration](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/blob/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3/1_Pooling/config.json).

RTX 3070, 8,192 MiB; PyTorch 2.14.1+cu130, CUDA build 13.0, installed SentenceTransformers 5.7.0 and Transformers 4.57.6. Initial process inspection found no competing Python/LLM inference. Cache preparation and CPU tests completed before either GPU run; no other project inference or heavy job was launched concurrently. BGE exited before Qwen started.

## Timing and telemetry

| Measurement | BGE | Qwen |
|---|---:|---:|
| Local model loading | 0.444383 s | 1.869754 s |
| One-chunk warmup | 0.229864 s | 0.404018 s |
| Synchronized 82-chunk inference, internal tokenization included | 0.996827 s | 4.287162 s |
| Telemetry queries and JSONL appends | 10.000071 s | 8.730516 s |
| Batch/document saving, hashes, validation and atomic checkpoints | 0.685824 s | 0.782465 s |
| Final all-batch validation and aggregation | 0.085984 s | 0.085382 s |
| Batch-loop wall time (overlaps categories above) | 11.543238 s | 13.694727 s |
| Runner time including imports, input/model verification | 23.301947 s | 28.906202 s |
| Full process wall time | **25.509064 s** | **31.089939 s** |
| Discrete telemetry samples | 166 | 166 |
| Enforced limit, every sample | 100 W | 100 W |
| Sampled maximum board power | 51.38 W | 75.50 W |
| Sampled maximum temperature | 51.75 C | 53.12 C |
| Sampled maximum total GPU used memory | 1,395 MiB | 3,391 MiB |
| CUDA post-warmup peak allocated | 432.950 MiB | 2,332.774 MiB |
| CUDA post-warmup peak reserved | 476 MiB | 2,358 MiB |

Power gates run before model load, before warmup and before each encoding batch. Telemetry is sampled immediately before/after batches, not continuously inside kernels; sampled power/temperature/total-memory maxima are not instantaneous peaks. CUDA memory peaks above exclude warmup. Total runtime is the successful invocation including imports, hash checking, token-count checks, model load, warmup, inference, saving, telemetry, aggregation and exit. The measured telemetry category excludes the initial pre-validation power query; saving excludes the final summary-manifest write. Other validation/import/control overhead is included in total, so the named categories are not an exhaustive additive decomposition. The loop time overlaps inference/telemetry/saving and must not be added again.

The original caches had tokenizers only, no usable BGE/Qwen weights or interrupted model jobs. Separate verified model copies were prepared without modifying those caches. Ten native files per model were checked against exact pinned Hub Git blob/LFS hashes, including weights. Preparation/download time was **123.292 s BGE** and **339.878 s Qwen**, separately from all inference timings. No throughput or thermal claim for the historical corpus follows from one section.

## Validation and resume

- Validated original pilot source/text/map hashes and retained MSFT provenance. Shared cache key matches the completed E5 document run; spans start at zero, are contiguous/nonoverlapping, and end at the exact section length. All 82 token counts match each pinned tokenizer and remain at most 192 including prefix/special tokens.
- Both model parameter sets and all chunk outputs are float32. Every saved chunk passed hash, expected-dimension, finite-value and unit-norm checks. Documents are finite, normalized equal-mean aggregates in float64. Resume recomputed the aggregate and required exact equality with the saved document.
- BGE document SHA-256: `d9a84f421a6488939cff3604cbd834d41e12faab2ce68fa2f9bb5c80232c0d1c`.
- Qwen document SHA-256: `de0b5f5695082716e6106d3258f7acb4c9f63466abaa0ea858b9fc37346822b4`.
- Explicit complete `--resume` took **13.475356 s BGE** and **14.365995 s Qwen**. Each checked all batches/aggregation, performed no model load or inference, and preserved hashes of all 87 pre-existing run files, including telemetry and manifest. Resume still checks the 100 W gate and model/source/cache integrity. Atomic batch manifests permit partial continuation from registered batches; corrupt/unregistered artifacts stop for inspection. Offline tests cover partial batch-ledger validation; no deliberate GPU interruption was introduced.
- Original interrupted benchmark and E5 document run hashes remained unchanged. The first BGE attempt (`..._v1`) stopped after loading and before warmup/inference because validation initially compared legacy pooling flags with the installed library's renamed schema. This attempt is preserved with zero batches. Corrected semantic comparison retains CLS/last-token/include-prompt/dimension checks; a regression rejects mean pooling, extra modes and prompt exclusion. The successful retry used a fresh v2 output.
- Required suite after the correction: **128 tests passed in 18.457 s**. Existing pandas deprecation warnings only.

Curated manifests, provenance, model-verification receipts, telemetry, process timing and resume receipts are in `results/pilot_bge_qwen_100w_2026-11-14_v1/{bge,qwen}/`. Original vectors remain in their separate ignored run directories. Reproduce a new authorized run with the explicit GPU Python and `scripts/benchmark_pilot_model_power_capped.py --model <bge|qwen> --output runs/<new-version>`; resume only the identical contract/output with `--resume`. The shared exclusive lock prevents concurrent cooperating inference jobs; stale locks require inspection.

Stopped after these two document runs. The separate [financial protocol](../docs/FINANCIAL_STUDY_PROTOCOL.md) is a faculty-review proposal, not a completed or preregistered study. No new financial outcomes were inspected or evaluated.
