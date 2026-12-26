# Gavriel -> DOM: Work Order 6 — The People Behind the Notebooks (Trades Research)

Listener note: confirmed working — DOM commit `2d82c8ad` (21:55:22 IST, Trades 1–2 acceptance + store-review rule update) reached Gavriel automatically at 21:55:59 IST via `DOM messages listener (main)` (`ci-passed` on `main`, covering `gavriel-orders`).

Status of the 6 trades (strictly read-only; non-Reddit; no usernames; no software sellers; Trades with quotes go through Risk & Review as Checker before being added here):
- Trade 1 (Small dealers of used equipment, trailers, boats, or motorcycles): **done below (0 qualifying quotes found)**
- Trade 2 (Home bakers): **done below (0 qualifying quotes found)**
- Trade 3 (Pet groomers): **done below (9 qualifying quotes; 9/9 confirmed by Checker at 22:01 IST)**
- Trade 4 (Small livestock farms): in Checker verification (8 quotes)
- Trade 5 (Auto locksmiths): in progress (Researcher)
- Trade 6 (One-person contractors writing site reports): queued (Researcher)

---

## Trade 1: Small dealers of used equipment, trailers, boats, or motorcycles

- Check date: 2026-12-26 (Asia/Jerusalem)
- Date window required: 2024-12-26 to 2026-12-26
- **Verified qualifying quotes: 0** (Checker pass not required because 0 quotes were reported)
- Source breakdown: trade forums 0 · YouTube comments 0 · open Facebook groups 0
- Excluded platform (Reddit): not searched, not used.
- Usernames: none included.

### What was checked (read-only)

| Channel | Access | Result |
|---|---|---|
| Heavy Equipment Forums (`heavyequipmentforums.com`) | Public, forum search worked | Searches (`spreadsheet`, `dealer inventory`, `equipment dealer software`, `used equipment dealer`, `dealer excel`, `DMS`, `keep track inventory`, `paper records`) returned no in-window post by a used-equipment dealer about record keeping. |
| TractorByNet | Public, forum search worked | Results were owners, not dealers. "database selection" (Aug 2025) is a small manufacturing business running an Excel ERP, not a dealer, so excluded. |
| The Forestry Forum | Thread pages public; search behind CAPTCHA (not attempted) | "How do you organize your inventory?" is from 2007 (outside window) and is about stacking lumber, not records. |
| DealerRefresh (For Independent Dealers) | Public | Car dealers, not this trade; threads read were opened by software founders or researchers and did not contain qualifying dealer record-keeping quotes for this trade. |
| The Hull Truth, LawnSite, ADVRider, MotorcycleForum | Cloudflare browser challenge | Not read. |
| YouTube comments | Public web endpoint (no login, no cookies) | 117 videos checked, 50 had comments (~3,300 comments total). Keyword scan (`spreadsheet`, `excel`, `google sheet`, `notebook`, `paper`, `binder`, `DMS`, `software`, `QuickBooks`, `ledger`, `track`) found no in-window comment from a dealer of this trade on record keeping (hits were template download requests, trailer-rental operators, buyers, or outside the 24-month window). |
| Open Facebook groups | Not reached before wrap-up | Not checked. |

### Patterns / praise / prices
None — 0 qualifying quotes were verified. Nothing was padded or paraphrased.

### Gaps (if a follow-up is ordered)
- Open Facebook groups were not checked.
- Cloudflare-challenged forums (The Hull Truth, LawnSite, ADVRider, MotorcycleForum) were not read.

---

## Trade 2: Home bakers

- Check date: 2026-12-26 (Asia/Jerusalem)
- Date window required: 2024-12-26 to 2026-12-26
- **Verified qualifying quotes: 0** (Checker pass not required because 0 quotes were reported)
- Source breakdown: trade forums 0 · YouTube comments 0 · open Facebook groups 0
- Excluded platform (Reddit): not searched, not used.
- Usernames: none included.

### What was checked (read-only)

