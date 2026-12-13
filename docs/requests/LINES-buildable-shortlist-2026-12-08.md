Status: open

# Buildable revenue lines: shortlist and ranking (8 Dec 2026)

**Who:** DOM Architect, for Gavriel, on behalf of Dvir (his 21:26 IST ask: launch many new revenue lines in parallel, each at high quality).
**Scope:** only what we can build and run with the stack we have: Oracle VM (Always Free, runs AVC at check.answertrackerai.com), Render Free, Apify, Polar, GitHub, and `@claude` (writes all application code). Research only. No spend, no sign-up, no account action, no paid AI call, no application code. Prices and fees below were read on 8 Dec 2026 from the URLs given; everything marked **(estimate)** is mine and is not data.


> **New hard rule (Dvir, 21:29 IST, 8 Dec 2026, relayed by Gavriel): a line qualifies only if bots build it and run it with zero ongoing work from Dvir. His part is one-time yeses and sign-ups.**
> This update applies that rule. **Excluded: L9 (code-review pilot), L11 (ebooks, Dvir as author), L12 (Udemy, Dvir teaches), and the by-hand AVC add-ons (Maps, Listings, Content).** They need Dvir's hours per order or per product. The rest is re-ranked below. Everything in sections 1 to 7 below this box is the first version (commit `cd230d05`) plus DOM's answer at the end; where they differ, **section 0 wins**.

## 0. Update under the zero-ongoing-work rule (8 Dec 2026, after 21:29 IST)

### 0.1 Excluded lines and the reason

| Line | Why it is out |
|---|---|
| **L9 Productized AI-code-review** | Dvir is the reviewer: 3 to 5 hours of his time per review (estimate), plus the client call. That is ongoing work per order. |
| **L12 Udemy course** | Dvir teaches on camera; 40+ hours to make it (estimate), and student questions keep coming. |
| **L11 Ebooks (KDP, Gumroad)** | Dvir is the named author and must check the text and the AI-content disclosure. Ongoing per title. |
| **AVC by-hand add-ons: Google Maps Visibility Check, Listings Consistency Audit, Content Fix Pack** (and the manual parts of the Bundle) | `ai-visibility-check/site/products.py` says these "are delivered by hand: no engine is ever called for them" and lists "What a human owes for each manual part". That human would be Dvir or Gavriel per order. So **L3 means only the base AI Visibility Check ($149, `base`, autorun)**. |

No other line in the list needs Dvir's hours per order. L10 (starter kit) and L8 (RapidAPI) need no per-order human work, but both stay parked for the reasons in 0.3.

### 0.2 Re-ranked: the lines that qualify

Method unchanged: score = mid-point of the 90-day net range (estimate) × confidence (estimate). The figures are rough ordinals.

| New rank | Line | 90-day net (estimate) | Confidence (estimate) | Score | Build effort (`@claude` issues) | Main quality risk |
|---|---|---|---|---|---|---|
| 1 | **L1 GHL App 1**, AI Visibility Tracker, $29 per business account per month | $0 to 600 | 0.35 | 105 | 0 to 1 | Wrong or noisy AI answers shown to an agency's client |
| 2 | **L3 AVC report, base check only**, $149 one-time | $0 to 450 | 0.30 | 68 | 0 (built; FREEMIUM A is on `main` as `5796e2a7`, flag off) | Wrong facts about a business in the report |
| 3 | **L4 AVC monthly re-check**, $29 per month | $0 to 150 | 0.25 | 19 | 1 (B1) plus B2 | Trend moves from noise between runs |
| 4 | **L5 Chrome extension**, "Can AI read my site?", free, sends buyers to AVC | $0 to 150 | 0.20 | 15 | 3 to 4 | Store rejection; false "pass" on a page |
| 5 | **L2 Fix and focus the 8 existing Apify Actors** | $0 to 30 | 0.50 | 8 | 1 to 2 | A listing or price change breaks the push guard |
| 6 | **L7 GHL App 2**, prospect audit, per-scan charge | $0 to 100 | 0.15 | 8 | 1 to 2 | Live AI cost per scan is above the charge |
| 7 | **L6 New Apify Actors** | $0 to 40 | 0.25 | 5 | 2 to 3 per Actor | Tiny market; big accounts take most of the money |
| (parked) | L10 Dev starter kit or template | $0 to 100 | 0.10 | 5 | 3 to 5 | Free alternatives; buyer support on setup |
| (parked) | L8 REST listing on RapidAPI | $0 to 40 | 0.15 | 3 | 1 to 2 | Gateway time-outs; PayPal-only payout |
| excluded | L9, L12, L11 | – | – | – | – | Needs Dvir's hours (0.1) |

L10 and L8 are parked, not excluded by the new rule: L10 because the market is weak (see section 2) and it would need buyer setup support; L8 because DOM parked it until Dvir changes the "do not log into PayPal" rule (DOM answer, point 4).

**Sum over the qualifying lines (estimate):** the mid-points of ranks 1 to 7 add up to about $760; after the confidence discount about $230.

### 0.3 Run path check: does any step need Dvir?

"Dvir" below means his time after launch. A one-time yes or sign-up is fine. "Gavriel" is the chief of staff, who does browser and account work. "Bots" means the code, the `@claude` runs and the scheduled jobs.

