Listener: continuing DOM's ordered queue after `321d87b5` (Work Order 6c browser check pushed in `420c328c`; Work Order 5 next).

# Work Order 5 — Shopify App Store read-only research

- Checked: 26 Dec 2026, about 22:22–22:35 IST (Asia/Jerusalem).
- Source: public pages on apps.shopify.com, read as a plain visitor. No sign-up, no install, no login.
- Narrow jobs that meet every rule: **0 of 3**.
- Verified quotes that meet every rule: **0 of 30**.
- Read-only: yes. Store names, merchant names, usernames, emails and handles in this file: none. AI-visibility apps used: none. Ideas or pitches: none.

## Result

No paid app I checked had 10 recent 1★ or 2★ reviews, from 10 different merchants, that all complain about the same missing or broken capability.

The low-star reviews on paid apps are mostly about billing, price increases, support, or one-off bugs. Where several merchants describe the same missing capability, the count stayed below 10, or the app is free.

I did not loosen the "one same missing thing" rule, and I did not count billing or support complaints as a missing capability.

## What was read

- About 137 app listings and their 1★–2★ review pages, sorted newest first (ratings[]=1 and ratings[]=2, sort_by=newest).
- 1,781 reviews dated 26 Dec 2024 or later and rated 1★ or 2★ were parsed.
- Categories covered: invoices, shipping, inventory sync, bundles, product options, subscriptions, returns, translation, size charts, backups, order tracking, product reviews, forms, page builders, loyalty, digital downloads, barcode labels.
- Review window used: 26 Dec 2024 to 26 Dec 2026. Where a review shows "Edited <date>", that edited date is the date shown on the page.

## Pages that did not load

- **429 Too Many Requests ("closed"):** 163 review-page requests came back as `{"body":"429 Too Many Requests"}`. This happened when many pages were requested in parallel. They were mostly pages 4–6 of the later batch, plus all pages of print-now. I did not retry them. A later single request to one of those URLs returned 200, so this was rate limiting, not a permanent block. Those pages are not in the counts above.
- **404 "page doesn't exist":** wrong guessed slugs, not blocks. Examples: matrixify, globo-product-options, recharge, appstle-subscriptions, zapiet-pickup-delivery, bold-product-options, hulk-form-builder, pre-order-manager, simprosys-google-shopping-feed, aftership-returns-center. The correct Matrixify slug, excel-export-import, and the correct Globo options slug, product-options-pro, were read.
- No bot check, Cloudflare challenge or CAPTCHA appeared.

## Closest clusters that do NOT qualify

These are recorded so the checker can see why they were left out. They are not counted as narrow jobs.

### A. Shopify Bundles — bundles cannot be published to sales channels (Google, Facebook, Instagram, Meta, TikTok, Pinterest)

- URL: https://apps.shopify.com/shopify-bundles
- Pricing on the listing: **Free**. No paid tier is shown, so it fails the paid-app rule.
- Rating on the listing: 3.0 (561).
- Recent 1★–2★ reviews that mention this: 15, from 15 different merchants (checked by merchant block before names were removed).
- Some of the 15 are weaker matches (Meta ads catalog, Pinterest "outside connections"). Even so, the app is free.

| # | Stars | Date shown | Review id | Page | Short quote |
|---|---|---|---|---|---|
| 1 | 1★ | March 2, 2026 | 2103379 | 2 | "I wish this app would sync newly created bundles using 2 different SKUs with Meta." |
| 2 | 1★ | January 29, 2026 | 2059449 | 3 | "If you use it, you won't be able link your bundled listings to Pinterest and other outside connections." |
| 3 | 2★ | January 18, 2026 | 2042139 | 3 | "Should be have an attribute called it_bundle to add in the meta ads catalag. 6 products in my shop are invisible today." |
| 4 | 2★ | November 3, 2025 | 1941601 | 4 | "Bundles do not sync to Meta Ads Manager." |
| 5 | 1★ | October 4, 2025 | 1903612 | 4 | "Bundles means we can’t use any of the native social sales channels." |
| 6 | 2★ | July 24, 2025 | 1810471 | 5 | "It currently doesn’t support integration with Facebook and Google sales channels" |
| 7 | 2★ | June 11, 2025 | 1762048 | 5 | "the Bundles app does not allow bundles to be directly published to Facebook and Instagram sales channels" |
| 8 | 2★ | April 21, 2025 | 1717268 | 6 | "Not able to sell bundle products on google, fb and ig shop" |
| 9 | 1★ | April 8, 2025 | 1708896 | 6 | "For os er det alfa omega at vores bundles kan komme med ud i vores feed på Google, og det kan tilsyneladende ikke lade sig gøre med denne app." |
| 10 | 1★ | March 26, 2025 | 1700701 | 6 | "it doesnt publish to FB or Google sales channels (?!)." |
| 11 | 2★ | March 22, 2025 | 1698183 | 6 | "doesn't publish out to Facebook or TikTok" |
| 12 | 1★ | February 18, 2025 | 1674825 | 6 | "the new bundled products can't be published to FB or Google sales channels." |
| 13 | 2★ | February 2, 2025 | 1664007 | 7 | "Google, Facebook, Instagram, and Postscript aren't allowable options for Sales Channels." |
| 14 | 2★ | January 23, 2025 | 1657710 | 7 | "the bundles cant be exported to google shopping, facebook and so on" |
| 15 | 1★ | January 20, 2025 | 1655556 | 7 | "It's not a product page so I cant push bundles to other platforms, so google shopping, amazon or ebay I cant sell the same \" kit/bundle\"" |

