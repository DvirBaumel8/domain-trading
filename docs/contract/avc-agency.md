# AI Visibility Check: Agency Report Packs (CR-133)

Contract for the bots. On sale in Polar (Dvir, 26 Nov and 14 Dec 2026; restored by `CR-avc-agency-page-only-on-sale-2026-12-14`). Behind the env flag **`AIVIS_AGENCY`**: only the exact value `1` turns it on (read at request time; unset or anything else = off). A pack is sold only when the flag is on and its product id and checkout link below are set. With the flag off every route below answers 404, including `agency.html`, `agency-terms.html` and `agency-thanks`, no page links them, and a pack payment is an unknown product. The host's values stay as they are (A3.2). In code and storage a pack is a "bundle" (`bundles/`, type `agency_bundle`). This does not touch the domain-trading API (`endpoints.md`).

## The on-sale registry
`products.on_sale()` is the one list of what the site sells right now: the base check ($149) always, the monthly plan, the R1 audit and each pack only with its switch, product id and link. Every `/go/<key>` the server serves and every Buy button comes from it; a key not in it answers 404. `site/onsale.py` checks every entry has its pay-link key, a Buy button on its page and an `order.paid` delivery mapping (`products.paid_info`), and that no page shows a button for a product not on sale; CI runs it (`tests/test_on_sale_guard.py`) and so does `deploy/golive_check.py`. `onsale.drift(registry, catalog)` compares the registry with a Polar catalog given as data (read-only; no Polar call in the code): a product on sale on the site but archived or missing in Polar, a different price, or an active Polar product with no button, fails.

## Product map
`ai-visibility-check/site/products.py`: `AGENCY_BUNDLE_PRICES_USD` = {1: 59, 5: 245, 10: 475, 25: 1075} (the Polar list prices, whole USD; the one place they live). Product ids and checkout links are not in the repo: they are read from the environment at request time (see Environment). A size with no valid id is not for sale. The product id decides how many reports a bundle holds; nothing in the payload (quantity, amount above the price) can raise it. The site's pricing section reads the prices from this map. A pack's Buy button appears only while it is in the on-sale registry (flag, product id and link), and it is always the same-site interstitial `/go/payLinkAgency1|5|10|25`, never the Polar URL (`config.js` carries no pack link).

## Payments (`site/polar_adapter.py`, `site/agency.py`)
- Only the adapter knows Polar's shape (`verify`, `parse`): the rest sees `{kind, ref, email, product_ids, paid_cents, one_time}`. A second provider later = one new adapter file.
- `order.paid` for exactly one bundle product id, one-time purchase, paid at list price or more, with a purchase email: one bundle, created once per Polar order id (create-only `bundles/<BND-id>.json`). Anything else: status `held` + alert, no bundle. Two product ids: `unknown_product`.
- `order.refunded`: unreserved reports are voided and the bundle frozen; reserved and delivered reports stay. No bundle for that order: ignored. Alerts carry ids, counts and amounts only.

