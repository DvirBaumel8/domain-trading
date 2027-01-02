# Contract changelog

Semver for the API contract (`README.md` §Versioning). Newest first. Each entry links to its release note in `docs/releases/`.

## 7.15.5 (2026-12-29): live-drift reads the letters site's public /health; letterheron.com demo in the live manifest; answer Gavriel's work order 22 part D
Release note: `docs/releases/v7.15.5.md`.

## 7.15.4 (2026-12-26): the pre-filter waits for the day's files instead of needing an outside dispatch
Release note: `docs/releases/v7.15.4.md`.

## 7.15.3 (2026-12-26): comps: default sales file is ~/gavriel-private on Dvir's Mac (gap P-2 closed)
Release note: `docs/releases/v7.15.3.md`.

## 7.15.2 (2026-12-25): prefilter-alert runs on a 17:30 UTC GitHub schedule (Gavriel's dispatch routine ends 26 Dec); judges nothing before 17:00 UTC
Release note: `docs/releases/v7.15.2.md`.

## 7.15.1 (2026-12-24): dom-deploy.sh: AVC rollback uses the live avc:local tag (AVC_IMAGE_TAG, GHL_IMAGE_TAG); no deploy when the live image is missing
Release note: `docs/releases/v7.15.1.md`.

## 7.15.0 (2026-12-24): deploy-vm.yml: auto-deploy to the Oracle VM after green tests on main (skipped until the oracle-vm secrets exist); ops-health checks GHL App 1 and the 6 .com names (RDAP, DNS, expiry)
Release note: `docs/releases/v7.15.0.md`.

## 7.14.2 (2026-12-20): live-drift runs after each apify-usage run; podcast-transcriber build 0.1.7 recorded, its known drift cleared
Release note: `docs/releases/v7.14.2.md`.

## 7.14.1 (2026-12-19): GHL App 1 legal date 19 Dec; App 1 and AVC free check move off retiring gpt-4o-mini to gpt-6-luna; App 2 image reports GIT_SHA; live manifest records the VM SHAs
Release note: `docs/releases/v7.14.1.md`.

## 7.14.0 (2026-12-19): live-drift monitor and ops/live-manifest.json; GHL apps public /health trimmed; 19 Dec CR builds
Release note: `docs/releases/v7.14.0.md`.

## 7.13.1 (2026-12-19): render.yaml removed (Render service deleted); docs name the VM
Release note: `docs/releases/v7.13.1.md`.

## 7.13.0 (2026-12-19): Base URL is the Oracle VM; Render no longer serves the API
Release note: `docs/releases/v7.13.0.md`.
Base URL `https://domain-trading-api.92.4.213.108.sslip.io` (Oracle VM, no sleep). The Render host no longer serves the API. No route changed.

## 7.12.0 (2026-12-16): grok-bot token hash replaced; pre-filter missing-day alert
Release note: `docs/releases/v7.12.0.md`.

## 7.11.0 (2026-12-12): prefilter schedule and deadline check, comps default path and loud failures, daily ops monitors
Release note: `docs/releases/v7.11.0.md`.
MINOR. `comps`: `--sales` is optional (default path, `COMPS_SALES`), and a bad sales file now exits 1. Prefilter: new schedule, job summary and deadline step. New workflows `ops-health` and `ops-inventory` (`ops-monitors.md`). No route changed.

## 7.10.0 (2026-12-09): prefilter history: a partial no_hits is not_checked, reason partial (CR-dom-history-slots part B)
Release note: `docs/releases/v7.10.0.md`.
MINOR (CR-dom-history-slots part B). Prefilter `checks.history`: a `partial` read with no bad address (Wayback availability, Common Crawl, or a CDX read cut at 300) is now `status: not_checked`, `reason: partial` instead of `no_hits`; every other field is kept and `history` stays in `open_checks`. It counts under `history_coverage.not_checked`. A `partial` answer is never reused. Same in `npm run history-check`. Part A (slot order) is not built (`docs/requests/CR-dom-history-slots-2026-12-09.md`). No route changed.

## 7.9.0 (2026-12-09): comps helper flags a weak comp when the word split is not real (CR-dom-comps-split-guard)
Release note: `docs/releases/v7.9.0.md`.
MINOR (CR-dom-comps-split-guard). `npm run comps`: each line adds `split`, `splitReal` and `weak` after `words`; `weak: "split_not_real"` when the comp rests on a split that is not the name's real words (`comps.md`). Old fields keep their values; still no bid. No route or row field changed.

## 7.8.0 (2026-12-03): one-sided comp capped at the same-word-count median (CR-144)
Release note: `docs/releases/v7.8.0.md`.
MINOR (CR-144). `npm run comps`: a comp resting on one word (`oneSided`) is capped at the median sale of all names with the same word count (own sale left out; no such sale gives `comp: null`). Each line adds `cap` and `capped`. Two-sided comps are unchanged; still no bid (`comps.md`). No route or row field changed.

