# outcomes-weekly (CR-OUTCOMES-P1)

Staged copy of `.github/workflows/outcomes-weekly.yml`; DOM installs it (a `@claude` PR cannot) and creates the empty branch `outcomes`.

- Runs Monday 06:40 UTC and by `workflow_dispatch`. It reports the week that ended the day before (Monday to Sunday, UTC).
- Reads: `/api/stats` (secrets `AVC_STATS_URL`, `AVC_STATS_TOKEN`), the branch `shadow-log`, and on `main` `docs/requests/outcomes/x-posts.csv` and `x-manual.csv` (Gavriel fills them by hand). It writes none of them.
- X: only with the optional secret `X_BEARER_TOKEN` and an X developer app, host `api.x.com` only. Without it the job makes no X call and reports `x_source: manual`. Creating an X app is a new account and needs Dvir's own yes first.
- Writes: `weekly/<Monday>.md` and `weekly/<Monday>.jsonl` on the branch `outcomes`, pushed with `git push origin HEAD:outcomes` from a separate worktree. Nothing else, no other branch.
- Permission: `contents: write`, used only for that push. Setting the secrets is Dvir's action. Actions use the same version tags as `prefilter.yml`.
- Format and rules: `docs/contract/outcomes.md`.
