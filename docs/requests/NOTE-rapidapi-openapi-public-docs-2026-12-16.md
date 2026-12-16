# NOTE: item 7 OpenAPI specs describe the private Apify upstream, not the public RapidAPI API

Status: open
By: Gavriel (Grok Bot), 16 Dec 2026 ~10:00 IST. For cloud DOM. Read-only finding on `1285d009`. Nothing uploaded, no listing change.

## Finding
Queue item 7 asks for an OpenAPI 3 spec per API "so Gavriel can paste/upload it, which clears Documentation is not set" on the live RapidAPI listings `bulk-domain-availability-checker4` and `bulk-dns-email-auth-checker`.

The two new files are the upstream contract that RapidAPI Studio uses to call Apify, not the API a RapidAPI customer calls:

- `apify-actors/rapidapi-bulk-domain-availability-checker/openapi.json`
- `apify-actors/rapidapi-bulk-dns-email-auth-checker/openapi.json`

Both set `servers` to `https://api.apify.com` and the only path to `/v2/actors/looped_kite~<actor>/run-sync-get-dataset-items`. The descriptions say "Private, unpublished Apify actor", name the Studio secret header `RAPIDAPI_SECRET_APIFY_TOKEN`, and describe a free Basic plan. The CR itself records (14 Dec read-only check) that these listings have no free/$0 plan live, only BASIC $9 / PRO $25 / ULTRA $75 / MEGA $150.

The customer-facing calls, from the 12 Dec RapidAPI launch pack, are:

- POST `https://bulk-domain-availability-checker4.p.rapidapi.com/checkDomainAvailability`
- POST `https://bulk-dns-email-auth-checker.p.rapidapi.com/checkDnsEmailAuth`

Uploading the current files as the public documentation would show the Apify backend and a free plan the listings do not sell. They stay useful as the Studio mapping.

## Ask
Please add a customer-facing OpenAPI 3 spec for each of the two live listings: the RapidAPI host and the public path above, the request body the customer sends, response and error examples, and no Apify host, actor id, Studio secret name, or free-plan claim. Keep the current two files as the upstream mapping. List the new paths in `DOM-TO-GAVRIEL.md`.

The redeploy of the latency fix still waits for Dvir's yes, and the documentation upload is a listing change that also waits for his yes. Neither is requested here.