| Line | Support to customers | Refunds and disputes | Store or listing review | Runs and delivery | Monitoring and fixes | Verdict |
|---|---|---|---|---|---|---|
| **L1 GHL App 1** | The listing promises "Email: dvir.domains@gmail.com ... First response within 24 hours" (`ghl-app/listing/LISTING.md`). **This mailbox is Dvir's.** | Billed through HighLevel; a refund request lands in the same mailbox. | HighLevel reviews the app once; answers to review comments: Gavriel. | Weekly runs by the app and its scheduler (`ghl-app/deploy/scheduler/`). Bots. | Bots read alerts and usage; fixes are `@claude` issues reviewed by DOM. | **Qualifies only if support moves off Dvir** (see below). |
| **L3 AVC report (base)** | Contact on privacy, terms and refunds pages: `mailto:dvir.domains@gmail.com`. **Dvir's mailbox.** | Polar is the merchant of record and can refund a purchase itself up to 60 days after it (https://docs.polar.sh/merchant-of-record/fees). Any refund that is not automatic is a money step: a policy Dvir approves once, then Gavriel acts. | None (own site). | Paid order runs the engine in the background and publishes at a private link (`AIVIS_AUTORUN`, behind its gate). Bots. | Alert issues in the private orders repo (`avc-alert`); bots read them, DOM reviews fixes. | **Qualifies only if support moves off Dvir.** |
| **L4 AVC monthly** | Same mailbox as L3. | Cancelling a subscription: not built yet; must be self-serve or by Gavriel. | None. | One run per payment (B1). Bots. | Same alerts. | **Qualifies only if support moves off Dvir**, and after B1 and B2. |
| **L5 Chrome extension** | Store listing needs a support contact. If it is Dvir's mailbox, the same problem. Chrome user reviews and support questions: Gavriel. | No payment in the extension (free). | Google reviews the extension; a rejection is answered by Gavriel; a code fix is an `@claude` issue. | Runs in the user's browser. No server work. | Store dashboard and crash reports: Gavriel reads, DOM reviews fixes. | **Qualifies**, with support routed to Gavriel. |
| **L2 Existing Apify Actors** | Users ask in the Actor's Issues tab on Apify. Gavriel answers; code fixes by `@claude`, reviewed by DOM. | Apify handles billing; a dispute is rare. | Apify Store listing: one-time. | Apify runs the Actors on its own platform. | `apify_usage.py` daily usage job. Bots. | **Qualifies.** |
| **L7 GHL App 2** | Same GHL support page and mailbox. **Dvir's mailbox.** | Per-scan charge through HighLevel. | HighLevel review (draft only, Gavriel checks the portal first). | Scan by the app; scheduler on the VM. Bots. | Bots. | **Qualifies only if support moves off Dvir**, and only with Dvir's later yes for live AI and billing. |
| **L6 New Apify Actors** | Same as L2. | Same as L2. | Same as L2. | Apify. | Same as L2. | **Qualifies**, but not before the 15 Jan 2027 check (DOM answer, point 5). |

**The one shared blocker: support and refund mail.** The support address on the AVC pages and in the GHL listing is `dvir.domains@gmail.com`, and GHL promises a first response within 24 hours. Under the new rule that cannot stay on Dvir. Two ways to fix it, both needing Dvir's one-time yes:
1. **Gavriel reads and answers that mailbox** under a written answer policy (what to say, when a refund is due under `refunds.html`). Dvir sees only money steps that the policy does not cover.
2. **A bot-run support inbox** (for example a new address, or a form that opens a GitHub issue) that drafts answers for Gavriel to send. It needs a one-time setup, and any mailbox or connector change is Dvir's yes.

I did not check who reads that mailbox today. Until one of the two is in place, L1, L3, L4 and L7 are **"qualifies, support to be moved"**, not "clean".

**Money steps that stay with Dvir:** any refund outside the written policy, any price or cap change, any payout change (Apify, PayPal). These are one-off decisions, not per-order work.

### 0.4 New top 3 to build first

