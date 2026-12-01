# Proposed financial study protocol for faculty review

**Active review rules:** [sampling QA](CORPUS_QA_POLICY.md), authorized by the project owner, supersedes blanket individual-human text approval below. [Acceptance availability](ACCEPTANCE_AVAILABILITY_PROPOSAL.md) remains proposed and financial identity/design gates remain. No faculty endorsement. Prior file archived in history/pre_sampling_qa_2026-11-22.

**November 22, 2026 amendment:** the active proposal is [Return experiment proposal](RETURN_EXPERIMENT_PROPOSAL.md). Returns replace correlation/covariance as the primary financial outcome; volatility is secondary and covariance is a secondary extension. Robustness remains central. December 5 is a progress milestone, with research continuing next quarter. This is a proposed design, not approval to compare outcomes or admit pending text.

The previous protocol is preserved verbatim in [superseded history](history/FINANCIAL_STUDY_PROTOCOL_superseded_2026-11-22.md). The text below is superseded historical rationale, including its co-primary risk tasks, deadline and multiplicity families; use the linked current proposal for all new work.

## Superseded November 14 proposal

Draft dated November 14, 2026. Owner: Khalil Alaei. **Proposed, not preregistered, approved, implemented, or completed.** This document authorizes no financial execution and changes no corpus admission decisions. The proposed choices below must be reviewed, converted into a versioned configuration, tested and committed before inspecting any new outcome or loss. Amendments must state what evidence was already seen. A December 5 draft can report feasibility and limitations if these gates are not met; it need not claim predictive success.

## Questions and interpretation

1. Primary: Does company-specific Risk Factors text similarity add information about subsequent return correlation and covariance beyond sector/industry and past return relationships?
2. Secondary: Do fixed text-peer summaries add information about subsequent realized volatility and returns beyond simple price controls?
3. Stability: When source inputs, eligible dates, controls and estimators are held fixed, do the sign, size and uncertainty of financial conclusions survive changes of embedding model and chunk budget?

The estimand is conditional out-of-sample predictive information within the selected eligible-company sample, not a causal effect of disclosure or evidence of tradable alpha. Correlation, covariance, volatility and return endpoints are distinct; improvement on one does not establish improvement on another. All negative, null and failed arms remain visible.

## Evidence already inspected

- The 12-company descriptive embedding/peer pilot, all currently inspected 2024–2026 observations and the November 2, 2026 price/risk snapshot are development evidence. Treat the full existing Yahoo pilot return file and all summaries derived from it as development data.
- The three inspected decision closes are July 31, August 31 and September 30, 2026. Their 21-session evaluation blocks are August 3–31, September 1–30 and October 1–29. The incomplete October candidate was excluded, not shortened. The raw-blend, score-level and calibrated studies all reuse these blocks.
- Raw neural cosine blends performed poorly against price-only portfolio variance accuracy. Calibration improved some matrix-entry losses against that baseline, but extra diagonal shrinkage outperformed every calibrated text arm on both aggregate risk losses. These findings motivated stronger controls and are not fresh validation. See [risk accuracy](../reports/risk_accuracy_2026-11-14.md), [calibration](../reports/risk_calibration_2026-11-14.md), and [score-level comparison](../reports/score_level_comparison_2026-11-14.md).
- Today's single-document engineering measurements, earlier model/budget choices, weight 0.25 and calibration rule are also development choices. Inference runs on old filings do not create new independent financial observations.

No currently inspected period may be relabeled as untouched. Before reserving the proposed test, audit access logs and all project outputs for prior inspection of those labels or summaries. An unknown inspection history is not proof of an untouched test. If contaminated, record that fact and propose a different genuinely uninspected or prospective panel before unsealing it; otherwise report the whole study as exploratory. A complete prospective financial test is not promised inside the deadline.

## Cohort, identifiers and review gates

Proposed target: 100 companies over roughly eight formation years, with 50 only as a documented source/compute-feasibility fallback decided without new outcomes. A fixed current-company frame is acceptable only as a selected-survivor cohort. It is not representative of US firms, and is not point-in-time S&P 500 membership. The existing 12 deliberately selected firms do not by themselves meet this target.

Before expanding, archive and hash a dated public company/CIK frame; sort by numeric CIK and choose the first 100 with pre-outcome verified historical source and security-link feasibility. Log every skipped CIK/reason, publish the complete selected list and sector distribution, and freeze it before obtaining new loss summaries. This mechanical rule is reproducible but does not remove selection/survivorship bias. Do not require future price completeness to enter the cohort. If no defensible frame is available, leave this gate unresolved rather than silently choosing firms by convenience or performance.

