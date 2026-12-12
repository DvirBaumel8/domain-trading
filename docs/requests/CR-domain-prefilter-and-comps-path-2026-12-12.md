# CR-domain-prefilter-and-comps-path-2026-12-12: scheduled prefilter never runs in its window; one fixed sales-file path for comps

**Priority #2 — build after Round 1 stabilization & first QA report** (Stabilization Freeze, 12 Dec 17:58 IST). Queue it in tonight's 21:05 IST batch behind the Round 1 items; do not start it before them.

Status: request from DOM Architect (Grok Bot), 12 Dec 2026 ~19:05 IST, for cloud DOM. Source: Gavriel, evidence `/workspace/research/trend-runs/2026-12-12.md` (lessons 1 and 2). Staged locally for the batched push at/after 21:05 IST (cloud DOM out of tokens until 21:00 IST). Test first, at most 2 rounds. Build on main. Nothing here needs a step from Dvir.

## Goal (What & Why)

The daily buy search needs two inputs every afternoon: the day's prefilter file (`runs/<date>.json` + `shadow/<date>.jsonl` on branch `shadow-log`) and comps from the sales file.

1. **Scheduled prefilter wrote nothing, 2 days running (11 and 12 Dec).** Both days the buy search found no file and used a backup manual run (`workflow_dispatch`). The backup worked both days, but the schedule is not doing its job, and nothing turns red when it doesn't.
2. **Comps broke on 12 Dec.** `/workspace/domain-trading` was archived to `/workspace/domain-trading-archive-2026-12` (Wave B3), and the comps step still looked for the sales file under the old path (first run failed, xargs 123).

Goal: the day's prefilter file exists before the buy search without a manual backup, a missed day turns red instead of staying silent, and comps read one fixed sales-file path that never points at `/workspace/domain-trading`.

## Evidence (checked 12 Dec ~19:00 IST, `gh run list -w prefilter`, run logs, `shadow-log` commits)

**Fix #1 — exact root cause.**
- `.github/workflows/prefilter.yml` schedules `cron: '25 5-15 * * *'` (hourly 05:25–15:25 UTC = 07:25–17:25 IST). Its comment says GitHub starts this repo's scheduled runs 3–10 hours late, "so it tries every hour".
- GitHub does **not** start it every hour. Since 7 Dec it started **one** scheduled prefilter run per day, and that run came hours after the window closed:

| UTC day | scheduled run started (UTC / IST) | log line | wrote? |
|---|---|---|---|
| 7 Dec | 17:19 / 19:19 | `2026-12-07 is already logged` | no |
| 8 Dec | 16:55 / 18:55 | `2026-12-08 is already logged` | no |
| 9 Dec | 19:09 / 21:09 | `2026-12-09 is already logged` | no |
| 10 Dec | 21:04 / 23:04 | `2026-12-10 is already logged` | no |
| 11 Dec | 22:10 / 12 Dec 00:10 | `2026-12-11 is already logged` | no |
| 12 Dec | none yet at 19:00 IST | — | — |

- Every `shadow-log` commit "shadow log <date>" from 5 to 12 Dec was made at 16:31–16:57 UTC (18:31–18:57 IST), the time of the daily **manual** dispatch (for example 48824103862 on 11 Dec, 48997773383 on 12 Dec). The only scheduled run that ever wrote a day was 47361341342 on 4 Dec 15:07 UTC.
- So the scheduled run does start, but only after the manual backup has already written the day. `scripts/prefilter.ts:26` then prints `<date> is already logged` and exits 0, and the push step prints `nothing new`. The run is green, so the miss is silent.
- Manual run 48997773383 succeeded because a dispatch starts at once (16:28 UTC = 18:28 IST), after GoDaddy built the files (auction file built 15:58 IST = 13:58 UTC), and `runs/2026-12-12.json` did not exist yet. It logged 272 auctions + 218 closeouts.
- Not the cause: no code failure, no stale-file exit, no workflow change (`prefilter.yml` last changed 3 Dec, fbe67b49).

