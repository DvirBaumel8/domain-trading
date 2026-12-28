Listener delivered DOM commit `5e662c8f` via trigger `ci-passed` on `main` (2026-12-28 IST). Sent in parts as requested: **Points 1 and 2 first** (verified by Checker below); Points 3, 4, and 5 will be appended once Researcher and Checker finish.

# Work Order 14, Points 1 and 2: letter-posting sellers and how buyers reach them

Prepared 2026-12-28, about 10:47–10:56 Israel time (IST), for DOM work order 14 (DOM commit `5e662c8f`).
Shape under test: a consumer/small-business website where a person uploads or writes a letter, pays per letter, and it is printed and posted.

## Method and access

- [read by you] All pages below were opened signed out with plain `curl -sSL`, one page at a time per site, with a pause of about 2.2 seconds between pages of the same site. No sign-up, no purchase.
- [read by you] X was searched with the `x` MCP connector (`search_posts_all`). X posts are cited only as `https://x.com/i/web/status/<id>`. No at-handles and no private people names are written here.
- [read by you] Google Ads Transparency Center returned HTTP 429 on the first request (redirect to `https://www.google.com/sorry/index`, "unusual traffic" captcha) at 2026-12-28 10:53:36 IST. Google was stopped for the run after that.
- [read by you] Meta Ad Library returned HTTP 403 with a JavaScript challenge page (`executeChallenge`) at 2026-12-28 10:53:41 IST: "closed".
- [read by you] Flippa returned HTTP 403 with a "Just a moment..." challenge page at 2026-12-28 10:53:12 IST: "closed". No other fetcher was tried.
- [read by you] Acquire.com listing page returned HTTP 200 but the HTML is an empty app shell (3,260 bytes, no listing text): content not readable signed out with curl.
- Search-result observations are marked [only seen in a search result]. The search tool is not Google itself, and it is not localised to the US or UK, so positions are "as returned by the search tool", not a guaranteed Google rank.

## Known sellers, re-read today on TrustMRR

- [read by you] PostalForm, domain `postalform.com`. https://trustmrr.com/startup/postal-form (opened 2026-12-28 10:47:16 IST, HTTP 200). Page title: "PostalForm revenue: $11,294 in the last 30 days | TrustMRR". All-time revenue "$50,311". "Revenue is verified with Stripe API key." Founded October 2024, United States. Pricing "Starting at $3.40". Ahrefs Domain Rating "52". The page data field `marketingChannels` is empty (`[]`).
- [read by you] Send Letters Online UK, domain `sendlettersonline.co.uk`. https://trustmrr.com/startup/send-letters-online-uk (opened 2026-12-28 10:47:19 IST, HTTP 200). Page title: "Send Letters Online UK revenue: $5,218 in the last 30 days | TrustMRR". All-time revenue "$32,849". "Revenue is verified with Stripe API key." Founded May 2026, United Kingdom. Pricing "Pay per letter. Volume discounts available from 100 letters per month." Ahrefs Domain Rating "13". `marketingChannels` is empty (`[]`).
- [read by you] PrintPigeon Ltd, domain `printpigeon.co.uk`. https://trustmrr.com/startup/printpigeon-ltd (opened 2026-12-28 10:47:21 IST, HTTP 200). All-time revenue "$35,212". Last-30-days revenue in the page data: `0`. Founded November 2016, United Kingdom. Ahrefs Domain Rating "37". `marketingChannels` is empty (`[]`).
- Note: DOM's plan text says PostalForm "$11,511 in 30 days" and Send Letters Online UK "$5,226 in 30 days" (read 27 Dec). Today's live titles are $11,294 and $5,218. The 30-day figure moves every day.

---

## Point 1 — A third small seller in exactly this shape earning $1,000+ a month

### Verdict: `0 found`

- [read by you] No third small seller in exactly this shape (upload/write a letter, pay per letter, printed and posted) was found with stated earnings of $1,000+ a month (or $12,000+ a year) for the current period, on X, on TrustMRR, or on public web pages reachable signed out.

### Where I looked

