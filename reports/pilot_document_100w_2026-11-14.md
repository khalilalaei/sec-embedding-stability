# One complete pilot document at 100 W

Completed Microsoft (MSFT), accession `0001193125-26-323660`, original pilot Item 1A Risk Factors, filing date July 29, 2026. This is the complete existing pilot section, not the full 10-K. Descriptive pilot scope remains unchanged; no admission or financial evaluation was performed.

Output: `runs/pilot_document_100w_2026-11-14_v1`. Curated manifest, audit, telemetry and timing receipts: `results/pilot_document_100w_2026-11-14_v1/`.

Configuration: `intfloat/e5-base-v2`, revision `f52bf8ec8c7124536f0efb74aca902b2995e5bcd`; existing shared 192-total-token spans and `query: ` prefix. Float32 (model parameters checked), batch size 1, two CPU compute threads, tokenizer parallelism and TF32 disabled; one inference process on RTX 3070. No competing Python/LLM inference process was found; CPU tests completed before inference. Existing verified model copy was rechecked against pinned Git blob/LFS hashes. GPU cap was checked before load, warmup and each inference batch; every check required exactly 100 W.

| Measurement | Observed |
|---|---:|
| Complete document chunks | 82 |
| Prior validated chunks reused without inference | 16 |
| Newly encoded and saved batches | 66 |
| New synchronized encoding, including tokenization | 0.831773 s |
| Sum encoding time for all 82 chunks, across both sessions | 1.025486 s |
| Completion process end-to-end wall time | 31.412005 s |
| Runner time, including cache/model verification | 28.519029 s |
| Checkpoint loop, telemetry/saving/aggregation included | 9.175211 s |
| Model load / warmup | 0.582346 / 0.385449 s |
| New-session telemetry samples | 134 |
| Enforced limit in every sample | 100 W |
| Sampled power / temperature maximum | 51.76 W / 49.03 C |
| Maximum sampled total GPU used memory | 1,413 MiB |
| CUDA peak allocated / reserved after warmup | 433.014 / 476 MiB |

The 31.41 s process wall time covers this completion invocation, including imports and validation; it excludes the earlier 16-chunk session and the separate resume check. The prior session's 34 samples reached 51.30 W, 51.03 C and 1,212 MiB, so the combined sessions' sampled maxima are 51.76 W, 51.03 C and 1,413 MiB. Discrete pre/post-batch readings do not establish instantaneous kernel peaks or sustained thermal behavior.

Before inference, the interrupted benchmark was re-audited: zero completed jobs, 24 valid contiguous caches, all three pinned tokenizers' counts checked, 12 provenance-gated pilot records. The valid 16-chunk checkpoint was checked for matching model/configuration/document/cache, hashes, token counts, dimensions and norms before copying into the new output. Older full pilot outputs were preserved and were produced under other execution configurations; they were not substituted for this requested measurement.

All 82 saved float32 vectors are finite, normalized and 768-dimensional. The document vector is the normalized equal mean of normalized chunks; explicit resume recomputed this aggregation and checked exact equality. Document SHA-256: `4462318a199b11a07ce374650c069bb847d04f91844e6c614663c4040f31bdde`. Interrupted-run and seed-checkpoint file hashes remained unchanged.

Resume validated the complete document and all batches with no model load or inference, and all 87 pre-existing run files remained hash-identical. The initial partial checkpoint also supplied a real 16-to-82 continuation without repeating saved batches. Per-batch atomic manifests and an exclusive cross-run lock remain in force; unregistered artifacts stop for inspection.

Required suite passed: 124 tests in 19.900 s. The initial sandbox interpreter launch failed before creating output; the approved retry completed successfully. Stopped after this document.
