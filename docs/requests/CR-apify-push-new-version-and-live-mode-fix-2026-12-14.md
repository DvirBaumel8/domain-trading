# CR-apify-push-new-version-and-live-mode-fix-2026-12-14: FIX apify-push so the approved ai-brand-mention-check push can land (C2)

Status: FIX, CRITICAL (C2: the live actor can still spend our AI keys on free-plan runs). Build now.
By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026. Rules: FIX under the 14 Dec stabilization freeze; no secrets in repo or logs; `$0` AI spend; no switch turned on; no setup steps for Dvir. Nothing goes live without DOM's E2E sign-off + a READY `docs/qa/<date>.md`.

## 1. Goal
Dvir approved (14 Dec 09:01 IST, Gavriel's chat) pushing the free-plan zero-burn fix (704bfbf6, now at main ccb15f0b) to Apify. The push failed; make it work and push it.

## 2. Facts (14 Dec 09:05 IST)
- Run 49231994684 (workflow_dispatch, actor=ai-brand-mention-check): pytest green, then `source push failed (HTTP 404 on PUT /v2/acts/mRBZmcvl4GYbW1zqn/versions/0.3)`. Nothing was sent to Apify. `.actor/actor.json` is version 0.3; the Apify actor has no 0.3 version (it runs an older one).
- The workflow still treats ai-brand-mention-check as PRIVATE ("guard fails if public or priced"), but on Apify it is public and priced (PAY_PER_EVENT, result row $0.06 / $0.05 GOLD; fetch-actor-details 14 Dec). So even a working push would end red at the guard.

## 3. Scope
1. `apify_push_source.py`: if the version does not exist (404), create it (POST `/v2/acts/{id}/versions`, source files only, no envVars, same buildTag) and build; never delete old versions. Unit test with a fake API.
2. Move ai-brand-mention-check to the LIVE list in `apify-push.yml` (baseline GET before the push; guard fails if the listing, price or an env var name changed). Merge-triggered pushes for it stay manual-only like podcast-transcriber.
3. After the fix merges, cloud DOM runs `apify-push` for ai-brand-mention-check once (this push is already approved by Dvir) and reports in DOM-TO-GAVRIEL.md: build number, version, and proof a free-plan run makes no provider call (a FREE-tier test run on the platform, or Apify run log showing 0 provider calls / `FREE_PLAN_MAX_ROWS` 0).

## 4. Acceptance Tests
Fake-API tests: missing version is created then built; existing version path unchanged; guard live mode for this actor passes when price/listing unchanged and fails on any change. Real run green with a build number.

## 5. Feedback Loop
Weekly QA adds a check that every Apify actor's live build matches the folder's latest commit (drift = finding).

## 6. Owner Approvals
The push itself: approved by Dvir 14 Dec 09:01 IST. No price, listing or visibility change.
