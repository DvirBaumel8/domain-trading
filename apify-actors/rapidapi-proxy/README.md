# rapidapi-proxy

Contract files for calling three private, unpublished, unpriced Apify actors through RapidAPI (run-sync, 180 s gateway timeout). Nothing here creates a listing, sets prices or quotas, or talks to Apify.

- OpenAPI 3 per tool (base URL `https://api.apify.com`, POST run-sync, required `timeout=180`, request and response examples, error shapes): `../rapidapi-bulk-domain-availability-checker/openapi.json`, `../rapidapi-bulk-dns-email-auth-checker/openapi.json` (the Studio upstream mapping; never the public docs) and `openapi/rapidapi-sitemap-url-extractor.yaml`.
- Customer-facing OpenAPI 3 for the two live listings (RapidAPI host and public path, RapidAPI key headers, no backend host, actor id, secret or plan): `openapi.public.json` in the same two folders. Generated from `openapi.json` by `../tools/rapidapi_public_openapi.py`; upload these as the listing documentation.
- `mapping/` - one note per tool: target URL, method, secret header `Authorization` with the value `Bearer RAPIDAPI_SECRET_APIFY_TOKEN`, entered only in RapidAPI Studio.
- `scripts/live_run_sync_test.py` - a manual check for one private actor (needs `APIFY_TOKEN` and `APIFY_ACTOR_ID` in the environment). It refuses the public actors. Not run by the tests.
- Caps source: `../shared/rapidapi_caps.py`, vendored into each actor as `src/rapidapi_caps.py`. Free Basic plan (50 requests a month, hard limit, no overage; Dvir's yes 12 Dec 2026): 10 domains or names, or 1 start URL and 10 URLs. Paid Pro, Ultra and Mega keep 100 / 150 / 400. No tier, or an unknown one, is free.
- Relay: `../shared/rapidapi_relay.py` (stdlib only, code only, not deployed). It checks `X-RapidAPI-Proxy-Secret` against env `RAPIDAPI_PROXY_SECRET` in constant time (403 otherwise), then reads `X-RapidAPI-Subscription`, overwrites any client `rapidapiTier`, rejects over-cap input (400), applies the breaker (429), cuts the upstream call at 170 s with a JSON 504 (before the 180 s gateway) and masks every upstream error. An actor trusts `rapidapiTier` only with `RAPIDAPI_TRUST_INPUT_TIER=1` in its environment.
- Breaker: `../shared/rapidapi_cu_breaker.py`, vendored as `src/rapidapi_cu_breaker.py`. Per UTC day and per plan (`free`, `paid`), limits `RAPIDAPI_FREE_DAILY_CU_LIMIT` (1.0) and `RAPIDAPI_PAID_DAILY_CU_LIMIT` (20); off unless `RAPIDAPI_CU_BREAKER_ENABLED=1`.
- Where the relay runs is Dvir's decision: our own host calling the tool code directly (no Apify compute, no Apify AUP section 9 question), or a proxy in front of these actors after Apify's written AUP section 9 approval. Nothing is built for either live path yet.

The actors do not exist on Apify yet. They need a separate yes before any push, and `apify push` ignores `timeoutSecs`, so a post-push PUT of the run options is needed later.
