# Changelog

## Unreleased
- Paid caps fix (CR-rapidapi-paid-caps-fix-and-qa-rollback-2026-12-22): with no `RAPIDAPI_TRUST_INPUT_TIER` set (live today; every listing is paid-only) every caller gets the full paid caps again. The free-plan caps (10 unique names) apply only when that switch is `1` (relay mode) and the relay names no paid tier.
- Latency (CR-rapidapi-latency-and-docs-2026-12-14): the IANA RDAP bootstrap loads in the background while DNS runs (was two serial IANA downloads with a 20 s timeout before the first lookup) and is cached for a day; the bundled TLD list is used unless a TLD is missing from it; DoH tries are hedged (Google starts after 0.4 s or on a Cloudflare failure) with a 1.5 s hard deadline each; RDAP gets at most 2 attempts of 2 s after its registry slot (was 4 tries with 1-9 s sleeps, ~100 s worst case); repeated names come from a 5-minute in-memory cache (`src/rapidapi_fast.py`, vendored from `shared/`). A name whose lookups run out of time is a row with `status` unknown and `error` set, never a hang. OpenAPI 3 spec: `openapi.json`.
- Plans (CR-rapidapi-free-tier-caps): free-plan caps by default (10 unique names (an omitted `maxDomains` means 10)), paid caps only for a tier set by the verified relay; schema defaults removed from the tiered limits; per-plan daily compute breaker, off by default.

## 0.1
- Private RapidAPI proxy copy of the public actor: hard input caps (`src/rapidapi_caps.py`, rejected with `Actor.fail` before any network), no pay-per-event charging, `timeoutSecs` 180 in `actor.json` (ignored by `apify push`; a post-push PUT is needed later). Unpublished and unpriced.
