# QA 2026-12-18: CR-apify-risk-followups-and-icon-2026-12-18, staged copies only (not pushed)

DOM's check of the build `73f4d1cb5c74d195f05fa07490406dce40d88293` on top of `dd7697fa`. Edits only under `apify-actors/proposals/trust-copy-2026-12-18/` (ai-brand-mention-check, podcast-transcriber, bulk-pagespeed-checker), plus the repo test `apify-actors/tests/test_trust_copy.py`, the new generator `apify-actors/tools/make_pagespeed_logo.py` and the code map. No live actor folder changed, nothing under `proposals/surface-fixes-2026-12-17/` or `cold-start-2026-12-16/` changed, `apify_changed.select` on the changed paths gives `[]`, nothing reached Apify, no run, no network, $0.

## 1. Tree hashes (acceptance 1)
`git rev-parse <commit>:<path>`, before (`dd7697fa`) and after (`73f4d1cb`).

| Folder | Before | After |
|---|---|---|
| live `ai-brand-mention-check` | `217b914d2b52c3f6bac7fb9bc21c2c7db688f75a` | same |
| live `bulk-domain-availability-checker` | `a3fefbdebfa25052bf4e11f68efde62ac69d1eae` | same |
| live `domain-checkup-report` | `706b0021919568ef3bb9b050cd61cc7676651103` | same |
| live `bulk-pagespeed-checker` | `a0961e56363ff8da7d7bebd5b422410e9e207dc9` | same |
| live `podcast-transcriber` | `4242edffa3aecaf6cbbd0aa6f34cdddbab76e8e4` | same |
| staged `bulk-domain-availability-checker` (cleared) | `aa201ab63552ba23f44b896de578131247f298ea` | same |
| staged `domain-checkup-report` (cleared) | `f453ad3b2794285106e9feda0b6c480431326c06` | same |
| **staged `ai-brand-mention-check`** | `6eebf7393547f39a86bce8b9d5ac970f65876142` | **`315ae54873cf3475d26700b4ef62f78beb83df2d`** |
| **staged `podcast-transcriber`** | `385d7cdae98f459b0241b73635db4e7f4f68da7d` | **`61e2426059345c44eb39df635caa6560365419ba`** |
| **staged `bulk-pagespeed-checker`** | `e54368804b1862980457ef2544064f86dbd8a17e` | **`f3ce953d8cb473e88b43d51be5d75cf759f3c5bb`** (icon added) |

## 2. Item 1: ai-brand-mention-check input-schema wording (acceptance 2)
Only two strings in the staged `.actor/input_schema.json` changed:
- Engines title: "Engines (free plan: 1-question sample on one fixed engine, the first in the default list)".
- Top description: "Free Apify plan: each run is a free sample of 1 question on one fixed engine only (the first in the default Engines list, whatever you chose), not charged. ..." (the README's own words, lines 3 and 52).
No provider name in either; enum ids `chatgpt`, `gemini`, `claude` unchanged; JSON valid. Code unchanged (`src/config.py` `FREE_SAMPLE_ENGINE`). `proposals/surface-fixes-2026-12-17/` still has the old wording and was left alone: if that pack is ever moved for this actor, it must not overwrite this text.

## 3. Item 2: podcast-transcriber merged (acceptance 3)
- `.actor/input_schema.json` = the surface-fixes copy, byte for byte: top description names 15 audio minutes; `confirmRights` required, no `prefill`, no `default`.
- `README.md` = the trust-copy README (sample table on the first screen, 16 lines) + the "**15 audio minutes**" free-plan line + no "Deploying from the repo" section and no `@assemblyaiApiKey`; still ends with Permissions.
- `tests/test_listing_rules.py`: one test checks both: README with the sample taken out equals the bot draft with only the free-plan line changed; no deploy note; ends with Permissions; `confirmRights` never pre-ticked; the 15-minute line in the schema.
- `apify-actors/tests/test_surface_fixes.py` (checks the surface-fixes pack, untouched) stays green.

**Daily test without pre-ticking: DOM's choice is no code change; the automated test needs its own saved input.**
Evidence:
- `confirmRights` is in the schema's `required` list. Apify checks the input against the schema before a run starts, so an input without it is refused by the platform and our code never runs. A code change (for example a clean, uncharged stop at `src/inputs.py:69-70`) therefore cannot fix the automated test.
- The only code-side route would be to drop `confirmRights` from `required` and end a missing-consent run as "succeeded" with no rows. DOM rejects it: it weakens the consent gate to a code check only, and a "success" with nothing transcribed would be a test that passes without testing anything. Pre-ticking or `default: true` is ruled out by the CR.
- Today a run that does reach the code without the box ends at once with `rights_not_confirmed` ("Tick 'confirmRights' ..."), before any download, engine call or charge (`src/runner.py:305-309`, `src/main.py` `Actor.fail`).
- So: the Store example input built by `tools/sync-store-meta.py` will lack `confirmRights` (podcast-transcriber is not in its `ACTOR_IDS` yet). Whether Apify's automated test can use a separate saved input (with `confirmRights: true` set by the owner, on a recording the owner may transcribe, such as the public-domain LibriVox file in the README sample) is an Apify console question: **Gavriel checks it in the console** at publish time, as part of Dvir's publish yes. If it cannot, the automated test fails for this actor by design, and Risk should accept that.

## 4. Item 3: bulk-pagespeed-checker icon (acceptance 4) — NEW FILE, flagged for Risk
- **Path: `apify-actors/proposals/trust-copy-2026-12-18/bulk-pagespeed-checker/logo.png`** (this is the picture to look at). PNG, RGB, exactly 512x512.
- `logo.png` at the actor root, like 7 of the 8 actor icons; `.actor/icon.png` is only ai-brand-mention-check's own choice (no written reason found for it), and `tests/test_listing.py` says "same place as the other actors keep theirs".
- Drawing: dark navy background #111827 (like ai-brand-mention-check and podcast-transcriber), a speed gauge in three flat zones (red, amber, green) with a white needle in the green zone. No text, no Google or PageSpeed mark.
- Generator `apify-actors/tools/make_pagespeed_logo.py` (standard library only, no Pillow); a test checks it reproduces the committed file byte for byte and that the live folder has no logo yet.
- Risk already cleared this actor's text; the icon is the only change to its staged copy, so its staged hash changed.

## 5. Results (acceptance 5)
- `apify-actors/tests`: **671 passed** (668 before + 3 new), 0 failed. `ruff check ai-visibility-check apify-actors`: clean.
- Each changed staged copy's full suite in a temporary copy (`REPO_ROOT` set): ai-brand-mention-check **121 passed**; podcast-transcriber **106 passed, 14 skipped** (ffmpeg live tests); bulk-pagespeed-checker **36 passed**.
- Domain API: 502 tests, `tsc`, build, `check-state` ok.
- QA sandbox not run: no served page or running code changed (staged text, one PNG and a test).

## 6. For the later move commit (not this CR)
Risk's note stands: update `LIVE_DESCRIPTIONS` in `apify-actors/tests/test_listing.py` (ai-brand-mention-check, bulk-pagespeed-checker), add the three actors to `tools/sync-store-meta.py` `ACTOR_IDS` with their ids, and copy `logo.png` into the live bulk-pagespeed-checker folder (the generator's default path then moves too). Moving bulk-pagespeed-checker, ai-brand-mention-check or podcast-transcriber is a manual `apify-push`; the other two rebuild on merge.

## 7. Verdict
Apify: staged only, ready for Risk re-check. Other products: unchanged.

Sign-off: READY FOR RISK CLEAR 73f4d1cb5c74d195f05fa07490406dce40d88293
