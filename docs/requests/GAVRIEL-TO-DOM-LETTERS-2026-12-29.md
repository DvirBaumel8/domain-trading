Listener (`gavriel-orders` / `ci-passed` on `main`) delivered DOM commits `5e662c8f` and `4a862207` (2026-12-28 IST). **All 5 points complete and checked** (Points 1–2 by Gavriel + Risk & Review; Points 3–5 by Growth Researcher + Risk & Review Checker).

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

---

# Work Order 14, Points 3, 4 and 5: sites that print and post a letter for you

Prepared 2026-12-28, about 10:47–11:02 Israel time (IST), for DOM work order 14 (DOM commit `5e662c8f`).
Shape: a consumer/small-business website where a person uploads or writes a letter, pays per letter, and it is printed and posted.
Tags: **[read by you]** = I opened that exact URL with plain `curl -sSL` and read the text. **[only seen in a search result]** = seen only in a search-tool snippet, not opened.
No reviewer names or usernames are written here. No sign-up, login, purchase, Reddit or Facebook.

## Top-line verdict

- **Point 3 (complaints):** Trustpilot was **"closed"** to plain curl (HTTP 403, "Verifying Connection") on the first request, so Trustpilot review text is only available from search snippets. On review pages I could open, I verified **9 complaints** in the 4 buckets: lost/undelivered **3**, refunds/billing **1**, wrong address **0**, support response time **5**. Sources opened: Trustindex (LetterStream), SmartCustomer/Sitejabber (Mailform, LetterStream), Apple App Store reviews (Penmate, Click2Mail Mail-It Now, BriefKlick, Briefomat, PerPost). Search snippets add more complaints (PC2Paper, Mailform, Click2Mail, Send Letters Online UK, Stannp), listed separately and not counted as verified.
- **Point 4 (8 countries):** The national post sells online print-and-post letters to consumers in **France** (La Poste e-lettre rouge from 1,60 €), **Spain** (Correos Carta Digital, "Desde 0,36 €") and **Italy** (Poste Italiane Lettera Online from 1,37 €, but the page also says the activation pages are "al momento" unavailable). **Germany:** Deutsche Post's consumer epost.de was discontinued (secondary source); today's E-POST pages are for business customers. **Israel:** Israel Post has a "מכתב דיגיטלי" (digital letter) service per search snippets; the page itself is a JavaScript shell that curl cannot read. **Canada, Australia, Ireland:** no national-post consumer print-and-post found; private services exist (Canada 4, Australia 2, Ireland 1 local + foreign senders).
- **Point 5 (dead/closed):** **1 verified dead** print-and-post service (Snailmailr, stated "not online anymore" by its maker in 2013; domain gives no response today), **1 discontinued consumer service** (Deutsche Post epost.de, 2022, secondary source), **2 domains for sale** (briefomat.com, briefomat.de; the Briefomat service itself is live on briefomat.app), **1 parked/for-sale domain of unverified past use** (mailr.com), and **3 domains that do not respond** (sendletter.ie, letters2go.com, docmail.co.uk / cfh.com) whose status is **unconfirmed**.

---

## Point 3 — Complaints

### Review pages checked

