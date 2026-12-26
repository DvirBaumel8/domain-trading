# Changelog

## 0.1.0 (actor.json version `0.1`; Apify needs MAJOR.MINOR)
- First version (CR-129). Private and unpublished. No price is set in the repo (pay-per-event `result`, set on Apify).

- Defaults: run timeout 7200 s and Max URLs 200 (was 1000). Bad input (no valid start URL, bad mode) now ends the run cleanly (SUCCEEDED) with a status message and a `STATUS` record, not FAILED.
- Redirects are followed by the runner (the client no longer follows them), so redirect chain, category and loop detection work.
- Retries only on timeouts and connect errors. List mode runs all start URLs in one batch, so maxConcurrency applies.
- `error` holds a plain reason (dns_failure, connection_refused, connection_reset, connect_timeout, tls_error, other); error rows stay uncharged. New opt-in input `debugNetwork`.

## Unreleased
- Text only (26 Dec 2026): title, description and SEO title use the words people search for. No behaviour change.
- Soft run budget (CR-141): the Actor stops itself 30 s before `ACTOR_TIMEOUT_AT`, keeps every row already checked and says so in the status message. Defaults, spacing, retries and charging are unchanged.
- Hardening: no retry on DNS failures, TLS errors or refused connections (retries only timeouts, connection resets and 429/5xx); crawl rows are pushed level by level and kept on a stop or timeout; unsupported schemes and unparsable start URLs go to INVALID_INPUTS (not charged), duplicates are logged; sitemap mode says when no sitemap was found. Re-angled text for migration QA, icon added, dataset schema completed. What is charged is unchanged.

## Release checklist
Only from Dvir's machine, after his OK: `apify push`, then `python3 ../tools/sync-store-meta.py` (add the actor id to its table first), then check the Store page.
- The status count is the number of rows saved: a row is counted only after its push returned, and a run-budget stop lets an in-flight push finish and never drops or repeats a row. Charging, defaults and price are unchanged.
- Rebuilt by apify-push after its pytest step was fixed to install every actor requirements file (the 12 Dec build stopped before the push). No behaviour change.
- Rebuilt again with bulk-dns-email-auth-checker when that actor joined the live push list (12 Dec 2026). No behaviour change.
