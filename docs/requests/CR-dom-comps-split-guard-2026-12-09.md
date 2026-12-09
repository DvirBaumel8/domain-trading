# CR-dom-comps-split-guard-2026-12-09: comps helper marks a comp weak when the word split is not the name's real words

Status: written 9 Dec 2026 by DOM Architect, from Dvir's approval (9 Dec 22:04 IST, his words: "כן תתקן את זה") of fix 1 in the Lessons section of the 9 Dec daily buy search. **Code and tests only**: the comps helper (`scripts/comps.ts`, `src/prefilter/comps-tiers.ts`), its tests and the doc rows. **No change to the score, the split algorithm or the bid formula.** No new secret, no new dependency, no network call, no write route. At most 2 review rounds; DOM answers in this file.

## Why

The comps helper uses score-v1's `split` (`src/prefilter/score.ts`). The word table `data/score-v1/words-v1.csv` holds every 2-letter pair and many 3-letter fragments, so `split` can cut a name into pieces that are not words and the helper still prints a comp. From 9 Dec:

| Name | Full score-v1 split | `words` in the helper output | Helper comp | Max bid (hand rule) | Run's verdict |
|---|---|---|---|---|---|
| proauth | pro-au-th | pro / th | 2,142.8 (from the "-th" row, tier 1) | $43 | prior-owner brand KILL |
| agrobid | ag-rob-id | ag / id | 1,499.5 (ag/id) | $23 | same-name live marketplace OUT |
| filterd | fi-lte-rd | fi / rd | 2,599.5 (fi/rd) | $57 | typo OUT |
| supplyfactory | supply-factory | supply / factory | 3,499 | $86 | PASS #1 |

The helper's `words` array holds only the first and the last part of the split, so for a 3-part split the middle part is hidden (proauth shows pro/th, not pro/au/th). The lesson: before using a max bid, check that the split holds the name's real words; if not, treat the comp as weak or NO BID.

## The change

A new pure function `realSplit(parts, label)` in `src/prefilter/comps-tiers.ts` (or a small new file next to it), called by `scripts/comps.ts` after `tieredComp`. `tieredComp` itself is not changed.

### What a "real split" is (pinned)

The parts are the **full** score-v1 split, `split(label)` (not the 2-entry `words` array). The split is real when **all** of these hold:
1. It has 2 or 3 parts, and the parts joined in order equal the label.
2. Every part is acceptable:
   - it is in **SHORT_OK** (short real words and common brand affixes, 30): `ai go my up co io tv in on it by of to at an or is be do no so hi ok we me us uk ny la dr`
   - **or** it is 3 or more letters, is in `data/score-v1/words-v1.csv`, and is **not** in **FRAGMENTS** (suffix pieces, 17): `ers ion ions ing ely ins les est ness ment ism ist ive ish able sion ted`

The two lists are fixed constants in the code (a test pins both lists). They were chosen from the saved runs (see Measurement). A later change to either list needs a new CR. Membership in the word table can be tested with the existing `split`: a part `p` is in the table when `split(p)` equals `[p]`. Do not edit `data/score-v1/`.

Pinned results: proauth (pro-au-th: `au`, `th` are 2 letters, not in SHORT_OK), agrobid (ag-rob-id: `ag`, `id`), filterd (fi-lte-rd: `fi`, `rd`), skincrafters (skin-craft-**ers**) and complexation (complex-at-**ion**) are **not real**. supplyfactory (supply-factory), truefarmer, absurdvision, maximumtravel, getfestivals (get-festivals), dropshiptools (drop-ship-tools) and grandmasbook (grand-mas-book) are **real**.

### Output (added fields; the existing fields stay as they are)

Each JSON line gets three fields after `words`:
- `split`: the full score-v1 split of the label, e.g. `["pro","au","th"]`; `[]` when the name does not split.
- `splitReal`: `true` / `false` by the rule above; `null` when `comp` is `null` (already NO BID, nothing to guard).
- `weak`: `"split_not_real"` when `comp` is not `null` and `splitReal` is `false`; otherwise `null`.

`comp`, `tier`, `oneSided`, `cap`, `capped` and `words` keep exactly today's values for every name. **Hand rule (not in the repo):** a line with `weak: "split_not_real"` is NO BID, and no max bid is computed from it. The helper keeps printing no bid, and no output line may contain the word "bid" (the existing CLI test checks this).

Pinned lines (saved 9 Dec output; the old fields are unchanged):
- proauth: `comp 2142.8`, `words` pro/th, `split ["pro","au","th"]`, `splitReal false`, `weak "split_not_real"`
- agrobid: `comp 1499.5`, `words` ag/id, `split ["ag","rob","id"]`, `splitReal false`, `weak "split_not_real"`
- filterd: `comp 2599.5`, `words` fi/rd, `split ["fi","lte","rd"]`, `splitReal false`, `weak "split_not_real"`
- supplyfactory: `comp 3499`, `oneSided true`, `capped true`, `words` supply/factory, `split ["supply","factory"]`, `splitReal true`, `weak null`

### Docs in the same PR (Claude's build, not DOM's commit)
- `docs/contract/comps.md`: the three new fields, the real-split rule and both lists, and the hand rule that a weak line is NO BID.
- `docs/internal/code-map.md`: the comps row, if a new file is added.

