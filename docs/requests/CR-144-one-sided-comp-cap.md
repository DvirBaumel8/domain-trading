# CR-144: cap a one-sided comp at the median of all sales with the same word count

**Status:** filed 3 Dec 2026 by DOM Architect, via Gavriel (Dvir yes 18:01 IST). Minor version bump (7.8.0). No route, no money, no bid in the repo, no new dependency, no change to the daily job. Ship rule agreed with Gavriel: only if precision does not drop against 7.7.0; the backtest below says it does not. At most 2 review rounds; answer in this file.

## Why (what happened on 3 Dec)
The 17:34 re-run showed fangig $54 -> $162 and freefoodfacts $9 -> $250 (`/workspace/research/trend-runs/2026-12-03.md`, section "Re-run 17:34 with new rules"; files `trend-runs/d1203/comps-v770.jsonl`, `comps-old-vs-new.json`).
**Cause: the helper (7.7.0), not the scout.** `tieredComp` takes the lower of the comps of the words that have one. The old hand rule used a word from its first sale (min-n 1), so the weak side (fangig: `gig` n=1, $2,500; freefoodfacts: `facts` n=2, $1,087.50) set the low value. With min-n 3 that weak side now has no comp and is dropped, so the strong side alone stands: `fan` n=3 $5,888 and `free` n=8 $11,247.50 (a generic word). The scout only applied 3.96% x comp x 0.8 - $25, cap $250, to the number the helper printed. 135 of the 404 names on 3 Dec are one-sided (`comps-v770.jsonl`, `oneSided: true`).

## Backtest (offline; same data and gate as CR-143)
Data: `sales-graded.r2-wc.csv`, .com letters only, sold from 1 Oct 2023, 2-3 words (9,445 names); unsold: `nosale-matched.csv` (4,555 matched). Leave-one-out; time split = comps only from sales before 1 Mar 2026, test 2,895 sales from 1 Mar 2026 (1,531 matched unsold). Every variant starts from the 7.7.0 chain (T0 min 3, else T1 min 10 x 0.8). **One-sided names are 52.9% of the test (LOO) and 50.8% (split).** Script `docs/requests/CR-144/backtest2.py`, results `backtest2-loo.json`, `backtest2-2026-03-01.json`. Metrics as in CR-143 (flag = comp >= $2,367; strict = sale >= $2,367; sale precision = flagged share among sold vs matched unsold).

Variants: **A** today. **B** comps on both words, else none. **C1** one-sided comp capped at the weak word's own median (n >= 1), else at the overall 2-/3-word median. **C2** one-sided comp capped at the median of all sales with the same word count (2 words or 3 words). **D1** one-sided x 0.5. **D2** one-sided only if its pool has 10+ sales, capped as C2. (A generic-word stoplist was not tried: the word that inflated freefoodfacts, "free", has only 8 own-position and 13 anywhere sales, so no frequency cut-off picks it out without also dropping many good words.)

### Leave-one-out, 9,445 names
| Variant | Coverage | Median abs % error | Calibration | Flagged | Strict prec. | Loose prec. | Sale prec. | Median max bid | Max bid at cap $250 |
|---|---|---|---|---|---|---|---|---|---|
| A today (7.7.0) | 79.9% | 0.737 | 1.08 | 4,627 | 65.9% | 75.8% | 56.4% | $66 | 1.8% |
| B both words | 26.9% | 0.749 | 1.41 | 1,262 | 70.4% | 79.7% | 62.7% | $48 | 0.0% |
| C1 weak word n>=1, else overall | 79.9% | 0.749 | 1.33 | 3,643 | 67.6% | 77.4% | 61.1% | $45 | 0.2% |
| **C2 cap at overall median** | **79.9%** | **0.703** | **1.27** | **3,786** | **69.3%** | **78.7%** | **65.7%** | **$51** | **0.0%** |
| D1 one-sided x 0.5 | 79.9% | 0.749 | 1.77 | 2,138 | 69.1% | 78.6% | 57.3% | $30 | 0.4% |
| D2 n>=10 and cap | 50.8% | 0.709 | 1.32 | 2,283 | 72.2% | 81.1% | 68.2% | $45 | 0.0% |

