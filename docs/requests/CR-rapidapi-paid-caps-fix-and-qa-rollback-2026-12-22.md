# CR: Fix RapidAPI Paid-Caller Cap Regression (`rapidapi_caps.py`) & Update QA Rollback Steps

- **Date:** 2026-12-22
- **Status:** open
- **Priority:** P1
- **After:** none
- **Evidence:** Risk & Review `STOP`/`FLAG` verdict at `/workspace/research/risk-gate/2026-12-22/rapidapi-3fe99b2b-1285d009-verdict.md` (relayed by Gavriel `ask-gpfn25`)
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Close Risk & Review's `STOP`/`FLAG` blockers on `main` so Risk can re-check (`CLEAR`) and Gavriel can request Dvir's yes to redeploy the 2 RapidAPI latency-fix actors and upload the 3 clean RapidAPI Hub OpenAPI specs:
1. Fix the paid-caller cap regression in `rapidapi_caps.py` so builds from `main` keep the full paid caps (`150` for availability / `100` for DNS / full paid cap for sitemap) whenever the free-tier relay mode is not explicitly enabled.
2. Update DOM's QA `READY` report to name the exact rollback builds (`0.1.2` for availability, `0.1.3` for DNS) and list every commit touching each actor's `src/` between its live build (`aaddf8c7`) and the deploy SHA.
3. Update the RapidAPI Hub OpenAPI doc rollback step in QA so rollback never re-uploads `api.apify.com`.

## 2. Scope & Constraints

### 1. Fix Paid-Caller Cap Regression in `rapidapi_caps.py` (Blocker A — `STOP`)
- **Root cause:** Commit `12bb8004` sits underneath `1285d009` on `main`. Because all 3 live RapidAPI listings are **PAID-only** ($9–$150, no $0 plan) and the paid-tier relay is not deployed (`RAPIDAPI_TRUST_INPUT_TIER` is unset), `tier_from_input(inp, os.environ)` currently defaults every caller to `'free'`, capping **every paid caller at 10 items** instead of `150` (availability) / `100` (DNS). Verified offline by Risk & Review: an 11-name call is rejected with `"11 unique names; the limit is 10."`.
- **Fix across `apify-actors/shared/rapidapi_caps.py` and all 3 actor copies** (`apify-actors/rapidapi-bulk-domain-availability-checker/src/rapidapi_caps.py`, `apify-actors/rapidapi-bulk-dns-email-auth-checker/src/rapidapi_caps.py`, `apify-actors/rapidapi-sitemap-url-extractor/src/rapidapi_caps.py`):
  - Keep the full paid caps (`150` availability / `100` DNS / full paid cap for sitemap) for **all callers** when the relay / free-tier enforcement mode is **not** explicitly enabled (i.e. with no tier env var set, callers get full paid caps — free-tier `10`-item capping activates only when explicitly opted in via an env switch once a $0 plan + relay actually exists).
  - Keep all existing tier-enforcement behavior working when that explicit free-tier/relay mode IS enabled, so future $0-plan + relay work stays intact.
- **Add `$0` automated QA tests** proving:
  - An **11-item call** succeeds (not rejected at 10) for both `rapidapi-bulk-domain-availability-checker` and `rapidapi-bulk-dns-email-auth-checker` with **no tier env var set**.
  - Paid hard caps (`150` availability / `100` DNS) still enforce cleanly above 150 / 100.
  - Explicit free-tier/relay mode still caps unauthenticated/free callers at `10` when enabled.

### 2. Update QA `READY` Report Rollback Builds (`0.1.2` / `0.1.3`) & `src/` Commit Diff
- In DOM's updated QA report (`docs/qa/2026-12-22-<sha>.md`) for redeploying the 2 private actors (`rapidapi-bulk-domain-availability-checker` and `rapidapi-bulk-dns-email-auth-checker`):
  - Explicitly name the exact verified live rollback builds:
    - `rapidapi-bulk-domain-availability-checker` (`gMl9VMInDYgvqeGz5`): rollback build **`0.1.2`**
    - `rapidapi-bulk-dns-email-auth-checker` (`24QRNGR7CUeiDnXgJ`): rollback build **`0.1.3`**
  - Include a check listing every commit touching each actor's `src/` between its live build (`aaddf8c7`) and the deploy SHA so no unintended side effects ride along with a redeploy.

### 3. Fix RapidAPI Hub OpenAPI Doc Rollback Step (No `api.apify.com` Re-upload)
- Update the RapidAPI Hub OpenAPI doc rollback procedure in the QA report so rollback **never** re-uploads `api.apify.com` (either define rollback as removing the uploaded OpenAPI spec on RapidAPI Hub, or generate clean `p.rapidapi.com` rollback copies).
- Optional quick polish if zero-risk in the same pass: drop the `"see the README, How to read the score"` reference in DNS `openapi.public.json` if Hub readers lack that README.

### Hard Constraints
- **DO NOT upload anything to RapidAPI Hub and DO NOT redeploy any private RapidAPI actor in this CR** — code, `$0` tests, and updated QA `READY` report on `main` only.
- **DO NOT touch any of the 5 auto-pushed public Apify Store actors** (`bulk-domain-availability-checker`, `domain-checkup-report`, `bulk-dns-email-auth-checker`, `sitemap-url-extractor`, `broken-link-auditor`).
- **`$0` AI spend** on all tests and QA; no setup steps for Dvir; no proposed ship dates.

## 3. Acceptance Tests

- With **no tier env var set**, an offline `$0` test passes an 11-name input to `rapidapi-bulk-domain-availability-checker` and an 11-domain input to `rapidapi-bulk-dns-email-auth-checker`, and both succeed (full caps `150` / `100` active).
- All RapidAPI actor and shared test suites (`test_rapidapi_tiers.py`, `test_rapidapi_latency.py`, `test_rapidapi_openapi.py`, `test_rapidapi_proxy.py`, plus all 3 actor suites) pass at `$0`.
- `apify-actors/shared/rapidapi_caps.py` and all 3 actor copies of `src/rapidapi_caps.py` are in sync.
- `docs/qa/2026-12-22-<sha>.md` is `READY`, names rollback builds `0.1.2` (availability) and `0.1.3` (DNS), lists every `src/` commit between `aaddf8c7` and `<sha>`, and defines a Hub OpenAPI doc rollback that never re-uploads `api.apify.com`.
- Reported in `docs/requests/DOM-TO-GAVRIEL.md`.

## 4. Feedback Loop

- Adding the 11-item default-env test and the QA `live-build..deploy-SHA` `src/` diff check permanently prevents unreleased free-tier/relay changes from silently throttling live paid RapidAPI customers.

## 5. Go-Live Gate

- Repo code + `$0` tests + updated QA `READY` report (`docs/qa/2026-12-22-<sha>.md`) on `main` only. Blocks Risk & Review re-check (`CLEAR`) -> Dvir's explicit yes for the 2-actor latency redeploy and 3-listing RapidAPI Hub docs upload.

## 6. Owner Approvals Needed

- **None for this CR** (code + `$0` QA on `main` only; no RapidAPI Hub upload or actor redeploy).
- **Required before live upload & redeploy:** Risk & Review `CLEAR` followed by Dvir's explicit yes (naming the listings, actors, deploy SHA, and rollback builds `0.1.2` / `0.1.3`).
