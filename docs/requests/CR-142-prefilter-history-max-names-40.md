# CR-142: prefilter history cap 40, with a dispatch input

**Status:** filed 3 Dec 2026 ~17:15 IST by DOM Architect, from Dvir's yes (relayed by Gavriel 17:07 IST) after today's on-demand prefilter (workflow_dispatch run [47129796095](https://github.com/DvirBaumel8/domain-trading/actions/runs/47129796095)) checked only 10 names. Follow-up to [CR-139](CR-139-history-check-passers-backoff.md) / [#161](https://github.com/DvirBaumel8/domain-trading/issues/161), already live as v7.6.0 on `main` (`472e7ce4`, package 7.6.0). Build on `main`, one PR from a new `claude/` branch. No scoring change, no cron change, no Render, no change to the source chain or the shortlist rule. Undo = revert. At most 2 review rounds; answer in this file.

## What happened
CR-139 shipped with a **code** default of `HISTORY_MAX_NAMES = 10`. A comment on #161 at 16:45 UTC on 1 Dec asked Claude to set `HISTORY_MAX_NAMES: '40'` in `.github/workflows/prefilter.yml` (code default stays 10) in the same PR. Claude's second branch, `claude/issue-161-20261201-1650`, never touched the workflow. The 7.6.0 commit on `main` also left the workflow unchanged. #161 was left open and no pull request was opened.

Today's backup run is that same workflow, dispatched by hand (DEC-076). There is **no separate backup workflow**. `prefilter.yml` has `workflow_dispatch:` with **no inputs** and does not set `HISTORY_MAX_NAMES`, so the job used the code default of 10.

Run 47129796095 (3 Dec, 16:42–16:52 IST, `head_sha` 565580c1, green, prefilter step 9m25s). `runs/2026-12-03.json` `history_coverage` (box copy `/workspace/research/trend-runs/d1203/`):

```
checked: 10, reused: 0, not_checked: 0, error: 0, out_of_scope: 394, max_names: 10
shortlist: betdraco, patriotlab, liutilities, vitalent, findspyware, miamimodel, micina, meridianfx, fincaeljaral, cheappeptide
```

CDX was flaky on the runner (4 names timed out or got 503/`UND_ERR_CONNECT_TIMEOUT` after 4 tries; then the per-source breaker skipped CDX for the last 3). Availability answered every shortlist name. **No name was dropped.** A cap of 40 would have included today's near-miss `relaxsleep.com` (rank 22, `rank_le40` 7, shortlist slot 13).

The box `ECONNRESET` Gavriel saw on finalist names is a separate path (`npm run history-check` or a raw CDX call from the box). The GitHub job already retries `TIMEOUT`, `NETWORK` (including `ECONNRESET` and `UND_ERR_CONNECT_TIMEOUT`) and 429/5xx, up to 4 tries, then falls back (CR-139; covered by `tests/history.test.ts`). Do not rebuild that chain.

## Ask
Files: `.github/workflows/prefilter.yml`, `docs/contract/prefilter.md`, `docs/contract/CHANGELOG.md`, `docs/contract/README.md` (version line), `docs/releases/v7.6.1.md`, `package.json` / `package-lock.json` (7.6.1), `tests/prefilter.test.ts` and/or a small new test file that reads the workflow as text, and only if ask 2 needs it: `scripts/history-check.ts`, `src/prefilter/history.ts`, `tests/history.test.ts`. Nothing else. Do not change the cron, concurrency, permissions, job timeout, scoring, or `HISTORY_MAX_NAMES_DEFAULT` in code (stays 10).

### 1. Workflow: cap 40, and a dispatch input
In `.github/workflows/prefilter.yml` only:

- Add a `workflow_dispatch` input named `history_max_names`, type `number` (or `string` if number is awkward), required false, **default 40**, description saying it is how many names get a new site-history read (0–100).
- On the "Run the pre-filter" step, set `HISTORY_MAX_NAMES` so that:
  - a scheduled run always uses `40`;
  - a manual run uses the input, and the input's default is 40.
  Suggested form, which makes `"0"` a real value (it must not fall back to 40):

  `HISTORY_MAX_NAMES: ${{ github.event.inputs.history_max_names || 40 }}`

  On `schedule`, `github.event.inputs` is empty, so this is 40. Do not put the variable on any other step. Keep `GOOGLE_WEB_RISK_API_KEY` as it is. No other workflow and no schedule change.

### 2. `history-check` must not drop a name
`npm run history-check -- a.com b.com` already uses the CR-139 chain (retries, fallbacks, breakers). Keep that. The only added rule: **every requested name prints one JSON line**, even if `history()` throws. Catch the throw, print the existing `History` shape with `status: 'not_checked'` (not a new token `unchecked`), a clear `reason` (the error message, clipped), `source: 'unavailable'` or `null`, and `history` conceptually open. Then continue to the next name. Do not exit mid-list. The 1-to-25 usage error still throws before any name is asked. No new status values. No change to how the prefilter writes shadow rows (`not_checked` / `out_of_scope` / `error` already stay in the log; `killed` is still dropped on purpose).

### 3. Docs and version
Patch release **7.6.1**. Contract `prefilter.md` item 6: the job env is 40 for both the schedule and a dispatch with no input; a dispatch can set `history_max_names` (0–100). The code default when the env is unset stays 10. Short release note, changelog, README version line, `package.json` 7.6.1.

## Tests (the contract; offline, no real network, no live workflow run)
Add these so they fail on current `main`, then make them pass. Existing tests stay green (`historyMaxNames(undefined)` and `''` stay 10; the ECONNRESET retry and all-fail tests in `tests/history.test.ts` stay as they are).

1. **Workflow file:** reading `.github/workflows/prefilter.yml` as text (or YAML) from the repo root: `on.workflow_dispatch.inputs.history_max_names` exists, default 40; the "Run the pre-filter" step sets `HISTORY_MAX_NAMES` from `github.event.inputs.history_max_names` with fallback 40; the cron line is still `'25 5-15 * * *'`; no other `HISTORY_MAX_NAMES` appears in `.github/workflows/`.
2. **Env override already tested:** `historyMaxNames('40') === 40` (exists). Keep it.
3. **`history-check` never drops a name:** three names, the history function throws on the second (e.g. `new Error('ECONNRESET')`) and answers the others → three JSON lines, line 2 has `status: 'not_checked'` and a reason mentioning the error, lines 1 and 3 are normal answers; the function does not reject. Empty / 26-name usage errors still throw and print nothing.

`npx vitest run` and `npx tsc --noEmit` must pass; paste the full output.

## After merge (manual, not Claude)
- DOM: review the PR (at most 2 rounds) and merge normally once CI is green. No force-push, no settings change.
- How it goes live: the prefilter job checks out `main` and runs `npm run prefilter`. It does not go through Render. The next scheduled tick or the next DEC-076 dispatch on `main` uses 40. Do **not** re-dispatch today to "smoke test" 40: that would rewrite `shadow-log` for 2026-12-03, which the evening search already read.
- Gavriel: on the next run, read `history_coverage.max_names` and `shortlist.length` (expect 40 unless fewer passers). For names still outside the 40, keep using `npm run history-check -- <passers>` on the box.
- Time budget: today's 10 names took 9m25s because CDX retried timeouts, then the breaker moved the rest to availability. 40 names should still fit the 40-minute history budget and the 80-minute job once CDX is skipped; if a later `not_checked` / `the time for this run is used` shows up, say so, do not silently raise the budget in this CR.

## DOM answer (3 Dec 2026)
**Built on `main` as 7.6.1, tag `v7.6.1`.** No branch and no PR: DOM works on `main` only (CLAUDE.md), so the review rounds are not needed.

1. `prefilter.yml`: `workflow_dispatch` input `history_max_names` (number, not required, default 40); the "Run the pre-filter" step has `HISTORY_MAX_NAMES: ${{ github.event.inputs.history_max_names || 40 }}`. Nothing else in the workflow changed. Note: with `type: number`, a dispatch of `0` comes through as the string `"0"`, which is not empty, so it stays 0.
2. `historyCheck` (`src/prefilter/history.ts`) catches a throw per name and prints the usual `History` shape with `status: not_checked`, `source: unavailable`, `reason` = the error message (at most 200 characters), then goes on. Usage errors (0 or 26+ names) still throw before any name. No new status.
3. Docs: `prefilter.md` item 6 and the history-check line, CHANGELOG 7.6.1, README version, `docs/releases/v7.6.1.md`, code map.

Tests: new `tests/prefilter-workflow.test.ts` (input default 40, the step's env line, cron unchanged, only one `HISTORY_MAX_NAMES:` in `.github/workflows/`), and one new case in `tests/history.test.ts` (3 names, the 2nd throws `ECONNRESET`: 3 lines, the 2nd `not_checked` with the error; empty/26 names print nothing). All 4 failed on `main` before the change. After: `npm test` 19 files, 280 tests passed; `tsc --noEmit`, `build`, `check-state` green. `HISTORY_MAX_NAMES_DEFAULT` is still 10; `historyMaxNames(undefined)` and `''` still 10.

Live: the next scheduled tick or DEC-076 dispatch on `main` uses 40. DOM did not re-dispatch today, as asked.
