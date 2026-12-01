# CR-139: history check on passers only, CDX backoff and fallbacks

**Status:** filed 1 Dec 2026 ~19:00 IST by DOM Architect, from Gavriel's evening buy search (1 Dec) and his process ask 2 ("site history failed across the board"). Build on `main` (CLAUDE.md), one PR from a new `claude/` branch. No scoring change, no workflow change, no Render route, no change to the other checks (Web Risk, gates). Undo = revert. At most 2 review rounds; answer in this file.

## What happened (1 Dec, run 46691610704, GitHub Actions `ubuntu-latest`)
`shadow/2026-12-01.jsonl` (387 rows; box copy `/workspace/research/trend-runs/2026-12-01c/shadow.jsonl`), `checks.history`:

| status | reason | rows |
|---|---|---|
| `not_checked` | `the archive stopped answering` | 375 |
| `error` | `TIMEOUT` | 7 |
| `error` | `HTTP_ERROR` | 2 |
| `no_hits` | | 3 |

384 of 387 rows keep `history` in `open_checks`, so every card said "history open".

The 12 names that were asked, in the order asked (auctions by `ends_at`, `run.ts:112`): lyvitabrooks HTTP_ERROR, populartoto TIMEOUT, colburnhill ok, icleanhomes ok, jamesoninnga TIMEOUT, carpelshop TIMEOUT, hargaan ok, then zimnee, dappytkeys (HTTP_ERROR), selenya, affiliateswap, tampajunkcar: **5 failures in a row**.

## Root cause
1. **No retry and no backoff.** `createHistory` makes one CDX call per name with a 15 s timeout and turns any failure into `error` (`src/prefilter/history.ts:72-84`). The archive's normal slow answers (8 s from the box today) and its 429/5xx are never retried.
2. **The circuit breaker ends the night after 5 failures in a row** (`MAX_FAILURES_IN_A_ROW = 5`, `history.ts:24`, checked at `history.ts:69`). On 1 Dec it tripped after the 12th call; the other 375 names became `not_checked`.
3. **The retry pass cannot run once the breaker is open.** `run.ts:135-138` asks the errored names again, gets `not_checked` back from the same tripped breaker, and `break`s. So the 9 errors stayed errors.
4. **The HTTP status is thrown away.** `blank('error', e.code)` (`history.ts:83`) keeps only `HTTP_ERROR`, not `SourceError.httpStatus`, so we cannot tell a 429 (rate limit) from a 503. TLS resets are folded into `NETWORK` by `readText` (`src/sources/client.ts:44-46`).
5. **The wrong names are asked.** History runs on every row in `ends_at` order (`run.ts:112-116`), before scoring. The 3 names that got an answer were ranks 123, 25 and 165; none of the evening's top 25 or its 3 passers. One source (Wayback CDX) only, from GitHub's shared runner IPs, which archive.org rate-limits.

