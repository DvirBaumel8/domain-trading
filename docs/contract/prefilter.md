# The daily pre-filter and the shadow log (CR-117)

A GitHub Actions job (`.github/workflows/prefilter.yml`). It tries every hour from 05:25 to 21:25 UTC (`25 5-21 * * *`), and by hand (`workflow_dispatch`, the backup). It does the day's work on the first run whose three GoDaddy files all have today's UTC `lastBuildDate` (read from the first 8 KiB of each file, never by downloading it); otherwise it exits 0 and writes nothing. GitHub starts this repo's ticks hours late and drops most of them, so the window runs into the evening: a late start still lands after the files are built (about 14:00-14:45 UTC). There is no tick after 21:25 UTC: the day is the UTC date, so a run after midnight sees yesterday's files, exits 0 and writes nothing, and a late tick must not push in 23:45-01:00 UTC. Wait for `runs/DATE.json`.

**Waiting (7.15.4):** a scheduled run that starts between 10:30 and 15:00 UTC does not stop when the files are not ready: it asks every 2 minutes until they are, at the latest 15:00 UTC, and then does the day's work (usually about 14:10 UTC). Outside that window, and on a dispatch, it asks once. A line added to `kills.txt` while a run waits counts from the next day.

**Job summary:** each run writes its trigger (`schedule` or `workflow_dispatch`) and outcome (`wrote`, `already logged`, `not ready`, `stale`) to the run's summary. A run that fails writes no outcome; it is red.

**Deadline check** (`npm run prefilter-deadline -- <folder>`, the last step, after the push): the run turns red when the day's three files are ready, it is 16:00 UTC (18:00 IST) or later, and `runs/DATE.json` is still missing. The day already logged, a time before 16:00 UTC, or files not ready: green. It runs only inside a run, so it cannot fire on a day GitHub starts no run at all; that day shows as a missing `runs/DATE.json` (and no `shadow log DATE` commit), which the weekly QA report counts. 