## Not in scope (do not change)
- `split` itself, `data/score-v1/`, the score, the rank, the prefilter, the history check, any route in `src/app.ts`.
- The tier rules (T0/T1) and the one-sided cap (CR-144).
- No max bid in the repo. No network, no new secret or environment variable, no new dependency, no write route, no `.github/` change.

## Acceptance (the tests are the contract; offline only)
1. Pinned: proauth, agrobid and filterd give `weak: "split_not_real"` and `splitReal: false`, with the `split` arrays above.
2. Pinned: supplyfactory gives `splitReal: true`, `weak: null`, and the same `comp`, `tier`, `oneSided`, `cap`, `capped`, `words` as before.
3. skincrafters and complexation give `weak: "split_not_real"`; getfestivals, dropshiptools and grandmasbook give `splitReal: true`.
4. A name with `comp: null` gives `splitReal: null`, `weak: null`.
5. Both lists are pinned by a test (30 and 17 entries).
6. The existing golden fixtures (`docs/requests/CR-143/`, `docs/requests/CR-144/`) still match on every old field; none of their comped names turns weak (checked offline: 0 of 187).
7. `npm run comps` prints no line containing "bid"; tests use only repo fixtures, no network.

## PR description must include
- The three new fields and the real-split rule, with both lists.
- The pinned results for the four names.
- Confirmation that `tieredComp`, `split` and `data/score-v1/` are unchanged, and that no old field value changed.

## Measurement (the reason; not part of the build)

Offline, read only, on the saved helper outputs of 5, 6, 8 and 9 Dec 2026 (1,690 judged names, 907 with a comp; helper v7.8.0, same sales file). Full split re-run with the repo's `split`. Scripts and lists: `/workspace/research/comps-split-guard-2026-12-09/` (not in this repo). Max bid = the hand rule 3.96% x comp x 0.8 - $25, cap $250.

| Day | Names with a comp | Turn weak / NO BID | Of those, max bid >= price |
|---|---|---|---|
| 5 Dec | 236 | 125 | 113 |
| 6 Dec | 174 | 89 | 78 |
| 8 Dec | 278 | 159 | 131 |
| 9 Dec | 219 | 137 | 119 |
| Total | 907 | 510 (56%) | 441 |

- **Passers kept:** all 18 passers and reserves of the 4 days keep their comp (0 lost), e.g. supplyfactory, truefarmer, absurdvision, maximumtravel, windbreaks, localmeetings, doorduo, grandmasbook.
- **Bad comps caught: 5 of 5** that the runs named: proauth, agrobid, filterd (9 Dec), skincrafters (comp from the "-ers" row, 9 Dec), complexation (comp only from the "-ion" row, 6 Dec reserve).
- **Kills caught:** of the 63 names the 4 runs marked KILL (brand, prior-owner brand, mark, person), 57 had a comp; 13 of those 57 turn weak: proauth, skincrafters, gojilove, yoyoclub (prior-owner brands, 9 Dec), spotifyt, ezinsta, whmcstools, mmpentax, edatavision (brands), easylabeler, kapowkitchen (prior-owner brands, 8 Dec), youtbne (brand), eovaldi (person). The other 44 have real splits (bookcrown, wellstrategy, forgeknight, zentrace, topedits, lockersource...); they died on history, brand or mark, which a split rule cannot see. So the guard removes bad comps; it is not a brand check.
- Most of the 510 are coined, letters or foreign names that the runs already threw out by hand.
- Caveat: SHORT_OK and FRAGMENTS are hand-picked from these 4 days; a real word of 2 letters not in SHORT_OK would be marked weak (fail-safe: it becomes NO BID).


## DOM answer (9 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`f343454d`). **No conflict with the founder rules:** code and tests only, no spend, no network, no key, no AI call, no route, no `data/` change, no bid in the repo. Small enough that **DOM built it itself on `main`** instead of an `@claude` run, released as **v7.9.0**.

**Built as written:** `SHORT_OK` (30), `FRAGMENTS` (17), `realSplit(parts, label)` and `splitGuard(name, comp)` in `src/prefilter/comps-tiers.ts`; `scripts/comps.ts` prints `split`, `splitReal`, `weak` after `words`. `tieredComp`, `split` and `data/score-v1/` are unchanged; no old field changed value. Word-table membership is `split(p)` equal to `[p]`, as the CR says.

**Acceptance:** 1 to 5 pinned in `tests/comps-tiers.test.ts` (proauth pro-au-th, agrobid ag-rob-id, filterd fi-lte-rd weak; supplyfactory real; skincrafters, complexation weak; getfestivals, dropshiptools, grandmasbook, truefarmer, absurdvision, maximumtravel real; `comp: null` gives nulls; both lists). 6: the 187 golden names (182 + 5) keep every old field and none turns weak. 7: `tests/comps-cli.test.ts` checks the field order and no "bid" in any line. The 2,142.8 / 1,499.5 / 2,599.5 / 3,499 comps come from the 9 Dec sales file, which is not in the repo, so the tests pin the guard on those names and the old fields on the repo fixtures; `tieredComp` is untouched, so those comps cannot move.

**One note:** the hand rule (weak = NO BID) lives in Gavriel's notes, as the CR says; `comps.md` states it. Nothing here needs Dvir.

