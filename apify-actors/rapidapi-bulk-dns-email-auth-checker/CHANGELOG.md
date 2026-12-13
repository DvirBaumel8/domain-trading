# Changelog

## Unreleased
- Plans (CR-rapidapi-free-tier-caps): free-plan caps by default (10 unique domains (an omitted `maxDomains` means 10)), paid caps only for a tier set by the verified relay; schema defaults removed from the tiered limits; per-plan daily compute breaker, off by default.

## 0.1.2
- Cap lowered to 100 unique domains (was sized from local timings, not 1/16 core at 256 MB). DoH client is HTTP/2 on one small pool. Time guard: after 120 s no new domain is started and the run fails with `Time limit: checked N of M domains in 120 s. Send fewer domains (at most 100) per call.` No partial list is returned.

## 0.1
- Private RapidAPI proxy copy of the public actor: hard input caps (`src/rapidapi_caps.py`, rejected with `Actor.fail` before any network), no pay-per-event charging, `timeoutSecs` 180 in `actor.json` (ignored by `apify push`; a post-push PUT is needed later). Unpublished and unpriced.
