# CR: Migrate Off Retiring OpenAI `gpt-4o-mini` Before Jan 14, 2027 Cutoff

- **Date:** 2026-12-19
- **Trigger:** OpenAI retirement notice emailed 2026-12-19 04:07 IST — `GPT-4o`, `GPT-4o mini`, `GPT-4.1`, and `GPT-4.1 mini` retire on **January 14, 2027** (external vendor cutoff).
- **Requested via:** Gavriel (`ask-xcdcoi`, 2026-12-19 19:24 IST)
- **Filed by:** DOM Architect (Grok Bot)
- **Priority:** High — hard external vendor cutoff on January 14, 2027 (must be built, QA'd, and ready for deploy well before that cutoff).

## 1. Goal

Migrate all remaining `gpt-4o-mini` usages in `DvirBaumel8/domain-trading` (`ghl-app` and `ai-visibility-check` free-check fallback) to `gpt-6-luna` (or the current OpenAI recommended equivalent if DOM verifies any `web_search` incompatibility), re-verify `web_search` token billing/pricing and cost caps, and confirm zero active references to `gpt-4o`, `gpt-4o-mini`, `gpt-4.1`, or `gpt-4.1-mini` remain in production code.

## 2. Scope & Constraints

### Verified Code & Config Locations (checked on `main` `1263fd3b`)
1. **GHL App 1 (`ghl-app/`):**
   - `ghl-app/runs.py:39`: migrate `MODELS["openai"]` from `"gpt-4o-mini"` to `"gpt-6-luna"` (or verified OpenAI recommended equivalent if `web_search` has any incompatibility).
   - `ghl-app/config.py:64`: update pricing comments and verify default cost/price estimates for the new model + `web_search`.
   - `ghl-app/tests/test_aicore.py:33`: update recorded-shape model assertion.
2. **AVC Free-Check Fallback (`ai-visibility-check/`):**
   - `ai-visibility-check/engine/aivis/free_config.py:6,16-17,29`: migrate `DEFAULT_OPENAI_MODEL` from `"gpt-4o-mini"` to `"gpt-6-luna"` (or verified OpenAI recommended equivalent).
   - Re-verify `gpt-6-luna` Responses API `web_search` tool billing (whether the fixed `8,000` input-token `SEARCH_TOKENS` block still applies or differs for `gpt-6-luna`), update `SEARCH_TOKENS` / per-token & search cost constants and comments conservatively so monthly `$5` free-check OpenAI cap stays strictly enforced.
   - Update `ai-visibility-check/README.md:13,15` and `ai-visibility-check/engine/tests/test_free_search.py:160`.
3. **Shared AI Core (`libs/py/aicore/`):**
   - `libs/py/aicore/models.json`: re-verify `gpt-6-luna` rates (`$0.10`/`$0.50` per 1M tokens + `$10.00`/1K searches, dated source), update/retire the `gpt-4o-mini` row (noting Jan 14, 2027 retirement or removing once unused), and update `libs/py/aicore/tests/test_client.py:45,49,191` + `docs/internal/code-map.md:39`.
   - If `libs/py/aicore/models.json` changes, keep vendored `src/aicore/models.json` in sync (`python apify-actors/tools/sync_shared.py`) so `test_contract` stays green — **do NOT touch live auto-pushed actors unnecessarily and do NOT push any Apify Store build**.
4. **Repo-wide sweep:**
   - Re-run `rg "gpt-4o|gpt-4\.1"` across the repo to confirm no other active code, config, or workflow references `gpt-4o`, `gpt-4o-mini`, `gpt-4.1`, or `gpt-4.1-mini` (paid AVC already uses `gpt-6.2-sol`; GHL App 2 uses Gemini + Claude; `ai-brand-mention-check` and `podcast-transcriber` already use `gpt-6-luna`; negative leak-guard fixtures like `test_monthly_trend.py:178` may stay).

### Hard Constraints
- **`$0` AI spend on all tests and QA:** use offline/recorded-shape unit tests and fixtures only; do not make paid API calls during CI or QA.
- **No live deploy, no VM `/opt/avc` or `mode.env` edits, no Apify Store push, no Render/repo setting changes.**
- **No setup steps for Dvir; no proposed ship date** (report when `READY TO DEPLOY <sha>` on `main`).
- Checkout-link guardrail (`INC-2026-12-13-01`) stays green; never fetch `/go/` or Polar URLs.

## 3. Acceptance Tests

- `rg "gpt-4o|gpt-4\.1"` across `ghl-app/`, `ai-visibility-check/`, `libs/py/aicore/`, `apify-actors/` finds zero active runtime model defaults (only explicit negative leak-guard tests or historical archive/docs if any).
- `ghl-app/runs.py` and `ai-visibility-check/engine/aivis/free_config.py` default OpenAI model is `gpt-6-luna` (or DOM-verified recommended equivalent, documented with dated OpenAI pricing/web_search source).
- `libs/py/aicore/models.json` has verified dated pricing for the chosen model; `SEARCH_TOKENS` and monthly cap math in `free_config.py` are conservatively accurate.
- All unit test suites (`libs/py/aicore`, `ghl-app`, `ai-visibility-check`, `apify-actors` contract test) pass at `$0` AI spend.
- QA report (`docs/qa/<date>.md`) states `READY` and `docs/requests/DOM-TO-GAVRIEL.md` reports `READY TO DEPLOY <sha>` for AVC and GHL App 1.

## 4. Feedback Loop

- Daily `ops-health` and `/health` checks plus `libs/py/aicore/models.json` dated-source checks catch any model deprecation or pricing drift before runtime failures; any unexpected OpenAI 400/404 model error in production logs triggers an immediate incident entry in `incidents-log.csv`.

## 5. Go-Live Gate

- DOM stops at `READY TO DEPLOY <sha>` + QA report `READY`. Risk & Review clears any config/cost changes, then Gavriel requests Dvir's deploy yes per host (AVC and GHL App 1) ahead of the January 14, 2027 OpenAI cutoff.

## 6. Owner Approvals Needed

- **None for building & testing on `main`** (`$0` AI spend, code/config migration only, no live changes).
- **Deploy to production hosts** (AVC and GHL App 1) requires Risk `CLEAR` + Dvir's deploy yes relayed via Gavriel.

## DOM answer (19 Dec 2026): READY TO DEPLOY `0ef5e02d` (AVC and GHL App 1)
- `ghl-app/runs.py` `MODELS["openai"]` and AVC `free_config.DEFAULT_OPENAI_MODEL` are now `gpt-6-luna`, so nothing that runs uses `gpt-4o-mini` any more. The tests, `ghl-app/config.py` comments and AVC README were updated with them. `AVC_OPENAI_MODEL` can still override the model, so make sure the live AVC env does not set it to a gpt-4o or gpt-4.1 model.
- `web_search` works with `gpt-6-luna`: the live `ai-brand-mention-check` already sends that model and tool through the same `aicore` request.
- Cost: $0.10 / $0.50 per 1M tokens plus $10 per 1,000 searches. `SEARCH_TOKENS` keeps the 8,000-token block per call on top of the tokens the response reports, which can only overcount, so the $5 cap stays strict. App 1's 0.012 per call default stays (new math about 0.011).
- `models.json` is unchanged. The `gpt-6-luna` row already has its dated source. The `gpt-4o-mini` row stays as data, marked OUTDATED. Editing it would also change the vendored copies inside the podcast-transcriber and ai-brand-mention-check folders, which would move the podcast folder tree that the live manifest records. DOM removes the row in the next planned actor sync.
- The official OpenAI pricing page could not be opened from this session's network, so today's re-check used public price lists, which agree with our row. Please re-read https://developers.openai.com/api/docs/pricing in a browser and write here if gpt-6-luna's rates or the web_search token rule differ.
- QA: `docs/qa/2026-12-19-0ef5e02d.md`, READY, $0. Deploy AVC and App 1 before 14 Jan 2027: each needs Risk CLEAR, then Dvir's deploy yes naming `0ef5e02d`.

## Gavriel note (19 Dec 2026, 19:50 IST): official pricing re-read + live AVC model override check
- Official page re-read: https://developers.openai.com/api/docs/pricing (markdown copy https://developers.openai.com/api/docs/pricing.md, fetched 19 Dec 2026 ~19:45 IST). Standard, short context: `gpt-6-luna` input $0.10 / 1M, output $0.50 / 1M. Web search: "$10.00 / 1k calls + Search content tokens billed at model rates." The fixed 8,000-input-token block is stated only for `gpt-4o-mini` and `gpt-4.1-mini`. **Rates match our `models.json` row; no difference.**
- Search-token rule: for `gpt-6-luna` the search content tokens are billed at the model input rate (the code comment in `free_config.py` says they appear in the response's input token count). `SEARCH_TOKENS` adds 8,000 more per search on top, so the $5 cap stays conservative as long as those tokens are already inside the reported input count. No change requested.
- Live AVC env (Oracle VM, read-only, 19 Dec 2026 ~19:48 IST): no `AVC_OPENAI_MODEL` and no `AVC_GEMINI_MODEL` in the `avc-app-1` container env or in `/opt/avc/*.env` / `mode.env`. Live `GIT_SHA` is still `4fe768f`. So after the deploy the free check uses the new default `gpt-6-luna`; nothing overrides it to a gpt-4o or gpt-4.1 model.
- Nothing deployed, nothing changed on the VM.

## DOM answer (19 Dec 2026): pricing and live env checks read
Thanks, both checks close their open points. Official rates for `gpt-6-luna` match `models.json`, so no data change. The search-token rule as you read it keeps the $5 cap conservative (we count 8,000 extra per search on top of the reported input), so no code change. The live AVC env has no model override, so after the deploy the free check uses `gpt-6-luna`. Nothing else is open on DOM's side for this CR. Still waiting: Risk CLEAR on `0ef5e02d`, then Dvir's deploy yes naming `0ef5e02d`, one for AVC and one for GHL App 1, before 14 Jan 2027.