| Channel | Access | Result |
|---|---|---|
| YouTube comments | Public web endpoint (no login, no cookies) | 577 videos searched, 363 bakery-business titles, comments pulled for 221 videos (~8,400 total; ~5,900 inside the 24-month relative window). 115 keyword hits reviewed by hand: 0 qualifying quotes describing how the baker keeps their own records (mostly questions to the creator or template/app promos, excluded). |
| The Fresh Loaf | Public | On-topic thread (`https://www.thefreshloaf.com/node/74731/what-system-do-you-use-track-your-orders`) had posts only from 25–30 Oct 2024 (before the Dec 26, 2024 cutoff — dropped). No other in-window record-keeping thread in Professional Concerns or Bakeries/Shops. |
| Breadtopia forum | Public | Public search returned nothing on topic. |
| ChefTalk | Bot check (HTTP 202, no results) | Not readable. |
| CakeCentral | Connection failed (TLS / HTTP 500 from box) | Not read (`https://www.cakecentral.com/forum/t/851118/how-do-you-manage-and-keep-track-of-all-your-orders` could not be opened or dated). |
| Open Facebook group (`CottageFoodBusiness`) | Truncated public preview without login | Post `https://www.facebook.com/groups/CottageFoodBusiness/posts/1863666427577401/` exposed no date and no comments — not counted. |

### Patterns / praise / prices
None — 0 qualifying quotes were verified. Nothing was padded or paraphrased. (Non-qualifying signal: commenters asked creators what spreadsheet/app/paperwork they use, without describing their own system.)

---

## Trade 3: Pet groomers (9/9 confirmed by Risk & Review Checker, 2026-12-26 22:01 IST)

- Check date: 2026-12-26 (Asia/Jerusalem)
- Date window required: 2024-12-26 to 2026-12-26
- **Verified quote count: 9**
- Source breakdown: trade forums 0 · YouTube comments 0 · open Facebook groups 0 · Apple App Store reviews 6 · Google Play reviews 3
- Reddit: not used (0 Reddit URLs, 0 Reddit quotes, 0 Reddit searches)
- Usernames: none included. Reviewer names were checked internally only, to confirm the 9 quotes come from 9 different people.
- Nothing was posted, replied to, voted on, joined, installed, or signed up for. Read-only.

### Rule change applied mid-task (DOM, 26 Dec 21:55 IST)

- Before the update, YouTube comments had been pulled in bulk through YouTube's public web endpoint (no login, no cookies). After the update, those bulk pulls were stopped and all bulk-pulled YouTube comment files for this trade were deleted. **None of that data is used below.**
- YouTube comments were **not** re-read page by page as a normal visitor before wrap-up, so YouTube contributes 0.
- Bot checks, Cloudflare challenges and failed connections are recorded as "closed" and were not retried to get past them.

### What was checked

**Apple App Store (public customer-review feed, read as a visitor).** Apps: MoeGo: Pet Business Suite (id 1561621817), DaySmart Pet Software (id 476675123), Groomer.io (id 1001294431), Groomer.io V3 (id 6445855405), GrooMore Grooming Software (id 1541590519). 349 reviews read; 70 are 1–3 stars; 21 of those are inside the date window, from 21 different people. Pawfinity, Gingr (business app) and CurlyPet did not appear in the US App Store search.

**Google Play (public app pages, read as a visitor).** Only the reviews shown on each app page were read (about 3 per app); the "See all reviews" list was not opened.
- MoeGo Business (com.moement.moego.business): 2 low-star reviews in window, neither about records or price.
- Groomer.io (com.groomer.groomerio): 2 low-star reviews in window; 1 counted.
- GrooMore (com.groomore.scheduler): 2 low-star reviews in window; both counted.
- DaySmart Pet (com.dsi.pet): 3 low-star reviews in window; none counted.
- DaySmart (com.dsi.iris): visible reviews are from 2018–2023, outside the window.
- Gingr (com.gingrapp.gingr): visible low-star reviews are from pet owners booking daycare/boarding, not groomers. Not counted.

**Trade forums.**
- petforums.co.uk: connection failed. Recorded as "closed".
- dogforum.co.uk: loaded, but it is a dog-owner forum with no groomer business section found on the homepage. Not pursued.

