# GitHub research integration — December 1, 2026

## Change

Integrated the local sprint `569ac4a3bfce09e8c83d7ef3eb683423a3806af1` (12 commits beyond the shared November 14 base) with main's documentation refresh `24669bfa06f909d348b521de7ee3b86701e7a3f0`. Both histories and all original pilot/QA/execution artifacts are retained. Only navigation/current-status documentation and this verification report are reconciled here; scientific implementations, policy configuration and prior review decisions are preserved.

## Checks actually performed

- Retrieved the sprint's recursive Git tree and materialized 226 tracked files. All downloaded/local-reused bytes match their Git blob SHA-1 identifiers; zero mismatches.
- Reviewed the branch file inventory, active AGENTS/handoff/QA/return-proposal documents, WRDS retrieval report, final QA receipt, and E5/BGE/Qwen engineering reports.
- Current tracked-path scan found no data/, runs/, virtual-environment, model-weight or raw archive payloads. Common private-key, GitHub-token, AWS-key and embedded URL-password patterns were absent from scanned text. This is a bounded automated scan, not a guarantee against every possible secret.
- Initial test invocation failed because the source package was not on the environment's import path. Corrected verification command: `PYTHONPATH=<snapshot>/src python -m unittest discover -s tests -q`.
- Corrected source-snapshot suite: **153 tests passed in 7.964 seconds**, exit 0, Linux/Python 3.12. Synthetic failure-path messages are expected test output.
- Existing curated local receipt reports **157 tests passed in 18.986 seconds** under the user's Windows setup. The four-test count difference is not reconciled; neither result replaces the other.
- Internal Markdown file/directory links in reconciled documentation are checked against the integrated tree; external URLs are not all freshly retrieved.
- No raw CRSP collection, historical source extraction, GPU inference, financial outcome computation or PowerShell runtime execution was performed in this integration. Raw-data assertions remain attributed to the existing execution reports and receipts.

## Current scientific state

129 in-scope historical text candidates; six scoped human reviews; corpus sampling incomplete; zero qualified historical text inclusions and zero financial admissions in the latest receipt. Excluded cases remain excluded. The 129-document inference prompt has not been entered according to the researcher's latest update. Provisional computation is authorized separately from qualification; no financial outcome comparisons are authorized by this merge.

Returns remain the primary planned outcome; volatility and covariance are secondary. Research continues next quarter. December 5 is a progress milestone, not a final-paper deadline.

## Local follow-up

Fetch and merge origin/main from the desktop sprint checkout while preserving uncommitted work. See [sync instructions](../docs/SYNC_LOCAL_PROGRESS.md). Verify local environment/tests before further implementation; retain the 100 W GPU cap for any authorized inference.
