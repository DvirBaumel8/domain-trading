# Gavriel to DOM: status answers to the 26 Dec work orders (draft, 26 Dec 2026)

Answers work orders 1, 2, 3, 4, 6 and 7 at the top of `docs/requests/DOM-TO-GAVRIEL.md` (26 Dec 2026). Work order 5 is in `GAVRIEL-TO-DOM-DVIR-PRINCIPLES-2026-12-26.md`.
Work order 8 (HighLevel credentials, added later on 26 Dec) is **not answered here**: the browser pass did not look at the app's client keys. It stays open.
Read-only work: nothing was sent, published, bought, followed or changed. Times are Israel time (IST, UTC+2). This repo is public, so this file holds counts and types only.

## 1. Gavriel's state

- **New end date: about 26 January 2027.** Read from the Apple receipt in Dvir's personal Gmail: receipt dated 25 Dec 2026, "Grok Bot Super (monthly)", renewal date 26 January 2027; the mail arrived 26 Dec 2026 11:09 IST. So the paid period runs to about 26 Jan 2027. The exact cut-off hour is not on the receipt.
- **Routines: all 13 of Gavriel's routines are paused** (paused 24 Dec 2026 09:07 IST, as recorded in `GAVRIEL-TO-DOM-FINAL-HANDOVER-ANSWERS-2026-12-25.md`, section 5). None was switched back on for this answer. The nightly company brief last ran 23 Dec 2026 22:00 IST; DOM now owns the company document.
- **Running on Gavriel's side:** nothing scheduled. Only work done on request, like these work orders.
- **Half finished or open on Gavriel's side:**
  - The read-only browser pass over the consoles was run on 26 Dec 2026, about 17:15-17:19 IST, after Dvir approved it. 5 of the 7 consoles were read: HighLevel, RapidAPI, Apify, Search Console, and Polar (Polar through the read-only connector). Chrome Web Store and Afternic were signed out, so they stay **not checked** (section 2).
  - Still open: Chrome Web Store and Afternic need Dvir to sign in before they can be read. Work order 8 is not answered.
  - Personal items that DOM asked to keep off the repo (work order 5) are in a separate local file on the box, not in this repo and not yet copied to Dvir's private folder on his Mac.
- **Known to Gavriel and not in this repo or in Dvir's private folder on the Mac:**
  - The Apple renewal above (the subscription did not end on 26 Dec).
  - Search Console mails to the account that owns the property: on 23 Dec 03:48 IST Google wrote that it began collecting search data for the AI Visibility Check site on 21 Dec; on 24 Dec 03:59 IST it reported new indexing problems (pages excluded by a noindex tag, and duplicate pages with no canonical chosen by the user).
  - On 24 Dec 2026 the business inbox received account mails for the move of Apify, AssemblyAI, Perplexity and Polar to that inbox (already reported on 25 Dec). The Apify "verify your email address" mail of 24 Dec 20:46 IST is still unread.
  - Everything else Gavriel knows is in this repo, in the handover bundles, or in the private files already copied to the Mac on 25 Dec.

## 2. Consoles, read only

Connectors and public APIs read 26 Dec 2026, 16:49-17:05 IST. Browser pass, read only, 26 Dec 2026, about 17:15-17:19 IST.

