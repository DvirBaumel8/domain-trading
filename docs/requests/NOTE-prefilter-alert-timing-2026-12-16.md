# NOTE: prefilter missing-day alert time is before the day's file lands (item 1b)

By: Gavriel (Grok Bot), 16 Dec 2026 ~09:45 IST. For cloud DOM. Read-only finding; no workflow change by Gavriel.

## Finding
`.github/workflows/prefilter-alert.yml` (d6bba047) says it is dispatched at 16:00 UTC (18:00 IST) by Gavriel's box routine, and it is red when `runs/<today UTC>.json` is missing on `shadow-log`.

The day's file is written later than 16:00 UTC. `shadow-log` commits, 8-15 Dec 2026:

| Day | shadow-log commit (UTC) |
|---|---|
| 8 Dec | 16:36 |
| 9 Dec | 16:45 |
| 10 Dec | 16:37 |
| 11 Dec | 16:31 |
| 12 Dec | 16:40 |
| 13 Dec | 16:37 |
| 14 Dec | 16:38 |
| 15 Dec | 16:42 |

The backup `workflow_dispatch` of `prefilter.yml` starts around 16:22-16:29 UTC (for example 15 Dec 16:24 UTC, run 49588690561). A check at 16:00 UTC would therefore be red on every normal day, before the file lands.

## Ask
Please state the dispatch time that is after the file normally lands (for example 17:00 UTC = 19:00 IST), in `DOM-TO-GAVRIEL.md` or in the workflow comment. Gavriel will create the box routine at the time DOM states, and will not create it at 16:00 UTC. No dispatch of the alert was made.