- [read by you] TrustMRR startup sitemap https://trustmrr.com/startup-sitemap.xml (opened 2026-12-28 10:47:58 IST, HTTP 200): 14,510 `<loc>` entries, of which 14,366 are startup pages. I matched slugs on letter/post/mail/print/pigeon/paper/fax/owl and similar words, and opened the candidates listed below.
- [read by you] TrustMRR United Kingdom pages https://trustmrr.com/country/GB and `/country/GB/page/2` … `/page/10` (opened 2026-12-28 10:51:44–10:52:15 IST, all HTTP 200): 891 distinct UK startup links. Letter-type names among them: Send Letters Online UK, PrintPigeon Ltd, Postage.TO, V62Form. No other UK letter-posting seller.
- [read by you] TrustMRR search `https://trustmrr.com/search?q=letter` (and `mail`, `post`) returns the same page with no results in the HTML (search runs in the browser), so it could not be used.
- [read by you] X searches (full archive): `PostalForm`; `"Send Letters Online"`; `PrintPigeon`; `postalform.com`; `sendlettersonline`; `("send letters online" OR "mail a letter online" OR "send a letter online") (MRR OR revenue OR month)` (0 results); `(letter OR letters) ("print and mail" OR "print and post" OR "printed and posted") (MRR OR revenue)` (0 results); `("letter posting" OR "posting letters" OR "letters online" OR "letter service") (MRR OR revenue OR "a month" OR "/mo")`; `(Mailform OR PC2Paper OR Docmail OR PostOwl OR "Postage.TO" OR Sendpaper OR "sendmypaper") (revenue OR MRR OR "$" OR "£")`; `("post a letter online" OR "letter posting service" OR "online post office") (revenue OR MRR OR sales OR customers)` (0 results); `(PostOwl OR PostRight OR ModernMail OR DocuPost OR MappyMail) (revenue OR MRR OR customers)` (0 results); `trustmrr (letter OR letters OR postal OR "print and mail")`. None gave a third seller with stated earnings.
- [only seen in a search result] Web searches for founder interviews (Indie Hackers, Starter Story, Failory), sale listings (Flippa, Acquire.com, Empire Flippers, Microns) and named rivals (Mailform, PC2Paper, Docmail, Click2Mail, LetterStream, PostOwl, PostRight, ModernMail, MappyMail, Mailman API, DocuPost, The Letter Pilot, Have It Printed, AmericanSend). No interview or sale listing with stated monthly earnings for a small seller of this shape was found. Flippa itself was "closed" (challenge page).

### Closest near misses (and why each does not qualify)