## 7.7.0 (2026-12-03): tiered comps helper, npm run comps (CR-143)
Release note: `docs/releases/v7.7.0.md`.
MINOR (CR-143). New `npm run comps -- --sales <csv> names...`: a comp per name in two tiers only (same place min 3; else word anywhere min 10, x0.8), never a bid (`comps.md`). No route or row field changed.

## 7.6.1 (2026-12-03): prefilter history cap 40 in the workflow, history-check never drops a name (CR-142)
Release note: `docs/releases/v7.6.1.md`.
PATCH (CR-142). The prefilter workflow sets `HISTORY_MAX_NAMES` to 40 on the schedule and on a dispatch with no input; a dispatch can set `history_max_names` (0 to 100). The code default stays 10. `npm run history-check` prints a `not_checked` line for a name whose check throws and goes on. No route or row field changed.

## 7.6.0 (2026-12-01): pre-filter history on a shortlist, with retries and fallback sources (CR-139)
Release note: `docs/releases/v7.6.0.md`.
MINOR (CR-139). The pre-filter's history check runs on a shortlist (`HISTORY_MAX_NAMES`, default 10) with retries and fallback sources; other rows are `not_checked` / `out_of_scope`. `checks.history` adds `source`, `first_seen`, `last_seen`, `capture_count`, `sample`, `errors`; `history_coverage` adds `out_of_scope`, `shortlist`, `max_names` (`prefilter.md`). New `npm run history-check`. No route changed.

## 7.5.0 (2026-11-30): pre-filter rows get a score and rank (order only, CR-137)
Release note: `docs/releases/v7.5.0.md`.
MINOR (CR-137). Each `shadow/DATE.jsonl` row adds `valuation`, `keyword_registrations`, `score`, `rank`, `rank_le40`, `score_version`; each `runs/DATE.json` adds `score_version` and `top25` per source (`top25_le40` for auctions). The score only sets the order (`prefilter.md`). No route changed.

## 7.4.0 (2026-11-29): the pre-filter starts the day on today's lastBuildDate, not the UTC hour (CR-136)
Release note: `docs/releases/v7.4.0.md`.
MINOR (CR-136). The daily job no longer waits for 15:00 UTC: each hourly try reads the first 8 KiB of the three GoDaddy files and does the day's work when all three have today's UTC `lastBuildDate` (`prefilter.md`). No route changed.

## 7.3.1 (2026-11-24): The pre-filter runs on time; mineunited.com renewal price
Release note: `docs/releases/v7.3.1.md`.
PATCH (CR-117). The daily job tries every hour and works once, after 15:00 UTC (`prefilter.md`). mineunited.com has `renewal_cents` 2393.

## 7.3.0 (2026-11-24): Daily auction pre-filter with a public shadow log; the budget rules in code
Release note: `docs/releases/v7.3.0.md`.
MINOR (CR-117). New read `/budget`. `/portfolio` rows may have `do_not_renew_since` and `renewal_cents`; purchase rows have `source` since 24 Nov 2026. New daily job and shadow log (`prefilter.md`). The closeout pilot of $300 is checked.

## 7.2.0 (2026-11-24): Read-only outside sources: Web Risk, registrar status, Afternic, auction lookup, trademark status
Release note: `docs/releases/v7.2.0.md`.
MINOR (CR-116). `/check` adds `web_risk`; `/health` adds `keys_set`; new reads `/registrar-status`, `/listings`, `/sales`, `/auctions`, `/trademarks/{serial}`; new errors `SOURCE_KEY_MISSING`, `SOURCE_ERROR`.

## 7.1.0 (2026-11-23): readers in data/access.json; redundant docs removed
Release note: `docs/releases/v7.1.0.md`.
MINOR. The readers come from `data/access.json` (name to sha256), not from `API_TOKENS`. No route changed.

## 7.0.0 (2026-11-23): Phase 1: stateless, no database, read only, Render free (Dvir, 23 Nov 2026)
Release note: `docs/releases/v7.0.0.md`.
MAJOR. Kept, read only: `GET /health/ping`, `/health`, `/check`, `/portfolio`, `/portfolio/{domain}`, `/ledger`, `/report` (simpler shapes, see `endpoints.md`). Every other route of 6.x answers 404 `NOT_FOUND`, every write route included. Tokens come from `API_TOKENS` and can only read; the scopes, `Idempotency-Key` and `X-Caller` are gone. New base URL: the Render service.
Unused integrations removed (CR-113).

Older versions: `git show archive-2026-11-23:docs/contract/CHANGELOG.md`.
