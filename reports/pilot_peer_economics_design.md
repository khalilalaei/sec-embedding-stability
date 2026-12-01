# Pilot design for peer stability and financial behavior

Use the frozen 12-company Item 1A pilot and the same three previously inspected
21-session windows (August, September and October 2026). Use all six neural
model/budget settings and the frozen lexical baseline. The original sector-pair
labels were assigned in advance of the original pilot. This follow-up design is
exploratory. Its analysis specification was written before computing these
new statistics on the saved inputs.

1. Do changes in encoder or token budget alter actionable neighborhoods? Use
   Spearman across the 66 off-diagonal pairs, directed top-two membership
   retention and firm-level set changes. Report every model/budget arm.
2. What do the neighborhoods capture? Compare each arm's recovery of the six
   original sector partners and the mean global rank percentile of the six
   pairs. Compare the latter to all 10,395 perfect matchings of these same
   firms. This conditional reference distribution uses complete matchings,
   preserving one partner per firm and the fixed similarity matrix.
3. Do the chosen peers have economic meaning? Use three simple diagnostics
   per previously inspected window. (a) Spearman rank IC between an equal
   mean of peers' prior 21-session compounded returns and the focal firm's
   subsequent 21-session compounded return. (b) The corresponding rank IC
   from peers' prior 252-session sample variances to subsequent 21-session
   sample variances. Use identical two-peer features for trailing-correlation
   peers. Also report own-history and all-other-firm means. These are raw
   feature diagnostics without fitted coefficients. (c) Report the mean next
   window correlation of each directed peer list and the whole-matrix partial
   rank correlation of text similarity with subsequent pairwise correlation
   after projecting both ranked quantities on trailing-correlation ranks and
   the original matched-pair indicator within each date. This last quantity is
   a conditional association computed with realized outcomes.

All comparisons use the same firms and windows. Break exact ties by ticker.
Exclude XOM as a separate sensitivity for financial diagnostics, rebuilding all
peer sets on the same remaining names. Summarize dates equally, show all date
results and avoid inferential p-values for financial diagnostics. Three windows
and overlapping predictors do not provide a reliable sampling distribution.
Pilot Yahoo adjusted-price return proxies and assumed filing availability
remain the scope of this analysis. Do not use the 129 historical candidates
or claim eligibility, profitability, a fresh holdout or financial forecasting
performance from these results.

The formal next experiment remains returns-first with a dated CRSP panel.
Predeclare 21-session compounded total return, the chronological split and
ridge baseline, then compare the baseline against identical peer features
selected by embeddings, past prices and documented industry. Primary
comparison is incremental equal-date MSE. Use volatility as a secondary outcome
and covariance as an extension. Audit inspected dates before naming a holdout.
An approved historical time-varying text panel is required. News can be a later
out-of-source replication with separately validated timestamps and coverage.