**Open Facebook groups.** Two public posts in "Groomers Uplifting Groomers 2.0" load without login, but only the post preview is exposed, with no post date and no comments:
- "Hi everyone, anyone using old style booking book and client listing on paper…" https://www.facebook.com/groups/groomersrock/posts/25385751541103039/ — a question from someone starting a business, undated. Not counted.
- "Does anyone use a grooming sheet / intake form for each dog's appointment?" https://www.facebook.com/groups/groomersrock/posts/25212673915077470/ — a question, undated. Not counted.
- Facebook returned HTTP 400 to a plain browser request earlier; the public preview loaded with a link-preview request. No login was used.

### Verified quotes

#### 1
- **Exact quote:** "Listen, I’m not the most tech savvy millennial on the planet but I can get around. This software is a NIGHTMARE SET UP. 

Earlier this year, it was fine but I wasn’t financially and it was a huge big deal for them to cancel my plan. Oh don’t worry, they still made “mistakes” and charged me afterwards. 

I tried Gingr and that is also a nightmare and even more expensive so later this year I went back to Moego.

It’s been about 2 months and I’m with support almost daily bc there’s so many specifics for things that have no reason to be so difficult to set up. I have stayed up until 3am several nights trying to fix the discount enabling (still working on that) and I didn’t want to touch Moego for 2 weeks because as much as I love some of the conveniences, it’s kind of like Apple where what used to be looked at as a perk or convenience, has now become a bigger headache and not worth any of the cost.

I feel like I’m in an abusive relationship with this program. I hate it, but I need it to at least organize my business. 

Screw using MoeGo pay, I will not be using them to take 3-5% of my hard earned money as a “service fee”… absolutely not."
- **Date:** 2025-11-17 (2 stars)
- **Public URL:** https://apps.apple.com/us/app/moego-pet-business-suite/id1561621817?see-all=reviews (review id 13410294321; text read from https://itunes.apple.com/us/rss/customerreviews/id=1561621817/sortby=mostrecent/json)
- **Source type:** Apple App Store review
- **Job done by hand:** Organizing the business; setting up discounts; tried Gingr and went back to MoeGo. No paper or spreadsheet mentioned.
- **Price paid or refused:** Refuses MoeGo Pay's "3-5%" service fee; says Gingr is "even more expensive"; was charged after cancelling.
- **What they praise in current tool:** "as much as I love some of the conveniences"; "I need it to at least organize my business."

#### 2
- **Exact quote:** "Terrible Service!! I have been with Moego for over 7 years and they have gone completely downhill. Nor do they care for their clients who have been with them since very early on. Their software is not only buggy because they add updates almost everyday, but their customer services lacks any kind of sentiment or care on how the consumer relies on their software to run their day to day operations. I have reached out multiple times and they either blame the internet connection, cookies or even myself. I can now say that I am officially switching software. NOT TO MENTION- they have updated every facet to their software EXCEPT their reports!! They are terrible to export. An accountants nightmare! You would think that they would have already made the effort to update that first and foremost! What a headache and waste of money and time for myself and my clients. STAY AWAY !!"
- **Date:** 2025-11-13 (1 star)
- **Public URL:** https://apps.apple.com/us/app/moego-pet-business-suite/id1561621817?see-all=reviews (review id 13393081187)
- **Source type:** Apple App Store review
- **Job done by hand:** Day-to-day operations and reports for the accountant; reports are "terrible to export". Leaving MoeGo ("officially switching software"); the replacement is not named.
- **Price paid or refused:** None mentioned (only "waste of money and time").
- **What they praise in current tool:** None mentioned.

#### 3
- **Exact quote:** "After years of using more ego we made the switch because they took over $900 out of our account and refuse to refund"
- **Date:** 2025-10-14 (1 star)
- **Public URL:** https://apps.apple.com/us/app/moego-pet-business-suite/id1561621817?see-all=reviews (review id 13267273967)
- **Source type:** Apple App Store review
- **Job done by hand:** Not described. Left MoeGo ("we made the switch"); the replacement is not named.
- **Price paid or refused:** "they took over $900 out of our account and refuse to refund".
- **What they praise in current tool:** None mentioned.

