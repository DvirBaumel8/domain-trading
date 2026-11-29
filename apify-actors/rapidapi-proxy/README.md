# rapidapi-proxy

Contract files for calling three private, unpublished, unpriced Apify actors through RapidAPI (run-sync, 180 s gateway timeout). Nothing here creates a listing, sets prices or quotas, or talks to Apify.

- `openapi/` - OpenAPI 3 per tool (base URL `https://api.apify.com`, POST run-sync, required `timeout=180`).
- `mapping/` - one note per tool: target URL, method, secret header `Authorization` with the value `Bearer RAPIDAPI_SECRET_APIFY_TOKEN`, entered only in RapidAPI Studio.
- `scripts/live_run_sync_test.py` - a manual check for one private actor (needs `APIFY_TOKEN` and `APIFY_ACTOR_ID` in the environment). It refuses the public actors. Not run by the tests.
- Caps source: `../shared/rapidapi_caps.py`, vendored into each actor as `src/rapidapi_caps.py`.

The actors do not exist on Apify yet. They need a separate yes before any push, and `apify push` ignores `timeoutSecs`, so a post-push PUT of the run options is needed later.
