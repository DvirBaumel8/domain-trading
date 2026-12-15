# CR-rapidapi-latency-and-docs-2026-12-14: FIX RapidAPI domain-availability and DNS-auth APIs (latency, service level, docs)

Status: FIX (stabilization sweep, Gavriel walk-through 14 Dec). Build now. Severity MEDIUM (86% service level and 15s/30s latency hurt RapidAPI ranking and any paying caller).
By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026. Who builds: cloud DOM (`@claude` workflows off). Rules: FIX under the 14 Dec stabilization freeze; no secrets; `$0` AI spend (tests fake/offline); no new switches turned on; zero deploy/publish/money; no setup steps for Dvir. Nothing goes live without DOM's E2E sign-off + a READY `docs/qa/<date>.md`.

## 1. Goal
`bulk-domain-availability-checker4` and `bulk-dns-email-auth-checker` on RapidAPI answer fast and reliably, with documentation shown.

## 2. Scope & Constraints (`apify-actors/rapidapi-*`, `rapidapi-proxy`)
1. **Latency + errors:** find why calls take ~15s/30s and ~14% fail (cold start, serial lookups, RDAP/DoH timeouts, proxy). Fix with: per-lookup timeouts, bounded concurrency, short cache for repeated names, a fast path for single-item calls, and a clear 4xx/5xx JSON error instead of timeouts. Target: p95 ≤ 5s for 1 item and ≤ 15s for 10 items in offline benchmark with fake DNS/RDAP latency; no unhandled timeout.
2. **Docs:** generate an OpenAPI 3 spec per API (endpoints, params, examples, errors) in the repo so Gavriel can paste/upload it, which clears "Documentation is not set".
3. **Plans (Gavriel, out of repo):** correction 14 Dec 19:1x (Gavriel's read-only check): the availability, dns-email-auth and sitemap listings have NO free/$0 plan live, only BASIC $9 / PRO $25 / ULTRA $75 / MEGA $150. This CR does not assume a free tier. The capped free plan from CR-rapidapi-free-tier-caps stays code-only behind its OFF switch; adding it on the listing is a listing-side change Gavriel makes in the browser after Dvir's yes, only once that CR's code is live. Nothing to hide.

## 3. Acceptance Tests ($0, offline)
Benchmark with fake slow upstreams meets the targets; error paths return JSON; OpenAPI specs validate; existing SSRF/CU-breaker tests pass.

## 4. Feedback Loop
Weekly QA records p95 latency and error rate from the offline benchmark; Revenue reads RapidAPI's live service level weekly.

## 5. Go-Live Gate
Standard gate; redeploy of the API hosts only with Dvir's yes.

## 6. Owner Approvals Needed
Redeploy and listing/plan changes: Dvir's yes. Code: none.

## Note (15 Dec 2026, readiness audit): where the specs go
Put the OpenAPI specs in `apify-actors/rapidapi-<name>/openapi.json` and list the paths in `DOM-TO-GAVRIEL.md`. The capped free plan stays code-only behind its OFF switch; no listing change is DOM's (Gavriel's, with Dvir's yes, after the code is live).
