# Changelog

## Unreleased
- Text only (26 Dec 2026): title, description and SEO title use the words people search for. No behaviour change.
- Security (CR-rapidapi-free-tier-caps part D): only public addresses are fetched (no private, loopback, link-local, cloud-metadata or unique-local address), redirects are followed by hand with every hop checked, robots.txt and sitemap fetches stay on the start site, and `checkStatus` gives no status or final URL for a blocked page. Sitemaps are parsed streamed, so a 60 MB file stays well inside 256 MB. Slug, schemas and charge event unchanged.
- Rebuilt by apify-push after its pytest step was fixed to install every actor requirements file (the 12 Dec build stopped before the push). No behaviour change.
- Bad input (no usable start URL, bad modifiedSince, bad regex) ends the run cleanly (SUCCEEDED) with a status message and a `STATUS` record (`ok: false, reason: invalid_input`), not FAILED; nothing is pushed or charged.
- Inputs are validated before any request: bad start URLs go to INVALID_INPUTS (not charged), a modifiedSince that is not a date fails the run at once, and a network failure logs 'could not connect (reason)' instead of 'HTTP None'. Re-angled text, dataset schema with required keys and a view.

## 0.1
- Source moved into this repo (CR-127 Part A). No behaviour change.

## Release checklist
Only from Dvir's machine, after his OK: `apify push`, then `python3 ../tools/sync-store-meta.py`, then check the Store page.
- Rebuilt again with bulk-dns-email-auth-checker when that actor joined the live push list (12 Dec 2026). No behaviour change.