| Site | Review page | Opened? | Overall rating / count shown | Checked (IST) |
|---|---|---|---|---|
| Mailform | https://www.trustpilot.com/review/www.mailform.io | **"closed"** (HTTP 403, "Verifying Connection") [read by you] | search snippet shows 23 reviews, 2.3 [only seen in a search result]; another snippet shows 22 reviews, 1.6 [only seen in a search result] | 2026-12-28 10:47:36 |
| Mailform | https://www.smartcustomer.com/reviews/mailform.io (redirect from sitejabber.com) | opened, HTTP 200 [read by you] | 1 review, 2.0 [read by you] | 2026-12-28 10:47:48 and 10:58:24 |
| LetterStream | https://www.trustpilot.com/review/letterstream.com | **"closed"** (HTTP 403) [read by you] | search snippets show 45 reviews, 4.6 and 58 reviews, 4.7 [only seen in a search result] | 2026-12-28 10:47:39 |
| LetterStream | https://www.trustindex.io/reviews/www.letterstream.com | opened, HTTP 200 [read by you] | 4.8/5 from 370 reviews, "collected from Google and Trustindex" [read by you] | 2026-12-28 10:58:24 |
| LetterStream | https://www.smartcustomer.com/reviews/letterstream.com | opened, HTTP 200 [read by you] | 2 reviews, 3.8; both positive (2014, 2019) [read by you] | 2026-12-28 10:58:36 |
| Click2Mail | https://www.trustpilot.com/review/click2mail.com | **"closed"** (HTTP 403) [read by you] | — | 2026-12-28 10:47:42 |
| Click2Mail | https://www.smartcustomer.com/reviews/click2mail.com | opened, HTTP 200 [read by you] | "Be the First to Review" (0 reviews) [read by you] | 2026-12-28 10:49:17 |
| Click2Mail (app "Mail-It Now from Click2Mail") | https://apps.apple.com/us/app/mail-it-now-from-click2mail/id1428247645?see-all=reviews | opened, HTTP 200 [read by you] | 3.3 out of 5, 10 Ratings [read by you] | 2026-12-28 10:58:33 |
| Click2Mail | https://www.bbb.org/search?find_country=USA&find_text=click2mail | **"closed"** (HTTP 403, "Just a moment...") [read by you] | — | 2026-12-28 10:47:49 |
| Click2Mail | https://www.trustradius.com/products/click2mail/reviews | **"closed"** (HTTP 403, "Just a moment...") [read by you] | — | 2026-12-28 10:49:41 |
| Click2Mail | https://www.softwareadvice.com/advertising-agency/click2mail-profile/reviews/ | **"closed"** (HTTP 403, "Security Check") [read by you] | — | 2026-12-28 10:49:41 |
| LetterStream | https://www.g2.com/products/letterstream-letterstream/reviews | **"closed"** (HTTP 403) [read by you] | — | 2026-12-28 10:49:41 |
| LetterStream | https://www.capterra.com/p/235742/LetterStream/ | **"closed"** (HTTP 403, "Security Check") [read by you] | — | 2026-12-28 10:49:41 |
| PC2Paper | https://www.smartcustomer.com/reviews/pc2paper.co.uk | opened, HTTP 200 [read by you] | "Be the First to Review" (0 reviews) [read by you] | 2026-12-28 10:49:21 |
| Docmail | https://www.smartcustomer.com/reviews/docmail.co.uk | HTTP 404 [read by you] | — | 2026-12-28 10:49:25 |
| Docmail | https://practiceindex.co.uk/gp/cfh-docmail-ltd | opened, HTTP 200 [read by you] | reviews seen were positive about support; no bucket complaint found | 2026-12-28 10:55:06 |
| Docmail (CFH) | https://www.trustpilot.com/review/docmail.co.uk | not opened (Trustpilot closed) | search snippet: 33 reviews, 2.5 [only seen in a search result] | — |
| Send Letters Online UK | https://www.smartcustomer.com/reviews/sendlettersonline.co.uk | HTTP 404 [read by you] | — | 2026-12-28 10:49:29 |
| Send Letters Online UK | https://www.trustindex.io/reviews/sendlettersonline.co.uk | opened, HTTP 200 [read by you] | "Not rated yet" [read by you] | 2026-12-28 10:55:31 |
| Send Letters Online UK | Trustpilot | not opened (Trustpilot closed) | search snippets: 4 reviews, 3.4 [only seen in a search result] | — |
| PostalForm | https://www.smartcustomer.com/reviews/postalform.com | HTTP 404 [read by you] | — | 2026-12-28 10:49:32 |
| PostalForm | Trustpilot | not opened (Trustpilot closed) | search snippet: 5 reviews, 3.8 [only seen in a search result] | — |
| PostalForm | https://postalform.com/testimonials | opened, HTTP 200 [read by you] | company testimonials page, not independent complaints | 2026-12-28 10:49:41 |
| Stannp | https://www.smartcustomer.com/reviews/stannp.com | opened, HTTP 200 [read by you] | "Be the First to Review" (0 reviews) [read by you] | 2026-12-28 10:49:36 |
| Stannp | Trustpilot | not opened (Trustpilot closed) | search snippet: 48 reviews [only seen in a search result] | — |
| Penmate (prints and mails letters to prisoners) | https://apps.apple.com/us/app/penmate-send-mail-to-jail/id955317881?see-all=reviews | opened, HTTP 200 [read by you] | 4.6 out of 5, 1.2K Ratings [read by you] | 2026-12-28 10:58:29 |
| BriefKlick (Germany) | https://apps.apple.com/de/app/briefklick-briefe-einschreiben/id1632830980?see-all=reviews | opened, HTTP 200 [read by you] | 2 Bewertungen; one 2-star review ("Mangelhaft", 2023-01-01) with no bucket complaint [read by you] | 2026-12-28 10:50:27 |
| Briefomat (Germany) | https://apps.apple.com/de/app/briefomat-briefe-post/id1571956443?see-all=reviews | opened, HTTP 200 [read by you] | 782 Bewertungen; the 10 reviews shown had no 1–3 star bucket complaint [read by you] | 2026-12-28 10:54:51 |
| PerPost (Germany) | https://apps.apple.com/de/app/perpost-smart-letters/id6747445910?see-all=reviews | opened, HTTP 200 [read by you] | 56 Bewertungen; no 1–3 star bucket complaint in the reviews shown [read by you] | 2026-12-28 10:54:55 |
| Briefomat / PerPost (Google Play) | https://play.google.com/store/apps/details?id=app.briefomat.de&hl=de&gl=de ; https://play.google.com/store/apps/details?id=com.perpost.app&hl=de&gl=de | opened, HTTP 200 [read by you] | Briefomat 4,6, 383 Rezensionen; PerPost 98 Rezensionen; the 3 reviews shown on each page were positive [read by you] | 2026-12-28 10:51:24 / 10:51:30 |

Note: Apple and Google Play pages show only a sample of reviews (about 3–10) in the HTML; the full review lists were not reachable with plain curl.

### Verified complaints (opened and read), by bucket

**1. Lost / undelivered letters (3)**

| # | Site | Date | Stars | URL | Verbatim quote |
|---|---|---|---|---|---|
| 1 | LetterStream | 2026-06-13 | 1 | https://www.trustindex.io/reviews/www.letterstream.com | "I purchased USPS first class mail two weeks ago. The letter is STILL in transit, hasn't been delivered, hasn't even attempted to be delivered." [read by you] |
| 2 | LetterStream | 2026-06-10 | 4 | https://www.trustindex.io/reviews/www.letterstream.com | "A few items seem to get lost every now and then, but that is likely within the usps system." [read by you] |
| 3 | Penmate | 2024-05-30 | 1 | https://apps.apple.com/us/app/penmate-send-mail-to-jail/id955317881?see-all=reviews | "It makes no sense that I sent a letter one week ago and my letter still hasn’t even been sent." (delay / not sent) [read by you] |

Related, not counted in the bucket: Penmate, 2025-03-02, 1 star, same URL: "the letter i sent was “returned to sender” by the correctional facility due to their mail restrictions." [read by you]

**2. Refunds / billing (1)**

| # | Site | Date | Stars | URL | Verbatim quote |
|---|---|---|---|---|---|
| 1 | LetterStream | 2026-11-13 | 1 | https://www.trustindex.io/reviews/www.letterstream.com | "A prepaid service, but after you put money into the account, they say "sorry, we are not talking new customera for the API service, just send the letters manually "." (prepaid funds, not a refund request) [read by you] |

**3. Wrong address (0)**

- No verified complaint about a wrong address was found on the pages opened. [read by you]

**4. Support response time (5)**

