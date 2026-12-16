# Domain Due Diligence Report: Check Before You Buy

Domain due diligence before you buy a domain: paste domains, URLs or emails and get one report row per domain with its age, registrar, expiry, DNS, for-sale signals, email auth and a safety check, scored 0-100 with reasons.

**Returns** one row per domain: `domain`, `status`, `createdDate`, `domainAgeYears`, `expiryDate`, `daysUntilExpiry`, `registrar`, `rdapStatus`, `hasA`, `hasMx`, `nameserverProvider`, `emailProvider`, `isParkedOrForSale`, `forSaleUrl`, `askingPrice`, `httpStatus`, `httpsValid`, `hasSpf`, `hasDmarc`, `safetyStatus`, `trademarkRisk`, `score`, `scoreReasons`, `summary`.

**Cost:** pay per result, one result (a report) per domain. See the Pricing tab for current prices.

```json
{ "domains": ["example.com"], "lookupRdap": true, "fetchLandingPage": true }
```

## Who it is for

- Buyers checking a domain before they pay for it on a marketplace or at auction.
- Domain investors screening a list of candidate names.
- Agencies and brokers preparing a short report on a name for a client.
- Owners checking their own portfolio for expiry dates and missing email auth.

## How to use it

1. Paste domains, URLs or emails into **Domains**, one per line.
2. Leave **Look up registration details** and **Inspect landing page** on for a full report.
3. Click **Start**.
4. Export the dataset as JSON, CSV or Excel, or read it through the API.

## Example output (illustrative)

A made-up domain parked at a marketplace, abridged. A real run returns the live facts of your domain.

```json
{
  "domain": "parked-name.example",
  "status": "registered",
  "createdDate": "2020-08-19",
  "domainAgeYears": 6.33,
  "expiryDate": "2027-08-19",
  "registrar": "Example Registrar, Inc.",
  "nameserverProvider": "Afternic (listed for sale)",
  "isParkedOrForSale": true,
  "httpsValid": true,
  "hasSpf": false,
  "hasDmarc": false,
  "safetyStatus": "not_flagged",
  "trademarkRisk": "none_detected",
  "score": 45
}
```

## What each report includes

- **Registration (RDAP)**: registered or available, creation date, age in years, expiry date, days until expiry, registrar and status codes. Registries are queried politely, about 3 requests per second per registry.
- **DNS and hosting**: A, MX and NS records, the DNS provider and the email provider guessed from the records.
- **For-sale signals**: marketplace and parking nameservers, plus the landing page, checked for marketplace redirects and a visible asking price.
- **Email auth basics**: SPF presence and its `all` policy; DMARC presence and its `p=` policy.
- **Safety check**: a malware and phishing filter lookup through Cloudflare Security DNS, plus HTTPS certificate validity. It reports `not_flagged`, `flagged_malware_or_phishing` or `not_checked`.
- **Trademark-risk hint**: flags names that contain a small built-in list of well-known brand tokens. It is not a trademark search and not legal advice.
- **Score**: a 0-100 sum across registration, DNS and HTTPS, email auth, safety, parking and brand-token risk, with every point explained in `scoreReasons` and a one-line `summary`.

## Input

| Field | Meaning |
|---|---|
| `domains` (required) | Domains, URLs or emails, one per line |
| `lookupRdap` | Look up registration details at the registry (default on) |
| `fetchLandingPage` | Inspect the landing page for for-sale signals and HTTPS (default on) |
| `maxDomains` | Cap per run, 1-10000 (default 500) |
| `concurrency` | Parallel checks, 1-30 (default 15) |

## Limits

- It does not tell you a fair price. `askingPrice` is shown only when the domain's own page displays one.
- `not_flagged` means the safety lookup did not flag the domain at check time; it is not proof that a site is safe.
- The trademark hint is a short built-in list only. Run a proper trademark search before you buy or use a name.
- Lines that are not a domain are skipped and saved to `INVALID_INPUTS`.

## Use it from the API

```bash
curl -X POST "https://api.apify.com/v2/acts/looped_kite~domain-checkup-report/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"domains": ["example.com"]}'
```

Python, with the Apify client:

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("looped_kite/domain-checkup-report").call(run_input={"domains": ["example.com"]})
for row in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(row["domain"], row["score"], row["summary"])
```

API reference: https://docs.apify.com/api/v2

## Use with AI agents (MCP)

AI agents can run this Actor as a tool through the Apify MCP server, for example to check a domain while you discuss buying it. Add it by its name, `looped_kite/domain-checkup-report`. Setup: https://docs.apify.com/platform/integrations/mcp

## FAQ

**Do I need API keys?** No. It uses public DNS over HTTPS, the registries' RDAP servers and the domain's own landing page.

**Can I schedule portfolio checks?** Yes, with Apify Schedules.

**What happens if I leave Domains empty?** The run stops with a message. Add at least one domain, URL or email address.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also saves an `INVALID_INPUTS` record in its own default key-value store.
