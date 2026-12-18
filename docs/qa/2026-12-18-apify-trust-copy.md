# QA 2026-12-18: CR-apify-trust-clarity-copy-pack-2026-12-18, staged copies only (not pushed)

DOM's check of the staged Store text for 5 actors under `apify-actors/proposals/trust-copy-2026-12-18/<actor>/`. Each folder is a full copy of the live folder on `origin/main` `a2f46efd` (`git archive`), then edited. No live actor folder changed, `apify-push` cannot select a proposals path, nothing reached Apify, no run, no network, $0 spent.

## 1. Live tree hashes (acceptance 1)
`git rev-parse <commit>:apify-actors/<actor>`, before (`a2f46efd`) and after (this commit): identical, and equal to the CR's values.

| Live folder | Before | After |
|---|---|---|
| `ai-brand-mention-check` | `217b914d2b52c3f6bac7fb9bc21c2c7db688f75a` | `217b914d2b52c3f6bac7fb9bc21c2c7db688f75a` |
| `bulk-domain-availability-checker` | `a3fefbdebfa25052bf4e11f68efde62ac69d1eae` | `a3fefbdebfa25052bf4e11f68efde62ac69d1eae` |
| `domain-checkup-report` | `706b0021919568ef3bb9b050cd61cc7676651103` | `706b0021919568ef3bb9b050cd61cc7676651103` |
| `bulk-pagespeed-checker` | `a0961e56363ff8da7d7bebd5b422410e9e207dc9` | `a0961e56363ff8da7d7bebd5b422410e9e207dc9` |
| `podcast-transcriber` | `4242edffa3aecaf6cbbd0aa6f34cdddbab76e8e4` | `4242edffa3aecaf6cbbd0aa6f34cdddbab76e8e4` |

`proposals/surface-fixes-2026-12-17/` and `proposals/cold-start-2026-12-16/`: no diff.

## 2. The signed-off content = these 5 staged tree hashes
`git rev-parse <commit>:apify-actors/proposals/trust-copy-2026-12-18/<actor>`; a later move must give the live folder this same hash.

| Staged folder | Tree hash | Files that differ from the live folder |
|---|---|---|
| `ai-brand-mention-check` | `6eebf7393547f39a86bce8b9d5ac970f65876142` | `.actor/actor.json` (description), `README.md` |
| `bulk-domain-availability-checker` | `aa201ab63552ba23f44b896de578131247f298ea` | `README.md` |
| `domain-checkup-report` | `f453ad3b2794285106e9feda0b6c480431326c06` | `README.md`, `tests/live_listing_snapshot.json` (`readme_sha256` only) |
| `bulk-pagespeed-checker` | `e54368804b1862980457ef2544064f86dbd8a17e` | `.actor/actor.json` (title, description), `README.md` |
| `podcast-transcriber` | `385d7cdae98f459b0241b73635db4e7f4f68da7d` | `README.md`, `tests/test_listing_rules.py` |

No `src/`, price, visibility, input, output or dataset schema change.

