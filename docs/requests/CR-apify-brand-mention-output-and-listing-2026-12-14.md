# CR-apify-brand-mention-output-and-listing-2026-12-14: FIX ai-brand-mention-check output and listing assets

Status: FIX (stabilization sweep, Gavriel walk-through 14 Dec). Build now. Severity MEDIUM.
By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026. Who builds: cloud DOM (`@claude` workflows off). Rules: FIX under the 14 Dec stabilization freeze; no secrets; `$0` AI spend (tests fake/offline); no new switches turned on; zero deploy/publish/money; no setup steps for Dvir. Nothing goes live without DOM's E2E sign-off + a READY `docs/qa/<date>.md`.

## 1. Goal
The output must be worth paying for, and the listing must not look unfinished.

## 2. Scope & Constraints
1. **Output (main fix):** each result row adds the answer text (trimmed, e.g. first 1,500 chars), cited URLs (list) and competitor names the answer gave (list), plus `engine`, `prompt`, `mentioned` as today. Update `dataset_schema.json`/`output_schema.json`, README output example, and tests with fake providers.
2. **Icons/assets:** replace placeholder icon(s) in the repo with a real simple icon file ready for upload (no third-party logos).
3. **Price (no change here):** today ~$50–60 per 1,000 results vs a ~$20/1k competitor. Our own provider cost estimate (`config.py:25`) is $0.015–0.035 + $0.001 per row = about $16–36 per 1,000, so $20/1k would lose money on Gemini rows. DOM: write in DOM-TO-GAVRIEL.md the measured cost per row by engine and the lowest price per engine mix that keeps margin ≥ 50%. Any price change is a money action: Dvir's yes, set by Gavriel.
4. **Out of repo (Gavriel, with Dvir's yes):** the Apify profile bio (covers only DNS today) and uploading the icon and the rebuilt actor.

## 3. Acceptance Tests ($0)
Fake-provider run returns rows with answer text, URLs and competitor names; schema validates; free-plan zero-burn tests (704bfbf6) still pass; QA `test_actor_run[ai-brand-mention-check]` green.

## 4. Feedback Loop
Weekly QA checks the output fields are non-empty; Revenue tracks outside runs and paid results per week.

## 5. Go-Live Gate
Standard gate; Apify push only in a Dvir-approved push batch.

## 6. Owner Approvals Needed
Push to Apify and any price change: Dvir's yes. Code: none.

## Amendment 1 (15 Dec 2026, readiness audit): cost is an estimate, icon spec, no push
- A1.1 Cost per row is COMPUTED, not measured (replaces "measured cost per row by engine" in scope 3; $0 AI spend still applies, no live provider call). Use the providers' published per-token prices (cite the price page and the date in the answer), the token counts of the stored answers in `ai-visibility-check/engine/tests/fixtures/golden` (`r3/raleigh-r3-answers.json` 180 answers, `phoenix-hvac-run-anon.json` 16), and the actor's own request sizes. Report per engine: average input/output tokens, cost per row, and the lowest price per 1,000 rows at 50% margin for each engine mix. Label it "estimate".
- A1.2 Icon: a 512x512 PNG (plus an SVG source) at `apify-actors/ai-brand-mention-check/.actor/icon.png`, our own simple art, no third-party logo; list its sha256 in `DOM-TO-GAVRIEL.md`.
- A1.3 This item changes the actor source only; DOM does NOT push it. The push goes with a later Dvir-approved batch; item 1's push is the only push in this queue.
