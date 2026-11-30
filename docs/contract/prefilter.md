# The daily pre-filter and the shadow log (CR-117)

A GitHub Actions job (`.github/workflows/prefilter.yml`). It tries every hour from 05:25 to 15:25 UTC, and by hand. It does the day's work on the first run whose three GoDaddy files all have today's UTC `lastBuildDate` (read from the first 8 KiB of each file, never by downloading it); otherwise it exits 0 and writes nothing. GitHub can start a tick late or skip one, so wait for `runs/DATE.json`. It reads GoDaddy's public inventory files, drops what fails fixed rules, and logs the rest. It judges nothing and buys nothing. It is not a route: the files are too big for the Render server.

## Where the log is
Branch `shadow-log` of this repo, one file a day (UTC date), read by raw URL, so it does not depend on Render:
`https://raw.githubusercontent.com/DvirBaumel8/domain-trading/shadow-log/runs/YYYY-MM-DD.json`

| File | Inside |
|---|---|
| `runs/DATE.json` | The day's counts: read, dropped by reason, killed with the evidence, logged, totals, `history_coverage` (`checked`, `reused`, `not_checked`, `error`: names that reached the history check, they add up), `score_version`, and per source in `files`: `top25` (`domain, score, rank, price_cents`), plus `top25_le40` for auctions. Written last: **no file = no complete run that day, never "no names"** |
| `shadow/DATE.jsonl` | One line a name: `domain, source, auction_id, logged_at, file_built_at, ends_at, price_cents, bids, age, exact_match_tlds, developed_tlds, valuation, keyword_registrations, budget, checks, open_checks, score, rank, rank_le40, score_version` |
| `closes/DATE.jsonl` | The day after: `domain, source, logged_at, last_price_cents, last_bids, seen_at, final, reason` |

**The log is public.** Never put our maximum, planned price or Buyer's view in it. Gavriel keeps those.

## The gates, in order
1. `.com`, letters only, at most 13 letters.
2. Auctions (`auctions_ending_tomorrow`): at least 16 hours left and **at least one bid**. Each auction is seen once, the day before it ends.
   Closeouts (`closeout_listings`): $5 to $11, the same name live on at least 3 other endings (`developedTlds`), at least 5 years old. They usually end the same evening.
3. Not adult by GoDaddy's mark, not a name of ours, not in `docs/requests/kills.txt` (bots add lines there), not logged in the last 14 days.
4. Not over a cap on the price alone. The files have no renewal price, so a logged name is always `budget: unknown`: ask `/budget` for a finalist.
5. Web Risk: `flagged` is killed. `missing_key` and `error` stay open, never clean.
6. Wayback addresses (not page text): two different ones with an adult, pharma, gambling or spam word kill, one is `suspect`. `no_hits` is not "clean". `partial` = more than 300 pages. The archive is slow (one request per 4 s, 15 s timeout): auctions are read by `ends_at`, soonest first, then closeouts. A name with a usable answer (not `error`, not `not_checked`) in the last 30 days of `shadow/*.jsonl` is not asked again: `checks.history.reused_from` is the date of that file. A name that errored is tried once more at the end if time remains. After 40 minutes, or 5 failures in a row, the rest is `not_checked`.

`open_checks` lists what a bot still has to do; it always has `budget`, `trademark` (USPTO has no word search by API) and `spamhaus` (its free lists are for non-commercial use only, so it is not called). The previous owner's brand is Buyer's check.

## The score (CR-137)
`score` (0 to 1) is a fixed model, `score-v1`, from the frozen files in `data/score-v1/`: the label split into 1 to 3 words of a word table, word frequency, past .com sale counts per word, and for auctions also the price, bids, `valuation`, `exact_match_tlds`, `keyword_registrations` (as `ln(1+x)`) and age. A missing value counts 0. `rank` is 1 for the best row of its source that day; equal scores go by domain A to Z; a `null` score (the scoring failed) ranks last. `rank_le40`: auctions, the rank among that day's auction rows at $40 or less at log time, else `null`; closeouts, the same as `rank`.

**The score only sets the order.** It never kills, never gates and is never a buy signal; every name that passes the gates is logged as before. Our maximum bid never goes into the public log.

## Prices after the end
No public file has a final price. `closes` has the last price seen on the closing day, a few hours before the end, always `final: false`; a later bid is not in it. Gavriel reads the final price of Buyer's picks.

## When it refuses
An unreadable ledger or kill list, or a file that is missing, cut, empty, changed or over 12 hours old: nothing is written and the run fails.
A file whose build date cannot be read from its first 8 KiB, or is not today's UTC date: nothing is written and the run exits 0 (a later tick tries again). A full file whose build date differs from its first 8 KiB has changed: the run fails. A full file not from today: nothing is written, exit 0.
