# CR: ai-brand-mention-check - free-plan runs should end cleanly, not as FAILED

Status: PROPOSED by Gavriel, 17 Dec 2026 12:35 IST. Build and test only; no push to Apify until Dvir's yes naming this actor.

## Goal (What & Why)
On 16 Dec 2026 09:47 IST the first outside user in 30 days ran `ai-brand-mention-check`, and the run FAILED (Apify API `/v2/acts/<id>` stats, publicActorRunStats30Days: FAILED 1, SUCCEEDED 0, read 17 Dec 12:30 IST). We cannot read another user's run log, so the cause is not proven. Hunch to verify: the user was on the free plan. By design since CR-apify-brand-mention-zero-free-burn-2026-12-13, a free-plan run makes 0 AI calls and then calls `Actor.fail(PAID_PLAN_MESSAGE)` (`src/runner.py` returns False at `cap == 0`; `src/main.py` line 52-53). So every free-plan trier sees a red FAILED run, which reads as a broken tool, and failed runs count against the actor in Store quality signals.

We keep the $0 free-plan spend. We only change how that run ends and what the user sees.

## Scope & Constraints
- When the free-plan cap is 0 (no provider call), the run ends with status SUCCEEDED (not `Actor.fail`), status message = the paid-plan message, plus a short line on what a paid run returns.
- Push exactly one NON-charged dataset row (no `charged_event_name`) that explains: no question was asked, why (live AI answers cost money), what a paid run returns (one row per question x engine with mention / position / snippet), and the price per result read from pricing at run time (or omitted if unavailable). Also write SUMMARY with `reason: "paid_plan_required"`.
- No change to paying runs, spend guards, charge events, pricing, input schema, or the 0-provider-call rule on the free plan.
- Invalid input, budget cap, timeout and provider errors keep failing as today.
- Tests are offline/fake only; $0 AI spend.
- Out of scope: giving free users any real AI answer; any Store listing text change (separate weekly listing change).

## Acceptance Tests (offline)
1. Free plan (APIFY_USER_IS_PAYING unset, "", "0"), fake mode off: zero provider HTTP calls, run returns ok=True, exactly one dataset row pushed with no charge event, SUMMARY.reason == "paid_plan_required", status message contains the paid-plan message.
2. The explanation row contains no real third-party domain or brand (README/real-domain lint rule from INC-2026-12-16-03 applies).
3. Paying run: behavior and charges identical to current tests.
4. Invalid input still fails (unchanged).
5. Whole actor suite and repo `apify-actors/tests` pass.

## Feedback Loop
The daily Apify usage report already reads publicActorRunStats30Days. After a push, track per day: outside runs, how many end on the paid-plan row (SUMMARY.reason), and how many outside users later run on a paid plan. Day-30 check: if free-plan triers > 0 and paid outside runs = 0, Product proposes a listing or pricing change; day-60 with 0 paid runs, Revenue reviews whether to keep the actor public.

## Go-Live Gate
Manual-push actor. Ships only after DOM end-to-end sign-off, a clean QA report (docs/qa/<date>.md) naming the SHA, Risk & Review CLEAR, and Dvir's own yes naming `ai-brand-mention-check`.

## Owner Approvals Needed
- Dvir's yes for the manual Apify push of this actor (counts as that actor's weekly listing change).

## DOM answer (17 Dec 2026): built on `main`, not pushed to Apify

No conflict with the founder rules: no new spend (still 0 provider calls on the free plan), no charge, no price change, and "never charge a failed or unknown row" holds because the note row is pushed without a charge event. Built as asked, in `src/runner.py` and `src/config.py` (`src/main.py` needs no change: an ok run already ends with the status message).
- **The row.** One uncharged row with the same fields as every other row, so it fits the dataset schema and the table view: `status: "skipped"`, `errorCode: "paid_plan_required"`, `engine` and `model` `"none"`, `promptIndex: 0`, `prompt` "No question was asked (free Apify plan).", and `answerText` = the paid-plan message, what a paid run returns (one row per question and engine: named or not, position in the list, start of the answer), the price per result read from the platform at run time (left out when unknown) and "This row is not charged." The user's own brand and domain stay in it, as in every row; the text itself names no third-party brand, domain or AI provider.
- **SUMMARY** is the usual summary with zero rows, plus `reason: "paid_plan_required"` and the paid-plan message as its one warning.
- **Unchanged:** invalid input fails as before (checked before the plan); paying runs, charge events, spend guard, pricing check, input schema, `FREE_PLAN_MAX_ROWS` and fake mode. The schema descriptions of `status`, `errorCode`, `engine` and `promptIndex` name the new values.
- **Tests (offline, $0):** `tests/test_runs.py` (free plan with APIFY_USER_IS_PAYING unset, "", "0", "true": ok, no provider call, one uncharged row, SUMMARY reason, status message; price shown when known and left out when not; no real domain, brand or provider name in the row text; invalid input still fails) and `tests/test_listing_rules.py` (the note row validates against the dataset schema). Actor suite 96 passed, repo `apify-actors/tests` 617 passed, ruff clean.
- **Not changed:** the README line "the run stops before asking anything, with a message" is still true, so the listing text is left for your weekly listing change, as the CR says.

Go-live: manual-push actor, so nothing reaches Apify on this merge. It ships with the next push batch after a QA report naming the SHA, Risk & Review CLEAR, and Dvir's own yes naming `ai-brand-mention-check` (that line must name the actor and the push).
