# Bulk PageSpeed & Core Web Vitals Checker to CSV

Bulk PageSpeed checker: give a list of page URLs and get Core Web Vitals and Google PageSpeed Insights results for each one, for mobile and desktop, in one dataset you can export as CSV, Excel or JSON.

**Returns** one row per URL and strategy: `url`, `strategy`, `status`, `scores` (Lighthouse category scores), `labMetrics` (LCP, CLS, TBT, FCP, speed index, TTI), `fieldDataPresent`, `fieldData` and `originFieldData` (real-user Core Web Vitals when Google has them), `error`, `checkedAt`.

**Cost:** pay per result, one result per finished test. See the Pricing tab for current prices.

```json
{ "urls": ["https://example.com/"], "strategies": ["mobile"], "categories": ["performance"] }
```

## Who it is for

- SEO specialists reporting Core Web Vitals for many pages at once.
- Developers checking a release across a list of key pages.
- Agencies sending clients a PageSpeed table instead of one screenshot per page.

## How to use it

1. Get the page URLs of the site. The Sitemap URL Extractor, another Actor by the same author, lists every URL in a site's sitemaps.
2. Paste the URLs into **URLs**, one per line (this Actor does not read sitemaps itself).
3. Pick the strategies and categories, and optionally add your own API key.
4. Click **Start**, then export the dataset as CSV.

Each URL is tested once per strategy, so 100 URLs with both strategies is 200 rows.

## Example output (illustrative)

A made-up row on a reserved domain, abridged. Real numbers come from Google's test of your page.

```json
{
  "url": "https://example.com/",
  "strategy": "mobile",
  "status": "ok",
  "scores": { "performance": 87 },
  "labMetrics": { "lcpMs": 2413, "cls": 0.046, "tbtMs": 120, "fcpMs": 1200, "speedIndexMs": 3100, "ttiMs": 4000 },
  "fieldDataPresent": false,
  "fieldData": null,
  "originFieldData": null,
  "error": null
}
```

Lab metrics come from a single simulated test, so they can differ between runs. Field data is what real Chrome users measured, and only exists for pages with enough traffic.

## API key and the per-run cap

- **With your own `apiKey`** (a Google API key with the PageSpeed Insights API enabled): no cap from this Actor; Google's quota for your key applies. The key is never logged or written to the results.
- **Without `apiKey`**: the Actor uses its own default key if one is configured and tests at most 50 URL and strategy rows per run. The final message says how many rows were not tested. If no default key is configured, the run stops and asks for a key.
- If Google answers that the quota is exceeded (HTTP 429), the run stops and keeps the results it already has.

## What you get

| Field | Meaning |
|---|---|
| `scores` | Lighthouse category scores 0-100 for the categories you chose (default: performance) |
| `labMetrics` | Lab measurements from one Lighthouse run |
| `fieldData` | Real-user Core Web Vitals for this exact URL (`lcpMs`, `inpMs`, `cls`), or `null` when Google has no data |
| `originFieldData` | The same for the whole site (origin), when Google has it |
| `status` / `error` | `ok`, or `error` with a plain reason |

## Input

| Field | Meaning |
|---|---|
| `urls` (required) | Page URLs, one per line |
| `strategies` | `mobile`, `desktop` or both (default both) |
| `categories` | `performance` (default), `accessibility`, `best-practices`, `seo` |
| `apiKey` | Optional Google API key, kept secret |

## Limits

- It calls only the Google PageSpeed Insights API v5, with requests spaced out and 3 at a time. It does not scrape anything.
- Lines that are not valid URLs are skipped; if none is valid, the run stops with a message.

## Use it from the API

```bash
curl -X POST "https://api.apify.com/v2/acts/looped_kite~bulk-pagespeed-checker/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"urls": ["https://example.com/"], "strategies": ["mobile"]}'
```

Python, with the Apify client:

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("looped_kite/bulk-pagespeed-checker").call(run_input={"urls": ["https://example.com/"], "strategies": ["mobile"]})
for row in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(row["url"], row["strategy"], row["scores"])
```

API reference: https://docs.apify.com/api/v2

## Use with AI agents (MCP)

AI agents can run this Actor as a tool through the Apify MCP server, for example to pull Core Web Vitals for a few pages during a site review. Add it by its name, `looped_kite/bulk-pagespeed-checker`. Setup: https://docs.apify.com/platform/integrations/mcp

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. Its Google API key comes from the `apiKey` input or from the Actor's environment; it is not an Apify permission.