### Time split from 1 Mar 2026, 2,895 names
| Variant | Coverage | Median abs % error | Calibration | Flagged | Strict prec. | Loose prec. | Sale prec. |
|---|---|---|---|---|---|---|---|
| A today (7.7.0) | 70.3% | 1.053 | 0.49 | 1,390 | 45.3% | 56.8% | 55.0% |
| B both words | 19.4% | 0.949 | 0.61 | 326 | 48.2% | 61.3% | 60.8% |
| C1 | 70.3% | 0.944 | 0.61 | 1,244 | 45.5% | 57.1% | 54.6% |
| **C2 cap at overall median** | **70.3%** | **0.944** | **0.58** | **1,390** | **45.3%** | **56.8%** | **55.0%** |
| D1 one-sided x 0.5 | 70.3% | 0.902 | 0.76 | 702 | 47.2% | 59.3% | 54.3% |
| D2 | 39.0% | 0.940 | 0.61 | 698 | 47.7% | 59.6% | 61.5% |

One-sided names only (LOO, n = 5,000): A MdAPE 0.725, calibration 0.96, strict 64.2% on 3,365 flagged; C2 MdAPE 0.682, calibration 1.20, strict 68.8% on 2,524 flagged.

### Reading
- **C2 passes the gate** and is the only variant that keeps coverage: LOO sale precision +9.3 pts (65.7% vs 56.4%), strict +3.4 pts, MdAPE better (0.703 vs 0.737); on the time split sale precision and strict precision are equal to A (55.0% / 45.3%) and MdAPE is better (0.944 vs 1.053). Nothing drops.
- B and D2 score higher precision only by dropping half to three quarters of the names; B keeps 26.9% of them. They fail the "do not shrink coverage for nothing" intent and cost real candidates. C1 mixes the old weak-word rule back in and is slightly worse than C2 on every precision column on LOO, and below A on the split sale precision. D1 does not fix the outliers (a $11,248 comp x 0.5 is still $5,624).
- The cap is a **ceiling, not a floor**: it never raises a comp. It removes the upside of a one-sided comp above the typical sale (2 words: $3,499; 3 words: $1,888, medians over the 9,445 sales). That is intended: a comp resting on one word is not evidence of a high price.

## Effect on 3 Dec (`trend-runs/d1203/comps-c2-changes.json`; two-sided names do not change: 0 of 269)
92 of the 404 names change, 90 of them go down. Names at the $250 cap: 5 -> 1. Examples (comp, max bid = 3.96% x comp x 0.8 - $25, cap $250): freefoodfacts $11,247.50 -> $1,888 ($250 -> $35); fangig $5,888 -> $3,499 ($162 -> $86); softroute $6,593.50 -> $3,499 ($184 -> $86); tabletnews $5,605.50 -> $3,499 ($153 -> $86); turbocomply $5,500 -> $3,499 ($149 -> $86); tipresource $4,995 -> $3,499 ($133 -> $86); betdraco $6,029.50 -> $3,499 ($166 -> $86). Unchanged: patriotlab $3,000 ($70), nohaiku $2,657 ($59), sharebest $3,439.20 ($84), nidlab $9,440 ($250, two-sided), divepay $3,500 -> $3,499 ($86).

## Ask
Change `src/prefilter/comps-tiers.ts` (and docs). Nothing else.
1. In `tieredComp`, after the lower-word comp is found: **if exactly one word has a comp (`oneSided`), the result `comp` is `min(that comp, cap)`**, where `cap` is the median (same median rule as now) of the prices of **all** parsed sales whose word count equals the name's word count (2 or 3), the name's own sale left out. If that pool is empty, `comp` is `null` (do not guess). Two-sided and no-comp results are unchanged.
2. Result gets three new fields: `cap: number | null` (the cap that applied to a one-sided result, else null), `capped: boolean` (true when the cap lowered the comp), and `oneSided` stays. `words[].comp` stay the raw word comps. `tier` unchanged. `scripts/comps.ts` prints the new fields; still no bid.
3. Constants/docs: no new tier and no new threshold. Update `docs/contract/comps.md` (the rule above, in plain words, plus: "a comp resting on one word never exceeds the median sale of names with the same number of words"; CR-144 numbers), the code map row, CHANGELOG, `docs/releases/v7.8.0.md`, version 7.8.0 (`package.json`, lockfile, README line). `docs/requests/CR-144-one-sided-comp-cap.md` gets a DOM answer section at the end.

