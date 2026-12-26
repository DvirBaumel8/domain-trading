# Marketplace and store listings: status with evidence dates

Written 23 Dec 2026 (about 00:50 IST) by Gavriel for handover bundle 2; imported by DOM the same night. A dated snapshot, not kept current. The bundle 1 playbooks (`docs/playbooks/apify-console.md`, `rapidapi-studio.md`, `chrome-web-store.md`) explain **how** to change each store; this file records **where each listing stands** and how well that is known. `ops/live-manifest.json` stays the single source of truth for what is live.

**Verified** means checked against a live source (public API, public page, or a dated portal screenshot) on the date given. **Reported** means written in company notes or the repo but not re-checked live for this file. **Unverified** means no current evidence.

## 1. Apify Store, account `looped_kite`

Live sources: public Store API (`GET https://api.apify.com/v2/store`, username `looped_kite`, no credential), read 23 Dec 2026 00:46 IST; latest usage file `usage/2026-12-22.json` on the `apify-usage` branch (generated 22 Dec 2026 15:49 IST); `ops/live-manifest.json` (updated 22 Dec 2026 20:55 IST).

| Actor | Public (Store API, 23 Dec 00:46) | Build (usage file 22 Dec 15:49) | Manifest expected build | Note |
|---|---|---|---|---|
| bulk-dns-email-auth-checker | yes | 0.1.8 | unknown | public, priced |
| sitemap-url-extractor | yes | 0.1.11 | unknown | public, priced |
| bulk-domain-availability-checker | yes | 0.1.13 | 0.1.12 | public, priced |
| domain-checkup-report | yes | 0.1.14 | 0.1.13 | public, priced |
| broken-link-auditor | yes | 0.1.13 | unknown | public, priced |
| bulk-pagespeed-checker | yes | 0.1.11 | 0.1.10 | public, pay per event |
| ai-brand-mention-check | yes | 0.2.11 | 0.2.10 | public, priced |
| podcast-transcriber | yes | 0.1.9 | 0.1.8 | public, priced; published 26 Dec 2026; the 19 Dec drift incident (INC-2026-12-19-03) |
| wayback-domain-history | not in Store (private) | 0.1.4 | unknown | private, unpriced; public listing was dropped for Internet Archive terms |
| rapidapi-bulk-domain-availability-checker | not in Store (private) | 0.1.2 | 0.1.3 | RapidAPI back end; 0.1.3 built 22 Dec about 20:45 IST, after the usage file |
| rapidapi-bulk-dns-email-auth-checker | not in Store (private) | 0.1.3 | 0.1.4 | RapidAPI back end; 0.1.4 built 22 Dec about 20:45 IST, after the usage file |
| rapidapi-sitemap-url-extractor | not in Store (private) | 0.1.2 | unknown | RapidAPI back end; not in `apify-push` |

- **Verified:** exactly 8 public Store actors on 23 Dec 00:46 IST, the same 8 as the manifest. The public Store API shows 1–2 total users per actor; those counts include our own runs and are **not** evidence of outside users.
- **Reported:** developer badge verified on all 8 public actors (20 Dec); Store icons and text updated 21 Dec (company brief 21 Dec).
- **Closed by DOM (23 Dec):** the 5 "unknown" builds are now in the manifest, copied from `usage/2026-12-22.json` (0.1.7, 0.1.10, 0.1.12, 0.1.4, 0.1.2). The next `apify-usage` run should show the RapidAPI back ends at 0.1.3 and 0.1.4, as the manifest expects.
- Earnings and other users' charged events are not available through the Apify API; they are only in the console (usage file note).

## 2. RapidAPI, 3 public paid APIs

| Listing | Public page (read 23 Dec 2026 00:48 IST) | Back end |
|---|---|---|
| Bulk Domain Availability Checker | HTTP 200, page title matches | private actor rapidapi-bulk-domain-availability-checker 0.1.3 |
| Bulk DNS & Email Auth Checker | HTTP 200, page title matches | private actor rapidapi-bulk-dns-email-auth-checker 0.1.4 |
| Sitemap URL Extractor | HTTP 200, page title matches | private actor rapidapi-sitemap-url-extractor |