Not the cause: the workflow schedule, the 80-minute job limit, or the box. The check runs on the GitHub runner, not the box. (Gavriel's separate box `curl` failures were a different path; from the box at ~18:50 IST, CDX answered in 8.4 s, availability in 2.2 s, and the Common Crawl index gave one TLS `unexpected eof` and one nginx 504, then a 404 "No Captures found". All of these are fixture shapes below.)

## How the result is used
The evening search reads `shadow/DATE.jsonl` and `runs/DATE.json` from branch `shadow-log` by raw URL (`docs/contract/prefilter.md`). It uses `rank`, `rank_le40`, `top25`, `top25_le40`, `checks.history` and `open_checks` (a card says "history: OPEN" while `open_checks` has `history`). `reusable()` (`history.ts:31-43`) reads the last 30 days of shadow files back. All of that must keep working, including on older rows that lack the new fields.

## Ask
Files: `src/prefilter/history.ts`, `src/prefilter/run.ts`, `scripts/prefilter.ts`, `src/sources/client.ts` (additive only), new `scripts/history-check.ts` + one `package.json` script line, `docs/contract/prefilter.md`, `tests/prefilter.test.ts`, new `tests/history.test.ts`, new `tests/fixtures/history/*`. Nothing else.

### 1. History on the shortlist only
- New order in `runPrefilter`: gates → Web Risk (unchanged) → rank all surviving rows with the **existing** `rank()` / `score` (no change to either) → pick the shortlist → history on the shortlist → drop history-`killed` rows → `rank()` again on what is left (as today, a killed name is never ranked) → `history_coverage`, `top25`.
- **Shortlist:** at most `HISTORY_MAX_NAMES` names (env, default **10**, integer 0-100; a bad value fails the run before any network with a clear message). Auctions only, picked alternately from the `rank_le40` order and the `rank` order (next unpicked name from each, `rank_le40` first, ties as `rank()` already orders them), skipping duplicates and `null` ranks. Closeouts only when fewer auctions than the cap exist, by `rank`.
- A name with a usable answer in the last 30 days (`reusable()`, as today) still gets it, on or off the shortlist, with no network call, and does not use a shortlist place (the next name moves up).
- Every other row: `checks.history = { status: 'not_checked', reason: 'out_of_scope', ... }` and `history` stays in `open_checks`. **It is not an error** and is never retried.
- `history_coverage` gains `out_of_scope`; the existing keys keep their meaning for in-scope names (`checked`, `reused`, `not_checked` = in scope but the time budget ran out, `error`). They still add up to the names that reached the history step. Add `shortlist: string[]` (the picked domains, in order) and `max_names` to `history_coverage`.
- The end-of-run retry pass (`run.ts:134-149`) stays, for shortlist errors only, and must not be blocked by a tripped breaker (see 2).

### 2. Source chain per name
Each source is a small function taking `fetchFn`, `now`, `sleep`, so tests inject everything.
1. **Wayback CDX:** `https://web.archive.org/cdx/search/cdx?url=<domain>&matchType=domain&output=json&fl=timestamp,statuscode,mimetype,original&collapse=digest&limit=300`. JSON array, first row the header; `[]` or an empty body = no captures. Kill scan (`BAD`, `KILL_AT`, unchanged rules) on rows with `statuscode` 200 and `mimetype` text/html, as today's filter did.
2. **Wayback availability**, only if CDX failed: `https://archive.org/wayback/available?url=<domain>&timestamp=19960101` (closest to the oldest capture → `first_seen`) and, if that answered, one more without `timestamp` (latest → `last_seen`). `"archived_snapshots": {}` = no snapshots. It lists no addresses, so no kill scan.
3. **Common Crawl index**, only if both failed: read `https://index.commoncrawl.org/collinfo.json` once per run (cache it), then the newest 3 collections: `<cdx-api>?url=<domain>&matchType=domain&output=json&fl=timestamp,url,status,mime&limit=300` (one JSON object per line). HTTP 404 with body `{"message": "No Captures found ..."}` is an **answer** (no captures), not an error. Kill scan on its `url`s with `status` 200 and `mime` text/html.
- **Throttle:** one shared gate for all `archive.org` hosts (CDX and availability): at least `GAP_MS = 4000` between request **starts**, including retries. Common Crawl has its own gate, 1000 ms.
- **Retries:** per request up to 3 retries (4 tries) on `TIMEOUT`, `NETWORK` (TLS reset/EOF included), HTTP 429 and 5xx; backoff 4 s, 8 s, 16 s, or `Retry-After` (seconds) if larger, capped at 60 s. 4xx other than 429 (except Common Crawl's 404 above) and `BAD_RESPONSE` are not retried: go to the next source. Timeout per request stays 15 s.
- **Breaker per source, not per run:** after CDX fails all its tries on 3 names in a row, skip CDX for the rest of the run (record `{ source: 'wayback_cdx', code: 'SKIPPED_SOURCE_DOWN' }`) and go straight to the next source. Same for each source. The run never gives up on the remaining shortlist because one source is down. The 40-minute budget stays; when it is used, the rest of the shortlist is `not_checked` with reason `the time for this run is used`.
- `src/sources/client.ts`: add an optional `detail: string | null` to `SourceError` holding the underlying error's `cause.code` or name (e.g. `ECONNRESET`, `ERR_SSL_...`), set in `readText`'s catch. Nothing else changes there; other callers are unaffected.

### 3. Output (adding fields only)
`History` keeps every existing field and status value, with the same meanings. Add:
- `source: 'wayback_cdx' | 'wayback_available' | 'commoncrawl' | 'reused' | 'unavailable' | null` (`null` when not asked: out of scope or time used).
- `first_seen`, `last_seen`: `YYYY-MM-DD` or `null`. `first_snapshot` stays, equal to `first_seen` when the CDX read was not `partial` (today's rule).
- `capture_count`: number of capture rows read, or `null` (availability gives none). With `partial: true` it is a lower bound.
- `sample` (optional, cheap only): up to 5 `{ date, status, url }` from rows already read. No page fetches, no titles.
- `errors`: `{ source, code, http_status: number | null, detail: string | null, attempts: number }[]`, one per source that failed (empty when the first source answered).
- Status rules: CDX answer → as today (`no_hits` / `no_snapshots` / `suspect` / `killed`, `partial` at 300). **Availability or Common Crawl answer → `partial: true`** (they do not cover the full address list), so `history` stays in `open_checks`; Common Crawl can still give `suspect`/`killed` from its URLs. **All sources failed → `status: 'error'`, `reason: 'ALL_SOURCES_FAILED'`, `source: 'unavailable'`**, `history` in `open_checks`. Never `no_hits`, never removed from `open_checks`.
- `reusable()` reuses only `source` `wayback_cdx` (or rows from before this CR, which have no `source`) with a usable status; never `unavailable`, `out_of_scope` or a partial fallback answer.

### 4. Passers after the fact: `npm run history-check -- a.com b.com`
`scripts/history-check.ts`: runs the same chain (same throttle, retries, breakers) on the names given, no shortlist cap beyond 25 names, prints one JSON line per name in the `History` shape above plus `domain`. Writes no file and touches no branch. It is for the evening routine to check its actual passers (on 1 Dec they were rank_le40 14 and 23 and rank 17, outside a 10-name shortlist).

### 5. Docs
`docs/contract/prefilter.md` item 6 and the `runs/DATE.json` row: the shortlist rule, `HISTORY_MAX_NAMES`, the source chain, throttle/retries, the new fields, `out_of_scope`, and that `error`/`unavailable` and fallback answers keep `history` open.

## Tests (the contract; offline, recorded fixtures and mocks, no real network: a `fetchFn` that throws on any URL not in the test's table)
Fixtures in `tests/fixtures/history/` (shapes recorded from the box on 1 Dec): CDX JSON with header + rows (e.g. `[["timestamp","statuscode","mimetype","original"],["20100628052851","200","text/html","http://shortleaf.com:80/"],...]`), CDX `[]`, availability with `closest` (`{"url":"shortleaf.com","archived_snapshots":{"closest":{"status":"200","available":true,"url":"http://web.archive.org/web/20100628052851/http://shortleaf.com:80/","timestamp":"20100628052851"}},"timestamp":"19960101"}`), availability `{"archived_snapshots":{}}`, `collinfo.json` (3+ collections), Common Crawl NDJSON lines, Common Crawl 404 `{"message": "No Captures found for: x.com"}`, nginx 504 HTML, a 429 with `Retry-After: 10`, a TLS error (`TypeError('fetch failed', { cause: { code: 'ECONNRESET' } })`).

1. **Shortlist cap:** 40 auction rows + 5 closeouts, `HISTORY_MAX_NAMES=10` → exactly 10 names asked (count fetch calls per domain), they are the alternating `rank_le40`/`rank` picks, in that order, equal to `history_coverage.shortlist`; `HISTORY_MAX_NAMES=0` → no network at all; a bad value (`-1`, `abc`, `101`) fails before any network.
2. **Out of scope is not an error:** the other 35 rows have `status: 'not_checked'`, `reason: 'out_of_scope'`, `source: null`, `history` in `open_checks`; `history_coverage.out_of_scope = 35`, `error = 0`, and all keys add up. A reused name (30-day log) gets its old answer, makes no call, and the shortlist still holds 10 fresh names.
3. **CDX 429 then success:** 429 (`Retry-After: 10`), then 503, then 200 → one answer from `wayback_cdx`, 3 calls, waits ≥ 10 s and ≥ 8 s before the retries (mock clock), `errors: []`.
4. **Fallback order:** CDX fails 4 times (timeout, TLS, 429, 5xx mixed) → availability answers → `source: 'wayback_available'`, `partial: true`, `first_seen`/`last_seen` from the two calls, `errors` has one `wayback_cdx` entry with `attempts: 4`; with availability also failing → Common Crawl answers → `source: 'commoncrawl'`; Common Crawl 404 "No Captures" → `no_snapshots`, `partial: true`, not an error; two bad-word URLs from Common Crawl → `killed`.
5. **All fail → OPEN, never CLEAN:** every source fails → `status: 'error'`, `reason: 'ALL_SOURCES_FAILED'`, `source: 'unavailable'`, three `errors` entries (with `http_status`, `detail` e.g. `ECONNRESET`), `history` in the row's `open_checks`; `reusable()` does not reuse it.
6. **Throttle (mock clock):** across a 10-name run with retries and fallbacks, no two `archive.org` request starts are under 4000 ms apart, no two Common Crawl starts under 1000 ms apart; the clock never goes past the 40-minute budget plus one request.
7. **Breaker per source:** CDX always times out → after 3 names CDX is skipped (`SKIPPED_SOURCE_DOWN`) and names 4-10 are still answered by availability; no name is `not_checked` because of a failure streak.
8. **Backward compatible:** a pre-CR shadow row (no `source`/`errors`/... fields) still parses in `reusable()` and is reused; a new row has every old `History` key with the old types; `runs/DATE.json` keeps every old key (`history_coverage.checked/reused/not_checked/error`, `top25`, `top25_le40`, `score_version`). Scores and ranks of a fixture day are identical to `main` (same input rows, history mocked to `no_hits`).
9. **`history-check` script:** two names with mocked fetch → two JSON lines in the shape above; no file written.
10. Existing tests stay green, except the ones this CR replaces on purpose: "reads slowly, stops after 5 failures or 40 minutes" (`tests/prefilter.test.ts:167-180`, the run-wide breaker is gone) and "500 names … at least 450 get an answer" (`:186-201`, now out of scope). Replace them with the tests above; say so in the PR.

`npx vitest run` and `npx tsc --noEmit` must pass; paste the full output.

## After merge (manual, not Claude)
- DOM: read the PR against this file; check no scoring file and no workflow file changed.
- Gavriel: next evening run, read `runs/DATE.json` `history_coverage` (expect `shortlist` of 10 and `out_of_scope` ≈ the rest, `error` small) and run `npm run history-check -- <passers>` on the box for the real passers before a card.
- Open question for Dvir/Gavriel: default 10 would not have covered 1 Dec's passers (rank_le40 14 and 23, rank 17). Raising `HISTORY_MAX_NAMES` to ~30-50 costs ~4 s per name when the archive is healthy, inside the 40-minute budget; that is a one-line env change in the workflow, not part of this CR.

## DOM answer (1 Dec 2026): built in 7.6.0, on `main`

**Conflict:** the CR asks for a PR from a new `claude/` branch. CLAUDE.md says work on `main`, no branches, and it overrides the CR. As with CR-136, the change touches only the job (no route, no Render behaviour), and one revert undoes it. The Architect can still review the commit; fixes come as follow-up commits.

**Built as asked**, in the files listed (plus `tsconfig.json` for the new script, the code map and the release files, which CLAUDE.md requires). No scoring file and no workflow file changed. Notes where DOM had to choose:
1. **Reuse** stays inside `createHistory` (its `reuse` map is now visible to the run as `history.reuse`), so a reused name uses no shortlist place. A reused answer gets `source: 'reused'`; `reusable()` accepts `wayback_cdx`, `reused` and pre-CR rows (no `source`) only.
2. **CDX rows** are deduplicated by address before the kill scan (`collapse=digest` can repeat an address), so "two different addresses" still means two. `pages` = distinct 200 text/html addresses; captures with no 200 html page give `no_hits` with `pages: 0`.
3. **Common Crawl:** a failure on any of the 3 collections fails the source for that name (no half answer). `collinfo.json` is cached once it answers.
4. **Availability:** when the first call answers and the second fails, the answer stands with `last_seen: null`.
5. **The budget** is checked before every try, waits included, so the clock ends at most one request past 40 minutes. A name cut off mid-retry is `not_checked` (`the time for this run is used`).
6. **Tests replaced on purpose:** "reads slowly, stops after 5 failures or 40 minutes", "500 names … at least 450 get an answer", and also "auctions ending sooner are read first" (CR item 1 changes the order to rank; it is now "the shortlist is read in rank order"). Two tests changed only their input: the `readHistory` cases now give CDX JSON (the CR changes the request to `output=json`), with the same expectations; the coverage `toEqual` gains the new keys.

`npx vitest run`: 18 files, 276 tests passed. `npx tsc --noEmit`, `npm run build`, `npm run check-state`: clean.

**The open question (default 10):** DOM's call: keep 10 for the first night, so the run is quick and the new numbers are easy to read. Once one `runs/DATE.json` shows the archive's real time per name, DOM raises `HISTORY_MAX_NAMES` in the workflow (about 30) in a follow-up commit; please send the time per name from your check here. Until then, run `npm run history-check -- <passers>` on the box before a card.