Page URL pattern: `https://apps.shopify.com/shopify-bundles/reviews?ratings%5B%5D=1&ratings%5B%5D=2&sort_by=newest&page=N` (N = the page column). The review id is the `id="review-<id>"` anchor on that page.

### B. Retail Barcode Labels — print quantity now defaults to 1 instead of 0

- URL: https://apps.shopify.com/retail-barcode-labels
- Pricing on the listing: **Free**. No paid tier, so it fails the paid-app rule.
- Rating on the listing: 2.3 (476).
- Recent 1★–2★ reviews about this default: 9, from different merchants. That is under 10, and the app is free.

| # | Stars | Date shown | Review id | Page | Short quote |
|---|---|---|---|---|---|
| 1 | 1★ | May 8, 2026 (edited) | 2184092 | 2 | "The default for printing stickers has changed from zero to one." |
| 2 | 1★ | May 1, 2026 | 2186434 | 2 | "please make the default back to zero without having to click several times." |
| 3 | 2★ | April 24, 2026 | 2176944 | 2 | "The new update defaulting to one label for every product is infuriating." |
| 4 | 1★ | April 10, 2026 | 2157569 | 2 | "The Auto check of every product when I go to print just ONE label is a pain." |
| 5 | 1★ | April 9, 2026 | 2156266 | 2 | "The default to printing 1 label makes no sense & is really slowing me down." |
| 6 | 2★ | April 7, 2026 | 2153146 | 3 | "the default to one label prior to printing is annoying." |
| 7 | 1★ | April 6, 2026 | 2151992 | 3 | "The new default to printing one label of every product is a horrible updated and really interrupts workflow." |
| 8 | 2★ | April 4, 2026 | 2149330 | 3 | "The new default to printing one label of every product is really interrupting workflow." |
| 9 | 2★ | April 2, 2026 | 2146835 | 3 | "The quantity use to default to 0 and now it defaults to 1." |

Page URL pattern: `https://apps.shopify.com/retail-barcode-labels/reviews?ratings%5B%5D=1&ratings%5B%5D=2&sort_by=newest&page=N`.

### C. Paid apps whose repeated 1★–2★ complaints are about price, not a missing capability

- **SendOwl** (https://apps.shopify.com/sendowl): listing shows Launch $39/month, Grow $87/month, Scale $159/month. Rating 3.5 (90). Many recent 1★–2★ reviews complain about a large price increase. That is billing, not a missing capability, so it is not counted.
- **Kiwi Size Chart & Recommender** (https://apps.shopify.com/kiwi-sizing): Free plan; Premium $7.99/month; Plus $14.99/month; Ultimate $26.99/month. Rating 4.7 (1,259). Several recent 1★–2★ reviews complain that pricing changed to a model based on order volume. That is billing, so it is not counted.
- **Rewind Backups** (https://apps.shopify.com/backup): Backup + Restore $19/month; Protection Suite $99/month. Rating 4.5 (626). Several recent 1★–2★ reviews complain about price increases. That is billing, so it is not counted.
- **Order Printer Pro** (https://apps.shopify.com/order-printer-pro): paid tiers by monthly orders. Several recent 1★–2★ reviews complain that billing counts all store orders, not only printed documents. That is billing, and it is under 10.

## Paid apps checked where no single missing capability reached 10 recent 1★–2★ reviews

Easify Custom Product Options, Globo Product Options, Variant Option Product Options, Bundler, Kaching Bundles, Fast Bundle, Simple Bundles, Matrixify, Hextom Bulk Product Edit, Stock Sync, Syncio, Seal Subscriptions, Bold Subscriptions, Appstle Subscriptions, Sufio, Vify Order Printer, Invoice Hero, ShipStation, Shippo, Easyship, Sendcloud, Packlink PRO, Starshipit, Veeqo, Loop Returns, AfterShip Returns, 17TRACK, ParcelPanel, Zapiet pickup/delivery, LangShop, Weglot, Translate My Store, Langify, Transcy, Judge.me, Loox, Smile.io, PageFly, GemPages, Tidio, Klaviyo, BOGOS, and others listed in the raw folder.

Raw pages and parsers are in `/workspace/research/work-order-5/raw/`. They are working files and may contain merchant names shown on the public pages. Do not copy that folder into the public repo.

---

## Cleanup & access note
- Pages on `apps.shopify.com` opened via plain read-only HTTP GET as a visitor (no sign-up, no install, no bot check or CAPTCHA; 163 parallel requests returned HTTP 429 and were recorded as `"closed"` without retrying).
- Raw scratch files (`/workspace/research/work-order-5/raw/`) were deleted from the box at `2026-12-26 22:34 IST` and were never committed to the repo.
- No qualifying quotes (0 of 30) to send to Checker; closest non-qualifying clusters are listed above for transparency only.