| # | Site | Date | Stars | URL | Verbatim quote |
|---|---|---|---|---|---|
| 1 | LetterStream | 2026-11-07 | 1 | https://www.trustindex.io/reviews/www.letterstream.com | "Specifically told the support team via email my problem numerous times. They didn't even read them and I had to keep repeating the same thing." [read by you] |
| 2 | LetterStream | 2026-05-24 | 1 | https://www.trustindex.io/reviews/www.letterstream.com | "I emailed them over 16 times to correct a certified letter to a government entity and they only sent 4 pages (including then cover)." … "STILL NOTHING HAS BEEN DONE." [read by you] |
| 3 | Mailform | 2025-10-03 | 1 | https://www.smartcustomer.com/reviews/mailform.io | "After a day and a half I didn't hear back." (also: "They made it sound so friendly … There was just a recording say I could leave a message.") [read by you] |
| 4 | Penmate | 2023-11-13 | 3 | https://apps.apple.com/us/app/penmate-send-mail-to-jail/id955317881?see-all=reviews | "I’ve contacted customer service about it 3 times now and have heard absolutely nothing." [read by you] |
| 5 | EasyLetter (German letter-writing app; **not confirmed** as a print-and-post service) | 2021-07-18 | 3 | https://apps.apple.com/de/app/easyletter-write-a-letter/id1495179755?see-all=reviews | "Auch ich habe den Entwickler eine E-Mail mit Verbesserungsvorschlägen und Fragen zugesandt und bis heute keine Antwort erhalten." [read by you] |

If EasyLetter is excluded as not confirmed print-and-post, support complaints = 4.

Other low-star reviews read, not in the 4 buckets: Click2Mail Mail-It Now, 1 star, 2025-02-26, "internal error"; 1 star, 2024-06-01, "I kept trying to add a recipient and it kept telling me not allowed"; 1 star, 2025-10-02, app bugs — https://apps.apple.com/us/app/mail-it-now-from-click2mail/id1428247645?see-all=reviews [read by you].

### Complaints only seen in search results (Trustpilot closed; not verified, not counted)

| Site | Bucket | Date | Stars | URL | Snippet text |
|---|---|---|---|---|---|
| PC2Paper | lost/undelivered | August 4, 2020 | not shown in snippet | https://www.trustpilot.com/review/pc2paper.co.uk | "Letters never get sent. Scam" [only seen in a search result] |
| PC2Paper | lost/undelivered | 10 July 2019 | 1 | https://uk.trustpilot.com/review/pc2paper.co.uk?page=2 | "I'm not convinced they actually mail your letters! I sent a registered mail letter which didn't arrive." [only seen in a search result] |
| PC2Paper | refunds/billing | 6/8/2023 | not shown | https://ie.trustpilot.com/reviews/648216894f4bd02f22e4a6ae | "Painstaking website and hidden fees" [only seen in a search result] |
| Mailform | lost/undelivered (delay) | July 30, 2026 (date from an aggregator snippet) | not shown | https://uk.trustpilot.com/review/www.mailform.io | "Please do not use Mailform. The letter I sent was not extremely urgent but my intention was for it to be delivered within 8-10 business days." [only seen in a search result] |
| Mailform | lost/undelivered | 23 April 2025 | not shown | https://ie.trustpilot.com/reviews/6808eeb278e12044617eb61f | "The SINGLE piece of paper that we reasonably expected Mailform to process in a timely manner HAS STILL NOT ARRIVED AT ITS DESTINATION" [only seen in a search result] |
| Click2Mail | support response time | 4/8/2026 | not shown | https://www.trustpilot.com/review/click2mail.com | "customer service was of little help" (after a ten day delay on certified mail) [only seen in a search result] |
| Click2Mail | support response time | 9/11/2024 | not shown | https://ca.trustpilot.com/reviews/66e1bdf61e54658873effb53 | "They ignore my e-mails" / "My e-mails were never replied to" [only seen in a search result] |
| Click2Mail | refunds/billing | 10/2/2026 | not shown | https://es.trustpilot.com/reviews/6abfd7e37fa34e91ed8915ee | "Be very careful using Click2mail (frozen credit cards, data breach, late notification)" [only seen in a search result] |
| Send Letters Online UK | lost/undelivered (delay) | not shown | not shown | https://www.trustpilot.com/review/sendlettersonline.co.uk | "I am extremely disappointed with this service. I chose it to send an important letter to Companies House … The expected delivery date was Wednesday, 8 July" [only seen in a search result] |
| Stannp | lost/undelivered (delay) | 10/24/2023 | not shown | https://ca.trustpilot.com/reviews/6537a459cb1f5fb1ce06f040 | "Fast forward 2 MONTHS later, recipients are only just getting the letter now" [only seen in a search result] |

### Summary table — verified complaints per bucket (pages opened)

| Bucket | LetterStream | Mailform | Penmate | EasyLetter* | Total |
|---|---|---|---|---|---|
| Lost / undelivered | 2 | 0 | 1 | 0 | **3** |
| Refunds / billing | 1 | 0 | 0 | 0 | **1** |
| Wrong address | 0 | 0 | 0 | 0 | **0** |
| Support response time | 2 | 1 | 1 | 1* | **5** (4 without EasyLetter) |

\* EasyLetter is a letter-writing app, not confirmed print-and-post.

Pattern: the most common verified complaint is slow or missing support replies (5), then letters not delivered or delayed (3). No wrong-address complaint was found.

---

## Point 4 — Countries without a good one (8 countries)

"Standard letter" = 1-page black-and-white domestic standard mail unless noted. Prices copied from the opened page.

### 1. Germany

