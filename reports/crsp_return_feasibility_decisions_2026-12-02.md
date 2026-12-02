# CRSP return feasibility pilot decision packet

The exploratory pilot now uses the separate automated Item 1A audit documented below. The sampled human-review route and worksheet remain as evidence for the original QA policy and confirmatory study. Timing, dated identity, design and reserved-outcome approvals are still required.

## Automated text QA for the exploratory pilot

Run the independent streaming HTML audit against the saved source and compare it with the hashed text used by the six embedding variants. It detects adjacent body Item 1A/1B headings around sustained prose, checks the exclusive Item 1B boundary and final disclosure block, independently identifies the same ordered page-furniture removals, and compares every retained character after collapsing whitespace. Punctuation is decoded from source with HTML5 reference rules, including the documented Windows-1252 C1 mapping. There is no generic substitution of punctuation, deletion of repeated prose, or fuzzy similarity threshold. This compares parser-visible text and cannot resolve external CSS or attest to semantic fidelity.

The audit keeps the original review labels and policy exclusions and records a reason for each unresolved disagreement. The runner selects the latest passing filing at formation, so an older already-eligible filing can replace an excluded one. The manifest is exploratory only and does not qualify confirmatory text or itself authorize financial use.

The independent audit matched all **129** in-scope filings. There were zero new exclusions or earlier-filing substitutions. The 12 XOM and two JNJ exhibit exclusions remain in the manifest. JPM 2016 matched the recovered start and exclusive end and all 15 removals. Deere 2017 matched two retained en dashes and three retained em dashes against their numeric source references. All six embedding variants have the same projected coverage of 350 training, 231 validation and 352 reserved rows across 33, 21 and 32 dates, respectively, with 11 distinct firms in each split. The existing 13 JNJ slots without time-eligible filings remain missing.

```powershell
.\.venv\Scripts\python.exe scripts/run_matched_crsp_return_pilot.py audit-text --output data/history/crsp_pilot_automated_qa_2026-12-02_v1.json
.\.venv\Scripts\python.exe scripts/run_matched_crsp_return_pilot.py metadata --pilot-automated-qa data/history/crsp_pilot_automated_qa_2026-12-02_v1.json
```

If timing, mappings, the frozen exploratory design and reserved-outcome access are approved, record those decisions against the contract hash from the **automated** metadata output. The run command then uses `--pilot-automated-qa` with that same manifest instead of `--qualified-qa`. The sampled human-review workflow below is preserved for reference.

## Prior sampled human-review route

The 11-company pilot is ready for synthetic and metadata review. Real execution requires a completed sampled QA audit, explicit adoption of the filing clock and dated mappings, and authorization of the frozen exploratory design and reserved outcome access. The firm-return panel stayed sealed. [Return experiment proposal](../docs/RETURN_EXPERIMENT_PROPOSAL.md)

## Text checks remaining

The saved QA receipt records 143 automated passes, 14 exclusions, six scoped human reviews, 123 automated-only candidates and zero text inclusions. The minimum batch below closes the remaining documented issuer, filing-year, cleanup and character-conversion gaps if the reviews pass. XOM and both JNJ full exhibits remain excluded. The JNJ 2023 entry is an original primary section. [QA receipt](../results/sampling_qa_2026-11-22_v2/receipt.json) · [QA policy](../docs/CORPUS_QA_POLICY.md)

| Filing | Accession | Review focus in addition to source boundaries and cleanup |
| --- | --- | --- |
| JPM 2016 | 0000019617-16-000902 | Recovered section requires explicit targeted boundary and cleanup sign-off. Compare converted punctuation with source. |
| CAT 2017 | 0000018230-17-000041 | Navigation-label removal |
| CAT 2018 | 0000018230-18-000042 | Navigation-label removal |
| BAC 2019 | 0000070858-19-000012 | Compare converted punctuation with source |
| TGT 2020 | 0000027419-20-000008 | Navigation labels, company and report footers, and section headers |
| CVX 2021 | 0000093410-21-000009 | Filing-year coverage |
| WMT 2022 | 0000104169-22-000079 | Filing-year coverage |
| JNJ 2023 | 0000200406-23-000016 | Issuer coverage |
| ORCL 2024 | 0000950170-24-075605 | Navigation labels and converted punctuation |
| MSFT 2025 | 0000950170-25-100235 | Running Item header |
| MRK 2026 | 0000310158-26-000063 | Navigation-label removal |

Use the source URLs and exact candidate and map hashes in the machine-readable batch. Record reviewer, role, date, exact findings, scope and limitations. The existing QA loader accepts a source evidence packet review with the recorded decision and credits character conversion or targeted JPM review only when explicitly attested. Preserve the six earlier review scopes and the automated-only label wherever no individual review occurred. Quarantine any affected method class if a systematic defect is found. Reference the recorded reviews in a new policy file with the existing criteria and rerun the audit in a new output directory. [Minimum review batch](../results/sampling_qa_2026-11-22_v2/minimum_review_batch.json)

