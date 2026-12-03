# Tiered comps (CR-143)

`npm run comps -- --sales <path.csv> name1 name2 ...` prints one JSON line per name: `{name, comp, tier, oneSided, words}`. Pure code in `src/prefilter/comps-tiers.ts`; no route, no network, no file written. The sales CSV (`domain`, `price_usd`, `sale_date`) is **not** in this repo.

## The rule, per end word
Sales kept: `.com`, letters only, price above 0, sold on or after 1 Oct 2023, and 2 or 3 words. A name's own sale is left out.
- **Tier 0:** sales with the same word at the same end (first word for the first, last word for the last). 3 or more: the comp is their median.
- **Tier 1,** only when tier 0 has fewer than 3: sales with the word anywhere in their words. 10 or more: the comp is their median x 0.8.
- Otherwise the word has no comp. A comp is never guessed.

The name's comp is the lower of its two end words' comps (a middle word is not used). `tier` is the highest tier used, `oneSided` is true when only one word has a comp, and `comp` is `null` when neither does or the name has fewer than 2 words.

## Not here
- **No max bid in this repo** (it is public). The helper prints a comp, never a bid or any price math.
- **Tiers 2 and up were rejected in CR-143:** stem, WordNet sibling and WordNet parent groups lowered precision. Chain T0 to T4 without a discount: sale precision 49.4% against 56.5% today. Chosen chain (T0 min 3, T1 min 10 x 0.8): coverage 77.9% to 79.9%, sale precision 56.4%. A new tier needs a new CR.
