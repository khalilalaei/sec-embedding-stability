# Representative GPU benchmark proposal

Status: prepared, not run. Run after explicit text-review decisions are recorded. This is a throughput measurement and does not approve text for financial evaluation. Hardware already verified: RTX 3070, 8 GiB VRAM, driver 621.14, Python 3.11.9, PyTorch 2.14.1+cu130.

## Fixed proposed documents

Choose the lower word-count median among each issuer's original QA sample members, using v2 words and accession as tie-breaker. This yields 12 documents spanning 3,070-16,573 words; selection uses no model or financial outcomes. If a selected document fails review, record that failure and deterministically select the next eligible document in the same sorted issuer list. Never silently replace it.

| Issuer | Accession | V2 words |
|---|---|---:|
| BAC | 0000070858-26-000157 | 16,573 |
| CAT | 0000018230-15-000061 | 7,995 |
| CVX | 0000093410-21-000009 | 4,347 |
| DE | 0001558370-19-011614 | 6,059 |
| JNJ | 0000200406-22-000022 | 5,952 |
| JPM | 0001628280-26-008131 | 15,467 |
| MRK | 0000310158-21-000004 | 10,413 |
| MSFT | 0000950170-23-035122 | 10,026 |
| ORCL | 0001564590-22-023675 | 11,053 |
| TGT | 0000027419-15-000012 | 4,602 |
| WMT | 0000104169-21-000033 | 9,577 |
| XOM | 0000034088-21-000012 | 3,070 |

## Measurement contract

1. Inventory existing model/chunk/embedding caches before inference. Use `configs/models.pilot_2026-11-03.lock.json` unchanged: E5 `f52bf8ec8c7124536f0efb74aca902b2995e5bcd`, BGE `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a`, Qwen `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`. Store model cache outside Git/OneDrive.
2. Cache contiguous shared character spans once for each 192/320 total-token budget, requiring every pinned tokenizer to fit each span with its exact model prefix and special tokens. Cache keys include corpus/text hashes, all tokenizer revisions, prefixes, budget and chunker code hash. Verify contiguous full character coverage and no truncation. Retain word and per-model token counts.
3. Run one model at a time. Baseline float32; batch sizes E5/BGE 8, 16, 32 and Qwen 4, 8, 16. Try each configuration once after a short untimed warm-up; record OOMs and smaller successful batches. Any float16 experiment is a separate labeled configuration requiring numerical agreement checks against float32.
4. Synchronize CUDA before/after timed encoding, reset peak-memory statistics, and separate download/load/chunk/tokenize/encode/aggregation timings. Record chunks/sec, tokens/sec, documents/sec, padding and batch size, dtype, device, total/free/peak allocated/peak reserved VRAM, wall time, package versions and failures. Do not infer capacity from GPU specs.
5. Batch cached inputs across documents while preserving document IDs, chunk order and offsets. Equal mean of normalized chunk vectors followed by document L2 normalization remains fixed. Check output finiteness, dimension and norms, and compare a document processed alone against cross-document batching before scaling.
6. Checkpoint documents/jobs into new versioned outputs. Project 400/800-document runtime from observed chunk counts and encoding rates, reporting tokenization/load overhead separately and the sample's limitations. No historical financial losses are computed.

The existing `cli.embed` recomputes shared boundaries and lacks a durable shared-chunk cache and per-document checkpointing. Those are implementation prerequisites for this proposed benchmark/scaling workflow; this document does not claim they already exist.
