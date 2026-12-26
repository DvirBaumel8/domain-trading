# Changelog

## Unreleased
- Text only (26 Dec 2026): title, description and SEO title use the words people search for. No behaviour change.
- On the live push list since 12 Dec 2026 (Dvir's yes): a merge that changes this folder rebuilds it. This build carries the 12 Dec fix (rows with an error are never charged). No other behaviour change.
- Text only: re-angled for cold-email lead lists (title, SEO text, README), documented the score, one sentence per input field, dataset schema with required keys and views. No behaviour change.

## 0.1
- Source moved into this repo (CR-127 Part A). No behaviour change.

## Release checklist
Only from Dvir's machine, after his OK: `apify push`, then `python3 ../tools/sync-store-meta.py`, then check the Store page.
