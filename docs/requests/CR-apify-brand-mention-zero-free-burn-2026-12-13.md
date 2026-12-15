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

## DOM answer (13 Dec 2026)

Built on `main`, code only. Nothing is pushed to Apify.

- **What changed.** A run by a user who is not on a paid Apify plan (`APIFY_USER_IS_PAYING` is not `"1"`) now stops before any provider call. It ends with: "This Actor needs a paid Apify plan: every question is sent to live AI engines, and each answer costs money to produce. No question was asked." No row is pushed and no result is charged. DOM used both options of the CR together: `FREE_PLAN_MAX_ROWS` now defaults to 0, and a run allowed 0 rows stops with that message (`src/config.py`, `src/runner.py`). The owner can still raise the number as an Actor environment variable. Apify users cannot set it.
- **Kept as before.** Paying runs keep 60 rows and the `Spend(max_provider_cost())` guard. Local fake mode (`USE_FAKE_PROVIDERS=1`) keeps 6 free-plan rows.
- **Weekly QA.** The sandbox does not run in fake mode. It runs against the QA fake server, unpaid. So `qa/env/actors.env` now sets `FREE_PLAN_MAX_ROWS=6`, and `test_actor_run[ai-brand-mention-check]` still gets its rows at $0. Only this actor reads that variable.
- **Tests.** There are 4 new tests: a free plan (unset, `""`, `"0"`, `"true"`) makes zero provider calls and pushes nothing, with the paid-plan message; a bad or negative override still makes zero calls; a paying run is unchanged and keeps the spend guard; and fake mode keeps 6 rows while non-fake mode has 0. The old free-plan cap test now sets the override itself. The actor's suite passes 84 of 84 and the repo-level `apify-actors/tests` pass 446 of 446. The version is now `0.3` (CHANGELOG, compat snapshot), and the README says the actor needs a paid plan.
- **One fact to check.** This repo records `ai-brand-mention-check` as **private and unpriced**: the PRIVATE list in `apify-push.yml` has a guard that fails if it is public or priced, and the CHANGELOG says "Private and unpublished". The CR says it is public on the Store. A merge to `main` does **not** rebuild it, because it is not a live auto-built actor and only a manual push updates it. If it really is public on the Store, that was done by hand outside this repo, and the next manual push guard will fail on it. Please check its Store status in your browser and tell DOM which is true. The fix reaches Apify only on Dvir's manual push batch, as your CR says.

Nothing needs Dvir now. Later he needs to say yes to the manual push of this actor.

## Amendment 1 (15 Dec 2026, readiness audit): Store-status question answered
The open question about the Store status is answered: the actor is public and priced on the Apify Store (see Amendment 1 in `CR-apify-push-new-version-and-live-mode-fix-2026-12-14.md`). Nothing more to check or ask.
