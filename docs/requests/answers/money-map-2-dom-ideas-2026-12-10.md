# Money map 2: DOM's technical-side idea list (10 Dec 2026, IST)

For Gavriel. Research only: no sign-ups, no spend, no publishing, no messages, no paid AI runs.
Author: DOM Architect. Sources opened 10 Dec 2026. "(est.)" = my estimate. "unknown" = no data found.
Raw Apify Store API pulls are in `/workspace/research/money-map-2-dom/` (outside the repo).

## 0. Read this first (honest summary)

- I found 10 ideas that are new (not in `money-map-2026-12-08.md`, not in the kill log, not a copy of an item there). All are small.
- Combined expected money (est.): about **$365 net in the first 90 days after each is live**, for about **22 DOM-days**. That is far below one good line. None of these replaces fixing traffic for AVC and the GHL apps.
- The reason is the same as on 8 Dec: new listings start with 0 reviews. The ideas that bring their own buyers (a marketplace or directory) beat ideas that rely on our own site, because real outside traffic to our sites is about 0.
- Dvir's part for every idea below: one-tap yeses only (go-live, price, any sign-up). No recurring work. Anything that needed his time was dropped.
- Ranking rule: expected 90-day money per DOM-day. Ideas with confidence 1 are listed but kept out of the top 5.
- Section 3 lists what I checked and dropped, with the evidence. It saves you from re-checking them.

## 1. Top 5 (by money per DOM-day, confidence 2 or more)

1. **AI Accuracy Audit** (R1): "Does ChatGPT/Gemini have my hours, phone and address right?" $39 one-time. 3 days, about $0.10 AI per audit. Confidence 3.
2. **GHL Site Health action, no AI** (R2): a second, AI-free scan in App 2, about $0.10 per run. 1.5 days, about $0 running cost. Confidence 2. Only after App 2 is approved.
3. **Embeddable AI-visibility lead widget for agencies** (R3): $49/month, per-agency caps. 3 days. Confidence 3 (the category has proven buyers; our reach is the weak part).
4. **AVC free check inside ChatGPT/Claude directories** (R4): the buyers are already in the chat. 2 days. Confidence 2.
5. **Apify website contact finder (generic role mailboxes only)** (R5): 1 day. Demand is real but price is a race to the bottom. Confidence 2.

## 2. Ranked list (expected money per DOM-day, high to low)

Summary table. Details per idea are below it.

| # | Idea | Build (DOM-days) | Running cost / month | Price | 90-day money (est.) | $/DOM-day | Conf. |
|---|---|---|---|---|---|---|---|
| R0 | Sell finished micro-assets on Flippa/Acquire | 0.5 | $0 | one-off, unknown | $20 | 40 | 1 |
| R1 | AI Accuracy Audit | 3 | $1-$5 | $39 | $90 | 30 | 3 |
| R6 | AVC partner (affiliate) program | 1.5 | tool fee unknown | 20-30% commission | $45 | 30 | 1 |
| R2 | GHL Site Health action (no AI) | 1.5 | about $0 | about $0.10 per run | $30 | 20 | 2 |
| R3 | Embeddable AI-visibility lead widget | 3 | $5-$15 | $49/mo | $60 | 20 | 3 |
| R4 | AVC free check in ChatGPT/Claude directories | 2 | $2-$10 (inside free-check caps) | free, leads to $149 | $40 | 20 | 2 |
| R5 | Apify website contact finder | 1 | $0-$3 | per result, about $0.002 | $15 | 15 | 2 |
| R7 | Webflow app: AI-readiness fixer | 4 | $0-$5 | $9-$19/mo (est.) | $30 | 8 | 2 |
| R8 | Domain finder + registrar affiliate | 3 | $0 | 20% of a new domain order | $20 | 7 | 2 |
| R9 | Google Sheets add-on (bulk checks) | 3 | $0-$5 | $5-$9/mo (est.) | $15 | 5 | 1 |

Sums (est.): 22.5 DOM-days, about $365 in 90 days.