## 3. Per item
1. **ai-brand-mention-check free-sample line: PASS.** Description (283 characters, at most 300): "Is your brand named when people ask AI? Asks AI assistants buyer-style questions with web search on, and returns per question and engine: mentioned yes/no, rank, mention type, competitor count and sentiment. Free Apify plan: 1-question sample, not charged. Export CSV, Excel or JSON." README: "**Free Apify plan: 1-question sample.**" in the first paragraph under the title. Wording checked against `src/config.py` and `src/runner.py`: a free-plan run asks `FREE_SAMPLE_QUESTIONS = 1` question of the fixed `FREE_SAMPLE_ENGINE`, whatever engines were chosen, uncharged. The live text said "the first engine of the Engines list", which is right only for the default list, so the staged README says "one engine only (the first in the default Engines list, whatever you chose)", at the top and in the Limits line. No provider name (the actor's own provider-name test passes).
2. **bulk-pagespeed-checker title: PASS.** Title "Bulk PageSpeed & Core Web Vitals Checker for a List of URLs" (59 characters), README line 1 the same. Description (279): "Bulk PageSpeed and Core Web Vitals check for a list of URLs, as CSV. Paste page URLs and get Lighthouse category scores, lab metrics and, when Google has them, real-user Core Web Vitals for mobile and desktop, from the Google PageSpeed Insights API v5. Export CSV, Excel or JSON." ("official" dropped.) README line 3: "PageSpeed and Core Web Vitals for a list of page URLs, as CSV: paste the URLs ...". "every page in your sitemap" appears nowhere in the staged folder's title, description, SEO fields or README. The "From a sitemap to a CSV" section pointing to the Sitemap URL Extractor stays.
3. **Sample output table: PASS, all 5.** A Markdown table with dataset field names as columns sits between the first paragraph (which ends with a label saying what the rows are) and the **Returns** line. Values only from rows already in the repo:
   - ai-brand-mention-check (2 rows): the README's own "What a row looks like" example (Acme Tasks) and `cold-start-2026-12-16/ai-brand-mention-check/sample-output.json` (Example Co). No `engine` or URL column: the README's marketing text may name no provider and link no outside site.
   - bulk-domain-availability-checker (2 rows): the README example (`getexamplebrand.io`) and the cold-start sample row `taken-name.example`. The cold-start `getrentguitar.example` row was not used (bare `rentguitar` fails the real-domain lint).
   - domain-checkup-report (1 row): the README example (`parked-name.example`, age 6.27). Only one stored row exists (the cold-start row is the same domain with an older age), so the table has one row rather than a duplicate.
   - bulk-pagespeed-checker (1 row): the README example (`https://example.com/` mobile, field data FAST). The cold-start row is the same URL and strategy without field data, so it was left out to avoid two contradictory rows.
   - podcast-transcriber (2 rows): the README's real-run row (public-domain recording "Introduction") and the cold-start illustrative row (Example Show).
   `tests/test_trust_copy.py` matches every cell against those stored rows and fails on a changed value.
4. **First screen:** every staged README keeps the repo listing rules (first screen at most 16 lines with **Returns**, **Cost:** and the JSON input; Returns names real fields; ends with Permissions; no dollar amounts or banned claims), run on the staged copies.
5. **domain-checkup-report keep: PASS.** "Lines that are not a domain are never charged." kept. Staged README sha256 `414ead02ccc466553ffc0ea6cbf44b7f95867d130f10e86d655dbb83a50a6ff0` = staged `tests/live_listing_snapshot.json` `readme_sha256`; the snapshot's title, description and SEO fields unchanged. The live snapshot is untouched.
6. **Lints: PASS, with one named gap.** Real-domain lint: clean on all 5 copies (README and schemas). Claim words: no claim word that the live text does not already have. Free-plan disclosure: clean for ai-brand-mention-check (1, from the code) and bulk-pagespeed-checker (50). **podcast-transcriber** started from the live folder, which is still pre-fix: its free-plan disclosure fix (15 audio minutes in the input-schema description and README) is staged in `proposals/surface-fixes-2026-12-17/podcast-transcriber/` and not moved yet. This CR forbids touching that pack and any input-schema change, so the two podcast packs must be merged at the move. `test_trust_copy.py` names this exception and checks that the surface-fixes copy passes the lint; the exception ends when that stage is removed.
7. **podcast-transcriber own test:** its `test_listing_rules.py` compares the README with the bot draft (`docs/requests/podcast-transcriber/listing/`) and pins an 11-line first screen. The staged copy now reads the draft from `REPO_ROOT` (so it runs from a temporary copy) and takes out the one addition (label and table) before comparing; first screen 16 lines.

## 4. Results (observed counts)
- Each staged copy's full suite, run in a temporary copy with `REPO_ROOT` set (same counts as the live folders): ai-brand-mention-check **121 passed**, bulk-domain-availability-checker **18 passed**, domain-checkup-report **25 passed**, bulk-pagespeed-checker **36 passed**, podcast-transcriber **106 passed, 14 skipped** (`tests/live/`, need `LIVE_TESTS=1`).
- `apify-actors/tests`: **668 passed**, 0 failed (includes the new `test_trust_copy.py`, 31 tests; `test_surface_fixes.py`, `test_cold_start_pack.py`, `test_listing.py` unchanged and green).
- ruff 0.17.7 (`ruff check ai-visibility-check apify-actors`): clean.
- The CI per-actor loop (`apify-actors/*/` with a `tests/` folder) does not enter `proposals/`; the stage is not found by `*/.actor/actor.json` and `apify_changed.select` gives nothing for its paths.
- `npm run check-state`: ok. QA sandbox (`qa/run.sh`) not run: no live folder or code changed.

## 5. Placeholder domains
`getexamplebrand.io` and `example.com` were already in the live READMEs; `taken-name.example` and `parked-name.example` use the reserved `.example` TLD. Not re-checked by RDAP in this session (no network). The last RDAP check of `getexamplebrand.io` is the Architect's (18 Dec 00:58 IST, not registered, see `2026-12-17-apify-move-4-trees.md` section 4); Gavriel re-checks at move time.

## 6. Verdict
Staged content: **READY FOR RISK CLEAR** on the 5 staged tree hashes in section 2, with the podcast free-plan merge of section 3 item 6 open for the move. No move into live folders and no Apify push: that needs Risk & Review CLEAR on these hashes and Dvir's fresh yes per actor. Moving bulk-domain-availability-checker or domain-checkup-report onto `main` starts `apify-push`.

**Lessons:** a staged pack that starts from the live folder inherits any other pack's unmoved fixes as gaps; name the gap in the test, never wave it through.
