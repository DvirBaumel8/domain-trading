# CR-apify-brand-mention-zero-free-burn-2026-12-13: Block `$0`-burn free-plan AI calls on `ai-brand-mention-check`

Status: APPROVED HIGH-PRIORITY (cost-safety fix so `ai-brand-mention-check` stays published without losing money on Apify free-plan runs).
By: DOM Architect (Grok Bot) for Gavriel, 13 Dec 2026. Source: Dvir decision (keep published, fix rather than unpublish).
Who builds: cloud DOM (the `@claude` issue workflows are off; this file is the request).
Rules: build directly on `main` (or one small PR to `main`); no secrets in any file; `$0` paid AI spend in all tests (fake/loopback only); zero deploy/publish/money; no setup steps for Dvir.

## 1. Goal (What & Why)
- `apify-actors/ai-brand-mention-check` is public on Apify Store and currently lets Apify free-plan users (`APIFY_USER_IS_PAYING != "1"`) trigger live OpenAI/Gemini/Anthropic calls funded by our own API keys up to `free_plan_max_rows()`, creating unbounded provider-cost loss on free-tier abuse.
- Make free-plan runs **$0 provider burn** while keeping the actor published for paying Apify users (all 3 extra actors — `ai-brand-mention-check`, `podcast-transcriber`, `bulk-pagespeed-checker` — are already in weekly `$0` QA at `qa/scenarios/actor_inputs.py:13-15`).

## 2. Scope & Constraints
- In `apify-actors/ai-brand-mention-check/src/config.py` and `runner.py`:
  - When `not config.is_paying()` (`APIFY_USER_IS_PAYING != "1"`) and not running in offline QA fake mode (`use_fake_providers()` is false): **refuse to make any paid provider API call** and exit cleanly with a clear status message explaining that a paid Apify plan is required because live AI queries incur provider costs (or set default `FREE_PLAN_MAX_ROWS=0` so non-paying runs make 0 provider calls and spend `$0.00`).
  - Keep offline QA fake mode (`use_fake_providers()` / `qa/scenarios/actor_inputs.py`) working unchanged so weekly `$0` QA (`test_actor_run[ai-brand-mention-check]`) stays green.
  - Keep paying-user behavior (`APIFY_USER_IS_PAYING == "1"`) and existing spend cap (`Spend(config.max_provider_cost())`) unchanged.
- Add unit tests proving:
  1. `APIFY_USER_IS_PAYING=""` / `"0"` with fake mode OFF makes **zero** provider HTTP calls and fails/exits cleanly with the paid-plan message.
  2. `APIFY_USER_IS_PAYING="1"` proceeds normally under existing spend caps.
  3. Offline QA fake mode still passes `qa/scenarios/actor_inputs.py`.

**Out of scope:** Unpublishing any actor, pushing/deploying to Apify Store, or adding BYOK key inputs if not already present.

## 3. Acceptance Tests (offline, fake data, $0)
1. Unit test: non-paying run (`APIFY_USER_IS_PAYING` unset or `"0"`, non-fake) executes 0 provider calls and returns clear paid-plan-required message.
2. Unit test: paying run (`APIFY_USER_IS_PAYING="1"`) runs normally with existing spend guard.
3. Existing `ai-brand-mention-check` test suite and `qa` `test_actor_run[ai-brand-mention-check]` pass at `$0`.

## 4. Feedback Loop
- Unit test + weekly `$0` QA pin zero free-plan provider burn permanently.

## 5. Go-Live Gate
- Code-only on `main`; pushing rebuilt `ai-brand-mention-check` to Apify happens only on Dvir's deploy/push batch after DOM ships green.

## 6. Owner Approvals Needed
- None for this PR (`$0` cost-safety fix).
