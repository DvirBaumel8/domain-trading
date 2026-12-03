# CR-143: tiered comps for the max-bid helper (exact position, then same word anywhere; nothing wider)

**Status:** filed 3 Dec 2026 by DOM Architect, via Gavriel (GCOS-63; Dvir approved the work 3 Dec 17:07 IST). Version bump: minor. No route, no money, no bid, no buy, no listing, no Render change. The helper reads a sales CSV that is **not** in this repo and prints a comp, never a bid (the repo is public: no max bid in it). At most 2 review rounds; answer in this file.

## Why
Max bid = P(sale) 3.0-4.7% x comp x 0.8 - ~$25 (2-year hold). On the 3 Dec run the bid came out at $25-$150 because the comps behind it were thin: 1 or 2 sales per word, taken from the hand script `/workspace/research/trend-runs/2026-12-01/comps.py` (start-of-name and end-of-name sales, .com, letters only, sold from 1 Oct 2023). Gavriel asked to widen comps **without lowering precision**.

## What was tested (offline, not app code)
Data: `/workspace/domain-trading/data/sales/sales-graded.r2-wc.csv` (15,960 rows; 11,682 are .com, letters only, sold 1 Oct 2023 or later; **9,445 have 2-3 words** and are the test names). The "~26k" in the brief is `data/word-split/wordsplit-full-27454.csv`, the name list of sales plus no-sale names; it has no prices, so it is not used for comps. Unsold names: `/workspace/domain-trading/data/sales/nosale-matched.csv` (one 0-bid GoDaddy .com per sale, matched on length, word count and age; 4,555 of them match a test sale).
Scripts and results: `docs/requests/CR-143/backtest/` (copies; the run folder is `/workspace/research/comps-widen/`). Split of words: `score.py split` over the frozen `words-v1.csv`. Each test sale is left out of its own comps (leave-one-out). Groups: stem (plural, -er, -ing) and WordNet 3.0 (first noun sense: sibling group = same direct parent; parent group = two levels up).

Metrics. **Coverage** = share of test names with a comp. **MdAPE** = median of |comp - sale| / sale. **Calibration** = median of sale / comp (1.00 is neutral). **Flag** = comp of $2,367 or more (that is where the max bid reaches $50). **Strict precision** = share of flagged names whose sale was $2,367 or more; **loose** = $1,183 or more. **Sale precision** = flagged share among sold names against flagged share among matched unsold names, balanced 1:1: the number that tells whether a flag means "this kind of name sells". Sold-only precision cannot show that, because every sold name sold.

