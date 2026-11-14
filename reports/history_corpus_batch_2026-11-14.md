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

## V2 investigation and corrected extraction

The original queue above is historical evidence. All five issues were investigated against preserved source documents. `item1a-dom-v2` was run offline on all 143 sources into `data/history/corpus_v2`, leaving v1 intact. Runtime was 172.779 seconds with zero network requests. V2 contains **141 candidates and 2 exceptions, all pending review, 0 admitted**.

| Original issue | Source finding and disposition |
|---|---|
| JPM 2015 | [Original filing](https://www.sec.gov/Archives/edgar/data/19617/000001961715000272/corp10k2014.htm) uses `Item 1A: RISK FACTORS` and `ITEM 1B: UNRESOLVED SEC STAFF COMMENTS`. Support colon separators and optional SEC in the exact heading match. Recovered 8,924-word candidate, visible lines 238 to 358, end exclusive. |
| JPM 2016 | [Original filing](https://www.sec.gov/Archives/edgar/data/19617/000001961716000902/corp10k2015.htm) has the same variants. Recovered 10,096-word candidate, visible lines 239 to 365. |
| JNJ 2015 | [Original filing](https://www.sec.gov/Archives/edgar/data/200406/000020040615000004/a2014122810-k.htm) Item 1A at visible lines 196 to 199 contains a short referral to Exhibit 99. Correct short boundary established; exception retained. |
| JNJ 2016 | [Original filing](https://www.sec.gov/Archives/edgar/data/200406/000020040616000071/form10-k20160103.htm) similarly refers to Exhibit 99, visible lines 190 to 193. Exception retained. |
| BAC footer | [Original filing](https://www.sec.gov/Archives/edgar/data/70858/000007085817000013/bac-1231201610xk.htm) has a page-footer table at visible line 407, before Item 1B at 408. Extend the anchored footer pattern to include the year. All 12 year-bearing footer lines removed from this candidate (12,498 to 12,438 words); the substantive final paragraph is retained. |

Visible lines above are zero-based nonempty parser lines, not raw HTML file lines. The source-linked receipt records hashes, source lines and DOM XPaths for reproducibility: `results/history_qa_v2_2026-11-14/review_receipt.json`. V2 source maps retain complete per-line evidence locally.

## Findings from all 52 original samples

AI-assisted review inspected the original 52 selected candidates' start/following contexts, final lines, cleanup evidence, suspicious short lines and source DOM evidence, then compared their v2 boundaries and final lines. This is a boundary/cleanup audit of parser-visible evidence; no independent human review, browser-layout audit or full semantic completeness audit is claimed.

Additional systematic problems supported by the sources:

- Year-bearing BAC footers affected five filings (2015-2019), not just the initially reported example. Narrow full-line cleanup now handles both page/company/year orders.
- Microsoft retained a running `Item 1B, 2, 3, 4` header in nine filings. DOM evidence places this in the page header directly before the substantive Item 1B heading. The full-line running-header rule now removes it without moving the section boundaries.
- Older DE, MSFT and ORCL filings contain numeric HTML references such as `&#146;`, `&#147;`, and `&#148;`. The previous parser produced C1 control characters rather than typographic punctuation. V2 applies the defined Windows-1252 HTML5 mapping to numeric references before DOM parsing, preserving original bytes. The corpus contained 797 such controls; v2 candidate text contains zero. Literal Unicode characters and substantive repeated text are preserved.

Across the corpus, 22 existing texts changed (5 BAC, 4 DE, 9 MSFT, 4 ORCL); two JPM candidates were recovered. The sample comparison did not identify additional boundary defects in the remaining sampled cases. Targeted corpus checks found no residual identified footer/header patterns, C1 controls or replacement characters; this is not proof against all extraction defects.

Verification: all 143 source hashes match v1; all 141 v2 text/map hash pairs and retained-line offsets passed. V1 manifest hash remains `059e4ebdcf1e3648963c3e5086f69e9c256df41e0af116be1b0e3934ef44a4a3`; v2 is `759b3142e7f5e2e974b7221ac538de48326d0481aaec6157ff638a4ee0126c43`. All 116 tests pass, including four focused regressions (final suite: 18.667 seconds). The collector's legacy cache-origin label says `hash_verified_existing_pilot_source` for v2 cache reuses; here the cache is explicitly the complete verified v1 source batch, as recorded in `data/history/reextract_v2_inputs/receipt.json`.

Remaining review decisions: independently review the two JNJ Exhibit 99 referrals and decide whether to obtain/map the referenced exhibits in a separately versioned collection or explicitly exclude those firm-filings. Review recovered JPM boundaries, changed cleanup/character-reference rules, sampled page-number removals, and stratified source boundaries before admission. Human-reviewed and admitted counts remain zero. The proposed GPU benchmark is specified in `docs/GPU_BENCHMARK_PROPOSAL.md`; it has not been run.
