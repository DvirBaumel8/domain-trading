# CR-avc-gemini-no-google-grounding-2026-12-08: Gemini in the paid report without Google Search grounding (CR-AVC-GEMINI-MEMORY)

Status: Dvir decided (via Gavriel, 8 Dec 2026 15:32 IST): keep Gemini in the paid report without Google Search grounding, so Google's grounding display and storage terms do not apply. DOM compared the options and recommends option (a) below. Code and tests only. No deploy, no paid engine call, no network in tests (CI blocks sockets). Open ONE PR to main; do not push to main. **At most 2 rounds.** **No env, cap, price, flag or host setting is changed by this PR:** the new switch ships with today's behaviour as its default.

Who: DOM Architect, via Gavriel. Builds on main (`ai-visibility-check/`). Research with exact quotes and URLs, fetched 8 Dec 2026: `/workspace/company/line-review-2026-12/gemini-grounding-options.md` on DOM's box (Gavriel has it). Quotes there are readings of contract text, not legal advice.

## Why

- Today `providers/paid.py` `GeminiGroundedProvider.ask()` (lines 88 to 104) sends `"tools": [{"google_search": {}}]` and **refuses any answer without grounding metadata** (lines 95 to 100). The answers, the grounding URLs and the sources section are stored and sold in a report.
- Gemini API Additional Terms (effective 23 Mar 2026, https://ai.google.dev/gemini-api/terms): grounded results may be displayed only "to the end user who submitted the prompt"; "You will not ... cache, frame, syndicate, resell, analyze, train on, or otherwise learn from Grounded Results". Vertex and "Web Grounding for business" carry the same rules (Service Specific Terms 20(k) and 20(l)), so no enterprise terms fix it.
- Grounding is 85% of the Gemini cost: 7.6 searches a call x $14 per 1,000 = $0.1064 of the $0.1247 per call. $7.30 of the $14.87 of the 8 Dec test order.

## Decision (option a)

Gemini answers with **no tools**: from the model's own knowledge. The report labels it `model-memory` (the word the report, `base.Answer.mode` and `report_parts.MODE_NOTE` already use). Options rejected, in one line each: a Brave, Exa or Bing grounding source (their terms ban storing results), SerpApi (it is scraped Google data and is in a lawsuit), Vertex "your data" or Elasticsearch (not an open-web source), Vertex or Web Grounding for business (same restrictions as the Gemini API). Tavily is the only vendor without an explicit storage ban; it is a possible later upgrade (a separate CR, needs Dvir's yes for signup and spend and a written OK from the vendor). Not in this PR.

## Contract

### 1. The switch (`engine/aivis/config.py`)

