# Provisional historical Item 1A peer stability

Across the completed 192-token model comparisons, annual pairwise Spearman correlations had a range of **0.932 to 0.987** and top-two retention ranged from **65.0% to 100.0%**. The original 12-company pilot reported 0.968–0.984 and 79.2%–87.5%, respectively.

BGE and QWEN had the highest mean rank agreement (0.971) and the lowest mean top-two retention (74.7%).

The largest budget-related change was QWEN on 2021-08-31, which retained 17 of 22 directed memberships. Firms with changed peer sets include BAC, CAT, DE, TGT, WMT.

| Comparison | Years | Mean ρ (range) | Mean retention (range) | Changed firm-years | Pilot ρ | Pilot retained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| E5 192 / BGE 192 | 8 | 0.963 (0.945–0.978) | 84.9% (68.2%–100.0%) | 26 | 0.980 | 21/24 |
| E5 192 / QWEN 192 | 8 | 0.946 (0.932–0.971) | 75.7% (65.0%–86.4%) | 42 | 0.968 | 19/24 |
| BGE 192 / QWEN 192 | 8 | 0.971 (0.961–0.987) | 74.7% (68.2%–81.8%) | 44 | 0.984 | 19/24 |
| E5 192 / E5 320 | 8 | 0.993 (0.988–0.997) | 93.2% (86.4%–100.0%) | 12 | 0.992 | 21/24 |
| BGE 192 / BGE 320 | 8 | 0.989 (0.977–0.994) | 90.2% (81.8%–95.5%) | 17 | 0.995 | 22/24 |
| QWEN 192 / QWEN 320 | 8 | 0.990 (0.988–0.993) | 89.1% (77.3%–100.0%) | 19 | 0.990 | 23/24 |

Means weight the August snapshots equally. Repeated issuers and pairs are dependent, so the ranges summarize observed year-to-year variation and carry no independence-based uncertainty estimates. The pilot uses a different set of filings and includes XOM. Its peer-economics findings came from previously inspected pilot windows and are outside this descriptive comparison.

## Snapshots and processing

The saved conditional index provides 8 annual snapshots. Each uses the final indexed August session in that year. August is the last month present in every index year, including 2023. The analysis uses the same issuer and accession across all configurations on each date. JNJ has no candidate on the 2016 snapshot. The saved monthly index covers 2016 through August 2023, so it provides no snapshots for 2015 or 2024–2026.

Spearman correlations use the upper triangle of the cosine-similarity matrices. Top-two retention counts common directed peer memberships divided by twice the issuer count. Exact ties use ticker order.

The pinned models shared the full contiguous span plan within each budget. Each model used its pinned prefix and pooling, including prefixes and special tokens in the budget. The runner averaged unit-normalized chunk vectors equally, then normalized the document vector. It ran one model per process in float32 with batch size one and two CPU threads.

| Arm | Complete | Chunks | Pilot docs reused | Inference s | Session s | CUDA peak allocated MiB | Sampled board W |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| e5_192 | 129/129 | 8289 | 1 | 77.90 | 952.78 | 433.62 | 100.25 |
| bge_192 | 129/129 | 8289 | 1 | 80.73 | 121.54 | 433.55 | 100.71 |
| qwen_192 | 129/129 | 8289 | 1 | 377.18 | 421.05 | 2333.53 | 100.47 |
| e5_320 | 129/129 | 4761 | 0 | 58.31 | 1294.21 | 438.12 | 95.56 |
| bge_320 | 129/129 | 4761 | 0 | 58.49 | 98.21 | 438.05 | 96.65 |
| qwen_320 | 129/129 | 4761 | 0 | 315.90 | 358.46 | 2370.83 | 101.72 |

Completed 48 of 48 planned annual comparisons. The annual table identifies incomplete arms when applicable. Session time includes recorded launcher work inside each inference child, including input checks, model loading, tokenization, checkpoint writes and verification. Inference time counts newly encoded chunks. CUDA peak is allocator telemetry. The runner required an enforced 100 W limit at startup and before and after each newly encoded filing. Board power is the largest recorded sample around a filing and can differ from the enforced limit.

QA receipt SHA-256 `e0568fd208f63e0686f3fca478b6e6eac55a242bef81d86e4fbcb35d40447927`. The cohort contains 129 provisional candidates (six scoped human reviews and 123 automated-only), with XOM and both unresolved JNJ exhibits excluded. Timing remains conditional, text qualification and financial eligibility remain pending, and this analysis reads only the saved conditional index and candidate vectors for peer comparisons. Model training cutoffs are unknown.

[Annual table](../results/provisional_history_2026-12-01_v1/annual_stability.csv) · [Peer changes](../results/provisional_history_2026-12-01_v1/peer_changes.csv) · [Matched accessions](../results/provisional_history_2026-12-01_v1/snapshots.csv) · [Figure](../results/provisional_history_2026-12-01_v1/stability.svg) · [Original pilot](pilot_peer_economics_results.md)

From the repo root, run the following in PowerShell to verify and continue an existing run. For a fresh run, omit the resume flag.

```powershell
.\.venv-gpu\Scripts\python.exe scripts/run_historical_stability_batch.py --resume
```
