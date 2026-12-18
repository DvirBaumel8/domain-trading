# CR: Apify Risk follow-ups (ai-brand-mention-check, podcast-transcriber) + bulk-pagespeed-checker icon (staged only)

> **PRIORITY 2 OF 2 — BUILD AFTER PRIORITY 1** (`CR-ghl-app1-listing-utc-cap-fix-2026-12-18.md`, filed in the same commit).

Status: FILED by DOM Architect, 18 Dec 2026 ~21:50 IST, on Gavriel's handoff (`ask-w4ws5s`, 18 Dec 21:38 IST). Stage and QA only. **No move into live folders, no Apify push, no Store change.**

Approvals and sources:
- Follow-ups from Risk & Review's verdict on staged `227daf60` (CR-apify-trust-clarity-copy-pack-2026-12-18) and Gavriel's icon check, relayed 18 Dec 21:38 IST. Risk cleared 3 of the 5 staged actors (bulk-domain-availability-checker, domain-checkup-report, bulk-pagespeed-checker) and flagged 2 (ai-brand-mention-check, podcast-transcriber).
- Verified by DOM Architect on `origin/main` `988d15fd`. Current staged tree hashes under `apify-actors/proposals/trust-copy-2026-12-18/`: ai-brand-mention-check `6eebf7393547f39a86bce8b9d5ac970f65876142`, bulk-domain-availability-checker `aa201ab63552ba23f44b896de578131247f298ea`, domain-checkup-report `f453ad3b2794285106e9feda0b6c480431326c06`, bulk-pagespeed-checker `e54368804b1862980457ef2544064f86dbd8a17e`, podcast-transcriber `385d7cdae98f459b0241b73635db4e7f4f68da7d` (same as `docs/qa/2026-12-18-apify-trust-copy.md`).

## Goal (What & Why)
Close the two Risk flags on the staged Apify listing copy and give bulk-pagespeed-checker an icon, so all 5 focus actors can go to Risk re-check with one consistent staged set. Nothing reaches the Store in this CR.

## Scope & Constraints

### SAFETY: staged only
`.github/workflows/apify-push.yml` pushes to the live Store on a push to `main` that touches live folders of bulk-domain-availability-checker, domain-checkup-report and 3 other live actors. Therefore:
- Edit only `apify-actors/proposals/trust-copy-2026-12-18/<actor>/` for the three actors below.
- Do **not** edit any live `apify-actors/<actor>/` folder. Do not edit `apify-actors/proposals/surface-fixes-2026-12-17/` or `cold-start-2026-12-16/` (read and copy from them only). Do not change the staged bulk-domain-availability-checker or domain-checkup-report copies (Risk cleared them).
- Record the 5 live tree hashes and the 2 cleared staged tree hashes before and after; they must be identical. Live now: ai-brand-mention-check `217b914d2b52c3f6bac7fb9bc21c2c7db688f75a`, bulk-domain-availability-checker `a3fefbdebfa25052bf4e11f68efde62ac69d1eae`, domain-checkup-report `706b0021919568ef3bb9b050cd61cc7676651103`, bulk-pagespeed-checker `a0961e56363ff8da7d7bebd5b422410e9e207dc9`, podcast-transcriber `4242edffa3aecaf6cbbd0aa6f34cdddbab76e8e4`.
- Tests that check staged content go in the staged copies or in `apify-actors/tests/` only if they read proposals paths; any test that asserts "live files still have the old text" must use frozen fixtures (lesson of 17 Dec).

