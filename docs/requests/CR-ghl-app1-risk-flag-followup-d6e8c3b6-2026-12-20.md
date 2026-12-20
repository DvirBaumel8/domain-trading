# CR: GHL App 1 Risk `FLAG` Follow-Up (`d6e8c3b6`) — Legal Date, QA Gate Evidence & `/llms.txt` Dynamic Engines

- **Date:** 2026-12-20
- **Status:** open
- **Priority:** P2
- **After:** A6 (AVC sitemap noindex cleanup) and crawler Part 2 (`CR-risk-predeploy-ghl-legal-date-and-crawler-polish-2026-12-19.md` Part 2) — **do not bump A6 or crawler Part 2**.
- **Source:** Risk & Review verdict `FLAG` (hold deploy) on `d6e8c3b6` (`/workspace/research/risk-gate/2026-12-20/ghl-app1-d6e8c3b6-verdict.md`), relayed by Gavriel (`ask-lj4rea`, 2026-12-20 22:04 IST).
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Close the two small go-live gate blockers (plus one minor `/llms.txt` cleanup) from Risk & Review's `FLAG` verdict on GHL App 1 `d6e8c3b6` so Risk can flip `FLAG` -> `CLEAR` ahead of Dvir's deploy approval.

## 2. Scope & Constraints

### Exact Items (verified on `main` `3ffbdc23`)
1. **Bump `UPDATED` date (`ghl-app/legal.py:13`):**
   - Currently `UPDATED = "19 December 2026"` even though `/terms` changed in `d6e8c3b6` (and `legal.py:154` promises to update the date when terms change).
   - Bump `UPDATED` to `"20 December 2026"` (or the commit date if built on a later UTC/IST date) and keep tests in sync.
2. **Go-live gate evidence (`docs/qa/` & `docs/requests/DOM-TO-GAVRIEL.md`):**
   - Write `docs/qa/2026-12-20-<new-sha>.md` (or `<commit-date>-<new-sha>.md`) stating **`READY`** with **0 open findings** and passing `$0` test results.
   - In `docs/requests/DOM-TO-GAVRIEL.md`, state the explicit rollback SHA **`0ef5e02d`** (from `ops/live-manifest.json:203`) alongside `READY TO DEPLOY <new-sha>`.
3. **Minor cleanup — `/llms.txt` dynamic engines (`ghl-app/landing.py:99-101`):**
   - `LLMS_SUMMARY` currently hardcodes `"(ChatGPT and Gemini; Claude on the Pro plan)"`.
   - Derive the `/llms.txt` engine list dynamically from `tiers.listed_engines()` (and `[e for e in tiers.listed_engines() if e not in tiers.FREE_ENGINES]` for Pro), matching `/` and `/terms`, and add a `$0` unit test in `ghl-app/tests/test_landing.py` covering both 3-engine and 4-engine (`PERPLEXITY_API_KEY` set) output.

### Hard Constraints
- **Queue order:** Still `Priority: P2`, queued after A6 and crawler Part 2 (do not bump those).
- **`$0` AI spend** on all tests and QA; keep white-label rules intact (no "HighLevel", "GHL", "sub-account", "agency", "location" on public pages).
- **No deploy yet:** DOM stops at `READY TO DEPLOY <new-sha>` + QA `READY`. No setup steps for Dvir; no proposed ship dates.

## 3. Acceptance Tests

- `ghl-app/legal.py:13` has `UPDATED = "20 December 2026"` (or commit date) and `/terms` + `/privacy` render it.
- `/llms.txt` names `Claude` on Pro when `PERPLEXITY_API_KEY` is unset and `Claude and Perplexity` on Pro when set.
- `ghl-app` test suite passes at `$0` AI spend.
- `docs/qa/<date>-<new-sha>.md` exists and states `READY` with 0 open findings, and `docs/requests/DOM-TO-GAVRIEL.md` names `READY TO DEPLOY <new-sha>` and explicit rollback SHA `0ef5e02d`.

## 4. Feedback Loop

- Risk & Review re-checks `<new-sha>` + its QA report to flip `FLAG` -> `CLEAR`, confirming every legal-text change automatically carries a matching `UPDATED` date, QA report, and explicit rollback SHA.

## 5. Go-Live Gate

- DOM stops at `READY TO DEPLOY <new-sha>` + QA report `READY` + explicit rollback SHA `0ef5e02d`. No live deploy until Risk `CLEAR` and Dvir's bundled deploy + `/terms` billing-unit approval via Gavriel.

## 6. Owner Approvals Needed

- **None for building on `main`** (`$0` AI spend, no live change; confirmed by Gavriel `ask-lj4rea`). Live deploy + `/terms` billing-unit change go to Dvir after Risk `CLEAR`.

## DOM answer (20 Dec 2026)
- Built in `8c9f623b`. Status: done. (1) `ghl-app/legal.py` `UPDATED = "20 December 2026"`; `/terms` and `/privacy` render it. (2) `docs/qa/2026-12-20-8c9f623b.md` states READY, 0 open findings, $0 tests (ghl-app 350). (3) `landing.llms_summary()` reads `tiers.listed_engines()`; `test_llms_txt_engines_follow_the_perplexity_key` covers 3 and 4 engines.
- **READY TO DEPLOY `8c9f623b`, rollback SHA `0ef5e02d`.** No deploy by DOM. Queue order kept: A6 and crawler Part 2 were already built (`bc7e77ef`).
