# Comps helper (CR-143)

`npm run comps -- [--sales <path.csv>] name1 name2 ...` prints one JSON line per name: `{name, comp, tier, oneSided, cap, capped, words, split, splitReal, weak}`. It reads a sales CSV that is **not** in this repo (columns `domain`, `price_usd`, `sale_date`; others ignored), prints a comp, and writes nothing.

**Sales file:** `--sales <path>` when given; else the env `COMPS_SALES` (for tests); else the one default, `/workspace/company/domain-data/sales/sales-graded.r2-wc.csv`. There is no other fallback. **It fails loudly:** exit 1, a `comps: ...` line on stderr and nothing on stdout when the file is missing or unreadable, its header lacks `domain`, `price_usd` or `sale_date`, or it has 0 usable sales rows (an empty file and a header only included). A non-zero exit is never "no comp". **No max bid is in this repo**: the bid formula stays a hand rule in Gavriel's notes. Code: `src/prefilter/comps-tiers.ts`.

**Sales used:** `.com`, letters only, a positive price, sold on or after 2023-10-01, split by score-v1 (`split`) into 2 or 3 words. Other rows are skipped. A sale of the name itself is never used for its own comp.

**The rule, for the first word and for the last word** (a middle word is not used; a name of 1 word, or one that does not split, has no comp):
1. **Tier 0:** sales with the same word in the same place (first or last). 3 or more: the comp is their median.
2. **Tier 1**, only when tier 0 has fewer than 3: sales with the word anywhere. 10 or more: the comp is 0.8 x their median.
3. Otherwise that word has no comp. `n` is the size of the pool used (the tier 0 pool when none).

The name's comp is the **lower** of its word comps; `tier` is the highest tier used; `oneSided` is true when only one word has a comp. With no word comp, `comp` and `tier` are `null`: the helper never guesses.

**One-sided cap (CR-144): a comp resting on one word never exceeds the median sale of names with the same number of words.** When `oneSided`, `comp` = the lower of the word comp and `cap`, the median price of all usable sales with the same word count (2 or 3), the name's own sale left out. `capped` is true when the cap lowered the comp; `cap` is null for two-sided and no-comp names. If no sale has that word count, `comp` is `null` (`tier` still shows the word's tier). The cap is a ceiling, never a floor; `words[].comp` stay the raw word comps. Medians of an even count take the mean of the two middle values; numbers are rounded to 6 decimals only.

**Split guard (CR-dom-comps-split-guard): a comp is weak when the split is not the name's real words.** `split` is the full score-v1 split of the name (`[]` when it does not split; `words` shows only the first and last part). The split is real when it has 2 or 3 parts that join to the name and every part is either in **SHORT_OK** (`ai go my up co io tv in on it by of to at an or is be do no so hi ok we me us uk ny la dr`, 30) or is 3 or more letters, in the score-v1 word table and not in **FRAGMENTS** (`ers ion ions ing ely ins les est ness ment ism ist ive ish able sion ted`, 17). `splitReal` is true or false by that rule, and `null` when `comp` is null. `weak` is `"split_not_real"` when `comp` is not null and `splitReal` is false, else `null`. The guard only adds fields: `comp` and the other fields are unchanged. **Hand rule (not in the repo): a weak line is NO BID**, and no max bid is computed from it. A real 2-letter word missing from SHORT_OK is marked weak (fail-safe). Either list changes only with a new CR.

**Rejected in CR-143 (backtest of 9,445 sales, leave-one-out):** wider tiers (same stem, WordNet siblings, WordNet parents) lifted coverage from 77.9% to 98.3% but cut sale precision from 56.5% to 49.4%; tier 1 without the 10-sale minimum and discount also failed. The chain above keeps sale precision (56.4%) for +2 points of coverage. No stem, synonym or category tier is added without a new CR.

**CR-144 backtest (same data, leave-one-out; one-sided names are 52.9%):** the cap keeps coverage at 79.9%, lifts sale precision 56.4% -> 65.7% and strict precision 65.9% -> 69.3%, and cuts the median abs % error 0.737 -> 0.703. On the time split from 1 Mar 2026 sale precision (55.0%) and strict precision (45.3%) are equal and the error drops 1.053 -> 0.944. Medians on that data: 2 words $3,499, 3 words $1,888.