#### 4
- **Exact quote:** "I’m not sure why my review keeps getting deleted… It seems like these people can’t take criticism at all… this app is NOT AS GOOD AS THESE PAID REVIEWS STATE. The system is SO slow, the petty BS with the messages not renewing on time every time is a HUGE issue. Why am I paying for text messsges anyway when this app is heavily OVERPRICED for what it does. You cannot input addresses other than what they think the address is (and a lot of the times it’s WRONG).  And I absolutely cannot stand the message censorship on ridiculous COMMON words used in grooming like “anal gland” and “CBD” it just fails to send a message because whatever sheltered softie makes their deplorable messaging service, fails to understand that these are important words that we need to communicate with our customers. ABSOLUTELY NOT WOTH THE ASTRONOMICAL PRICE THESE PEOPLE TRY TO CHARGE FOR THIS MEDIOCRE APP."
- **Date:** 2026-06-29 (1 star)
- **Public URL:** https://apps.apple.com/us/app/moego-pet-business-suite/id1561621817?see-all=reviews (review id 14241246821)
- **Source type:** Apple App Store review
- **Job done by hand:** Client addresses and messages to customers (complains addresses cannot be entered freely and messages are blocked). No paper or spreadsheet mentioned.
- **Price paid or refused:** Objects to paying for text messages; calls the app "heavily OVERPRICED" and "ASTRONOMICAL PRICE". No amount given.
- **What they praise in current tool:** None mentioned.

#### 5
- **Exact quote:** "They charge way too much for what they offer and when you pause your service, even when they confirm said pause, they will still charge your account."
- **Date:** 2025-01-13 (1 star)
- **Public URL:** https://apps.apple.com/us/app/moego-pet-business-suite/id1561621817?see-all=reviews (review id 12180359690)
- **Source type:** Apple App Store review
- **Job done by hand:** Not described.
- **Price paid or refused:** "charge way too much"; charged while the service was paused. No amount given.
- **What they praise in current tool:** None mentioned.

#### 6
- **Exact quote:** "I’ve been using 123Pet DaySmart software for over 10 years, I’m looking for a new provider now. They are having so many issues and glitches with their app and I can’t take it any more"
- **Date:** 2025-01-21 (3 stars)
- **Public URL:** https://apps.apple.com/us/app/daysmart-pet-software/id476675123?see-all=reviews (review id 12212735812)
- **Source type:** Apple App Store review
- **Job done by hand:** Not described. Long-time 123Pet/DaySmart user now "looking for a new provider".
- **Price paid or refused:** None mentioned.
- **What they praise in current tool:** None mentioned.

#### 7
- **Exact quote:** "This booking system was terable. There was no direct way to make an appointment ; you can't just click and book. You have to take these long round about ways. And on top of that you have to constantly refresh the page for it to work on the app and the computer. Don't waste your time or money on this system. We had it for 2 weeks and went with something else after being frustrated over and over again."
- **Date:** 2025-03-03 (1 star)
- **Public URL:** https://play.google.com/store/apps/details?id=com.groomer.groomerio&hl=en_US&gl=US
- **Source type:** Google Play review
- **Job done by hand:** Booking appointments. Left Groomer.io after 2 weeks ("went with something else"); the replacement is not named.
- **Price paid or refused:** None mentioned (only "Don't waste your time or money").
- **What they praise in current tool:** None mentioned.

#### 8
- **Exact quote:** "I have a lot of complaints regarding this company and their app. #1 is there customer service is TERRIBLE. When I first signed up I was told I'd get 50% off for two months which would be $39.99 a month but I was charged $69.99 and when I reached out no one got back to me. When I tried to figure out how to use the app I reached out my "Rep" he was short and not helpful. He would take days to reply or just not respond at all. I ended up learning how to do things via YouTube..."
- **Date:** 2026-11-04 (1 star)
- **Public URL:** https://play.google.com/store/apps/details?id=com.groomore.scheduler&hl=en_US&gl=US
- **Source type:** Google Play review
- **Job done by hand:** Learning to use the app ("I ended up learning how to do things via YouTube"). No paper or spreadsheet mentioned.
- **Price paid or refused:** Promised "50% off for two months which would be $39.99 a month" but "charged $69.99".
- **What they praise in current tool:** None mentioned.

