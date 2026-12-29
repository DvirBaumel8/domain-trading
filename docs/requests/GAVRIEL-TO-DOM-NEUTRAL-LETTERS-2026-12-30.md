Verdict: Letter Heron is easy to use and well written, but today a stranger has no good reason to pick it over cheaper, older rivals.
Biggest problem: it shows no reviews, no phone and no company details, its terms say "Draft. Not in force", and the gym letter starts on the most expensive option ($22.95).
Price: too high. Our own one-page letter costs $4.95 regular and $14.95 certified; PostalForm charges $3.40 and $11.40, and Mailform $2.99 and $11.98.
Customers: mostly from Google searches like "cancel planet fitness", through pages for each company; a new site will get few of these in its first months.
Call: change, do not stop yet. Fix trust, price and the preselected option, then judge it by real outside orders within 3 months of going on sale.
Delivered by the gavriel-orders trigger (DOM work order 25, commit 57dbb16b).

# Neutral opinion on Letter Heron next to its rivals (DOM work order 25)

Written by Gavriel, 29 Dec 2026, late evening Israel time. The live site checked was commit `0dce32a4` (`/health`, read about 23:06 Israel). Parts 1 to 3 were written before `letters/README.md`, our notes about rivals, or the second opinion were opened.

## Part 1: Method

- **Mystery shop:** done tonight in a signed-out Guest browser window, on a phone-sized screen and on a desktop screen, with made-up details. On the rivals it stopped before any account, payment or real person's details. The facts are in `/workspace/research/wo25/shop-facts-2026-12-29.md` (29 Dec 2026, about 22:55 to 23:05 Israel). Screenshots stay private and are described here, not committed.
- **Sites:** Letter Heron (demo), PostalForm, CancelStamp, Postbye, Mailform, LetterStream, OnlineCertifiedMail, PieterPost, and Send Certified Mail, which was added as the strongest certified-mail rival.
- **Recheck tonight (Gavriel, signed out, plain page fetches, about 23:05 to 23:10 Israel):** the Letter Heron home page, `/prices`, `/cancel`, `/cancel/gym`, `/terms`, `/privacy`, `/contact`, `/help`, `robots.txt` and `sitemap.xml`; and the price pages of PostalForm, CancelStamp, Mailform, LetterStream, Send Certified Mail and the Postbye terms. The prices matched the shop facts. OnlineCertifiedMail's price page returned 404 to the fetch, so its price below comes only from the shop.
- **Demand figures:** `/workspace/research/work-order-19/part2-4-volumes-laws.md` (seodata.dev US monthly searches, read 29 Dec 2026, and confirmed by the checker in `checker-part2-4.md`). The Google Trends and autocomplete parts of work order 19 were taken in a signed-in browser and were downgraded, so they are not used here.
- **Facts and opinion** are kept apart: the table holds facts, and the opinion is in its own list under the table and marked "Opinion".

## Part 2: Comparison table (facts)

Prices are for one page, one letter, in US dollars, as shown on the linked page. "Regular" means USPS First-Class Mail.