- [read by you] briefsenden.com — https://www.briefsenden.com/en (pricing on same page). "Germany from €0.91*"; FAQ: "A standard letter in black and white with 1 sheet to a recipient in Germany costs 91 coins … you pay between €0.91 and €1.64 excluding VAT for a letter with 1 sheet, including printing, envelope and postage." "Can private individuals send letters online too? Yes."
- [read by you] briefonlineverschicken.de — https://briefonlineverschicken.de/de . "ab 2,36 € inkl. MwSt."; "Wir drucken und versenden Ihren Brief; Deutsche Post übernimmt die Zustellung in Deutschland."
- [read by you] easyNova digiBrief — https://www.easynova.de/en/send-letters-online-germany/ . "Standard letter up to 20 g (incl. 1 sheet) €0.65", "Net prices plus VAT." Aimed at businesses ("Business mail such as invoices…").
- [read by you] Briefomat — https://www.briefomat.app/ opened (HTTP 200) but no price in the HTML. Google Play listing https://play.google.com/store/apps/details?id=app.briefomat.de&hl=de&gl=de says letters are "ausgedruckt, frankiert und durch die Deutsche Post DHL verschickt"; no price shown. [read by you]
- **National post:** [read by you] https://www.deutschepost.de/de/e/epost.html redirects to https://www.deutschepost.de/de/e/epost/geschaeftskunden/produkte.html, "E-POST Hybridbrief-Lösungen für Unternehmen" (business). [read by you] https://www.deutschepost.de/de/e/ecommerce/produkte/briefversand.html : "E-POST Mailer" for "Geschäftskunden", "Tarif 250+: 14,95 € Monatspauschale, Standardbrief ab 0,73 Euro zzgl. USt." [read by you] https://www.epost.de/ redirects to the same business E-POST page. [read by you] Secondary source https://www.paketda.de/news-epostbrief-2020.html : "Im Jahr 2022 wurde der Service epost.de überraschend eingestellt. Nur noch Großkunden können ihre Briefe per E-Post ausdrucken und verschicken lassen." and "Für Privatkunden empfiehlt die Deutsche Post eine Registrierung bei ihren Kooperationspartnern Web.de oder GMX. Dort können Privatkunden pro Monat 3 Briefe kostenlos verschicken."
- **Answer:** Deutsche Post does **not** sell consumer print-and-post directly today on the pages opened; it sells hybrid mail to business customers. Private users are pointed to partners (Web.de/GMX, 3 free letters a month, per the secondary source). Several private consumer services exist.

### 2. France

- [read by you] envoyerunelettre.fr — https://envoyerunelettre.fr/fr/pricing . "Une page en noir et blanc, destination France 3,27 €" (TVA comprise).
- [read by you] Pli (poste-en-ligne.com) — https://poste-en-ligne.com/ . Lettre verte "À partir de 5,04 €" crossed to "2,52 €" "Avec offre Éco — tarif réduit de 50 %"; "Abonnement Éco : 14 jours d'essai, puis 39,90 € TTC/mois". "Service indépendant · non affilié à La Poste".
- [read by you] Service Postal — https://www.servicepostal.com/ . Prints, envelopes and franks letters ("imprimée, mise sous enveloppe, affranchie"); no price on the home page. Business-oriented.
- [read by you] Maileva (La Poste group) — https://www.maileva.com/nos-solutions/recommande-en-ligne/ . "À partir de 1,001 € HT par pli … hors affranchissement"; business platform.
- **National post:** [read by you] https://www.laposte.fr/envoi-courrier-en-ligne/tarifs : "e-lettre rouge … A partir de 1,60 €"; table "Envoi simple (affranchissement + impression N&B)", "de 1 à 3 feuilles soit de 1 à 6 pages 1,60 €". Lettre recommandée distribuée par le facteur "A partir de 7,35 €" (1 à 3 feuilles: affranchissement 6,11 € + impression N&B 1,24 €).
- **Answer:** **Yes.** La Poste sells online letters that it prints and delivers, for individuals, from 1,60 €.

### 3. Spain

- [read by you] enviarcartasonline.es — https://enviarcartasonline.es/es . "desde 2,36 € IVA incluido"; "Imprimimos y enviamos su carta; Hispapost se encarga de la entrega final en España."
- [read by you] enviar-burofax.com — https://enviar-burofax.com/ . "Carta ordinaria … 1,89 €" with subscription ("Luego 39,00 € al mes") "O envío único a 3,90 €"; "cartas desde 1,89 €" in title.
- [read by you] Mi-Carta24 — https://mi-carta24.com/ and https://mi-carta24.com/offer . "Prueba de 48h* desde 0,9€ para un correo ordinario" with subscription "39,00€" a month; the single-send price without subscription was not clearly readable. "Mi-Carta24 no es en ningún caso un socio de Correos".
- **National post:** [read by you] https://www.correos.es/es/es/particulares/enviar/envios-nacionales/burofax-cartas/carta/carta-digital : "Carta digital para particulares", "Desde 0,36 €"; "Escribe el contenido de tu carta o sube directamente un documento PDF"; "La Carta Digital se imprime y se ensobra para que esté lista para su distribución la mañana siguiente".
- **Answer:** **Yes.** Correos sells Carta Digital to individuals ("particulares").

### 4. Italy

- [read by you] inviarelettere.it — https://inviarelettere.it/it/pricing . "Una pagina in bianco e nero, destinazione Italia 3,69 €" (IVA inclusa); "l'ultimo tratto verso Italia passa dalla nostra rete internazionale."
- [read by you] raccomandata-online.com — https://raccomandata-online.com/ . "Posta ordinaria … 2,90 €" with subscription "Poi 39,00 € al mese", "Oppure invio singolo a 5,90 €"; "noi la stampiamo, la imbustiamo".
- [read by you] Mittivo — https://mittivo.it/servizi-postali/posta-4-ordinaria/ . "Il prezzo parte da 1,98 € + IVA, stampa e busta comprese."
- **National post:** [read by you] https://www.poste.it/spedisci-posta-online : "Lettera Online … Il prezzo parte da 1,37 € (per l'Italia)"; "Raccomandata Online … Il prezzo parte da 4,52 €". Same page also says: "Le pagine per l'attivazione dei servizi di Raccomandata, Lettera e Telegramma online non sono al momento disponibili." and "i servizi universali di posta prioritaria … e dunque per Postaonline i servizi Posta1online e Postapriority Internazionale online - non sono più disponibili dal 1° maggio 2026". [read by you] https://www.poste.it/lettera/posta-ordinaria : "Spedisci anche online a partire da 1,37 €".
- **Answer:** **Yes, listed** — Poste Italiane offers Lettera Online from 1,37 €, but on 2026-12-28 the same page says the activation pages are "al momento" not available. Checker should confirm whether ordering works.