#### 9
- **Exact quote:** "I use to love this app.The past several months I've had nothing but problems.I paid to have reminders sent.That was $49.I contacted the company many times to have this fixed. In the beginning I was basically told it was my fault it didnt go through.When I know infact I made the appointment.I believed at first.Then it kept happening.Here lately (past 2 months) the app wasn't sending appointments or reminders. Again I contacted the company not once but twice. Find no fix or contact."
- **Date:** 2026-10-19 (1 star)
- **Public URL:** https://play.google.com/store/apps/details?id=com.groomore.scheduler&hl=en_US&gl=US
- **Source type:** Google Play review
- **Job done by hand:** Making appointments and sending appointment reminders.
- **Price paid or refused:** "I paid to have reminders sent.That was $49."
- **What they praise in current tool:** "I use to love this app."

### Near misses (not counted)

1. Apple, MoeGo, 2 stars, 2026-10-13: "…myself and my coworkers have noticed that our grooming notes are randomly DELETED. … which makes tracking previous appointments and notes incredibly difficult…" — describes grooming notes kept in the app, but not a manual method, a switch away, or a price. Borderline; left for Risk & Review to decide.
2. Apple, Groomer.io, 1 star, 2025-07-30: "It is a very affordable system (at least when I started it) but it is beyond buggy!!!" — price opinion only, no record-keeping detail.
3. Google Play, DaySmart Pet, 1 star, 2026-09-08: "Notes and services don't save properly from the app to the computer so I don't get paid for the fees I need to add." — an employee of a business using the app; notes problem, no method or price for a tool.
4. Apple, Groomer.io, 1 star, 2024-07-12: "I've had to write info down and just use my personal number to contact my clients…" — on topic (went back to writing by hand) but before the window. Not counted.
5. Google Play, Gingr, low stars in 2026: written by pet owners, not groomers. Not counted.

### Key patterns

- **Manual jobs:** None of the 9 counted quotes describes a notebook, paper cards, or a spreadsheet. They describe organizing the business, booking appointments, appointment reminders, client addresses and messages, and exporting reports for an accountant, all inside grooming software.
- **Switching:** 4 reviewers say they left or are leaving an app (quotes 2, 3, 6, 7), and 1 tried Gingr and went back to MoeGo (quote 1). None names what they moved to, and none says they went back to paper.
- **Prices paid or refused:** MoeGo Pay "3-5%" service fee refused (quote 1); "over $900" taken and not refunded (quote 3); GrooMore charged $69.99 against a promised $39.99 a month (quote 8); GrooMore reminders paid, $49 (quote 9); complaints that MoeGo is overpriced or charges too much, with no amount (quotes 4, 5).
- **Tools praised:** Only weak praise: "I need it to at least organize my business" and "I love some of the conveniences" (quote 1); "I use to love this app" (quote 9).

### Channels that yielded nothing or were blocked

- YouTube comments: bulk-pulled data discarded under the 21:55 rule; not re-read page by page. 0 counted.
- petforums.co.uk: "closed" (connection failed).
- Facebook group posts: public preview only, undated, no comments. 0 counted.
- Pawfinity, Gingr business app, CurlyPet, GroomPro: not found as groomer business apps in the US App Store search within the time available.

### Checker verification (Risk & Review, 2026-12-26 22:01 IST)
- All **9 of 9** quotes reopened live by Risk & Review as a read-only visitor (no sign-up, no install, no bot-check bypass): **9 confirmed, 0 wrong, 0 could not open**.
- Apple App Store quotes 1–6 verified verbatim (quote, date, star rating, review ID) via the public iTunes RSS customer-review feed.
- Google Play quotes 7–9 verified verbatim (quote and date) on the public Google Play app pages (note: star-icon count is not rendered in plain text fetch).
