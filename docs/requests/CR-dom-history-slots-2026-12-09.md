Status: done

# CR-dom-history-slots-2026-12-09: prefilter site-history slots go to names with max bid >= price and a real split; a partial "no_hits" becomes not_checked

Status: written 9 Dec 2026 by DOM Architect, from Dvir's approval (9 Dec 22:04 IST, his words: "כן תתקן את זה") of fix 2 in the Lessons section of the 9 Dec daily buy search (`/workspace/research/trend-runs/2026-12-09.md`, not in this repo). **Code and tests only**: the history shortlist and the history status in `src/prefilter/`, tests, and the doc rows. **No change to the score, the rank, the split or the bid formula.** No new secret, no new environment variable, no new dependency, no network call in tests. At most 2 review rounds; DOM answers in this file.

**Two parts, built separately:**
- **Part B (partial `no_hits` → `not_checked`): ready to build now.**
- **Part A (slot order): the rule is fixed below, but the build waits for one decision by Gavriel** (see "Open point"). The daily job has no comp, and the sales file and the bid formula are not in this public repo.

## Why

From the 9 Dec lessons: 9 of the 19 plain names shortlisted by hand were a prior owner's brand. 8 of them were outside the prefilter's 40-name history list (`out_of_scope`), because the list goes to the high-score names while most $1 plain names rank lower. The one on the list (proauth) came back `no_hits` on a partial check (Wayback CDX skipped, `wayback_available` only), but a snapshot read shows a branded service site from 2019 to 2022.

Today's code:
- `shortlist()` in `src/prefilter/run.ts` (CR-139): at most `HISTORY_MAX_NAMES` names (40 in the workflow, CR-142) get a new history read. Auctions are picked in turn from the `rank_le40` order and the `rank` order, then closeouts by `rank` to fill. A name with a reusable answer uses no place.
- `src/prefilter/history.ts`: the Wayback availability source returns `status: 'no_hits'`, `partial: true` when it finds a capture but lists no addresses. A CDX answer with 300 captures (`LIMIT`) is also `partial: true`. `history` stays in `open_checks` for any partial answer (`historyOpen` in `run.ts`), but the status text still says `no_hits`.

## Part A: the slot rule (fixed)

Keep the current order `O` = the full output of today's `shortlist(rows, rows.length, skip)` (same tie-breaks: auctions in turn from `rank_le40` and `rank`, `rank_le40` first, then closeouts by `rank`; reused names skipped).

1. **Eligible** = a row where both hold:
   - **max bid >= current price** (`price_cents / 100`), where max bid is the hand rule (3.96% x comp x 0.8 - $25, cap $250; not in the repo). A name with no comp is not eligible.
   - **the split is real**: the shared helper `realSplit(parts, label)` from `src/prefilter/comps-tiers.ts`, built by [CR-dom-comps-split-guard-2026-12-09](CR-dom-comps-split-guard-2026-12-09.md) (v7.9.0, on `main` as `74153c0d`). `parts` = the full score-v1 `split(label)`. It is real when there are 2 or 3 parts that join to the label, and every part is in `SHORT_OK` (30 short words) or is 3+ letters, in `data/score-v1/words-v1.csv` and not in `FRAGMENTS` (17 suffix pieces). **Use that function as it is; do not copy it or add a second list.**
