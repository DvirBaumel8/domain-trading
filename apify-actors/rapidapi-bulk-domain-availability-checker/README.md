# Domain availability (private RapidAPI proxy)

**Private RapidAPI proxy copy. Unpublished and unpriced.** Not for the Store. It is the same checker as `bulk-domain-availability-checker` with hard input caps and no pay-per-event charging, meant to be called through Apify run-sync (`/v2/actors/looped_kite~rapidapi-bulk-domain-availability-checker/run-sync-get-dataset-items?timeout=180`) behind RapidAPI, whose gateway times out at 180 seconds. The Apify token is a secret named `RAPIDAPI_SECRET_APIFY_TOKEN` that is set only in RapidAPI Studio later; it is never stored in this repo.

**Hard caps** (input over a cap is rejected with `Actor.fail` before any network call; nothing is clamped or truncated):

- 150 unique names after combining `domains` with the keyword generator (keywords x TLDs x prefixes x suffixes); over `maxDomains` or over 150 is rejected
- at most 80 keywords, 15 TLDs, 8 prefixes, 8 suffixes
- `maxDomains` 1-150, `concurrency` 1-20
- Request body: at most 256 KiB of JSON.

**Plans** (CR-rapidapi-free-tier-caps, 13 Dec 2026): the caps below are the paid-plan caps (Pro, Ultra, Mega). The free Basic plan (50 requests a month, hard limit) gets 10 unique names (an omitted `maxDomains` means 10). The plan is read from the `rapidapiTier` field only when the actor's environment has `RAPIDAPI_TRUST_INPUT_TIER=1`, which is set only once a free plan exists and the verifying relay (`../shared/rapidapi_relay.py`) is the one path in. Without that switch (live today; every listing is paid-only) every call gets the paid caps. A per-plan daily compute breaker (`RAPIDAPI_CU_BREAKER_ENABLED=1`, off by default) fails a run with "Daily capacity reached for this plan" before any work.

**Speed and errors:** every DNS and registry (RDAP) lookup has a hard deadline, so a slow registry gives a row with `status` unknown and `error` set instead of a hang; repeated names are answered from a short in-memory cache. Offline benchmark (`../tests/test_rapidapi_latency.py`, fake slow upstreams): p95 about 2 s for 1 name and 6 s for 10 names, plus the Apify run start. OpenAPI 3: `openapi.json` (upstream, for the Studio mapping) and `openapi.public.json` (customer-facing, for the listing docs).

**Run options:** 256 MB memory. `.actor/actor.json` sets `defaultRunOptions.timeoutSecs` to 180, but `apify push` ignores it, so a post-push PUT of the default run options is needed later. Always pass `timeout=180` on the run-sync URL as well.

**Returns** one row per domain: `domain`, `status`, `available`, `method`, `registrar`, `createdDate`, `expiryDate`, `domainAgeYears`, `rdapStatus`, `nameservers`, `parkedOrForSale`, `keyword`, `tld`, `length`, `error`, `checkedAt`.

```json
{ "keywords": ["examplebrand", "solarpet", "quietfalcon"], "tlds": ["com", "io", "ai"], "prefixes": ["get"], "onlyAvailable": true }
```

## Name ideas across TLDs

Put one idea per line in **Keywords**, the TLDs in **TLDs** and, optionally, words in **Prefixes** and **Suffixes**. The Actor builds every combination once. The example above is 3 keywords x 2 variants (plain and with `get`) x 3 TLDs = 18 names. 1,000 ideas on 3 TLDs is 3,000 names, over the cap of 150 names per run: this private copy rejects it.

Already have finished names? Paste them into **Domains** (domains, URLs or emails, one per line). Both inputs can be used together.

## How to read `status`

| `status` | `available` | Meaning |
|---|---|---|
| `available` | `true` | DNS has no record and the registry's RDAP server says the name is not registered |
| `registered` | `false` | The name has nameservers in DNS, or the registry returned a record |
| `likely_available` | `null` | The TLD is real but has no public RDAP server in the IANA list, and DNS says the name does not exist. The registry could not confirm it, so check at a registrar. Left out when **Return only available domains** is on, unless **Include likely-available names** is on |
| `unknown` | `null` | The lookups did not give a clear answer (see `error`) |
| `invalid_tld` | `null` | The TLD is not in the IANA root zone list (for example `.zz`). It is never reported as available and is returned |

`method` is `dns` when DNS alone decided and `rdap` when the registry answered. The IANA TLD list is fetched once per run; a copy bundled in the Actor is used if it cannot be fetched.

### Example output (illustrative, abridged)

```json
{
  "domain": "getexamplebrand.io",
  "tld": "io",
  "keyword": "examplebrand",
  "status": "available",
  "available": true,
  "method": "rdap",
  "hasDns": false,
  "registrar": null,
  "checkedAt": "2026-11-26T10:00:00+00:00"
}
```

## What it does

- **Bulk check**: DNS first. A name with nameservers is registered. A name without them is looked up at the registry's RDAP server (the modern replacement for WHOIS) for the TLDs that publish one in the [IANA RDAP bootstrap file](https://www.iana.org/assignments/rdap-dns/rdap-dns.xhtml), plus `.io`, `.co`, `.me` and `.de`.
- **Registration details**: registrar, creation date, expiry date, age and status codes for registered names (switch on *Registration details for taken domains*).
- **For-sale flag**: spots names parked at marketplaces such as Afternic, Sedo, Dan.com, Atom and HugeDomains, from their nameservers.
- **Input clean-up**: URLs, emails, `www.`, upper case and international (IDN) names are normalised. Entries that are not a domain are skipped, listed in `INVALID_INPUTS` in the key-value store.

## Input

| Field | Meaning |
|---|---|
| `keywords`, `tlds`, `prefixes`, `suffixes` | Name generator (default TLD: `com`) |
| `domains` | Finished names to check |
| `onlyAvailable` | Only return names with status `available` (default off) |
| `includeLikelyAvailable` | With `onlyAvailable`, also return `likely_available` names (default off) |
| `lookupRegistered` | Registry details for registered names (default off) |
| `maxDomains` | Cap per run: 1-10 on the free plan, 1-150 on paid plans (default: the plan's cap); over it the run is rejected |
| `concurrency` | Parallel DNS lookups, 1-20 (default 20) |

## Limits to know

- Registry-reserved names can show as available but cost more, or be blocked, at a registrar. Names in redemption or pending delete show as registered.
- This Actor does not show prices and does not register domains.
- Registry lookups are throttled to a few requests per second per registry.

Use the results for lawful purposes such as finding names to register. Do not use them for spam or for unsolicited contact with domain owners.

## FAQ

**Can I check .com only?** Yes. `.com` is the default TLD for keywords.

**What if Domains and Keywords are both empty?** The run stops with a message. Add at least one domain or one keyword.

**Can I schedule it?** Yes, with Apify Schedules, for example to re-check a watch list.

## Other Actors by the same author

- Bulk DNS & Email Auth Checker: SPF, DKIM, DMARC and MX for many domains.
- Sitemap URL Extractor: every page URL from a website's sitemaps.
- Domain Checkup Report: registration, DNS, safety and for-sale signals for a domain.

## Permissions

This Actor needs only limited permissions: it reads its input and writes to its own default dataset. It also saves an `INVALID_INPUTS` record in its own default key-value store.