### 5. Canada

- [read by you] Capycom — https://capycom.ca/ . "from $3.36" "Price before tax, stamp and envelope included."
- [read by you] sendletter.app — https://sendletter.app/ . "From $3.49 (Postage & Tax Incl.)"; breakdown shown: mailing fee $2.00, envelope $0.10, 1 page B&W $0.15, postage $1.24.
- [read by you] LetterHome — https://letterhome.ca/ . Canada "1 to 2 weeks after mailing" "$6.00"; "Each price covers 2 black & white pages".
- [read by you] PostPal — https://postpal.ca/ . "domestic letters cost $6 CAD".
- **National post:** [read by you] https://www.canadapost-postescanada.ca/cpc/en/personal/sending/letters-mail.page redirects to https://www.canadapost-postescanada.ca/cpc/en/personal/send-within-canada.page . The page covers Lettermail, Registered Mail and postage; no consumer service where Canada Post prints and posts your uploaded letter was shown.
- **Answer:** **No** consumer print-and-post by Canada Post found on the page opened. Four private services exist, from $3.36.

### 6. Australia

- [read by you] Unopost — https://unopost.com.au/ . "Regular post is $12 for a letter of up to 10 pages"; "Prices include GST, printing, the envelope, postage and tracking."
- [read by you] PostMyDoc — https://postmydoc.au/pricing/ . "Within Australia … Standard Post No tracking" black and white "$8.95"; "First 10 pages included".
- **National post:** [read by you] https://auspost.com.au/personal/sending/letters/sending-in-australia . "The cost to send a regular letter, greeting card or postcard within Australia is $1.85 (including GST)." Mentions "Online postage labels" (labels you print yourself). No consumer print-and-post service by Australia Post shown.
- **Answer:** **No** consumer print-and-post by Australia Post found. Two private services exist ($8.95 and $12).

### 7. Ireland

- [read by you] Stillorgan Post Office via postage.ie — https://www.postage.ie/post-a-letter . "Print and post a letter €5 in Ireland"; "Ireland, standard post: €5 for up to 3 pages, then €1.00 a page." Notice: "Print and post is paused over Christmas and back on Tuesday 5 January."
- [read by you] SendLetter (Netherlands-based) — https://sendletter.eu/en/pricing . Ireland row: standard post "€4.48", "the final leg to Ireland runs through our international network" (sent from abroad, not domestic Irish mail).
- [read by you] greetings.ie — https://www.greetings.ie/ . Greeting cards, "every card just €3.99", not letters.
- [read by you] expost.ie — https://expost.ie/ and https://expost.ie/outposting both redirect to a login page https://dashboard.expost.ie/ : treated as **"closed"** (login redirect). Search snippet says expost prints and posts emailed PDFs [only seen in a search result].
- **National post:** https://www.anpost.com/Post-Parcels and https://www.anpost.com/Post-Parcels/Sending/Digital-Stamp both redirected to a Radware captcha page: **"closed"** [read by you]. Search snippet for the Digital Stamp page: "Buy a digital stamp in the An Post App. Write it on your mail item. Drop your mail in any postbox" — a stamp, not printing and posting [only seen in a search result]. Search snippet for An Post PrintPost: business document production [only seen in a search result].
- **Answer:** An Post consumer print-and-post: **not verified** (site closed to curl); snippets show digital stamps only. Only **1** local consumer print-and-post service verified (Stillorgan Post Office, €5), so Ireland has the fewest verified local options.

### 8. Israel

- [read by you] Postman — https://www.postman.co.il/ . Hybrid mail: "המכתבים יגיעו באמצעות דואר ישראל" (letters arrive via Israel Post); aimed at offices. Price list https://www.postman.co.il/pricelist.php opened but shows no prices in the HTML. [read by you]
- [read by you] Odcanit (עודכנית) hybrid mail — https://www.od.co.il/od-hybrid-post-pricelist/ (January 2026). Print cost "דף שחור לבן … 0.29" and Israel Post regular mail up to 50 g "4.11" (shekels, plus VAT). Business software add-on, not a consumer pay-per-letter site.
- [read by you] SendLetter — https://sendletter.eu/en/pricing . Israel row: standard post "€3.69", international leg (sent from abroad).
- **National post:** https://israelpost.co.il/…/רשום-ברשת-תעריפים/ redirected to https://doar.israelpost.co.il/content/about-online-letter/ , HTTP 200, but the HTML is a JavaScript shell with no service text. [read by you] Search snippet of the "מכתב דיגיטלי - אודות השירות" page: "הדפסה ומשלוח מכתב הישר מהמחשב האישי דרך דואר ישראל, בלי לצאת מהבית." [only seen in a search result]. Search snippet of the terms page: the service lets customers send registered ("דואר רשום") letters without going to the branch; price = registered-letter tariff for 50–200 g plus a handling fee [only seen in a search result]. No numeric price seen.
- **Answer:** Israel Post **appears to** sell a digital letter service that prints and posts (search snippets only; page not readable by curl). No consumer pay-per-letter private site with a public price was verified; the private options found are business hybrid-mail services.

### Point 4 summary table

