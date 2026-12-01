# Corpus QA policy — sampling v1, November 22, 2026

Authority: explicit authorization from project owner Khalil Alaei in this conversation. This is **not faculty endorsement**. Previous instructions are preserved byte-for-byte in `history/pre_sampling_qa_2026-11-22/`; prior review records, sources, candidates, maps and manifests remain unchanged. This policy supersedes blanket individual-human approval for the historical study, not timing, identity or outcome-freeze gates.

## Every-candidate checks and labels

Run offline integrity, filing identity/provenance, boundary, cleanup and character checks on every candidate: inventory/header/source lineage and hashes; accession/CIK/form/filing/report metadata; same-accession primary filename and source URL; text/map hashes; complete retained/removed span partition; output offsets; deterministic reconstruction; Item 1A/Item 1B heading rules; documented removal rules; residual known artifacts; replacement characters and invalid controls. Exceptional exhibit overlays receive hash/identity, mapped span/EOF reconstruction and character checks but remain excluded. Same-parser reconstruction is consistency evidence, not independent semantic validation; hidden/CSS and cross-reference limitations remain.

Target unresolved anomalies and exceptional methods. Keep both unresolved JNJ full-exhibit cases and all XOM mappings excluded. JPM 2015 has recorded targeted boundary/cleanup review; the separately recovered JPM 2016 candidate still needs targeted review. Do not let unrelated sample coverage resolve an anomaly.

Label documents `individually_reviewed_scoped` or `automated_only`. Retain actual statements, role, date, scope and candidate/map hashes. The five-filing “reviewed against source/evidence packet, no issues” statement is not upgraded to a word-by-word audit, independent review or separately itemized checklist assertion. JPM retains its specific boundary/13-removal scope. AI-assisted checks never count as human review.

Machine-readable new sample records explicitly declare `sample_evidence_scope: source_evidence_packet` and `decision: no_issues_reported`, with exact statements and per-entry hashes. Only an explicit `character_conversion_checked: true` statement earns conversion coverage. Targeted JPM boundary/cleanup resolution needs separately recorded boundary/cleanup approval or an explicit per-entry `targeted_boundary_cleanup_checked: true`; a general packet statement alone cannot resolve that exception. These fields may be set only from actual reviewer statements, never inferred.

## Sample and corpus completion criteria

Configuration: `configs/corpus_qa.sampling_v1.json`. Define the frame by source/extraction feasibility and policy exclusions, without outcomes. Require one passing recorded human source/evidence review per nonempty marginal stratum: issuer; filing year; cleanup-reason family (including none); heading layout (combined/split/colon); extractor version; character method (C1 numeric-reference conversion/none).

This is marginal coverage, not every issuer-year combination. One document may cover several strata. These are minimum engineering QA criteria, not a statistical error-rate guarantee. Existing six reviews earn only source/evidence or boundary/cleanup coverage within their recorded scope; they do not establish explicit inspection of character-conversion fidelity. A new conversion sample must compare affected punctuation against source. New samples inspect source/evidence boundaries, cleanup and the method-specific issue for which selected, recording findings and limitations; no word-by-word audit is required or claimed.

Select mandatory targeted cases first. Solve exact minimum set cover of uncovered strata, then minimize the maximum per-issuer review count (including existing reviews), then lexicographically prefer earlier accessions. Preserve the frame, strata, covered/missing sets and hashes. The result is the smallest batch **under these documented criteria**, not a universal statistical sample-size claim. New issuers/years/methods require updated coverage.

Corpus QA completes only when all required strata have scoped passing records, targeted cases are resolved or excluded, no unresolved systematic defect remains, and every included candidate passes all automated checks. Until then the text-QA corpus remains empty; a QA-labeled offline preparation index may still be built. No blanket promotion. After completion, automated-only inclusion retains its label in a new versioned manifest rather than modifying previous admission records.

## Defects and admission route

A systematic defect quarantines its affected extractor/cleanup/character class across the corpus. Record the class, affected documents, report, date and resolution; if scope is uncertain, quarantine the primary extractor conservatively. Automated reconstruction/cleanup/character failures also block that class pending diagnosis. Preserve findings, repair in a new extraction version, recheck all affected candidates, and update targeted human evidence before clearing quarantine in a new policy/audit version. Parser self-agreement alone cannot clear a reported defect.

`python -m secstab.corpus_qa --output data/history/<new-version>` writes the receipt, candidate ledger, minimum review batch, preparation index and gated `text_qa_corpus.json`. `secstab.corpus_qa.load_qualified` is the historical text-QA loader. Legacy `secstab admit` / `secstab.cli.corpus` remain individual/descriptive-pilot routes; never assign automated-only history their human `passed` status or use the pilot's one-document-per-issuer loader for longitudinal histories.

Text-QA inclusion is separate from financial admission. Availability, dated identity, expanded design/split freeze and other financial gates remain explicit. No outcome comparisons are authorized.
