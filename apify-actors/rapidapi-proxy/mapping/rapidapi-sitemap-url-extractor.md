# Mapping note: rapidapi-sitemap-url-extractor

The Apify actor is private and unpriced. The RapidAPI listing is public (Hub host `sitemap-url-extractor3.p.rapidapi.com`, Gavriel's NOTE of 22 Dec 2026). Nothing here changes the listing.

| Field | Value |
| --- | --- |
| Target URL | `https://api.apify.com/v2/actors/looped_kite~rapidapi-sitemap-url-extractor/run-sync-get-dataset-items?timeout=180` |
| Method | POST |
| Body | the lowered input of this actor (see `../rapidapi-sitemap-url-extractor/openapi.json`), JSON, at most 256 KiB |
| Secret header name | `Authorization` |
| Secret header value | `Bearer RAPIDAPI_SECRET_APIFY_TOKEN`, entered only in RapidAPI Studio, never in this repo |
| Gateway timeout | 180 s (RapidAPI default and maximum; 504 on exceed) |

Notes:
- `timeout=180` must stay in the URL: the actor is pushed with 256 MB and, until a post-push PUT sets `timeoutSecs` to 180, `apify push` leaves the run timeout at its default, so a hung run could keep using compute after RapidAPI returns 504.
- Success is HTTP 201 with an array of dataset items. Over-cap input fails the run with `Actor.fail` and no network call; which status Apify returns for that (400 or other) is unverified until a later live over-cap call.
- Apify run-sync waits at most 300 s and then returns 408 without aborting the run.
- Plans (Dvir's yes, 12 Dec 2026): free Basic plan, 50 requests a month, hard limit, no overage, 1 start URL and at most 10 URLs a request; paid Pro, Ultra and Mega plans keep the full limits.
- The plan is honoured only through the relay (`shared/rapidapi_relay.py`): it checks `X-RapidAPI-Proxy-Secret`, then reads `X-RapidAPI-Subscription` and sets the `rapidapiTier` field. The actor trusts that field only when `RAPIDAPI_TRUST_INPUT_TIER=1` is set on it; otherwise every call gets the free limits.
- Daily compute breaker per plan (`RAPIDAPI_CU_BREAKER_ENABLED`, off by default): when the free plan's day is used up, free calls fail with "Daily capacity reached for this plan" and paid calls go on.
