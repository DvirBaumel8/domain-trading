# Changelog

## Unreleased
- Paid caps fix (CR-rapidapi-paid-caps-fix-and-qa-rollback-2026-12-22): with no `RAPIDAPI_TRUST_INPUT_TIER` set (live today; every listing is paid-only) every caller gets the full paid caps again. The free-plan caps (10 unique domains) apply only when that switch is `1` (relay mode) and the relay names no paid tier.
- Latency (CR-rapidapi-latency-and-docs-2026-12-14): hedged DoH (Google starts after 0.4 s or on a Cloudflare failure) with a 1.5 s hard deadline per try (was 3 tries of httpx timeout 10 per phase plus sleeps, ~30 s per stuck answer); a 5-minute in-memory cache for repeated queries; each domain has a 10 s deadline and then becomes a row with `error` set, so one slow domain no longer runs the whole call into the 120 s guard (`src/rapidapi_fast.py`, vendored from `shared/`). The 120 s guard stays. OpenAPI 3 spec: `openapi.json`.
- Plans (CR-rapidapi-free-tier-caps): free-plan caps by default (10 unique domains (an omitted `maxDomains` means 10)), paid caps only for a tier set by the verified relay; schema defaults removed from the tiered limits; per-plan daily compute breaker, off by default.

## 0.1.2
- Cap lowered to 100 unique domains (was sized from local timings, not 1/16 core at 256 MB). DoH client is HTTP/2 on one small pool. Time guard: after 120 s no new domain is started and the run fails with `Time limit: checked N of M domains in 120 s. Send fewer domains (at most 100) per call.` No partial list is returned.

## 0.1
- Private RapidAPI proxy copy of the public actor: hard input caps (`src/rapidapi_caps.py`, rejected with `Actor.fail` before any network), no pay-per-event charging, `timeoutSecs` 180 in `actor.json` (ignored by `apify push`; a post-push PUT is needed later). Unpublished and unpriced.
