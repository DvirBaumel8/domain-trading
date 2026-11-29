# Mapping note: rapidapi-bulk-domain-availability-checker

Private, unpublished, unpriced. For RapidAPI Studio, set up later; nothing here creates a listing.

| Field | Value |
| --- | --- |
| Target URL | `https://api.apify.com/v2/actors/looped_kite~rapidapi-bulk-domain-availability-checker/run-sync-get-dataset-items?timeout=180` |
| Method | POST |
| Body | the lowered input of this actor (see `openapi/rapidapi-bulk-domain-availability-checker.yaml`), JSON, at most 256 KiB |
| Secret header name | `Authorization` |
| Secret header value | `Bearer RAPIDAPI_SECRET_APIFY_TOKEN`, entered only in RapidAPI Studio, never in this repo |
| Gateway timeout | 180 s (RapidAPI default and maximum; 504 on exceed) |

Notes:
- `timeout=180` must stay in the URL: the actor is pushed with 256 MB and, until a post-push PUT sets `timeoutSecs` to 180, `apify push` leaves the run timeout at its default, so a hung run could keep using compute after RapidAPI returns 504.
- Success is HTTP 201 with an array of dataset items. Over-cap input fails the run with `Actor.fail` and no network call; which status Apify returns for that (400 or other) is unverified until a later live over-cap call.
- Apify run-sync waits at most 300 s and then returns 408 without aborting the run.