| Country | Local/serving print-and-post sites (standard letter price) | National post sells consumer print-and-post? |
|---|---|---|
| Germany | briefsenden.com from €0.91 excl. VAT [read by you]; briefonlineverschicken.de from 2,36 € incl. VAT [read by you]; easyNova from €0.65 net (business) [read by you] | No direct consumer service on pages opened; consumer epost.de discontinued 2022 per secondary source [read by you]; business E-POST only |
| France | envoyerunelettre.fr 3,27 € [read by you]; Pli 5,04 € (2,52 € with subscription) [read by you]; Service Postal, price not shown [read by you] | **Yes** — La Poste e-lettre rouge from 1,60 € [read by you] |
| Spain | enviarcartasonline.es from 2,36 € [read by you]; enviar-burofax.com 3,90 € single / 1,89 € with subscription [read by you]; Mi-Carta24 trial from 0,9 € [read by you] | **Yes** — Correos Carta Digital "Desde 0,36 €" [read by you] |
| Italy | inviarelettere.it 3,69 € [read by you]; raccomandata-online.com 5,90 € single [read by you]; Mittivo from 1,98 € + IVA [read by you] | **Yes, listed** — Lettera Online from 1,37 €, but activation pages "al momento" unavailable [read by you] |
| Canada | Capycom from $3.36 [read by you]; sendletter.app from $3.49 [read by you]; LetterHome $6.00 [read by you]; PostPal $6 CAD [read by you] | **No** found on Canada Post page [read by you] |
| Australia | PostMyDoc $8.95 [read by you]; Unopost $12 [read by you] | **No** found; Australia Post sells postage/labels [read by you] |
| Ireland | Stillorgan Post Office via postage.ie €5 [read by you]; SendLetter €4.48 (from abroad) [read by you]; expost.ie closed (login) | **Not verified** — An Post "closed" (captcha); snippets show digital stamps only |
| Israel | Postman, no public price [read by you]; Odcanit hybrid (business) [read by you]; SendLetter €3.69 (from abroad) [read by you] | **Likely yes** — "מכתב דיגיטלי" [only seen in a search result]; page is a JS shell [read by you] |

---

## Point 5 — How many tried and died

| # | URL | What happened when opened | Checked (IST) | Status |
|---|---|---|---|---|
| 1 | https://snailmailr.com/ | HTTPS: curl exit 35 "Send failure: Broken pipe"; HTTP: exit 52 "Empty reply from server". No page. [read by you] | 2026-12-28 10:59:08 (https), earlier 10:54 (http) | **Dead / no response.** Hacker News post dated June 4, 2013, https://news.ycombinator.com/item?id=5821629 : "Snailmailr.com (not online anymore) which ultimately sent about 15,000 letters" [read by you]. Wayback availability API listed a snapshot from 2025-10-13, but the snapshot URL gave empty reply [read by you]. |
| 2 | https://www.epost.de/ | HTTP 200, redirects to Deutsche Post business E-POST page "E-POST Hybridbrief-Lösungen für Unternehmen" [read by you] | 2026-12-28 10:54:01 | **Consumer service discontinued** (2022) per secondary source https://www.paketda.de/news-epostbrief-2020.html [read by you] |
| 3 | https://www.briefomat.com/ | HTTP 200, 114-byte page redirecting to /lander, which redirects to https://forsale.godaddy.com/forsale/www.briefomat.com … "parkedpages"; GoDaddy page HTTP 403 "Access Denied" [read by you] | 2026-12-28 10:59:21 / 10:59:44 | **Domain parked / for sale.** The Briefomat service is live at https://www.briefomat.app/ and in app stores [read by you]. |
| 4 | https://briefomat.de/ | HTTP 200, redirects to https://www.fruits.co/en/domain/briefomat.de : "This domain is for sale", "€1,790" excl. VAT [read by you] | 2026-12-28 10:59:49 | **Domain for sale.** Service live elsewhere (briefomat.app). |
| 5 | https://mailr.com/ | HTTP 200, 114-byte page redirecting to /lander, which redirects to https://forsale.godaddy.com/forsale/mailr.com … "parkedpages"; HTTP 403 [read by you] | 2026-12-28 10:59:13 / 10:58:24 | **Parked / for sale.** Past use as a print-and-post letter service **not verified**. |
| 6 | https://sendletter.ie/ | HTTPS exit 35 broken pipe; HTTP exit 52 empty reply [read by you] | 2026-12-28 10:59:08 | **No response — unconfirmed** whether it was ever a letter service. |
| 7 | https://letters2go.com/ | HTTPS exit 35 broken pipe; HTTP exit 52 empty reply [read by you] | 2026-12-28 10:59:08 | **No response — unconfirmed** past use. |
| 8 | https://www.docmail.co.uk/ and https://www.cfh.com/docmail/ | HTTPS exit 35 broken pipe; HTTP exit 52 empty reply [read by you] | 2026-12-28 10:56:40 / 10:56:58 | **No response — unconfirmed.** Docmail reviews still appear elsewhere (Practice Index page opened 10:55:06), so this may be a connection problem rather than a closure. |

