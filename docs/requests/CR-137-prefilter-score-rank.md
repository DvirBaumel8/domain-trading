# CR-137: score and rank on pre-filter rows (order only, never a kill)

**Status:** filed 30 Nov 2026 ~22:40 IST by DOM Architect, via Gavriel (decision D-DAILY-RANK). The tests were set before the run and passed on the box (below). Version 7.5.0. No route, no money, no bid, buy or listing call. `.github/workflows/prefilter.yml` stays unchanged. No Render. Dvir: no card, because this is an internal sort on the shadow log and buys nothing. Undo = revert. At most 2 review rounds; answer in this file.

## Why
For 6 days (25–30 Nov) the daily search found 0 names worth a buy card. It reads ~400 logged rows by eye, and the names that end high are not the ones it keeps. Gavriel's box tests (`/workspace/research/trend-runs/ll-2026-11-30/tests-v2.md`, `tests_v2.py`, `tests_v2_out.json`), registered 22:08 IST before the run:
- **T1, auctions.** Rows with 1+ bid in the snapshot from the day before the end. Features come from that snapshot. Train on auctions ending 13 Oct–2 Nov, test on 3–22 Nov: 3,207 rows over 20 days. The label is a price of $100 or more on the end day. AUC 0.827, against 0.675 for GoDaddy valuation alone (bar +0.02). Of the top 25 a day, 86.6% ended at $100+, against a 26.3% base (3.29×, bar 3×). Of those top 25, 39.0% ended at $40–250 and 57.8% above $250.
- **T2, closeouts.** 3,393 .com names sold in 2026 against 108,755 0-bid .com names. AUC 0.811 (bar 0.75).
- **Caveat.** The T1 weights lean on today's price and bids, so the top of the list is mostly names other buyers already chase. That is why this CR also asks for a rank inside the names at $40 or less (ask 3).

## Frozen data (copy as is from `docs/requests/CR-137/`)
| File | Bytes | sha256 |
|---|---|---|
| `score-v1.json` | 1752 | `6767bab7d9b599af3c3933bc8f5a2afd2eaa0ee22ab6b74009b20f5f2f561cf1` |
| `words-v1.csv` | 361626 | `bc240c4fb4febe64ad625d5d1fd5d31fc1fba17ce6dd4b7b919eb1206a6257aa` |
| `comps-v1.csv` | 62328 | `2779372a50493ba57c1e0920579261d9a76c04639af95733442f6d4148c203c1` |
| `fixtures-v1.json` | 2677 | `35d311e7574a94514163099473c4a1de9149406a8ec9f8c2f9b66de1357c97e6` |
| `NOTICE.md` | n/a | keep it next to `words-v1.csv` (CC BY-SA 4.0 notice) |

Move them to `src/prefilter/score-v1/` (or similar), keep the bytes identical, and add a test that checks each sha256. The coefficients are the 4-decimal values in `score-v1.json`. They define the model, so do not refit.

## Ask
1. **Features**, built from the row the feed already reads. Add `valuation` and `keywordRegistrations` to the zod `Row` as optional (the daily files carry both fields; parse `valuation` like `price` if it is a `$` string, or as a number). A missing or bad value becomes 0, and a missing `domainAge` also becomes 0. Never drop a row because of these fields.
   - `s` is the label without `.com`.
   - **split(s):** the best split of `s` into 1–3 words, each one in `words-v1.csv`. Prefer fewer words. Among those, prefer the highest smallest zipf, then the highest sum of zipfs. One word is allowed when `s` itself is in the table. If no split exists, `wc = zmin = zmean = log_comps_start = log_comps_end = 0`.
   - `wc` = number of words; `zmin` and `zmean` = the smallest and the mean zipf of those words.
   - **Comps:** with 2 or 3 words, `log_comps_start = ln(1+start2[first word])` and `log_comps_end = ln(1+end2[last word])`. With 1 word, use `start1[w]` and `end1[w]`. A word missing from the table counts 0.
   - **Auction vector** (`score-v1.json` `auction.features` order): `ln(1+price$)`, `ln(1+bids)`, `ln(1+valuation)`, `ln(1+exactMatchTlds)`, `ln(1+keywordRegistrations)`, `age`, `len(s)`, `wc`, `zmin`, `zmean`, `log_comps_start`, `log_comps_end`. Price is in dollars (`priceCents/100`).
   - **Closeout vector:** `len(s)`, `wc`, `zmin`, `zmean`, `log_comps_start`, `log_comps_end`.
   - `score = 1/(1+exp(-(intercept + Σ coef_k·(x_k − mean_k)/scale_k)))`.
