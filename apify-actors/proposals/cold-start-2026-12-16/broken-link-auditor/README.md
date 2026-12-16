# Broken Link & Redirect Checker for Site Migrations

Broken link and redirect checker for site migrations: check that every old URL redirects to a live page. Give a list of old URLs, a sitemap or a site address and get, for each URL, the final status, the redirect chain and any 404.

**Returns** one row per URL: `url`, `category`, `statusCode`, `finalUrl`, `redirectChain`, `redirectLoop`, `error`, `responseTimeMs`, `contentType`, `sources` (crawl mode: the pages that link to it), `checkedAt`.

**Cost:** pay per result. A row is a result when the server answered with an HTTP status or the URL has a redirect loop. See the Pricing tab for current prices.

```json
{ "startUrls": ["https://example.com/", "https://example.com/old-page"], "mode": "list" }
```

## Who it is for

- SEO specialists and developers running QA after a site migration or redesign.
- Agencies handing over a relaunch and proving that old URLs still land on live pages.
- Site owners who want a monthly broken-link report.

## How to use it

1. Collect the old URLs (from your old sitemap, analytics or a crawl export) and paste them into **Start URLs**.
2. Keep **mode** on `list`. Each URL is requested and its redirects are followed one hop at a time.
3. Click **Start**.
4. Export the dataset and filter: `category` `redirect` with `statusCode` 200 is a working redirect, `4xx` is a broken URL, and a long `redirectChain` or `redirectLoop` true needs fixing.

No list of old URLs? Set **mode** to `sitemap` and give the site address, or start with the Sitemap URL Extractor, another Actor by the same author.

## Example output (illustrative)

Two old URLs on a made-up site, abridged. A real run returns the live answers for your URLs.

```json
[
  {
    "url": "https://www.example.com/old-pricing",
    "category": "redirect",
    "statusCode": 200,
    "finalUrl": "https://www.example.com/pricing",
    "redirectChain": [
      { "status": 301, "url": "https://www.example.com/old-pricing" },
      { "status": 301, "url": "https://www.example.com/plans" }
    ],
    "redirectLoop": false,
    "error": null
  },
  {
    "url": "https://www.example.com/old-blog/post-1",
    "category": "4xx",
    "statusCode": 404,
    "finalUrl": "https://www.example.com/old-blog/post-1",
    "redirectChain": [],
    "redirectLoop": false,
    "error": null
  }
]
```

The first URL works but goes through two redirects, a chain you may want to shorten to one. The second is a 404 with no redirect to a live page.

## Modes

| `mode` | What is checked |
|---|---|
| `list` (default) | Exactly the URLs you give |
| `sitemap` | The sitemap of the given site, including nested sitemap indexes, `.gz` and text sitemaps |
| `crawl` | Same-site links from the start page, up to `maxDepth`; `checkExternal` also checks links to other sites |

In crawl mode, `sources` lists the pages and anchor texts that link to each broken URL. Schedule a crawl with Apify Schedules for a monthly report.

## How it checks

- Reads `robots.txt` (switch off with `respectRobots`), spaces requests per host and runs up to `maxConcurrency` at once.
- Follows redirects itself, so every row has its chain and final URL. More than 10 hops is flagged as a loop.
- Stops itself 30 seconds before the run timeout and keeps every URL it already checked.
- Retries only timeouts, connection resets and HTTP 429 or 5xx answers.
- `error` gives a plain reason: `dns_failure`, `connection_refused`, `connection_reset`, `connect_timeout`, `tls_error` or `other`.

## Input

| Field | Meaning |
|---|---|
| `startUrls` (required) | URLs, site address or sitemap, depending on the mode |
| `mode` | `list`, `sitemap` or `crawl` (default `list`) |
| `maxPages` | Cap on unique URLs, 1-100000 (default 200) |
| `maxDepth` | Crawl depth, 0-10 (default 3) |
| `checkExternal` | Crawl mode: also check external links (default off) |
| `maxConcurrency` | Parallel checks, 1-20 (default 5) |
| `respectRobots` | Obey robots.txt (default on) |
| `debugNetwork` | Log connect details of failed requests (default off) |

## Limits

- A `sources` list includes the links found on the level after the URL, not links found deeper in the crawl.
- Input lines that are not http or https URLs are saved to `INVALID_INPUTS` and logged once.

## Use it from the API

```bash
curl -X POST "https://api.apify.com/v2/acts/looped_kite~broken-link-auditor/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"startUrls": ["https://example.com/old-page"], "mode": "list"}'
```

Python, with the Apify client:

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("looped_kite/broken-link-auditor").call(run_input={"startUrls": ["https://example.com/old-page"], "mode": "list"})
for row in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(row["url"], row["statusCode"], row["finalUrl"])
```

API reference: https://docs.apify.com/api/v2

## Use with AI agents (MCP)

AI agents can run this Actor as a tool through the Apify MCP server, for example to check a list of old URLs during a migration review. Add it by its name, `looped_kite/broken-link-auditor`. Setup: https://docs.apify.com/platform/integrations/mcp

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also saves an `INVALID_INPUTS` record in its own default key-value store.
