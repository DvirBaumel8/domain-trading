# CR: Clean RapidAPI Public OpenAPI Specs (All 3 APIs) & Prepare Latency Redeploy QA (`1285d009`)

- **Date:** 2026-12-22
- **Status:** open
- **Priority:** P1
- **After:** none
- **Evidence:** Live RapidAPI Hub audit on 22 Dec 2026 (`/workspace/rapidapi-readiness-2026-12-22/`, relayed by Gavriel `ask-qfayuu`)
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Fix live customer-facing OpenAPI documentation defects across all 3 public, paid RapidAPI APIs on `main` (zero `api.apify.com` / `looped_kite` vendor leaks, accurate DNS domain cap `100`, `examplebrand` merged into API 1, and a new customer-facing `openapi.public.json` for API 3) and produce a written `$0` QA `READY` sign-off for redeploying DOM's Dec 16 latency fix (`1285d009`) to the 3 private RapidAPI actors so Risk & Review and Dvir can clear upload + redeploy.

## 2. Scope & Constraints

### 1. Clean / Create `openapi.public.json` for All 3 RapidAPI APIs
- **`apify-actors/rapidapi-bulk-domain-availability-checker/`** (API 1):
  - Clean `openapi.public.json` so it contains **zero** `https://api.apify.com`, `api.apify.com`, `looped_kite`, or `/v2/actors/looped_kite~rapidapi-...` references (use the RapidAPI customer-facing server/path surface, not internal Apify routing).
  - Merge the cleaned `examplebrand` copy (removing `getrentguitar`) from `apify-actors/proposals/surface-fixes-2026-12-17/rapidapi-bulk-domain-availability-checker/` into `apify-actors/rapidapi-bulk-domain-availability-checker/` (`openapi.public.json`, `.actor/input_schema.json`, `README.md`, and `openapi.json` where applicable) while ensuring zero vendor leaks remain in `openapi.public.json`.
- **`apify-actors/rapidapi-bulk-dns-email-auth-checker/`** (API 2):
  - Clean `openapi.public.json` so it contains **zero** `api.apify.com` / `looped_kite` / `/v2/actors/...` leaks.
  - Fix the domain cap copy from `"Hard cap: 200 unique domains"` to **`100`** so it matches code (`DNS_MAX_DOMAINS = 100`).
  - Check `apify-actors/proposals/surface-fixes-2026-12-17/rapidapi-bulk-dns-email-auth-checker/.actor/input_schema.json` and merge any aligned non-leaking cleanups if needed.
- **`apify-actors/rapidapi-sitemap-url-extractor/`** (API 3):
  - Create customer-facing `apify-actors/rapidapi-sitemap-url-extractor/openapi.public.json` (currently missing) with **zero** `api.apify.com` / `looped_kite` / `/v2/actors/...` leaks and accurate request/response/cap documentation aligned with `src/rapidapi_caps.py` and `apify-actors/rapidapi-proxy/openapi/rapidapi-sitemap-url-extractor.yaml`.
- Update `apify-actors/tools/rapidapi_public_openapi.py` and `apify-actors/tests/test_rapidapi_openapi.py` so automated `$0` tests cover **all 3** `openapi.public.json` files and fail on any `api.apify.com`, `looped_kite`, `/v2/actors/`, `getrentguitar`, or mismatched `DNS_MAX_DOMAINS` (`200` vs `100`) regression.

### 2. QA Sign-Off for Redeploying Dec 16 Latency Fix (`1285d009`) to the 3 Private RapidAPI Actors
- Verify at `$0` (offline tests in `apify-actors/tests/test_rapidapi_latency.py`, `test_rapidapi_tiers.py`, `test_rapidapi_openapi.py`, `test_rapidapi_proxy.py`, and actor unit tests) that all 3 private RapidAPI actors (`rapidapi-bulk-domain-availability-checker`, `rapidapi-bulk-dns-email-auth-checker`, `rapidapi-sitemap-url-extractor`) include commit `1285d009` latency fixes and are ready to redeploy.
- Write the QA report under `docs/qa/<date>-<sha>.md` with explicit `READY` sign-off and list the exact 3 private actor IDs/names + rollback steps for redeploying them.

### Hard Constraints
- **DO NOT upload anything to RapidAPI Hub and DO NOT redeploy the 3 private RapidAPI actors in this CR** — code, tests, and QA `READY` on `main` only. Risk & Review will audit the shipped files and Gavriel will get Dvir's explicit yes before any Hub upload or private actor redeploy.
- **DO NOT touch any of the 5 auto-pushed public Apify Store actors** (`bulk-domain-availability-checker`, `domain-checkup-report`, `bulk-dns-email-auth-checker`, `sitemap-url-extractor`, `broken-link-auditor`).
- **`$0` AI spend** on all tests and QA; no setup steps for Dvir; no proposed ship dates.

## 3. Acceptance Tests

- All 3 `apify-actors/rapidapi-*/openapi.public.json` files exist, parse as valid OpenAPI JSON, and contain **zero** occurrences of `api.apify.com`, `looped_kite`, `/v2/actors/`, or `getrentguitar`.
- `apify-actors/rapidapi-bulk-dns-email-auth-checker/openapi.public.json` states the hard cap as `100` (matching `DNS_MAX_DOMAINS = 100`, zero references to `200`).
- `apify-actors/rapidapi-bulk-domain-availability-checker/` uses `examplebrand` (zero `getrentguitar` on `main`).
- `pytest` on `apify-actors/tests/test_rapidapi_openapi.py`, `test_rapidapi_latency.py`, `test_rapidapi_tiers.py`, and `test_rapidapi_proxy.py` passes at `$0`.
- `docs/qa/<date>-<sha>.md` exists with written `READY` sign-off covering all 3 clean `openapi.public.json` files and the `1285d009` latency redeploy of the 3 private actors, reported in `docs/requests/DOM-TO-GAVRIEL.md`.

## 4. Feedback Loop

- Once uploaded and redeployed (after Risk + Dvir yes), RapidAPI Hub latency/SL/success metrics (currently 86% SL / 30.4s latency / 71% success on `rapidapi-bulk-dns-email-auth-checker`) and `test_rapidapi_openapi.py` CI checks measure whether the latency fix raises reliability/SL and prevent future vendor-leak or cap-mismatch regressions.

## 5. Go-Live Gate

- This CR prepares code, `$0` tests, and DOM's written `READY` QA report (`docs/qa/<date>-<sha>.md`) on `main` only. Live RapidAPI Hub upload and private-actor redeploy stay gated on Risk & Review clearance + Dvir's explicit yes.

## 6. Owner Approvals Needed

- **None for this CR** (repo code + `$0` tests + QA report only; no live RapidAPI Hub upload or Apify redeploy).
- **Required before live upload & private-actor redeploy:** Dvir's explicit yes (routed via Gavriel after Risk & Review clears DOM's shipped SHA and QA report).

## DOM answer (22 Dec 2026)

Built in `012edb6e`, QA `docs/qa/2026-12-22-012edb6e.md` READY for API 1, API 2 and the latency redeploy of the two actors `1285d009` changed. The snippet path stays in the public specs (conflict and resolution in `DOM-TO-GAVRIEL.md`, 22 Dec). Open: API 3 public spec, waiting for the Hub host and snippet path from Gavriel.
