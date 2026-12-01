# How stable are filing-based peers, and what do they tell us?

**Exploratory results for the 12-company SEC filing pilot.** The same six neural
configurations and lexical baseline were applied to saved Item 1A similarity
matrices. The new analyses use the six originally designated industry pairs and
the three previously inspected 21-session Yahoo adjusted-price return windows
ending August 31, September 30, and October 29, 2026.

## 1. Global similarity is stable enough to hide local changes

Across neural families at 192 tokens, the 66 pairwise similarity ranks had
Spearman correlations of **0.968–0.984**, yet each comparison replaced **3–5 of 24**
directed top-two memberships. Changing only the total-token budget from 192 to
320 changed the top-two sets of **3 of 12** firms for E5, **2 of 12** for BGE,
and **1 of 12** for Qwen. The matched source spans and fixed checkpoint conventions
within each budget make top-two overlap an interpretable downstream stability
measure. Model-family comparisons also vary training, tokenizer and prefix.
[Original stability analysis](pilot_stability_2026-11-03.md)

## 2. The neighborhoods recover recognizable industry structure

| Representation | Original partner ranked first / 12 | Original partner in top two / 12 | Mean rank percentile of the six industry pairs |
| --- | ---: | ---: | ---: |
| E5 192 | 10 | 11 | 80.0% |
| E5 320 | 9 | 11 | 81.0% |
| BGE 192 | 9 | 10 | 81.0% |
| BGE 320 | 10 | 11 | 82.3% |
| Qwen 192 | 11 | 11 | 81.0% |
| Qwen 320 | 11 | 11 | 82.1% |
| TF–IDF | 12 | 12 | 93.8% |

Rank percentiles use all 66 undirected pairs, with 0 assigned to the lowest
similarity and 1 to the highest. In each of the seven matrices, the six original
pairs uniquely maximize mean rank percentile among all **10,395** ways to match
the same 12 firms into six disjoint pairs. This is a comparison conditional on our
deliberately chosen companies and industry partners. The 10,395 matchings are
reference assignments, and the seven representations share the same firms and
source text. We do not use those counts as independent replications or as a
market-wide accuracy estimate. TF–IDF is a strong baseline for this particular
industry check, fitted to the full descriptive pilot corpus.

## 3. Market behavior differs from industry recovery

![Industry partner recovery, return rank correlation, and subsequent peer return correlation by representation](pilot_peer_economics.svg)

| Signal or peer definition | Return rank IC | Variance rank IC | Subsequent peer return correlation | Partial rank association with subsequent pair correlation |
| --- | ---: | ---: | ---: | ---: |
| E5 192 | 0.223 | 0.064 | 0.260 | 0.076 |
| E5 320 | 0.108 | −0.222 | 0.219 | 0.066 |
| BGE 192 | 0.170 | −0.324 | 0.266 | 0.076 |
| BGE 320 | 0.128 | −0.324 | 0.244 | 0.078 |
| Qwen 192 | 0.100 | −0.455 | 0.225 | 0.058 |
| Qwen 320 | 0.121 | −0.448 | 0.206 | 0.054 |
| TF–IDF | 0.022 | 0.100 | 0.231 | 0.108 |
| Trailing return-correlation peers | **0.249** | 0.130 | **0.340** | — |
| All other firms | 0.026 | −0.625 | 0.062 | — |
| Own trailing history | −0.026 | **0.625** | — | — |

Each column gives equal weight to each of three dates. Return rank IC is the
cross-sectional Spearman correlation of average prior 21-session compounded
peer returns with each focal firm's subsequent 21-session compounded return.
Variance IC substitutes prior 252-session and subsequent 21-session sample
variance. The own-history control uses the focal firm's corresponding statistic.
The all-other-firms feature is an arithmetic leave-one-out mean and reverses
the own-history ranking mechanically in a complete panel. Its variance IC
therefore mirrors the own-history IC with the opposite sign. The trailing price
control picks two neighbors using correlation over the prior 252 sessions.
Subsequent peer correlation averages directed edges in the same realized
21-session windows. The partial rank association removes linear effects of
trailing-correlation ranks and the six-pair indicator from both rank vectors
within a date before correlating them. It measures conditional association.

- **Returns:** the neural return IC means were **0.100–0.223**. The trailing
  correlation control reached **0.249**. E5's budget change reduced its mean IC
  from **0.223 to 0.108**, even though its global similarity rank correlation
  across budgets was **0.992**. E5 192 had window ICs **0.252, 0.501 and −0.084**.
- **Variance:** own trailing variance reached **0.625** rank IC. All
  representations underperformed that direct baseline. Five of six neural
  settings had negative average peer variance IC.
- **Co-movement:** neural peers averaged **0.206–0.266** subsequent return
  correlation, compared with **0.062** across all other firms and **0.340** for
  trailing price peers. The neural partial associations averaged **0.054–0.078**,
  and every text arm's partial association was negative in the October window.
  The earlier three-window covariance and portfolio variance losses likewise
  favored a simple text-free diagonal target over the calibrated text arms.
  [Earlier risk calibration results](risk_calibration_2026-11-14.md)
- **Identity sensitivity:** excluding XOM and rebuilding peers for all settings
  left all text arms below trailing price peers on mean return IC and
  subsequent co-movement. Neural return IC ranged **0.040–0.139** against
  **0.212** for price peers. Own variance rank IC was **0.642**. The JSON gives
  both samples and every window rather than selecting the best condition.

## Scope and next experiment

This follow-up yields three empirical distinctions. Global ranking stability
differs from peer membership stability. Recovering original industry partners
differs from recovering the best correlated return neighbors. Raw peer return
rank correlations are evidence about a specific feature and require a matched
model comparison to estimate incremental value. The three windows were
inspected in earlier risk work and provide limited time variation. Static
current-vintage representations, conditional availability dates, provisional
Yahoo identity links, and unknown model training cutoffs limit historical
interpretation. We report effect sizes and window variation for this pilot.

The paper's primary financial experiment is a retrospective CRSP comparison of
next-21-session return prediction error for a price-controls baseline and the
same baseline augmented with text-selected peer features. Compare against
trailing-price and dated industry peers, use time-varying filing selection and
training-only preprocessing, and report every encoder/budget cell with
date-dependent uncertainty. Volatility and covariance are secondary.
Item 1A is the main text source because we have preserved extraction and timing
provenance. Business descriptions are a natural filing-section comparison.
Timestamped news is a separate replication with its own timing and coverage
requirements. No new historical CRSP or news outcome entered these tables.

Related work motivates two different comparisons. Hoberg and Phillips construct
text-based peer groups from 10-K product descriptions. Campbell et al. study the
financial information content of mandatory risk disclosures. Here we test how
representation choices affect peer lists and their measured association with
market behavior. [Hoberg and Phillips, 2016](https://doi.org/10.1086/688176).
[Campbell et al., 2014](https://doi.org/10.1007/s11142-013-9258-3).

## Reproduction

From the installed project with the original ignored, hash-audited Yahoo pilot
files available, run:

```powershell
.\.venv\Scripts\python.exe scripts/run_pilot_peer_economics.py --market data/market/yahoo_pilot_v2 --output runs/pilot_peer_economics_reproduction/summary.json
```

[Design and definitions](pilot_peer_economics_design.md) ·
[Full results and input hashes](../results/pilot_peer_economics/summary.json) ·
[Script](../scripts/run_pilot_peer_economics.py) ·
[Proposed CRSP experiment](../docs/RETURN_EXPERIMENT_PROPOSAL.md)
