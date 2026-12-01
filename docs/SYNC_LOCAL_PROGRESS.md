# Keep the local research checkout synchronized

Updated December 1, 2026.

The sprint branch `sprint/2026-11-14-local-rtx3070` through `569ac4a` was successfully pushed. Its code, reports, execution logs, scoped review records and QA receipts are now integrated with main's November 27 documentation refresh, retaining both histories.

## Next local session

Give local Codex this task:

> Inspect git status and preserve unrelated or uncommitted changes. Fetch origin. On the existing research sprint branch, merge origin/main without force or history rewriting. The integration preserves the sprint implementation and current sampling QA policy while updating the README, evidence ledger, roadmap, handoff and power-cap instructions. Inspect any conflicts instead of choosing one whole side blindly. Verify the resulting history and code state, and report the checked-out commit. Do not rerun source collection, inference or financial experiments as part of synchronization. Once synchronized, resume the owner's authorized provisional historical embedding task from the current handoff, preserving pending-QA/financial-ineligible labels and the 100 W cap.

If doing this manually, run one command at a time in the project folder:

```powershell
git status
```

If there are uncommitted changes, preserve them before proceeding; ask local Codex to handle that safely. From the intended sprint branch with a clean worktree:

```powershell
git fetch origin
```

```powershell
git merge origin/main
```

Do not use force-push or hard reset. The merged main history contains the original sprint tip, so a clean local branch at that tip can normally fast-forward. If it has later local work, a normal merge may be required.

## Data and evidence boundaries

Git does not transfer ignored source data, CRSP query outputs, environments, model weights or complete vectors. Preserve those local copies and backups. Code/report publication is not a new raw-data or outcome audit.

The integration source snapshot passed 153 Python tests on Linux/Python 3.12. The local Windows QA receipt records 157 passes; both are retained with their execution context. GPU and PowerShell runtime checks were not repeated during integration.

Future commits should update docs/LOCAL_EXECUTION_LOG.md and the current status ledger from actual completed work. Do not promote planned inference, conditional slots or pending qualification into completed research findings.