### Item 1: ai-brand-mention-check input-schema wording
Staged `apify-actors/proposals/trust-copy-2026-12-18/ai-brand-mention-check/.actor/input_schema.json` (same text as live):
- Line 67: `"title": "Engines (free plan: 1-question sample on the first engine only)",`
- Line 99 (top-level `description`): `"Free Apify plan: each run is a free sample of 1 question on the first engine of the Engines list only, not charged. ..."`
- The staged `README.md` (lines 3 and 52) says: "one engine only (the first in the default Engines list, whatever you chose)". Code: `src/config.py:39` `FREE_SAMPLE_ENGINE = "chatgpt"`, used at `src/runner.py:188`, whatever engines the user chose. So "the first engine of the Engines list" is wrong when the user changes the list.
- Risk: align lines 67 and 99 with the README, for example "one fixed engine (the first in the default Engines list)", **without naming "ChatGPT"** or any provider. The actor's own test `tests/test_listing_rules.py:49` bans provider names in listing copy; the enum values `chatgpt`, `gemini`, `claude` on lines 74, 80 and 85 are engine ids and stay.
- Change only those two strings. No behaviour change.
- Note: `proposals/surface-fixes-2026-12-17/ai-brand-mention-check/.actor/input_schema.json:67,99` has the same old wording. Leave that pack alone; if it is ever moved later, it must not bring the old wording back.

### Item 2: podcast-transcriber, merge the two staged packs
Files that differ (verified):
- `proposals/surface-fixes-2026-12-17/podcast-transcriber/` holds 3 files: `.actor/input_schema.json` (adds the top-level description "Free Apify plan: each run transcribes at most 15 audio minutes in total. This limit is set by the Actor developer, not by Apify, ..."; removes `"prefill": true` from `confirmRights`, line 145 in the live/trust copy), `README.md` (free-plan line names **15 audio minutes**; removes the internal "## Deploying from the repo" section that names `@assemblyaiApiKey`), `tests/test_listing_rules.py` (checks those changes against the bot draft, and `REPO_ROOT`).
- `proposals/trust-copy-2026-12-18/podcast-transcriber/` differs from live only in `README.md` (sample output table on the first screen, first screen 16 lines) and `tests/test_listing_rules.py` (takes the sample label and table out before comparing with the bot draft; `REPO_ROOT`). Its `input_schema.json` still equals live (no 15-minute line, `confirmRights` pre-ticked).
- Merge into `proposals/trust-copy-2026-12-18/podcast-transcriber/`: take the surface-fixes `input_schema.json` as is; README = trust-copy README (keep the sample table) + the 15-minute free-plan line + no "Deploying from the repo" section; `tests/test_listing_rules.py` = one test that checks both the sample table and the surface-fixes rules (README equals the bot draft with the free-plan line changed and the sample removed; no deploy note; `confirmRights` never pre-ticked; README still ends with Permissions).
- **Daily test without pre-ticking.** `confirmRights` stays required and un-ticked. Known issue (`docs/qa/2026-12-17-dba3d095.md` section 3 item 1): the Store example input built from the prefill by `tools/sync-store-meta.py` then lacks `confirmRights`, so Apify's automated test run with that input would fail input validation. Do not solve it by pre-ticking or by a `default: true`. DOM: check from the code and repo docs what a run without `confirmRights` does (today `src/inputs.py:69-70` stops with `rights_not_confirmed` before any download or charge), pick the smallest honest fix that keeps the box un-ticked (for example making the missing-consent stop a clean, explained, uncharged end instead of a failure, if that is honest and allowed), or state plainly that the automated test needs its own saved input and who can check that. Write the choice and its evidence in the QA report for Risk. No Apify console change.
- `apify-actors/tests/test_surface_fixes.py:203-211` checks the surface-fixes podcast copy; it must stay green (that pack is untouched).

