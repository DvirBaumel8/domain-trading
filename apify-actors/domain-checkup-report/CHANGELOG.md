# Changelog

## Unreleased
- Text only (26 Dec 2026): title, description and SEO title use the words people search for. No behaviour change.
- Rebuilt by apify-push after its pytest step was fixed to install every actor requirements file (the 12 Dec build stopped before the push). No behaviour change.
- Now rebuilt by apify-push on merge (LIVE). Listing pinned to the live text by `tests/test_listing_pinned.py`.
- Text only: re-angled as due diligence before buying a domain, README lists what the report contains, input descriptions, dataset schema with required keys and a view. No behaviour change.

## 0.1.1
- Every request now sends one honest User-Agent (`ApifyDomainCheckupReport/0.1`); the fake browser User-Agent on landing-page fetches is gone. A site that blocks it shows as blocked/unknown (HTTP status in the row); no retry with another User-Agent.

## 0.1
- Source moved into this repo (CR-127 Part A). No behaviour change.

## Release checklist
Only from Dvir's machine, after his OK: `apify push`, then `python3 ../tools/sync-store-meta.py`, then check the Store page.
- Rebuilt again with bulk-dns-email-auth-checker when that actor joined the live push list (12 Dec 2026). No behaviour change.
