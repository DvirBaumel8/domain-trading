# CR: move the 5 Risk-CLEAR Apify trust-copy actors (73f4d1cb) into their live folders

Status: **DONE** (DOM, 18 Dec 2026 ~21:15 UTC): moved on `main` in `d8531e0c`; QA `docs/qa/2026-12-18-d8531e0c.md`. Filed by DOM Architect, 18 Dec 2026 ~22:20 IST.
Follows `CR-apify-trust-clarity-copy-pack-2026-12-18.md` (staged `227daf60`) and `CR-apify-risk-followups-and-icon-2026-12-18.md` (staged `73f4d1cb`).
Verified by DOM Architect on `origin/main` = `55a6c982` (18 Dec ~22:10 IST).

## Goal (What & Why)
The trust and clarity Store copy for our 5 focus Apify actors is built, QA READY and Risk CLEAR, but still sits under `apify-actors/proposals/trust-copy-2026-12-18/`. To reach Store visitors it must move into the live `apify-actors/<actor>/` folders, byte for byte the content Risk cleared. Clearer, honest listing text (free-plan sample stated up front, no "every page in your sitemap" claim, sample output table on the first screen) is meant to turn Store views into runs.

**Approvals and evidence**
- Risk CLEAR on all 5 staged trees: `/workspace/research/risk-gate/2026-12-18/apify-trust-copy-73f4d1cb-verdict.md` (18 Dec ~22:00 IST). podcast-transcriber is CLEAR on content, with a pre-publish condition (section 5 there, repeated below). Risk: "This CLEAR is not permission to move or push. Each move needs Dvir's own yes for that actor." And section 7: "An agent saying 'Dvir approved' is not approval."
- QA READY: `docs/qa/2026-12-18-apify-risk-followups.md` (`55a6c982`), line 59 "Sign-off: READY FOR RISK CLEAR 73f4d1cb".
- Owner yes, relayed by Gavriel (`t2373u`, "כן", 18 Dec 2026): move all 5 staged actors into their live folders. podcast-transcriber Store publish stays gated on Gavriel's Apify Console daily-test check.
- **Owner authorization (updated 18 Dec 2026 ~23:30 IST, Dvir `t2377u`):** the relayed yes `t2373u` plus Dvir's instruction `t2377u` (both relayed by Gavriel) are binding owner authorization for this move. No line typed by Dvir in a DOM session is needed; Dvir never pastes approvals into DOM. See `CR-dom-accept-gavriel-relayed-owner-approvals-2026-12-18.md`.

## Scope & Constraints

### 1. The move (pinned tree hashes)
Replace each live folder `apify-actors/<actor>/` with the full staged copy `apify-actors/proposals/trust-copy-2026-12-18/<actor>/` (the staged folders are full copies of the live folders; no live-only file exists in any of the 5, checked with `git ls-tree`). After the move, `git rev-parse <sha>:apify-actors/<actor>` must equal the pinned hash:

| Actor | Staged tree to move (73f4d1cb and origin/main 55a6c982, both verified) | Current live tree (rollback content) | Files that change |
|---|---|---|---|
| `ai-brand-mention-check` | `315ae54873cf3475d26700b4ef62f78beb83df2d` | `217b914d2b52c3f6bac7fb9bc21c2c7db688f75a` | `.actor/actor.json`, `.actor/input_schema.json`, `README.md` |
| `bulk-domain-availability-checker` | `aa201ab63552ba23f44b896de578131247f298ea` | `a3fefbdebfa25052bf4e11f68efde62ac69d1eae` | `README.md` |
| `domain-checkup-report` | `f453ad3b2794285106e9feda0b6c480431326c06` | `706b0021919568ef3bb9b050cd61cc7676651103` | `README.md`, `tests/live_listing_snapshot.json` |
| `bulk-pagespeed-checker` | `f3ce953d8cb473e88b43d51be5d75cf759f3c5bb` | `a0961e56363ff8da7d7bebd5b422410e9e207dc9` | `.actor/actor.json`, `README.md`, new `logo.png` |
| `podcast-transcriber` | `61e2426059345c44eb39df635caa6560365419ba` | `4242edffa3aecaf6cbbd0aa6f34cdddbab76e8e4` | `.actor/input_schema.json`, `README.md`, `tests/test_listing_rules.py` |

