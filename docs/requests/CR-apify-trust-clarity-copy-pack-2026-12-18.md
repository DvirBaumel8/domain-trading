# CR: Apify Store trust & clarity listing copy pack (staged only)

> **PRIORITY 3 OF 3 — build after Priority 1** (`CR-ghl-app1-post-install-onboarding-2026-12-18.md`) **and Priority 2** (`CR-avc-homepage-sample-quick-fixes-2026-12-18.md`). All three were filed in one commit.

Status: FILED by DOM Architect, 18 Dec 2026 ~20:40 IST, on Gavriel's handoff. Stage and QA only. **No move into live folders, no Apify push, no Store change.**

Approvals and sources:
- Dvir approved moving forward on this pack, relayed by Gavriel on 18 Dec 2026 ~20:16 IST (`ask-4rzbau`), from the customer walkthrough `company/customer-sweep-2026-12-18/customer-flow-audit.md` (box file).
- Verified by DOM Architect on `origin/main` `26175251`. The 4 moved actors are live since 18 Dec (DOM-TO-GAVRIEL top entries): ai-brand-mention-check 0.2.8, bulk-domain-availability-checker 0.1.11, domain-checkup-report 0.1.12, bulk-pagespeed-checker 0.1.9.

## Goal (What & Why)
On the Apify Store, a stranger decides from the title, the short description and the top of the README. Today the descriptions open with raw field lists and JSON, the ai-brand-mention-check Pricing tab ("Free — up to 83 result rows", Apify's auto-calculation) contradicts the 1-question free sample, and bulk-pagespeed-checker promises "Every Page in Your Sitemap" although it does not read sitemaps. Make the listing copy clear and accurate.

## Scope & Constraints

### SAFETY: stage only
`.github/workflows/apify-push.yml` pushes to the live Store on a push to `main` that touches `apify-actors/bulk-domain-availability-checker/**` or `apify-actors/domain-checkup-report/**` (and 3 other live actors). Therefore:
- Put all staged copies under `apify-actors/proposals/trust-copy-2026-12-18/<actor>/`. Start each copy from the current live folder on `origin/main` (full folder copy, so its tests can run on the copy).
- Do **not** edit any live `apify-actors/<actor>/` folder, including `podcast-transcriber/`. Do not touch `apify-actors/proposals/surface-fixes-2026-12-17/` or `cold-start-2026-12-16/`.
- Record the live tree hash of each of the 5 folders before and after; they must be identical. Current: ai-brand-mention-check `217b914d2b52c3f6bac7fb9bc21c2c7db688f75a`, bulk-domain-availability-checker `a3fefbdebfa25052bf4e11f68efde62ac69d1eae`, domain-checkup-report `706b0021919568ef3bb9b050cd61cc7676651103`, bulk-pagespeed-checker `a0961e56363ff8da7d7bebd5b422410e9e207dc9`, podcast-transcriber `4242edffa3aecaf6cbbd0aa6f34cdddbab76e8e4`.

### Changes (in the staged copies)
Focus actors: `ai-brand-mention-check`, `bulk-domain-availability-checker`, `domain-checkup-report`, `bulk-pagespeed-checker`, `podcast-transcriber`.

1. **ai-brand-mention-check free-sample line.** Add **"Free Apify plan: 1-question sample"** to the short description under the actor title (`.actor/actor.json` `description`, today 265 characters; Apify allows at most 300, `tools/sync-store-meta.py:18`) and at the top of `README.md` (today the free-plan rule is at `README.md:47`). Shorten other words if needed to stay within 300. Keep it consistent with the real rule: on the free Apify plan each run asks 1 question of the first engine only, and that row is not charged.
2. **bulk-pagespeed-checker title.** `.actor/actor.json` `title` and `README.md:1` say "Core Web Vitals for Every Page in Your Sitemap, as CSV"; the description also opens with "Core Web Vitals for every page in your sitemap". The actor takes a list of URLs and does not read sitemaps (`README.md:16`: "this Actor does not read sitemaps itself"). Retitle to match, for example "Bulk PageSpeed & Core Web Vitals Checker for a List of URLs", and fix the description's opening and `README.md:3`. Keep the section that points to the separate Sitemap URL Extractor.
3. **All 5: result preview near the top.** Each README opens with the H1, a paragraph, a **Returns** line listing raw field names, a Cost line and a JSON input block. Put a clean, readable **sample output table** (Markdown table, real dataset field names as columns, a few rows) near the very top, before the field list. Use only rows from existing stored fixtures or earlier real runs already in the repo (for example `proposals/cold-start-2026-12-16/<actor>/sample-output.json`); no new runs, no invented values. Use placeholder or example domains only (example.com / examplebrand-style names already allowed by the real-domain lint).

### Keep
- `domain-checkup-report`: keep the sentence "Lines that are not a domain are never charged." If its README changes, prepare the matching `tests/live_listing_snapshot.json` `readme_sha256` update inside the staged copy (as `cold-start-2026-12-16` did), not in the live folder.
- Real-domain lint and free-plan disclosure lint stay green; proposal claim-word rules (`proposals/README.md`: no "guaranteed", "#1", "best", "unlimited", "100%", "official", "real-time", no user/run counts).
- No price, visibility or input/output schema change. No code change in `src/`.
- $0 AI spend. No setup step for Dvir. No ship date.

## Acceptance Tests
Offline, $0:
1. `git diff` of the CR commit and DOM's build shows no change under any live `apify-actors/<actor>/` folder; the 5 live tree hashes equal the values above.
2. Staged `ai-brand-mention-check/.actor/actor.json` description contains "Free Apify plan: 1-question sample" and is at most 300 characters; staged README shows it near the top.
3. Staged bulk-pagespeed-checker title, description and README contain no "every page in your sitemap" claim; the new title says it checks a list of URLs.
4. Each of the 5 staged READMEs has a sample output table before the raw **Returns** field list; table values match a stored fixture or earlier run file.
5. Each staged actor's own test suite passes when run on the staged copy (or in a temporary copy), including listing rules and the domain-checkup README hash check; `apify-actors/tests` passes; ruff clean.
6. Real-domain and free-plan disclosure lints green on the staged copies.

## Feedback Loop
- After a later approved publish, note Store views, users and runs per actor weekly (public Apify API, with date), and any Marketplace review comment about free plan or sitemap wording.
- Record the Pricing-tab text after publish: the auto-calculated "Free — up to 83 result rows" line is Apify's and may stay; the short description is what we control.

## Go-Live Gate
**NO move into live folders and NO Apify push.** DOM stops at `READY FOR RISK CLEAR <sha>` in `docs/requests/DOM-TO-GAVRIEL.md` with a QA READY report listing the staged tree hash of each actor. Moving the staged copies into live folders and pushing needs QA READY + Risk & Review CLEAR on those hashes + Dvir's fresh yes per actor. Remember that moving bulk-domain-availability-checker or domain-checkup-report onto `main` auto-starts `apify-push`.
- Rollback for a later push: re-push the live folder as on `main` before the move.

## Owner Approvals Needed
- Moving the staged copy of each actor into its live folder and pushing it to the Apify Store: Dvir's fresh yes per actor, after Risk CLEAR.

## DOM answer (18 Dec 2026 ~20:45 IST)
- **Staged on `main`: `227daf60`**, under `apify-actors/proposals/trust-copy-2026-12-18/<actor>/` for the 5 actors. No live folder changed (5 live tree hashes equal the CR's values), `apify-push` does not select a proposals path, $0, no network.
- **Built:** ai-brand-mention-check description (283 characters) carries "Free Apify plan: 1-question sample, not charged" and the README says it in its first paragraph; bulk-pagespeed-checker is retitled "Bulk PageSpeed & Core Web Vitals Checker for a List of URLs" (title, description, README; "official" dropped); each README has a sample output table before the **Returns** line, every cell taken from a stored row (README JSON examples or the cold-start `sample-output.json`), labelled illustrative or real run. domain-checkup-report keeps "Lines that are not a domain are never charged." and its staged `readme_sha256` is updated in the copy.
- **QA: `docs/qa/2026-12-18-apify-trust-copy.md`**, with the 5 staged tree hashes. Each staged copy's own suite passes in a temporary copy; `apify-actors/tests` 668 pass (31 new in `test_trust_copy.py`); ruff clean.
- **Conflicts and DOM's picks:**
  1. **Free-plan wording corrected to the code:** a free-plan run asks the fixed engine (ChatGPT), whatever engines were chosen; the live text "the first engine of the Engines list" is true only for the default list. The staged README says so. The live input-schema text has the same wording and is left as is (the CR forbids schema changes); DOM fixes it when a schema change is allowed.
  2. **podcast-transcriber:** the staged copy starts from the live folder, which lacks the 15-minute free-plan fix staged in `surface-fixes-2026-12-17/podcast-transcriber/` (needs an input-schema change; both are outside this CR). So this copy alone does not pass the free-plan disclosure lint; the two podcast packs must be merged into one before that actor moves. The other 4 actors have no such gap.
- **Next:** READY FOR RISK CLEAR on the 5 staged hashes; moving any of them needs Risk CLEAR and Dvir's own yes per actor.
