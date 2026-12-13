# CR-rapidapi-free-tier-caps-and-cu-breaker-2026-12-12: RapidAPI hard-capped free tier (max 10 items/req), relay auth + error masking, per-plan CU breaker & Sitemap SSRF fix

Status: APPROVED — Build Priority #3 of 4 (stabilization gate `Sign-off: READY` 13 Dec 2026, `main` CI green `5f1a8326`; code behind OFF switches only — do NOT publish RapidAPI or enable the free plan).
By: DOM Architect (Grok Bot) for Gavriel, 12–13 Dec 2026. Source: Dvir's approval (`t2228u`, 12 Dec 2026 22:09 IST) + Risk & Review / Gavriel review notes (12 Dec 2026 night).
Who builds: cloud DOM (the `@claude` issue workflows are off; this file is the request once promoted to `docs/requests/`).
Rules: at most 2 rounds; ONE PR to `main`; no secrets in any file; no AI call in any test (fake data, $0); keep vendored `src/rapidapi_caps.py` byte-identical to `apify-actors/shared/rapidapi_caps.py`.

## 0. Strategic Architecture Check (Before Building Relay — Apify AUP §9)
- **Important:** Apify AUP §9 prohibits reselling Apify Platform features without Apify's prior written approval. Because these 3 tools (DNS/email-auth check, domain availability RDAP, sitemap URL extraction) are lightweight Python endpoints that need **no Apify browser/proxy runtime**, hosting them directly behind our own thin HTTP server (e.g., on our existing Oracle VM / Render) instead of routing RapidAPI -> Apify gives **$0 Apify CU spend**, zero Apify error-string leakage, direct `X-RapidAPI-Proxy-Secret` verification, and zero AUP §9 resale risk.
- **Decision gate:** Dvir chooses in the morning report between (a) direct self-host for RapidAPI (recommended) or (b) Apify-backed proxy after obtaining Apify's written AUP §9 approval. All security, cap, SSRF, and per-plan breaker requirements below apply to **either** path.

## 1. Goal (What & Why)
- Dvir approved flipping our RapidAPI plan from no-free-tier ($9 Basic) to a **hard-capped free tier (50 req/mo, no overage)** so developers can click "Test Endpoint" in RapidAPI without a credit card and feed RapidAPI's popularity/discovery score.
- Today RapidAPI sends straight to Apify (`apify-actors/rapidapi-proxy/`). Without a verified relay, we cannot trust client-supplied `X-RapidAPI-Subscription` headers, Apify leaks internal error strings (`"Actor run did not succeed..."`, `"Field input.domains..."`), an uncapped free batch (`100–150` items) could burn our Apify CU, and `sitemap-url-extractor` has an SSRF/memory exposure on untrusted URLs.
- This CR hardens the RapidAPI tier enforcement (`<= 10` items/req on Free), validates `X-RapidAPI-Proxy-Secret`, masks upstream Apify errors, isolates the daily CU breaker to **per-plan** (so Free abuse never blocks paying Pro/Ultra/Mega users or Apify Store actors), and fixes Sitemap SSRF + 256 MB memory bounds before any RapidAPI listing goes live.

## 2. Scope & Constraints
1. **Part A — Verified RapidAPI relay + header trust + error masking (`apify-actors/rapidapi-proxy/`):**
   - **Never trust a client-sent `X-RapidAPI-Subscription` header.** Confirm whether Apify even forwards `X-RapidAPI-Subscription` natively; regardless, require a thin relay/proxy endpoint that:
     - Verifies `X-RapidAPI-Proxy-Secret` in constant time (`hmac.compare_digest`) against env `RAPIDAPI_PROXY_SECRET` (reject missing/wrong secret with `403`).
     - Reads the RapidAPI-injected `X-RapidAPI-Subscription` **only after** `X-RapidAPI-Proxy-Secret` verifies, and maps it to our internal tier (`free` / `pro` / `ultra` / `mega`).
     - Masks all upstream Apify error messages (never return `"Actor run did not succeed..."`, `"Field input.domains..."`, stack traces, or actor IDs to callers; return clean product JSON `{"error": "...", "code": "..."}`).