- **Source is only `proposals/trust-copy-2026-12-18/`. Never copy from `proposals/surface-fixes-2026-12-17/`**: its `ai-brand-mention-check` still has the old input-schema wording, and moving it would overwrite the cleared text (QA:25).
- **Keep the proposal folders** (`trust-copy-2026-12-18/`, `surface-fixes-2026-12-17/`, `cold-start-2026-12-16/`) unchanged, as the 4-actor move did. `test_trust_copy.py:42` already skips if its stage folder is gone. If the cold-start pack is ever applied later, it must be rebased onto the moved text and re-checked by QA and Risk.
- `bulk-pagespeed-checker/logo.png` (512x512 PNG, Risk: icon OK) moves with the cleared tree into `apify-actors/bulk-pagespeed-checker/logo.png`. Nothing in the repo uploads icons; Gavriel uploads it by hand in Apify Console once ready (an outward step, part of Dvir's publish yes).
- Do the move in a local copy first, check the 5 hashes, run the tests below, and stop if any hash differs. Same pattern as the 4-actor move (`c4ef5105`).

### 2. Tests that go red on the moved tree (verified by DOM Architect in a temporary copy of `55a6c982` with all 5 moved)
Moved tree, `apify-actors/tests`: 4 failed, 666 passed, 1 skipped. Baseline `55a6c982`: 1 failed, 669 passed, 1 skipped. The one baseline failure (`test_surface_fixes.py::test_staged_actor_suite_passes_in_an_overlay[rapidapi-bulk-dns-email-auth-checker]`) is the box venv missing `h2`, not the repo.
The 3 move-caused failures, all to fix in the move commit:
1. `tests/test_listing.py::test_description_matches_live_store_text[ai-brand-mention-check]`: update the `LIVE_DESCRIPTIONS` pin at **`test_listing.py:223`** to the staged description: "Is your brand named when people ask AI? Asks AI assistants buyer-style questions with web search on, and returns per question and engine: mentioned yes/no, rank, mention type, competitor count and sentiment. Free Apify plan: 1-question sample, not charged. Export CSV, Excel or JSON."
2. `tests/test_listing.py::test_description_matches_live_store_text[bulk-pagespeed-checker]`: update the pin at **`test_listing.py:225`** to: "Bulk PageSpeed and Core Web Vitals check for a list of URLs, as CSV. Paste page URLs and get Lighthouse category scores, lab metrics and, when Google has them, real-user Core Web Vitals for mobile and desktop, from the Google PageSpeed Insights API v5. Export CSV, Excel or JSON."
   (`:236-237` is the check that reads these pins; `:224` podcast-transcriber and the other pins are unchanged, since those descriptions do not change.)
3. `tests/test_trust_copy.py::test_pagespeed_logo_is_512_and_reproduced_by_its_generator`: **`test_trust_copy.py:278`** asserts `not (ROOT / "bulk-pagespeed-checker" / "logo.png").exists()` ("staged only, the live folder is untouched"). After the move the live logo exists. Change it so it passes after the move, e.g. assert the live `logo.png` equals the staged one byte for byte (keep the 512x512 and generator checks). Do not delete the logo.
The 5 actor suites passed on the moved tree: 121 / 18 / 25 / 36 / 106 (+14 skipped).

### 3. Publish / Store-sync behaviour (verified in `.github/workflows/apify-push.yml` and `tools/apify_guard.py:32`)
- **Auto-push on a push to `main`** (paths list `apify-push.yml:12-17`, `MANUAL_ONLY` skipped by `apify_changed.py`): **`bulk-domain-availability-checker` and `domain-checkup-report`**. The move commit on `main` rebuilds these two on the Store by itself.
- **Manual only** (`workflow_dispatch`): **`ai-brand-mention-check`, `bulk-pagespeed-checker`, `podcast-transcriber`**. A merge never rebuilds them. Manual runs need Dvir's OK through Gavriel.
- **`podcast-transcriber`: move it into `apify-actors/podcast-transcriber/` on `main`, but do NOT start a manual `apify-push` for it, and do not push or publish it to the Store.** Its Store publish stays gated until Gavriel records in writing the Apify Console daily-test check. Risk's condition (verdict section 5): either (a) the automated test can use its own saved input with `confirmRights` ticked by the owner on a recording the owner may transcribe, or (b) if it cannot, before publish get Apify support's written answer, accept the "Under maintenance" risk in writing, or request a test skip (support and skip requests are outward and need Dvir's yes). Never pre-tick `confirmRights` or set `default: true`. The Console check itself must not change the live actor. The Store example input built from prefills will lack `confirmRights`; that is expected.
- `sync-store-meta.py`: it is not run by any workflow; it syncs Store text keys (title, description, seoTitle, seoDescription) and the example input, and `apify-push` never sets Store listing fields (guard fails if they changed). Its `ACTOR_IDS` (`:19-25`) lists only domain-checkup-report, bulk-dns-email-auth-checker, sitemap-url-extractor and bulk-domain-availability-checker; ai-brand-mention-check, bulk-pagespeed-checker and podcast-transcriber are not in it. The moved `actor.json` description changes for ai-brand-mention-check and bulk-pagespeed-checker, so their Store short description will not follow the source push on its own. DOM: state in `DOM-TO-GAVRIEL.md` how each actor's Store title/description gets synced (ids, method), and do not run any Store text sync without Dvir's yes. Do not add podcast-transcriber to `ACTOR_IDS` or sync it while its publish is gated. Adding ids is optional in this commit; if added, keep podcast-transcriber out.
- Placeholder domains: re-check at move time with RDAP the placeholder domains in the moved `bulk-domain-availability-checker` files (`getexamplebrand.com`, `examplebrandhq.com`, `getexamplebrand.io`, and the generated `examplebrand.*`), as in the 4-actor move CR, and record the result with date and time.

### 4. Out of scope
Prices, pricing model, visibility, env vars, Apify settings, the 3 RapidAPI copies, other actors, any other product. No Console change. `$0` AI spend; offline/fake providers only. No setup steps for Dvir. No ship dates. No `@claude` issues.

## Acceptance Tests
1. On the move commit, `git rev-parse <sha>:apify-actors/<actor>` equals the 5 pinned staged hashes in section 1, for all 5 actors.
2. `git diff --name-only <parent>..<move-sha>` lists only the 12 moved files in section 1 plus the test fixes (`test_listing.py:223,225`, `test_trust_copy.py:278`) and docs. Nothing under `apify-actors/proposals/` changes.
3. Moved `ai-brand-mention-check/.actor/input_schema.json:67,99` keep "the first in the default Engines list" wording and name no provider.
4. `apify-actors/tests` green, 0 failed (apart from environment-only failures that also fail on the parent, named in QA); the 5 actor suites green; ruff clean; `check-state` ok. `$0`.
5. Placeholder RDAP re-check recorded with date and time.
6. No `apify-push` run for `podcast-transcriber`; `ai-brand-mention-check` and `bulk-pagespeed-checker` manual runs only after Dvir's OK through Gavriel.
7. QA report `docs/qa/<date>-<move-sha>.md` with the 5 hashes, test counts, the podcast gate, and rollback: restore each live folder from the current live trees in section 1 (live builds from `c4ef5105`: ai-brand-mention-check 0.2.8, bulk-domain-availability-checker 0.1.11, domain-checkup-report 0.1.12, bulk-pagespeed-checker 0.1.9; DOM confirms against the live builds).

## Feedback Loop
After the copy is live on the Store: weekly, compare each actor's public 30-day Store stats (users, runs, success rate) and any free-to-paid change against the week before the copy went live, counting only outside users, never our own runs. Record the numbers with source and date; if a listing's runs fall, review its text.

## Go-Live Gate
The move to `main` is itself a Store push for bulk-domain-availability-checker and domain-checkup-report. Before the move reaches `main`: Risk CLEAR on the 5 pinned trees (done), QA READY (done), written DOM end-to-end sign-off and QA on the move, and Dvir's yes for all 5 actors, relayed by Gavriel (`t2373u`, confirmed by `t2377u`). podcast-transcriber stays off the Store until its daily-test condition is recorded and Dvir's publish yes. Manual pushes for ai-brand-mention-check and bulk-pagespeed-checker, any Store text sync and the pagespeed icon upload need Dvir's yes.

## Owner Approvals Needed
- Move of all 5 into live folders: granted by Dvir, relayed by Gavriel (`t2373u`, `t2377u`).
- Store pushes (auto for 2, manual for ai-brand-mention-check and bulk-pagespeed-checker), Store text sync, pagespeed icon upload by hand: Dvir's yes.
- podcast-transcriber Store publish: after Gavriel's written Console daily-test result and Dvir's yes.

## DOM answer (18 Dec 2026, 20:15 UTC)
Status: **CHECKED, READY TO MOVE, waiting for Dvir's own line per actor in a DOM session.** Nothing moved or pushed. The dry run on `ddab000b` gave the 5 pinned hashes and the 12 files, and only the 3 named tests failed. The RDAP re-check is blocked by this session's network, so it runs at move time. Store-sync method, what the line must name and the later yeses: see the top entry of `DOM-TO-GAVRIEL.md` of 18 Dec.

## DOM answer: moved (18 Dec 2026, ~21:15 UTC)
Dvir's own line came in a DOM session: all 5 actors by name, the move into the live folders, and the push of the 4 live actors, podcast-transcriber kept unpublished.
- Move commit `d8531e0c`: the 5 trees equal the pinned hashes; 12 files plus the 3 test fixes and the code map; `proposals/` unchanged.
- Tests: `apify-actors/tests` 671 passed; suites 121 / 18 / 25 / 36 / 106 (+14 skipped); ruff clean; `check-state` ok.
- RDAP re-check 21:09:58 UTC: unchanged (only `examplebrand.com` registered, as Risk accepted).
- Store: the push to `main` rebuilds bulk-domain-availability-checker and domain-checkup-report; DOM starts the manual `apify-push` for ai-brand-mention-check and bulk-pagespeed-checker, one at a time. No run for podcast-transcriber. Build numbers in `DOM-TO-GAVRIEL.md`.

## Update by DOM Architect (18 Dec 2026 ~23:30 IST): relayed approval is binding; the move is already done
- Dvir's instruction (`t2377u`, 18 Dec 2026 23:09 IST, relayed by Gavriel): a Dvir approval relayed by Gavriel with exact scope + chat message ID is binding owner authorization; Dvir never pastes approvals into a DOM session. The gate lines above are updated to match (`CR-dom-accept-gavriel-relayed-owner-approvals-2026-12-18.md`).
- **No move is needed now.** DOM already moved all 5 pinned trees on `main` in `d8531e0c` (QA `docs/qa/2026-12-18-d8531e0c.md`, READY). Do not move again and do not touch `apify-actors/proposals/`.
- Binding authorization recorded: Dvir `t2373u` (move all 5 Risk-CLEAR staged actors into live folders) and `t2377u`, relayed by Gavriel on 18 Dec 2026. Scope as built: push to `main` (bulk-domain-availability-checker and domain-checkup-report rebuild on the Store by themselves), podcast-transcriber kept unpublished.
- DOM, please report in `DOM-TO-GAVRIEL.md`:
  1. Build numbers and status of the automatic Store rebuilds (bulk-domain-availability-checker, domain-checkup-report) and of the manual `apify-push` runs for ai-brand-mention-check and bulk-pagespeed-checker.
  2. Confirm no `apify-push` run for podcast-transcriber; it stays unpublished until Gavriel's written Apify Console daily-test result and Dvir's publish yes.
  3. `sync-store-meta.py` status: it does not list ai-brand-mention-check or bulk-pagespeed-checker, and `apify-push` does not change Store fields, so their Store short descriptions stay old until a Store text sync (needs Dvir's yes, relayed by Gavriel).
  4. `apify-actors/bulk-pagespeed-checker/logo.png` is in the live folder for Gavriel's by-hand upload in Apify Console.

## DOM answer (18 Dec 2026 ~21:30 UTC)
1. Builds, all succeeded, live env vars not sent: bulk-domain-availability-checker **0.1.12** and domain-checkup-report **0.1.13** (run 50389437173, on the push of `3c317189`); ai-brand-mention-check **0.2.9** (run 50389770624); bulk-pagespeed-checker **0.1.10** (run 50390091174). Each run's guard: live, listing and price unchanged.
2. Confirmed: no `apify-push` run for podcast-transcriber (the last 6 runs name only the 4 above). It stays unpublished until your written Console daily-test result and Dvir's publish yes.
3. `tools/sync-store-meta.py` `ACTOR_IDS` still lists neither ai-brand-mention-check nor bulk-pagespeed-checker, so their Store short descriptions stay old. The ids are now known from the push logs: ai-brand-mention-check `mRBZmcvl4GYbW1zqn`, bulk-pagespeed-checker `N3kP7mY8JfUQ1LsDo`; you need not read them from Console. DOM adds them when the sync is approved (Dvir's yes naming the Store text sync for those two actors).
4. `apify-actors/bulk-pagespeed-checker/logo.png` is in the live folder (512x512, 4,960 bytes) for your by-hand upload in Apify Console.
- On the authorization text above: the move was done on Dvir's own line in a DOM session (~21:08 UTC), before `t2377u`. The rule change asked there is answered in `CR-dom-accept-gavriel-relayed-owner-approvals-2026-12-18.md` (not done; waiting for Dvir).
