# Changelog

## Unreleased
- Paid Apify plans only (26 Dec 2026): the free 1-question sample ended. A free-plan run asks nothing and returns one uncharged note row.
- Text only (26 Dec 2026): title, description and SEO title use the words people search for. No behaviour change.

## 0.1.0 (actor.json version `0.1`; Apify needs MAJOR.MINOR)
- First version (CR-134). Private and unpublished. No price is set in the repo (pay-per-event `result`, set on Apify).
- Asks ChatGPT, Gemini and Claude with web search on; mention yes/no by plain text matching; competitors and rank by a small extractor model with a simple list parser as fallback; `SUMMARY` record in the key-value store.

## 0.2.0 (actor.json version `0.2`)
- No grounded or cited text is exported: `snippet`, `citedUrls`, `answerText` and competitor names are gone; `competitorCount` is added; `topCompetitors` is gone from `SUMMARY`. `includeAnswerText` is ignored.
- Listing and marketing copy no longer name the AI providers.
- Spend-guard tests now prove that no provider call follows a reached limit. `scripts/live_smoke.py` is a manual one-call check, never run in CI.

## 0.3.0 (actor.json version `0.3`)
- Free-plan runs make no provider call (CR-apify-brand-mention-zero-free-burn-2026-12-13): `FREE_PLAN_MAX_ROWS` now defaults to 0, and a run with 0 rows allowed stops before any call with a paid-plan message. The owner can still raise it as an Actor environment variable; local fake mode (`USE_FAKE_PROVIDERS=1`) keeps 6. Paying runs and the spend guard are unchanged.

## Unreleased (actor.json version `0.2`; not pushed, goes with a Dvir-approved push batch)
- actor.json version is `0.2` again (CR-pass1-sweep S6): Apify has no version 0.3, so every push went into 0.2 (builds 0.2.6 to 0.2.9) while the repo said `0.3`. The label now matches the builds; nothing else changes.
- Customer-eye pass 2 (CR-pass2-customer-eye-fixes-2026-12-19): the short description and the README's first paragraph say "Free Apify plan: 1 answer only (1 question, 1 engine), not charged."; the README adds the Starter-plan reference price and says the Store "from" price is the cheapest tier; the free-plan caveat moved from the Engines field title into its description; "small, low-cost models" is gone from the README, the input form and the run summary notes ("Uses the providers' official APIs; API answers can differ from the consumer chat apps."). Price, charges, engines and limits unchanged.
- Rows carry what the answer gave again (CR-apify-brand-mention-output-and-listing-2026-12-14): `answerText` (the first 1,500 characters; null when `includeAnswerText` is false, which now works again), `citedUrls` and `competitors` (names, up to 15). Error rows carry null. `SUMMARY` stays rates and counts only. Price, version and environment switches unchanged.
- A free-plan run ends SUCCEEDED, not FAILED (CR-apify-brand-mention-free-plan-clean-exit-2026-12-17). It still makes no provider call. It pushes one uncharged row (`status: "skipped"`, `errorCode: "paid_plan_required"`, `engine: "none"`, `promptIndex: 0`; `answerText` says why no question was asked, what a paid run returns, and the price per result when the platform gives it), writes `SUMMARY` with `reason: "paid_plan_required"`, and the status message carries the paid-plan message. Invalid input still fails. Paying runs, charges, spend guard, price and input schema unchanged.
- README examples use a made-up brand (`Acme Tasks`, `example.com`, competitors `Globex Boards`, `Initech Planner`): no real domain or outside URL (Risk & Review FLAG on 7ae8e155). A repo test (`tests/test_cold_start_pack.py`) keeps real domains out of this README.
- Gemini rows set `competitors` to null (`competitorCount` kept), like their `answerText` and `citedUrls`; the summary notes, output, input and dataset schema text, the paid-plan note and the README now say plainly which rows carry the answer fields (Risk & Review FLAG on f0b23b6c, F1 and F2).
- Icon: `.actor/icon.png` (512x512) and its source `.actor/icon.svg`, drawn by `scripts/make_icon.py`; for upload by hand.

## Release checklist
After Dvir's OK: the `apify-push` workflow (manual, this actor), then `python3 ../tools/sync-store-meta.py ai-brand-mention-check` with `APIFY_TOKEN` set (it syncs only the actors named), then check the Store page. Provider keys are set as Actor environment variables on Apify, never in the repo.
