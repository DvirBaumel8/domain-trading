# QA 2026-12-17: the 4-actor move of CR-apify-4-actor-move-pr-2026-12-18, checked on a local tree (not pushed)

DOM's sign-off for the **content** of the move, pinned by git tree hashes, because DOM does not push branches (CLAUDE.md: work on `main`, no branches; see the DOM answer in the CR file). Nothing reached Apify, no live actor folder changed on `main`, `apify-push` did not run, $0 spent.

## 1. What was checked
A local, unpushed copy of `origin/main` `eb1a494c`, plus the test fix of this commit (`apify-actors/tests/test_surface_fixes.py`), with exactly the 16 staged files listed in the CR copied from `apify-actors/proposals/surface-fixes-2026-12-17/<actor>/` into `apify-actors/<actor>/` (15 replaced, 1 new: `ai-brand-mention-check/tests/test_free_sample.py`). The stage folder was kept as is.
- Every moved file is byte-identical to its staged copy (`diff -rq` of each staged actor folder against its live folder: no difference).
- Untouched: `podcast-transcriber/`, the three `rapidapi-*` live folders, `proposals/` (no diff).
- `domain-checkup-report/README.md`: contains "Lines that are not a domain are never charged.", no `google.com`; sha256 `abca2ed0e8fd9eca9c2bdc709bec0ad8f77e1604ce21e744ac17f6501de22b79` = `tests/live_listing_snapshot.json` `readme_sha256`. No hash regenerated.

**The signed-off content = these 4 folder tree hashes** (`git rev-parse <commit>:apify-actors/<actor>` must print the same value on the future move commit):

| Actor folder | Tree hash |
|---|---|
| `apify-actors/ai-brand-mention-check` | `217b914d2b52c3f6bac7fb9bc21c2c7db688f75a` |
| `apify-actors/bulk-domain-availability-checker` | `a3fefbdebfa25052bf4e11f68efde62ac69d1eae` |
| `apify-actors/domain-checkup-report` | `706b0021919568ef3bb9b050cd61cc7676651103` |
| `apify-actors/bulk-pagespeed-checker` | `a0961e56363ff8da7d7bebd5b422410e9e207dc9` |

## 2. Test fix found by this check (landed on `main` in this commit)
`test_live_files_are_pre_fix_or_clean` treated all 8 staged actors as one block: moving only 4 failed it (1 failed, 635 passed; it flagged the unmoved `rapidapi-bulk-domain-availability-checker` README). It now checks each actor on its own: an actor's live folder is byte-for-byte pre-fix, or it passes both lints. Checked both ways: with the 4 moved it passes; a half-moved actor (one file moved) fails.

## 3. Results (observed counts, on the moved tree)
- `apify-actors/tests`: **636 passed, 1 skipped**, 0 failed (includes `test_surface_fixes.py` real-domain lint, free-plan disclosure lint, `test_live_files_are_pre_fix_or_clean`, and `test_listing.py`). The CR's "637" was Risk's run with all 8 staged actors moved.
- Moved actor suites: ai-brand-mention-check **121**, bulk-domain-availability-checker **18**, domain-checkup-report **25**, bulk-pagespeed-checker **36** passed.
- ruff: clean.
- QA sandbox: 87/87 (section 6).
- Domain API on `main`: `npm test`, `tsc`, build, `check-state` ok.

## 4. Placeholder domains: NOT re-checked by DOM
17 Dec 2026 23:03 UTC (18 Dec 01:03 IST): RDAP from this session is blocked (rdap.org refused by the session's network policy). The last check stays the Architect's, 18 Dec 00:58 IST: `getexamplebrand.com`, `examplebrandhq.com`, `getexamplebrand.io`, `examplebrand.io`, `examplebrand.ai` 404 (not registered); `examplebrand.com` registered (accepted by Risk). Gavriel re-checks at move time and writes the result with date and time under this section's line in `DOM-TO-GAVRIEL.md`.

## 5. Rollback targets (checked against `main` and the `apify-push` run history; build numbers need a token DOM does not see)
- `ai-brand-mention-check`: re-push `559dd1c5` = live build **0.2.7** (run 50125043883, manual, 17 Dec 18:21 UTC, from `ab44dc1e`, same folder).
- `bulk-domain-availability-checker`: re-push `0be5995b`. Last push: run 49138501602 (merge, 13 Dec 17:08 UTC, from `0be5995b`); the folder on `main` today is identical to `0be5995b`. Later merge runs (26f6940b, 7dedf6ee) pushed nothing. Build number: not visible to DOM.
- `domain-checkup-report`: re-push `0be5995b`; same run and evidence as above. Build number: not visible.
- `bulk-pagespeed-checker`: re-push the folder as on `main` today, identical to `75b3bf20` (unchanged since 27 Nov; public `modifiedAt` 2026-11-26T15:53:12Z). Manual-only actor; DOM cannot see which run built the live build. Build number: not visible; Gavriel confirms in the Apify console that the live build dates from 26 Nov.

## 6. QA sandbox
`bash qa/run.sh` on the moved tree (stage folder kept): **87 of 87 pass**, 0 regressions; fake AI calls 205 (would have cost $0.47), real spend $0; `net.log` 306 entries, 0 refused or unexpected.

## 7. Item 5 record (Dvir's acceptance, relayed by Gavriel `t2340s12260`, 18 Dec 00:56 IST)
Cross-run spend is **not** capped in code. Each free sample is capped at **$0.03** per run. Manual stop rule: if daily free-sample spend goes above **$10**, `FREE_SAMPLE_ENABLED` is set to `0`, `false` or `off` (other words such as "no" or "disabled" keep the sample on); that change on Apify needs Dvir's yes.

## 8. Verdict
Move content: **READY FOR RISK CLEAR** on the 4 tree hashes in section 1, with section 4 open (Gavriel's RDAP re-check). Other products: unchanged, green.