## Tests (the contract; they fail on 7.7.0)
- **Golden, new fixture:** `docs/requests/CR-144/comps-fixture2-sales.csv` (synthetic) with `comps-fixture2-golden.json`: `fangig` comp **3500** (`oneSided`, `capped`, `cap` 3500, `fan` n 3 comp 5888, `gig` n 1 no comp) and `freefoodfacts` comp **1700** (3-word cap 1700, `free` n 8 comp 11247.5, `facts` n 2 no comp). Also `fancloud` (one-sided on the second word, capped to 3500), `freecloud` and `datafoodlab` (two-sided, not changed: 4500 and 1500). Match comp within 1e-6, and `oneSided`, `capped`, `cap`.
- **Golden, CR-143 fixture re-baselined:** `docs/requests/CR-144/comps-fixture-golden.json` (the 182 names of CR-143's sales file, with the cap rule): 136 two-sided, 44 one-sided of which 13 are capped and 31 are not, 2 null. The old `docs/requests/CR-143/comps-fixture-golden.json` stays untouched as history; `tests/comps-tiers.test.ts` points to the new file. The old "no regression: tier-0 comp = plain lower median" loop is restricted to names that are **not** one-sided; for two-sided names nothing changes.
- **Ceiling pin:** for every name in both goldens, `comp <= each word comp` when one-sided is false is not asserted; but when `oneSided` is true, `comp <= the word comp` and `comp <= cap`. The cap never raises a comp (a one-sided comp below the cap stays as it is: `labscope`-style case built from rows).
- **Empty pool:** a one-sided name with no sale of the same word count in the file gives `comp: null`.
- **Self exclusion** also applies to the cap pool: a name whose own sale is the only 3-word sale gives `comp: null`.
- **CLI:** `npm run comps -- --sales docs/requests/CR-144/comps-fixture2-sales.csv fangig freefoodfacts` prints those two comps, `capped: true`, no output containing `bid`.
- Existing tests, `check-state`, `tsc`, `build` stay green. No new runtime dependency.

## Not in this CR
No bid math, no change to T0/T1 min-n, no new tier, no stoplist. The scouts keep treating `oneSided` as a warning on the card.

## DOM answer (3 Dec 2026)
**Built on `main` as 7.8.0, tag `v7.8.0`.** No branch and no PR (CLAUDE.md). No conflict with the founder rules: no route, no money, no bid in the repo, no new dependency, no change to the daily job.

1. `tieredComp`: when only one end word has a comp, `comp = min(word comp, cap)`, `cap` = median price of all parsed sales with the name's word count (2 or 3), own sale left out. Empty pool: `comp: null`, `cap: null`. Two-sided and no-comp results are unchanged. New fields `cap` and `capped`; `words[].comp` stay raw; `tier` unchanged (so an empty-pool one-sided name keeps the word's tier with `comp: null`, as in `reference_comps2.py`).
2. `npm run comps` prints `cap` and `capped`; still no bid.
3. Docs: `docs/contract/comps.md` (the rule, the "never exceeds the median sale of names with the same number of words" line, CR-144 numbers), contract README row, code map, CHANGELOG, `docs/releases/v7.8.0.md`.

Tests: `tests/comps-tiers.test.ts` reads `docs/requests/CR-144/comps-fixture-golden.json` (136 two-sided, 44 one-sided: 13 capped, 31 not, 2 null; also checks `oneSided`, `cap`, `capped`) and the new `comps-fixture2` golden (fangig 3500, freefoodfacts 1700, fancloud 3500, freecloud 4500, datafoodlab 1500). The T0 no-regression loop now skips one-sided names. New pins: ceiling (one-sided comp ≤ word comp and ≤ cap; two-sided = lower word comp), the cap never raises a comp (`labscope` from rows), empty pool, and self exclusion in the cap pool (`labclouddata`). `tests/comps-cli.test.ts` checks the fangig and freefoodfacts lines. 7 of them fail on 7.7.0. The CR-143 golden file is untouched.

Note: issue #181 started an `@claude` issue run for this CR. The work is on `main` now, so a branch or PR from that run is not needed.