2. **Part B — Free-tier batch cap (`<= 10` items/req) in `apify-actors/shared/rapidapi_caps.py` + vendored copies + `rapidapi-proxy/` contracts:**
   - Add tier-aware cap constants to `apify-actors/shared/rapidapi_caps.py` (and sync byte-for-byte to all 3 private actors' `src/rapidapi_caps.py`):
     - DNS & Availability Free tier: `FREE_MAX_ITEMS = 10` (`DNS_MAX_DOMAINS`, `AVAILABILITY_MAX_NAMES`).
     - **Sitemap URL Extractor Free tier (explicit):** `1` start URL (`SITEMAP_FREE_MAX_START_URLS = 1`) and `max 10` returned URLs (`SITEMAP_FREE_MAX_URLS = 10`). If the caller omits `maxUrls` on Free tier, default it to `10` (or reject cleanly — never default to `400`!).
     - Default to **free-tier caps** whenever tier is `"free"` / `"BASIC"` or omitted/unrecognized (fail-safe: never fall back to paid 100–150/400 caps on an unknown tier).
     - Paid tiers (`PRO` / `ULTRA` / `MEGA`, verified via the relay) unlock the existing full caps (`100` DNS / `150` availability / `400` sitemap URLs).
   - Over-cap requests fail fast with `CapError` (`400`) before any network call (preserving existing no-truncation rule).
   - Update `apify-actors/rapidapi-proxy/mapping/*.md` and `openapi/*.yaml` to document the 50 req/mo hard-limit free Basic plan (no overage) and the exact Free item caps.
3. **Part C — Per-plan daily CU circuit breaker (`shared/rapidapi_cu_breaker.py`):**
   - Switch `RAPIDAPI_CU_BREAKER_ENABLED=1` (default `0` in offline tests, `1` in live env).
   - **Per-plan isolation (mandatory):** Track UTC-day estimated CU/runs **separately per plan** (e.g., `YYYY-MM-DD:free`, `YYYY-MM-DD:paid`) with a tight Free daily cap (`RAPIDAPI_FREE_DAILY_CU_LIMIT`, e.g. `1.0` CU/day) and a separate high safety cap for Paid (`RAPIDAPI_PAID_DAILY_CU_LIMIT`).
   - Free-tier abuse tripping the Free breaker **must never block paying Pro/Ultra/Mega customers or public Apify Store actors**.
   - When a plan's daily usage >= its limit, abort immediately before any DNS/HTTP work with `429` JSON `{"error": "Daily capacity reached for this plan"}` and emit at most one daily alert marker.
4. **Part D — Sitemap URL Extractor SSRF & memory hardening (`apify-actors/sitemap-url-extractor/` and private RapidAPI copy):**
   - In `normalize_start()` and every outbound HTTP fetch (including `robots.txt`, child sitemaps, and `checkStatus` probes):
     - Resolve hostnames and **block private, loopback, link-local, and cloud-metadata IPs** (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1`, `fc00::/7`, `fe80::/10`).
     - Disable unchecked automatic redirects: re-validate every redirect target's IP and enforce same-host (or same-registrable-domain) rules for `robots.txt` and nested sitemap fetches so cross-host SSRF is blocked.
     - Stop `checkStatus` from leaking `statusCode` or `finalUrl` on blocked/private targets (return a uniform blocked error without hitting the target).
     - Bound decompression/parsing memory and verify a 60 MB sitemap fixture stays safely within a 256 MB container ceiling without OOM.

**Out of scope:** Pushing the 3 private actors to Apify, deploying a new live host, or publishing listings on RapidAPI Studio (requires Dvir's architecture decision + separate publish yes).

## 3. Acceptance Tests (offline, fake data, $0)
1. Byte-equality test passes: `apify-actors/shared/rapidapi_caps.py` (and `rapidapi_cu_breaker.py`) are byte-identical to every private actor's `src/` copy.
2. Relay auth & error masking tests: missing/wrong `X-RapidAPI-Proxy-Secret` returns `403`; client-forged `X-RapidAPI-Subscription: MEGA` without valid proxy secret is rejected; upstream Apify error strings are never exposed in responses.
3. Free-tier / missing-tier cap tests: 10 items pass and 11 items raise `CapError` before network work on DNS and availability; Sitemap Free enforces `1` start URL + `max 10` URLs (and omitted `maxUrls` defaults to `10`, not `400`).
4. Paid-tier cap tests: verified paid tier allows up to existing limits (`100` DNS / `150` availability / `400` sitemap) and still rejects over-cap.
5. Per-plan circuit breaker tests (mocked store): tripping the `free` daily limit blocks subsequent `free` calls with `429` before network work while `paid` (`PRO`/`ULTRA`/`MEGA`) calls continue unaffected; counters reset on UTC day rollover.
6. Sitemap SSRF & memory tests: `127.0.0.1`, `10.0.0.1`, `169.254.169.254`, `http://[::1]/`, redirect-to-private-IP, and cross-host sitemap/`robots.txt` targets are all blocked before socket connect; `checkStatus` leaks neither `statusCode` nor `finalUrl` on blocked targets; bounded streaming/parser test handles a large (60 MB simulated/streamed) sitemap within a 256 MB memory budget.

## 4. Feedback Loop
- Weekly `$0` QA report (`docs/qa/<date>.md`) logs daily RapidAPI runs by plan (`free` vs `paid`), CU/compute consumed, breaker trips, SSRF blocks, and free-to-paid conversion once live.
- Kill rule: if RapidAPI free tier burns >$5/mo with 0 paid conversions after 60 days, lower `RAPIDAPI_FREE_DAILY_CU_LIMIT` or pause the free tier.

## 5. Go-Live Gate
- Ships behind OFF switches / unpublished locally, tested offline ($0 AI spend).
- Nothing deploys or publishes to RapidAPI until `docs/qa/2026-12-13.md` reaches `Sign-off: READY`, Dvir decides direct self-host vs. Apify written AUP §9 approval, DOM gives written E2E sign-off, Risk & Review clears, and Dvir gives a separate publish yes.

## 6. Owner Approvals Needed
- Free-tier policy (50 req/mo hard cap, `<= 10` items/req, daily CU breaker): **ALREADY APPROVED** by Dvir (`t2228u`, 12 Dec 2026 22:09 IST).
- **Pending Dvir decision:** Direct self-host of the 3 lightweight endpoints vs. requesting Apify's written AUP §9 approval.
- Separate one-tap yes still needed before any live deploy or publishing the RapidAPI listings.
