# Keep the local research checkout synchronized

Updated December 3, 2026.

The published sprint history previously ended at `569ac4a`. The desktop checkpoint through `47d26e7` includes the completed return pilot, WRDS expansion, a provisional 100-issuer shortlist, and source verification for 805 filings. [Current research status](CURRENT_RESEARCH_STATUS.md) records the desktop results. The later desktop commits must be pushed from the checkout that contains them.

## Publish the desktop sprint

From the desktop repository, have local Codex fetch the remote, inspect the branch and history, and audit the outgoing commits for credentials, raw or licensed files, model weights, environments, vectors, and row-level results. Preserve local edits. Push the existing sprint branch normally after confirming the tracked files are appropriate to share. Verify that the remote branch contains `47d26e7` or its successor. GitHub's default branch documentation can be reconciled with the pushed sprint in a subsequent merge that preserves both histories.

If a merge is needed later, resolve documentation conflicts using the latest verified desktop findings and preserve the frozen pilot evidence. Synchronization does not require rerunning source collection, inference, or financial evaluation.

## Data and evidence boundaries

Git does not transfer ignored source data, CRSP query outputs, environments, model weights or complete vectors. Preserve those local copies and backups. Code/report publication is not a new raw-data or outcome audit.

The integration source snapshot passed 153 Python tests on Linux/Python 3.12. The local Windows QA receipt records 157 passes; both are retained with their execution context. GPU and PowerShell runtime checks were not repeated during integration.

Future commits should update docs/LOCAL_EXECUTION_LOG.md and the current status ledger from actual completed work. Do not promote planned inference, conditional slots or pending qualification into completed research findings.
