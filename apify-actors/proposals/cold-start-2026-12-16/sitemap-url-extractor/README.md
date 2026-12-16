# Sitemap URL Extractor: Every URL of a Site

Sitemap URL extractor: give a website or a sitemap address and get every page URL the site publishes in its sitemaps. Use the list for an SEO or AI audit, a migration check, or to feed a crawler.

**Returns** one row per URL: `url`, `lastmod`, `changefreq`, `priority`, `imageCount`, `hreflang`, `sitemapUrl` (the sitemap file it came from), `site`, and `statusCode` and `finalUrl` when **Check HTTP status** is on.

**Cost:** pay per result, one result per URL kept. Filters run before results are saved. See the Pricing tab for current prices.

```json
{ "startUrls": ["https://docs.apify.com/sitemap.xml"], "maxUrlsPerSite": 50 }
```

## Who it is for

- SEO specialists who need the full page list of a site for an audit.
- Teams planning a site migration who need every old URL.
- Developers feeding a crawler, a link checker or an AI pipeline with a clean URL list.
- Content teams watching a site for new or changed pages.

## How to use it

1. Put a website address (the Actor finds the sitemap) or a sitemap URL into **Start URLs**.
2. Optionally set **Max URLs per site**, include or exclude patterns, or a **Modified since** date.
3. Click **Start**.
4. Export the dataset as CSV, JSON or Excel, or read the `url` column through the API.

## Example output (illustrative)

A made-up row on a reserved domain. A real run returns what your site's sitemaps publish.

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
  "statusCode": 200,
  "finalUrl": "https://www.example.com/blog/first-post"
}
```

## What it does

- Finds sitemaps from `robots.txt` and common paths (`/sitemap.xml`, `/sitemap_index.xml`, `/wp-sitemap.xml` and others), or reads the sitemap URL you give.
- Follows sitemap indexes, compressed `.xml.gz` files and plain-text sitemaps.
- Returns `lastmod`, `changefreq`, `priority`, image counts and `hreflang` alternates when the sitemap publishes them.
- Applies include and exclude regular expressions and a "modified since" date before results are saved.
- Optional HTTP status check (HEAD, then GET if HEAD is refused) for 404s and redirects.
- Parses XML with a safe parser.

## Input

| Field | Meaning |
|---|---|
| `startUrls` (required) | Websites or sitemap URLs, one per line |
| `maxUrlsPerSite` | Cap per start entry, 1-1000000 (default 1000) |
| `includeRegex`, `excludeRegex` | Keep or drop URLs by pattern |
| `modifiedSince` | `YYYY-MM-DD` or a full ISO date-time; URLs with no `lastmod` are dropped when set |
| `checkStatus` | Add `statusCode` and `finalUrl` (default off) |
| `maxSitemaps` | Cap on sitemap files per start entry, 1-10000 (default 500) |

## Limits

- It reads what a site publishes in its sitemaps. It does not crawl pages and does not log in, so pages missing from the sitemap will not appear.
- If a site has no sitemap, the run log says so.
- Without a `lastmod` in the sitemap, **Modified since** cannot match the URL.
- Entries that are not an http or https address are saved to `INVALID_INPUTS` and logged once.

## Use it from the API

```bash
curl -X POST "https://api.apify.com/v2/acts/looped_kite~sitemap-url-extractor/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"startUrls": ["https://docs.apify.com/sitemap.xml"], "maxUrlsPerSite": 50}'
```

Python, with the Apify client:

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("looped_kite/sitemap-url-extractor").call(run_input={"startUrls": ["https://docs.apify.com/sitemap.xml"]})
for row in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(row["url"], row["lastmod"])
```

API reference: https://docs.apify.com/api/v2

## Use with AI agents (MCP)

AI agents can run this Actor as a tool through the Apify MCP server, for example to list a site's pages before an audit. Add it by its name, `looped_kite/sitemap-url-extractor`. Setup: https://docs.apify.com/platform/integrations/mcp

## FAQ

**Can I watch a site for new pages?** Yes. Schedule it with Apify Schedules and set **Modified since** to a recent date.

**How big can a site be?** Up to 1,000,000 URLs per start entry per run (`maxUrlsPerSite`); the default is 1,000.

**What can I do with the URLs next?** Check their status and redirects with the Broken Link & Redirect Checker, or their Core Web Vitals with the Bulk PageSpeed Checker, two other Actors by the same author.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also saves an `INVALID_INPUTS` record in its own default key-value store.