## Timing and identity decisions

1. Approve the acceptance proxy and ET interpretation, or specify the extra evidence or lag required. For an agreeing raw header clock and timezone-aware API timestamp, eligibility is the close of the first saved XNYS session strictly after the New York acceptance date. At month-end pick the latest qualified original 10-K eligible by that close. The proxy does not establish first public dissemination. Missing or conflicting timing evidence requires resolution before use. [Availability proposal](../docs/ACCEPTANCE_AVAILABILITY_PROPOSAL.md)
2. Approve the saved effective-dated PERMNO mappings for this pilot, including share-class and corporate-action treatment. Require the same security throughout each focal row's 252 trailing and 21 subsequent sessions. At formation, peers require the trailing mapping only. [WRDS validation report](wrds_retrieval_2026-11-19.md)

## Design decisions and projected sample

Approve the 11-company retrospective feasibility scope, including one price-only ridge, one matched trailing-correlation-peer ridge and six text-peer ridges from the completed E5, BGE and Qwen runs at 192 and 320 tokens. All arms share the same focal firms and dates. At formation the peer pool uses eligible filings, shared embedding coverage and complete trailing prices. A constant trailing return series has undefined price correlation and is removed from the common peer pool. Select five peers by text cosine or trailing-252-session return correlation and break ties by numeric PERMNO. Both augmentations add mean peer 21-session compounded return and mean peer 252-session sample variance. Use the proposal's four price predictors in every arm. Require six valid focal rows on a date. Missing future labels remove a focal row from scoring after formation predictors are formed.

The target compounds exactly the next 21 CIZ daily total returns. Primary MSE equally weights dates after averaging squared errors across the matched firms within each date. Scaling and ridge fitting equally weight training dates. Tune penalties 0.1, 1, 10 and 100 independently for each arm with expanding validation folds and stronger-penalty tie breaks. The first day of the next calendar split and each validation formation close are strict 63-session purge cutoffs. Refit once on eligible training and validation rows before January 1, 2021 and hold all fitted parameters fixed in the reserved period.

| Split | Distinct firms | Formation dates | Projected matched rows | Purged dates |
| --- | ---: | ---: | ---: | ---: |
| Jan 2016 to Dec 2018 training | 11 | 33 | 350 | 3 |
| Jan 2019 to Dec 2020 validation | 11 | 21 | 231 | 3 |
| Jan 2021 to Aug 2023 reserved | 11 | 32 | 352 | 0 |

These counts assume the same candidate scope and acceptable return completeness. The metadata check rederived filing selection and effective-dated mapping, checked all six checkpoint records and used date-only calendar fields and saved panel coverage. It did not open the firm-return panel or vector arrays. January 2016 through January 2017 account for the 13 unavailable JNJ slots. Current financial admission is zero.

Record prior outcome access and decide whether to authorize those reserved months for exploratory evaluation. Unknown inspection history precludes an untouched holdout claim. Record explicit authorization to open the saved outcomes for the frozen pilot. The embeddings were generated retrospectively and their training cutoffs are unknown. The pilot cannot establish that those models or data vintages were available at historical formations. Preserve the proposed expanded confirmatory design, including its seven-arm family with training-only TF-IDF, industry/score-level controls, dependence-aware inference and multiplicity plan. Those arms and analyses remain outside this first execution. [Longitudinal embedding results](provisional_historical_stability_2026-12-01.md)

## Execution after approval

After recording the scoped human reviews, use a versioned policy file that preserves the current criteria and references the old and new review records. From the repository root in PowerShell, build and inspect the qualified freeze without opening outcomes.

```powershell
.\.venv\Scripts\python.exe -m secstab.corpus_qa --policy configs/corpus_qa.sampling_v1_with_reviews.json --output data/history/sampling_qa_return_pilot_v1
.\.venv\Scripts\python.exe scripts/run_matched_crsp_return_pilot.py metadata --qualified-qa data/history/sampling_qa_return_pilot_v1
```

Once the decisions are actually made, record them in `data/market/crsp_return_pilot_approval_v1.json`. Set `approved_by` to the approving authority and `approved_on` to the decision date in ISO format. Copy `scope`, `contract_sha256` and the explicitly accepted `freeze.decisions` object from the **qualified** metadata output into the approval JSON, placing the latter under `decisions`. Keep the inspection and approval evidence with that local record. A changed rule or input needs a new freeze and approval.

```powershell
.\.venv\Scripts\python.exe scripts/run_matched_crsp_return_pilot.py run --qualified-qa data/history/sampling_qa_return_pilot_v1 --approval data/market/crsp_return_pilot_approval_v1.json --output data/market/crsp_return_feasibility_v1
```

The current metadata-only command is `.\.venv\Scripts\python.exe scripts/run_matched_crsp_return_pilot.py metadata`. The real-run artifacts, including date losses and feature values, belong under ignored `data/market`. [Runner](../scripts/run_matched_crsp_return_pilot.py)
