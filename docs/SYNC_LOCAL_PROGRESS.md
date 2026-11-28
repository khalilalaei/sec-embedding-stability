# Synchronize local research progress

At the November 27 documentation refresh, the remote main branch was at `73c1dfc` and only main was visible. The researcher reported local sprint work through `569ac4a`. Those local objects were unavailable through GitHub. This documentation refresh describes that work as locally reported; it does not substitute for publishing the implementation.

## Safe local-agent task

Give the local session this instruction:

> Inspect git status, branch, remote URLs and local commit graph. Preserve unrelated/uncommitted changes. Confirm the research sprint contains the reported commits through 569ac4a, or explain the actual state. Audit all commits to be published for credentials, licensed datasets, raw bundles, environments and weights, including tracked history rather than only the staged diff. Do not delete or rewrite research history silently. Push the existing sprint branch to origin without force. Fetch origin/main and integrate its latest documentation refresh on the sprint branch. Resolve documentation conflicts around the return-first direction, next-quarter continuation, December 5 progress milestone, current QA policy, 100 W execution constraint and truthful evidence/admission status. Preserve newer local implementations, exact review records, original results and all valid history. Update the README/current-status ledger from actual artifacts, replacing the local-only synchronization caveat only when appropriate. Run relevant checks and verify documentation links. Open a pull request to main with a concise summary and actual validation. Do not merge automatically if the diff includes unresolved research decisions or unexpected tracked data. Return the branch/PR URL and any remaining blocker. Do not launch inference or financial experiments as part of this sync task.

## Minimal manual first step

From the repository folder in PowerShell:

```powershell
git status
```

If the displayed branch is the intended research sprint branch, publish that branch:

```powershell
git push -u origin HEAD
```

Do not use this command blindly from a different branch. Authenticate through GitHub's normal prompt. Never put a password/token into the remote URL or command. If a push is rejected, inspect/fetch the remote state; do not force-push.

This publishes committed files only. Ignored datasets and model caches must remain local; an uncommitted execution log is not automatically included. Preserve data backups separately according to licensing.

## Integration checks

- All intended local code and sanitized evidence reachable from the PR.
- Original pilot and later null/adverse results preserved.
- New clone instructions match the code actually on main.
- Test results attributed to the actual checkout, not copied as a fresh test claim.
- Local report paths replaced with working relative links only when files exist remotely.
- No false human-review, admission, availability or faculty-approval claims.
- Both histories preserved; avoid overwriting main with an old local README.