### Table 1: cumulative tiers, min-n 3 per word (file `backtest/backtest-results-minn3.json`)
| Tier | Coverage | MdAPE | Calibration | Flagged | Strict prec. | Loose prec. |
|---|---|---|---|---|---|---|
| T0 exact position (today's method) | 77.9% | 0.739 | 1.06 | 4,580 | 65.9% | 75.8% |
| T1 + same word anywhere in the name | 90.5% | 0.737 | 1.18 | 4,893 | 66.3% | 76.4% |
| T2 + same stem | 93.6% | 0.747 | 1.20 | 4,822 | 65.5% | 76.2% |
| T3 + WordNet sibling group | 97.4% | 0.743 | 1.23 | 4,870 | 65.0% | 75.8% |
| T4 + WordNet parent group | 98.3% | 0.726 | 1.22 | 5,258 | 63.1% | 74.2% |

Names newly covered at each step (same file): T1 1,199 names, MdAPE 0.769, calibration 1.01, strict precision 58.7%; T2 287 names, 0.867, 0.80, 46.2%; T3 364 names, 0.808, 0.92, 52.5%; T4 86 names, 0.732, 0.98, 53.8%. The wider the tier, the worse the added names.

### Table 2: chains with a discount and a min-n for the wider tiers (sale precision is the gate; today's method = 56.5%)
| Chain (per word, first tier that has its min-n) | Coverage | Flagged names that also sold: sale precision | Strict prec. of added flags | Verdict |
|---|---|---|---|---|
| Today: T0 min-n 3 | 77.9% | 56.5% | n/a | baseline |
| T0 + T1..T4, min-n 3, no discount | 98.3% | 49.4% | 55.6% (915 added) | **fails** (-7 pts) |
| T0 + T1, min-n 3, discount 0.9 | 90.5% | 52.6% | 58.2% (581 added) | **fails** |
| T0 + T1 + T2, min-n 5, discounts 0.8 / 0.7 | 88.4% | 53.8% | 61.7% (407 added) | **fails** |
| T0 + T1, T1 min-n 5, 0.8 | 84.6% | 54.8% | 62.1% (319 added) | **fails** |
| T0 + T1, T1 min-n 8, 0.8 | 81.0% | 56.1% | 62.1% (153 added) | marginal |
| **T0 min-n 3 + T1 min-n 10, x0.8** | **79.9%** | **56.4%** | **64.4% (104 added)** | **passes** (-0.1 pt) |
| T0 min-n 3 + T1 min-n 15, x0.8 | 78.6% | 56.5% | 58.5% (41 added) | passes, adds almost nothing |

Chosen chain, full row (`backtest/backtest-results-minn3-fixed-t1.json`): coverage 77.9% -> 79.9%, MdAPE 0.739 -> 0.737, calibration 1.06 -> 1.08, strict precision 65.9% -> 65.9%, loose 75.8% -> 75.8%, median max bid among covered names $68.3 -> $66.1 (the discount works). Time split (comps only from sales before 1 Mar 2026, test 2,895 sales from 1 Mar 2026; `backtest-results-minn3-split-fixed-t1.json`): coverage 68.5% -> 70.3%, sale precision 55.0% -> 55.0%. The full T0-T4 chain on the same split drops sale precision to 48.0% (`backtest-results-minn3-split-t4.json`).

### Table 3: the min-n itself matters more than any widening (T0 only, sale precision, `backtest-results-*` runs of 3 Dec)
| Min-n per word | Coverage | MdAPE | Calibration | Sale precision |
|---|---|---|---|---|
| 1 (what the hand script and the 3 Dec report did) | 95.2% | 0.785 | 1.20 | 50.6% |
| 2 | 86.7% | 0.750 | 1.08 | 53.6% |
| 3 | 77.9% | 0.739 | 1.06 | 56.5% |

### Findings
1. **Widening to synonym or category groups, or to stems, lowers precision. Do not build it.** The names they add are worse than the ones already covered, and a name with no sale history in any word is itself a signal: names with no comp at all after T4 are 9x less likely to be sold than unsold (0.017 of sold, 0.145 of unsold).
2. **One small widening passes:** if a word has fewer than 3 sales at its own position, use sales where the same word sits anywhere in a 2-3 word name, but only with 10 or more of them, and take 80% of their median. It adds about 2 points of coverage and keeps precision.
3. **The cheapest accuracy gain is the min-n.** Going from 1 sale to 3 improves MdAPE 0.785 -> 0.739 and sale precision 50.6% -> 56.5%, at a cost of 17 points of coverage. Many 3 Dec max bids rested on 1 or 2 sales (patriot n=1, relax n=1, keep n=1, geek n=1, table n=1). Under the rule below they print "no comp" instead.
4. **Thin comps are mostly real, not a bug:** the max bid is low because few of our names have sale history. The helper must say so, not invent a number.
5. Limits: the unsold names are 0-bid GoDaddy closeouts, not all unsold names; sale dates of the weekly sources can be assumed (T3, T4 tiers in the data); sale prices are reported, not verified. The "-0.1 pt" is inside noise (about 0.8 pt standard error), so the gate is "not lower than today by more than 1 pt".

## Ask
Add the comps helper. **Only these two tiers. No stem, synonym, group or WordNet tier, and no third tier added later without a new CR.**
1. `src/prefilter/comps-tiers.ts` (pure, no network, no file reading in the module itself). Export:
   - `parseSales(csv: string): SaleRow[]` (columns `domain`, `price_usd`, `sale_date`, extra columns ignored). Keep a row only if the domain ends in `.com`, the part before it is `[a-z]+`, `price_usd` is a positive number, `sale_date` is on or after `2023-10-01` (constant `COMPS_SINCE`), and `split()` from `score.ts` gives 2 or 3 words. Bad rows are skipped, never thrown.
   - `tieredComp(name: string, sales: SaleRow[]): TieredComp` where `name` is the label without `.com` (lowercase) and the result is `{ comp: number | null; tier: 0 | 1 | null; words: { word: string; position: 'first' | 'last'; n: number; tier: 0 | 1 | null; comp: number | null }[]; oneSided: boolean }`.
2. **Rule, per end word** (the first word at position `first`, the last word at `last`; a middle word of 3 is not used; a name with fewer than 2 words gives `comp: null`, `words: []`):
   - **T0:** sales whose first word (for `first`) or last word (for `last`) equals the word. If there are **3 or more** (`T0_MIN = 3`), `comp` = their median and `tier` = 0.
   - **T1**, only when T0 has fewer than 3: sales where the word appears **anywhere** in their words. If there are **10 or more** (`T1_MIN = 10`), `comp` = their median **x 0.8** (`T1_DISCOUNT = 0.8`) and `tier` = 1.
   - Otherwise that word has `tier: null`, `comp: null`. `n` is the pool size of the tier used, or the T0 pool size when none.
   - A sale of the name itself (`name + '.com'`) is left out of every pool.
   - Median of an even count = mean of the two middle values. Round nothing in the module except to 6 decimals in the output.
   - Result `comp` = the **lower** of the words' comps (as the hand method does); `tier` = the highest tier used; `oneSided` = true when only one word has a comp; `comp: null` and `tier: null` when neither does. **Never guess a comp.**
3. `scripts/comps.ts`, `npm run comps -- --sales <path.csv> name1 name2 ...`: one JSON line per name (`{name, comp, tier, oneSided, words}`). It prints no bid and no price math, and writes no file.
4. Docs: one row in `docs/internal/code-map.md`, and a short `docs/contract/comps.md` (the rule above in plain words, the "no max bid in this repo" line, and that T2+ were rejected in CR-143 with the numbers). No change to `score.ts`, `data/score-v1/`, the workflow or the log.

## Tests (the contract; they fail on main)
- `tests/comps-tiers.test.ts`
  - **Golden:** parse `docs/requests/CR-143/comps-fixture-sales.csv` (synthetic prices, 76 usable rows plus 3 rows that must be ignored: a 2022 sale, a hyphen name, a non-word name) and, for every name in `comps-fixture-golden.json`, `tieredComp` gives the same `comp` (within 1e-6), `tier`, and per-word `n`/`tier`/`comp`. The file has 182 names: 167 at tier 0, 13 at tier 1, 2 with no comp.
  - **No regression:** for every golden name whose result is tier 0, `comp` equals the plain median of the T0 pools computed in the test by a separate 10-line loop over the rows (lower of the two words). Adding T1 must not change any of these.
  - **Min-n pins:** a word with 2 own-position sales and 9 anywhere gives `tier: null` (build these cases in the test from rows, not from the fixture); 3 own-position sales gives tier 0 even if 50 more exist anywhere; 2 own-position + 10 anywhere gives tier 1 with comp = 0.8 x median(anywhere); 2 own + 9 anywhere gives null.
  - **No wider tier:** a word that has 0 sales but whose WordNet sibling or stem form has 50 sales gives `tier: null` (use `scope` vs `scopes`, built from rows).
  - **One-sided and none:** one word with a comp gives `oneSided: true`; neither gives `comp: null`, `tier: null`. A 1-word name and a no-split name give `comp: null`.
  - **Self exclusion:** a name that is itself in the sales (`jobfather`, golden) does not use its own sale.
  - **Parse:** the three bad rows are dropped; a row with a missing price is dropped, not thrown.
  - **Low-side rule:** the result is never above the lower word comp.
- `tests/comps-cli.test.ts`: `npm run comps` on the fixture prints one JSON line per name, exit code 0; no output line contains the text `bid`.
- Existing tests, `npm run check-state` and `tsc` stay green. No new runtime dependency.

## Not in this CR
No bid formula in code. P(sale), 0.8 and the $25 stay hand rules in Gavriel's notes. No change to rank, score or the daily log. The sales CSV is not added to the repo.

## DOM answer (3 Dec 2026)
**Built on `main` as 7.7.0, tag `v7.7.0`.** No branch and no PR (CLAUDE.md), so no review rounds are needed. No conflict with the founder rules: no route, no money, no bid in the repo, no new dependency.

1. `src/prefilter/comps-tiers.ts`: `parseSales` and `tieredComp` exactly as asked, two tiers only. Each word in `words` also has its `position`. The CSV reader accepts double-quoted fields, so a real export with commas inside a field does not shift columns. A missing column header gives no rows, not a throw.
2. `scripts/comps.ts`: `npm run comps -- --sales <path.csv> name1 name2 ...`; a trailing `.com` on a name is accepted and dropped. One JSON line per name, no bid, writes nothing.
3. Docs: `docs/contract/comps.md` (rule, "no max bid in this repo", T2+ rejected with the numbers), contract README row, code map, CHANGELOG, `docs/releases/v7.7.0.md`. `score.ts`, `data/score-v1/`, the workflow and the log are unchanged.

Tests: `tests/comps-tiers.test.ts` (14) and `tests/comps-cli.test.ts` (1), all as in the CR; they fail on the old `main` (no module). The golden file matches for all 182 names (167 / 13 / 2). The "scope vs scopes" case is built from `SaleRow` objects directly, because score-v1's word table has no `scopes`, so `split` never gives it; a `telescope` sibling is in the same case. After: `npm test` 21 files, 295 tests passed; `tsc --noEmit`, `build`, `check-state` green.
