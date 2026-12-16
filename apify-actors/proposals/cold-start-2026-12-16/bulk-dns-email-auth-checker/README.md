# Bulk DMARC, SPF & DKIM Checker for Email Lists

Bulk DMARC, SPF, DKIM and MX checker for whole lists of domains. Paste a column of prospect domains, website URLs or email addresses and see which ones have no DMARC or no MX before you send. Agencies also use it as a bulk email-auth audit.

**Returns** one row per domain: `domain`, `resolves`, `mx`, `emailProvider`, `spf`, `spfAll`, `dmarc`, `dmarcPolicy`, `dmarcRua`, `dkimSelectorsFound`, `mtaSts`, `bimi`, `emailScore` (0-100), `issues` (plain English), `error`, `checkedAt`.

**Cost:** pay per result, one result per domain checked. See the Pricing tab for current prices.

```json
{ "domains": ["example.com", "https://www.example.org/pricing", "jane@example.net"] }
```

## Who it is for

- Lead-gen agencies checking a prospect list before a campaign goes out.
- Cold-email senders who want to drop or flag domains that cannot receive mail.
- Deliverability consultants auditing SPF, DKIM and DMARC for many client domains.
- IT admins and MSPs reviewing customer domains in one pass.

It reports DNS records and issues. It does not send email, does not improve deliverability by itself and does not predict inbox placement.

## How to use it

1. Copy the column of domains, URLs or emails from your CSV or spreadsheet.
2. Paste it into **Domains, URLs or emails**, one entry per line. URLs and emails are reduced to the domain, and duplicates are checked once.
3. Click **Start**.
4. Export the dataset as CSV or Excel and filter: `mx` empty means no MX record, `dmarc` empty means no DMARC record, `resolves` false means the domain does not exist in DNS.

## Example output (illustrative)

Made-up rows on reserved domains, abridged. Real results depend on each domain's live DNS.

```json
[
  {
    "domain": "lead-one.example",
    "resolves": true,
    "mx": [{ "priority": 10, "host": "mail.lead-one.example" }],
    "emailProvider": "Other / self-hosted",
    "spfAll": "~all",
    "dmarc": null,
    "dmarcPolicy": null,
    "dkimSelectorsFound": [],
    "emailScore": 20,
    "issues": ["No DMARC record - spoofed mail from this domain is not blocked and you get no reports."]
  },
  {
    "domain": "lead-two.example",
    "resolves": true,
    "mx": [],
    "spfAll": "-all",
    "dmarcPolicy": "reject",
    "emailScore": 60,
    "issues": ["No MX records - the domain cannot receive email."]
  }
]
```

## What it checks

- **MX and provider**: MX records, a null MX (the domain accepts no email) and the provider guessed from the MX host, for example Google Workspace or Microsoft 365.
- **SPF**: the record, its `all` policy, an approximate count of DNS-lookup mechanisms against the limit of 10, multiple records and the deprecated `ptr` mechanism.
- **DMARC**: policy (`none`, `quarantine`, `reject`), `rua` report address, `pct` and multiple records.
- **DKIM**: looks for a key on 17 common selectors by default (you can change the list), follows CNAMEs, treats an empty `p=` as revoked.
- **Extras**: MTA-STS, BIMI, A, AAAA and CAA records, nameservers and a parked or for-sale hint.

`emailScore` adds up SPF, DMARC, DKIM, MTA-STS and BIMI points, capped at 100. MX is reported in `issues`, not in the score, and a domain that does not exist in DNS gets 0. It reads public DNS only (DNS over HTTPS) and never contacts a mail server.

## Input

| Field | Meaning |
|---|---|
| `domains` (required) | Domains, website URLs or email addresses, one per line |
| `dkimSelectors` | DKIM selectors to test (default: 17 common ones) |
| `includeRecords` | Also return A, AAAA and CAA records (default on) |
| `concurrency` | Parallel lookups, 1-30 (default 10) |
| `maxDomains` | Safety cap, 1-100000 (default 10000) |

## Limits

- A DKIM key is found only on the selectors you test; a domain can sign with another one.
- Lines that are not a domain are skipped. If nothing valid is left, the run stops with a message.
- The score describes DNS records at check time; DNS can change after the run.

## Use it from the API

Run it and get the rows in one call (token from your Apify account, kept in an environment variable):

```bash
curl -X POST "https://api.apify.com/v2/acts/looped_kite~bulk-dns-email-auth-checker/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"domains": ["example.com", "example.org"]}'
```

Python, with the Apify client:

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("looped_kite/bulk-dns-email-auth-checker").call(run_input={"domains": ["example.com"]})
for row in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(row["domain"], row["dmarcPolicy"], row["emailScore"])
```

API reference: https://docs.apify.com/api/v2

## Use with AI agents (MCP)

AI agents can find and run this Actor as a tool through the Apify MCP server, for example to check the domains of a lead list during a chat. Add it by its name, `looped_kite/bulk-dns-email-auth-checker`. Setup: https://docs.apify.com/platform/integrations/mcp

## FAQ

**Does it send emails or touch mail servers?** No. It only reads public DNS records.

**Why does a big brand show no DKIM key?** It probably uses a selector that is not on the list. Add that selector to **DKIM selectors to test** and run again.

**Can I run it on a schedule?** Yes, with Apify Schedules. Webhooks and the API work as for any Actor.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset.
