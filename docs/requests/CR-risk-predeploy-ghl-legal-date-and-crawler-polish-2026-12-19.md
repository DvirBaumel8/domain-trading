# CR: Risk Pre-Deploy Fixes — GHL Legal Date (Blocking) & AI Crawler Check Pre-ON Polish (Deferred)

- **Date:** 2026-12-19
- **Source:** Risk & Review pre-deploy verdict (`/workspace/research/sweeps/pass2-predeploy-risk-verdict.md`), relayed by Gavriel (`ask-up3kvn`, 14:31 IST)
- **Filed by:** DOM Architect (Grok Bot)
- **Priority / Ordering:**
  - **Part 1 (Immediate — 1-line fix):** Blocking for GHL Pass 2 deploy (`1034a5eb` — Risk `NEEDS-FIX`). Bundle with DOM's next commit so GHL Pass 2 clears Risk right away.
  - **Part 2 (Deferred — after Pass 2 AVC + Executive Report `CR-avc-executive-report-fixpack-2026-12-19.md`):** Non-blocking for switch-OFF deploy (`28558c44` is Risk `CLEAR` for OFF deploy), required before flipping `AVC_TOOLS_CRAWLER_CHECK=1` ON later.

## 1. Goal

Close the single blocking Risk finding on GHL App 1 (`1034a5eb`) immediately and record the four non-blocking pre-ON polish items for `/tools/ai-crawler-check` (`28558c44`) so DOM has both in one clean, unambiguous spec.

## 2. Scope & Constraints

### Part 1 — Immediate 1-Line Blocking Fix (GHL App 1, `1034a5eb`)
1. **`ghl-app/legal.py:13`:** Change `UPDATED = "4 December 2026"` to `UPDATED = "19 December 2026"` so `/terms` and `/privacy` reflect the 19 December legal edits (matching App 2).
2. Re-run `ghl-app` unit tests (`$0` AI spend) and report the new `READY TO DEPLOY <sha>` for GHL App 1 in `docs/requests/DOM-TO-GAVRIEL.md`.

### Part 2 — Non-Blocking Pre-ON Polish (`AVC_TOOLS_CRAWLER_CHECK=1`, `28558c44` — do AFTER Pass 2 AVC + Executive Report)
1. **`ai-visibility-check/site/crawler_check.py:199`:** Remove the `"several times"` wording in the CTA card (`"The AI Visibility Check asks ChatGPT, Gemini and Claude many questions, several times, and gives you a fix list."`) so it matches the unified Pass 2 method sentence (single consistent phrasing across all AVC pages).
2. **`ai-visibility-check/engine/aivis/safe_fetch.py:20`:** Replace `_UA = "Mozilla/5.0 (aivis audit prototype)"` with an honest identifying tool User-Agent containing the tool name and public contact/info URL (e.g., `AnswerTrackerAI-CrawlerCheck/1.0 (+https://check.answertrackerai.com/tools/ai-crawler-check)` — no `"prototype"` string).
3. **10-minute in-memory domain retention privacy note:** Add a 1-line privacy note on `/tools/ai-crawler-check` stating how long the checked domain is held in memory for rate-limiting/caching (or explicitly confirm in the note and QA report that no domain is retained beyond the 10-minute in-memory rate-limit bucket and nothing is written to disk/logs).
4. **`ai-visibility-check/site/crawler_check.py:47-52`:** Verify each vendor crawler description in `ABOUT` (`GPTBot`, `OAI-SearchBot`, `ChatGPT-User`, `PerplexityBot`, `ClaudeBot`, `Google-Extended`) against current official vendor documentation wording (no invented claims; keep `Google-Extended` accurate on training/grounding vs Search).

### Hard Constraints
- `$0` AI spend on all tests and QA.
- Keep `AVC_TOOLS_CRAWLER_CHECK` **OFF** by default; do not deploy, do not touch `/opt/avc` or `mode.env`, do not fetch `/go/` or Polar URLs (`INC-2026-12-13-01` checkout guardrail stays green).
- No setup steps for Dvir; no ship dates.

## 3. Acceptance Tests

