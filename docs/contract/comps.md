# Comps helper (CR-143, CR-144)

`npm run comps -- --sales <path.csv> name1 name2 ...` prints one JSON line per name: `{name, comp, tier, oneSided, cap, capped, words}`. It reads a sales CSV that is **not** in this repo (columns `domain`, `price_usd`, `sale_date`; others ignored), prints a comp, and writes nothing. **No max bid is in this repo**: the bid formula stays a hand rule in Gavriel's notes. Code: `src/prefilter/comps-tiers.ts`.

**Sales used:** `.com`, letters only, a positive price, sold on or after 2023-10-01, split by score-v1 (`split`) into 2 or 3 words. Other rows are skipped. A sale of the name itself is never used for its own comp.

**The rule, for the first word and for the last word** (a middle word is not used; a name of 1 word, or one that does not split, has no comp):
1. **Tier 0:** sales with the same word in the same place (first or last). 3 or more: the comp is their median.
2. **Tier 1**, only when tier 0 has fewer than 3: sales with the word anywhere. 10 or more: the comp is 0.8 x their median.
3. Otherwise that word has no comp. `n` is the size of the pool used (the tier 0 pool when none).

The name's comp is the **lower** of its word comps; `tier` is the highest tier used; `oneSided` is true when only one word has a comp. With no word comp, `comp` and `tier` are `null`: the helper never guesses. Medians of an even count take the mean of the two middle values; numbers are rounded to 6 decimals only.

**One-sided cap (CR-144):** when only one word has a comp, the name's comp is the smaller of that word comp and `cap`, the median of the prices of **all** parsed sales with the same number of words as the name (2 or 3), the name's own sale left out. If no such sale exists, `comp` is `null`. A comp resting on one word never exceeds the median sale of names with the same number of words. The cap only lowers: a one-sided comp below the cap stays. `cap` is that median for a one-sided name, else `null`; `capped` is true when the cap lowered the comp. `words[].comp` stay the raw word comps. Two-sided and no-comp results do not change.

**CR-144 backtest** (same 9,445 sales, leave-one-out; one-sided names are 52.9% of them): coverage 79.9% unchanged; sale precision 56.4% -> 65.7%; strict precision 65.9% -> 69.3%; median abs. error 0.737 -> 0.703. Time split from 1 Mar 2026: sale and strict precision equal (55.0% / 45.3%), median abs. error 1.053 -> 0.944. On 3 Dec, 92 of 404 names changed (90 down), names at the $250 bid cap 5 -> 1 (freefoodfacts $11,247.50 -> $1,888, fangig $5,888 -> $3,499). Details: `docs/requests/CR-144-one-sided-comp-cap.md`.

**Rejected in CR-143 (backtest of 9,445 sales, leave-one-out):** wider tiers (same stem, WordNet siblings, WordNet parents) lifted coverage from 77.9% to 98.3% but cut sale precision from 56.5% to 49.4%; tier 1 without the 10-sale minimum and discount also failed. The chain above keeps sale precision (56.4%) for +2 points of coverage. No stem, synonym or category tier is added without a new CR.
