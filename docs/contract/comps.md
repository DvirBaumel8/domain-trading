# Comps helper (CR-143)

`npm run comps -- --sales <path.csv> name1 name2 ...` prints one JSON line per name: `{name, comp, tier, oneSided, words}`. It reads a sales CSV that is **not** in this repo (columns `domain`, `price_usd`, `sale_date`; others ignored), prints a comp, and writes nothing. **No max bid is in this repo**: the bid formula stays a hand rule in Gavriel's notes. Code: `src/prefilter/comps-tiers.ts`.

**Sales used:** `.com`, letters only, a positive price, sold on or after 2023-10-01, split by score-v1 (`split`) into 2 or 3 words. Other rows are skipped. A sale of the name itself is never used for its own comp.

**The rule, for the first word and for the last word** (a middle word is not used; a name of 1 word, or one that does not split, has no comp):
1. **Tier 0:** sales with the same word in the same place (first or last). 3 or more: the comp is their median.
2. **Tier 1**, only when tier 0 has fewer than 3: sales with the word anywhere. 10 or more: the comp is 0.8 x their median.
3. Otherwise that word has no comp. `n` is the size of the pool used (the tier 0 pool when none).

The name's comp is the **lower** of its word comps; `tier` is the highest tier used; `oneSided` is true when only one word has a comp. With no word comp, `comp` and `tier` are `null`: the helper never guesses. Medians of an even count take the mean of the two middle values; numbers are rounded to 6 decimals only.

**Rejected in CR-143 (backtest of 9,445 sales, leave-one-out):** wider tiers (same stem, WordNet siblings, WordNet parents) lifted coverage from 77.9% to 98.3% but cut sale precision from 56.5% to 49.4%; tier 1 without the 10-sale minimum and discount also failed. The chain above keeps sale precision (56.4%) for +2 points of coverage. No stem, synonym or category tier is added without a new CR.
