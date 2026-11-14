# Historical source batch and QA queue - November 14, 2026

Completed 143/143 inventory records: 131 primary-document downloads and 12 verified pilot source reuses. All original bytes and v1 candidate artifacts are preserved locally under `data/history/corpus_v1`. Results: **139 candidates, 4 parser exceptions, 0 admitted sections**. The manifest records no network/integrity failures.

The five-document BAC checkpoint took 27.63 seconds; resume of 138 remaining records took 269.05 seconds. AI-assisted checkpoint inspection checked boundary contexts and reproduced all five texts from their source bytes. This chronological one-company checkpoint does not establish corpus-wide extraction quality.

## Human exception queue

| Issuer | Accession | Issue |
|---|---|---|
| JPM | 0000019617-15-000272 | No qualifying long Item 1A-to-Item 1B span found |
| JPM | 0000019617-16-000902 | No qualifying long Item 1A-to-Item 1B span found |
| JNJ | 0000200406-15-000004 | No qualifying long Item 1A-to-Item 1B span found |
| JNJ | 0000200406-16-000071 | No qualifying long Item 1A-to-Item 1B span found |
| BAC | 0000070858-17-000013 | Candidate retains footer `16 Bank of America 2016` |

The four parser flags do not establish absence of risk disclosures. Preserve these outcomes while reviewing original sources; any extraction repair requires a new version.

## Local evidence and next gate

- `data/history/qa_complete_v1/qa_packet.json`: exception details and 52 deterministic boundary samples across all 12 issuers, accession eras and candidate length extremes; samples await human inspection.
- `data/history/qa_complete_v1/candidate_ledger.json`: source URLs, hashes, artifact paths and boundary/cleanup context for all outcomes.
- Final verification checked 143 source hashes, 139 text/map hash pairs and all retained-line output offsets. Final manifest SHA-256: `059e4ebdcf1e3648963c3e5086f69e9c256df41e0af116be1b0e3934ef44a4a3`.
- All 112 required tests passed after adding the QA export utility (21.142 seconds).

Human review remains pending for all expanded candidates. Inspect source boundaries, excluded/retained artifacts and cross-references before recording admissions. Reviewed-text availability remains the gate for the representative GPU throughput benchmark. No expanded embedding or financial results were produced here.
