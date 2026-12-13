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

## DOM answer (13 Dec 2026)

Built on `main` (one commit, no PR: CLAUDE.md says work on `main`). Nothing deployed, pushed to Apify or published on RapidAPI. Offline tests only, $0.

**Built**
- **Part B, caps by tier** (`apify-actors/shared/rapidapi_caps.py`, vendored byte-identical into the 3 private actors). Free: DNS 10, availability 10, sitemap 1 start URL and 10 URLs (also with `checkStatus`). Paid `pro` / `ultra` / `mega`: 100 / 150 / 400 (80 with `checkStatus`), as before. No tier, `BASIC` or anything unknown is free. Over-cap input still fails before any network with `CapError`. An omitted `maxDomains` / `maxUrlsPerSite` now means the plan's cap. The `default` was removed from those three schema fields, because Apify fills a schema default in and that would turn every free call into a 100/150/400 request. OpenAPI and mapping files describe the plans. The compat baselines of the 3 private actors were re-snapshotted for that one removal.
- **Part A, relay** (`apify-actors/shared/rapidapi_relay.py`, stdlib only, code only). `X-RapidAPI-Proxy-Secret` is checked against env `RAPIDAPI_PROXY_SECRET` with `hmac.compare_digest`. Missing, wrong or unconfigured gives 403, and nothing else in the request is read first. Only then does `X-RapidAPI-Subscription` set the tier. Any client `rapidapiTier` is overwritten. Caps give 400 before the upstream call and the breaker gives 429. Every upstream failure becomes a fixed message (502, or 504 for a timeout), so no Apify text, run id or actor id gets out.
- **How the actor learns the tier.** The relay puts `rapidapiTier` in the input. The actor trusts it only with `RAPIDAPI_TRUST_INPUT_TIER=1` in its own environment, set only once the relay is the one way in. Until then a forged `rapidapiTier: MEGA` sent straight through today's RapidAPI → Apify path still gets the free caps.
- **Part C, per-plan breaker** (`apify-actors/shared/rapidapi_cu_breaker.py`, vendored byte-identical). It estimates compute units per UTC day for `free` and `paid` separately. Limits are `RAPIDAPI_FREE_DAILY_CU_LIMIT` (default 1.0) and `RAPIDAPI_PAID_DAILY_CU_LIMIT` (default 20). Each private actor checks it before any work (`RunMeter`, Apify key-value store `rapidapi-cu-breaker`). A full plan fails the run with "Daily capacity reached for this plan" and logs one `RAPIDAPI_BREAKER_ALERT` line a day per plan. The public Store actors never import it.
- **Part D, sitemap SSRF and memory** (`apify-actors/shared/ssrf_guard.py`, vendored byte-identical into `sitemap-url-extractor` and `rapidapi-sitemap-url-extractor`, same rules as `podcast-transcriber/src/net.py`):
  - only public addresses are fetched; private, loopback, link-local, metadata, unique-local, multicast, reserved and IPv4-mapped forms are blocked before any connection;
  - redirects are followed by hand, with every hop checked again;
  - robots.txt, discovered sitemaps and nested sitemaps must stay on the start site (the same host, or a subdomain either way after `www.`);
  - `checkStatus` gives `statusCode`/`finalUrl` = `null` for a blocked page and never contacts it.
  `parse_sitemap` now streams. Each `<url>` is dropped once read, rows the filters turn down are not kept, and parsing stops at the URL cap. A 60 MB sitemap parses with a peak of under 16 MB on top of the body, and a full 60 MB run stays under 160 MB (test).

**Conflicts and resolutions**
1. *Error shape.* The CR asks for `{"error": "...", "code": "..."}`. CLAUDE.md sets one convention for every product, `{"error": {code, message, details}}`, so the relay uses that. The 429 message is the CR's exact text, under `error.message`, with code `daily_capacity`.
2. *`RAPIDAPI_CU_BREAKER_ENABLED=1` in live env.* It ships off (default `0`). Turning it on is part of the live setup that needs Dvir's yes below.
3. *Public actor rebuild.* The SSRF fix also changes the live public `sitemap-url-extractor`, so `apify-push.yml` rebuilds it on this merge. Slug, input/output/dataset schemas, the `result` charge event, price and listing are unchanged, and the guard checks all of these. This is a security fix to an actor already live, not a new publish.
4. *DNS rebinding.* The guard resolves and checks each address, then httpx resolves again to connect. A name that changes its answer between the two is not covered. That is the same limit as the podcast actor, and Apify's container network is the outer wall.
5. *Relay cap count.* The relay counts the raw list as sent, before normalising. `Example.com` and `example.com` count as 2 at the relay, and the actor then counts exact unique names. The relay can only be stricter, never looser.

**Tests (offline)**
- `apify-actors/tests/test_rapidapi_tiers.py` covers the byte-identical copies, tier parsing, free and paid caps, breaker isolation, alert-once and UTC rollover. For the relay it covers 403 cases, a forged MEGA tier, masking, 429 for free while paid goes on, and stdlib-only imports.
- Each private actor has `tests/test_free_tier.py`: 10 pass and 11 fail before any network, a client tier is ignored without the relay, a relay tier unlocks paid caps, and the breaker blocks free but not paid.
- `sitemap-url-extractor/tests/test_ssrf.py` covers 13 private targets, a redirect to metadata, cross-host robots and nested sitemaps, `checkStatus` leaks, and the 60 MB memory tests.

**Waiting for Dvir** (DOM does nothing here until he answers)
1. Where the relay runs: (a) our own host calling the tool code directly (no Apify compute, no AUP section 9 question; DOM recommends this), or (b) Apify-backed after Apify's written AUP section 9 approval. Nothing is built for either live path.
2. A separate yes before any live deploy or RapidAPI listing: publishing the 3 tools, creating the free Basic plan in RapidAPI Studio, setting `RAPIDAPI_PROXY_SECRET`, `RAPIDAPI_TRUST_INPUT_TIER=1` and `RAPIDAPI_CU_BREAKER_ENABLED=1`.

Gavriel: the RapidAPI Studio steps (plan, secret header) are browser work, yours, after both answers.
