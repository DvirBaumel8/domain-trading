# Sitemap URL extractor (private RapidAPI proxy)

**Private RapidAPI proxy copy. Unpublished and unpriced.** Not for the Store. It is the same checker as `sitemap-url-extractor` with hard input caps and no pay-per-event charging, meant to be called through Apify run-sync (`/v2/actors/looped_kite~rapidapi-sitemap-url-extractor/run-sync-get-dataset-items?timeout=180`) behind RapidAPI, whose gateway times out at 180 seconds. The Apify token is a secret named `RAPIDAPI_SECRET_APIFY_TOKEN` that is set only in RapidAPI Studio later; it is never stored in this repo.

**Hard caps** (input over a cap is rejected with `Actor.fail` before any network call; nothing is clamped or truncated):

- 3 start URLs, 10 sitemap files per site (`maxSitemaps`)
- 400 page URLs per site and in total (`maxUrlsPerSite`); 80 when `checkStatus` is true
- discovery of the next start URL does not begin once the total is reached
- Request body: at most 256 KiB of JSON.

**Plans** (CR-rapidapi-free-tier-caps, 13 Dec 2026): the caps below are the paid-plan caps (Pro, Ultra, Mega). The free Basic plan (50 requests a month, hard limit) gets 1 start URL and at most 10 page URLs (an omitted `maxUrlsPerSite` means 10). The plan is read from the `rapidapiTier` field only when the actor's environment has `RAPIDAPI_TRUST_INPUT_TIER=1`, which is set only once a free plan exists and the verifying relay (`../shared/rapidapi_relay.py`) is the one path in. Without that switch (live today; every listing is paid-only) every call gets the paid caps. A per-plan daily compute breaker (`RAPIDAPI_CU_BREAKER_ENABLED=1`, off by default) fails a run with "Daily capacity reached for this plan" before any work.

**Run options:** 256 MB memory. `.actor/actor.json` sets `defaultRunOptions.timeoutSecs` to 180, but `apify push` ignores it, so a post-push PUT of the default run options is needed later. Always pass `timeout=180` on the run-sync URL as well.

**Returns** one row per URL: `url`, `lastmod`, `changefreq`, `priority`, `imageCount`, `hreflang`, `sitemapUrl` (the sitemap file it came from), `site`, and `statusCode` and `finalUrl` when **Check HTTP status** is on.

```json
{ "startUrls": ["https://docs.apify.com/sitemap.xml"], "maxUrlsPerSite": 20 }
```

## Step 1 of a site audit

This Actor is built to be the first step. Its output is a clean URL list that you can feed to other tools:

- **Broken Link Auditor**, another Actor by the same author: check the status and redirects of every URL.
- **Bulk PageSpeed Checker**, another Actor by the same author: Core Web Vitals for every page.
- Your own crawler, or an SEO or AI audit that needs the full list of pages.

Export the dataset as CSV, JSON or Excel, or read the `url` column through the API.

### Example output (illustrative, abridged)

```json
{
  "url": "https://www.example.com/blog/first-post",
  "lastmod": "2026-03-04",
  "changefreq": null,
  "priority": 0.8,
  "imageCount": 1,
  "hreflang": [{ "lang": "de", "url": "https://www.example.com/de/blog/first-post" }],
  "sitemapUrl": "https://www.example.com/sitemap.xml",
  "site": "https://www.example.com",
  "statusCode": null,
  "finalUrl": null
}
```

## What it does

- Finds sitemaps from `robots.txt` and common paths (`/sitemap.xml`, `/sitemap_index.xml`, `/sitemap-index.xml`, `/wp-sitemap.xml`, `/sitemap/sitemap.xml`), or reads the sitemap URL you give.
- Follows sitemap indexes, compressed `.xml.gz` files and plain-text sitemaps.
- Returns `lastmod`, `changefreq`, `priority`, image counts and `hreflang` alternates when the sitemap publishes them.
- Optional include and exclude regular expressions and a "modified since" date, applied before results are saved.
- Optional HTTP status check (HEAD, GET if HEAD is refused) for 404s and redirects.
- Parses XML with a safe parser (`defusedxml`).

## Input

| Field | Meaning |
|---|---|
| `startUrls` (required) | Websites or sitemap URLs, one per line |
| `maxUrlsPerSite` | Cap per start entry: 1-10 on the free plan; 1-400, or 1-80 with `checkStatus`, on paid plans (default: the plan's cap) |
| `includeRegex`, `excludeRegex` | Keep or drop URLs by pattern |
| `modifiedSince` | `YYYY-MM-DD` or a full ISO date-time; URLs with no `lastmod` are dropped when set |
| `checkStatus` | Add `statusCode` and `finalUrl` (default off) |
| `maxSitemaps` | Cap on sitemap files per start entry, 1-10 (default 10) |

Input is checked before any request is made:

- Entries that are not an http or https address (for example `not a url`, `mailto:` or `ftp:`) are saved to `INVALID_INPUTS` in the key-value store.
- A `modifiedSince` that is not a date stops the run at once with "modifiedSince must look like 2026-01-31".
- If a server cannot be reached the log says `could not connect (reason)`, for example `dns lookup failed`.

## Notes and limits

- The Actor reads what a site publishes in its sitemaps. It does not crawl pages and does not log in. Pages missing from the sitemap will not appear.
- If a site has no sitemap, the run log says so.
- Without a `lastmod` in the sitemap, **modified since** cannot match the URL.

## FAQ

**Can I watch a site for new pages?** Yes. Schedule the Actor with Apify Schedules and set **modifiedSince** to a recent date.

**How big can a site be?** At most 10 URLs per run on the free plan, 400 (80 with `checkStatus`) on paid plans; more is rejected. Only public addresses on the start site are fetched (robots.txt, sitemaps and every redirect); a private or local address is never contacted.

**What if I leave the start URLs empty?** The run stops with a message. Add at least one website or sitemap URL.

## Other Actors by the same author

- Broken Link Auditor: status, redirects and 404s for many URLs.
- Bulk PageSpeed Checker: Core Web Vitals for many pages.
- Bulk DNS & Email Auth Checker: SPF, DKIM, DMARC and MX for many domains.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also saves an `INVALID_INPUTS` record in its own default key-value store.
