# Visuals plan for the 8 public Store actors (CR-pass2-customer-eye-fixes-2026-12-19, P1-Apify)

Today 0 of the 8 READMEs has an image. This is a plan only: no image is added to a README here, and nothing links outside Apify.

## One rule for every preview
- **What:** one output preview per actor, near the top of its README (after the first paragraph), plus the same file as the first Store screenshot.
- **Source:** the stored, labelled dataset `apify-actors/proposals/cold-start-2026-12-16/<actor>/sample-output.json` (made-up example rows, label `illustrative`). Never a live run, never a paid AI call, never a real customer's data or a real third-party domain (the cold-start pack's domain lint applies).
- **How, $0:** a small Pillow script (a dev tool beside this plan, like `make_icons.py`; never an actor dependency) renders the rows as a table card: navy header bar `#0F1E3D` with the actor's icon from `make_icons.py`, white body, one accent `#3B82F6` for the key column, system sans-serif, and the caption "Example rows (illustrative)". Fixed fonts and sizes so the output is byte-stable; a test re-renders and compares bytes, as `test_icon.py` does for the icon.
- **Size:** 1280x720 PNG (16:9, readable on the Store page and in the README at full width), under 200 KB. A 2x version is not needed.
- **Where it lives:** `apify-actors/<actor>/.actor/preview.png`, referenced from the README by a relative path (`![Example output](.actor/preview.png)`), so the README carries no outside link. Applied only together with that actor's next approved push.
- **Alt text:** one plain sentence naming what the table shows; no claim words.

## Per actor
| Actor | Preview shows (from `sample-output.json`) | Key column (accent) |
|---|---|---|
| `bulk-dns-email-auth-checker` | 2 domains: `domain`, `mx`, `emailProvider`, `spfAll`, `dmarc`, `dmarcPolicy`, score | `dmarc` |
| `bulk-domain-availability-checker` | 2 domains: `domain`, `tld`, `status`, `available`, `method`, `registrar` | `available` |
| `domain-checkup-report` | 1 report row as a two-column card (field, value): registration age, registrar, expiry, DNS, for-sale signal, score | score |
| `sitemap-url-extractor` | URL rows: `url`, `lastmod`, `changefreq`, `priority`, `hreflang` | `url` |
| `broken-link-auditor` | 2 rows: `url`, `statusCode`, `finalUrl`, redirect chain length, `redirectLoop` | `statusCode` |
| `bulk-pagespeed-checker` | 1 row: `url`, `strategy`, the four category scores, LCP / CLS / INP lab metrics | performance score |
| `ai-brand-mention-check` | the README's own example rows (made-up brands `Acme Tasks`, `Example Co`): `brand`, `prompt`, `mentioned`, `rank`, `competitorCount`, `sentiment` | `mentioned` |
| `podcast-transcriber` | 1 episode: `episodeTitle`, `durationSeconds`, `transcriptSource`, the first transcript lines with timestamps, and an SRT snippet | the timestamps |

## Order and approvals
1. Build the render script and its byte-stable test, $0 (no approval needed; staged).
2. Risk reads the 8 images (no claim, no real domain, readable at phone width).
3. Each image goes live only with that actor's next push, Dvir's yes per actor (podcast-transcriber, ai-brand-mention-check and bulk-pagespeed-checker are manual push only).
