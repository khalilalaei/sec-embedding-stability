# CRSP return pilot and longitudinal filing stability

This report records the completed December pilot and its date-level diagnostics. The figures are researcher-reported outputs from the local sprint checkout. The local results and audit files below contain the underlying evidence for reproduction.

## Research question and design

The pilot tests whether filing embeddings add predictive value to the selection of equity peers for 21-trading-session return forecasts. The sample uses 11 resolved issuers with CRSP CIZ daily total returns. All eight models use the same firm-dates. The price-only ridge uses the focal firm's 21-session compounded return, momentum over the earlier 231 sessions, and log return variances over 21 and 252 sessions. Each peer-augmented ridge adds the mean trailing 21-session return and mean trailing 252-session variance of five peers. Price peers are selected by trailing 252-session return correlation. Text peers are selected by cosine similarity of then-eligible Item 1A document embeddings from E5, BGE or Qwen, each at 192 and 320 tokens.

Filing eligibility uses the first XNYS close on a later New York calendar date after acceptance. This is a proxy for availability. First public dissemination was not independently verified. Effective-dated PERMNO mappings govern market joins. The label compounds the next 21 daily total returns after formation. Ridge coefficients and scaling are learned chronologically, with penalties chosen on validation data only. The final fit used labels available before January 1, 2021. Reserved outcomes entered scoring only. MSE weights firms equally within a formation date and then weights dates equally.

| Split | Formation period | Firms | Dates | Matched firm-dates |
|---|---|---:|---:|---:|
| Training | 2016–2018 | 11 | 33 | 350 |
| Validation | 2019–2020 | 11 | 21 | 231 |
| Reserved evaluation | January 2021–August 2023 | 11 | 32 | 352 |

## Historical text and peer stability

The original 143-source inventory contains 129 in-scope Item 1A filings after excluding the 12 XOM cases and two unresolved JNJ exhibit cases. All 129 were embedded for each of the six neural configurations. Each 192-token arm used 8,289 chunks, and each 320-token arm used 4,761. The 48 annual comparisons match issuers and accessions at the last indexed August session of each year from 2016 through 2023. There are 10 issuers in 2016 because the saved index had no JNJ candidate for that slot, and 11 each year after. These means weight years equally. Repeated firms and company pairs make the results descriptive.

| Comparison | Mean similarity-rank Spearman | Mean top-two retention | Changed firm-years |
|---|---:|---:|---:|
| E5 versus BGE, 192 | 0.963 | 84.9% | 26 |
| E5 versus Qwen, 192 | 0.946 | 75.7% | 42 |
| BGE versus Qwen, 192 | 0.971 | 74.7% | 44 |
| E5, 192 versus 320 | 0.993 | 93.2% | 12 |
| BGE, 192 versus 320 | 0.989 | 90.2% | 17 |
| Qwen, 192 versus 320 | 0.990 | 89.1% | 19 |

Across encoder pairs at 192 tokens, annual Spearman correlations ranged from 0.932 to 0.987 and annual top-two retention from 65% to 100%. BGE and Qwen had the highest mean rank agreement of the three encoder pairs and the lowest mean top-two retention. At least one peer changed in 44 of their 87 observed firm-years. The results reinforce the distinction between global similarity agreement and local peer membership.

## Forecast results

| Model | Equal-date MSE | Change vs price-only | Change vs trailing-price-peer |
|---|---:|---:|---:|
| Price-only ridge | 0.006920845 | — | — |
| Trailing-price-peer ridge | 0.006910061 | −0.156% | — |
| E5, 192 | 0.006922455 | +0.023% | +0.179% |
| BGE, 192 | 0.006922343 | +0.022% | +0.178% |
| Qwen, 192 | 0.006918194 | −0.038% | +0.118% |
| E5, 320 | 0.006922776 | +0.028% | +0.184% |
| BGE, 320 | 0.006922252 | +0.020% | +0.176% |
| Qwen, 320 | 0.006917878 | −0.043% | +0.113% |

Lower MSE is better. The trailing-price-peer ridge had the lowest MSE. Both Qwen configurations slightly improved on price-only ridge, and all six text configurations underperformed the matched trailing-price-peer model. These differences are fractions of a percent in MSE.

## Date-level diagnostics

For each omission the scoring average was recomputed on the remaining 31 dates using the original predictions.

| Text model | Wins vs price-only | Wins vs trailing-price-peer | Single-date omissions reversing price-only comparison | Single-date omissions reversing trailing-price-peer comparison |
|---|---:|---:|---:|---:|
| E5 192 | 19 | 14 | 12 | 0 |
| BGE 192 | 19 | 15 | 12 | 0 |
| Qwen 192 | 19 | 15 | 16 | 0 |
| E5 320 | 19 | 14 | 12 | 0 |
| BGE 320 | 19 | 15 | 12 | 0 |
| Qwen 320 | 19 | 16 | 15 | 0 |

September 30, 2022 contributed most against text for every variant against both baselines. May 31, 2022 contributed most in favor of text against price-only. Omitting it reversed both Qwen gains. October 31, 2022 contributed most in favor of text against trailing-price peers. All six text configurations had higher MSE than trailing-price peers after each of the 32 omissions. Win counts measure frequency, while MSE measures the size of the squared errors.

## QA, scope, and reproducibility

- The independent automated extraction cross-check matched all 129 embedding inputs and verified JPM 2016's recovered section and 15 removals and Deere 2017's five retained dash conversions. It removed zero projected pilot rows. Its versioned receipt applies to this exploratory pilot. Human review records and the expanded study's QA policy remain separate.
- The local record reports 168 passing tests and unchanged pilot code at `29a4056`. Pilot execution was recorded at `2009716`. Earlier local milestones are `d309b4c` and `33c4d59` for historical inference and results, `3a43491` for the return runner, and `082b6a4` for review preparation.
- The reviewed logs showed no prior CRSP model scores or loss comparisons for the reserved dates. Manual or unlogged inspection remains unknown. Those dates and pilot firms now contribute development evidence.
- The selected 11 issuers, 32 shared formation dates, retrospective embeddings, timing proxy, and small paired loss differences limit inference. Leave-one-date-out checks are descriptive and do not give confidence intervals or establish significance.
- Local evidence paths include `data/history/crsp_pilot_automated_qa_2026-12-02_v1.json`, `data/market/crsp_return_feasibility_v1/results.json`, `data/market/crsp_return_feasibility_diagnostics_v1.md`, and `results/provisional_history_2026-12-01_v1/annual_stability.csv`. The forecast runner is `scripts/run_matched_crsp_return_pilot.py` on the local sprint. Licensed returns, mappings, vectors and row-level predictions stay local.

The next experiment checks whether the result persists on a broader historical cohort selected independently of losses. See the [expansion runbook](../docs/EXPANDED_CRSP_REPLICATION.md) and [expanded experiment proposal](../docs/RETURN_EXPERIMENT_PROPOSAL.md).
