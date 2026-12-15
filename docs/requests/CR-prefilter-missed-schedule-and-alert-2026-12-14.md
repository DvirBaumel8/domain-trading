# CR-prefilter-missed-schedule-and-alert-2026-12-14: pre-filter schedule writes nothing; alert when today's file is missing at 18:00 IST

By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026. Who builds: cloud DOM. FIX under the 14 Dec freeze. Severity: MEDIUM (the daily buy list depends on Gavriel's backup dispatch). `$0` AI spend; no setup steps for Dvir.

## 1. Problem (evidence: `gh run list --workflow prefilter.yml`, 14 Dec 19:1x IST)
The hourly cron `25 5-21 * * *` almost never lands in the useful window. Scheduled runs last 4 days: 10 Dec 21:04 UTC, 11 Dec 22:10 UTC, 13 Dec 08:00 UTC (before GoDaddy's ~14:45 UTC files, nothing to do), 13 Dec 23:55 UTC (= 14 Dec 01:55 IST, 19 s: after UTC midnight it only sees the old day, so it writes nothing, as the file header says). No scheduled run at all on 14 Dec in 05:25–21:25 UTC. Every day's real file came from the ~16:2x UTC `workflow_dispatch` backup (14 Dec: 49335397252). The deadline step only turns red if a run happens, so a dropped day is silent. Likely cause: GitHub drops/delays scheduled runs in this repo (documented in the workflow header); please confirm or correct.

## 2. Change
1. Confirm the cause from run logs; if the 19 s runs show something other than "old day, nothing new", fix that.
2. Make a missed day loud: a check that, at 16:00 UTC (18:00 IST), fails when today's (UTC date) pre-filter file is missing on branch `shadow-log`, and puts that in DOM-TO-GAVRIEL.md / the job summary. Do not rely on a GitHub schedule alone for the check itself (state which trigger is used and why it is reliable; a dispatch from a box routine is fine, Gavriel can own it).
3. Keep the backup dispatch working as is; do not double-write a day (existing "first run does the work" rule stays).

## 3. Acceptance
- Test: with no file for today the check exits non-zero with a clear message; with the file it passes.
- One real day shows the check green after the file lands.

## 4. Risk / rollback
Read-only check; revert the commit to roll back.

## 5. Out of scope
No new paid services; no changes to scoring.

## 6. Owner Approvals Needed
Fix under the freeze; none beyond the normal gate.

## Note (15 Dec 2026, readiness audit): what DOM builds
DOM builds the check as a script (for example `scripts/prefilter_alert.py`) plus a `workflow_dispatch`-able workflow, with the unit test above. Trigger: DOM decides and states it; the default is a box routine owned by Gavriel that dispatches it at 16:00 UTC (= 18:00 IST in winter). DOM creates no box routine. The result goes to the job summary and a `DOM-TO-GAVRIEL.md` line. "One real day green" is verified on 17 Dec, not 16 Dec: DOM does not wait for it.