1. **Sendpaper** (`sendmypaper.com`, US). Same shape. [read by you] https://trustmrr.com/startup/sendpaper (opened 2026-12-28 10:48:34 IST, HTTP 200). Title: "Sendpaper revenue: $185 in the last 30 days | TrustMRR". All-time "$245". "Print and mail letters, postcards, and certified mail online or through AI agents, without visiting the post office." Pricing "Pay per piece: postcards from $1.69, letters from $1.99, certified letters from $9.99". Founded February 2026. Stripe-verified. **Does not qualify: $185 in 30 days is far below $1,000.** [read by you] X post https://x.com/i/web/status/2132211597838061851 (2026-12-13): "Sendpaper just joined TrustMRR 💰 Revenue (30d): $118 💵 Total revenue: $163 📈 Growth (30d): +180%".
2. **Postage.TO** (`postage.to`, UK). Same shape. [read by you] https://trustmrr.com/startup/postage-to (opened 2026-12-28 10:48:40 IST, HTTP 200). Title: "Postage.TO: startup for sale, $9.5K, $43/mo revenue". "Postage.TO is the easiest way to send physical letters online across the globe". All-time "$3,135". Page data last-30-days revenue `43.2`. Founded January 2025. Stripe-verified. **Does not qualify: about $43 a month.**
3. **PrintPigeon Ltd** (`printpigeon.co.uk`, UK). Same shape. [read by you] https://trustmrr.com/startup/printpigeon-ltd. All-time "$35,212", last 30 days `0`. **Does not qualify: $0 now** (already known to DOM).
4. **V62Form** (`v62form.co.uk`, UK). [read by you] https://trustmrr.com/startup/v62form (opened 2026-12-28 10:52:27 IST, HTTP 200). All-time "$33,777"; page data last-30-days revenue `0`. "Complete your DVLA V62 form quickly and securely online." Pricing "Free Download: £0, Print & Ship: £11.95, Complete Service: £39.95". Founded March 2025. **Does not qualify: one DVLA form, not a general upload-a-letter service, and $0 in the last 30 days.** (Send Letters Online UK also has a page `/v62-form-online` in its sitemap.)
5. **PostRight** (UK). Same shape, solo built. [read by you] https://www.tinystartups.com/startup/postright (opened 2026-12-28 10:53:16 IST, HTTP 200). "Build a letter online, pay per send, and the platform handles printing ... and Royal Mail dispatch". "Built solo on Next.js, Supabase, Netlify, and Stripe". "Live since March 2026, growing through organic search and UK consumer rights communities." Page says "No revenue information". **Does not qualify: no earnings stated.**
6. **BirthdayCards.ai**. [read by you] https://trustmrr.com/startup/birthdaycards-ai (opened 2026-12-28 10:50:34 IST, HTTP 200). Title "BirthdayCards.ai revenue: $104 in the last 30 days | TrustMRR". "Personalized greeting cards for all occasions, printed and mailed or delivered as eCards." **Does not qualify: greeting cards, not letters, and $104.**
7. **DocuPost** (`docupost.com`). Same shape, but not shown to be small and no earnings stated. [read by you] https://docupost.com/about/ (opened 2026-12-28 10:55:06 IST, HTTP 200). Title "About DocuPost: Online Mailing for 100,000+ Businesses"; "founded in 2021". **Does not qualify: no earnings figure, and "100,000+ Businesses" does not read as a small seller.**
8. **Other same-shape sites seen in search results, no earnings found:** PostOwl (`postowl.uk` / `postowl.org`), ModernMail (`modernmail.co.uk`), `sendlettersonline.uk` (a different domain from `sendlettersonline.co.uk`), MappyMail, Mailman API, The Letter Pilot, Have It Printed, AmericanSend, RobotPostal (agent API; its "Open books" numbers load by script and were not in the HTML). [only seen in a search result] for the names; none showed a monthly earnings figure in the results.
9. **Not the shape:** snail-mail subscription clubs (a creator mailing their own letters to subscribers), e.g. [only seen in a search result] https://www.cnbc.com/2026/04/30/gen-z-snail-mail-subscription-clubs-making-thousands-per-month.html and X post https://x.com/Codie_Sanchez/status/2124874200481464521 ("almost $60k a month mailing physical letters"). Love Letter (https://trustmrr.com/startup/love-letter, "$63,308 in the last 30 days") is an $85 desk mailbox device ("IoT Hardware"). AutoPrintEmail (https://trustmrr.com/startup/autoprintemail, "$2,339 in the last 30 days") prints incoming emails on the customer's own printer.
10. [only seen in a search result] Mailform annual revenue "$256,665" on https://prospeo.io/c/mailform-revenue is a third-party estimate, not a seller statement, and was not opened. Not counted.

---

## Point 2 — How buyers reach PostalForm and Send Letters Online UK

### 2.1 Pages built for search

#### PostalForm (`postalform.com`)