Not counted: "Digital Post Australia" closure (https://www.sprinter.com.au/lack-of-customers-ends-digital-post-business/) was a digital mailbox service, not print-and-post [read by you]. Italy's Posta1online ended 1 May 2026, but Lettera Online is still listed [read by you].

**Count:** 1 verified dead service (Snailmailr) + 1 discontinued consumer national-post service (epost.de) + 2 for-sale domains of a live brand (briefomat.com, briefomat.de) + 1 parked domain of unverified use (mailr.com) + 3 non-responding domains of unconfirmed status.

---

## Access & closed log

All requests: plain `curl -sSL`, signed out, one page at a time per host with ~2.5 s pause. No HTTP 429 was received by this run. No other fetcher was used after a block.

Note: the scratch folder with the first access log (10:47–10:57 IST) was deleted by another process at about 10:58 IST. Rows before 10:58 come from that log as recorded during the run; pages needed for quotes were re-opened after 10:58 where listed.

| Time (IST) | URL | Result | Opened / closed |
|---|---|---|---|
| 10:47:36 | https://www.trustpilot.com/review/www.mailform.io | 403 "Verifying Connection" | "closed" |
| 10:47:39 | https://www.trustpilot.com/review/letterstream.com | 403 "Verifying Connection" | "closed" |
| 10:47:42 | https://www.trustpilot.com/review/click2mail.com | 403 "Verifying Connection" | "closed" |
| 10:47:48 | https://www.sitejabber.com/reviews/mailform.io | 200 → smartcustomer.com | opened |
| 10:47:49 | https://www.bbb.org/search?find_country=USA&find_text=click2mail | 403 "Just a moment..." | "closed" |
| 10:47:49 | https://play.google.com/store/search?q=send%20letter%20online&c=apps&hl=en | 200 | opened |
| 10:47:51–10:50:06 | https://itunes.apple.com/search?... (several searches) | 200 | opened |
| 10:48:10–10:48:34 | https://itunes.apple.com/*/rss/customerreviews/... | 200 but empty feed (no reviews) | opened, no data |
| 10:48:42 | https://apps.apple.com/us/app/mail-it-now-from-click2mail/id1428247645?see-all=reviews | 200 | opened |
| 10:49:13–10:49:36 | smartcustomer.com (sitejabber) pages for letterstream, click2mail, pc2paper, stannp | 200 | opened |
| 10:49:25–10:49:32 | smartcustomer.com docmail, sendlettersonline, postalform | 404 | not found |
| 10:49:41 | g2.com, capterra.com, trustradius.com, softwareadvice.com review pages | 403 | "closed" |
| 10:49:41 | https://postalform.com/testimonials | 200 | opened |
| 10:50:19–10:50:48 | apps.apple.com review pages (Letter, EasyLetter, BriefKlick, UK Postbox, Sent Instantly, SendOutCards, Penmate) | 200 | opened |
| 10:51:09–10:51:33 | play.google.com app pages (vunyo, letterbird, sentinstantly, briefomat, perpost, locatron) | 200 | opened |
| 10:51:44–10:51:53 | briefsenden.com, easynova.de, deutschepost.de, aide.laposte.fr, correos.es, poste.it, letterhome.ca, capycom.ca, unopost.com.au, sendletter.eu | 200 | opened |
| 10:51:46 | https://www.briefportal.de/ | curl exit 60 SSL certificate name mismatch | not opened (not a bot check) |
| 10:52:16–10:52:18 | sendletter.eu/en/pricing, briefonlineverschicken.de, envoyerunelettre.fr, enviarcartasonline.es, inviarelettere.it | 200 | opened |
| 10:52:31–10:52:48 | postpal.ca, sendletter.app, canadapost, auspost, israelpost (JS shell), laposte.fr tarifs x2, correos carta-digital, deutschepost epost mailer | 200 | opened (Israel Post: no text) |
| 10:52:36 | https://www.anpost.com/Post-Parcels | 200 → Radware Captcha Page | "closed" |
| 10:53:06–10:53:14 | postage.ie, greetings.ie, postmydoc.au/pricing, postman.co.il, paketda.de, maileva.com, enviar-burofax.com, mi-carta24.com | 200 | opened |
| 10:53:14 | https://ufficiopostale.it/ServiziPostali/Servizi-Postali-Online | 403 Cloudflare "Attention Required!" | "closed" |
| 10:53:25–10:53:54 | postage.ie/stillorgan-post-office, pixelletter.de, briefklick.de, ebrief.de, postman pricelist, pixelletter briefversand, inviarelettere pricing, envoyerunelettre pricing | 200 | opened |
| 10:54:00 | https://expost.ie/outposting | 200 → dashboard.expost.ie login | "closed" (login redirect) |
| 10:54:01 | https://www.epost.de/ | 200 → business E-POST | opened |
| 10:54:17 | https://alternativeto.net/software/send-my-letter-online/about/ | 403 "Just a moment..." | "closed" |
| 10:54:17–10:54:18 | sprinter.com.au, news.ycombinator.com, Israel Post business price PDF | 200 | opened |
| 10:54:26–10:54:29 | productreview.com.au unopost / search | 404 | not found |
| 10:55:04–10:55:06 | trustindex.io LetterStream, practiceindex.co.uk Docmail | 200 | opened |
| 10:55:06 | https://www.saasworthy.com/product/mailform-io/reviews | 403 "Just a moment..." | "closed" |
| 10:55:22–10:55:54 | trustindex.io other letter sites | 404 except sendlettersonline (200, not rated) | — |
| 10:56:16 | https://postage.to/en/ireland and /en | 404 | not found |
| 10:56:31–10:56:32 | pc2paper.co.uk, sendlettersonline.co.uk | 200 | opened |
| 10:56:40–10:56:58 | docmail.co.uk, cfh.com/docmail | broken pipe / empty reply | no response |
| 10:57:27 | https://postalform.com/certified-mail-online-alternatives | 200 | opened |
| 10:58:24 | mailr.com/lander → GoDaddy forsale | 403 | parked |
| 10:58:24 | archive.org snapshot of snailmailr | empty reply | not opened |
| 10:58:24–10:59:17 | re-opened: Trustindex LetterStream, SmartCustomer Mailform/LetterStream, Apple Penmate/Click2Mail, German/French/Spanish/Italian/Canadian/Australian pages, UK pages | 200 | opened |
| 10:59:08 | snailmailr.com, sendletter.ie, letters2go.com | broken pipe | no response |
| 10:59:13 | https://mailr.com/ | 200 (lander redirect) | parked |
| 10:59:21 | https://www.briefomat.com/ | 200 (lander redirect) | parked |
| 10:59:33–10:59:38 | raccomandata-online.com, servicepostal.com, poste-en-ligne.com, mittivo.it | 200 | opened |
| 10:59:47 | https://www.briefomat.app/ | 200 | opened |
| 10:59:49 | https://briefomat.de/ | 200 → fruits.co "for sale" | for sale |
| 11:00:16–11:00:29 | od.co.il price list and KB, postage.ie, postage.ie/post-a-letter | 200 | opened |
| 11:00:39 | https://expost.ie/ | 200 → login dashboard | "closed" |
| 11:00:41 | https://www.anpost.com/Post-Parcels/Sending/Digital-Stamp | → Radware Captcha Page | "closed" |
| 11:00:56 | https://mi-carta24.com/offer | 200 | opened |

Raw scratch (HTML/JSON, may contain reviewer names) is in `/workspace/wo14-scratch/p345/`, outside any repo, to be deleted after Checker finishes.

---

## Checker verification (Risk & Review, Points 3, 4 and 5)

Checked 2026-12-28, 11:03–11:04 Israel time (IST), signed out, read-only (`curl -sS -L`, per-host ~2.2s pause, 0 HTTP 429s, no bot-check bypass).

**Result: 26 of 27 key public URLs `"confirmed"`, 1 `"could not open"` (`poste.it`, HTTP 403 to plain `curl`).**

### Point 3 — Verified complaints (4/4 review pages confirmed; all 9/9 quotes & bucket counts confirmed: lost 3, refunds/billing 1, wrong address 0, support 5 / 4 excl. EasyLetter)
1. `https://www.trustindex.io/reviews/www.letterstream.com` — **confirmed** (`2026-12-28 11:03:41 IST`, HTTP 200): all 5 LetterStream quotes confirmed verbatim (*"STILL in transit"*, *"get lost every now and then"*, *"not talking new customera for the API service"*, *"didn't even read them"*, *"emailed them over 16 times"*).
2. `https://www.smartcustomer.com/reviews/mailform.io` — **confirmed** (`2026-12-28 11:03:41 IST`, HTTP 200): *"After a day and a half I didn't hear back"*.
3. `https://apps.apple.com/us/app/penmate-send-mail-to-jail/id955317881?see-all=reviews` — **confirmed** (`2026-12-28 11:03:42 IST`, HTTP 200): *"sent a letter one week ago"* and *"contacted customer service about it 3 times"*.
4. `https://apps.apple.com/de/app/easyletter-write-a-letter/id1495179755?see-all=reviews` — **confirmed** (`2026-12-28 11:03:45 IST`, HTTP 200): *"bis heute keine Antwort erhalten"*.

### Point 4 — 8 countries & national post (17/18 confirmed, 1/18 could not open)
5. `https://www.deutschepost.de/de/e/epost.html` (redirects to `.../epost/geschaeftskunden/produkte.html`) — **confirmed** (`11:03:46 IST`): business E-POST (*"Unternehmen"*).
6. `https://www.deutschepost.de/de/e/ecommerce/produkte/briefversand.html` — **confirmed** (`11:03:49 IST`): E-POST Mailer `14,95` € / `0,73` €.
7. `https://www.briefsenden.com/en` — **confirmed** (`11:03:49 IST`): €`0.91`–€`1.64`.
8. `https://briefonlineverschicken.de/de` — **confirmed** (`11:03:50 IST`): `2,36` €.
9. `https://www.laposte.fr/envoi-courrier-en-ligne/tarifs` — **confirmed** (`11:03:51 IST`): *"e-lettre rouge"* `1,60` €, recommandée `7,35` €.
10. `https://envoyerunelettre.fr/fr/pricing` — **confirmed** (`11:03:52 IST`): `3,27` €.
11. `https://www.correos.es/es/es/particulares/enviar/envios-nacionales/burofax-cartas/carta/carta-digital` — **confirmed** (`11:03:53 IST`): *"Carta digital"*, `0,36` €.
12. `https://enviarcartasonline.es/es` — **confirmed** (`11:03:54 IST`): `2,36` €.
13. `https://www.poste.it/spedisci-posta-online` — **could not open** (`11:03:55 IST`): plain `curl` returned HTTP 403 (1,485 bytes); not bypassed.
14. `https://inviarelettere.it/it/pricing` — **confirmed** (`11:03:55 IST`): `3,69` €.
15. `https://capycom.ca/` — **confirmed** (`11:03:57 IST`): `$3.36`.
16. `https://sendletter.app/` — **confirmed** (`11:03:57 IST`): `$3.49`.
17. `https://auspost.com.au/personal/sending/letters/sending-in-australia` — **confirmed** (`11:03:59 IST`): `$1.85`.
18. `https://postmydoc.au/pricing/` — **confirmed** (`11:04:00 IST`): `$8.95`.
19. `https://unopost.com.au/` — **confirmed** (`11:04:03 IST`): `$12`.
20. `https://www.postage.ie/post-a-letter` — **confirmed** (`11:04:05 IST`): `€5`, paused until `5 January`.
21. `https://sendletter.eu/en/pricing` — **confirmed** (`11:04:06 IST`): Ireland €`4.48`, Israel €`3.69`.
22. `https://www.od.co.il/od-hybrid-post-pricelist/` — **confirmed** (`11:04:07 IST`): `0.29` / `4.11` NIS.

### Point 5 — Dead / closed / parked checks (5/5 confirmed)
23. `https://news.ycombinator.com/item?id=5821629` — **confirmed** (`11:04:09 IST`): *"Snailmailr.com"*, *"not online anymore"*, *"15,000 letters"*.
24. `https://www.paketda.de/news-epostbrief-2020.html` — **confirmed** (`11:04:22 IST`): `2022`, `epost.de`, `eingestellt`.
25. `https://www.briefomat.app/` — **confirmed** (`11:04:24 IST`): live Briefomat service page (61 KB HTML).
26. `https://briefomat.de/` (redirects to `https://www.fruits.co/en/domain/briefomat.de`) — **confirmed** (`11:04:25 IST`): *"for sale"*, `€1,790`.
27. `https://www.briefomat.com/` — **confirmed** (`11:04:29 IST`): parked `/lander` redirect.

Raw scratch folder `/workspace/wo14-scratch/` deleted after Checker finished.