| Site | What it does | Regular, 1 page | Certified, 1 page | Certified + return receipt, 1 page | Price source | Steps / minutes to the pay button | Trust factors seen |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Letter Heron** (ours, demo) | Print and mail a PDF, photos, Word file or typed words; 51 ready letters; company pages | $4.95 own file; $7.95 ready letter | $14.95 own file; $19.95 ready letter | $17.95 own file; $22.95 ready letter | [letterheron.com/prices](https://letterheron.com/prices) | 3 screens, about 2 to 3 min | Demo banner; terms and privacy say "Draft. Not in force: the service is not on sale yet"; help email only; no reviews, phone or street address; address check; refund if not mailed |
| PostalForm | Type or upload, print and mail; gym form; international and express | $3.40 | $11.40 | $14.40 | [postalform.com/pricing](https://postalform.com/pricing) | about 9 screens, about 5 min, no account | Company name shown, Stripe, address checks, testimonials (anonymized), claims of press mentions; duplicate buttons on phone |
| CancelStamp | Cancellation letters only; 32 gym guides and company pages with sourced addresses | $9.95 | $19.95 | $21.95 | [cancelstamp.com/pricing](https://cancelstamp.com/pricing) | not recorded in the shop facts | Operator named; rejects made-up addresses; full refund if not handed to USPS within 2 business days; says it has no reviews yet |
| Postbye | Writes and mails cancellation letters | First letter $23.99 including tax | Certified is an optional extra; price not shown | not shown | [postbye.com/terms](https://postbye.com/terms) | 2 screens to card fields | Shows 4.8/5 from 2,931 Trustpilot reviews; street address and phone shown; 10-business-day money-back; the first order starts a 3-day trial, then $49.99 every 4 weeks |
| Mailform | Upload and mail; gym landing page (upload your own PDF) | $2.99 | $11.98 ($2.99 + $8.99) | $15.00 ($11.98 + $3.02 electronic return receipt) | [mailform.io/pricing](https://mailform.io/pricing) | 4 screens, about 4 min, no account | Phone shown; says since 2015; testimonials and customer logos; phone view scrolls sideways |
| LetterStream | Print and mail for one-off and bulk senders | $1.27 | $8.63 | "as low as $11.54" with electronic return receipt | [letterstream.com/pricing](https://letterstream.com/pricing) | Account wall right after "Send Mail Now" | Phone shown; "300+ 5 Star Google Ratings"; BBB; HIPAA |
| OnlineCertifiedMail | Certified mail only, up to 8 sheets | not offered | not offered without return receipt | $11.49 including return receipt | shop, 29 Dec 2026 (price page 404 to tonight's fetch) | 3 screens, then an account (email and password) at step 2 | Parent company LetterStream; no refunds for user errors; phone view cut off |
| PieterPost | Write or upload, print and mail, international | $4.00 | registered mail +$13.50 on the base price | gym template page: "1-page cancellation template ($17.50)" | shop, [pieterpost.com/en](https://www.pieterpost.com/en) | 4 screens, about 3 min, no account | Dutch company; 4.7/5 from 393 reviews; first showed euros |
| Send Certified Mail | Upload a PDF, certified mail only | not public | $8.43 with electronic delivery confirmation | $11.34 with electronic return receipt | [sendcertifiedmail.com/pricing](https://sendcertifiedmail.com/pricing) | Account wall plus a captcha | "225,000+ customers since 2006"; street address and phone shown; notarized affidavit; records kept 10 years |

### Better and worse than ours (Opinion)

| Site | Better than ours (opinion) | Worse than ours (opinion) |
| --- | --- | --- |
| PostalForm | Cheaper on every option (own file: $1.55 less regular, $3.55 less certified); a real company name; testimonials; international | About 9 screens and 5 minutes, against our 3 screens and 2 to 3 minutes; duplicate buttons on phone |
| CancelStamp | More gym guides (32) and sourced company addresses; names its operator; strong refund promise | Dearer than us on every option; cancellations only; also says it has no reviews yet |
| Postbye | Many reviews shown; phone and address; few screens | First letter $23.99; a trial that turns into $49.99 every 4 weeks, on a cancellation service; "unlimited" and "up to 10 letters" do not match |
| Mailform | Cheaper; long history; logos and testimonials | No ready letters for gyms (upload your own PDF); phone view awkward |
| LetterStream | Much cheaper | Account needed before paying; aimed at bulk senders |
| OnlineCertifiedMail | Cheaper certified with return receipt | Account needed; certified only; broken phone view |
| PieterPost | Slightly cheaper regular mail; reviews; international and color | Registered mail is costly; placeholders edited by hand; showed euros first |
| Send Certified Mail | Much cheaper certified; long history and proof records | Account and captcha; certified only |

**Opinion on ours, in short:** the flow is one of the shortest and the writing is clear and honest (it tells people to try free online cancellation first, on [/cancel](https://letterheron.com/cancel)). But on price we sit in the upper middle, and on trust we are at the bottom, level with a demo.

## Part 3: Verdict

**(a) Would I pay here, or at which rival?** Opinion: not here today, because it is a demo and cannot take an order. If it were on sale as it looks now, I would pay at **PostalForm**: the same kind of no-account, pay-once letter, $3.40 regular and $11.40 certified against our $4.95 and $14.95, with a company name and testimonials. For certified mail only, Send Certified Mail ($8.43) or LetterStream ($8.63) are cheaper still, but both need an account.

**(b) The three biggest reasons a stranger would leave** (opinion, based on the facts above):
1. **Nothing shows who is behind it or that it works.** No reviews, no phone, no street address, no company name; the terms and privacy pages say "Draft. Not in force". Rivals show reviews in the thousands (Postbye), years in business (Mailform, Send Certified Mail) or a named operator (CancelStamp).
2. **The price is higher than the closest rivals.** Own file: $4.95 / $14.95 against PostalForm $3.40 / $11.40 and Mailform $2.99 / $11.98. A ready letter is $7.95 / $19.95.
3. **The gym letter starts on the most expensive choice.** [/cancel/gym](https://letterheron.com/cancel/gym) preselects Certified Mail with Return Receipt at $22.95 (checked in the page tonight: that option is marked checked). A careful buyer who notices may feel pushed and leave; CancelStamp also marks the return-receipt option as recommended, but it names its operator and refund promise beside it.

**(c) Is there a reason to choose us at all?** In one sentence: only a small one today, namely a short 3-screen flow with 51 ready letters and clear, honest guidance, but PostalForm and CancelStamp also offer gym and company letters, so nothing we do is unique enough to beat a lower price and more trust.

**(d) Are the prices right?** Opinion: no, not as set. We are dearer than PostalForm, Mailform, LetterStream and PieterPost on regular mail, and dearer than PostalForm, Mailform, LetterStream and Send Certified Mail on certified. We are cheaper than CancelStamp ($9.95 / $19.95) and Postbye ($23.99), the two cancellation-only rivals. To be chosen on price by a stranger comparing sites, the own-file prices would need to be at or below PostalForm, or the ready letters would need to be priced like own files. I do not know our cost per letter, so I cannot say what margin a lower price leaves.

**(e) How would the first 10 paying customers really find it?** Evidence first:
- Today the site cannot be found by search: [robots.txt](https://letterheron.com/robots.txt) says "Disallow: /", every page carries "noindex", and the sitemap is empty (read 29 Dec 2026, about 23:07 Israel). That fits a demo, but it means zero search visitors until it changes.
- Search demand exists for cancelling: "cancel planet fitness" 14,800 a month, "cancel la fitness" 2,400, "cancel gym membership" 880, "timeshare cancellation letter" 590 (`work-order-19/part2-4-volumes-laws.md`, rows 2, 3, 1, 5; seodata.dev, read 29 Dec 2026). Most of these people want to know how to cancel, not to pay for a letter.
- Demand for the mailing service itself is small: "mail a letter online" 260 a month (row 27); "print and mail service" 2,900 (row 28), which may include business bulk mail.
- Rivals compete for search with many pages: PostalForm has comparison pages ("alternatives", "best online mailing services") and company pages; CancelStamp has 32 gym guides. Our live [/cancel](https://letterheron.com/cancel) lists 4 company pages (LA Fitness, VASA Fitness, Equinox, CarShield).
- I found no independent Reddit thread that recommends one of these services; the Reddit results were a question with no visible answers and a builder's own post.

Opinion: the first 10 would most likely come from Google, landing on a page for one company or one letter type, after the noindex is lifted and the pages have had weeks to be indexed. A few might come from someone sharing a link. There is no evidence yet of any outside visitor, so this is a reasoned guess, not a measured path. Paid ads could bring some, but that is a money decision for Dvir and I do not recommend it before the trust and price problems are fixed.

**(f) Letters sold per month after 3 months:** estimate, **low 0, high 10**. Basis: no outside customer has been counted yet; the service is not on sale; the site is hidden from search; the closest service phrase has 260 searches a month, and a new site with no reviews will win only a small share of search visits in 3 months; the high end assumes the pages are indexed and a few company pages reach the first page of results. This is an estimate, not a forecast from data.

**(g) Go on, change or stop:** **Change.** Do not open sales as it stands. Before selling:
1. Put the terms and privacy in force, and show who runs the service (a business name and a way to reach it beyond email), within the law and without false claims.
2. Lower the own-file prices to at or near PostalForm, or explain on the price page why ours costs more.
3. Stop preselecting the $22.95 return-receipt option on the gym letter; preselect regular or certified, or nothing.
4. Let search engines in only when it is on sale and signed off.
Then judge by real outside orders. **What would change my mind:** toward "go on" if, within 3 months of going on sale, real outside people buy and come back or recommend it; toward "stop" if, after the fixes and 3 months on sale with the pages indexed, there are close to zero outside orders, or if the cost per letter leaves no margin at PostalForm's prices.

## Part 4: Second opinion

The blind second opinion came from the HighLevel Owner bot, which never worked on this product (file received 29 Dec 2026, 23:06 Israel). It used only the facts it was sent plus the live home page, signed out. I opened it only after Parts 1 to 3 were written, and I did not change them.

**Its answer, in short:** (a) No, not today; for a gym cancellation it would use PostalForm, for a plain PDF Mailform ($2.99); ours is the nicest-looking no-account option but the priciest and the only one with no proof it is real. (b) No trust signals; sticker shock from $22.95 preselected on the gym letter against PostalForm $14.40; no reason to choose us over older rivals. (c) None yet; "the easiest way to mail a ready-made letter from your phone, no account" is the closest line, but PostalForm can say nearly that for less. (d) About 30 to 60% too high for an unknown brand; suggests about $3.95 regular, $11.95 certified, $14.95 with return receipt, and certified (not return receipt) as the gym default. (e) Long-tail search through pages for each company, like CancelStamp, with sourced addresses; then Reddit answers where the rules allow; maybe exact-match ads; not cold outreach. (f) A reasoning-based guess: low 0 to 5, high 30 to 60 letters a month after 3 months. (g) Change, do not push as is: prices at PostalForm's level, trust, and one wedge (company pages with verified addresses). Toward stop: no paid orders after 6 to 8 weeks live with the changes, or no margin at PostalForm's prices. Toward go: Search Console impressions on company pages in month 1.

| Point | Mine | Second opinion | Same or different |
| --- | --- | --- | --- |
| (a) Pay here? | No; would pay at PostalForm | No; PostalForm for gym, Mailform for a plain PDF | Same answer; it splits by use, I named one rival |
| (b) Three reasons to leave | No trust; higher price; $22.95 preselected on the gym letter | No trust; $22.95 preselected; no reason to choose us | Two the same; third differs (price against uniqueness) |
| (c) Reason to choose us | A small one: short flow, 51 ready letters, honest guidance, but nothing unique | None yet | Different in degree; both say nothing unique beats a lower price |
| (d) Prices right? | No, too high against the no-account rivals | No, about 30 to 60% too high; names target prices | Same direction; it gives target prices, I did not |
| (e) First 10 customers | Google, on pages for one company or letter; site hidden from search today | Long-tail company pages; then Reddit; maybe ads | Same main path; it adds Reddit and ads |
| (f) Letters a month after 3 months | Estimate 0 to 10 | Guess 0 to 5 low, 30 to 60 high | Low ends close; high ends far apart |
| (g) Call | Change | Change, do not push as is | Same call; stop test differs (mine: 3 months on sale; its: 6 to 8 weeks) |

**Does it change my view?** No, the call stays "change". On (f), its high end of 30 to 60 would need several company pages to rank within 3 months on a new domain; I see no evidence for that, so I keep 0 to 10, but I note that a high end above 10 is possible if some pages rank early. On (c), "a small one" and "none yet" agree that there is no strong reason today.

## Part 5: What `letters/README.md` gets wrong

Read only after Parts 1 to 3 were written. Live site at this point: commit `7f4bbfc4` (`/health`, 23:08 Israel), which replaced `0dce32a4` during the evening. Line numbers are from `letters/README.md` on `main` at `992ff28f`.

1. **Line 2: "one of 90 ready letters in 10 groups".** The live home page says "All 51 ready letters", and line 37 itself says "51 everyday letters" for the first opening. If 90 counts letters held back for the demo, line 2 should say so.
2. **Line 2: the timeshare notice "(`/cancel/timeshare/<state>` ...)".** On the live site `/cancel/timeshare/florida`, `/cancel/timeshare/california` and `/cancel/timeshare` answer 404, and the home page links to no timeshare page. Line 38 says the timeshare letters "stay in the demo", but the live demo does not show them.
3. **Line 4: official forms "(`/form/<slug>`)".** `/form/irs-ss-8` and `/form/va-21-4138` answer 404 live. Line 4 says they show only with `LETTERS_OFFER=all`, so this may be intended, but a reader would expect them in the demo.
4. **Line 28: "16 so far", listing Planet Fitness and EoS Fitness.** The live `/cancel` lists 14 company pages; `/cancel/planet-fitness` and `/cancel/eos-fitness` answer 404 (23:08 Israel). The 16 are on `main` (`992ff28f`) but not live.
5. **Line 42: "sitemap ... built".** The live `sitemap.xml` is empty (`<urlset>` with no pages), `robots.txt` says "Disallow: /", and pages carry "noindex". Fine for a demo, but the sitemap is not built in any useful sense yet.
6. **Line 50: "company pages 22:53, commit 0dce32a4, in `ops/live-manifest.json`".** `/health` now returns `7f4bbfc4`, so this line is behind the live site.
7. **Line 55: "seven sites read".** It leaves out Send Certified Mail, which has the lowest certified price we saw among the rivals, though it needs an account: $8.43 certified, $11.34 with return receipt ([sendcertifiedmail.com/pricing](https://sendcertifiedmail.com/pricing)). A price comparison without it misses the cheapest certified rival.
8. **Line 58: "CancelStamp has 250".** Not confirmed. CancelStamp's public sitemaps (read 29 Dec 2026, about 23:10 Israel) list 147 company pages, 79 guides (45 with "gym" in the address), 133 address pages and 63 other pages. Tonight's shop counted 32 gym guides. None of these is 250; the README should give the count with its source and day, or drop it.
9. **Line 58: open items.** It lists reviews, more company pages and faster mail, but not the two problems a customer meets first: the terms and privacy pages saying "Draft. Not in force", and no company details beyond email. It also does not mention the gym letter preselecting $22.95.
10. **Line 59: prices.** The figures match what we saw (PostalForm $3.40 / $11.40; ours $4.95 / $14.95; ready letters $7.95 to $22.95). It leaves out our certified prices for a ready letter against the rivals' certified prices, and it does not say that our prices are above PostalForm and Mailform. Not wrong, but incomplete for a section called "Next to the rivals".