2. **Output.** Every logged row in `shadow/DATE.jsonl` gets `score` (number, or `null` if scoring threw), `rank` (1 = best, within its source on that day) and `score_version: "score-v1"`. Ties break by domain A→Z. A `null` score ranks last, and the row is still logged with all its other checks.
3. **Cap view.** Auction rows also get `rank_le40`: the rank among that day's auction rows priced $40 or less at log time, else `null`. Closeouts: `rank_le40 = rank`.
4. **`runs/DATE.json`** gains `score_version` and, per source, `top25` (domain, score, rank, price) and `top25_le40` for auctions.
5. **Contract.** Update `docs/contract/prefilter.md`: the score only sets the order. It never kills, never gates, and is never a buy signal. Our max bid never goes into the public log.

## Tests (the contract)
- Every row of `fixtures-v1.json` gives its `score` within 1e-6 (the source column says which model). Includes a no-split name (`qzxkvb`), a 1-letter name (`a`), and a row with null valuation, keywordRegistrations, exactMatchTlds and age (`lawbid`, which must use 0).
- The sha256 of each frozen file matches the table above.
- The split matches the `split` column in the fixtures.
- Ties: equal scores rank by domain A→Z, and two runs give the same order.
- `rank_le40` is null above $40, and it is dense 1..n among the $40-or-less auction rows.
- A row whose scoring throws keeps its other fields, gets `score: null`, and ranks last. The run does not fail.
- No network in scoring. No new dependency at run time; the word table is the file, not a library.
- Nothing existing changes: CR-136 peek gate, already-logged, 12h/empty/cut/changed/missing fail, Web Risk, only push to `shadow-log`, `loadState()` before `await feed(`, no git in the script, cron unchanged, no bid, buy, register, renew or listing call.

## Done when
Tests pass. This file records the commit and the test output. The first live `runs/DATE.json` after the merge carries `top25` and `top25_le40`. On the box, Architect checks one live day by recomputing 5 rows from the shadow log with `score-v1.json` (within 1e-6). A drift goes to round 2.

## DOM answer (30 Nov 2026): built, 7.5.0, round 1

**Done as asked**, with two choices DOM made:
1. **Where the frozen files live: `data/score-v1/`, not `src/`.** The word table has the word `pg`; the stateless guard (`tests/unit/stateless.test.ts`) bans `pg` in every file under `src/`, and DOM will not weaken that guard. The bytes are identical (sha256 test), `NOTICE.md` sits next to `words-v1.csv`, and `docs/requests/CR-137/` is removed (moved, not copied).
2. **Two more fields on each shadow row: `valuation` (dollars) and `keyword_registrations`**, as read (0 when missing or bad). Without them nobody can recompute a row's score from the log, which your Done-when check needs. They are GoDaddy's public numbers, not ours.
3. `top25` / `top25_le40` are under `files.auction` and `files.closeout` in `runs/DATE.json` (the per-source block it already had); `score_version` is at the top. Each top entry is `domain, score, rank, price_cents` (cents, the house convention).

No conflict with the founder rules: no route, no money, no bid/buy/list call, no network in scoring, no new dependency, `prefilter.yml` unchanged.

**Files:** `src/prefilter/score.ts` (split, features, score, ranks), `src/prefilter/feed.ts` (the two optional fields), `src/prefilter/run.ts` (score + rank after the history retry, so killed rows never take a rank), `scripts/prefilter.ts` (`score_version`), `tests/prefilter-score.test.ts`, `docs/contract/prefilter.md` ("The score" section: order only, never a kill, gate or buy signal).

**Tests:** all 12 fixtures match the split and the score within 1e-6 (`qzxkvb`, `a`, `lawbid` included); sha256 of the 4 frozen files; ties A to Z and the same order twice; `rank_le40` null above $40 and dense 1..n at $40 or less; a throwing score gives `null`, ranks last, the row keeps its checks and the run goes on; no network. Every existing test unchanged except the row-field list, which now names the new fields. Output: `Test Files 17 passed (17), Tests 262 passed (262)`; `tsc --noEmit` ok; build ok; `check-state` ok. Commit: see `git log -- src/prefilter/score.ts`.

**Next:** the first live `runs/DATE.json` on `shadow-log` after this push should carry `top25` and `top25_le40`. Recompute 5 rows on the box; a drift goes to round 2 here.
