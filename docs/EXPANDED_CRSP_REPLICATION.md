# Expanded CRSP replication runbook

The [completed CRSP pilot](../reports/crsp_return_pilot_results.md) is the development benchmark. The replication asks whether adding 10-K Item 1A text peer features reduces 21-session forecast error beyond own-stock features and beyond peers selected by trailing return correlation. Its first executable task is to retrieve dated security and identity metadata using the same quarterly CIZ product that supplied the pilot.

## Retrieve the historical frame

From the desktop project's sprint branch, bring in the published documentation and script using `git fetch origin` followed by `git merge origin/main`. Preserve local pilot commits and any unrelated edits. The queries use the existing read-only WRDS session and its hash-verified table and column catalogs. When a live session with a completed catalog is already available, reuse its path. Otherwise start a session and authenticate in the terminal.

```powershell
.\.venv\Scripts\python.exe scripts/wrds_session.py --output data/market/wrds_expansion_frame_v1 --serve-seconds 1100
```

After discovery completes, run this in a second PowerShell window from the same repository root.

```powershell
.\.venv\Scripts\python.exe scripts/queue_wrds_expansion_frame.py --session data/market/wrds_expansion_frame_v1
```

The requests return dated CIZ security-history rows and all candidate CCM/Compustat links for the resulting PERMNOs, including unresolved and competing identities. The query window overlaps the proposed January 2016–August 2023 formation range. The SQL uses the pilot's `EQTY / COM / NS / CORP` definitions, retained as the initial frame specification. Validate the observed product definitions and document any protocol change before selecting the cohort. The frame includes securities whose eligible histories end before the study cutoff. Current ticker membership does not define eligibility. Inspect completion status and hashes in the session manifest before using the outputs. If a request times out, preserve its receipt and partition the same query by date interval or PERMNO range without changing eligibility.

These two requests retrieve metadata only. Keep CSVs, manifests and query results in the ignored local session directory. Credentials and authentication stay in the user's terminal. The script has been tested against synthetic catalogs and queues. Live WRDS output is pending.

To retrieve the matching Compustat issue identifiers and CUSIPs alongside the four CIZ flag definitions, queue the supporting metadata in the same session.

```powershell
.\.venv\Scripts\python.exe scripts/queue_wrds_expansion_frame.py --session data/market/wrds_expansion_frame_v1 --support
```

When the frame and links are complete, verify the receipts and start the local ledger.

```powershell
.\.venv\Scripts\python.exe scripts/validate_wrds_expansion_frame.py --session data/market/wrds_expansion_frame_v1 --output data/market/wrds_expansion_validation_v1
```

The validator counts distinct eligible PERMNOs and candidate CIKs on the saved formation calendar. It retains missing and competing identity evidence and ranks all candidate CIKs numerically, including rows that need to be skipped or reviewed. It reuses the audited SEC inventory where available and records the remaining filing inventory as pending. Compustat issue/CUSIP matches are supporting evidence for identity review. Historical CIK corroboration and class or corporate-action decisions are still needed for admission.

## Freeze the cohort and information dates

1. Archive the frame, raw query receipts, data dictionary and interval coverage. Inspect gaps and open-ended records. Resolve candidates using historical CCM primary LC/LU links, date intervals, Compustat issue evidence, CUSIP, and SEC issuer identity. Apply the proposal's primary-issue rule and document any residual ties. Record rejected, ambiguous and unavailable cases. A backlink to a current Compustat CIK is candidate evidence and requires corroboration.
2. Follow the [proposed cohort rule](RETURN_EXPERIMENT_PROPOSAL.md#expanded-universe-proposal-independent-of-performance). Rank issuer CIKs numerically and take the first 100 that meet filing-source and identity feasibility. The first 50 are the smaller planned run if measured capacity requires it. Decide from source coverage and measured processing capacity before inspecting new losses. Publish the full candidate/skip ledger locally and summarize aggregate inclusion counts. This ordering can favor older or better documented issuers. Track complete and incomplete outcome coverage downstream as sample flow, separate from entry into the universe.
3. Reuse the original filing collection, embedding model locks, source verification and dated calendar, with separate output versions for new firms. Evaluate whether source, identity or text-qualification exclusions shrink formation coverage below the proposal's minimums. Use the expanded [corpus QA policy](CORPUS_QA_POLICY.md) and record decisions on publication timing, historical SIC sources and any unresolved corporate actions. The pilot's automated receipt is scoped to the pilot.
4. Treat the completed 11-firm pilot and the other already inspected periods as development evidence. The planned January 2021–August 2023 window overlaps the completed pilot. If used for the larger experiment, separately report newly added firms and describe it as a retrospective replication with shared dates. A strict fresh-confirmation claim needs previously uninspected evaluation evidence and a separate analysis freeze. Old outcomes evaluated using today's embeddings remain retrospective.

## Run the economics comparison

Start from the [frozen pilot result](../reports/crsp_return_pilot_results.md) and the [expanded return proposal](RETURN_EXPERIMENT_PROPOSAL.md). Keep the target, price-only variables, top-five correlation and text peer features, matched firm-dates, date weighting, and train-only preprocessing comparable. Finish the TF–IDF arm using training-only vocabulary and IDF. Validate the industry and other proposed controls before opening expanded outcomes. Record design revisions with a reason and preserve the previous version and the full pilot table. Do not select Qwen or alter the time split based on its pilot score.

After frame/identity validation, retrieve the selected issues' CRSP daily history and flags with adequate trailing history and outcome coverage, keeping delisting information and source receipts. Resolve dated eligibility, build the common formation panel and record coverage by split, firm and date before evaluating. Report paired equal-date MSE changes versus both price baselines, alongside the proposal's date-block uncertainty and robustness checks. Preserve timestamps, model/feature definitions, resolved exclusions, and licensing boundaries in the run manifest.

The return replication is primary. Volatility and covariance have separate outcomes and baselines. Financial news remains a separate extension because timestamps and suitable forecast horizons differ.

## Next deliverable

Produce completed WRDS frame/link receipts, date-bounded counts of eligible securities and candidate issuers, and a ranked identity/source-feasibility ledger. Report unresolved and unmatched cases. The expanded cohort and return results are pending that retrieval and qualification.
