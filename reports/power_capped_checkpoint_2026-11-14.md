# Power-capped engineering checkpoint — November 14, 2026

Completed only the authorized small checkpoint. No expanded inference, corpus admission changes, or financial evaluation.

## Integrity and preservation

The interrupted `runs/gpu_benchmark_2026-11-14_v1` contained 24 shared-chunk caches and zero completed inference jobs. Verified its pinned model contract and pilot selection, all 12 pilot records through the existing provenance gate, and all 24 caches for full contiguous coverage and exact token counts under all three pinned tokenizers. Original run file hashes remained unchanged after the checkpoint.

The old E5 model cache contained corrupt weights and four corrupt JSON configuration files. A readable tensor header did not establish integrity. Preserved this cache; created `runs/verified_e5_checkpoint_cache_2026-11-14_v1` and verified all ten files against the exact pinned revision's Git blob/LFS hashes. Five files required fresh downloads. Failed attempt `runs/gpu_power_capped_100w_2026-11-14_v1` is preserved with no completed batches.

## Measured configuration and results

Successful output: `runs/gpu_power_capped_100w_2026-11-14_v2`. RTX 3070, PyTorch 2.14.1+cu130, CUDA build 13.0; one E5 model, one inference process, float32, batch size 1, two CPU compute threads, tokenizer parallelism disabled. No concurrent project jobs, games or stress tests were observed or launched. The enforced power limit was 100 W before model load, warmup and every encoding batch. Thirty-four discrete telemetry samples all reported 100 W.

Only the first 16 shared chunks of the first original descriptive pilot document (`0001193125-26-323660`) at total-token budget 192 were encoded. These are partial-document engineering artifacts; no document embedding or financial result is claimed.

| Measurement | Observed value |
|---|---:|
| Completed, hash/norm/dimension-validated batches | 16 |
| Power-capped encoding throughput | 82.60 chunks/s |
| Synchronized encoding time, including internal tokenization | 0.1937 s |
| Checkpoint-loop wall time, including telemetry and saving | 2.2193 s |
| Power-capped checkpoint-loop throughput | 7.21 chunks/s |
| Local model load | 0.5698 s |
| One-chunk warmup | 0.3181 s |
| Sampled board power, min–max | 45.47–51.30 W |
| Sampled GPU temperature, min–max | 50.22–51.03 °C |
| Maximum sampled total GPU memory used | 1,212 MiB |
| CUDA peak allocated memory after warmup | 432.72 MiB |
| CUDA peak reserved memory after warmup | 476.00 MiB |

Power, temperature and total-memory readings were taken immediately before/after batches, not continuously during kernels. They do not establish instantaneous peaks. This is **power-capped throughput**, measured while a 100 W cap was enforced; the tiny workload did not demonstrate sustained operation at that cap. Encoding timing excludes load, warmup, telemetry and saving. The 16 short batches cannot support full-corpus runtime, other-model capacity, or thermal conclusions.

All batches were saved separately with hashes and inference/token counts. The explicit `--resume` path validated the completed checkpoint and skipped inference. Original partial and completed artifacts remain preserved. Curated receipts and telemetry: `results/power_capped_checkpoint_2026-11-14_v1/`.

## Validation and next gate

Required offline suite: 122 tests passed in 19.145 seconds after the final runner change, including fail-closed tests for incorrect/unreadable limits and telemetry command failure. Actual checkpoint execution verified model integrity, cache reuse and vector outputs. Resume validation ran without repeating GPU inference.

Stop here for measurement review before expanding. Keep batch size 1 and two CPU threads for the next authorized engineering step, with the same 100 W gate. Corpus admission and financial evaluation remain outside this checkpoint.
