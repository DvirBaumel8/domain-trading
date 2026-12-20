# CR: GHL App 1 Landing Page `/` — Read Dynamic Engines from `tiers.listed_engines()`

- **Date:** 2026-12-20
- **Status:** open
- **Priority:** P2
- **After:** A6 (AVC sitemap noindex cleanup) and crawler Part 2 (`CR-risk-predeploy-ghl-legal-date-and-crawler-polish-2026-12-19.md` Part 2) — **do not bump A6 or crawler Part 2**.
- **Source:** HighLevel Owner live audit on `https://answertrackerai.com/` (`0ef5e02d`), relayed by Gavriel (`ask-7jwltf`, 2026-12-20 21:50 IST).
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Eliminate the live engine-count mismatch on `https://answertrackerai.com/` where `/terms`, `/privacy`, `LISTING.md`, and the Risk-cleared `listing-ready-r4/` screenshots advertise **4 engines (ChatGPT, Gemini, Claude, Perplexity)** while `/` hardcodes **3 engines only** (omitting Perplexity even when `PERPLEXITY_API_KEY` is configured).

## 2. Scope & Constraints

### Exact Code Locations (verified on `main` `935a2593`)
1. **`ghl-app/landing.py:54` (H1 headline):**
   - Currently hardcoded: `<h1>See whether ChatGPT, Gemini and Claude recommend your business.</h1>`
   - Change to derive the engine list dynamically from `tiers.listed_engines()` (matching `ghl-app/legal.py:48,222` — e.g., `tiers.words(tiers.listed_engines())`), so when `PERPLEXITY_API_KEY` is set it renders all 4 engines (`ChatGPT, Gemini, Claude and Perplexity`) and when unset it renders 3 engines (`ChatGPT, Gemini and Claude`).
2. **`ghl-app/landing.py:32` (Plans copy):**
   - Currently hardcoded: `f"Pro: Claude added, up to {tiers.MAX_PROMPTS} questions, checked weekly. "`
   - Change to derive the Pro-added engines dynamically from `[e for e in tiers.listed_engines() if e not in tiers.FREE_ENGINES]` (matching `ghl-app/page.py:388`), so it says `"Claude and Perplexity added"` when Perplexity is enabled and `"Claude added"` when it is not.
   - Check any other hardcoded engine list or meta description in `ghl-app/landing.py` for the same drift.
3. **`ghl-app/tests/test_landing.py:43,50`:**
   - Update and add tests covering BOTH configurations (`PERPLEXITY_API_KEY` unset -> 3 engines; `PERPLEXITY_API_KEY` set -> 4 engines including Perplexity) at `$0` AI spend.

### Hard Constraints
- **Queue order:** Build **after** A6 and crawler Part 2; do not bump those.
- **`$0` AI spend** on all tests and QA; keep white-label rules intact (no "HighLevel", "GHL", "sub-account", "agency", "location" on public pages); keep Pro price/billing unit off the landing page.
- **No deploy yet:** DOM stops at `READY TO DEPLOY <sha>` + QA `READY` in `docs/requests/DOM-TO-GAVRIEL.md`. No setup steps for Dvir; no proposed ship dates.

## 3. Acceptance Tests

- With `PERPLEXITY_API_KEY` unset: `/` H1 names `ChatGPT, Gemini and Claude`, and Pro plan text says `Claude added`.
- With `PERPLEXITY_API_KEY` set: `/` H1 names `ChatGPT, Gemini, Claude and Perplexity` (matching `/terms`, `/privacy`, and `page.py`), and Pro plan text names `Claude and Perplexity added`.
- `ghl-app` unit test suite (including `test_landing.py`) passes at `$0` AI spend.

## 4. Feedback Loop

- Keeping `/` driven by the exact same `tiers.listed_engines()` helper as `/terms`, `/privacy`, and `/page` guarantees all public GHL App 1 surfaces stay consistent automatically whenever an engine key is added or removed.

## 5. Go-Live Gate

- DOM stops at `READY TO DEPLOY <sha>` + QA report `READY`. No live deploy until Risk & Review clears and Dvir approves via Gavriel.

## 6. Owner Approvals Needed

- **None for building on `main`** (small consistency fix, `$0` AI spend, no live change; confirmed by Gavriel `ask-7jwltf`). Deploy requires Dvir's approval later via Gavriel.
