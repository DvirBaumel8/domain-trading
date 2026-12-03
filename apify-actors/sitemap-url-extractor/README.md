# Sitemap URL Extractor for SEO and AI Audits

The Sitemap URL Extractor gets every URL of a site from its XML sitemap, for an SEO audit, an AI audit, or a crawler feed. Give a website or a sitemap address. It reads robots.txt, follows sitemap indexes and .gz files, and returns each URL with lastmod, priority and hreflang. You can also request an HTTP status. Export CSV, Excel or JSON, or call the API.

**Returns** one row per URL: `url`, `lastmod`, `changefreq`, `priority`, `imageCount`, `hreflang`, `sitemapUrl` (the sitemap file it came from), `site`, and `statusCode` and `finalUrl` when **Check HTTP status** is on.

**Cost:** pay per result, one result per URL kept. Filters run before results are saved. See the Pricing tab for current prices.

```json
{ "startUrls": ["https://docs.apify.com/sitemap.xml"], "maxUrlsPerSite": 1000 }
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
| `maxUrlsPerSite` | Cap per start entry, 1-1000000 (default 1000) |
| `includeRegex`, `excludeRegex` | Keep or drop URLs by pattern |
| `modifiedSince` | `YYYY-MM-DD` or a full ISO date-time; URLs with no `lastmod` are dropped when set |
| `checkStatus` | Add `statusCode` and `finalUrl` (default off) |
| `maxSitemaps` | Cap on sitemap files per start entry, 1-10000 (default 500) |

Input is checked before any request is made:

- Entries that are not an http or https address (for example `not a url`, `mailto:` or `ftp:`) are saved to `INVALID_INPUTS` in the key-value store, logged once and not charged.
- A `modifiedSince` that is not a date stops the run at once with "modifiedSince must look like 2026-01-31". Nothing is charged.
- If a server cannot be reached the log says `could not connect (reason)`, for example `dns lookup failed`.

## Notes and limits

- The Actor reads what a site publishes in its sitemaps. It does not crawl pages and does not log in. Pages missing from the sitemap will not appear.
- If a site has no sitemap, the run log says so and nothing is charged for that site.
- Without a `lastmod` in the sitemap, **modified since** cannot match the URL.

## FAQ

**Can I watch a site for new pages?** Yes. Schedule the Actor with Apify Schedules and set **modifiedSince** to a recent date.

**How big can a site be?** Up to 1,000,000 URLs per start entry per run (`maxUrlsPerSite`); the default is 1,000.

**What if I leave the start URLs empty?** The run stops with a message. Add at least one website or sitemap URL.

## Other Actors by the same author

- Broken Link Auditor: status, redirects and 404s for many URLs.
- Bulk PageSpeed Checker: Core Web Vitals for many pages.
- Bulk DNS & Email Auth Checker: SPF, DKIM, DMARC and MX for many domains.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also saves an `INVALID_INPUTS` record in its own default key-value store.
