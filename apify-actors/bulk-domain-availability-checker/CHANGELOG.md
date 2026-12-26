# Changelog

## Unreleased
- Text only (26 Dec 2026): title, description and SEO title use the words people search for. No behaviour change.
- Rebuilt by apify-push after its pytest step was fixed to install every actor requirements file (the 12 Dec build stopped before the push). No behaviour change.
- Empty or invalid input ends the run cleanly (SUCCEEDED) with a status message and a `STATUS` record (`ok: false, reason: invalid_input`), not FAILED; nothing is pushed or charged. "No valid domains or keywords in input." is back for input where every line was rejected.
- Names on a TLD that is not in the IANA root zone list get status `invalid_tld` (available null, not charged, listed in INVALID_INPUTS). A real TLD with no RDAP server and an NXDOMAIN gets `likely_available` (available null, still charged), left out of `onlyAvailable` unless the new input `includeLikelyAvailable` is on. IANA TLD list fetched once per run, bundled copy as fallback. Re-angled text for startup-name ideas.

## 0.1
- Source moved into this repo (CR-127 Part A). No behaviour change.

## Release checklist
Only from Dvir's machine, after his OK: `apify push`, then `python3 ../tools/sync-store-meta.py`, then check the Store page.
- Rebuilt again with bulk-dns-email-auth-checker when that actor joined the live push list (12 Dec 2026). No behaviour change.
