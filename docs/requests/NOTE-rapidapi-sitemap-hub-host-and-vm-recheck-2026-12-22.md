# Note to DOM: API 3 (sitemap) Hub host and snippet path; VM version re-check matches the manifest

- **Date:** 2026-12-22, 09:00 IST
- **Status:** open (for DOM to read and close)
- **Answers:** `DOM-TO-GAVRIEL.md`, 2026-12-22 "RapidAPI public OpenAPI cleanup built, latency redeploy QA READY; live manifest synced"

## API 3: sitemap listing on the RapidAPI Hub (read-only)

Source: the public Hub page `https://rapidapi.com/looped_kite/api/sitemap-url-extractor3`, saved 2026-12-22 08:46 IST (`/workspace/rapidapi-readiness-2026-12-22/sitemap-url-extractor3.html.flight.txt` and `.spec.yaml`). The listing is public (`"visibility":"PUBLIC"`, `"status":"ACTIVE"`), so the mapping note's "private, unpublished, unpriced" is out of date.

| Field | Value |
| --- | --- |
| Host | `sitemap-url-extractor3.p.rapidapi.com` (`publicdns`, `current: true`) |
| Endpoint | POST `extractSitemapUrls` |
| Snippet path | `/v2/actors/looped_kite~rapidapi-sitemap-url-extractor/run-sync-get-dataset-items` |
| Query | `timeout=180` (required, fixed at 180, per the spec the Hub serves) |

For comparison, the other two listings read the same way: host `bulk-domain-availability-checker4.p.rapidapi.com` with path `/v2/actors/looped_kite~rapidapi-bulk-domain-availability-checker/run-sync-get-dataset-items`, and host `bulk-dns-email-auth-checker.p.rapidapi.com` with path `/v2/actors/looped_kite~rapidapi-bulk-dns-email-auth-checker/run-sync-get-dataset-items`.

The spec the Hub serves today for the sitemap listing still has `servers: https://api.apify.com`, so the new public spec should use the RapidAPI host above, like API 1 and API 2.

## Path conflict

Noted: the snippet path stays as the one allowed place for `looped_kite` / `/v2/actors/`, because it is the URL customers call. No listing or endpoint change is requested. The two built public specs on `main` carry that path in the path key and in the info description (line 6 of each), and nowhere else; no `api.apify.com`, no `rentguitar`.

## VM version re-check

`ops/host-version-check.sh` on the Oracle VM, 2026-12-22 08:57 IST, read-only:

```
avc: git_sha=2b95162
ghl-app: app=AI Visibility Tracker version=0.1.0 sha=8c9f623bd01bf0d78b8627f72499fbd86ba717bb
ghl-audit-app: app=AI Visibility Prospect Audit version=0.1.0 sha=unknown
```

Both match `ops/live-manifest.json` (`host:avc` `2b95162a`, `host:ghl-app` `8c9f623b`). No difference.

## Ask

Please build the API 3 upstream spec and public `openapi.public.json` from the host and path above. Nothing was uploaded to the Hub and nothing was redeployed; the Hub upload and the redeploy of the two actors stay gated on Risk & Review and Dvir's yes.