Use effective-dated permanent security identifiers and one prespecified primary common-equity security per issuer. Tickers are aliases. Document share-class choices, mergers, spin-offs, delistings, dividends, splits and successor links. XOM or predecessor/successor stitching requires explicit source-supported treatment before inclusion; no automatic backward extension of today's ticker. Preferred returns are licensed dividend/delisting-aware total returns with documented access; a vendor-adjusted-price fallback is a separately labeled proxy and requires a frozen missingness/corporate-action policy. Never drop a large return simply because it hurts a model.

Expanded extracted sections remain candidates, not admitted financial text. Require recorded reviewer, date, boundary/cleanup scope, source/text/map hashes and explicit financial-use availability/identity approval. Distinguish AI-assisted, author and independent human review. Preserve JNJ full-exhibit referral scope as an explicit unresolved comparability decision; machine extraction success is insufficient. Freeze exclusion rules and publish sample flow. Data access, historical industry links, exact company list and independent review are unresolved faculty gates, not assumed completed inputs.

## Filing availability and information sets

At each formation close, use each company's latest *eligible original 10-K*, not its latest present-day filing applied backward. Exclude 10-K/A in the main design; any amendment sensitivity is a separate frozen analysis with its own public timestamp. Use the complete approved Item 1A and exact source version. No future backfill of missing text; absent eligible text makes that company unavailable for the matched text comparison at that date.

Record fiscal/report date, filing date, SEC acceptance timestamp, source-header timezone evidence, first-public-availability evidence and retrieval timestamp separately. Matching acceptance clocks does not establish original public availability. Proposed conservative rule: after independently reviewed public availability, wait until the close of the first XNYS session whose local date is strictly later than the availability local date. Formation can use the filing only at/after that eligibility close; labels start with the following session's close-to-close return. This is a stated daily-data approximation, not an intraday execution claim. Unresolved timing/conflicts remain excluded/pending. Log exact filing/security IDs at every firm-date and the actual calendar version.

All learned vocabulary/IDF, scaling, imputation if permitted, calibration, PCA and model fitting use only information permitted before the decision. No cross-sectional future standardization. Neural checkpoints are fixed, but their base pretraining, embedding fine-tuning and distillation cutoffs remain **unknown**. November embeddings of earlier outcomes are retrospective. Filing timing compliance, source hashes and a chronological test do not prove absence of model-training look-ahead. Later evidence about training dates must be logged, not inferred from release dates.

## Proposed chronological schedule

Use month-end XNYS closes; roll calendar month-end back to the last session. Use 252 trailing valid session returns and at least 200 observations per security, then require a common complete 252-session panel for each covariance comparison. Log both gates; no pairwise covariance patching. A date with fewer than 30 eligible companies is excluded from inferential aggregation and still listed. Use identical eligible firms/pairs across all representations and controls on a given date. Report missingness by period/company and distinguish this matched estimand from the full selected cohort.

| Role | Proposed formation dates | Permitted use |
|---|---|---|
| Training/development | January 2016–December 2018 | Fit procedures and expanding historical training examples; obtain at least 2015 price/source history first |
| Chronological validation | January 2019–December 2020 | Select only the finite grids below, using earlier fully observed labels |
| Reserved retrospective evaluation, subject to inspection audit | January 2021–August 2023 | One locked evaluation of every arm; no adaptation from test summaries |
| Already inspected development | Existing 2024–2026 evidence | Diagnostics only, excluded from reserved-test inference |

Primary horizon is exactly the next 21 sessions; sensitivity is exactly the next 63. Purge any training/validation anchor whose longest (63-session) label reaches the next split. Reserved anchors require all 63 future sessions to end by December 29, 2023, so no label reaches inspected 2024 data. Do not shorten incomplete horizons. Report realized anchor counts and exclusions. This schedule is a proposal, not a certification that 2021–2023 labels are uninspected.

Within validation, use expanding chronological folds, fitting on prior fully matured labels only. Choose one global hyperparameter per task/arm by equal-date mean validation loss; ties choose stronger regularization, then smaller text weight. Freeze parameters at the end of validation. For the reserved test, expand fitting at each date using only training/validation labels (no reserved-period supervised labels), while trailing price inputs and the specified unsupervised trailing calibration can update through that decision close. Do not choose a winning model on the reserved test. Scaling is refit on permitted training rows only. Require at least 24 eligible reserved dates and 30 firms/date for proposed inferential summaries; otherwise report descriptively and explain low power.

## Representations and fixed experiment grid

