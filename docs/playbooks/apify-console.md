# Playbook: Apify console and Store (account looped_kite)

Sources: repo `ops/live-manifest.json`, `.github/workflows/apify-push.yml`, `apify-actors/tools/sync-store-meta.py`, company brief 21–22 Dec 2026, incidents log. Written 23 Dec 2026.

## State on 22 Dec 2026
- 8 public Store actors: domain-checkup-report, sitemap-url-extractor, bulk-domain-availability-checker, bulk-dns-email-auth-checker, ai-brand-mention-check, bulk-pagespeed-checker, broken-link-auditor, podcast-transcriber.
- Private: wayback-domain-history, and the three RapidAPI backends (availability 0.1.3, DNS 0.1.4 after 22 Dec; sitemap).
- Developer badge verified on all 8 public actors (20 Dec). Store icons and text updated 21 Dec.

## Who does what
- **Code builds and pushes:** GitHub Actions `apify-push` (uses the Actions entry the Actions Apify credential). Some actors rebuild on merge; others are manual runs of the workflow. The RapidAPI backends are manual private pushes only.
- **Store text** (title, description, SEO title and description, example run input): `apify-actors/tools/sync-store-meta.py <actor> ...`, run by name only, never for all actors; since 26 Dec 2026 also as the manual workflow `apify-store-text.yml` (one actor a run). It never changes prices, pricing model or visibility, and reads the values back.
- **Icons, categories and anything the script does not cover:** Apify console in a browser. After 26 Dec this is Dvir's step, unless DOM adds it to automation.

## Checks after any Store change
1. Public Store listing shows the new text or icon (open the public page, or read the public Store listing data).
2. `ops/live-manifest.json` records the new build number in the same change.
3. `live-drift.yml` and `apify-usage.yml` are green.
4. The run form says up front what a free-plan user can and cannot do.

## Rules
- Every Store text, icon, price or visibility change needs Dvir's yes naming the actor.
- Never make a private actor public, and never change pricing, without Dvir's yes.
- Internal notes never decide what is public; the live check does (lesson from podcast-transcriber, 19 Dec).
- At cutover: revoke any personal Apify entry the Grok bots used for Store sync. Actions keeps its own.