## Counting
A run takes the next free slot (`bundle_runs/<bundle>/<n>`, create-only, server-chosen). The report is "used" when its slot is reserved. A run that fails for good returns its slot. Validation (US city `Austin, TX`, niche, public website, not a person's name) happens before any slot is reserved. The same client within 30 days needs `confirm_rerun`. Bulk CSV (at most 25 rows, 32 KB): whole upload or nothing. Runs use the one gated delivery path (`delivery.on_paid`: `AIVIS_AUTORUN`, `AIVIS_ALLOW_PAID`, `AIVIS_ORDER_CAP_USD`) plus the daily pack cap `AIVIS_PACK_DAILY_CAP_USD` (default 60; **Dvir confirms the default before the flag is turned on**): at the cap a report waits as `queued`, keeps its slot, and starts when the day rolls.

## Routes (all 404 with the flag off; every response is private, `noindex`, `no-store`)
| Route | What |
|---|---|
| `POST /agency/claim` `{email, order_id}` | Both the purchase email and the Polar order id of that bundle are required (an email alone, or a missing or wrong order id, gives the same 404 as an unknown email). One bundle: `{"portal": "/agency/p/<token>"}`. Several: `{"portals": [{reports, left, portal}]}`, newest first. A refunded bundle is still listed. Unknown email, wrong email and wrong order id give the same 404. 5 attempts a minute per address and 10 an hour per purchase email, then 429 (same body for known and unknown emails; nothing changes on a 429). Lookup uses `bundle_emails/<email_key>.json` (bundle ids, written when the bundle is created; bundles from before it are found by one scan of `bundles/`, which fills it). |
| `GET /agency/p/<token>` | Portal page. `GET .../state` JSON, `GET .../preview?mode=branded|unbranded` labelled SAMPLE |
| `POST /agency/p/<token>/run` `{business, city, niche, website, competitors, prepared_for, mode, confirm_rerun}` | One report. 409 "No reports left in this pack." when none |
| `POST .../bulk` `{csv, confirm_rerun, mode}` | Up to 25 rows |
| `POST .../brand` `{name, accent, contact_line}` | Name up to 80 characters, accent `#rrggbb` only |
| `POST .../logo` (raw PNG or JPEG, up to 300 KB, 2,000 x 2,000) | Checked by magic bytes and a real decode, re-encoded to PNG, never served on its own URL |
| `POST .../rebrand` `{order_id, mode, name, accent, contact_line}` | Regenerates from the stored result: no engine call, no slot, at most 5 per report |
| `GET /r/<report-token>` and `/r/<report-token>.pdf` | The report (HTML or PDF) in the chosen brand |
| `GET /agency-terms.html` | Neutral terms page |
| `GET /agency-thanks` and `/agency-thanks.html` | Order confirmation page (`noindex`), the checkout success URL: the pack wording and a form (purchase email and order id, both required) that posts to `/agency/claim` and then opens the returned portal link, or lists several as plain links ("5 reports, 3 left"). A query string (for example `checkout_id`) is ignored, never echoed or logged. 404 while the flag is off. The extensionless alias exists for this page only |

Limits: 30 bad portal tokens a minute per address, 20 run submissions a minute per token (429, nothing consumed). The existing `MAX_BODY` (4,096) holds for every other route.

## Branding
Two modes. **Agency-branded**: name, logo, colour, contact line, optional "Prepared for". **Unbranded**: "AI Visibility Report" and nothing else. Neither shows "AI Visibility Check", our host name or our contact email. Both carry the fixed method footer (engines used, answers counted, run date, "Results vary from run to run; no ranking is promised."; health niches add "This report measures how AI assistants name businesses. It is not medical advice."). Without the new arguments `report_pro.render` output is byte-identical to before.

## Environment
`AIVIS_AGENCY`, `AIVIS_PACK_DAILY_CAP_USD`; the existing `AIVIS_AUTORUN`, `AIVIS_ALLOW_PAID`, `AIVIS_ORDER_CAP_USD`, `POLAR_WEBHOOK_SECRET`. The agency feature needs `pillow` and `fpdf2` (`ai-visibility-check/requirements.txt`) installed by the build.
The build installs `requirements.txt` (Pillow, fpdf2; pypdf is only for tests).

| Variable | Meaning | Unset or invalid |
|---|---|---|
| `AIVIS_AGENCY_PRODUCT_1`, `_5`, `_10`, `_25` | Polar product id of that bundle size: a UUID (case-insensitive, trimmed) | that size is not for sale: the webhook ignores it, no buy button |
| `AIVIS_AGENCY_LINK_1`, `_5`, `_10`, `_25` | Hosted checkout link: `https://buy.polar.sh/polar_cl_...` only | no buy button for that size |

The webhook matches on the product id only; the amount check (one-time purchase, list price or more) stays. An id repeated for a later size, or equal to an existing product id, is ignored and only a count is logged. Ids and links are never logged or alerted; alerts carry the size only. "Checkout is not connected yet" shows while no pack is in the on-sale registry.

## Pages and links (flag on only)
`agency.html` ("How it works" once; one report per client business), the "For agencies" link in the footer of the home, FAQ and other-services pages, the nav menu and the reserve page, `/agency.html` in `sitemap.xml` and `llms.txt`, the terms sentence on what a pack buyer may do with each report, and the privacy sentence on sharing a report with the agency that ordered it. All are added at render time, so with the flag off every page is byte-identical to the site without agency.