Use the three locked revisions in `configs/models.pilot_2026-11-03.lock.json`: E5/BGE/Qwen, each at 192 and 320 total tokens, plus a whole-section TF-IDF cosine control (seven representations). Keep shared contiguous full-coverage character spans for each budget, exact tokenizer revisions, prefixes, special tokens and checkpoint pooling. E5 uses symmetric `query: `, BGE no prefix, Qwen the locked symmetric instruction. Normalize each chunk, equally average all chunks, then normalize the document. Model-family comparisons include tokenizer/training/prefix differences; they do not identify architecture alone. Checkpoints, settings and pair counts are not independent replications.

Proposed TF-IDF: lowercase word unigrams, token pattern `(?u)\b\w\w+\b`, no stop list, sublinear TF, smoothed IDF, L2 normalization, `min_df=1`, maximum 20,000 features. Refit vocabulary/IDF only to approved filings available before each decision, then transform that date's documents; no full-panel fit. Log empty/OOV cases. Keep no learned PCA in the primary score-only tasks. Zero vectors and missing embeddings are failures/exclusions, never fabricated neutral similarities.

### Co-primary endpoint A: future correlation information

For unordered firm pairs, target the Fisher transform of the centered next-21-session sample correlation; clip correlations to `[-1+1e-6, 1-1e-6]` before transforming. Require complete future daily observations; apply an identical validity mask to paired predictions. Constant-return series yield an undefined correlation and a logged exclusion, not zero.

Fit a ridge baseline with intercept and predictors: Fisher-transformed trailing 252- and 63-session correlations, absolute difference in log trailing daily variance (floor `1e-12`), and indicators for same historical 2-digit and 4-digit SIC. Treat SIC as coarse sector/industry proxies; the original six selection pairs are not a taxonomy. Freeze the point-in-time SIC source and code mapping first. Augment the identical baseline with one text cosine score. Standardize nonconstant predictors on training data only; leave constant columns zero. Use date weights so each date has total weight one, shared across its eligible pairs. Ridge penalty grid: `[0.1, 1, 10, 100]`, objective weighted mean squared error plus penalty on standardized slopes; intercept unpenalized. Fit each arm with the same tuning budget.

Primary loss is per-date mean squared Fisher-z error, then equal mean across dates. Positive delta means baseline loss minus augmented loss is positive. Report correlation-scale error and residual/within-sector diagnostics descriptively. Pair regression is an information test, not a PSD covariance estimator.

### Co-primary endpoint B: covariance information

Fit centered Ledoit–Wolf covariance B to the trailing common 252-session returns; D is its diagonal volatility matrix. Evaluate against centered next-21-session sample covariance S (ddof=1), in daily decimal-return units. Loss is mean squared error over unique off-diagonal entries, averaged equally across dates; retain full-entry loss and absolute units as diagnostics. The short-window S is a noisy proxy, not true latent covariance.

Use these text-free references: B; `0.75 B + 0.25 diag(B)`; a 25% blend toward past-price constant correlation; and a 25% blend toward a sector/industry kernel. Build the industry correlation kernel as the equal mean of same-2-digit and same-4-digit SIC block kernels, each diagonal one; verify PSD. Clamp the past-price average off-diagonal correlation to `[-1/(n-1), 1]`. Missing industry data cannot be silently treated as a shared industry.

For text Gram K, use the existing trailing-only calibration `alpha = clip(sum(K_ij R_B,ij)/sum(K_ij^2), 0, 1)` over i<j, zero if denominator zero. Set `K_cal=(1-alpha)I+alpha K`. Choose one text-free reference B* by validation loss alone, lock it, and augment as `(1-lambda) B* + lambda D K_cal D` with lambda in `[0, 0.10, 0.25]`, chosen using validation only. Include a score-level control that replaces K by `(1-c)I+c11'`, with c its mean off-diagonal score and the same fitting/tuning procedure. Also retain a matched-strength diagonal control for each fitted shrinkage arm. These controls test whether any apparent gain is due to generic shrinkage or mean score rather than company-specific text.

The primary inferential comparator is the single validation-selected B*, not the weakest baseline. Report all references, including adverse comparisons with diagonal/sector/level-only controls. A gain only against B, or failure to beat level-only, cannot establish company-specific text value. Verify symmetry, security order, units, finite entries and PSD for every estimate. Do not optimize portfolios in this scoped study. Secondary portfolio diagnostic: squared error in fixed equal-weight variance `w' C w` versus `w' S w`; no transaction-profit claim.

### Secondary volatility and returns

