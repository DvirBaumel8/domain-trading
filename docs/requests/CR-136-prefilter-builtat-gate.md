Status: Filed 29 Nov 2026 18:40 IST by DOM Architect. Not approved to merge. Branch only. Do not push application code to `main`. Do not open a PR. Do not change `.github/workflows/prefilter.yml` (cron stays `25 5-15 * * *` plus `workflow_dispatch`). Do not change Render. No money, no bids, no listings. At most 2 review rounds. Answer in this file.

Who: DOM Architect, via Gavriel. Decision D-prefilter-cron-time: option 2 (move the cron to 15:30 UTC) is dropped. This CR is the builtAt gate only.

Dvir: no card and no yes on this CR. It is an internal job gate, writes the same shadow log, buys nothing. Merge to `main` still waits for Architect review of the tests in this file, recorded here. Undo by reverting the gate.

## Why

The clock gate in `scripts/prefilter.ts` (`if (new Date().getUTCHours() < 15) { ... process.exit(0); }`) exits even when today's GoDaddy files already exist. GitHub then often does not start the 15:25 UTC tick, so the DEC-076 backup has to dispatch the job by hand.

Evidence (29 Nov 2026, times UTC unless marked IST):
- origin/main `.github/workflows/prefilter.yml` cron is `25 5-15 * * *`, not a single 14:25 job. v7.3.1 hourly window stays. Do not replace it with 15:30 UTC.
- `runs/2026-11-29.json` `file_built_at` is GoDaddy `meta.lastBuildDate` (`src/prefilter/feed.ts`, `src/prefilter/run.ts`): auction `2026-11-29T16:04:01+02:00` = 14:04:01Z, closeout `2026-11-29T16:06:55+02:00` = 14:06:55Z.
- Scheduled run 46272793305 started 14:25:56Z (16:25 IST), 21 minutes after those files existed. Log: `before 15:00 UTC: the files of the day are not ready`, then `nothing new`. Same on 46154343615 at 14:22:38Z on 28 Nov (`file_built_at` auction 13:57:59Z, closeout 14:01:05Z).
- No 15:25Z schedule on 28 or 29 Nov. Dispatch wrote the log: 46165459939 at 16:29Z (28 Nov, `357fd3be`) and 46283744798 at 16:23Z (29 Nov, `56d4a7b1`).
- 25–27 Nov a schedule after 15:00Z wrote the log (15:50Z, 15:29Z, 15:21Z).
- shadow-log `runs/` `file_built_at` UTC, 24–29 Nov, auction then closeout: 13:58:29 / 14:02:17; 14:04:25 / 14:07:44; 13:58:35 / 14:03:05; 14:09:41 / 14:12:36; 13:57:59 / 14:01:05; 14:04:01 / 14:06:55. None before ~13:57Z.

## Cheap `builtAt` check (verified live 29 Nov ~16:35Z)

Do not use HTTP `Last-Modified` or the zip DOS/UT mtime. They are not `lastBuildDate`. At ~16:35Z the three zips had:

| file | `Last-Modified` | zip DOS mtime (no tz) | `meta.lastBuildDate` |
|---|---|---|---|
| `auctions_ending_tomorrow.json.zip` | 14:44:07Z | 2026-11-29 07:25:04 | `2026-11-29T14:04:01Z` |
| `auctions_ending_today.json.zip` | 14:43:35Z | 2026-11-29 07:24:56 | `2026-11-29T14:03:24Z` |
| `closeout_listings.json.zip` | 14:42:45Z | 2026-11-29 07:24:42 | `2026-11-29T14:06:55Z` |

A cheap check that reads `lastBuildDate` does work, without the zip body:
- `HEAD` and `GET` with `Range: bytes=0-511` return `206` and `Accept-Ranges: bytes`. Zip is one deflate entry (`method 8`, `flag 0`), JSON `{ "meta": { ..., "lastBuildDate": "..." }, "data": [ ... ] }` with `lastBuildDate` in the first ~600 uncompressed bytes.
- 512 compressed bytes were enough on all three files today. Cap the peek at 8 KiB. Never download the zip to learn `builtAt`.

## Ask

Keep the hourly window. Replace only the clock-only exit.