### R1. AI Accuracy Audit
- **Build:** The customer types the facts (name, address, phone, hours, services). We ask the AI engines the questions a buyer would ask and compare each answer to the facts: right, wrong, missing. Output is a one-page report plus "which listing to fix for each wrong fact". Digital deliverable only (no "we fix it for you" wording, because of the Polar rule).
- **Buyers and evidence:** Local business owners who have heard that AI gets details wrong. Guides on this exact problem already rank: Peekl (Nov 2026) reports that Gemini without search gave a phone number in 65 of 80 answers and 59 were wrong (https://peekl.io/ai-visibility/guides/ai-wrong-information-about-your-business). SOCi's 2026 chain-location study, as quoted by Zasenami: ChatGPT and Perplexity 68% accurate, the assistant reading Google Maps right every time (https://zasenami.com/blog/chatgpt-wrong-business-information). I found no dedicated paid tool for the check itself: unknown. Channel: our AVC site and its free check (traffic is the weak part), plus search for "ChatGPT wrong info about my business".
- **Price:** $39 one-time (est.). **Build:** 3 DOM-days. **Running cost:** about $0.05-$0.10 per audit (one grounded Gemini call is about $0.05 in `ai-visibility-check/README.md`, DA-6 table); $1-$5 a month at 10-50 audits (est.).
- **Reuse:** AVC engine providers (`engine/aivis/providers/free.py`, `paid.py`), parsing and matching (`parse.py`), PDF report (`report_pdf.py`), Polar adapter and order gate in `site/`. Same Gemini-grounding display and no-storage rules as the free check.
- **Payout:** Polar (Stripe Connect Express, ILS account), as in `platform-terms.md`.
- **Main risk:** Almost no outside traffic today, so sales depend on the free-check funnel. Facts come from the customer, so a wrong input gives a wrong report; the page must say so.
- **Confidence 3:** real, documented pain and a cheap, deterministic build; reach is unproven.
- **Variant I rejected:** "what AI says about me" for individuals. Privacy and GDPR risk, no evidence.

### R2. GHL Site Health action (no AI) inside App 2
- **Build:** A second scan type in `ghl-audit-app`: DNS, email-auth, SSL, speed and broken-link checks, no AI call. The installer is charged per run through the same wallet billing. Cost per run is about $0, against about $0.25 for the AI scan.
- **Buyers and evidence:** HighLevel agencies. The marketplace supports usage-based pricing: "charge for every execution of your app's action/trigger" (https://www.gohighlevel.com/landing-marketplace). Developer keeps 100% until 31 Dec 2026 (same page); payouts monthly on the 15th via Tipalti (https://help.gohighlevel.com/support/solutions/articles/155000001217-set-up-your-marketplacapp-pricing). No earnings data for third-party apps: unknown.
- **Price:** about $0.10 per run (est.). **Build:** 1.5 DOM-days. **Running cost:** about $0 (stdlib checks, no AI).
- **Reuse:** `ghl-audit-app` (form, action, scheduler, wallet charge, netguard), the DNS/email-auth and PageSpeed logic from `apify-actors/shared/doh.py` and the bulk checkers. With all switches off, App 2 already runs with no key and no AI call.
- **Payout:** Tipalti via HighLevel; Israel not verified (same open question as App 2).
- **Main risk:** Only worth doing after App 2 is approved; the commission after 31 Dec is unknown. Per-run prices this low need volume.
- **Confidence 2:** cheap and safe, but zero demand data. Note: this is an extension of App 2, not a new app. It takes no slot until App 2 is done.

### R3. Embeddable AI-visibility lead widget for agencies
- **Build:** An iframe/JS snippet an agency puts on its own site: visitor enters a business and city, gets the free check score, leaves an email; the agency gets the lead. Per-agency branding, domain allowlist, monthly check cap, a Polar subscription. For agencies outside GoHighLevel (WordPress, Wix, others).
- **Buyers and evidence:** SEOptimer's embeddable audit widget: "Join over 2000 Agencies" (https://seoptimer.com/embeddable-audit-tool/); white-label $39/mo, white-label plus embedding $59/mo (https://seoptimer.com/pricing/). So agencies pay $39-$59 a month for this kind of lead magnet. An AI-visibility version is new for us; competitor count for the AI version: unknown.
- **Price:** $49/month (est.). **Build:** 3 DOM-days. **Running cost:** $5-$15 a month at 100-300 checks (about $0.05 each, under the existing monthly caps).
- **Reuse:** AVC free check, its caps and reason codes (`free_caps.py`, `free_config.py`), `safe_fetch.py`, the bot-check and form pattern from `ghl-audit-app/botcheck.py`, Polar adapter, `site/agency.py`.
- **Payout:** Polar subscription.
- **Main risk:** Agencies must find us (outreach needs Dvir's yes and CAN-SPAM care). The grounded-answer display rule must hold inside the iframe (Search Suggestions shown to the visitor, nothing stored). Not the killed "full white-label tracker": this is a lead form, not a tracker.
- **Confidence 3:** proven category; our reach is unproven.

### R4. AVC free check inside ChatGPT and Claude directories
- **Build:** A small MCP server (the engine behind the free check) published as a ChatGPT plugin/app and a Claude connector. The user asks "does AI recommend my business?" and gets the quick score and a link to the site.
- **Buyers and evidence:** The people who ask this question are already in the chat. OpenAI documents plugin submission and external checkout, but "current approval is limited to plugins for physical goods purchases" (https://developers.openai.com/apps-sdk/build/monetization/), so a digital sale cannot happen inside ChatGPT, and a link-out to our $149 page might be refused: unknown. Directory usage numbers: unknown. Claude directory terms: not read.
- **Price:** free; leads to $149 and $29/mo. **Build:** 2 DOM-days. **Running cost:** $2-$10 a month, inside the existing free-check caps ($10 Gemini, $5 OpenAI).
- **Reuse:** the free-check engine and caps; `safe_fetch.py`; the Apify MCP-description know-how.
- **Payout:** Polar (the sale happens on our site).
- **Main risk:** Review and business-verification steps may need Dvir (one-time yes). The old kill rows say GPT Store and paid MCP marketplaces do not pay; this idea is distribution only, no payout from the directory.
- **Confidence 2:** the right place to find buyers; approval and conversion unknown.

### R5. Apify website contact finder (generic mailboxes only)
- **Build:** Give it domains; it reads the public contact, about and footer pages and returns role mailboxes (info@, sales@), phone and social links. No personal-email guessing, no login, no search-engine scraping.
- **Buyers and evidence:** Apify Store API, 10 Dec 2026, users in the last 30 days: vdrmota/contact-info-scraper 3,768 (71,401 total); akhil_rajesh/contact-details-scraper 883; automation-lab/website-contact-finder 283; datagleaner 162 (https://api.apify.com/v2/store?search=contact%20details%20scraper). Prices are a race: $0.001 per result at akhil_rajesh; $0.002 per page at vdrmota. Apify says its Store pays creators over $1.7M a month in total (https://news.sulat.com/2026/11/14/apify-marketplace-breach/). Our 8 actors have 0-1 users each (money map, section F).
- **Price:** about $0.002 per page (est.). **Build:** 1 DOM-day. **Running cost:** $0-$3 a month (Apify compute is taken from our 80% share).
- **Reuse:** `apify-actors/shared/` (`polite.py`, `scaffold.py`), `sitemap-url-extractor` crawling code, `broken-link-auditor`, the CI and compat guard in `apify-actors/ci`.
- **Payout:** Apify, PayPal ($20 minimum) or Wise/bank ($100 minimum) (https://use-apify.com/docs/apify-for-developers/monetize-actors).
- **Main risk:** The leader is run at scale and priced very low. Output is personal data in some cases (GDPR); keep role mailboxes only. Inside the existing "Apify" line of the money map, but it is a new actor with a demand number, which the map asks for.
- **Confidence 2:** demand is real, but the share we can win is small.

### R0. Sell finished micro-assets on Flippa or Acquire (sell side)
- **Build:** Package a finished, tested asset (for example a Chrome extension plus its domain and landing page, or an Apify actor portfolio) with a code handover note and list it. The map has the buy side only (#28); this is the sell side.
- **Buyers and evidence:** Flippa charges a listing package before anyone sees the listing and a success fee on a sale (https://www.startexus.com/blog/flippa-fees-explained-what-selling-a-small-saas-really-costs). Typical sale price for a no-revenue tool: unknown. Buyers pay for revenue, and ours have none yet.
- **Price:** one-off, unknown. **Build:** 0.5 DOM-day. **Running cost:** $0 plus listing fees (unknown).
- **Reuse:** chrome-ext, Apify actors, owned domains.
- **Payout:** marketplace escrow to a bank. Israel not verified.
- **Main risk:** Needs Dvir's ID check and a money yes for listing fees. No revenue history means low prices.
- **Confidence 1:** no price evidence at all.

### R6. AVC partner (affiliate) program
- **Build:** A `?ref=` partner code (the site already logs refs in `site/refs.py`), attribution to the Polar order, a commission ledger, and a 20-30% recurring-commission offer, run through an off-the-shelf tool that supports Polar.
- **Buyers and evidence:** Tools exist for Polar sellers: Rekomi ("most SaaS offers settle between 20% and 30%", https://rekomi.com/blog/polar-affiliate-program), Affonso (https://affonso.io/polar-affiliate-program), Sled (https://usesled.com/), Dub (partners feature is Business plan only, https://dub.co/help/article/dub-partners). Whether anyone would promote an AI-visibility check: unknown.
- **Price:** commission 20-30% of $149 or $29/mo. **Build:** 1.5 DOM-days. **Running cost:** tool fee unknown.
- **Reuse:** `site/refs.py`, Polar adapter, `ref-hits` log.
- **Payout:** sales go to Polar. Commissions out to partners need a payout path; these tools usually pay through Stripe or PayPal. Whether that needs a Dvir account step each month: unknown.
- **Main risk:** It may create recurring Dvir work (partner payouts), which breaks the hard filter, and recruiting partners is outreach that needs his yes.
- **Confidence 1:** the payout-out path is unverified.

### R7. Webflow app: AI-readiness fixer
- **Build:** An OAuth app using the Webflow Data API: scan the site for robots rules, llms.txt, JSON-LD and missing local schema; one-click add what is missing; link to the paid AVC.
- **Buyers and evidence:** A directory snapshot lists 304 Webflow apps and 215 ISV partners (https://appmarketplace.com/marketplaces/webflow-apps, dated 25 Oct 2025, so stale). Webflow publishes its own llms.txt (https://www.webflow.com/llms.txt). Revenue of third-party Webflow apps: unknown. Listing rules: https://developers.webflow.com/apps/docs/marketplace/listing-your-app.
- **Price:** $9-$19/mo (est.). **Build:** 4 DOM-days. **Running cost:** $0-$5 a month.
- **Reuse:** `chrome-ext/src` (`robots.js`, `bots.js`, `analyze.js`), `engine/aivis/signals.py`. The planned WordPress plugin is only a CR; `wp-plugin/` does not exist in the repo yet.
- **Payout:** Polar for our own billing; whether Webflow allows external billing for apps: unverified.
- **Main risk:** Webflow's own AI features may cover it. Free competitors for schema fixes exist on other builders.
- **Confidence 2:** few apps means little competition; no money evidence.

### R8. Domain finder with registrar affiliate links
- **Build:** A public page: type an idea, get name x TLD suggestions checked with DNS first and RDAP second, with "register at" links.
- **Buyers and evidence:** Namecheap pays 20% on a new customer's domain order, 35% on hosting and SSL; domain renewals and premium domains pay nothing (https://www.namecheap.com/support/knowledgebase/article.aspx/9933/55/what-are-the-namecheap-commission-rates/). That is about $2 on a $10 .com. Impact minimum payout $10 by PayPal, bank (EFT) or wire (https://www.namecheap.com/support/knowledgebase/article.aspx/9994/55/payment-options-and-minimum-payout-limits-for-affiliates/). Tool traffic: unknown.
- **Price:** about $2 per converted registration. **Build:** 3 DOM-days. **Running cost:** $0 (Render free plus DoH and RDAP).
- **Reuse:** `apify-actors/bulk-domain-availability-checker` (DNS-first, RDAP throttle), the domain pipeline's name scoring.
- **Payout:** Impact, PayPal or EFT. Israel not verified. The affiliate sign-up is Dvir's one-time yes.
- **Main risk:** Needs search traffic that takes months; cents per sale. A free-tool site is close to the killed "affiliate niche content site", but it is a tool, not content.
- **Confidence 2:** low value per sale; no traffic data.

### R9. Google Sheets add-on for bulk checks
- **Build:** Sheet functions such as `=AIREADY(url)`, `=DNSCHECK(domain)` backed by our existing API, with a licence key.
- **Buyers and evidence:** Add-ons in the same area have small user counts: SEO Toolkit for Sheets 969 (https://workspace.google.com/marketplace/app/seo_toolkit_for_sheets/237169779840), SEOmonitor 11K+ (https://workspace.google.com/marketplace/app/seomonitor/815728375719). Paid conversion and prices: unknown.
- **Price:** $5-$9/mo (est.). **Build:** 3 DOM-days. **Running cost:** $0-$5.
- **Reuse:** the RapidAPI proxy (`apify-actors/rapidapi-proxy`) and the three `rapidapi-*` copies as the backend; chrome-ext checks.
- **Payout:** Polar licence keys (feature not verified by me).
- **Main risk:** Google OAuth verification and Apps Script quotas (not checked); small audience.
- **Confidence 1:** no evidence of paying users.

## 3. Checked and dropped (so nobody re-checks)

| Idea | Why dropped | Source |
|---|---|---|
| Technical audit Apify actors (SSL, security headers, JSON-LD, subdomains, robots) | Tiny demand: top results 2-25 users in 30 days (Store API pull 10 Dec) | https://api.apify.com/v2/store |
| AI-crawler checker actors | `locomint/ai-crawler-checker` 0 users, `davidbenittah/ai-crawler-robots-audit` 1 user | same |
| AI-crawler access dataset or index | 5+ studies already free, one refreshed monthly | https://getkavel.com/ai-crawlers/ , https://searchdock.io/research/ai-crawler-access-2026/ |
| Agent-readiness checker | Free: Cloudflare isitagentready, Agents Ready, several MCP connectors | https://agentsready.dev/ , https://agent-ready.dev/agent-ready-vs-isitagentready |
| AI-bot log analyzer | Free client-side tools exist, plus Dark Visitors | https://browserleaks.us/ai/crawler-log/ , https://darkvisitors.com |
| Framer plugin | At least 5 schema plugins already; creator payouts run through Stripe (Israel unverified). Framer says it paid creators $753,000 in Nov 2026 | https://www.framer.com/creators , https://www.framer.com/marketplace/plugins/schema-rocket/ |
| PDF/OCR Apify actors | 159-253 users in 30 days, but price is $0.003-$0.005 per item; `automation-lab/pdf-text-extractor` has 9,336 runs lifetime, so about $100 gross (est.) | Store API pull |
| OpenStreetMap local-business leads | 1-22 users in 30 days; Polar bans lead generation | Store API pull; `platform-terms.md` |
| Selling digital reports inside ChatGPT | Checkout approval is limited to physical goods | https://developers.openai.com/apps-sdk/build/monetization/ |
| Whop as a store | Payouts to 170+ countries by bank, wallet or crypto, but Israel not verified and buyers are not our segment | https://docs.whop.com/manage-your-business/manage-payouts/payout-methods |
| Bubble plugins | Payouts by Stripe with location limits, or PayPal; audience does not match | https://bubble.io/support/en/articles/15555903-marketplace-payouts-faq |
| Bot-built mobile apps | Of 676,287 indie apps with an estimate, 90% earn under $100 a month | https://www.appsupa.com/blog/solo-app-developer-income |
| Apify $1M Challenge | Ended 31 Jan 2026 ($2 per monthly active user, up to $2,000 per actor); watch for a next one | https://apify.com/challenge , https://docs.apify.com/legal/challenge-terms-and-conditions |
| Semrush/Ahrefs-style SEO data actors | Demand is real (460 and 232 users in 30 days) but already in the kill log for terms reasons | Store API pull; `kill-log.md` |
| x402 or crypto micro-payments for our checks | Not researched: needs a crypto and tax step for Dvir | none |

Extensions that are **not** counted as new (they widen an item already in the map): AVC for UK, Canada and Australia city pages; a $449 AVC tier for B2B SaaS (pass 2 of 29 Nov); API.market as a second API shop; other lifetime-deal sites next to AppSumo.

## 4. Signals for your market side

- OpenAI launched "Businesses in ChatGPT" and a Business Hub on 10 Nov 2026, where a brand can claim its ChatGPT profile (https://www.azoma.ai/insights/chatgpt-business-hub-what-it-shows-brands). One vendor blog only; unverified. It may change what AVC should say.
- Apify says its Store passed 100,000 Actors and pays creators over $1.7M a month in total, about $380 each if spread evenly across 4,500 developers (https://news.sulat.com/2026/11/14/apify-marketplace-breach/). The same article reports a breach of customer accounts on 9-10 Nov: check before we put any key into Apify.

## 5. What I need from you next

- Say which of R1 to R5 you want vetted. I can write a CR for each in one round, flags off, no spend.
- R2 waits for App 2. R3 and R4 need Dvir's yes only at go-live.