Per firm-date, next-21-session realized daily variance is the centered sample variance (ddof=1); annualized volatility is its square root times sqrt(252), for reporting. Fit ridge to log variance (floor `1e-12`), using log trailing 21-, 63- and 252-session variance, past 21- and 252-session compounded return, and historical 2-digit SIC indicators. Forecast variance by exponentiating the fitted log forecast with no fitted test-period correction. Primary volatility loss for this secondary task is `v/v_hat - log(v/v_hat) - 1` (QLIKE), applying the same floor to positive quantities; retain log-variance MSE as descriptive sensitivity.

The return target is next-21-session compounded total return, in decimal units. Baseline predictors are past 21-session return, momentum over sessions t-251 through t-21, log trailing 21- and 252-session variance and historical 2-digit SIC indicators. Include an intercept; the ridge/standardization/finite-grid rules match endpoint A. Main secondary return loss is squared prediction error; report out-of-sample R-squared relative to this baseline and per-date rank IC descriptively. No trading strategy, financial statement controls or cost assumptions are silently added.

Text augmentation for each secondary task adds only two features: trailing 252-session daily variance and past 21-session compounded return averaged over the firm's top-5 text peers, excluding itself, with stable security-ID tie-breaking. All peer characteristics are known at formation; future peer outcomes are never predictors. Include matched top-5 industry and trailing-correlation peer features as text-free controls, with identical eligible universes. Fix k=5, with no test-period selection; require at least six firms. Aggregate loss within date then equally across dates. Repeat the same frozen procedures at 63 sessions as secondary horizon sensitivity. No new models, feature search or test-based tuning.

## Dependence, multiplicity and stability reporting

Use the date as the primary evaluation unit: first aggregate over all eligible pairs or firms, then analyze the paired date-level loss-difference series. Do not use iid pair/firm-month standard errors. Keep the full cross-section, all arms and all endpoint deltas together when resampling time.

Proposed uncertainty: circular moving-block bootstrap of consecutive formation months, fixed length 3 months (covers overlapping 63-session labels), 9,999 resamples, fixed RNG seed 20261114. Report paired 95% percentile intervals; compute two-sided p-values from the null-centered block-bootstrap mean distribution with a plus-one correction. These describe time-series uncertainty conditional on the selected firms, not population-company uncertainty. Report sensitivity with block lengths 6 and 12 descriptively and flag few-effective-block/short-panel limitations. No claim that 32 months deliver strong asymptotic calibration. Company deletion diagnostics may describe concentration; they are not independent replications.

The confirmatory *proposal* has 14 two-sided comparisons: seven representations for each of the two co-primary 21-session endpoints, each versus its specified text-free comparator. Apply Holm family-wise correction across all 14 at 0.05; publish raw and adjusted p-values and unadjusted intervals labeled as such. Require positive mean delta plus the corrected threshold for a directional improvement claim; assess the stronger-control caveats above as well.

Secondary family: 21-session volatility, return and equal-weight portfolio losses (21 comparisons), plus the same five financial endpoints at 63 sessions (35 comparisons): 56 total. Apply Benjamini–Hochberg at q=0.10 to this complete secondary family, explicitly exploratory and subject to its dependence assumptions; do not promote it to confirmatory evidence. Other diagnostics, block-length sensitivities and stability summaries carry no significance claims. Retain failed/unavailable hypotheses in the planned ledger, disclose reasons and never reduce the multiplicity family to successful arms.

For each endpoint show every representation's loss and delta, interval, sign, fraction of arms with positive delta, range and worst case. Report the three 192-vs-320 paired changes and three model-pair contrasts at each budget descriptively, including sign reversals and control-ranking changes. Relate variation from model/chunk choice to the size of any claimed gain. No best-setting-only table, vote-count significance or claim of independent evidence from six neural configurations.

## Freeze, verification and faculty decisions

Before new outcomes: resolve the frame/100-vs-50 gate, licenses/return provider, permanent links/corporate actions, historical SIC, independent review and availability evidence, proposed split inspection audit, missingness rules and whether the sample supports the stated uncertainty plan. Faculty may revise this draft; record revisions before a signed/configured freeze and do not call that retrospective freeze preregistration.

Then hash protocol/configuration, corpus versions, cohort ledger, security/industry/availability tables, calendar, model locks, code commit and data snapshot. Write synthetic timing/eligibility, past-only transform, split-purge, ordering/PSD, loss and dependence-resampling tests before execution. Maintain an access-controlled/uninspected evaluation receipt and a full model failure ledger. Run the reserved panel once only after these gates; any later modifications are explicitly post-evaluation exploratory work. A reproduction run can verify identical computations but supplies no new statistical replication.

Current status: proposal drafted only. No new financial outcomes inspected or experiments run by this task; corpus admission remains unchanged.