**Missing-day alert** (`.github/workflows/prefilter-alert.yml`, `npm run prefilter-alert -- <folder>`): read-only, on a GitHub schedule at **17:30 UTC (19:30 IST)** since 7.15.2 (Gavriel's box routine that dispatched it ends 26 Dec 2026), and by hand. It is red when `runs/<today UTC>.json` is missing on `shadow-log` at or after 17:00 UTC, whatever the reason. Before 17:00 UTC it judges nothing and stays green (the file normally lands at 16:30-16:45 UTC, and a late tick after UTC midnight must not check the new day). GitHub may drop a tick: that day has no alert, and the weekly QA report still counts missing days.

It reads GoDaddy's public inventory files, drops what fails fixed rules, and logs the rest. It judges nothing and buys nothing. It is not a route: the files are too big for the API server.

## Where the log is
Branch `shadow-log` of this repo, one file a day (UTC date), read by raw URL, so it does not depend on the API host:
`https://raw.githubusercontent.com/DvirBaumel8/domain-trading/shadow-log/runs/YYYY-MM-DD.json`

| File | Inside |
|---|---|
| `runs/DATE.json` | The day's counts: read, dropped by reason, killed with the evidence, logged, totals, `history_coverage` (`checked`, `reused`, `not_checked` = on the shortlist but the 40 minutes were used, or a partial read with no bad address (`reason: partial`), `error`, `out_of_scope` = not on the shortlist: names that reached the history check, they add up; plus `shortlist`, the domains picked in order, and `max_names`), `score_version`, and per source in `files`: `top25` (`domain, score, rank, price_cents`), plus `top25_le40` for auctions. Written last: **no file = no complete run that day, never "no names"** |
| `shadow/DATE.jsonl` | One line a name: `domain, source, auction_id, logged_at, file_built_at, ends_at, price_cents, bids, age, exact_match_tlds, developed_tlds, valuation, keyword_registrations, budget, checks, open_checks, score, rank, rank_le40, score_version` |
| `closes/DATE.jsonl` | The day after: `domain, source, logged_at, last_price_cents, last_bids, seen_at, final, reason` |

**Retention:** none yet. `totals` in `runs/DATE.json` are all-time counts over every file on the branch, so the branch is not pruned until those totals are kept in their own file (the branch grows about 0.45 MB a day).

**The log is public.** Never put our maximum, planned price or Buyer's view in it. Gavriel keeps those.

## The gates, in order
1. `.com`, letters only, at most 13 letters.
2. Auctions (`auctions_ending_tomorrow`): at least 16 hours left and **at least one bid**. Each auction is seen once, the day before it ends.
   Closeouts (`closeout_listings`): $5 to $11, the same name live on at least 3 other endings (`developedTlds`), at least 5 years old. They usually end the same evening.
3. Not adult by GoDaddy's mark, not a name of ours, not in `docs/requests/kills.txt` (bots add lines there), not logged in the last 14 days.
4. Not over a cap on the price alone. The files have no renewal price, so a logged name is always `budget: unknown`: ask `/budget` for a finalist.
5. Web Risk: `flagged` is killed. `missing_key` and `error` stay open, never clean.
6. Site history by page addresses (not page text): two different ones with an adult, pharma, gambling or spam word kill, one is `suspect`. `no_hits` is not "clean". `partial` = more than 300 captures, or an answer from a fallback source. A `partial` read with no bad address is written `status: not_checked`, `reason: partial`, with every other field kept (CR-dom-history-slots, from 7.10.0; before that it was `no_hits`); only a full CDX read can be `no_hits`. The same holds for `npm run history-check`.
   - **Shortlist (CR-139):** after Web Risk every row is scored and ranked, then at most `HISTORY_MAX_NAMES` names (0 to 100; any other value fails the run before any network; the workflow sets 40 on the schedule and on a dispatch with no input, and a dispatch can set the `history_max_names` input, 0 to 100 (CR-142); the code default when the env is unset is 10) get a new read: auctions picked in turn from the `rank_le40` order and the `rank` order (the next unpicked name of each, `rank_le40` first), closeouts by `rank` only to fill places left. Every other row is `status: not_checked`, `reason: out_of_scope`, `source: null`, `history` stays in `open_checks`; that is not an error and is never retried. Killed names are dropped and the rest ranked again. A name with a usable full (not `partial`) Wayback CDX answer in the last 30 days of `shadow/*.jsonl` keeps it (`reused_from` = that file's date, `source: reused`), on or off the shortlist, uses no place and makes no call.
   - **Sources, in turn:** Wayback CDX (JSON, up to 300 captures, scan on 200 text/html); only if it failed, Wayback availability (oldest and latest snapshot, no addresses, so no scan); only if both failed, the newest 3 Common Crawl indexes (scan on 200 text/html; its 404 "No Captures found" is an answer). One request start per 4 s across archive.org, one per 1 s on Common Crawl, 15 s timeout. Up to 4 tries on a timeout, a network error, 429 or 5xx, waiting 4, 8, 16 s (or `Retry-After`, at most 60 s); other 4xx and bad shapes go to the next source. A source that fails every try on 3 names in a row is skipped for the rest of the run (`SKIPPED_SOURCE_DOWN`). A shortlist name that errored is tried once more at the end. After 40 minutes the rest of the shortlist is `not_checked` (`the time for this run is used`).
   - **New `checks.history` fields** (old rows lack them): `source` (`wayback_cdx`, `wayback_available`, `commoncrawl`, `reused`, `unavailable`, or `null` when not asked), `first_seen`, `last_seen` (`YYYY-MM-DD` or `null`), `capture_count` (`null` from availability; a lower bound when `partial`), `sample` (up to 5 `date, status, url` already read), `errors` (`source, code, http_status, detail, attempts`, one per failed source). `first_snapshot` = `first_seen` when a CDX read was not partial.
   - **History stays open** (`history` in `open_checks`) for `out_of_scope`, `not_checked`, `suspect`, any `partial` answer (so every availability or Common Crawl answer), and `status: error` with `reason: ALL_SOURCES_FAILED`, `source: unavailable`. Those are never `no_hits` and never reused. A shortlist name that errored and comes back `partial` on its retry keeps that answer.
   - **Passers after the fact:** `npm run history-check -- a.com b.com` (up to 25 names) runs the same chain and prints one JSON line per name (`domain` plus the fields above). A name whose check throws still prints its line, `status: not_checked`, `source: unavailable`, `reason` = the error (CR-142); the next name goes on. It writes no file and touches no branch.

`open_checks` lists what a bot still has to do; it always has `budget`, `trademark` (USPTO has no word search by API) and `spamhaus` (its free lists are for non-commercial use only, so it is not called). The previous owner's brand is Buyer's check.

## The score (CR-137)
`score` (0 to 1) is a fixed model, `score-v1`, from the frozen files in `data/score-v1/`: the label split into 1 to 3 words of a word table, word frequency, past .com sale counts per word, and for auctions also the price, bids, `valuation`, `exact_match_tlds`, `keyword_registrations` (as `ln(1+x)`) and age. A missing value counts 0. `rank` is 1 for the best row of its source that day; equal scores go by domain A to Z; a `null` score (the scoring failed) ranks last. `rank_le40`: auctions, the rank among that day's auction rows at $40 or less at log time, else `null`; closeouts, the same as `rank`.

**The score only sets the order.** It never kills, never gates and is never a buy signal; every name that passes the gates is logged as before. Our maximum bid never goes into the public log.

## Prices after the end
No public file has a final price. `closes` has the last price seen on the closing day, a few hours before the end, always `final: false`; a later bid is not in it. Gavriel reads the final price of Buyer's picks.

## When it refuses
An unreadable ledger or kill list, or a file that is missing, cut, empty, changed or over 12 hours old: nothing is written and the run fails.
A file whose build date cannot be read from its first 8 KiB, or is not today's UTC date: nothing is written and the run exits 0 (a later tick tries again). A full file whose build date differs from its first 8 KiB has changed: the run fails. A full file not from today: nothing is written, exit 0.
