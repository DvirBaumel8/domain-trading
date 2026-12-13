# Changelog

## Unreleased
- Plans (CR-rapidapi-free-tier-caps): free-plan caps by default (1 start URL and at most 10 page URLs (an omitted `maxUrlsPerSite` means 10)), paid caps only for a tier set by the verified relay; schema defaults removed from the tiered limits; per-plan daily compute breaker, off by default. Sitemap fetches are SSRF-guarded (`src/ssrf_guard.py`) and parsed streamed.

## 0.1
- Private RapidAPI proxy copy of the public actor: hard input caps (`src/rapidapi_caps.py`, rejected with `Actor.fail` before any network), no pay-per-event charging, `timeoutSecs` 180 in `actor.json` (ignored by `apify push`; a post-push PUT is needed later). Unpublished and unpriced.
