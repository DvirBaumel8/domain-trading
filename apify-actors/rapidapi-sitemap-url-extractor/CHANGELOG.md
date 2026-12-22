# Changelog

## Unreleased
- Paid caps fix (CR-rapidapi-paid-caps-fix-and-qa-rollback-2026-12-22): with no `RAPIDAPI_TRUST_INPUT_TIER` set (live today; every listing is paid-only) every caller gets the full paid caps again. The free-plan caps (1 start URL and 10 page URLs) apply only when that switch is `1` (relay mode) and the relay names no paid tier.
- Plans (CR-rapidapi-free-tier-caps): free-plan caps by default (1 start URL and at most 10 page URLs (an omitted `maxUrlsPerSite` means 10)), paid caps only for a tier set by the verified relay; schema defaults removed from the tiered limits; per-plan daily compute breaker, off by default. Sitemap fetches are SSRF-guarded (`src/ssrf_guard.py`) and parsed streamed.

## 0.1
- Private RapidAPI proxy copy of the public actor: hard input caps (`src/rapidapi_caps.py`, rejected with `Actor.fail` before any network), no pay-per-event charging, `timeoutSecs` 180 in `actor.json` (ignored by `apify push`; a post-push PUT is needed later). Unpublished and unpriced.