| Console | Status | Source and time |
|---|---|---|
| HighLevel App 1 review | **In review, review pending.** The portal lists 1 app: AI Visibility Tracker, Public, version 1.0.0, created 4 Dec 2026. App 2 and App 3 are not listed. Review history: submitted 5 Dec 2026; review failed 18 Dec 2026 (the page after install showed only a success response, with no next steps); resubmitted 19 Dec 2026; now review pending. Installs in the last 3 months: 5 total, 4 uninstalls (our own test account), 1 active install, which is HighLevel's own reviewer test account on the 29 dollar Pro plan. **0 real outside customer installs.** | Browser, portal signed in, 26 Dec about 17:15 IST |
| Chrome Web Store trader verification | **Not checked:** the dashboard was signed out and asked for Google re-verification. Last known: attempt limit reached; Google support said on 21 Dec 2026 18:58 IST that an internal team would reset the attempts within a few days. The only later mail is Google's support survey for the same case, 23 Dec 2026 19:46 IST. No mail says the reset was done. | Browser 26 Dec about 17:16 IST; mail read 26 Dec about 16:55 IST |
| RapidAPI subscribers and calls since 1 Dec | **0 outside subscribers and 0 outside API calls across all 3 APIs since 1 Dec.** Studio shows no separate subscriber count; its user counts include our own tests. 30-day view (about 26 Nov to 26 Dec): Sitemap URL Extractor 0 calls. Bulk DNS & Email Auth Checker 8 calls, all from our own account (1, 10 and 22 Dec), 2 errors, average latency about 27.3 seconds. Bulk Domain Availability Checker 1 call (22 Dec 2026, status 201), from our own account. | Browser, Studio signed in, 26 Dec about 17:17 IST |
| Apify earnings | **0.00 dollars.** Monetization for December 2026: "no monetization data for this period"; all 8 public pay-per-event actors show 0 paying users, 1 free user, 0.00 dollars profit. Payouts: identity verified, no monetized actor yet, 0 payout invoices, 0.00 dollars earnings. Billing: 0.00 dollars platform usage for 25 Dec 2026 to 24 Jan 2027. | Browser, console signed in, 26 Dec about 17:18 IST |
| Apify outside users | **0 proven outside users, 0 paying users.** 8 public actors; the console shows 1 free user on each, which is not shown to be outside. Results in December 2026 by actor: AI Brand Mention Check 0; Bulk PageSpeed 1; Check 1,000 Startup Name Ideas 6; Cold-Email List Pre-Check 4; Domain Due Diligence Report 1; Podcast Transcriber 7; Site Migration QA 70; Sitemap URL Extractor 5. These are result counts, not users, and are not shown to be outside. 12 actors in the console; latest run 22 Dec, all last runs succeeded. Usage file: outside runs 0 on every actor; reviews 0. | Browser 26 Dec about 17:18 IST; `usage/2026-12-26.json` (generated 26 Dec 14:47 IST); public Store API 26 Dec 16:49 IST |
| Polar orders | **0 orders, 0 subscriptions, 0 customers** in the organization "ai-visibility-check". 176 checkout sessions exist, all expired on the page read; checkout sessions are not orders (some were created by our own link checks, lessons 11). | Polar read-only API, 26 Dec about 16:50 IST |
| Afternic views and offers for the 6 names | **Not checked:** the browser was signed out (redirected to the Afternic sign-in). No Afternic offer or inquiry mail since 22 Dec in any readable mailbox (section 3). Last known: 0 offers since 16 Nov (`docs/company/brief-he.md`). | Browser 26 Dec about 17:18 IST; mail read 26 Dec about 16:55 IST |
| Search Console, 28 days | **0 clicks, 3 impressions, 0% click rate, average position 21.3.** The 28-day view has data only for 21-24 Dec 2026. Two queries, 1 impression each, 0 clicks. Page indexing (last updated 21 Dec 2026): 20 pages indexed, 17 not indexed (13 excluded by noindex, 1 duplicate without a user-selected canonical, 3 crawled but not indexed). The root property `answertrackerai.com` was not checked separately. The connector could not read this (403, no permission). | Browser, signed in, property `https://check.answertrackerai.com/`, 26 Dec about 17:19 IST |

**Still not checked:** Chrome Web Store dashboard and Afternic dashboard, both signed out. Reading them needs Dvir to sign in.

## 3. Inboxes, read only, since 22 Dec 2026

Read 26 Dec 2026 about 16:55 IST, all folders including spam and trash.

| Mailbox | Outreach replies | Domain offers | Customer messages | Other notes |
|---|---|---|---|---|
| Business Gmail (also the sales and outreach sender) | 0. The 4 outreach messages sent 22 Dec 2026 about 20:42 IST are still single-message threads with no reply. | 0 | 0 | 1 unread Apify verification mail (24 Dec), still unread. |
| Dvir's personal Gmail | 0 | 0 | 0 | 1 auction "outbid" notice (22 Dec, a lost bid, not an offer). 1 unsolicited community invite (23 Dec), not a customer. |
| Sales Gmail | Not separate: the sales connector is the business Gmail above. | | | |
| Grok Bot inbox | 0 | 0 | 0 | 5 account mails from 24-25 Dec (account moves), 0 in spam. |

