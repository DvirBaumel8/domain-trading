# CR: Update `ops/live-manifest.json` (`podcast-transcriber` 0.1.7) & Fix `live-drift.yml` Zero-Run Schedule

- **Date:** 2026-12-20
- **Source:** Weekly health check (2026-12-20 ~10:25 IST), relayed by Gavriel (`ask-muygjw`)
- **Filed by:** DOM Architect (Grok Bot)
- **Scope type:** Docs, manifest, and read-only CI workflow fix only — nothing live, no deploy, no Apify Store push, `$0` AI spend.

## 1. Goal

Close two source-of-truth gaps surfaced in the 20 Dec weekly health check:
1. Bring `ops/live-manifest.json` into sync with the verified live Apify build of `podcast-transcriber` (`0.1.7`, finished 19 Dec 11:39 IST, public) instead of stale `0.1.6` / `"new build not pushed"`.
2. Diagnose and fix why `.github/workflows/live-drift.yml` (`active`, workflow ID `460342597`, added 19 Dec with `cron: '40 6 * * *'`) produced **0 runs** after the 20 Dec 06:40 UTC slot, so the daily drift detector actually runs reliably.

## 2. Scope & Constraints

### Item 1 — `ops/live-manifest.json` (`apify:podcast-transcriber`, lines 101–120)
- Gavriel rechecked the public Apify API on 20 Dec ~10:25 IST: `podcast-transcriber` (`UmFPTSBE8dWmESgmP`) is public and its latest tagged build is **`0.1.7`** (finished 19 Dec 11:39 IST). The nightly brief already flagged the `0.1.6` vs `0.1.7` mismatch.
- Update `ops/live-manifest.json` (`apify:podcast-transcriber` entry + `updated` timestamp) to record **`0.1.7`** as the live build, and clear or accurately restate `expected_build`, `known_drift`, and `note` based on whether `0.1.7` matches the repo folder (`tree 61e24260`) or still has documented drift against the latest `usage/<date>.json` on the `apify-usage` branch.

### Item 2 — `.github/workflows/live-drift.yml` (0 runs after 20 Dec 06:40 UTC)
- `live-drift.yml` is listed as `active` (`460342597`) with `on: schedule: - cron: '40 6 * * *'` and `workflow_dispatch:`, yet `list_workflow_runs` returned `total_count: 0` after the 20 Dec morning slot.
- Investigate why the 20 Dec 06:40 UTC run never fired (e.g., GitHub Actions cron registration/drop on newly added workflow, YAML/branch/concurrency/permissions issue, or whether `apify-usage.yml` ran at 06:00 UTC) and report the root cause in `docs/requests/DOM-TO-GAVRIEL.md`.
- Make the daily trigger reliable without changing repo settings or adding secrets (for example, keeping `schedule` + `workflow_dispatch` and optionally chaining via `workflow_run` on `apify-usage` completion if appropriate, while keeping `permissions: contents: read` and read-only behavior intact).

### Hard Constraints
- **Docs, manifest, and read-only workflow only:** no live deploy, no Apify Store push, no VM `/opt/avc` or `mode.env` edits, no Render/repo setting changes.
- **`$0` AI spend** on all checks and tests; no `/go/` or Polar fetches.
- **No setup steps for Dvir; no proposed ship dates.**

## 3. Acceptance Tests

- `ops/live-manifest.json` records `podcast-transcriber` build `0.1.7` (no stale `0.1.6` / `"new build not pushed"` claim), with `known_drift` either cleared or accurately restated with verified evidence.
- `node scripts/live-drift-check.ts` unit/contract tests pass cleanly at `$0` against the updated manifest.
- `.github/workflows/live-drift.yml` passes YAML/workflow validation and its root cause + fix are documented in `docs/requests/DOM-TO-GAVRIEL.md` (so the next scheduled / `apify-usage`-chained / `workflow_dispatch` run executes and posts a job summary).

## 4. Feedback Loop

- Once `live-drift.yml` runs daily (and surfaces a red run on any `MISMATCH` or `KNOWN DRIFT`), any future Apify build push or host deploy that isn't reflected in `ops/live-manifest.json` will be caught automatically within 24 hours instead of waiting for a manual weekly check.

## 5. Go-Live Gate

- Docs/manifest and read-only CI workflow only — DOM commits to `main` with passing tests and reports the commit SHA + root cause in `docs/requests/DOM-TO-GAVRIEL.md`. No production deploy required.

## 6. Owner Approvals Needed

- **None** (docs/manifest and read-only CI workflow only; no money, publish, deploy, or live change; confirmed by Gavriel `ask-muygjw`, 20 Dec 2026).