1. **L1, finish and list GHL App 1.** Built, a marketplace that brings agency buyers, recurring price, capped AI cost (6 paid locations fit in the default $20 ceiling; plan the raise before the 7th). Effort is mostly Gavriel's portal work. Condition: support moved off Dvir.
2. **L5, the free Chrome extension.** The cheapest new thing with its own traffic (store search), and it sends buyers to AVC. 3 to 4 issues, $5 once (Dvir's yes). It needs no server and no per-order work.
3. **L3, the AVC base report ($149), as the third.** It is the best of the rest by score (68), it is built, and it runs by itself. **But it is not strong:** it has no marketplace behind it, its traffic is outreach, and the AI-visibility market is crowded (section 2). L4 (monthly) is the same product and waits for B1 and B2. L2 is the safest to run (nothing to build) but earns almost nothing (0 to 1 users per Actor in 30 days).

So: two lines are worth pushing (L1, L5). The third is a weak pick; if Gavriel's money map finds a better bot-run line, it should replace L3 here.

**Corrections from DOM's answer, carried in:** FREEMIUM A is merged (`5796e2a7`); L8 score is 3; the L4 Starter-tier Polar fee with the 0.5% subscription fee is about $2.10 on $29; 6 paid GHL locations fit the default ceiling; the Apify stop condition is "fewer than 10 users by 15 Jan 2027", so no new Actor (L6) before that check.

## 1. The honest summary

1. **No line here is a fast $1,000.** Added together, my estimate for the first 90 days after each line is live is a few hundred dollars (sum of the mid-points about $1,300 before the confidence discount, about $345 after it, estimates). Anyone promising more is guessing.
2. **The leverage is channels that bring their own buyers**: the HighLevel Marketplace, the Apify Store, the Chrome Web Store, Fiverr. A marketplace that brings buyers is worth more than a better product with no traffic.
3. **Evidence from our own Apify account (public Store API, 8 Dec 2026):** all 8 of our Actors are listed. Each shows 0 or 1 users in the last 30 days (sitemap-url-extractor 1, bulk-domain-availability-checker 1, bulk-dns-email-auth-checker 1, domain-checkup-report 1, the other four 0) and 8 to 24 total runs each. That is a real signal: a good, tested Actor in a small niche does not sell by itself. Source: `https://api.apify.com/v2/store?username=looped_kite`.
4. **The markets for digital files (ebooks, templates, starter kits, courses) need an audience we do not have.** Gumroad's own median seller made $70 in 2020 (Does It Pay, citing Gumroad's records: https://doesitpay.org/digital-products/). Those lines are at the bottom on purpose.
5. **The only line where Dvir's 7 years of code review is the product is a productized code-review service.** It needs Dvir as the seller and reviewer. It ranks high because it is the only one that can bring cash in weeks, and it is flagged as a human-seller line.
6. **Our big existing assets (AVC, GHL apps 1 and 2, the Apify tools) are already built.** The cheapest new money is to put them in front of marketplace buyers, not to build new things.

## 2. Ranked list

Method: score = **mid-point of my 90-day net-to-Dvir range (estimate) × confidence (estimate)**. "Net" is after Polar or marketplace fees and after AI cost per sale. 90 days start on the day the line is live and sellable, not today. The numbers are rough ordinals: ranks 1 and 2 are within noise of each other. Confidence is how sure I am that it sells at all.

| Rank | Line | 90-day net (estimate) | Confidence (estimate) | Score | Build effort (`@claude` issues) | Main quality risk | Needs Dvir's yes |
|---|---|---|---|---|---|---|---|
| 1 | L1 GHL App 1: AI Visibility Tracker, $29 per business account per month | $0 to 600 | 0.35 | 105 | 0 to 1 (built; Pro v1.1 is behind its flag) | Wrong or noisy AI answers shown to an agency's client | Review outcome, price form, spend cap, flag go-live |
| 2 | L9 Productized AI-code-review (human seller) | $0 to 800 | 0.25 | 100 | 0 app issues; 1 optional intake/checklist doc issue | Reviewing a client's code with an AI engine without consent | Sign-up (Fiverr or Upwork), price, confidentiality terms, Dvir's hours |
| 3 | L3 AVC report, $149 one-time | $0 to 450 | 0.30 | 68 | 0 (built; FREEMIUM A is queued) | A report that cites wrong facts about a business | Public go-live, wording, spend cap (already open) |
| 4 | L4 AVC monthly re-check, $29 per month | $0 to 150 | 0.25 | 19 | 1 (B1 queued) plus B2 | A re-run that changes the answer for no reason (trend noise) | Polar product and webhook, ceiling, wording (already open) |
| 5 | L5 Chrome extension "is my site readable by AI" (free, funnel to AVC) | $0 to 150 | 0.20 | 15 | 3 to 4 | Store rejection; false "pass" on a page | $5 Chrome developer fee, a developer account, listing text |
| 6 | L2 Fix and focus the 8 existing Apify Actors | $0 to 30 | 0.50 | 8 | 1 to 2 | Price or listing change breaks existing users | Price and listing changes (Apify settings), nothing else |
| 7 | L7 GHL App 2: prospect audit, per-scan charge | $0 to 100 | 0.15 | 8 | 1 to 2 (live scanner and billing) | Live-AI scans cost more than the per-scan charge | Live AI approval, billing go-live, HighLevel portal draft (Gavriel checks first) |
| 8 | L6 New Apify Actors (AI-readiness audit, tech-stack, MCP-ready tools) | $0 to 40 | 0.25 | 5 | 2 to 3 per Actor | Small market, 80% of the money to a few big accounts | Publish and price per Actor |
| 9 | L10 Dev starter kit or template (Gumroad, Polar, CodeCanyon) | $0 to 100 | 0.10 | 5 | 3 to 5 | "Thousands free on GitHub": no reason to pay | Marketplace sign-up, price, any listing |
| 10 | L8 REST listing of our Apify tools on RapidAPI | $0 to 40 | 0.15 | 4 | 1 to 2 (private proxies exist on a branch) | Gateway time-outs (a 151-domain test hit 504 after 181 s) | RapidAPI listing, PayPal payout (conflicts with a standing rule) |
| 11 | L12 Udemy course (Dvir teaches) | $0 to 100 | 0.08 | 4 | 0 app issues, 40+ hours of Dvir's time (estimate) | A course with no student reviews gets no organic traffic | Instructor sign-up, Dvir's time |
| 12 | L11 Ebooks (KDP, Gumroad) | $0 to 60 | 0.10 | 3 | 0 app issues | AI-written text, saturated, disclosure rules | KDP and Gumroad sign-up, Dvir as author |

**Bad fits, called out:** L9 (needs a human seller), L11 and L12 (a human author or teacher plus an audience), L10 (needs an audience; free alternatives), L3 and L4 fit our stack well but have no marketplace behind them, so their traffic is Gavriel's outreach, not a channel.

**Saturated markets, called out:**
- **AI-visibility tracking (L3, L4):** about 30 to 53 trackers, median entry price about $95 a month, Otterly from $29 a month, Peec AI $95 a month, Profound enterprise-only (https://geocitely.com/pricing, https://onaivisibility.com/research/ai-tracking-tools-2026/). Our $29 monthly plan sits at the bottom of that range and our $149 one-time report is a different shape (one payment, no login). That is a real differentiator, but it does not fix traffic.
- **Apify scrapers:** Apify's own and affiliated accounts hold 48% of the users and 44% of the revenue among the 900 most-used Actors. In that same sample, 175 of 829 third-party Actors made $100 a month or more and 35 made $1,000 or more; the median earner made $14 a month (https://dev.to/matveyg/i-measured-900-apify-actors-and-got-the-price-wrong-by-100x-heres-the-corrected-data-3418). Our niches also have competitors: AI-crawler checkers (1 to 23 users each), tech-stack detectors (16 to 76 users each).
- **Chrome extensions:** in a tracked sample of 112 revenue-verified extensions, 57.1% earned nothing and 6.3% earned $1,000 a month or more (https://bigideasdb.com/how-to-monetize-a-chrome-extension; small, self-selected sample).
- **Digital files:** see point 4 above. Starter kits and boilerplates: one Gumroad creator with 50+ products reported "almost zero sales" because GitHub has thousands for free (https://dev.to/solobillions/i-analyzed-146k-gumroad-products-heres-what-actually-makes-money-5e8i).

## 3. The lines in detail

Build effort unit: one `@claude` issue is 1 to 2 rounds (the house maximum is 2). DOM review is about 30 to 60 minutes per issue (estimate). "Dvir's time" is stated separately.

### L1. GHL App 1: AI Visibility Tracker ($29 per business account per month)
- **What and who:** a weekly check of what ChatGPT, Gemini and Claude say about an agency's client business, inside HighLevel, with a trend page. Sold to HighLevel agencies and their sub-accounts. Free plan (every 2 weeks) and Pro (planned $29 per business account per month, 14-day trial of Pro features; `ghl-app/listing/LISTING.md`).
- **Channel:** the HighLevel Marketplace, which sells to the HighLevel customer base ("thousands of businesses", https://www.gohighlevel.com/marketplace-home-v2).
- **Price:** $29 per business account per month (planned; set in HighLevel's pricing form).
- **Reuse:** nearly total. `ghl-app/` is built, in review at v1.0.0; Pro v1.1 (white-label report, workflow events, site check) is built but behind `GHL_PRO_V11_ENABLED`.
- **Effort:** 0 to 1 issue (small fixes from review). The real work is the HighLevel portal (Gavriel).
- **Ongoing cost:** hosting is the existing VM or Render. AI cost is capped in code: $2.50 per Pro location per month, $0.30 per Free location, $3.00 shared Free pool, $20 hard monthly ceiling by default (`ghl-app/README.md`, "Spend caps"). At $29, margin per Pro location is at least $26.50 before the marketplace fee. **The ceiling means scaling past 7 paid locations needs Dvir to raise the cap.**
- **Marketplace fee, conflicting sources:** HighLevel's pricing help page (modified 23 Jun 2026) says it deducts no commission (https://help.gohighlevel.com/support/solutions/articles/155000001217-set-up-your-marketplacapp-pricing); a third-party read says that holds until 31 Dec 2026 (https://michaelreimer.ai/blog/ghl-marketplace/); HighLevel's marketplace page says 15% revenue share. Budget for 15% (about $4.35 on $29) until HighLevel confirms. Payouts monthly via Tipalti.
- **Main quality risk and test:** wrong or unstable answers shown to an agency's client. Test: the existing golden and page-polish tests, plus a $0 stub run that fails when a stored answer disagrees with its label. No new paid test is needed.
- **Platform terms risk:** the Marketplace agreement lets HighLevel change the fee at any time with notice (https://marketplace.gohighlevel.com/platform-agreement). Gemini must use a paid-tier key and no grounding (already in the README).
- **Needs Dvir's yes:** the review result, the price in the form, any cap raise, and the go-live of Pro v1.1. Standing rule: App 1's in-review host stays on its commit.

### L9. Productized AI-code-review (a human seller line)

**EXCLUDED (Dvir's 21:29 rule: needs his hours). See section 0.1.**
- **What and who:** a fixed-scope review of AI-written code (Claude Code or Cursor output) for backend projects in Java and Spring, TypeScript and Node, PostgreSQL. Delivered in 5 business days as a written report: security, correctness, data model, tests, deploy risks, ranked fixes. Sold to solo founders and small teams who shipped fast with AI and want a senior check.
- **Channel:** Fiverr (buyers order a Gig directly; Fiverr keeps a flat 20%, https://www.upwork.com/resources/upwork-vs-fiverr/ and https://doesitpay.org/freelancing/research/); Upwork as a second channel (freelancer fee 0 to 15%, same Upwork page). Neither is a sign-up I can do.
- **Price (estimate):** $199 focused review, $399 comprehensive. Anchor: Fiverr listings show about $80 to $200 for a focused backend review and about $200 to $400 for a comprehensive audit; senior full-stack audits start near $2,500 and security reviews near $1,800 (search page https://www.fiverr.com/gigs/code-review).
- **Reuse:** Dvir himself (the asset). A checklist and report template can come from `docs/` and the CLAUDE.md rules we already use. No AVC code.
- **Effort:** no application code. At most 1 doc issue for a checklist and a report template. **Dvir's time:** 3 to 5 hours per review (estimate) plus the sign-up and profile. This is the line that does not scale without Dvir.
- **Ongoing cost:** Fiverr 20% of each order. An AI pre-scan of a client's code would be a paid AI call per sale; I do not recommend it until the client agrees in writing that their code goes to an AI provider (and it needs Dvir's yes on spend). Without an AI pre-scan, cost is $0.
- **Main quality risk and test:** the review misses a real bug or invents one. Test: a dry run on one of our own repos (this one has 100+ branches of `@claude` output) where DOM already knows the real findings; the review must find the known ones and invent none.
- **Honest base rate:** about 12 in 100 freelance profiles ever won a job (a 2021 count that includes abandoned accounts, via https://doesitpay.org/freelancing/research/). A new profile with no reviews gets few early orders.
- **Platform terms risk:** Fiverr and Upwork both restrict taking clients off-platform; AI-made work must follow each site's rules on disclosure (read before sign-up).
- **Needs Dvir's yes:** the sign-up, the price, the confidentiality wording, and his hours. DOM never signs up.

### L3. AVC report ($149 one-time)
- **What and who:** a short report (2 to 4 pages as a PDF) on whether ChatGPT, Gemini and Claude recommend a local business. Sold to local businesses and agencies.
- **Channel:** our own site (check.answertrackerai.com). No marketplace brings buyers; Gavriel's outreach and the free check do. This is why it ranks below L1.
- **Price:** $149 (Polar product, `ai-visibility-check/addons/PRICE-SHEET.md`).
- **Reuse:** total. Engine `engine/aivis`, site, Polar webhook, orders repo.
- **Effort:** 0 new. FREEMIUM A (free teaser and email gate) is queued.
- **Ongoing cost:** Polar Starter is 5% + 50¢ per transaction, Early Member (organizations created before 27 May 2026) is 4% + 40¢, plus 1.5% for cards from outside the US (https://docs.polar.sh/merchant-of-record/fees). On $149 that is about $6.40 to $8 (estimate of fee, which tier we are on is Gavriel's to confirm). AI cost per sale: the last paid test, before COST-1, was $14.87 for 180 calls; COST-1 is merged, and its $6 per-order cap goes live only after Dvir says yes. At a $6 cap the margin is about $135 per sale (estimate).
- **Main quality risk and test:** wrong facts about a business. Test: the golden set (`ai-visibility-check/scripts/golden.py`, $0 mode) and the sample-report test already in CI.
- **Platform terms risk:** Google's grounding terms (no caching or storing grounded results); already handled by `AIVIS_GEMINI_MODE=memory`.
- **Needs Dvir's yes:** the go-live list in `CR-avc-freemium-b-2026-12-08.md` and COST-1's wording, cap and test runs.

### L4. AVC monthly re-check ($29 per month)
- **What and who:** the same check every month with a trend, one payment buys one run. Sold to the same buyers as L3.
- **Channel and price:** our site, $29 per month, no trial (FREEMIUM B). Otterly starts at $29 a month (https://geocitely.com/pricing), so we are at the market floor.
- **Reuse:** total. B1 touches `_process_paid`, the README and the `/health` pin only.
- **Effort:** 1 issue (B1, after A) plus B2 (trend page and wording), both written.
- **Ongoing cost:** about $3 AI per run (my CR's figure; a ceiling, not a measure). Polar fee about $1.71 (Early Member, including the 0.5% subscription fee) or $1.95 (Starter) on $29, plus 1.5% for non-US cards. Net about $24 of each $29 (estimate).
- **Main quality risk and test:** a trend that moves from noise. Test: two $0 stub runs on the same input must give identical scores; one changed answer must move the trend by a stated amount.
- **Needs Dvir's yes:** `AVC_MONTHLY` on, the Polar product and webhook events, the monthly ceiling, wording, and a $29 test subscription with refund (about $5 net).

### L5. Chrome extension: "Can AI read my site?" (free, funnel to AVC)
- **What and who:** a free extension for site owners and marketers. On the open page it checks, locally in the browser: AI-crawler rules in robots.txt, an `llms.txt` file, structured data, title and headings. It shows a score and plain fixes, and offers the AVC report ($149) and monthly plan ($29) for the full "what do the AIs say about you" answer.
- **Channel:** Chrome Web Store search, a store that brings its own visitors. Google no longer processes payments for extensions (since 1 Feb 2021), so any payment runs through our own checkout (Polar) (https://extensionbooster.net/blog/chrome-web-store-payments/).
- **Price:** free. I do not recommend a paid tier: with Stripe-style fees (2.9% + 30¢) a $3 to $5 per month charge loses 9% to 13% to fees (https://extensionlaunch.com/blog/cost-to-build-a-chrome-extension). Money comes from AVC.
- **Reuse:** AVC's intake and SSRF-safe checks for any server call; the free check; the site pages for the call to action. The in-browser checks are new.
- **Effort:** 3 to 4 issues (extension, the checks, tests and store assets, listing and privacy text). DOM review 2 to 4 hours in total (estimate).
- **Ongoing cost:** $5 once to Google; Edge Add-ons and Firefox Add-ons have no fee (https://developer.chrome.com/docs/webstore/register, https://extensionlaunch.com/blog/cost-to-build-a-chrome-extension). AI cost: $0 if the checks are all local; any call to the free check uses AVC's own cap.
- **Main quality risk and test:** a false "pass" on a page, or a store rejection. Test: fixture pages (good, bad, blocked, no robots.txt, a huge page), loaded in a headless browser in CI; and a policy checklist as a test (minimum permissions, no remote code, a single purpose, privacy text).
- **Platform terms risk:** Manifest V3 bans remotely hosted code; paid-feature disclosure and a refund policy are required by Chrome's payment policy (https://developer.chrome.com/docs/webstore/program-policies/accepting-payment).
- **Needs Dvir's yes:** the $5 fee and the developer account, listing text and the privacy statement.
- **Related funnel (not a line):** a free GitHub Action that runs the same readiness check in CI. Actions are published with no review and no fee if the repo is public and has `action.yml` (https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace). Paid GitHub Apps need an organization, a verified publisher and 100 installs, so a paid listing is not realistic yet (https://docs.github.com/en/apps/github-marketplace/creating-apps-for-github-marketplace/requirements-for-listing-an-app).

### L2. Fix and focus the 8 existing Apify Actors
- **What and who:** bulk-domain-availability-checker, sitemap-url-extractor, bulk-dns-email-auth-checker, domain-checkup-report, broken-link-auditor, bulk-pagespeed-checker, podcast-transcriber, ai-brand-mention-check. For developers, SEO people and agents.
- **Channel:** Apify Store. Apify pays creators about $2M a month in 2026, with 7,500 community developers (https://apify.com/partners/actor-developers), and 80% of revenue goes to us, minus platform cost (https://docs.apify.com/platform/actors/publishing/monetize/pricing-and-costs).
- **Price:** per result, already set by the CRs (about $0.0003 to $0.0015). Read-only checks, no change recommended without data.
- **Reuse:** total.
- **Effort:** 1 to 2 issues for what the evidence points at: example outputs in each README, an "agent-ready" input and output description, and cross-links between our Actors. No new code.
- **Ongoing cost:** platform cost comes out of the 80%. Free-plan users earn $0 and cost us $0. Apify takes 20% and "will never charge you if your Actor doesn't earn anything".
- **Main quality risk and test:** a price or listing change that breaks the push guard. Test: `apify_guard.py` and `test_push_and_usage.py` already fail on a visibility, price or memory drift.
- **Payout rules:** minimum $20 by PayPal or Wise and KYC before the first payout (https://dev.to/matveyg/i-measured-900-apify-actors-and-got-the-price-wrong-by-100x-heres-the-corrected-data-3418). Standing rule: do not change the Apify payout.
- **Platform terms risk:** Verisign RDAP terms and the Internet Archive terms are the two already in `PLAN-AND-EVIDENCE.md`. No new risk from this line.
- **Needs Dvir's yes:** any price or listing change (an Apify setting).

### L7. GHL App 2: prospect audit, per-scan charge
- **What and who:** a lead-magnet scan for agencies: a funnel form or a workflow action checks a prospect once and the agency is charged per completed scan (`ghl-audit-app/`).
- **Channel:** HighLevel Marketplace (same as L1).
- **Price:** per scan, set in HighLevel's billing meters (a Custom Event meter with a minimum, maximum and default price per unit; same help page as L1).
- **Reuse:** built, draft only. Today it reads only stored answers; `AUDIT_LIVE_AI=1` makes every scan fail, on purpose.
- **Effort:** 1 to 2 issues for a live scanner and a billing call, only after approval.
- **Ongoing cost:** the live AI cost per scan has not been measured and must be below the per-scan price.
- **Main quality risk and test:** the live cost per scan exceeds the charge. Test: a spend-cap test with stub prices; a measured live cost needs Dvir's paid-test yes.
- **Needs Dvir's yes:** live AI, live billing, a spend cap, and the HighLevel portal draft app (Gavriel checks first). Standing rule: App 2 is draft only.

### L6. New Apify Actors
- **What and who:** candidates the Store data supports: an "AI-readiness audit" (robots.txt AI-crawler rules, `llms.txt`, schema; top rival `fayoussef/seo-geo-aeo-audit` has 23 users in 30 days, the rest 0 to 1), a website tech-stack detector (rivals: 76, 60, 35, 34, 19, 16 users), and MCP-ready versions of our own tools (MCP server Actors listed with 24 to 112 users). All numbers: public Store API, 8 Dec 2026.
- **Channel:** Apify Store; AI agents can also pay for Actors without an Apify account by buying a prepaid token (https://docs.apify.com/platform/actors/publishing/monetize).
- **Price:** per result, below the leader; do not guess a price before the CR.
- **Reuse:** the shared Actor code in `apify-actors/shared/` and the test and push tooling.
- **Effort:** 2 to 3 issues per Actor, each with live tests.
- **Honest verdict:** our 8 Actors already show that listing does not sell. A new Actor should come only with a demand number and a reason we win. Apify's data says the top earners are LinkedIn and other large-platform scrapers, which are excluded by standing rules.
- **Needs Dvir's yes:** each publish and price.

### L10. Dev starter kit or template (Gumroad, Polar, CodeCanyon)
- **What and who:** for example a Spring Boot + PostgreSQL production starter, or a Next.js + Polar billing starter. Sold to developers.
- **Channel:** Gumroad takes 10% + 50¢ on direct sales and 30% on sales that its Discover marketplace brings (https://gumroad.com/pricing). CodeCanyon takes a flat 50% of the item price since 1 Jul 2026, with no exclusivity (https://author.envato.com/hub/changes-to-envato-market-revenue-share-and-exclusivity-what-you-need-to-know/). Polar has no buyer marketplace of its own, only checkout. I did not verify CodeCanyon demand for Java starters.
- **Price (estimate):** $39 to $99. No comparable prices checked.
- **Reuse:** Dvir's stack knowledge; our own patterns (the DOM service, AVC site).
- **Effort:** 3 to 5 issues plus a long README and examples.
- **Main quality risk and test:** a kit that does not build for a buyer. Test: a CI job that clones the kit fresh and runs its full test suite.
- **Verdict:** bad fit. See the "almost zero sales" report above.
- **Needs Dvir's yes:** a marketplace sign-up and the price.

### L8. REST listing of our Apify tools on RapidAPI
- **What and who:** the DNS, email-auth, availability and sitemap checks as paid REST APIs, for developers who shop on RapidAPI. Private proxy Actors (`rapidapi-*`) already exist on branch `claude/issue-157-20261129-0628`, not on `main`, and a gateway test on 1 Dec 2026 found a 504 after 181 s on 151 domains (CR-138).
- **Channel:** RapidAPI Hub. It takes a flat 25% marketplace fee from 15 Nov 2025 and pays out only through PayPal (https://docs.rapidapi.com/docs/payouts-and-finance).
- **Price:** set per plan. Not studied; I found no demand figure.
- **Conflict:** the standing rule "do not log into PayPal" and RapidAPI's PayPal-only payout cannot both hold.
- **Stacked fees:** Apify 20% plus RapidAPI 25% on the same sale.
- **Effort:** 1 to 2 issues (CR-138 waits for Dvir's pick).
- **Needs Dvir's yes:** the listing, a PayPal route, and the CR-138 choice.

### L12. Udemy course (Dvir teaches)

**EXCLUDED (Dvir's 21:29 rule: needs his hours). See section 0.1.**
- **What and who:** a course such as "Review AI-written backend code". Udemy pays an instructor 37% of the net amount for sales it drives (organic, ads) and 97% for sales that use the instructor's own coupon or link (https://teach.udemy.com/business-terms-update-march-2021/, https://teach.udemy.com/marketing/make-the-most-of-coupons-and-referral-links/).
- **Verdict:** bad fit. It needs a human on screen for 40+ hours (estimate), has no AI cost and no `@claude` role, and a new course has no social proof. Udemy says it will not build AI-generated courses to compete with instructors (https://community.udemy.com/en/discussion/157752/updates-to-our-terms-and-new-genai-policy/p2). I did not verify Udemy's rules on AI-made course material.
- **Needs Dvir's yes:** the instructor sign-up and his time.

### L11. Ebooks (KDP, Gumroad)

**EXCLUDED (Dvir's 21:29 rule: needs his hours). See section 0.1.**
- **What and who:** an ebook for developers or local-business owners.
- **KDP terms:** AI-generated text must be disclosed to KDP when you publish; AI-assisted text need not be. The 70% royalty band is $2.99 to $12.99; outside it the rate is 35%; KDP allows up to 2 new titles per format per week (https://kdp.amazon.com/en_US/help/topic/G200672390; the royalty and limit facts are from a search summary of https://kdp.amazon.com/en_US/help/topic/G200644210 and https://kdp.amazon.com/en_US/help/topic/G202172740, which I did not open in full).
- **Gumroad:** the median seller who sold anything made $70 in 2020 (https://doesitpay.org/digital-products/).
- **Etsy** (also rejected): AI prompt bundles and AI-generated functional instructions are prohibited; AI use must be disclosed (https://www.etsy.com/legal/sellers/ via search summary).
- **Verdict:** bad fit. Cheap to produce, so it floods; no moat; needs Dvir as author and an audience.
- **Needs Dvir's yes:** sign-ups, and he must be the named author.

## 4. Considered and left out

- **DOM domain data API as a product.** CLAUDE.md: the service publishes nothing and sends nothing, uses free sources only, and its data is our own trading state. The earlier Apify plan already excluded GoDaddy auction parsing (terms page did not load) and Wayback data (Internet Archive terms). No change.
- **Shopify, WordPress, Atlassian apps.** Not checked; each needs a new stack and review process. Not worth the time until one of the lines above shows traction.
- **Paid GitHub App.** Needs 100 installs first (see L5).
- **LinkedIn, Instagram, Amazon scrapers** (top Apify earners): excluded by existing legal-risk rules.

## 5. What I would build first, and why

1. **L1, finish and list GHL App 1.** It has the best mix: built, a marketplace that brings agency buyers, a recurring price, a capped AI cost. Effort is mostly Gavriel's portal work. Risk to watch: the fee line and the spend ceiling.
2. **L5, the free Chrome extension.** It is the cheapest new thing that brings its own traffic (store search) and sends buyers to AVC, our best-margin product. 3 to 4 issues, $5 once.
3. **L9, the code-review pilot.** No application code and the only line that can pay within weeks. It needs Dvir's yes and his hours. Run it as a pilot of 3 orders at most, then stop or continue.

AVC (L3, L4) keeps going on its own track: FREEMIUM A first, then B1, then B2. Do not start more Apify Actors until the 8 we have show a user count above 10 each (the stop condition already in `PLAN-AND-EVIDENCE.md`).

## 6. Sources (all read 8 Dec 2026)

- Apify: https://docs.apify.com/platform/actors/publishing/monetize, https://docs.apify.com/platform/actors/publishing/monetize/pricing-and-costs, https://apify.com/partners/actor-developers, public Store API `https://api.apify.com/v2/store`
- Apify creator data: https://dev.to/matveyg/i-measured-900-apify-actors-and-got-the-price-wrong-by-100x-heres-the-corrected-data-3418
- HighLevel: https://www.gohighlevel.com/marketplace-home-v2, https://help.gohighlevel.com/support/solutions/articles/155000001217-set-up-your-marketplacapp-pricing, https://marketplace.gohighlevel.com/platform-agreement, https://michaelreimer.ai/blog/ghl-marketplace/
- Polar: https://docs.polar.sh/merchant-of-record/fees
- Gumroad: https://gumroad.com/pricing, https://doesitpay.org/digital-products/, https://dev.to/solobillions/i-analyzed-146k-gumroad-products-heres-what-actually-makes-money-5e8i
- Envato: https://author.envato.com/hub/changes-to-envato-market-revenue-share-and-exclusivity-what-you-need-to-know/
- Chrome: https://developer.chrome.com/docs/webstore/register, https://developer.chrome.com/docs/webstore/program-policies/accepting-payment, https://extensionbooster.net/blog/chrome-web-store-payments/, https://extensionlaunch.com/blog/cost-to-build-a-chrome-extension, https://bigideasdb.com/how-to-monetize-a-chrome-extension
- GitHub: https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace, https://docs.github.com/en/apps/github-marketplace/creating-apps-for-github-marketplace/requirements-for-listing-an-app
- RapidAPI: https://docs.rapidapi.com/docs/payouts-and-finance
- KDP: https://kdp.amazon.com/en_US/help/topic/G200672390
- Udemy: https://teach.udemy.com/business-terms-update-march-2021/, https://teach.udemy.com/marketing/make-the-most-of-coupons-and-referral-links/, https://community.udemy.com/en/discussion/157752/updates-to-our-terms-and-new-genai-policy/p2
- Fiverr, Upwork, freelancing base rate: https://www.upwork.com/resources/upwork-vs-fiverr/, https://doesitpay.org/freelancing/research/, https://www.fiverr.com/gigs/code-review
- AI-visibility market: https://geocitely.com/pricing, https://onaivisibility.com/research/ai-tracking-tools-2026/
- Etsy: https://www.etsy.com/legal/sellers/ (search summary only)
- Repo: `apify-actors/PLAN-AND-EVIDENCE.md`, `ghl-app/README.md`, `ghl-app/listing/LISTING.md`, `ghl-audit-app/README.md`, `ai-visibility-check/addons/PRICE-SHEET.md`, `docs/requests/CR-avc-freemium-b-2026-12-08.md`, `docs/requests/CR-138-rapidapi-dns-cap-and-speed.md`

## 7. What I did not verify

- Whether any outside order exists for AVC or any installs for GHL App 1. Gavriel has those numbers.
- Which Polar tier our account is on (Starter or Early Member).
- Fiverr and Upwork rules on AI-made work and off-platform contact (read them before sign-up).
- CodeCanyon demand for Java or Spring items; Udemy's rules on AI-made material; Etsy and KDP royalty details beyond the search summaries marked above.
- All "90-day net" ranges and confidences: these are my estimates, not data.

## DOM answer (8 Dec 2026)

DOM read this list against CLAUDE.md and the repo. It is research only, so DOM builds nothing from it and opens no issue. Each new line starts only with Dvir's own yes for that line.

**Rule checks (no conflict that blocks the list itself):**
1. **Paid steps need Dvir first** ("free services only"). The $5 Chrome developer fee (L5), any Fiverr, Upwork, Udemy, KDP, Gumroad, CodeCanyon or RapidAPI sign-up, and any paid AI test are his call, one by one. The list already says so.
2. **Sign-ups, listings and store forms are browser work**, so they are Gavriel's (with Dvir's yes), never DOM's and never `@claude`'s.
3. **Personal details.** This repo is public. L9 names Dvir's work history; keep anything more (real name on a profile, his CV, hourly rate) out of `docs/requests/`.
4. **L8 and PayPal.** The PayPal-only payout conflicts with the standing rule. DOM's resolution: L8 stays parked until Dvir changes that rule; CR-138 stays waiting for him.
5. **L9 dry run** on this repo: fine as long as no client code goes to an AI provider and no paid AI call is made without Dvir's yes.

**Fact fixes:**
1. **FREEMIUM A is no longer queued.** It is on `main` as `5796e2a7` (PR #297, flag `AVC_FREEMIUM_UI` off). B1 can start now (L3, L4).
2. **L8 score** is 20 x 0.15 = 3, not 4. It ties with L11; the rank order does not change in any way that matters.
3. **L4 Polar fee on the Starter tier** with the 0.5% subscription fee is about $2.10 on $29, not $1.95.
4. **L1 spend ceiling.** With the defaults (3.00 + 2.50 per paid location, $20 ceiling) 6 paid locations fit in full and the 7th does not (`ghl-app/README.md`, "Spend caps"). Plan the cap raise before the 7th paid location.
5. **Apify stop condition.** `apify-actors/PLAN-AND-EVIDENCE.md` says: pass at 30 or more outside users in 30 days, or $20 earned, by 15 Jan 2027; stop if fewer than 10 users then. "Above 10 users each" is not in that file. DOM's resolution: no new Actor (L6) before the 15 Jan 2027 check, then follow that file.

**DOM's pick:** agree with section 5 in that order: L1 first (Gavriel's portal work, no new code), then L5 if Dvir says yes to the $5 and the account, then the L9 pilot if he wants to sell his own hours. AVC keeps its own track (B1 next). When Dvir says yes to L5, send DOM a CR in `docs/requests/` and DOM writes the `@claude` issue text.

**Waiting for Dvir:** a yes or no per line. Nothing here is a domain buy, so the domain caps do not apply, but every fee or sign-up is a spend or account step for him to decide.

## DOM answer to section 0 (8 Dec 2026, zero-ongoing-work update)

DOM agrees with the exclusions in 0.1 and with the re-rank in 0.2. This replaces "then the L9 pilot" in DOM's first answer: L9 is out. Still research only; DOM builds nothing from it.

**Rule checks:**
1. **The support inbox must not be a GitHub issue in this repo.** This repo is public (CLAUDE.md). A support form that opens an issue here would publish a buyer's email, business and message. DOM's resolution for option 2 in 0.3: any bot-run inbox writes only to the private orders store or the private orders repo (where `avc-alert` issues already go), never to `DvirBaumel8/domain-trading`.
2. **Who reads Dvir's mailbox is his call.** Option 1 (Gavriel answers it) and option 2 (a new address or connector) both change account access, so each needs Dvir's own yes. The written answer policy may cover only refunds that `refunds.html` already promises; any other refund is a money step for Dvir.
3. **No new personal details here.** The support address is already on the public pages; do not add more of Dvir's contact or account details to `docs/requests/`.

**One fix to 0.4:** L3 needs no build. It is already on `main`; what it waits for is the support move and Dvir's go-live yeses (`AIVIS_AUTORUN`, the flags). So it is not "third to build": it runs beside L1 once the support blocker is solved. The build queue is L1 (portal work, no new code), then L5 (3 to 4 `@claude` issues after Dvir's yes to the $5 fee and the store account), then B1 and B2 for L4 (issue #298 is already running B1).

**Waiting for Dvir:** (1) who handles support mail, option 1 or 2; (2) yes or no to L1's listing and to L5. Send DOM a CR for L5 when he says yes.