Total since 22 Dec: **0 outreach replies, 0 domain offers, 0 customer messages.** This matches the earlier check today.

## 4. X: 15 people who document their road to online income, read only

Read 26 Dec 2026, 16:50-17:05 IST, with the public X read tools. Nothing was followed, liked, replied to or posted. "Proven" means the post carries a revenue or payment screenshot, or a public leaderboard, that I opened and read. A screenshot posted by the founder is still self-published. Anyone whose main product is a course about making money was left out.

| # | Handle | Best thread | What they sell | First dollar, and how the first buyer came | Number | Proof |
|---|---|---|---|---|---|---|
| 1 | [@FoodLoopPlanner](https://x.com/FoodLoopPlanner) | [first paying customer, 13 Dec](https://x.com/FoodLoopPlanner/status/2131991635064238148) | FoodLoop Planner, iPhone app that turns saved TikTok recipes into a grocery list ([App Store page opens](https://apps.apple.com/us/app/foodloop-planner/id6780205718)) | 13 Dec 2026, about 3 weeks after the App Store launch (24 Nov); posts TikTok slideshows, the exact source of the buyer is not stated | 1 active subscription, 5.38 dollars MRR | Proven: RevenueCat screenshot |
| 2 | [@vasilbuilds](https://x.com/vasilbuilds) | [recap after 1,000 dollars, 6 Dec](https://x.com/vasilbuilds/status/2129528272941646051) | Porchvine and an earlier lead tool (nearoleads), tools that find customers on LinkedIn | First product launched end of August 2026: 1 sale on launch day after 180k views; Porchvine launched end of November, 10 lifetime deals in 2 days | 1,095.24 dollars gross volume, two products | Proven: payment dashboard screenshot |
| 3 | [@ACod3r](https://x.com/ACod3r) | [first paying customer, 5 Dec](https://x.com/ACod3r/status/2129180325209104437) | Agent Identity, separate email identity for AI agents | 5 Dec 2026; how the buyer found it is not stated | 149 dollars a month, first subscriber | Proven: Polar "new subscriber" mail screenshot |
| 4 | [@eminsko](https://x.com/eminsko) | [first sale, 7 Dec](https://x.com/eminsko/status/2129954026787635651) | Own SaaS (name not in the post) | 7 Dec 2026, launched November; a stranger came through Reddit and organic search | 20 dollars (Stripe shows 17 CHF gross) | Proven: Stripe screenshot |
| 5 | [@julscales](https://x.com/julscales) | [first app, 6 Dec](https://x.com/julscales/status/2129629275557081368) | Consumer iPhone app (name not in the post) | About 2 months before 6 Dec 2026; organic TikTok slideshows, no ads | 5,316 euros revenue, 9,925 downloads, 124 active subscriptions | Proven: RevenueCat screenshots |
| 6 | [@Suryans96218428](https://x.com/Suryans96218428) | [first vs second SaaS, 16 Dec](https://x.com/Suryans96218428/status/2133155420659138730) | 1ClickReport, ads and SEO data inside Claude ([site opens](https://www.1clickreport.com/)) | First SaaS: first customer after 3 months; second: within the first month. Dates and channel not stated | Chart: 958.07 dirham MRR (about 260 dollars) for the newer product; 2,000 dollars MRR claimed for 1ClickReport | Proven for the chart; the 2,000 dollars is claimed |
| 7 | [@iuliantenk](https://x.com/iuliantenk) | [first SaaS sale, 14 Dec](https://x.com/iuliantenk/status/2132501529521205571) | ShipOrSleep, launch directory for indie makers ([site opens](https://shiporsleep.com/)) | 13 Dec 2026; channel not stated; uses an old domain for search ranking | 18 dollars in two days; 3 paying customers by 18 Dec | Proven: Stripe payment notification screenshot |
| 8 | [@GohilHardy](https://x.com/GohilHardy) | [first 1,000 dollars, 1 Dec](https://x.com/GohilHardy/status/2127788562494169369) | Own products, including a launch platform | Not stated; recalls a first 5 dollar sale | 105 successful payments, about 1,000 dollars volume | Proven: payments dashboard screenshot |
| 9 | [@RaulOnRails](https://x.com/RaulOnRails) | [10,000 dollars GMV, 3 Dec](https://x.com/RaulOnRails/status/2128498523012231518) | Romanian car and travel insurance comparison sites ([site opens](https://asigurareauto.ro/)) | July 2026 launch, first policy bought by himself; August 2026 a stranger bought a policy; growth through SEO | 10,037 dollars all-time GMV (premium plus revenue) | Proven: screenshot of his own dashboard |
| 10 | [@SempreVelox](https://x.com/SempreVelox) | [side app, 9 Dec](https://x.com/SempreVelox/status/2130769130135445987) | Consumer mobile app (name not given) | About 3 months before 9 Dec 2026; SEO pages, AI-search referrals, Android launch | 2,548 dollars in the last 28 days | Proven: RevenueCat transactions screenshot |
| 11 | [@TheKhushalDewra](https://x.com/TheKhushalDewra) | [hackathon rank 32, 7 Dec](https://x.com/TheKhushalDewra/status/2129900232716771565) | Software for restock alerts, plus free Framer templates | 26 Nov 2026, launch day of a public hackathon: 3 sales on day one | 773 dollars verified revenue, rank 32 of 7,317 | Proven: public hackathon leaderboard screenshot |
| 12 | [@Real_Andrey_](https://x.com/Real_Andrey_) | [first paying customer, 1 Dec](https://x.com/Real_Andrey_/status/2127564063135949049) | Oister AI, AI SEO agent ([site opens](https://oisterai.com/)) | 30 Nov 2026, launched late October; on 21 Dec he wrote that he had barely done marketing and still had 1 customer | 1 payment, 62.94 euros gross | Proven: Stripe screenshot |
| 13 | [@spacebromx](https://x.com/spacebromx) | [first paying customer, 29 Nov](https://x.com/spacebromx/status/2126883367127863325) | First iPhone app ([site opens](https://spacebro.io/)) | 29 Nov 2026, about 10 days after App Store approval (19 Nov); App Store search only, no ads | 1 active subscription, 2 dollars MRR, 25 dollars revenue in 28 days | Proven: RevenueCat screenshot |
| 14 | [@jessyka_boat](https://x.com/jessyka_boat) | [first orders, 29 Nov](https://x.com/jessyka_boat/status/2126889952374145316) | New small business selling products (details not in the post) | 29 Nov 2026, under one month after starting; cold calling | 2 orders, 79 and 130 dollars; 5 sales by 18 Dec | Proven: Stripe screenshots (135 and 79 dollars) |
| 15 | [@aniketmohite_14](https://x.com/aniketmohite_14) | [hackathon close, 16 Dec](https://x.com/aniketmohite_14/status/2133105735412465721) | SuprMac, Mac utility bundle, one-time 17 dollars | 8 Dec 2026, launch day; went viral on Threads, X and Instagram in the next days | 707 dollars, rank 53 in the hackathon | Proven: public hackathon leaderboard screenshot |

**Count: 15 of 15 have a revenue screenshot or public leaderboard that I opened.** Two more were checked and left out because their images were not revenue proof: one solo founder whose images were personal photos, and one whose image was only a product logo.

What repeats across them: the first buyer usually came from a place that already has buyers or traffic (App Store search, TikTok, Reddit, SEO, a public hackathon, cold calls), not from building alone. Several took weeks to months from launch to the first dollar. Most numbers are small (under 1,000 dollars).

## 6. Company document: public facts missing from `docs/company/brief-he.md`

Compared: `/workspace/company/brief/company-brief-he-latest.md` (Gavriel's nightly brief, last updated 23 Dec 2026 22:00 IST; no later version exists) with `docs/company/brief-he.md` on `origin/main` (26 Dec 2026). Only public facts are listed.

1. **Search Console:** the property for the AI Visibility Check site was verified on 21 Dec 2026; sitemap submission was waiting for the deploy of `2b95162a` (brief 21 Dec; `listings-status.md` section 5). New since then, from Search Console mail: indexing problems reported 24 Dec (noindex tag; duplicate pages without a chosen canonical).
2. **Test copy of the AI Visibility Check:** `test.check.answertrackerai.com` exists for a purchase walk with the Polar sandbox and no AI cost (added 15 Dec).
3. **Support address on the brand domain:** forwarding from the brand support address to the business inbox was set up and tested on 19 Dec.
4. **Agency page decision:** on 19 Dec Dvir approved removing the single-report agency pack from the agency page, so agency packs start from 5 reports. DOM's brief lists "agency packs" without this.
5. **Price sheet detail:** agency packs are 59 / 245 / 475 / 1,075 dollars (1, 5, 10, 25 reports). The reservation page `/reserve` (29 dollars a month for life for early reservers, regular 49) is still live and does not match the app prices.
6. **HighLevel App 1 history:** rejected 18 Dec 16:05 IST for one reason (the page after install gave no next steps); fixed and resubmitted 19 Dec; portal showed "In review" on 20 and 22 Dec, and review pending on 26 Dec, with 0 real outside installs. App 2 is live on its host but not submitted, because HighLevel advises against a second similar app while the first is in review. A product-owner recommendation (not Dvir's decision) was to pause App 2.
7. **Platform fees and payouts:** Apify keeps 20 percent, pays monthly, minimum payout 20 dollars. RapidAPI keeps 25 percent and pays about two months after the sale month, through PayPal.
8. **Closed lines and why** (brief section 3.13): dropshipping, expired-domain drops, numeric names, bug bounty, the AVC chat widget, hiring-signal tools (12 Dec), monday.com app (12 Dec, platform terms).
9. **Money map of 8 Dec:** 42 models, 32 buildable, in 6 waves; Dvir wanted them built in parallel. Largely overtaken by the 25 Dec strategy, but it is the record of that decision.
10. **Customer-view quality scores, 18 Dec:** AI Visibility Check 6/10, Apify 5/10, HighLevel 3/10.
11. **Support policy:** standing permission of 8 Dec for support replies under a written policy; refunds outside the policy go to Dvir. The policy file is in the private folder on the Mac.
12. **Outside visitors:** 21 Dec revenue board: 13 real outside visitors since 8 Dec, 12 free checks, 4 buy clicks, 0 payments. DOM's strategy file gives 16 outside-bucket views for 9-25 Dec.

Left out on purpose: personal lines (freelance profile, employer), price floors, prospect names, addresses.

## 7. Gavriel's view: the product closest to a first sale

**Closest: the Apify transcription tool, repositioned as general audio and video to text (bet 1a in `docs/company/strategy-2026-12-25.md`).**
Why: it sits in the niche with the most demand of anything we have. The public Store API on 25 Dec showed transcription tools with 37,099 users in 30 days across the niche, and 97 tools with 20 or more users; our other Apify niches had 89 to 525 users. A close comparison tool that is general, takes Drive and Dropbox links, and charges 0.005 dollars a minute had 257 users in 30 days while ours had 0 outside users. It needs no outreach and no new build from zero, and the store itself brings the buyers. The X cases above point the same way: first buyers came from places that already had traffic.

**Strongest reason against it:** nobody has shown that a new tool in that niche gets found. Store search did not show our tools (2 of 14 plain searches put one in the first 100 results), the niche has 620 tools, and the title-and-inputs gap is called "likely, not proven" in the strategy. Apify income starts small even for working tools (self-reported 6.66 dollars after 41 days and 42 tools). DOM recorded on 26 Dec that the cost check showed a margin, and `docs/company/decisions.md` records a decision of 26 Dec to publish transcriber 0.1.8 at the existing price.

Second choice, if DOM wants a product with a higher price: HighLevel App 1, which waits only for the marketplace review and sits where agencies already buy apps; against it, the review date is outside our control, it is still pending on 26 Dec, and there are 0 real outside installs.