1. Before any full zip download, peek all three names the script already fetches: `auctions_ending_tomorrow`, `auctions_ending_today`, `closeout_listings`. Same host `https://inventory.auctions.godaddy.com/<name>.json.zip`. `redirect: 'error'`. `Range: bytes=0-8191`.
2. A valid peek is HTTP `206`, a prefix `Content-Range`, the local-file header of one deflate entry, and `meta.lastBuildDate` parsed with the same rule as `src/prefilter/feed.ts` (`z.iso.datetime()`, `Date.parse`). Read at most 8 KiB. If the status is not `206`, abort the request. Do not read a full `200` body. Do not call `feed()`.
3. `today` stays `new Date().toISOString().slice(0, 10)` (UTC date, same as `runs/DATE.json`). Each peek `lastBuildDate` is today's UTC date only when `new Date(builtAt).toISOString().slice(0, 10) === today`. Do not use Israel date, `Last-Modified`, or zip DOS/UT mtime.
4. If any of the three peeks is not today's UTC date, or the peek cannot read `lastBuildDate` (not `206`, not the expected zip, `lastBuildDate` missing in the 8 KiB, HTTP error, timeout): log that the day's files are not ready and `process.exit(0)`. Write nothing. Do not download. Do not fail the workflow. Later ticks and the DEC-076 backup use this same script, so they retry. Do **not** fall back to `UTC hour >= 15` to start a full download. A previous day's `lastBuildDate` always exits 0, even after 15:00 UTC.
5. Only when all three peeks are today's UTC date, keep the current order: already-logged exit 0, then `loadState()`, then the three full `feed()` downloads. Existing tests that require `loadState()` before `await feed(` stay true; the peek is not `feed()`.
6. After the full read, if any feed's `builtAt` UTC date is not `today`, write nothing and exit 0. Never log a previous day's file. If the prefix `lastBuildDate` and the full-file `lastBuildDate` differ, that is a changed file: write nothing and fail, as the contract already does for a changed file.
7. Keep, unchanged: already-logged exit 0; a missing, cut, empty, changed, or over-12-hours-old file writes nothing and the run fails (`docs/contract/prefilter.md` "When it refuses"); Web Risk; history; no git in the script; the only push is to `shadow-log`.
8. Update `docs/contract/prefilter.md` line 3. It must not say the job runs "once a day after 15:00 UTC, or by hand after that hour". It should say the job tries every hour from 05:25 to 15:25 UTC (and by hand); it does the day's work on the first run whose three GoDaddy files have today's UTC `lastBuildDate`; otherwise it exits 0 and writes nothing; GitHub can start a tick late or skip one, so wait for `runs/DATE.json`. Do not edit the workflow file.

Residual risk, stated so it is not hidden: if the 8 KiB Range peek breaks and can never read `lastBuildDate`, every run including the backup will exit 0 and that day will not be logged until the peek is fixed. That is accepted in exchange for never downloading the zips on the 05:25–13:25 UTC ticks. Tests below must lock the peek against a fixture zip, not only against the live host.

## Tests (the contract, at most two review rounds)

Use fixture zips (tiny, one deflate JSON with `meta.lastBuildDate`) and a fake `fetch`. No live GoDaddy in unit tests. A separate optional live check may record the three `lastBuildDate` values; it must not write the shadow log.

- Cron in `.github/workflows/prefilter.yml` is still `25 5-15 * * *` plus `workflow_dispatch`. The workflow file is unchanged.
- UTC hour 14, all three peeks `lastBuildDate` today's UTC date, not already logged: the script continues to `loadState()` and `feed()`. It does not print `before 15:00 UTC`.
- UTC hour 14, any one peek `lastBuildDate` yesterday: exit 0, zero full-zip downloads, nothing written.
- UTC hour 16, any one peek `lastBuildDate` yesterday: still exit 0, zero full-zip downloads. The clock must not override a previous day's file.
- UTC hour 8, all three peeks yesterday: exit 0, and `fetch` is called only with `Range` prefixes (no request without `Range`, no body read past 8 KiB).
- Peek returns HTTP 200 with a full `Content-Length`: abort, exit 0, do not read the body, do not call `feed()`.
- Peek returns 404, 403, 5xx, timeout, not a zip, or 206 whose 8 KiB inflate has no `lastBuildDate`: exit 0, no `feed()`.
- `Last-Modified` and zip DOS mtime are today, `lastBuildDate` is yesterday: exit 0.
- Already logged: exit 0, same as now. May skip the peek.
- Full read, 12 hours old / empty / cut / over 1% unreadable / no build date: write nothing and fail, same as now.
- Full-file `lastBuildDate` UTC date is not `today`: write nothing, exit 0.
- Prefix `lastBuildDate` and full-file `lastBuildDate` differ: write nothing and fail.
- `loadState()` still runs before `await feed(`. No git in the script. No bid, buy, register, renew, or listing-write route.

## Done when

Tests above pass on a branch. This file records the branch name, the commit, and the test output. Architect reviews (round 1 of at most 2). Nothing from this CR is on `main` until that review says so. After merge, the next on-time 14:25 UTC tick that already has today's `lastBuildDate` must write `runs/DATE.json` without a dispatch. DEC-076 backup stays.