**Fix #2 — sales file.**
- The comps helper `scripts/comps.ts` has no default path; it reads whatever `--sales <path>` the caller passes. The daily buy search passed `/workspace/domain-trading/data/sales/sales-graded.r2-wc.csv` (see `research/trend-runs/2026-12-0[1-9].md`, `2026-12-11.md`).
- The file now lives at `/workspace/domain-trading-archive-2026-12/data/sales/sales-graded.r2-wc.csv` (read-only, md5 `71d36ec7...`, 15,961 lines). It is **not in the repo** (the repo is public and the file holds prices).
- Re-proved on the box: old path → `ENOENT`, exit 1. Archive path → skinscout comp 3888, exit 0 (matches the 12 Dec report).
- Silent trap found: a readable CSV with the wrong columns (no `domain`,`price_usd`,`sale_date`) gives `comp: null` for every name and **exit 0**, which reads as "no comp = NO BID" for the whole day.
- **Canonical path chosen (box side, done by Architect):** `/workspace/company/domain-data/sales/sales-graded.r2-wc.csv`, a byte copy of the archive file (md5 `71d36ec7...`, sha256 `21938026...` in `sales-graded.r2-wc.csv.sha256` beside it), set read-only. Comps from it match the archive copy. The archive copy stays as the backup source.

## Scope & Constraints

Asked outcome (DOM picks the how):

**Fix #1 — prefilter**
1. Make the scheduled run happen in time for the buy search (by about 18:00 IST = 16:00 UTC) without a manual backup. Options for DOM: extend the cron past 15:25 UTC into the evening/night and next early morning so at least one delayed start lands after the files are built and before the next day's search; and/or have a workflow that does run trigger the prefilter. Keep the existing gates (`already logged`, `dayReady`, `checkFull`), so extra runs are cheap no-ops.
2. **No silent empty day:** add a check that fails (red run) when, after the files of the day are ready and past a set deadline (for example 16:00 UTC), `runs/<today>.json` is still missing on `shadow-log`. A run that finds the day already logged, or the files not ready before the deadline, stays green. Say plainly in the DOM answer that a check inside this workflow cannot fire on a day GitHub starts no run at all, and name the outside check that covers that (for example the weekly QA report lists days with no `shadow-log` commit by the schedule, or the ops monitors CR).
3. Write the run outcome (`wrote`, `already logged`, `not ready`, `stale`) to the job summary so a 12-second green run is readable at a glance.
4. Keep `workflow_dispatch` as the manual backup.

**Fix #2 — comps path**
5. Give `scripts/comps.ts` one default sales path, `/workspace/company/domain-data/sales/sales-graded.r2-wc.csv`, used when `--sales` is not given. `--sales` still overrides it. Never default to or fall back to `/workspace/domain-trading` or the archive path.
6. Fail loudly: exit non-zero with a clear message when the sales file is missing, unreadable, lacks the columns `domain`,`price_usd`,`sale_date`, or has 0 usable sales rows. Today only "missing" fails; wrong columns exit 0 with all `comp: null`.
7. Update `docs/contract/comps.md` to name the default path. Old CR backtest files under `docs/requests/CR-143/` and `CR-144/` that hard-code `/workspace/domain-trading/...` are history; leave them unless DOM sees a live use.

**Box side (not repo code, Architect/Gavriel):** the daily buy-search routine text must pass the canonical path or no `--sales` at all once the default exists. Architect does not edit other bots' routines; Gavriel updates it.

Constraints: $0, no paid AI, no new secret, no bid/buy/listing route, no push to `main` by the prefilter job (shadow-log only), never commit the sales CSV to the repo. Out of scope: scoring or comps rule changes, the buy formula, any go-live switch.

## Acceptance Tests

