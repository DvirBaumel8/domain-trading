# Bulk Domain Availability Checker (DNS + RDAP)

Bulk domain availability checker for name ideas. Combine your ideas with any TLDs, prefixes and suffixes, run a DNS pre-check and confirm each free-looking name at the registry's RDAP server. One run takes up to 50,000 names.

**Returns** one row per domain: `domain`, `status`, `available`, `method`, `registrar`, `createdDate`, `expiryDate`, `domainAgeYears`, `rdapStatus`, `nameservers`, `parkedOrForSale`, `keyword`, `tld`, `length`, `error`, `checkedAt`.

**Cost:** pay per result, one result per domain returned. See the Pricing tab for current prices.

```json
{ "keywords": ["rentguitar", "solarpet", "quietfalcon"], "tlds": ["com", "io", "ai"], "prefixes": ["get"], "onlyAvailable": true }
```

## Who it is for

- Founders and naming teams with a long list of startup-name ideas.
- Agencies proposing brand names to clients.
- Domain investors screening keyword lists across TLDs.
- Anyone who wants to re-check a watch list of names on a schedule.

## How to use it

1. Put one idea per line in **Keywords** and the TLDs in **TLDs**. Optionally add words in **Prefixes** and **Suffixes**.
2. Already have finished names? Paste them into **Domains** instead (or as well).
3. Switch on **Return only available domains** if you only want the free ones.
4. Click **Start**, then export the dataset as CSV, Excel or JSON.

The example above is 3 keywords x 2 variants (plain and with `get`) x 3 TLDs = 18 names.

## How to read `status`

| `status` | `available` | Meaning |
|---|---|---|
| `available` | `true` | DNS has no record and the registry's RDAP server says the name is not registered |
| `registered` | `false` | The name has nameservers in DNS, or the registry returned a record |
| `likely_available` | `null` | The TLD has no public RDAP server and DNS says the name does not exist; check at a registrar |
| `unknown` | `null` | The lookups did not give a clear answer (see `error`) |
| `invalid_tld` | `null` | The TLD is not in the IANA root zone list; it is never reported as available |

`method` is `dns` when DNS alone decided and `rdap` when the registry answered.

## Example output (illustrative)

Made-up rows, abridged. A real run returns the live answers for your names.

```json
[
  {
    "domain": "getrentguitar.example",
    "tld": "example",
    "keyword": "rentguitar",
    "status": "available",
    "available": true,
    "method": "rdap",
    "registrar": null
  },
  {
    "domain": "taken-name.example",
    "status": "registered",
    "available": false,
    "method": "dns",
    "registrar": "Example Registrar, Inc.",
    "expiryDate": "2027-04-02"
  }
]
```

## What it does

- **Bulk check**: DNS first. A name with nameservers is registered; a name without them is looked up at the registry's RDAP server, the modern replacement for WHOIS.
- **Registration details**: registrar, creation and expiry dates, age and status codes for registered names (switch on **Registration details for taken domains**).
- **For-sale flag**: spots names parked at domain marketplaces, from their nameservers.
- **Input clean-up**: URLs, emails, `www.`, upper case and international (IDN) names are normalised; entries that are not a domain are skipped and listed in `INVALID_INPUTS`.

## Input

| Field | Meaning |
|---|---|
| `keywords`, `tlds`, `prefixes`, `suffixes` | Name generator (default TLD: `com`) |
| `domains` | Finished names to check |
| `onlyAvailable` | Only return names with status `available` (default off) |
| `includeLikelyAvailable` | With `onlyAvailable`, also return `likely_available` names (default off) |
| `lookupRegistered` | Registry details for registered names (default off) |
| `maxDomains` | Cap per run, 1-50000 (default 5000) |
| `concurrency` | Parallel DNS lookups, 1-50 (default 20) |

## Limits

- Registry-reserved or premium-priced names can show as available but cost more, or be blocked, at a registrar. Confirm the final price at your registrar before you buy.
- It does not show prices and does not register domains.
- Registry lookups are throttled to a few requests per second per registry.
- Use the results for lawful purposes such as finding names to register, never for spam or unsolicited contact with domain owners.

## Use it from the API

```bash
curl -X POST "https://api.apify.com/v2/acts/looped_kite~bulk-domain-availability-checker/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"keywords": ["quietfalcon"], "tlds": ["com", "io"]}'
```

Python, with the Apify client:

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("looped_kite/bulk-domain-availability-checker").call(run_input={"keywords": ["quietfalcon"], "tlds": ["com"]})
for row in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(row["domain"], row["status"])
```

API reference: https://docs.apify.com/api/v2

## Use with AI agents (MCP)

AI agents can run this Actor as a tool through the Apify MCP server, for example to check name ideas while brainstorming. Add it by its name, `looped_kite/bulk-domain-availability-checker`. Setup: https://docs.apify.com/platform/integrations/mcp

## FAQ

**Can I check .com only?** Yes. `.com` is the default TLD for keywords.

**What if Domains and Keywords are both empty?** The run stops with a message. Add at least one domain or one keyword.

**Can I schedule it?** Yes, with Apify Schedules, for example to re-check a watch list.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also saves an `INVALID_INPUTS` record in its own default key-value store.
