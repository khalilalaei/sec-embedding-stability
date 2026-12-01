# Reduced-power engineering execution

User-directed configuration, November 14, 2026. This supersedes the batch grid in the earlier GPU benchmark proposal for current execution.

- Require exactly one readable GPU and an **enforced 100 W limit** before loading a model, warming up, and each encoding call. Fail closed otherwise; the runner never changes the power setting.
- One model, one inference process, batch size 1, two CPU compute threads; disable tokenizer worker parallelism. No concurrent CPU-heavy jobs, games, or stress tests.
- Run only the bounded E5 float32 checkpoint: first 16 shared chunks of the first descriptive pilot document, total-token budget 192. Partial-document vectors are engineering artifacts, not completed document embeddings.
- Validate the existing pilot source/text/map evidence, all 24 cached shared-span/token-count records, and original manifest/selection before inference. Preserve the original interrupted run and cache bytes.
- Require a separately verified model cache: compare files with the exact pinned Hugging Face Git blob/LFS hashes; download replacements into a new ignored directory. Do not infer weight integrity from file size or readable tensor headers.
- Save and validate each normalized chunk vector, its hash, token count and inference duration. Atomic manifest updates support explicit `--resume`; complete batches are hash/norm/dimension checked and skipped. An unregistered vector or stale exclusive lock stops execution for inspection.
- Log GPU enforced limit, power, temperature and used memory immediately before/after each batch and before load/warmup. These are discrete samples, not continuous peaks. Record CUDA peak allocated/reserved memory. Encoding throughput excludes telemetry, disk checkpoints, model load and warmup; checkpoint-loop wall time includes telemetry/checkpoint overhead.
- Label all rates **power-capped throughput**. A 16-chunk E5 checkpoint cannot establish full-corpus runtime, Qwen capacity, or sustained thermal behavior. Report measurements before any expansion.

Commands use explicit `.venv-gpu/Scripts/python.exe`. Verify/create the separate model copy with `scripts/repair_checkpoint_model_cache.py`, then run `scripts/checkpoint_gpu_power_capped.py --output runs/<new-version>`. Resume only the identical runner/contract with `--resume` and the same output path. Preserve failed attempts in separate output directories.

No corpus admission decisions or financial evaluation are performed by either utility.

## Authorized one-document continuation

The subsequent user instruction authorizes exactly one complete existing pilot document. Run `scripts/complete_pilot_document_power_capped.py --output runs/<new-version>` with the explicit GPU environment. It validates and copies the prior 16 E5/192 batches, encodes only the remaining chunks of the first original pilot section, and saves the normalized equal-mean document vector. All earlier restrictions and prior artifacts remain in force. Use the identical command plus `--resume` for that output; a complete resume validates all vectors and aggregation and skips model loading/inference. Stop after this document. Measurement receipt: `reports/pilot_document_100w_2026-11-14.md`.

## Authorized BGE/Qwen continuation

The next user instruction authorizes BGE and Qwen sequentially on that same complete MSFT pilot section, 192 tokens only. Prepare separate pinned native caches with `scripts/prepare_document_model_cache.py --model <bge|qwen> --output runs/verified_<model>_document_cache_2026-11-14_v1`; verified caches are rechecked without repeat download. Existing caches/weights are preserved.

Use explicit GPU Python with `scripts/benchmark_pilot_model_power_capped.py --model <bge|qwen> --output runs/<new-version>`, one process at a time. Its fixed model-cache paths and shared chunk contract are recorded in each manifest. Native pooling/prefix/normalization conventions are checked; the library's legacy/new pooling schemas are compared semantically. Batch vectors are float32, with float64 document aggregation as in the original pilot. The same 100 W gates, batch 1, two threads, lock and fail-closed checkpoint checks apply. Resume only identical code/contracts with `--resume`; a complete resume validates all batches and exact aggregation without model loading/inference. Stop after these two document runs. Measurements: `reports/pilot_bge_qwen_100w_2026-11-14.md`. This authorization does not cover the historical corpus or financial experiments.