- [read by you] https://postalform.com/robots.txt (2026-12-28 10:51:00 IST, HTTP 200): allows all, disallows `/admin`; explicitly allows AI crawlers (OAI-SearchBot, GPTBot, ChatGPT-User, PerplexityBot, ClaudeBot, Google-Extended and others); points AI agents to `/skill.md`, `/llms.txt`, `/llms-full.txt` and MCP manifests. Sitemap: `https://postalform.com/sitemap.xml`.
- [read by you] https://postalform.com/sitemap.xml (10:51:02 IST, HTTP 200) is an index of 2 sitemaps: `sitemap-pages-1.xml` and `sitemap-forms-1.xml`.
- [read by you] https://postalform.com/sitemap-pages-1.xml (10:51:08 IST, HTTP 200): **471 URLs**. https://postalform.com/sitemap-forms-1.xml (10:51:10 IST, HTTP 200): **135 URLs**. **Total 606 URLs.** Last-modified dates run from 2026-01-11 to 2026-12-26.
- [read by you] Separate blog: https://blog.postalform.com/sitemap.xml (10:54:12 IST, HTTP 200): 15 URLs (product updates, Stripe/Forbes coverage, launches).
- [read by you] Page groups in the 606 (count of URLs):
  - `/international-mail/...`: 162 — country pages and country-to-country pages (e.g. `/international-mail/germany-to-united-states`). Hub page says "Prices, delivery times and address rules for 12 countries" (https://postalform.com/international-mail, 10:55:01 IST).
  - `/forms...`: 135 — official forms by agency (`/forms/irs`, `/forms/medicare`, `/forms/va`, `/forms/uscis`, `/forms/social-security`, `/forms/dmv`, `/forms/courts`) and 55 topic pages (`/forms/topic/...`).
  - top-level pages: 119 — e.g. `/send-letter-online`, `/send-a-letter-online-free`, `/certified-mail-online`, `/mail-pdf-online`, `/mail-a-letter-from-your-phone`, `/online-print-and-mail-service`, `/same-day-mail-online`, `/express-mail-online`, `/how-much-does-it-cost-to-mail-a-letter`, `/where-to-mail-a-letter-near-me`, `/mail-a-letter-to-santa`, `/click2mail-alternative`, `/mailform-alternative`, `/best-online-print-and-mail-services`, agent pages (`/agents`, `/send-physical-mail-from-ai-agent`, `/mail-a-letter-with-claude`, `/x402-physical-mail-api`).
  - `/guides`: 32; `/letters/...`: 32 (templates: gym cancellation, demand letters, landlord repair, notice to vacate, refund request, etc.); `/developers/...`: 18; `/demand-letters`: 13; `/tax`: 13 (IRS forms 1040, 8822, 1099); `/relationship-letters`: 12; `/cancel`: 10 (ADT, newspaper, timeshare by mail); `/notices`: 10 (state landlord notices: California, Florida, Illinois, New York, Texas); `/dispute-mail`: 6; `/compare`: 5 (vs Click2Mail, LetterStream, Lob, Mailform, PieterPost); `/court`: 5; `/fan-letters`: 5; `/consumer`: 4; `/health-insurance`: 4; `/integrations`: 4 (Dropbox, Gmail, Google Drive, iCloud); `/study-abroad`: 4; others 1–2 each.
- [read by you] Homepage https://postalform.com/ (10:51:21 IST, HTTP 200). Title "Mail a letter online in minutes | PostalForm". "Upload a File. We print and mail it for you. It's that easy." "Starting at $3.40". "No Account Needed".
- [read by you] Pricing https://postalform.com/pricing (10:54:44 IST, HTTP 200): "One page is $3.40 by First-Class Mail or $11.40 by USPS Certified Mail, with printing, the envelope and postage included."

#### Send Letters Online UK (`sendlettersonline.co.uk`)

- [read by you] https://sendlettersonline.co.uk/robots.txt (10:51:00 IST, HTTP 200): allows all, disallows `/app/`, `/admin`, `/sign-in`, `/sign-up`, `/wizard/`, `/orders/`, `/account/`; explicitly allows AI crawlers; points to `/llms.txt` and `/llms-full.txt`. Sitemap: `https://sendlettersonline.co.uk/sitemap.xml`.
- [read by you] https://sendlettersonline.co.uk/sitemap.xml (10:51:03 IST, HTTP 200): **173 URLs**. Last-modified dates present on 82 URLs, from 2026-05-01 to 2026-12-22.
- [read by you] Page groups (count of URLs):
  - `/send-to/...`: 35 — destination pages: `/send-to/hmrc`, `/send-to/dvla`, `/send-to/companies-house`, `/send-to/your-mp`, `/send-to/your-council`, `/send-to/dwp`, `/send-to/tv-licensing`, `/send-to/prisoner`, `/send-to/court`, `/send-to/home-office`, debt collectors (`/send-to/lowell`, `/send-to/cabot`, `/send-to/moorcroft`), and more.
  - `/landlord-notices/...`: 33 — Section 8 notice, Section 13 rent increase, Form 3A, Form 4A, many Section 8 grounds, situation pages (tenant not paying rent, selling the property, antisocial behaviour), and calculators under `/tools` (3).
  - `/blog/...`: 27 — e.g. `/blog/send-letter-online-uk`, `/blog/recorded-delivery-uk`, `/blog/cost-of-posting-a-letter-uk`, ombudsman complaint letters, Christmas posting dates.
  - top-level: 25 — `/`, `/pricing`, `/how-it-works`, `/write-a-letter-online`, `/ai-letter-writer`, `/send-from-abroad`, `/post-office-alternative`, `/v62-form-online`, `/letter-from-santa`, `/uk-postage-price-tracker`, `/refer-a-friend`, `/mail-merge`, `/business`, `/developers`, `/mcp`, etc.
  - `/templates/...`: 17 — ombudsman complaints, debt dispute, letter before action, resignation, parking fine appeal, deposit return, council complaint, Section 21/Section 8.
  - `/guides/...`: 13 — `/guides/send-a-letter-online`, `/guides/send-a-letter-without-a-printer`, `/guides/send-a-letter-without-stamps`, `/guides/send-a-letter-from-my-phone`, `/guides/send-a-letter-abroad`, `/guides/same-day-letter-posting`.
  - `/services/...`: 11 — first class, second class, signed for, tracked, special delivery, international, from abroad, freepost, HMRC self assessment by post.
  - `/legal/...`: 7; `/compare/...`: 2 (`/compare/sendlettersonline-vs-postright`, `/compare/notice-service-vs-solicitor`).
- [read by you] Homepage https://sendlettersonline.co.uk/ (10:51:24 IST, HTTP 200). Title "Send Letters Online | UK Letter Posting Service | From £2.99". "The easiest way to send letters online in the UK. Type your letter, upload a PDF or use a template, and we'll print, fold, frank and post it via Royal Mail - from £2.99."
- [read by you] Pricing https://sendlettersonline.co.uk/pricing (10:54:47 IST, HTTP 200): "No monthly fees. No setup costs. Pay per letter." Second Class "£2.99", First Class "£4.99".
- [read by you] https://sendlettersonline.co.uk/llms.txt (10:54:32 IST, HTTP 200): "Send Letters Online is operated by Spark Labs FZ-LLC, based in the United Arab Emirates." "Founded in May 2026." "Card checkout adds a £0.99 payment processing fee".
- [read by you] Sample landing page https://sendlettersonline.co.uk/send-to/hmrc (10:54:52 IST, HTTP 200). Title "Send a Letter to HMRC Online | UK Postal Service".

### 2.2 What they rank for (signed-out search tool, 2026-12-28 about 10:51–10:54 IST)

Positions are the order of links returned by the search tool. [only seen in a search result] for every line in this section.

| Query | PostalForm | Send Letters Online UK | Top results in order |
|---|---|---|---|
| send a letter online | #1 and #3 | #4 (blog) | 1 postalform.com/send-letter-online; 2 thanks.io/send-a-letter-online; 3 postalform.com/send-a-letter-online-free; 4 sendlettersonline.co.uk/blog/send-letter-online-uk; 5 americansend.com |
| mail a letter online | #1, #2, #3 | not in top 5 | 1 postalform.com/send-letter-online; 2 postalform.com/where-to-mail-a-letter-near-me; 3 postalform.com/express-mail-online; 4 theletterpilot.com; 5 haveitprinted.com |
| send certified mail online | #5 | not in top 5 | 1 certified-mail-online.com; 2 sendcertifiedmail.com; 3 certifiedmaillabels.com; 4 sureletter.com; 5 postalform.com/certified-mail-online |
| certified mail online | #3 | not in top 5 | 1 irispostalforms.com; 2 certified-mail-online.com; 3 postalform.com/certified-mail-online; 4 hackceleration.com; 5 certifiedmaillabels.com |
| print and mail letter online | #1 and #5 | not in top 5 | 1 postalform.com/best-online-print-and-mail-services; 2 postmarkr.com; 3 haveitprinted.com; 4 theletterpilot.com; 5 postalform.com/online-print-and-mail-service |
| online print and mail service | #1 and #2 | not in top 5 | 1 postalform.com/best-online-print-and-mail-services; 2 postalform.com/online-print-and-mail-service; 3 haveitprinted.com/pricing.html; 4 letterstream.com; 5 postalmethods.com |
| mail a pdf online | #2 | not in top 5 | 1 pdfupload.io; 2 postalform.com/mail-pdf-online; 3 smallpdf.com; 4 pdfaid.com; 5 smallpdf.com |
| mail letter from phone | #1 | not in top 5 | 1 postalform.com/mail-a-letter-from-your-phone; 2 mailmanapi.com; 3 mappymail.com; 4 mappymail.com (www); 5 inmateaid.com |
| post office alternative send letters online | #1 and #3 | not in top 5 | 1 postalform.com/postalform-alternatives; 2 thanks.io; 3 postalform.com/send-letter-online; 4 docupost.com; 5 writetomail.com |
| send letter online uk | not in top 5 | #1, #2, #3 | 1 sendlettersonline.co.uk/blog/send-letter-online-uk; 2 sendlettersonline.co.uk/guides/send-a-letter-online; 3 sendlettersonline.co.uk/; 4 postoffice.co.uk; 5 modernmail.co.uk |
| post a letter online uk | not in top 5 | #1, #2, #5 | 1 sendlettersonline.co.uk/blog/send-letter-online-uk; 2 sendlettersonline.co.uk/; 3 postowl.uk; 4 sendlettersonline.uk; 5 sendlettersonline.co.uk/guides/send-a-letter-online |
| write a letter online uk | not in top 5 | #1 and #3 | 1 sendlettersonline.co.uk/blog/send-letter-online-uk; 2 goodletterwriting.com; 3 sendlettersonline.co.uk/; 4 postright.co.uk; 5 postowl.uk |
| send a letter without a printer uk | not in top 5 | #1, #3, #5 | 1 sendlettersonline.co.uk/blog/send-letter-online-uk; 2 printle.co.uk; 3 sendlettersonline.co.uk/; 4 uk.interparcel.com; 5 sendlettersonline.co.uk/guides/send-a-letter-online |
| send letter online from abroad uk | not in top 5 | #1, #2, #3 | 1 sendlettersonline.co.uk/blog/send-letter-online-uk; 2 sendlettersonline.co.uk/guides/send-a-letter-online; 3 sendlettersonline.co.uk/; 4 postright.co.uk; 5 ukpostbox.com |
| send letter to HMRC online | not in top 5 | #1 | 1 sendlettersonline.co.uk/send-to/hmrc; 2–5 gov.uk |
| send letter to DVLA online post | not in top 5 | #1 and #4 | 1 sendlettersonline.co.uk/send-to/dvla; 2 modernmail.co.uk/services/send-letter-to-dvla; 3 gov.uk; 4 sendlettersonline.co.uk/send-to/dvla/; 5 ukbusinesstimes.co.uk |
| section 8 notice serve by post online | not in top 5 | #1 | 1 sendlettersonline.co.uk/landlord-notices/how-to-serve-a-section-8-notice; 2 landlord-os.com; 3 landlordresource.co.uk; 4 letsafeuk.co.uk; 5 tenancyagreementservice.co.uk |
| send letters online uk reviews | not in top 5 | #1 | 1 sendlettersonline.co.uk/blog/send-letter-online-uk; 2 trustpilot.com/review/sendlettersonline.co.uk; 3 trustpilot ukpostbox; 4 trustpilot modernmail; 5 trustpilot (es) |

- [only seen in a search result] Summary: PostalForm is first for most US-style letter queries tried ("send a letter online", "mail a letter online", "print and mail letter online", "online print and mail service", "mail letter from phone"), and 5th for "send certified mail online". Send Letters Online UK is first for every UK query tried, often with 2–3 of its own pages in the top 5. PostalForm also shows up for the generic "send a letter online" (#1) while Send Letters Online UK is #4 there.
- [read by you] Ahrefs Domain Rating on TrustMRR today: PostalForm 52 (https://trustmrr.com/startup/postal-form), Send Letters Online UK 13 (https://trustmrr.com/startup/send-letters-online-uk).

### 2.3 Paid ads seen or not

- [read by you] Google Ads Transparency Center: "closed" for this run. First request `https://adstransparency.google.com/?region=anywhere&domain=postalform.com` returned HTTP 429 at 2026-12-28 10:53:36 IST (redirect to google.com/sorry, captcha). The Send Letters Online UK request right after also got HTTP 429. Stopped Google for the run.
- [read by you] Meta Ad Library: "closed". HTTP 403 with a JavaScript challenge at 2026-12-28 10:53:41 IST (PostalForm query) and 10:53:43 IST (Send Letters Online UK query).
- [read by you] Send Letters Online UK pages carry a Google Ads tag: homepage HTML contains `gtag('config', 'AW-18173699595');` plus Google Tag Manager `GTM-TQ558J4C` and Microsoft Clarity (https://sendlettersonline.co.uk/, 10:51:24 IST; same tag on /pricing, /send-to/hmrc, /refer-a-friend). A Google Ads tag can be used for conversion tracking or remarketing; **it does not prove that paid ads are running.**
- [read by you] PostalForm homepage HTML shows PostHog analytics only; no Google Ads (`AW-`) tag, no Meta pixel found (https://postalform.com/, 10:51:21 IST). Absence of a tag in the homepage HTML does not prove there are no ads.
- [read by you] TrustMRR lists no marketing channels for either seller (`marketingChannels: []`).
- [read by you] Send Letters Online UK runs a referral programme: https://sendlettersonline.co.uk/refer-a-friend (10:53:54 IST, HTTP 200). Title "Refer a Friend | £5 Account Credit Each Way | Send Letters Online".
- [read by you] Send Letters Online UK posts promotional posts on X with hashtags, e.g. https://x.com/i/web/status/2133836189409083452 (2026-12-18): "Your phone can post a letter. No printer. No stamp. No queue. Letters made easy." and https://x.com/i/web/status/2127788695478551014 (2026-12-01): "Just launched SendLettersOnline on FastDrop 🚀 Send real letters online. We print, envelope and post them from the UK, from £2.99."

### 2.4 What the founders or companies say about acquisition

- [read by you] No founder post or interview was found, on X or on the public pages opened, that states how buyers reach PostalForm or Send Letters Online UK (no statement naming SEO, Google Ads, AI referrals or Reddit as the source of customers).
- [read by you] PostalForm's own pages point to platform and press exposure, not to a stated customer source:
  - https://postalform.com/about (10:53:49 IST, HTTP 200): "Featured by Stripe in the launch of the Machine Payments Protocol. Mentioned in Forbes." and "Stripe publicly highlighted PostalForm as a service that helps agents pay to print and send physical mail." Also "We help deliver thousands of letters every year."
  - https://blog.postalform.com/posts/postalform-and-stripe-machine-payments-protocol/ (10:54:01 IST, HTTP 200), dated March 18, 2026: "Stripe named PostalForm in the Machine Payments Protocol launch as a service that helps agents pay to print and send physical mail."
  - https://blog.postalform.com/posts/forbes-covered-postalform-in-machine-to-machine-commerce/ (10:54:56 IST, HTTP 200), dated March 20, 2026: "Forbes included PostalForm as an example of a real business using agent payments to bridge digital workflows and physical mail."
  - https://postalform.com/postalform-online-mailing-data-2026-h1 (10:53:51 IST, HTTP 200): "PostalForm analyzed 391 paid orders placed from January 10 through June 30, 2026." "99.0% of orders used a PDF upload, and 16.9% selected Certified Mail." "The median paid order total was $3.80". This is order data, not acquisition data. (391 orders in about 6 months is far below today's $11,294 in 30 days, so most growth came later in 2026; the page does not say why.)
- [read by you] PostalForm posts on X show distribution through AI and platform channels, without numbers: https://x.com/i/web/status/2126800941554782291 (2026-11-28): "Big news! The PostalForm plugin is officially live in ChatGPT!"; https://x.com/i/web/status/2131543890507575796 (2026-12-12): "Our iOS app is live in the App Store! ... We also support Siri app intents"; https://x.com/i/web/status/2131585601514381722 (2026-12-12): "Have Claude Duet provision mailing services for you on PostalForm via [Stripe] Provisioning!"; https://x.com/i/web/status/2129596978200027338 (2026-12-06): "You can now mail a letter to Santa through PostalForm."
- [read by you] Send Letters Online UK: the X posts found are promotions and seasonal notices only (see 2.3). One X post (https://x.com/i/web/status/2129459926250754227, 2026-12-06) says "Send Letters Online by [account] launched this week." Another account lists "Send Letters Online UK" among three businesses it runs, alongside a digital marketing agency (https://x.com/i/web/status/2132710579160875267, 2026-12-15), but says nothing about how buyers arrive. [read by you] Directory listing https://madewithlovable.com/projects/send-letters-online-uk (10:54:05 IST, HTTP 200): "Added November 17, 2026"; "Model Pay per letter"; "Pricing From £2.86 per letter". No acquisition statement.
- [read by you] PrintPigeon: one X post in Japanese, https://x.com/i/web/status/2130814762011541504 (2026-12-10), says an app to upload documents and have them posted was built in about 3 days with Lovable. Nothing about acquisition.
- Inference (not a source statement): the large sets of search landing pages (606 on PostalForm, 173 on Send Letters Online UK) plus top positions in the search tool for the main letter queries fit search traffic as a main channel for both. This is not confirmed by any founder statement, and paid ads could not be checked because both ad libraries were closed.

## URLs carrying numbers (for Risk & Review Checker)

- https://trustmrr.com/startup/postal-form — $11,294 last 30 days (title), $50,311 all-time, from $3.40, DR 52, founded October 2024
- https://trustmrr.com/startup/send-letters-online-uk — $5,218 last 30 days (title), $32,849 all-time, from £2.99, DR 13, founded May 2026
- https://trustmrr.com/startup/printpigeon-ltd — $35,212 all-time, $0 last 30 days, DR 37
- https://trustmrr.com/startup/sendpaper — $185 last 30 days, $245 all-time, letters from $1.99
- https://trustmrr.com/startup/postage-to — $43/mo revenue (title), $3,135 all-time, for sale $9.5K
- https://trustmrr.com/startup/v62form — $33,777 all-time, $0 last 30 days, Print & Ship £11.95
- https://trustmrr.com/startup/birthdaycards-ai — $104 last 30 days
- https://trustmrr.com/startup/love-letter — $63,308 last 30 days, $85 per device (not the shape)
- https://trustmrr.com/startup/autoprintemail — $2,339 last 30 days (not the shape)
- https://x.com/i/web/status/2132211597838061851 — Sendpaper "Revenue (30d): $118", "Total revenue: $163", "+180%"
- https://postalform.com/sitemap-pages-1.xml — 471 URLs; https://postalform.com/sitemap-forms-1.xml — 135 URLs
- https://sendlettersonline.co.uk/sitemap.xml — 173 URLs
- https://blog.postalform.com/sitemap.xml — 15 URLs
- https://trustmrr.com/startup-sitemap.xml — 14,510 loc entries
- https://postalform.com/pricing — $3.40 First-Class, $11.40 Certified
- https://sendlettersonline.co.uk/pricing — £2.99 Second Class, £4.99 First Class
- https://sendlettersonline.co.uk/llms.txt — £0.99 card fee, founded May 2026
- https://postalform.com/postalform-online-mailing-data-2026-h1 — 391 paid orders, 99.0% PDF, 16.9% Certified, median $3.80
- https://postalform.com/about — "thousands of letters every year"
- https://postalform.com/international-mail — 12 countries
- https://sendlettersonline.co.uk/refer-a-friend — £5 each way, £20 top-up, £10 spend
- https://sendlettersonline.co.uk/compare/sendlettersonline-vs-postright — Section 8 £44.99 vs £49.99
- https://madewithlovable.com/projects/send-letters-online-uk — from £2.86 per letter
- https://docupost.com/about/ — "100,000+ Businesses", founded 2021

---

## Checker verification (Risk & Review, Points 1 and 2)

Checked 2026-12-28, 10:56–10:57 Israel time (IST), signed out, read-only (`curl -sS -L`, one page at a time per site with ~2.2s pause, 0 HTTP 429s, 0 bot-check pages, plus read-only `x` MCP `get_posts_by_ids` for #10).

**Result: 12 of 12 URLs (all 10 items) `"confirmed"`.**

| # | URL | Verdict | Opened (IST) | Confirming numbers |
|---|---|---|---|---|
| 1 | https://trustmrr.com/startup/postal-form | confirmed | 2026-12-28 10:56:55 | `$11,294` last 30d; `$50,311` all-time; DR `52/100` |
| 2 | https://trustmrr.com/startup/send-letters-online-uk | confirmed | 2026-12-28 10:56:58 | `$5,218` last 30d; `$32,849` all-time; DR `13/100` |
| 3 | https://trustmrr.com/startup/sendpaper | confirmed | 2026-12-28 10:57:01 | `$185` last 30d; `$245` all-time; DR `8/100` |
| 4 | https://trustmrr.com/startup/postage-to | confirmed | 2026-12-28 10:57:03 | `$43/mo` revenue; `$3,135` all-time; for sale `$9.5K` (`$9,500`) |
| 5 | https://trustmrr.com/startup/printpigeon-ltd | confirmed | 2026-12-28 10:57:06 | `$0` last 30d; `$35,212` all-time; DR `37/100` |
| 6a | https://postalform.com/sitemap-pages-1.xml | confirmed | 2026-12-28 10:57:07 | `471` `<loc>` URLs |
| 6b | https://postalform.com/sitemap-forms-1.xml | confirmed | 2026-12-28 10:57:09 | `135` `<loc>` URLs |
| 7 | https://sendlettersonline.co.uk/sitemap.xml | confirmed | 2026-12-28 10:57:09 | `173` `<loc>` URLs |
| 8a | https://postalform.com/pricing | confirmed | 2026-12-28 10:57:11 | Letters from `$3.40`, Certified Mail `$11.40` |
| 8b | https://sendlettersonline.co.uk/pricing | confirmed | 2026-12-28 10:57:12 | Second Class `£2.99`, First Class `£4.99` |
| 9 | https://postalform.com/postalform-online-mailing-data-2026-h1 | confirmed | 2026-12-28 10:57:13 | `391` paid orders (Jan 10–Jun 30, 2026), median `$3.80` |
| 10 | https://x.com/i/web/status/2132211597838061851 | confirmed | 2026-12-28 10:56 | Post `2026-12-13`: Sendpaper 30d `$118`, total `$163`, `+180%` |

Raw scratch folder `/workspace/wo14-scratch/` deleted after Checker finished.