- New env `AIVIS_GEMINI_MODE`, read at call time like the others: `grounded` (today's behaviour, **the default when unset or empty**) or `memory`. Anything else raises `ValueError("AIVIS_GEMINI_MODE must be grounded or memory")` (same style as `gemini_thinking()`); the order path turns that into an `OrderError`, as it does for `AIVIS_HOLD_RATIO`.
- `config.gemini_mode()` is the one reader. Nothing else reads the variable.
- A memory-mode cost row, beside the grounded one, with a dated source comment (official pricing page, 8 Dec 2026):
  - `GEMINI_MEMORY_COST_PER_CALL = 0.0183`
  - `GEMINI_MEMORY_COST_PROFILE = {"in": 230, "out": 2392, "searches": 0}`
  - These are a **ceiling**: they price the same tokens as the measured grounded answer (4 Dec Raleigh run) with no search fee ($0.000345 + $0.017940). A no-tool answer should use fewer output tokens. The first memory order's pilot measures the real number; DOM re-measures then.
- `config.cost_per_call("gemini")` returns the memory row when the mode is `memory`, else the grounded row. `AIVIS_COST_GEMINI` still wins over both. `project_cost`, `usage_cost`, the grounded rows and every other engine are unchanged.

### 2. The provider (`engine/aivis/providers/paid.py`)

Keep the class name and `REGISTRY["gemini"]` (stored answers, cost tables and keys use the name `gemini`). In `memory` mode:

- The request body has **no `tools` key and nothing that names search or grounding**. Same URL, same model, same prompt, same `thinkingConfig` (so the Gemini row stays comparable with today's). No system prompt is added.
- The answer is built with `searches = 0`, no citations, and `Answer.mode = "model-memory"` (set on the instance, so the `web-search` class default is not used). Usage and cost come from the response tokens through `usage_cost(..., searches=0)`.
- The "grounding did not run" refusal is skipped in this mode.
- **Safety net:** if the response nevertheless carries `groundingMetadata` with chunks or search queries, the answer is **discarded and never returned or stored**: raise `ProviderError` with reason `grounding_unexpected`. The call was billed, so its measured cost is still counted against the `BudgetGuard` before raising.
- In `grounded` mode, the request body, the refusal rule, the citations and the usage are **byte-identical to main** (test below).

### 3. Stored answers must not mix modes (`engine/aivis/order.py`)

`_load_stored` reuses answers saved by an earlier run of the same order, matched by engine and model. For the `gemini` engine it must also match the mode: a stored Gemini answer whose saved `mode` differs from the provider's current mode is **not reused** (it is asked again). A stored Gemini answer with no saved mode counts as `web-search`. Other engines are unaffected. This stops a held or re-run order from quietly mixing grounded and memory answers after the switch is flipped.

### 4. The report says what it is

- No new report layout: the mode column and `MODE_NOTE` already appear when the engines used different modes. Acceptance is that they do for ChatGPT and Claude `web-search` plus Gemini `model-memory`, in the HTML report, the markdown report and the PDF.
- The pooled score, the 95% range, the per-engine table and every algorithm stay as they are (a test pins the numbers). DOM's default: Gemini stays in the pooled score, because Dvir chose to keep it in the report. Gavriel to confirm; changing it is a separate CR.
- The order log (`log` dict written by `run_order`) records `gemini_mode`.

### 5. Site copy that would become false (`site/`)

With the mode `grounded`, **every byte of every page stays identical to main.** With the mode `memory`, these must read true. Proposed wording below; **Dvir's yes on the wording is needed before the switch is flipped on the VM** (it is public and it changes the refund wording).

- FAQ answer "Which AI assistants do you check?" (`site/discovery.py` line 73; it is rendered in the home FAQ, the FAQPage JSON-LD, the FAQ page, and llms.txt if it repeats the answer: change every place it is built from):
  - today: "The paid report checks ChatGPT, Gemini and Claude with their web-search features turned on. ..."
  - memory: "The paid report checks ChatGPT, Gemini and Claude. ChatGPT and Claude answer with their web-search features turned on. Gemini answers from the model's own knowledge, without web search, and the report labels it that way. ..." (the rest of the answer, about the free check, unchanged)
- Refund page `site/refunds.html` line 16 says "we will not substitute a free-model or memory-only result and call it the paid report". Memory-only Gemini is now by design, so the sentence would be false for Gemini:
  - memory: "If we cannot run the paid AI assistants named in your order (ChatGPT, Gemini and Claude, or the subset you chose), we will not substitute a free-model result, or a memory-only result for an assistant your report shows as web-search, and call it the paid report. In your report Gemini is shown as model-memory (no web search); that is how Gemini is delivered, not a substitute. We will either complete the paid run within those 5 business days or refund you in full."
- Implementation is left to Claude. Suggested: the same exact-bytes replacement `render_page()` already uses for the thanks page, applied only when `config.gemini_mode() == "memory"`, so the HTML files stay unchanged.
- **Not in this PR** (a decision for Dvir, listed in the PR text): the frozen `site/sample-report.html` and `.pdf` and the home-page lines that call it "3 AI assistants with live web search" show real grounded Gemini answers to every visitor. Either the Gemini rows come out of the sample or it is re-rendered after one memory-mode order (about $8 of AI cost, needs Dvir's yes). `site/more.html` and the other pages need no change.

### 6. Docs

`ai-visibility-check/README.md`: describe `AIVIS_GEMINI_MODE`, the memory-mode cost row and its ceiling status, and replace the sentence that says the paid engines use live web search with the true per-mode statement. Update the `config.py` docstring (env list and the dated source line).

## Cost, cap and hold (effect, nothing changed here)

- Gemini part of one report (60 calls): grounded $7.48 by estimate ($7.30 measured on 8 Dec); memory **$1.10 ceiling** (about $0.56 if output halves).
- Order projection (`project_cost`, 30 prompts x 2 repeats x 3 engines): grounded $14.32; memory **$7.94** (60 x (0.0637 + 0.0183 + 0.0503)). Measured-style total about $8.70.
- Cap and hold are untouched: `AIVIS_ORDER_CAP_USD` stays whatever the VM has ($17 today), hold line = cap x `AIVIS_HOLD_RATIO` ($14.45 at $17 and 0.85). A $7.94 projection is far under the hold, so no order is held for cost reasons. Pilot rule unchanged: a call over 1.2 x the estimate ($0.0220 for Gemini in memory mode) aborts the order **before** the run (fail-safe, not fail-open).
- Lowering the cap later (for example to $10, hold $8.50) is possible once one memory order has been measured. That is Dvir's call and not part of this PR.
- The Gemini API's 1,500 grounded requests a day (about 3 reports a day) no longer limits the paid pipeline in memory mode. The free check still uses grounding and its own caps; unchanged.

## Known product risk (stated in the PR, no code for it)

Without search, Gemini will know large, long-established practices and miss small or new ones, and its competitor lists will hold stale or invented names; some replies may be "I can't browse" with no business names (non-blank, so they count as "did not name you"). So the Gemini row reads low and noisy for small businesses. The label in section 4 is the mitigation. If the first memory order shows more than about 20% replies with no business names, a follow-up adds a one-line prompt wrapper for memory mode. The competitor-name filter work in the paid-quality round-3 CR matters more after this switch.

## Not in scope

- The free check (it keeps Gemini grounding with Search Suggestions shown only to the visitor; nothing stored). `CR-AVC-FINDING` already avoids Gemini.
- Any new search vendor, any signup, any key.
- Purging Gemini grounded text already stored (the 8 Dec test order, the Raleigh sample, the private orders repo). The code deletes nothing.
- Changing the cap, the hold ratio, prices, flags or the paid runner.

## Acceptance criteria

1. `AIVIS_GEMINI_MODE` unset, empty or `grounded`: the Gemini request body, refusal rule, citations, usage, cost row and every page are identical to main. Unset reads as `grounded`.
2. `AIVIS_GEMINI_MODE=memory`: the Gemini request has no `tools` key and no key or value containing `search` or `ground`; answers have mode `model-memory`, `searches == 0`, no citations; cost is `usage_cost` with 0 searches.
3. A memory-mode response that carries grounding metadata is discarded with reason `grounding_unexpected`, its cost is counted against the guard, and nothing from it is stored or reported.
4. An invalid value raises the `ValueError` above; an order with an invalid value fails with `OrderError`, no call made.
5. Memory-mode cost row prices back to its profile within 1%; `project_cost` gives 7.938 (within 0.001) in memory mode and 14.322 in grounded mode; `AIVIS_COST_GEMINI` overrides both.
6. The hold line behaves as before in memory mode: cap 17 / ratio 0.85 does not hold; cap 8 holds (`OrderHeld`).
7. Stored Gemini answers are reused only in the same mode; a stored answer with no mode counts as `web-search`; other engines' answers are reused as before.
8. A report with ChatGPT and Claude `web-search` and Gemini `model-memory` shows the mode column and the mode note in the HTML, markdown and PDF outputs; the pooled score and ranges equal the same data in grounded labelling (numbers pinned).
9. In memory mode the FAQ (all places) and `refunds.html` carry the proposed wording and no longer say Gemini has web search or that memory-only results are never delivered; in grounded mode both are byte-identical to main.
10. The order log has `gemini_mode`. `sources.py` makes no redirect lookup for a Gemini answer in memory mode.
11. No flag, env, cap, price or host setting is changed by the PR. README and `config.py` docstring updated.
12. Whole suite green, ruff clean, run under `pytest --disable-socket` as in CI.

## Tests (all offline; fake opener, no paid call, no network)

Add `engine/tests/test_gemini_memory_mode.py` (and one small site test next to the existing site tests):

- `test_default_is_grounded_and_body_unchanged`: capture the JSON body through the injected `opener`; compare it with the exact dict on main.
- `test_memory_body_has_no_tools_or_search_words`: recursive scan of keys and string values for `tools`, `search`, `ground`; thinking config kept; same URL and model.
- `test_memory_answer_fields`: mode, `searches == 0`, empty citations, cost equals `usage_cost` with zero searches.
- `test_memory_discards_unexpected_grounding_but_counts_cost`: fake response with `groundingMetadata`; `ProviderError.reason == "grounding_unexpected"`; `BudgetGuard.spent` rose by the measured cost; no answer returned.
- `test_bad_mode_value`: `ValueError`; `run_order(..., dry_run=True)` raises `OrderError`.
- `test_memory_profile_prices_back_within_1_percent` and `test_project_cost_by_mode` (extend the pattern of `test_cost_estimate_guard.py`); `test_cost_override_wins`.
- `test_hold_line_in_memory_mode`: cap 17 not held; cap 8 held, using the existing `FakeEngine` helpers.
- `test_pilot_aborts_at_1_2x_the_memory_estimate`: a fake Gemini call priced above 1.2 x 0.0183 makes the pilot fail before the run.
- `test_stored_answers_not_reused_across_modes` (both directions, no-mode file counts as `web-search`, other engines unaffected).
- `test_report_labels_mixed_modes` (HTML, markdown, PDF text) and `test_pooled_score_unchanged`.
- Site: `test_copy_grounded_is_byte_identical` (hash of `refunds.html` output and the FAQ renderings against main) and `test_copy_memory_mode_wording` for the home FAQ, the FAQPage JSON-LD and `refunds.html`.
- `test_no_redirect_lookup_for_memory_gemini` with a counting `citation_opener`.

## Conflicts

- **CR-AVC-FREEMIUM part A** (`docs/requests/CR-avc-freemium-a-2026-12-08.md`, not built yet): touches `site/server.py`, `site/index.html`, the free-check path and tracking. This CR touches `site/server.py` `render_page()` only by a small block, `site/discovery.py` line 73 and `site/refunds.html` not at all (replacement at render time). Round 3 (#290) touches `site/server.py` in other places (`Store.put`, the event loop, `health()`). FREEMIUM A touches `POST /api/check`, `app.js`, `index.html` and the free-check result. Possible one-hunk overlap in `render_page()` at most; whichever merges second rebases inside its rounds. No dependency either way. Safe to merge before FREEMIUM A.
- **Paid-quality round-3 CR** (`docs/requests/CR-avc-paid-quality-r3-2026-12-08.md`, issue #290, no PR yet). Same files in different places, so this is a real but small textual overlap, not a logic conflict:
  - `providers/paid.py`: round 3 raises the Claude `max_tokens`, adds one Claude retry, and stores `stop_reason` / `finish_reason` in `usage` for every engine **including one extra string in the Gemini answer's usage**. This CR rewrites the Gemini `ask()`. Whoever merges second keeps both: the `finish_reason` string stays in the Gemini usage in both modes.
  - `config.py`: round 3 adds `CLAUDE_MAX_TOKENS`; this CR adds the memory rows and `gemini_mode()`. Separate lines.
  - Order log: round 3 adds per-call and `blank_by_engine` fields; this CR adds `gemini_mode`. Separate keys.
  - `sources.py`, `report_parts.py`, `score.py`, `names.py`: round 3 only. This CR does not touch them. Round 3's "N of M cited sources could not be read (Gemini redirect links)" line simply does not fire for Gemini in memory mode (no redirect links); its replay tests use stored grounded fixtures and the default mode, so they are unaffected.
  - Round 3 edits no Claude-class or retry code here, and this CR must not edit the Claude class or any retry loop.
  - Order: independent. If round 3's PR is open first, build on it (or rebase on it); if this one is first, round 3 rebases. Either way inside the 2 rounds; do not widen scope to resolve it.
- **CR-AVC-FINDING** (merged as #289): it forbids Gemini on its path; unaffected.

## How Gavriel turns it on (after Dvir's yes on the copy)

1. Merge and deploy this PR with the default (no behaviour change).
2. On the VM set `AIVIS_GEMINI_MODE=memory`, restart, and run an `order --dry-run`: the log must show `gemini_mode: memory` and `projected_usd` near 7.94.
3. One real test order (about $8 in AI calls, needs Dvir's yes), delivery locked to the test mailbox. Read `engine_calls` and `spent_usd` as for the 8 Dec test. Send DOM the Gemini answers' token counts to replace the ceiling row.
4. Roll back by unsetting the variable.

## Rounds

Round 1 builds everything above. Round 2 only fixes review findings. If something here conflicts with main, stop and say so in the PR; do not widen the scope. One PR, no deploy.

## DOM answer (8 Dec 2026)

Who builds: the `@claude` Action, from an issue that links this file, as for TRACK, FINDING and round 3 (#290). DOM does not build it on `main`, so nobody builds it twice. **Open that issue only after the round-3 PR from #290 has merged**: both rewrite parts of `providers/paid.py` and `config.py`, and building on merged round 3 removes the rebase step from the 2 rounds.

No conflict with the founder rules: no domain money, no cap, price, flag or host setting changed, no deploy, no paid call in tests. Memory mode lowers the AVC running cost (Gemini part about $7.30 to at most $1.10 a report); that is AVC spend, not the $1,500 domain cap.

Three gaps, and DOM's resolution:
1. **Acceptance 2's word scan can fail on the prompt itself.** The prompt text is the buyer question with a city and business words; a name such as "Playground Dental" or "Research Triangle" contains `ground` or `search`. DOM's choice: the scan covers every key and every string value **except** `contents[0].parts[0].text`, and a second check asserts that text equals the prompt passed in, unchanged.
2. **`grounding_unexpected` must not be retried.** If the provider or the order loop has a retry path for `ProviderError`, this reason is final: one billed call, cost counted, answer gone, no second call. Add it to the safety-net test (one call through the fake opener).
3. **An empty `groundingMetadata` is not "unexpected".** Gemini may return `groundingMetadata: {}` or with empty lists and no tool. Only non-empty `groundingChunks` or `webSearchQueries` trip the safety net (the same test the grounded refusal uses). Test both shapes.

Defaults confirmed: Gemini stays in the pooled score (Dvir chose to keep it in the report); changing that is a separate CR. The copy in section 5 goes live only after Dvir's yes on the wording, and the sample-report question stays his decision. The test order in "How Gavriel turns it on", step 3, is about $8 of AI spend and needs Dvir's yes.
