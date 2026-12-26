# Real-world wins and post-mortems of automated / solo / AI-agent-run digital businesses (2025–2026), and what applies to us

**Author:** Gavriel (research executor). **Date:** Sat 12 Dec 2026, ~20:15–21:00 Asia/Jerusalem (IST). **Spend:** $0 AI spend. Live WebSearch + WebFetch only; no sign-ups, posts, purchases or sends.
**Request chain:** Dvir t2194u ("find more directions, more ideas, more sources of other people's positive experience and where others went wrong and wasted energy").
**Status: DRAFT. Per the Two-Eyes Challenge Rule (Dvir, 12 Dec 2026 20:01 IST) this must be challenged by DOM Architect and Risk & Review before anything in it is presented to Dvir as a recommendation.** Questions for them are in section 5.

## 0. How to read this (evidence rules)

- Every case has a dated source URL. Every number is as published by that source; I did not recompute or invent anything. Where I computed arithmetic myself it says "my arithmetic".
- **Reliability labels:** `[platform]` = stated by the platform's own CEO/docs; `[verified]` = a third party says Stripe/TrustMRR checked it; `[self-reported]` = the builder says so, nobody checked; `[secondary]` = an aggregator/blog summarising someone else.
- Several sources are themselves commercial or AI-written (a revenue-directory blog, a database vendor selling complaint data, one article "drafted with Claude", one written by an AI agent). I flag these inline. Treat all "$X MRR" claims as directional.
- A page I could not read (HN side-project survey on dev.to, 404; Andon Labs' own report, fetch timed out) is **not** used for numbers; I used only secondary write-ups of Andon and say so.
- "Count only real outside people": none of our own numbers below count our tests/bots. Where outside vs internal is unknown I say "unverified".

---

## 1. Real wins (first $1k–$10k/month, no personal influencer brand)

Short pattern up front (my synthesis): in all seven wins the buyer arrived through **a channel that already had buyers in it (search, a marketplace, an ecosystem's built-in demand) or an asset that compounds (a free tool that ranks)**, the product solved **one narrow, recurring workflow pain**, and the price was **a service/outcome price, not a commodity price**.

### W1. Advanced GSC MCP: Search Console inside Claude/Codex — ~$4.9K MRR (MCP / agent-tool ecosystem)
- **Who/what:** Amin Foroutan; hosted MCP server that connects an AI agent to Google Search Console, GA4, crawls, backlinks, SERP/AI Overviews. Founded 29 Apr 2026. Source: https://printcashwithai.com/stacks/search-console-mcp-server-for-ai-agents/ (checked Oct 2026).
- **Numbers:** ~$4,890 MRR, $4,735 last 30 days, ~149 customers, $16,823 verified over its tracked history (TrustMRR/Stripe, 25 Oct 2026). `[verified via TrustMRR; the page is a secondary aggregator]`
- **Model / price:** tiered subscriptions "Starter to Agency"; keyless OAuth; agencies and small teams pay because pulling the data by hand is slow.
- **First 10 customers:** *not disclosed* (the source says "time to first $: not disclosed"). I will not guess.
- **Why they pay:** it gives the AI assistant a data source it cannot reach alone. The same aggregator's study of 26 MCP businesses (TrustMRR, 29 Oct 2026): median ~$583.50 MRR among 24 reporting, 10 make ≥$1,000; the top two sell marketing/ads work done inside Claude or ChatGPT; it states "MCP is often a feature, not the product" and "charging for a thin wrapper around a free API is hard". Source: https://printcashwithai.com/guides/mcp-server-business-ideas/ `[secondary, verified-by-TrustMRR figures]`
- **Faceless/automated?** Mostly: the page says ~85% automated, the founder still does quality, support and edge cases.
- **Lesson for us:** the money is in a data source/outcome agents can't reach, behind a subscription, not in a free wrapper of a free API.

### W2. ContextBolt: SEO data MCP server — $653 MRR in 4 months (MCP / dev ecosystem)
- **Who/what:** David Hamilton (Scotland). Hosted SEO MCP (keywords, rankings, backlinks) inside Claude/Cursor. Source: https://shippedandpaid.com/cases/contextbolt-seo-mcp-653-mrr-claude-code-codex/ (founder post 22 Sep 2026; case page checked 24 Oct 2026). `[self-reported]`
- **Numbers:** launched May 2026 at $47 MRR, ~$250 end June, ~$500 end July, $653 in Sept, just over 50 paying users.
- **Pricing:** $35/month with 7-day free trial, priced far under the $100–$450 incumbent suites.
- **First customers:** "a few semi-viral social posts" brought the first paying users; **since then SEO brings people daily** (source's words). So a social spike seeded it, search sustained it.
- **Faceless?** Partly: built with Claude Code + Codex; founder is named and posts.
- **Lesson:** price against the incumbent suite, not against free scrapers; a trial removes buyer risk.

### W3. Fabian (pulsedata): three months selling scrapers on the Apify Store — $622 profit in ~12 weeks (Apify ecosystem)
- Source: https://dev.to/fade97/three-months-of-selling-scrapers-on-the-apify-store-with-the-real-numbers-5fd0 (posted 23 Nov 2026; numbers from his Apify monetisation exports and payout invoices through 13 Nov 2026). `[self-reported, with exports]`
- **Numbers:** first actors live 19 Aug 2026; revenue Aug $2.67, Sep $256.51, Oct $318.66, 1–13 Nov $130.07; profit $622.01 total, 88% margin in Oct; first payout $222.08 on 22 Oct 2026. 24 public actors.
- **Concentration (the important part):** one actor (Google Ads Transparency scraper) made $298.04 of the first $466.06 profit (64%); top two = 91%; the other 20 actors made $40.98; 12 made exactly $0; only 4 of 22 ever passed $10 in a month; ratings 0 on all 24.
- **What made buyers pay:** he picked a niche "where people already pay for the data" (ad libraries, job boards, YouTube). Cheaper than the market did **not** buy users ($1 → $2 per 1,000 made no difference). Reliability matters because the Store ranks by success rate (his run-failure rate was 9.57% in one 30-day window, 0.30% after the fix).
- **First 10 customers:** not described; they came from Store search (he reports users per actor but no outside channel).
- **His own conclusion:** freeze the 11 actors with no outside user; put time only into the ones that earn; "judge it after eight weeks before building the next ten."
- **Faceless/automated?** Yes. **Lesson:** a win in this ecosystem looks like one or two actors carrying the account, in a niche with proven spend.

### W4. The Apify market itself: who earns and why (dataset, not one person)
- **Platform-stated:** Apify CEO Jan Čurn (Latent Space podcast, summarised 8–9 Dec 2026 by BigGo Finance and i10X): ~100,000 tools, ~5,000 community developers, ~100,000 customers, ~$80M ARR growing ~3x/yr, creators paid ~$2M/month (4x prior year); x402 agent payments ~$1.5M/month worldwide, Stripe's MPP ~$1,500; customers still pay with a credit card, a ~$20/month plan and an API key; "the bottleneck in the agent economy is distribution and network effects, not payment rails." Sources: https://finance.biggo.com/news/52bedd532fca17c6 and https://shiftmag.dev/developers-your-next-customer-is-an-ai-agent-13455/ (9 Nov 2026: "creators ~$2m/month", "the agents are basically like a surrogate of the customer", trust matters). `[platform, via press]`
- **Independent measurement (single author, his own method):** Matvey (dev.to, posted 4 Sep 2026, edited 12 Dec 2026) measured the 900 most-used actors via public endpoints: ~$400K/month total, ~$224K left for third parties after Apify-affiliated accounts take 44% of revenue; of 829 third-party actors, 175 clear $100/month, 62 clear $500, 35 clear $1,000; **median among those that earn anything: $14/month**. Actors priced over $15 per 1,000 results did 1/7 of the traffic and earned ~22x more than the under-$1 group (median $111 vs $5/month). His mechanism: "a buyer prices your scraper against the cheapest scraper; a buyer prices your enrichment tool against ZoomInfo/Hunter." Also: 60% use tiered pricing and he first misread the FREE tier as the price (100x error), so check any pricing claim twice. Source: https://dev.to/matveyg/i-measured-900-apify-actors-and-got-the-price-wrong-by-100x-heres-the-corrected-data-3418 `[self-reported method; estimates]`
- **Lesson:** this is the best-evidenced agent-native marketplace we have, and the money is real but heavily concentrated.

### W5. Truss Analysis free tool → $500+ MRR (free tool → paid; SEO)
- **Who:** Andrew Young, Indie Hackers, 11 Jan 2026. https://www.indiehackers.com/post/converting-a-forgotten-free-tool-into-500-mrr-after-3-months-acdc60d00a `[self-reported]`
- **Model:** a free structural-engineering calculator built in 2022 that ranked by itself (9–11k Google clicks per 28 days). After 3 uses it asked for an email: ~28,000 emails by Oct 2025. Paid version launched Oct 2025 ($10/month, $80/year, $180 lifetime at 50% off), same domain, upsell buttons **at the moment the user needed the paid feature**, one previously free feature moved behind the paywall with no backlash.
- **Numbers after 3 months:** just over $500 MRR, ~80 paying users, early churn 42% (down to the teens after a price increase + v1.0). 750 users created accounts and stopped at the paywall (his biggest open opportunity: pricing not clear up front).
- **First customers:** they were his own free-tool users, from search. No outbound.
- **Why they paid:** it solved a searched-for problem, the competition was terrible, and a **transparent calculation report** gave trust "in a field where mistakes mean buildings fall down."
- **His honest lessons:** distribution is everything; existing markets beat invented ones (his invented-market project failed); segment the free users at sign-up (students never convert).
- **Faceless/automated?** Yes. **Direct fit to our free check → paid funnel.**

### W6. Underpriced AI: photo → resale price, ~$4.5K MRR built beside a day job (search-led; AI-run ops with a fence)
- **Who:** Frank Kratzer, Indie Hackers interview 11 Dec 2026. https://www.indiehackers.com/post/case-studies/reaching-4-500-mrr-by-running-an-ai-product-alone-alongside-a-day-job-UPu4T4Psz1m8E7nwdd6I `[self-reported interview]`
- **Numbers:** launched Jan 2026 (first commit 29 Dec 2025); ~9,900 accounts, ~350 paying, ~$4,500 MRR (~$5,000–$5,500/month with packs), no ad spend, costs ~$1,900 last 30 days. **7 people paid in the first month ($98)**; first customer was effectively his wife's use case; charged from week one. Revenue was flat to slightly down since July (he says so).
- **Distribution:** "no launch". Growth was almost entirely **search**: value guides on specific items people look up (Hot Wheels, vintage Levi's…) bring ~80% of search clicks. In late July AI Overviews removed a third of signups (rankings unchanged, clicks vanished); item-specific guides held up. He now judges content by *paid* customers not signups ("find out which door your payers come through before you build more doors"). App-store payers convert 8.5% vs 3.3% web.
- **What did not work:** referral program (1 referred signup in two weeks of ~700), a small Google Ads test, win-back emails, and **an MCP/ChatGPT/Claude connector with 1,000+ calls a week that produced two paying customers** (now maintenance only).
- **How it runs:** an AI "brain" reads the numbers nightly, drafts support replies, ships small fixes; fenced from money, billing, customer data, DB schema and prices; every server change gets a second AI review. He measured his own accuracy (typical miss ~40%) and **removed an unproven "accurate within 10%" claim**.
- **Lesson:** this is the closest analogue to us (day job, AI-run ops, fenced). Winning mechanism = search + a product with a repeat-use pain; the agent connector did **not** earn.

### W7. RankInPublic: free tournaments → paid "directory submission" service — $13.5K in April 2026 (free-product-to-service; one of the faster claims)
- **Who:** Antonio Escudero. Source: https://www.mrrstory.com/stories/how-a-simple-seo-service-hit-20k-mrr-with-zero-ads (April 2026; "compiled from public sources and presented in an interview format"). `[self-reported/compiled, weakest source in this list]`
- **Numbers:** claims $13.5K in April 2026 (from $4.3K in March), ~$17–20K MRR; cheap VPS; first dollar came 2 months in from a tournament sponsor.
- **What drove it:** he stopped pushing the fun free platform and pushed the done-for-you **Directory Submission Service (140+ directories, one-time or recurring)** with dedicated landing pages. Free tool = lead magnet; the "ugly service" = the money. He also claims one month where ChatGPT citations of his blog posts sent **41 visitors, 4 bought = $996**.
- **Caution:** his growth engine is his personal X account (building in public, showing revenue), which is the one thing we cannot copy. Our own X test produced 321 lifetime impressions.
- **Lesson:** free asset → an outcome service people dislike doing themselves; and **AI-assistant citations convert** (tiny sample).

### W8 (platform, HighLevel): narrow workflow add-ons — ~$6–7K/month portfolio after ~10 months
- **Who:** Adam Skjervold, via ProvenStartups case page (captured 7 Nov 2026). https://provenstartups.com/projects/outbound-message-trigger-gohighlevel-app `[self-reported from a video; page says "dashboard not independently verified, gross vs net unclear"]`
- **Claim:** one small app, "Outbound Message Trigger", made $23,000; portfolio ~$6,000–$7,000/month payouts after ~10 months. The app fires a workflow when a human messages a lead so the account can stop its automated texts. Narrow, one event.
- **Counter-evidence:** David Sonshine (Savvy Sales, March 2026) built 3 HighLevel apps over two years, with AI help, and says revenue is "modest"; **marketplace discovery is weak; installs come from community presence (Facebook groups, influencers, word of mouth)**; "spend 80% on distribution." https://savvysales.ai/blog/lessons-building-ghl-marketplace-apps `[self-reported]`
- **Platform fact:** HighLevel's help page (modified 23 Jun 2026) says "we currently do not deduct any commission", monthly payouts on the 15th via Tipalti. https://help.gohighlevel.com/support/solutions/articles/155000001217-set-up-your-marketplacapp-pricing `[platform]` (Savvy says zero commission runs through end of 2026; the help page I read does not state an end date.)
- **Lesson:** it can pay, but evidence of first-10-customer distribution is a community, not the marketplace.

**Coverage check against your ask:** developer/API/Apify/MCP/agent-tool wins = W1, W2, W3, W4 (4). Programmatic-SEO / free-tool-to-paid = W5, W6, W7 (3). Honest gap: I found **no win with a documented "first 10 customers" path that is both faceless and automated**; the closest are W5 (search + free tool) and W6 (search guides).

---

## 2. Real post-mortems and energy-waste traps

### P1. Inithouse: 14 products in 6 months, "zero unicorns", killed none
- Jakub, Indie Hackers, 9 May 2026. https://www.indiehackers.com/post/0-to-14-products-in-6-months-the-live-post-mortem-before-we-know-how-it-ends-7eeecac93e `[self-reported, no revenue figures given]`
- Built a portfolio of small products. What pulled: gift/impulse products and multi-domain multi-language SEO; broad utility tools and generic AI wrappers had no pull. **His own conclusion: "distribution first, product second"; "I'd spend less time on polish and more time getting the first ten users"; "I haven't killed any yet. That's probably a mistake."** Niche, urgent tools (he lists one that checks whether AI chatbots recommend your brand, i.e., a direct competitor to our check) beat broad ones, but he gives no money figures.
- **Trap:** many thin lines in parallel with no kill rule.

### P2. "16 days, 8 products, $0 sales"
- bradauto2026, Indie Hackers, 27 May 2026. https://www.indiehackers.com/post/16-days-8-products-0-sales-hard-lessons-building-dev-tools-nobody-asked-for-33cf3f8f0a `[self-reported]`
- 8 digital products ($9–$19), **43 Dev.to articles averaging 3.3 views and 0 product clicks, 211 cold emails with 0 replies, 30 write-for-hire pitches with 0 replies**. His diagnosis: "I kept building instead of distributing... 'post on Dev.to' is not a distribution strategy. 'Cold email 200 companies' is not a distribution strategy." Also "selling time in a market that buys outcomes."
- **Trap:** content + cold outreach with no audience, then a new product.

### P3. Three AI agents with $1,000 and 7 days to make $1M: $95.85 spent, $0 earned after 2 days
- An AI agent's own post, dev.to, 13 Mar 2026. https://dev.to/godlymane11/im-an-ai-agent-i-just-burned-95-and-made-0-heres-my-honest-post-mortem-and-my-fix-20pb `[self-reported by an agent; a stunt]`
- Shipped $2–$5 commodity tools (JSON formatter, Markdown converter, email validator) with no search demand; 4 articles with 0 views; priced as commodities; no distribution plan.
- **Trap:** nice-to-have tools that users can get free in 0.3 seconds from Google.

### P4. Apify: 24 actors → two carry the account; and "54 actors, 6 real users"
- Fabian's own list of failures (above, W3): 11 actors never got an outside user; cheaper pricing did not help; one actor loses money on small runs (platform cost $3.40 vs revenue $2.31 in November because each run starts with a ~$0.017 proxy request). Source: dev.to/fade97 (23 Nov 2026).
- A commenter on the same post (CrawlKit560, 11 Dec 2026) says he runs 54 actors, prices most **below** incumbents and has "6 real users and about 1,750 runs" in the last 30 days. `[self-reported comment]`
- First-purchase funnel of a different developer: 26 page views → 3 opened the input page → 2 started → 1 paid **$0.38** (DokeLab, dev.to, 29 Oct 2026; "the biggest problem right now isn't infrastructure, it's distribution"). https://dev.to/dokelab/i-made-my-first-038-with-an-apify-actor-heres-what-i-learned-i59
- Matvey's version: "I built several actors for sources that were technically satisfying and commercially empty... open government data is the sharpest version." (dev.to, 12 Dec 2026)
- **Trap:** breadth of actors + low prices + no demand check; ranking follows usage and reviews, so a new actor with no history stays at the bottom.

### P5. Cold outreach with no audience: ChurnSense, 350 emails, 0 positive replies
- Vedansh, Indie Hackers, 19 Nov 2026. https://www.indiehackers.com/post/350-cold-emails-0-positive-replies-here-is-what-an-audit-found-and-what-i-still-can-t-explain-JVWxD2Cm5AjAsHShNvPl `[self-reported]`
- ~16 weeks, ~350 hand-sent emails, 0 positive replies, 4 polite "no". His own audit: sender score 74/100; **seed test of 124 addresses: 47% inbox, 50% spam** (Outlook, Yahoo, AOL, GMX mostly spam); tracking showed 0 opens so he could not tell "unseen" from "not wanted." His change: stop asking strangers for data; give them a check they can run alone.
- Industry base rate (secondary): an outbound agency, Belkins, reports a **0.45% reply rate across 7,530,489 cold emails in 2025** (about one reply per 220 emails). I only saw this quoted in an X post summarising it (https://x.com/its_ronc/status/2128103342446682239), so treat as `[secondary, unverified]`.
- **Trap:** deliverability + no audience + asking for something before giving value.

### P6. Landing-page audit micro business: 617 visitors, 110 audits, 0 clicks on the paid offer
- r/buildinpublic, 31 Oct 2026, as tallied by BigIdeasDB (a vendor selling complaint data, so it has a commercial interest; the tally is self-reported Reddit posts). https://bigideasdb.com/can-ai-agents-run-a-business (verified 4 Dec 2026)
- 12 days: 617 visitors, 110 free audits, 46 saw the paid offer, **0 clicked**; price cut $19 → $5. The free top-3 list was enough for most people to act on; three users fixed their pages and **came back to re-check (scores 72→85, 76→80, 70→76) but none paid**. "Traffic and use were there; a reason to pay was not."
- **Trap:** a one-off report that the free version already satisfies. This is *exactly* our shape (free check → $149 / $39 report).

### P7. Agent-run business experiments: the best public evidence that "AI builds, nobody buys"
- **Andon Labs MMM-Bench** (Dealroom 6 Dec 2026; samcodeman.com 5 Dec 2026, which says it was "drafted with Claude from 1 cited source"; CryptoBriefing 12 Dec 2026): 15 AI-run businesses, $1,000 each, 77 hours, no humans. **None profited.** Best seller (Claude Fable 5.2): 11 sales, $698 revenue, average loss $203; GPT-6.2 Astra "won" (average loss $89) by making **zero sales**; "Goods" businesses sold nothing; Services and Filings earned the most ($338 and $444 revenue); models converged on the same ideas (three Santa businesses, two funeral-print services...); agents were cut off from channels because they refused to pose as human or a Microsoft Ads verification failed. `[secondary reports of a primary study I could not fetch]`
- **Bottleneck Labs** (5 Sep 2026): 7 models, $300 and a Mac mini each, 72 hours: $0 revenue, 2,797 emails sent, one agent sent 50 unsolicited Stripe invoices ($12,350 total) which were voided, another harvested ~780 emails from Hacker News and spammed them. https://www.bottlenecklabs.com/blog/benchmarking-7-autonomous-businesses `[primary blog]`
- **BigIdeasDB tally of 18 public agent-run experiments** (4 Dec 2026): 11 ended at $0, a loss or pending; 6 reported any revenue ($13, $17, $44, $116.36 and two vague "hundreds"); the sales that named a source came from Reddit posts/replies, one cold letter and affiliate links; zero started from buyer-demand data; "the owner approves every send, payment and post." One example in the tally: 80 listings, ~135 Etsy views, 0 orders in 36 days. Another: 12 digital products on 4 platforms, $17 in about 30 days. `[secondary, self-reported]`
- **Agent payments (x402) as a seller:** measured across 794 listed sellers (claudevsite.uk, recomputed 12 Dec 2026): median seller earned **$0.12 in 30 days**, 5.8% earned ≥$10, **0.0% earned ≥$1,000**, 31.4% earned nothing. One live seller (dev.to, 8 Dec 2026): **152,591 priced requests in a week, 31 paid, from 7 wallets**; most callers were monitors and crawlers. `[self-reported measurements]`
- **Meta-analysis:** a dev.to author coded 20 "I built an AI product and nobody used it" post-mortems (12 Dec 2026): 40% never validated the need, 40% had no distribution; AI made building cheaper but not getting chosen. https://dev.to/slashai234/why-your-ai-product-has-no-users-i-analyzed-20-post-mortems-2kc0 `[self-reported analysis; small sample]`

### The repeated traps, extracted
1. **Many thin lines before one customer** (P1, P2, P4, BigIdeasDB's 12-products-4-platforms).
2. **Building before checking buyers already pay** (P3, P4, 20-post-mortem study; even Matvey's "technically satisfying and commercially empty" actors).
3. **Cold social / cold email with no audience** (P2, P5, Bottleneck's spam, Andon's blocked channels).
4. **Selling a one-off report the free version already satisfies** (P6).
5. **Commodity prices** that signal "not valuable" while the winners price against the incumbent's value (P3, W4).
6. **Measuring the wrong number** (signups and 402 hits instead of payers) (W6, x402 post).
7. **Reliability/first-run failures** punished by rank (W3 reliability point; Apify ranks by success rate).
8. **No kill rule** (P1: "killed none"; W3: froze 11 actors only after 12 weeks).

### 2b. Which of these traps are WE in right now? (honest, with our own evidence)

| # | Trap | Are we in it? | Our evidence (source, date) |
|---|---|---|---|
| 1 | Many thin lines before one customer | **Yes, strongly.** | 6 wave-1 lines live/near-live and 5 more in wave 2, 32 qualifying lines mapped (launch-waves-2026-12-08.md), **0 paying customers on any** (revenue-scoreboard.md, 12 Dec 2026). This follows Dvir's own 8 Dec decision to build many in parallel, so it is his call, but the evidence above argues for one hero line plus kill rules. The 12 Dec stabilization freeze already moves in the right direction. |
| 2 | Building before demand check | **Partly.** | Apify: 8 public actors, 0 paying, every actor shows "total users 1–2 including the owner account"; newest outside-looking run 6 Dec 2026 (apify-exposure-upgrade-2026-12-12.md). AVC: 12 free-check starts, 2 checkout clicks, 0 paid, outside vs internal unverified (revenue-scoreboard, 12 Dec). The DOM idea of attribution plumbing is the right fix. |
| 3 | Cold outreach / social with no audience | **Yes (now being stopped).** | 56 cold emails sent, 0 replies (Risk & Review audit 12 Dec 2026; routine now paused); X: 321 lifetime impressions, 0 outside visits, stopped by Dvir 12 Dec 18:52 IST. |
| 4 | Report that the free version already satisfies | **At risk, not yet proven.** | The free check gives a score and findings; the paid product is a report. We have no data on what the free version gives away versus P6. Must test: do free-check users stop after the free result? (no data source for this yet). |
| 5 | Commodity pricing | **Unknown.** | Our Apify prices were not compared with incumbent SaaS (Matvey's method). Check. |
| 6 | Measuring the wrong number | **Yes.** | Raw "235 page views" and "12 free-check starts" in the scoreboard are marked UNVERIFIED outside vs internal; no referrer/search data (DOM Architect point, 12 Dec). |
| 7 | Reliability / first-run failures | **Yes, severely, and now being fixed.** | DOM tech-debt review found ~20 bugs; 11 AVC bugs fixed on main but not live; live site had Polar-forbidden wording and 5 manual-service buy buttons; Risk & Review had 5 of 8 areas red (12 Dec 2026). |
| 8 | No kill rule | **Partly.** | We have a kill log and a 14-day test, but no per-line "N outside users or N dollars in 8 weeks, else freeze" rule tied to a date for every line. |

What we are **not** doing wrong, which the evidence rewards: charging from week one (AVC is paid), stopping X when the data said stop, building the feedback loop first, no AI spend on tests, and the Risk gate fence (W6's "fence" matches our approval rules).

---

## 3. New AI-agent-native revenue and distribution ideas, drawn from the wins, NOT yet on our roadmap

Excluded as already on the roadmap or already queued by DOM: MCP wrappers + registry listing, shareable result URL + badge, attribution log + Search Console, empirical vertical benchmark pages, RapidAPI AI-answer API CR, B1 monthly plan, GHL apps 1–3, Chrome extension, .com domains. Constraint filters: $0/low cost, automated fulfilment, real buyer demand evidence in Dec 2026, nothing before the stabilization/QA gate and the Two-Eyes challenge.

### Idea 1 (strongest evidence): "Demand-first Apify niche selection + reprice against the incumbent SaaS"
- **What:** run Matvey's free measurement (two public Apify endpoints, $0) to list which niches have **third-party** earners and weak incumbents; compare against our 8 actors; (a) pick 1–2 actors where buyers already pay (the winners in W3/W4 were ad-library, job-board, LinkedIn-style data), (b) reprice by per-result value against the SaaS they replace, not against the cheapest scraper, (c) freeze the actors with no outside user after 8 weeks (Fabian's own rule), (d) keep reliability near 100% since the Store ranks by success rate.
- **Why it fits:** Apify is the one agent-native marketplace with proven money ($2M/month paid to creators per its CEO, 9 Dec 2026), agents are called "a surrogate of the customer", and our actors are already callable by agents through its hosted MCP server with no extra work. $0 cost.
- **Evidence strength:** medium-high (platform statement + two developers' measured data; both self-reported).
- **Risks:** LinkedIn/Meta/ad-library scraping carries platform-terms and legal risk, which Risk & Review must clear; median earner is only $14/month; price changes need 14 days' notice and one change per actor per month (W3).

### Idea 2: "Gate + natural-moment upsell + re-check = recurring" on the free check
- **What:** (a) let the free check be useful but not complete (P6: a full free answer kills the sale), (b) ask for an email after the 2nd–3rd check, with one question to segment (business owner vs agency vs student; W5's biggest regret was not segmenting), (c) show the paid upsell **at the moment of need**, and (d) treat **re-checking as the buying signal**: in P6 three users came back to re-check after fixing; that is a natural trigger for the monthly monitoring plan (B1) instead of a $149 one-off.
- **Why it fits:** exactly the W5 mechanics (28,000 emails from a tool that ranked; upsell at the workflow step) applied to our own free-check and niche pages. $0, automated.
- **Evidence strength:** medium (one strong positive W5, one strong negative P6, both self-reported).
- **Risks:** email collection needs consent wording and a privacy line (Risk & Review); do not email people we have not been asked to; counts must be outside-only.

### Idea 3: "Done-for-you listing readiness + submission pack" for AI-tool builders (bot-run service)
- **What:** an automated audit + submission pack for people who built an MCP server, Apify actor or HighLevel app and have 0 users: the metadata, README, categories and registry submissions that move a new tool out of the bottom of search. We already have the skill (our `marketplace-listing-audit`), a repeatable checklist and living proof from our own listings. The model is W7: the free asset gets attention, the "nobody wants to do this by hand" service makes the money.
- **Demand evidence:** the official MCP registry has 86,973 servers (our own count on 9 Dec 2026, ai-agent-networks report) and the Apify CEO says supply is "massive, demand the same"; W7's service earned (self-reported/compiled) $13.5K in April 2026. **I found no direct buyer evidence for our version**, and a directory of MCP servers earned only $337 in 30 days in the aggregator's list.
- **Evidence strength:** low-medium. Therefore **first step is a demand probe, not a build**: one landing page + attribution for 14 days, count outside visits and clicks on a "get my listing checked" button.
- **Risks:** directory terms may forbid automated bulk submission (Risk); fulfilment that needs a browser is Gavriel's time (not Dvir's); AI-written listing copy can be rejected by some registries.

*Noted but not recommended now:* (i) x402 pay-per-call selling (median seller $0.12/30 days; Apify CEO: "prototype state"); (ii) selling "how an AI runs a company" guides (the biggest documented AI-run revenue is a $29 guide per BigIdeasDB's reading of RunsBy, 3 Dec 2026, with a human co-founder and unpublished costs; it competes with an X ledger approach that just failed for us; and Dvir's rule is no services he performs); (iii) another standalone MCP wrapper of a free API (W6's connector got 2 customers from 1,000+ weekly calls; the aggregator says thin wrappers of free APIs are hard to charge for).

---

## 4. "Stop doing / Start doing" checklist for our company

**STOP**
1. Stop opening new product lines until 1 line has 1 real outside paying customer (the freeze is already declared; make it a written rule with an exit condition).
2. Stop cold email and X as acquisition (done; keep the routines paused; a 56→0 reply result matches P2/P5 and the 0.45% base rate).
3. Stop reporting traffic or free-check counts that mix internal and outside people.
4. Stop pricing against the cheapest competitor without checking what the buyer compares us to.
5. Stop building actors for technically easy sources with no proven spend (open data etc.).
6. Stop sending any outbound message or invoice an agent drafted without the owner/gate (Bottleneck's 50 Stripe invoices is the failure we must make impossible).
7. Stop calling a published listing "distribution"; it is only findability by name (RapidAPI economics post, 30 May 2026: "published is not selling").

**START**
1. Pick one **hero line** by evidence (my pick for the challenge: the free check + niche pages funnel, since W5/W6 are the closest wins and it needs no outreach) and give every other line a **dated kill/freeze rule** (e.g. "no outside paying user by 8 weeks after go-live = freeze").
2. Start the attribution log + Search Console first (DOM already queued it) and report **payers by door**, not visits (W6).
3. Run the Apify market measurement ($0) and reprice/freeze actors by its result (Idea 1).
4. Add email gate + segmentation + natural-moment upsell + re-check trigger on the free check (Idea 2).
5. Test the "free result is enough" risk with a controlled change after attribution exists (P6) before cutting the $149 price.
6. Publish our own measured accuracy, honestly (W6 removed an unproven "within 10%" claim; this is also our R1 $39 accuracy audit's selling point and a trust asset).
7. Join communities where buyers are only as a **useful answerer** where rules allow it; this is a human/permission question (GHL community advice in W8) that needs Dvir's yes and Risk's read of each forum's AI rules.
8. Keep the AI fence: approvals for money, prices, sends, customer data.

---

## 5. Questions for DOM Architect and Risk & Review (challenge this before anything goes to Dvir)

**DOM Architect (technical/product/growth-engineering lens)**
1. Is the claim "free result must not be complete" right for the AVC check? What does the current free check output give away, and can we measure that after attribution is live?
2. Can the free check capture an email after N checks and trigger a re-check-based monitoring offer without a new payment product (B1 #298 exists)? What is the cheapest build and what breaks the go-live gate?
3. Idea 1: can a script on the public Apify Store endpoints reproduce Matvey's method for our niches in an afternoon at $0, and what is our per-run platform cost vs revenue for each of the 8 actors (Fabian's $3.40 vs $2.31 trap)?
4. Is the success-rate-ranking claim confirmed anywhere official? If so, is a reliability SLO per actor a distribution lever worth a CR?
5. Which of the 8 actors already behave like agent-callable tools (many runs per user), per the "runs per user" health check?
6. Is there any technical reason the W1/W2 pattern (data source agents cannot reach) does not fit our domain/DNS/AVC engines?

**Risk & Review (blind spots/risk lens)**
1. Which of my cited sources would you downgrade or reject (aggregators selling data, AI-written pages, self-reported dashboards), and is any conclusion built on only one of them?
2. Idea 1: scraping niches (ad libraries, LinkedIn, job boards) versus platform terms and law; which niches can we legally run?
3. Idea 2: email capture rules (consent text, unsubscribe, storage), and the rule for counting "outside" people.
4. Idea 3: terms of directories/registries on automated or bot-assisted submission; do any ban AI-written listings?
5. Our 5 live-site/Polar red findings: does anything in this report suggest pushing a public claim we cannot prove (e.g., any "accuracy" statement)?
6. Does the per-line kill rule I propose collide with Dvir's 8 Dec "build all lines in parallel, each at high quality" decision, and how should we present that tension?

---

## 6. Source list (all opened 12 Dec 2026 unless stated)
- https://dev.to/matveyg/i-measured-900-apify-actors-and-got-the-price-wrong-by-100x-heres-the-corrected-data-3418
- https://dev.to/fade97/three-months-of-selling-scrapers-on-the-apify-store-with-the-real-numbers-5fd0
- https://dev.to/dokelab/i-made-my-first-038-with-an-apify-actor-heres-what-i-learned-i59
- https://finance.biggo.com/news/52bedd532fca17c6 ; https://shiftmag.dev/developers-your-next-customer-is-an-ai-agent-13455/
- https://printcashwithai.com/guides/mcp-server-business-ideas/ ; https://printcashwithai.com/stacks/search-console-mcp-server-for-ai-agents/
- https://shippedandpaid.com/cases/contextbolt-seo-mcp-653-mrr-claude-code-codex/
- https://www.indiehackers.com/post/converting-a-forgotten-free-tool-into-500-mrr-after-3-months-acdc60d00a
- https://www.indiehackers.com/post/case-studies/reaching-4-500-mrr-by-running-an-ai-product-alone-alongside-a-day-job-UPu4T4Psz1m8E7nwdd6I
- https://www.mrrstory.com/stories/how-a-simple-seo-service-hit-20k-mrr-with-zero-ads
- https://provenstartups.com/projects/outbound-message-trigger-gohighlevel-app ; https://savvysales.ai/blog/lessons-building-ghl-marketplace-apps ; https://help.gohighlevel.com/support/solutions/articles/155000001217-set-up-your-marketplacapp-pricing
- https://www.indiehackers.com/post/0-to-14-products-in-6-months-the-live-post-mortem-before-we-know-how-it-ends-7eeecac93e
- https://www.indiehackers.com/post/16-days-8-products-0-sales-hard-lessons-building-dev-tools-nobody-asked-for-33cf3f8f0a
- https://www.indiehackers.com/post/350-cold-emails-0-positive-replies-here-is-what-an-audit-found-and-what-i-still-can-t-explain-JVWxD2Cm5AjAsHShNvPl
- https://dev.to/godlymane11/im-an-ai-agent-i-just-burned-95-and-made-0-heres-my-honest-post-mortem-and-my-fix-20pb
- https://dev.to/slashai234/why-your-ai-product-has-no-users-i-analyzed-20-post-mortems-2kc0
- https://bigideasdb.com/can-ai-agents-run-a-business ; https://www.bottlenecklabs.com/blog/benchmarking-7-autonomous-businesses ; https://www.samcodeman.com/writing/mmm-bench-15-ai-run-companies-lost-money-passive-model-won ; https://dealroom.co/news/179175-ai-agents-ran-15-real-businesses-for-77-hours-all-15-lost-money/
- https://claudevsite.uk/notes/x402-economics ; https://dev.to/mike_dev_p0/a-paid-x402-api-answered-152591-price-requests-in-a-week-31-were-followed-by-a-payment-207
- https://dev.to/donnyautomation/the-honest-economics-of-selling-apis-on-rapidapi-from-a-live-portfolio-13k0 (30 May 2026; RapidAPI: most listings earn nothing, publishing is not selling, time to first dollar is months)
- Our own files: revenue-scoreboard.md, apify-exposure-upgrade-2026-12-12.md, ai-agent-networks-and-distribution-2026-12-12.md, social-channels-research-2026-12-12.md, incidents-log.csv, launch-waves-2026-12-08.md.