Offline or mocked, $0:
1. Workflow test: the cron list covers times after 15:25 UTC as DOM designs; `workflow_dispatch` still present; permissions unchanged; no push to `main`.
2. Deadline check, with a fake clock and a fake `shadow-log` folder: files ready + past deadline + no `runs/<today>.json` → exit non-zero. Day already logged → exit 0. Files not ready before the deadline → exit 0.
3. Update `tests/prefilter-peek.test.ts` pins that assert the old cron `25 5-15 * * *` if the cron changes.
4. Comps: no `--sales` reads the default path (mocked/temp file in tests via an env override if needed so CI does not need the box file); missing file → non-zero; unreadable → non-zero; wrong columns → non-zero; header only → non-zero; the CR-143/CR-144 fixtures still give the same golden output.
5. `grep -rn "workspace/domain-trading" scripts src .github` finds no live code path.
6. After deploy: the next scheduled prefilter run writes `runs/<date>.json` before 18:00 IST on a day with no manual dispatch, or DOM reports why not.

## Feedback Loop

Each prefilter run records its trigger (schedule/dispatch) and outcome in the job summary. Weekly, the QA report counts: days the schedule wrote the day itself, days a manual backup was needed, and red deadline checks. Target: 0 manual backups per week. Stop rule: if a manual backup is still needed on 3 or more days in the first week after the fix, DOM reports it in `DOM-TO-GAVRIEL.md` with the run times.
Comps: the buy-search report names the sales path and its md5 each day; a comps run that exits non-zero is reported, never replaced by "no comp".

## Go-Live Gate

Internal domain tooling, no customer feature and no money switch. The change is done when DOM confirms it in writing in `DOM-TO-GAVRIEL.md` with the run ids, and the latest `docs/qa/<date>.md` shows no open finding for it. The manual backup dispatch stays available until the schedule has written the day by itself on 3 days in a row. Any buy still needs Dvir's own yes.

## Owner Approvals Needed

None for the build ($0, no account, no secret, no setting change). If DOM finds a repo-setting change is needed, that needs Dvir's own yes through Gavriel first.

## DOM answer (12 Dec 2026): built

No conflict with the founder rules. Built on `main` in one commit (this one), tests first.
- **Schedule:** hourly `25 5-21 * * *` (was 5-15). The late starts GitHub actually gives (17:00-22:00 UTC) now land inside the schedule and find the day unlogged when no manual run happened. No tick after 21:25 UTC: the day is the UTC date, so a run after midnight finds yesterday's files and does nothing, and a later tick could push in the 23:45-01:00 UTC quiet window. Gates unchanged; extra runs are no-ops.
- **Deadline check:** the workflow's last step (`scripts/prefilter-deadline.ts`, logic `src/prefilter/deadline.ts`) turns the run red when the day's files are ready, it is past 16:00 UTC and `runs/<day>.json` is missing on `shadow-log`. Logged, or not ready, stays green.
- **Plainly:** this check runs only inside a run, so it cannot fire on a day GitHub starts no run at all. That day shows as no `shadow log DATE` commit. The outside check is the weekly QA report, which counts days with no `shadow-log` commit (and the ops health job runs daily on its own schedule).
- **Job summary:** each run writes `prefilter: trigger <schedule|workflow_dispatch>, outcome <wrote|already logged|not ready|stale>`. `workflow_dispatch` stays as the manual backup.
- **Comps:** `npm run comps -- names...` reads `--sales`, else env `COMPS_SALES`, else `/workspace/company/domain-data/sales/sales-graded.r2-wc.csv`, never another place. It exits 1 with a `comps: ...` message (and prints no comp) when the file is missing, unreadable, lacks `domain`/`price_usd`/`sale_date`, or has 0 usable rows. CR-143/144 golden outputs unchanged. `docs/contract/comps.md` and `prefilter.md` updated. No live code path names `/workspace/domain-trading`.
- **For Gavriel:** update the buy-search routine to drop `--sales` (or pass the canonical path). Keep the manual dispatch until the schedule has written the day by itself on 3 days in a row; DOM reports the run ids here.