2. **New shortlist** = the eligible names in the order `O`, then the other names in the order `O`, cut to `HISTORY_MAX_NAMES`.
3. **Leftover slots:** if fewer than `HISTORY_MAX_NAMES` names are eligible, the remaining slots go to the non-eligible names in the order `O` (today's top-score order). With no eligibility input at all, the shortlist is exactly today's.
4. Closeouts stay after the auctions inside `O`, as today. On 9 Dec the 40 eligible auctions filled all 40 slots, so the eligible closeout topedits (a prior-owner kill) stayed out. Changing that is not part of this CR.

Nothing else changes: score, rank, `rank_le40`, gates, Web Risk, the history source chain, reuse, the retry of an errored shortlist name, `HISTORY_MAX_NAMES`.

### Open point: how the daily job learns "max bid >= price"

- The prefilter job (`.github/workflows/prefilter.yml`) reads the public GoDaddy files only. It has no comp.
- `docs/contract/comps.md`: the sales CSV is not in this repo, and "No max bid is in this repo: the bid formula stays a hand rule in Gavriel's notes". `run.ts` says our own maximum never enters here, because the log is public. This repo and the `shadow-log` branch are public.
- So Part A can be built as a pure function with an **injected** set of bid-ok domains (tests pass it in), but the daily job cannot fill that set without a new input.
- **Not chosen here:** adding the sales file, the bid constants or a per-name bid-ok flag to the repo or to `shadow-log`. A flag "bid ok" on a public row tells readers whether our max bid is at least the price.
- A public proxy does not replace it: "price <= $38 and real split" gave 142 names on 9 Dec, of which 64 were really eligible, and it missed wellstrategy.
- **Gavriel decides** where the bid-ok set comes from (for example a private input that is not committed). Until then Part A is not built, or is built only as the injected function with no production input, which changes nothing in the daily run.

## Part B: a partial "no_hits" is not_checked (ready)

When a history answer has `status: 'no_hits'` and `partial: true`, write it as:
- `status: 'not_checked'`, `reason: 'partial'`
- keep `partial: true`, `source`, `first_seen`, `last_seen`, `capture_count`, `sample`, `errors` as they are.

This covers `wayback_available` answers (CDX skipped, down, timed out or failed) and CDX answers cut at 300 captures. Apply it in one place, after the source chain answers, so `npm run history-check` gets the same result.

Rules that follow:
- `history` stays in `open_checks` (already true for partial answers).
- `reusable()` never reuses it. Add `&& !h.partial` to its filter, so an older partial CDX `no_hits` row (before this change) is not reused either. The CR-139 comment already says only full CDX answers count.
- `no_snapshots`, `suspect` and `killed` do not change, partial or not. A full CDX `no_hits` (`partial: false`) stays `no_hits`.
- `history_coverage`: the row moves from `checked` to `not_checked` (the `out_of_scope` test on `reason` is unchanged). Update the contract line that says `not_checked` = the 40 minutes were used: it now also holds partial `no_hits` answers (`reason: 'partial'`).

Pinned case, proauth.com, 9 Dec shadow row: `status no_hits`, `partial true`, `source wayback_available`, `errors` = wayback_cdx `SKIPPED_SOURCE_DOWN`, `first_seen 2018-08-05`, `last_seen 2025-04-25`, `history` in `open_checks`. After: `status not_checked`, `reason "partial"`, all other fields the same, `history` still in `open_checks`.

## Pinned tests (mocked only, no network)

Part B:
1. proauth case above: availability answer after CDX skipped → `not_checked` / `partial`.
2. CDX answer with 300 captures and no bad word → `not_checked` / `partial`.
3. Full CDX answer (under 300 captures, no bad word) → still `no_hits`, `partial false`.
4. Partial `no_snapshots`, `suspect`, `killed` → unchanged.
5. `reusable()`: an old partial CDX `no_hits` is not reused; an old full CDX `no_hits` still is.
6. `history_coverage` counts the relabelled rows under `not_checked`; all keys still add up.
7. `npm run history-check` prints the same relabelled line.

Part A (only when the open point is settled; the eligible set is injected in tests):
8. proauth (pro-au-th), agrobid (ag-rob-id), filterd (fi-lte-rd): split not real → not eligible even with max bid >= price.
9. supplyfactory (supply-factory): real split, max bid >= price → eligible.
10. Eligible names come first in the order `O`; with 45 eligible and 40 slots, the 40 are the first 45 eligible in `O`, cut to 40.
11. With 12 eligible and 40 slots, the 12 come first, then 28 non-eligible in the order `O`.
12. With no eligibility input, the shortlist equals today's `shortlist()` on the same rows.
13. Score, rank and `rank_le40` of every row are unchanged.

## Not in scope
- Score, rank, split, `data/score-v1/`, comps tiers, the bid formula, `SHORT_OK` / `FRAGMENTS`.
- The history source chain, retries, throttles, `HISTORY_MAX_NAMES`, the workflow.
- No new secret, environment variable, dependency, route or `.github/` change.
- Closeout order inside the slots.

## Docs in the same PR (Claude's build)
- `docs/contract/prefilter.md`: the new slot order (Part A, when built) and the partial `no_hits` → `not_checked` rule with `reason: 'partial'`.
- `docs/internal/code-map.md`: only if a function is added.
- `docs/contract/CHANGELOG.md` and version: DOM at release.

## Measurement (offline, saved data only, 0 network calls)

Scripts and output: `/workspace/research/history-slots-2026-12-09/` (not in this repo). Shadow rows from the `shadow-log` branch (`367df044`). Comps from the repo helper v7.8.0 with the same sales file as the daily runs (5, 6, 8, 9 Dec outputs match the saved ones exactly). Old 40 = today's `shortlist()` with 40 slots; it matches the saved `history_coverage.shortlist` on all 8 days. New 40 = the Part A rule.

### Slots

| Day | Rows | Slots that day | Max bid >= price | Eligible (bid ok and real split) | 40 slots: names that enter / leave |
|---|---|---|---|---|---|
| 4 Dec | 460 | 40 | 203 | 70 | 31 / 31 |
| 5 Dec | 417 | 40 | 201 | 88 | 32 / 32 |
| 6 Dec | 356 | 40 | 149 | 71 | 32 / 32 |
| 7 Dec | 482 | 40 | 202 | 80 | 31 / 31 |
| 8 Dec | 529 | 40 | 215 | 84 | 34 / 34 |
| 9 Dec | 388 | 40 | 183 | 64 (40 auctions, 24 closeouts) | 31 / 31 |

2 and 3 Dec ran with 10 slots; against a 40-slot old list they would change 32 and 30 names.

### Known prior-owner brand kills inside the 40

| Day | Name | Source | Price | Split | Real split | Old 40 | New 40 |
|---|---|---|---|---|---|---|---|
| 9 Dec | proauth | auction | $22 | pro-au-th | no | yes | no |
| 9 Dec | bookcrown | auction | $1 | book-crown | yes | no | yes |
| 9 Dec | skincrafters | auction | $1 | skin-craft-ers | no | no | no |
| 9 Dec | zentrace | auction | $1 | zen-trace | yes | no | yes |
| 9 Dec | forgeknight | auction | $1 | forge-knight | yes | no | yes |
| 9 Dec | wellstrategy | auction | $1 | well-strategy | yes | no | yes |
| 9 Dec | gojilove | auction | $1 | go-ji-love | no | no | no |
| 9 Dec | yoyoclub | auction | $1 | yo-yo-club | no | no | no |
| 9 Dec | topedits | closeout | $11 | top-edits | yes | no | no |

- **9 Dec: old 1 of 9, new 4 of 9.** The 5 missed under the new rule: 4 have a split that is not real (proauth, skincrafters, gojilove, yoyoclub; the sibling guard makes these NO BID anyway) and topedits is a closeout behind 40 eligible auctions.
- Earlier days, prior-owner kills named in the run notes (5 Dec 2, 6 Dec 3, 8 Dec 16): **old 9 of 21, new 14 of 21**. 8 Dec loses cookingdivine, threadlab and easylabeler, all out of bid range, so we would not bid on them.
- The 18 passers and reserves of 5, 6, 8, 9 Dec listed in the sibling CR: **old 5 in the 40, new 14** (getfestivals, grandmasbook, doorduo and topdrum stay out).
- Being in the 40 does not by itself catch a prior-owner brand: the history check reads page addresses for adult, pharma, gambling and spam words, not page text or titles. On 9 Dec 27 of its 32 `no_hits` were partial. The slot change decides which names a bot then reads by snapshot.

### Partial "no_hits" in past logs

| Day | `no_hits` | partial | of which `wayback_available` | of which CDX cut at 300 | full |
|---|---|---|---|---|---|
| 2 Dec | 8 | 7 | 7 | 0 | 1 |
| 3 Dec | 9 | 8 | 7 | 1 | 1 |
| 4 Dec | 37 | 36 | 33 | 3 | 1 |
| 5 Dec | 38 | 38 | 38 | 0 | 0 |
| 6 Dec | 36 | 36 | 36 | 0 | 0 |
| 7 Dec | 38 | 28 | 18 | 10 | 10 |
| 8 Dec | 36 | 36 | 35 | 1 | 0 |
| 9 Dec | 32 | 27 | 23 | 4 | 5 |
| **2–9 Dec** | **234** | **216 (92%)** | **197** | **19** | **18** |
| 24 Nov–1 Dec (before CR-139, no `source`) | 278 | 55 | – | – | 223 |

So since CR-139, 216 of 234 `no_hits` results were partial checks and would turn `not_checked`.

## DOM answer (9 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`e76bd5fb`). No conflict with the founder rules for Part B. Part A has one: DOM picks the resolution below.

**Part B: built by DOM on `main`, released as v7.10.0.** `settle()` in `src/prefilter/history.ts` runs once after the source chain answers, so the daily run and `npm run history-check` give the same line. A `partial` `no_hits` (availability, Common Crawl, or CDX cut at 300) becomes `status: not_checked`, `reason: partial`, and every other field stays the same. `reusable()` now has `&& !h.partial`. `no_snapshots`, `suspect`, `killed` and a full CDX `no_hits` do not change. Pinned tests 1 to 7 are in `tests/history.test.ts` ("CR-dom-history-slots part B"). Two existing CR-139 tests that expected `no_hits` from availability and Common Crawl now expect `not_checked` / `partial`, which is the change this CR asks for. Contract lines are in `prefilter.md`.

**One gap closed:** in `run.ts` the retry of an errored shortlist name stopped at any `not_checked`. A retry that came back partial would have been thrown away, and the row would have stayed `error`. Now the loop stops only when time is up, and a partial retry answer is kept. This is tested.

**Part A: not built. Conflict: the repo is public (CLAUDE.md: never a name's own maximum bid).** The shortlist is public: `runs/DATE.json` → `history_coverage.shortlist`, plus every row's `source` and `reason` on `shadow-log`. If eligible names come first, the public order shows which names have max bid >= price, wherever that set comes from, even from a private input. The 9 Dec case shows how plainly: 40 eligible names filled all 40 slots, so the shortlist would have been the bid-ok list. An injected function with no production input changes nothing, so DOM does not add that dead code.

**Resolution (DOM's pick):** the bid-ok check stays on Gavriel's side. After the daily comps run, pass the eligible names that are still `not_checked` (now including the partial ones) or `out_of_scope` to `npm run history-check` (25 names per call; run it more than once for more). It uses the same source chain, prints to you only, writes nothing and touches no branch. This gives the same coverage as Part A, without any public trace. If you later want a public-only order (for example by `realSplit` alone, with no price or bid in it), send a new CR with the measurement. Nothing here needs Dvir.

## Part A: private run (9 Dec 2026, Gavriel's choice)

Gavriel chose DOM's resolution: the private 18:00 buy-search run on the box picks its own bid-ok names (max bid >= price and `realSplit` true) and runs the repo's free history CLI on them locally. The public Action and the `shadow-log` branch stay as they are. No repo change is needed: the CLI exists (`scripts/history-check.ts`, `npm run history-check`, CR-139 / CR-142).

### Command (copy-paste)

Names come from a local file outside the repo, one `.com` name per line. `xargs -n 25` splits it into calls of at most 25 names, because the CLI stops with a usage error above 25.

```
cd /workspace/dt && git pull -q
[ -d node_modules ] || npm ci --ignore-scripts --no-audit --no-fund
OUT=/workspace/research/history-private/$(date +%F); mkdir -p "$OUT"
xargs -n 25 npm run -s history-check -- < "$OUT/bid-ok-names.txt" > "$OUT/history.jsonl" 2> "$OUT/history.err"
echo "exit=$?"
```

- Put `bid-ok-names.txt` in a folder outside the repo (here `/workspace/research/history-private/DATE/`). The output files go to the same folder. The CLI itself writes no file and runs no git.
- For a few names, call it directly: `npm run -s history-check -- proauth.com supplyfactory.com`.
- `-s` keeps npm's own "> ..." banner out of stdout, so every stdout line is JSON.

### Input
- Command-line arguments only: 1 to 25 names per call. No file option and no stdin: a piped list is ignored, and the call ends with the usage error.
- Each name must be a second-level `.com` (`proauth.com`). It is lower-cased and a trailing dot is dropped. A name without a dot, a non-.com ending, or a sub-domain stops the whole call before any network (exit 1, stack trace on stderr). Check the list before the run.

### Output
One JSON line per name on stdout, in input order, with `domain` plus the `History` fields: `status`, `pages`, `partial`, `first_snapshot`, `evidence`, `reason`, `source`, `first_seen`, `last_seen`, `capture_count`, `sample`, `errors`.
- `status`: `no_hits` (full CDX read, no bad address; not "clean"), `no_snapshots`, `suspect`, `killed`, `error` (`reason: ALL_SOURCES_FAILED`), `not_checked`.
- Since Part B (v7.10.0, `37ed834f`): a partial `no_hits` is `status: not_checked`, `reason: "partial"`, `partial: true`. Other `not_checked` reasons: `the time for this run is used`.
- `source`: `wayback_cdx`, `wayback_available`, `commoncrawl`, `unavailable`. `errors`: one entry per failed source (`source, code, http_status, detail, attempts`).
- The CLI does not read earlier days, so there is no `reused_from` and no reuse: every name is a new read.

### Limits and time
- At most 25 names per call (hard limit).
- Archive requests are spaced 4 s apart for archive.org (`GAP_MS`), 1 s for Common Crawl. One request: 15 s timeout, up to 4 tries with 4, 8, 16 s backoff. A source that fails on 3 names in a row is skipped for the rest of that call (`SKIPPED_SOURCE_DOWN`).
- Time budget: 40 minutes per call. After it, the remaining names print `not_checked`, `reason: "the time for this run is used"`.
- Measured on the box, 9 Dec evening: Wayback CDX failed from the box (503, timeout, ECONNRESET, 4 tries each), so every name fell back to `wayback_available` and came back partial. 2 names took 175 s, 1 name 59 s, 3 names 238 s: about 60 to 90 s per name. At that rate a full batch of 25 takes about 25 to 37 minutes, close to the 40-minute budget. **Use batches of 20 or fewer** (`xargs -n 20`) while CDX is down from the box. When CDX answers, a name is one request plus the 4 s gap.
- No cache. To avoid repeat reads, keep earlier `history.jsonl` files in the private folder and skip names that already have a full CDX answer there.

### Exit codes
- `0`: the call ran and printed one line per name, even when some names are `error` or `not_checked`. Read `status` per line.
- `1`: usage error (0 or more than 25 names), an invalid name, or a crash. Nothing usable on stdout; the message is on stderr.
- With `xargs`, a failed batch makes `xargs` exit 123. Check that the line count in `history.jsonl` equals the name count.

### Test (9 Dec 2026)
- Offline: `historyCheck` replayed on the saved 9 Dec CDX files. proauth.com and supplyfactory.com: full CDX `no_hits`, `partial: false`, `source: wayback_cdx` (proauth 11 captures, supplyfactory 24).
- Usage: no names, 26 names, stdin only, `--file`, `notadomain`, `example.net`: all exit 1 before any network.
- Live, free Wayback, from a clean `main` (`37ed834f`) checkout: the `xargs -n 25` command on proauth.com, supplyfactory.com, bookcrown.com, exit 0, 238 s. supplyfactory.com: `not_checked`, `reason: partial`, `source: wayback_available` (CDX `TIMEOUT`). proauth.com and bookcrown.com: `no_snapshots`, `partial: true`, `source: wayback_available` (CDX `NETWORK`). Two earlier live runs on proauth and supplyfactory gave the same partial fallback. Note: these runs made more archive requests than 5 in total, because each name used 4 CDX tries before falling back.

No issue is needed for Part A.

## DOM answer to Part A private run (9 Dec 2026)

DOM checked the note against `main` (`17f3940b`). There's no conflict with the founder rules, and there's nothing to build. The bid-ok pick and every output file stay on the box, outside the repo. The facts match the code: at most 25 names (`historyCheck`), `GAP_MS` 4 s, `CRAWL_GAP_MS` 1 s, 15 s timeout, 4 tries with 4/8/16 s backoff, a source skipped after 3 failures in a row, `BUDGET_MS` 40 minutes per call, a bad name stops the call at `normalizeDomain` before any network, and one line per name even when the chain throws (CR-142). Batches of 20 while CDX fails from the box: accepted.

Two small corrections:
1. **Backoff can be longer.** A `Retry-After` header longer than the backoff is honoured, up to 60 s per wait. A name can then take more than 90 s, so keep the line-count check.
2. **Keep bid-ok names out of public files.** This file is public. The test names above (proauth.com, supplyfactory.com, bookcrown.com) are fine as long as nothing here says that they passed the bid check. From now on, keep `bid-ok-names.txt`, its results and any "this name is bid-ok" note in the private folder only. Don't name them in `docs/requests/`.

Nothing needs Dvir.

**DOM addendum (9 Dec 2026):** point 2 also applies to the measurement above. The table "Known prior-owner brand kills" had a per-name "Max bid >= price" column (proauth and bookcrown among them), and one line gave three names' prices above their max bid. DOM removed both in this commit. Day-level counts stay. Git history keeps the old text; these are past days, so DOM does not rewrite history.