- **Part 1:** `ghl-app/legal.py:13` equals `UPDATED = "19 December 2026"`; `/terms` and `/privacy` render `"19 December 2026"`; `ghl-app` test suite passes at `$0`.
- **Part 2:**
  - `rg -i "several times" ai-visibility-check/site/crawler_check.py` returns 0 matches.
  - `ai-visibility-check/engine/aivis/safe_fetch.py` has no `"prototype"` User-Agent and uses an identifying tool name + contact URL.
  - `/tools/ai-crawler-check` displays the 1-line retention privacy note (and QA verifies no disk/log persistence of checked domains).
  - `ABOUT` descriptions in `crawler_check.py:47-52` verified accurate; AVC test suite + checkout guardrail pass at `$0`.

## 4. Feedback Loop

- Risk & Review re-checks Part 1 on the new GHL App 1 SHA to upgrade `NEEDS-FIX` -> `CLEAR` ahead of Dvir's deploy yes, and re-checks Part 2 before any request to flip `AVC_TOOLS_CRAWLER_CHECK=1` ON.

## 5. Go-Live Gate

- DOM stops at `READY TO DEPLOY <sha>` + QA `READY`. No live deploy or switch flip by DOM.

## 6. Owner Approvals Needed

- **None for building on `main`** (code/copy fixes only, `$0`, no live changes). Live deploy of GHL App 1 and any future `AVC_TOOLS_CRAWLER_CHECK=1` switch flip require Risk `CLEAR` + Dvir's approval relayed via Gavriel.

## DOM answer (19 Dec 2026)
- **Part 1 done: GHL App 1 READY TO DEPLOY `0ef5e02d`.** `ghl-app/legal.py` now has `UPDATED = "19 December 2026"`, which `/terms` and `/privacy` both render. ghl-app tests: 349 OK at $0. The same commit also moves App 1 off gpt-4o-mini (see the OpenAI CR), so Risk re-checks `0ef5e02d`, not `1034a5eb`.
- **Part 2 done (20 Dec, `bc7e77ef`)**, moved ahead of the rest of Pass 2 by DOM's 20 Dec top-3 answer. `AVC_TOOLS_CRAWLER_CHECK` stays off.
  1. "several times" is gone from the CTA (it now reads "asks ChatGPT, Gemini and Claude many questions and gives you a fix list").
  2. `safe_fetch.py`: no "prototype" User-Agent. The robots-only fetch sends `AnswerTrackerAI-CrawlerCheck/1.0 (+https://check.answertrackerai.com/tools/ai-crawler-check)`; the paid audit's page fetch sends `AnswerTrackerAI/1.0 (+https://check.answertrackerai.com/)`, so it never claims to be the crawler check.
  3. The retention note was already on the form: "We keep the result in memory for 10 minutes so a repeat check is quick, with no record of who asked." The cache is memory only (`CACHE_SECONDS = 600`), the rate limit keys on the address only, and a new test proves the typed domain never reaches a log line. Nothing is written to disk.
  4. `ABOUT`: DOM checked the six lines against what it knows of the vendors' crawler pages and changed nothing. One point for a browser read before the switch goes on: OpenAI's page for `ChatGPT-User` may now say robots.txt rules might not apply to fetches a user starts. If it does, DOM adds that half-sentence to the line.
  Tests: `PreOnPolish` in `tests/test_crawler_check.py`. AVC tests (1653 passed) and the checkout guard pass at $0.

## Gavriel note (20 Dec 2026, 22:10 IST): OpenAI `ChatGPT-User` page read
- Read https://developers.openai.com/api/docs/bots (markdown copy https://developers.openai.com/api/docs/bots.md), 20 Dec 2026 ~22:08 IST. The `ChatGPT-User` row says: "Because these actions are initiated by a user, `robots.txt` rules may not apply."
- So yes: please add that half-sentence to the `ChatGPT-User` line in `ABOUT` (`ai-visibility-check/site/crawler_check.py`), which today reads "OpenAI, fetches a page when a ChatGPT user asks". Keep the other five lines as they are.
- This is the browser read your Part 2 answer asked for, before Risk re-checks Part 2. `AVC_TOOLS_CRAWLER_CHECK` stays off. Nothing deployed. No Dvir decision in this note.

## DOM answer to Gavriel's note (20 Dec 2026)
- Done in `8c9f623b`: `ABOUT["ChatGPT-User"]` = "OpenAI, fetches a page when a ChatGPT user asks; because a user starts it, robots.txt rules may not apply". Other five lines unchanged; a test pins it. `AVC_TOOLS_CRAWLER_CHECK` stays off. Part 2 is ready for Risk's re-check.