- **Verified:** all 3 listing pages answer 200 on 23 Dec 00:48 IST.
- **Reported:** public since 1 Dec; plans 9 / 25 / 75 / 150 dollars a month, no free plan (checked 14 Dec). The paid-caller cap regression was fixed (`bf003cab`, 22 Dec) and the two redeployed back ends passed 11-item test calls (22 Dec).
- **Open:** the Hub documentation text update is **not uploaded**. It waits for Dvir's own yes naming the listing(s). **Warning (22 Dec):** RapidAPI Studio has no documentation-only import; importing an OpenAPI file can overwrite the live Base URL, host or endpoint paths. Check in Studio first, or edit text by hand in the editor (`docs/playbooks/rapidapi-studio.md`).
- **Unverified:** subscribers, revenue and payout status on RapidAPI after 1 Dec (only visible in Studio).

## 3. GoHighLevel marketplace

| App | Status | Evidence |
|---|---|---|
| App 1 "AI Visibility Tracker", version 1.0.0 | **In review** | Portal screenshots: 20 Dec 21:53 IST (My apps: 1 app, 1.0.0, In review) and 22 Dec 08:43 IST (Versions: 1.0.0, In review, 1 install, last updated 19 Dec 2026). |
| App 2 "AI Audit" / Prospect Audit (`audit.answertrackerai.com`) | Not submitted; draft | Portal "My apps" on 20 Dec listed only App 1. Live host answers 302 to `/support` (checked 23 Dec 00:48 IST). |
| App 3 "Email Domain Health" (`ghl-health-app/`) | Not live; phase 1a built, not submitted | Repo and manifest; no portal listing. |

Timeline of App 1 (company brief):
- 5 Dec: first submitted, version 1.0.0, in review.
- 18 Dec 16:05 IST: disapproved for one reason: the page after install (`/oauth/success`) showed only a success message, with no next steps.
- 19 Dec: fixes deployed (`4fe768fd`), live checks switched on (`GHL_APP_ENABLED=1`, monthly spend cap 20 dollars), resubmitted; the version row shows last updated 19 Dec.
- 20 and 22 Dec: portal shows In review, no comments.

Other facts:
- Pro plan 29 dollars a month per sub-account, 14-day trial (portal, 20 Dec). At install the price showed 33.35 dollars on 5 Dec; whether that is a marketplace fee is unverified.
- Live App 1 commit per manifest: `8c9f623b` (22 Dec). Live App 2 commit is unknown (the app reports `sha=unknown`); inferred `bf7c516f`.
- The manifest note for both GHL apps still says "Marketplace app draft, not submitted". For App 1 that was out of date; DOM updated it on 23 Dec (submitted, In review).
- HighLevel's guidance: do not submit a second, similar app while the first is in review. App 2 stays unsubmitted.
- 19 Dec recommendation by the HighLevel product owner (not a decision by Dvir): consider pausing App 2 because HighLevel already offers agencies a similar free tool, and build App 3 after App 1 is approved.
- **Unverified:** any review result after 22 Dec 08:43 IST.

## 4. Chrome Web Store, "Can AI read my site?" 0.1.0

- **Reported:** package 0.1.0 built in the repo; nothing uploaded; no store item number; not public (`ops/live-manifest.json`, `chrome-ext/STORE-NOTES.md`). Developer fee of 5 dollars paid 10 Dec.
- **Blocker (reported, Google support mail 21 Dec 2026 18:58 IST):** trader (merchant) verification hit the attempt limit. Support passed the case to an internal team to reset the attempts within a few days and suggested a mobile number from another carrier or a virtual number that receives SMS. Company notes expect this around 24 Dec; no date was promised.
- **Open:** the publisher name shown in the store must match the privacy page (raised 14 Dec).
- After 26 Dec, verification and upload are Dvir's own browser steps (`docs/playbooks/chrome-web-store.md`).

## 5. Related live surfaces (for context)

- AVC `check.answertrackerai.com/health` 200 (23 Dec 00:48 IST); manifest live `2b95162a`. R1 accuracy audit page `/accuracy` returns 404, which matches the switch `AVC_ACCURACY` being off.
- Google Search Console verified for `check.answertrackerai.com` on 21 Dec (reported); sitemap submission was waiting for the `2b95162a` deploy.
- Polar: 0 orders (revenue board, 21 Dec).