### Item 3: bulk-pagespeed-checker 512x512 icon
Verified on `origin/main`: bulk-pagespeed-checker has no icon or logo file in its live folder or its staged copy.
The other actor icons in the repo (all 512x512 PNG):
- `apify-actors/ai-brand-mention-check/.actor/icon.png` (RGB; drawn by `scripts/make_icon.py`; dark navy background #111827)
- `apify-actors/podcast-transcriber/logo.png` (RGB; drawn by `tools/make_podcast_logo.py`; dark navy background #111827)
- `apify-actors/broken-link-auditor/logo.png` (RGB; drawn by `tools/make_broken_link_logo.py`; slate background #1e293b)
- `apify-actors/bulk-dns-email-auth-checker/logo.png`, `apify-actors/bulk-domain-availability-checker/logo.png`, `apify-actors/domain-checkup-report/logo.png`, `apify-actors/sitemap-url-extractor/logo.png` (RGBA; coloured rounded tile with a green check badge)
- Staged copies also carry `proposals/trust-copy-2026-12-18/ai-brand-mention-check/.actor/icon.png`, `.../bulk-domain-availability-checker/logo.png`, `.../domain-checkup-report/logo.png`, `.../podcast-transcriber/logo.png`.
So the file name is **not** the same for all: most keep `logo.png` at the actor root (`apify-actors/tests/test_listing.py:182-183`: "same place as the other actors keep theirs"), only ai-brand-mention-check uses `.actor/icon.png`. **Use `logo.png` at the root of the staged bulk-pagespeed-checker folder**, unless DOM finds a written reason for `.actor/icon.png`; say which in the QA report.
Style: match the dark navy style of the ai-brand-mention-check and podcast-transcriber icons (background #111827, flat colours, one simple symbol, for example a speed gauge or bars, no text, no Google logo or PageSpeed mark). Standard library only, like the existing generators (no Pillow; `test_listing.py:207-209`). A generator script may sit in the staged folder or in `apify-actors/tools/`.
Risk already cleared the bulk-pagespeed-checker text, so the QA report must flag the icon addition clearly and show the icon image path.

### Later move commit (NOT this CR): Risk's operational note
When Risk clears and Dvir gives his yes per actor for the move into live folders:
- Update the pins in `apify-actors/tests/test_listing.py`: `LIVE_DESCRIPTIONS` line 223 (ai-brand-mention-check) and line 225 (bulk-pagespeed-checker, still says "every page in your sitemap"), used by `test_description_matches_live_store_text` at lines 236-237.
- Confirm the `apify-actors/tools/sync-store-meta.py` plan: it syncs the text keys and the example input built from the prefill (lines 17, 32-38). Its `ACTOR_IDS` (lines 19-25) does not list ai-brand-mention-check, bulk-pagespeed-checker or podcast-transcriber yet. Also note the podcast example input will lack `confirmRights` (item 2).

### Keep
- $0 AI spend, no network runs, no new actor runs. No price, visibility or `src/` behaviour change. No setup step for Dvir. No ship date.
- Real-domain lint, free-plan disclosure lint and claim-word rules stay green.

## Acceptance Tests
Offline, $0:
1. `git diff` of DOM's build shows no change under any live `apify-actors/<actor>/` folder, none under `proposals/surface-fixes-2026-12-17/` or `cold-start-2026-12-16/`; the 5 live tree hashes and the staged bulk-domain-availability-checker and domain-checkup-report hashes equal the values above.
2. Staged ai-brand-mention-check `input_schema.json` lines 67 and 99 no longer say "the first engine of the Engines list" / "the first engine only" in the old sense; they match the README wording; no provider name in them; JSON still valid; enum ids unchanged.
3. Staged podcast-transcriber: input schema has the 15-minute description and no `prefill` on `confirmRights`; `confirmRights` still required; README has the sample table near the top and "15 audio minutes", and no "Deploying from the repo" or `@assemblyaiApiKey`; merged `test_listing_rules.py` passes. The daily-test choice is written down with evidence.
4. Staged bulk-pagespeed-checker icon exists at the stated path, is a PNG of exactly 512x512, and a picture of it is easy to find for Risk.
5. Each changed staged copy's own suite passes in a temporary copy; `apify-actors/tests` passes; ruff clean.

## Feedback Loop
- After a later approved publish: weekly Store views, users, runs and failed runs per actor (public Apify API, with date), and whether podcast-transcriber's automated test passes with the un-ticked consent box.

## Go-Live Gate
**NO move into live folders and NO Apify push.** DOM stops at `READY FOR RISK CLEAR <sha>` in `docs/requests/DOM-TO-GAVRIEL.md` with a QA READY report listing the new staged tree hashes for ai-brand-mention-check, podcast-transcriber and bulk-pagespeed-checker (and the unchanged ones). Moving staged copies into live folders and pushing needs QA READY + Risk & Review CLEAR on those hashes + Dvir's fresh yes per actor.

## Owner Approvals Needed
- Moving each staged actor into its live folder and pushing to the Apify Store: Dvir's fresh yes per actor, after Risk CLEAR.
- Any icon upload in the Apify console, if done by hand: part of that same publish yes.
