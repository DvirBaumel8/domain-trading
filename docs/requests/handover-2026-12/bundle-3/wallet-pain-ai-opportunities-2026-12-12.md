> Public-repo copy, 26 Dec 2026: private personal details were redacted and marked [redacted: private detail]. Every source link, price and grade is unchanged.

# Wallet-pain × AI-edge opportunity hunt (12 Dec 2026, Asia/Jerusalem)

Author: Gavriel (research only: read-only web, $0 AI spend, nothing built, nothing signed up, nothing published).
Status: **DRAFT. Not for Dvir yet.** Under the Two-Eyes rule (t2188u) DOM Architect + Risk & Review must challenge it first (blind-spot list in section 7).
Evidence rule: every number has a URL + the date I opened it (all opened 2026-12-12 unless another date is shown), or says "(estimate)". "Vendor claim" = a seller's own marketing number, not independent.
Scope note: another run covers ADA/WCAG/GDPR/website-lawsuit-exposure scanners in detail. I cross-reference that bucket in section 8 and do not repeat it.
Read first: INDEX.md, knowledge/kill-log.md, knowledge/platform-terms.md, digital-products/money-map-2026-12-08.md (so nothing here repeats a killed idea).

---

## 0. Bottom line (read this if nothing else)

1. **The wallet pain is real in every bucket, but almost every obvious product is already served by free or cheap tools.** Merchant-Center checkers, Stripe/Paddle approval checkers, checkout monitors, affiliate-link checkers, MCP security scanners, agent-readiness scanners and SLA-credit tools all exist today (links in section 3). "Pain" alone is not an edge.
2. **New hard finding about Apify (our main built-in-buyer shop): "check / monitor / audit / compliance" actors barely get used.** In a 373-actor sample of the public Apify Store API (12 Dec), the 163 actors whose names say monitor/audit/check/validator/compliance/scan/alert/verify/policy/risk/health had a **median of 3 users in the last 30 days; 63% had fewer than 10; only 11% had 100 or more**. The 140 scraper/crawler-named actors had a **median of 50; 21% under 10; 37% at 100+**. The only "check" actors with real traffic are lead-list hygiene (email and phone verifiers: top one 3,512 users/30 days at $0.00089 per email). Method in section 2.
3. **Our own Apify actors confirm it:** all 8 of looped_kite's actors show 0-1 users in 30 days and 1-2 users all time (Apify Store API, 12 Dec; may include our own test runs). The "DNS / email-auth checker" niche has 12+ near-identical actors from different publishers, each with about 1 user/30 days. **Recommendation: no more Apify check/monitor actors; Apify is for data-extraction primitives.**
4. **Only one idea combines a verified paying channel, a wallet-pain with numbers, and a deterministic ($0 AI) core: a "silent lead-leak auditor" for HighLevel agencies** (extends the planned Domain & Site Health app). I read HighLevel's official app review guidelines today: **no ban on AI-generated code appears** (the 12 Dec copy has no line mentioning AI/generated/vibe/no-code). It does require developer-identity verification, direct support with a first reply within 24 h, a Loom demo and, at its discretion, legal documents. Demand evidence is still vendor-grade (section 5.1), so it is "build candidate after the stabilization gate", not "go".
5. **Top 4 (all conditional, ranked):** (1) HighLevel silent lead-leak auditor, (2) platform Policy-Change Radar (built for our own use first), (3) agent-callable Vendor/Payee Domain Trust Check, (4) a time-boxed payment-rail pre-flight for Lemon Squeezy refugees (deadline 31 Mar 2027). None is bigger than a $0 demand test until it clears DOM + QA + Risk & Review.
6. **Nothing here needs Dvir's time.** Nothing is queued for approval. The go-live gate and stabilization queue come first; this report only ranks what rolls in behind them.

---

## 1. Scoring rubric

Each criterion 1-5 (5 best). Total /25.

| Criterion | 1 | 3 | 5 |
|---|---|---|---|
| **Wallet-Pain Severity** | nuisance | recurring cost or lost deals, buyer can quantify | fines, frozen funds or lost revenue measured in the buyer's own dashboard |
| **AI / automation 10x edge** | a human does it as fast | automation helps but data/tools are commodity | needs reading many logs/pages/policies; a bot does it in seconds for ~$0 |
| **Built-in buyer distribution** | buyers must be found by us (cold, SEO from zero) | listed where buyers browse but not searching our topic | buyers search for this exact thing inside the marketplace |
| **Legal / Polar safety** | needs licences, regulated advice, or human service | fine with disclaimers and care | public data or the customer's own data, digital deliverable, no advice |
| **Zero-human-ops** | needs Dvir or a person weekly | bots run it, with some manual review | bots run everything incl. support |

Thresholds: **>= 20** build candidate (after gate), **16-19** conditional / $0 test only, **< 16** skip.
Kill rule (from kill-log lesson 1): **a free incumbent that gives the same output, and we have no data edge = SKIP whatever the score.**
Separate evidence grade: **A** = independent figure + working link, **B** = vendor claim or single source, **C** = my estimate.

---

## 2. Method for the Apify demand test (so DOM can re-run it)

- Source: Apify public Store API, https://api.apify.com/v2/store?search=<term>&limit=20&offset=0 and &offset=20, called 12 Dec 2026 (~20:30 IST). Field read: `stats.totalUsers30Days`.
- 20 search terms: compliance, monitor, audit, checker, validator, policy, alert, scanner, risk, verification, uptime, price monitor, security, tracker, recall, sanctions, privacy, accessibility, broken links, health check. 40 results each, de-duplicated = 373 actors.
- "Check-type" = name matches monitor|audit|check|valid|complian|scan|alert|watch|verif|policy|risk|sanction|health|uptime (163 actors). "Scraper-type" = name matches scrap|crawler|extract (140 actors).
- Caveats: keyword-search sample, not the whole Store; user counts can include the publisher's own tests; price fields differ per actor. Direction is large enough that I treat it as reliable; exact percentages are indicative.
- Spot checks (same API, 12 Dec): CPSC recall scrapers 1-2 users/30d; OFAC sanctions screeners 0-2; MAP-violation monitors 0-2; checkout monitors 0-2; SSL expiry monitors 0-4; SAM.gov scrapers 1-50 (best 50); government-tender scrapers 8-30; FDA warning letters 3; llms.txt / AI-crawler / GEO audit 1-28; "typosquat" actors 1-5. By contrast: apify/rag-web-browser 16,395, apify/web-search 23,115, email verifier 3,512, Google Ads Transparency scraper 1,543, eBay sold listings 1,413, Keepa 1,106, google-ai-overviews-scraper 272, hyperbach/ai-search-answers 479 ($0.01-0.017 per answer).

---

## 3. Shortlist: 16 evaluated ideas

Scores are W/E/D/L/Z = Wallet-pain / AI edge / Distribution / Legal-Polar / Zero-ops.

| # | Idea (bucket) | W/E/D/L/Z = total | Evidence (URL, date) | Verdict |
|---|---|---|---|---|
| 1 | **GHL silent lead-leak auditor** (B2, extends App 3) | 5/4/4/4/3 = **20** | Vendor audit of 114 agency accounts: 98 dropped 30-60% of leads silently; 41 had Facebook lead forms not reaching the CRM; 67% had carrier-filtered SMS errors 30007/30034 (vendor claim, sells fixes): https://hiregohighleveldeveloper.com/blog/we-audited-100-agency-gohighlevel-accounts-in-2026/ ; people pay humans to fix it: Fiverr gig "fix gohighlevel workflows missed leads" (search result 12 Dec); HL review guidelines read: https://marketplace.gohighlevel.com/docs/oauth/AppReviewGuidelines.md | **PASS to deep dive (#1)**, conditional on API spike |
| 2 | **Platform Policy-Change Radar**, agent-callable (B1/B6) | 3/4/3/4/5 = **19** | Pain felt by us (Polar AUP dated 1 Oct 2026; platform-terms.md). Generic monitors exist: https://termguard.app/ , https://managevendors.io/ , https://visualping.io/compliance-monitoring . Agent-native ad-policy MCP already exists: https://github.com/auditsocials/auditsocials-compliance-mcp | **PASS (#2), internal-first** |
| 3 | **Vendor / payee domain trust check** (agent-callable pre-pay) (B6, B5) | 4/3/3/4/5 = **19** | FBI IC3 2025: BEC $3,046,598,558 over 24,768 complaints (secondary report of IC3: https://rexxfield.com/bec-by-the-numbers-2025-ic3-report/ ; total losses ~$20.877B: https://pegahukuk.com/fbi-ic3-2025-internet-crime-report-statistics/). Competitors: Apify "Website Due Diligence" $30/1,000 checks (https://apify.com/tudorlane/website-due-diligence/pricing), https://geckoadvisor.com/api-access , https://ismalicious.com/threat-intel/domain | **PASS (#3), low confidence** (demand for the tool is unproven, section 5.3) |
| 4 | **Payment-rail pre-flight, Lemon Squeezy-sunset wedge** (B1) | 4/2/3/4/4 = **17** | LS stops processing 31 Mar 2027, no extensions, start by mid-Jan: https://docs.lemonsqueezy.com/migration/faq ; rejection pain: "Polar rejected my SaaS over two words" (https://audeza.com/guides/polar-rejection-teardown, title seen in search 12 Dec, page itself returned an error), Paddle rejection guides https://paas.build/paddle-account-rejected (2026-07-07). Free rivals: https://paychacha.com/stripe , https://firsto.co/blog/saas-legal-pages-stripe-polar-paddle-approval-checklist , https://www.hunted.space/product/payment-approval-checker | **CONDITIONAL (#4), $0 test only** |
| 5 | Merchant Center / Google Ads suspension scanner (B1) | 4/2/2/4/4 = 16 | 24.9M advertiser accounts suspended in 2025 (Google figure quoted by StubGroup, page updated 5 Nov 2026); Merchant Center suspensions 5-10M (StubGroup *estimate*): https://stubgroup.com/blog/the-state-of-google-ads-suspensions/ . **Crowded:** StoreVerifier free / $39 / $399 https://storeverifier.com/pricing ; GMCSuspension $99, 2,400+ audits (press release 2026-03-23) https://digitalmarketreports.com/news/64036/gmcsuspensioncom-launches-automated-audit-tool-for-google-merchant-center-suspensions/ ; StubGroup free scanner https://stubgroup.com/resources/google-ads-suspensions/ ; AdNabu, ShieldKit, Certanza, GMCCheck, Merchant Clock (named on StoreVerifier's page) | **SKIP** (kill rule: free + $39 incumbents, no data edge) |
| 6 | Money-path monitors: checkout, affiliate links, pixels, SSL (B2) | 3/2/1/5/4 = 15 | Free/cheap rivals: https://checkoutmonitor.app/pricing/ (free tier), https://pathcanary.com/use-cases/ecommerce , https://www.flyn.to/affiliate-link-checker (free), https://afterlink.io/ , https://affilytics.io/ (MCP). Apify demand: checkout/ssl/funnel monitors 0-2 users/30d (section 2) | **SKIP** |
| 7 | SLA-credit recovery for cloud outages (B3) | 3/4/1/2/2 = 12 | AWS EC2 credit is 10% (99.0-99.99%) or 30% (95-99%) of that service's monthly bill, applied against future payments: https://aws.amazon.com/compute/sla/ . Rival: https://nextsignal.io/ . Needs customer cloud credentials or logs, so trust + "Zero-ops" fail | **SKIP** |
| 8 | Grants / tenders / government-bid feed (B3) | 2/3/2/5/3 = 15 | Apify SAM.gov scrapers 1-50 users/30d; tender scrapers 8-30 (section 2). Israeli tenders already killed 29 Nov (kill-log, 7+ rivals incl. free openbids.co.il) | **SKIP** |
| 9 | FBA / WFS reimbursement finder (B4) | 4/3/2/2/2 = 13 | Rival $29/mo, no commission on recovered cash, Amazon cap $5,000/unit: https://crazyvendor.io/blog/amazon-fba-reimbursement-guide . Needs seller-account authorisation and Amazon app approval | **SKIP** |
| 10 | Amazon IP-complaint / trademark pre-check (B4) | 4/3/2/2/3 = 14 | Free lookup with 45k+ extension users (vendor claim): https://www.sellerassistant.app/free-tools/ip-alert-lookup/ ; our USPTO route needs Dvir's account (kill-log 27 Nov) | **SKIP** |
| 11 | MCP-server security scanner (B5) | 3/3/2/5/5 = 18 | Free open source leaders: Snyk Agent Scan, Cisco MCP Scanner (https://www.digitalapi.ai/blogs/best-mcp-security-tools , 2026-12-11); also https://mcpprobe.tech/ , https://mcpsweep.com/ . Paid MCP listings do not pay (kill-log 27 Nov) | **SKIP** (kill rule) |
| 12 | Agent-readiness / llms.txt / checkout-readiness checker (B5) | 2/2/2/5/5 = 16 | Five free scanners: https://agent-ready.dev/ , https://llms-txt.io/agent-readiness , https://agentgrade.com/ , https://agentsready.dev/ , https://www.agentready.market/best/agent-readiness-tools . llms.txt generator already killed 26 Nov | **SKIP** |
| 13 | AI-agent cost-runaway monitor (B5) | 4/3/1/5/3 = 16 | Many guides/tools (e.g. https://thealpha.ai/ai-agent-cost-control/); needs SDK/key integration, so no marketplace discovery | **SKIP** |
| 14 | AI-citation 404 finder: broken URLs AI engines send people to (B2/B5) | 2/3/2/5/4 = 16 | Only ~0.8-0.9% of cited/visited URLs: 36 of 4,053 ChatGPT visits (vendor logs, Sep-Oct 2026) https://www.lovedby.ai/blog/chatgpt-broken-links ; 0.8% of 2,098 cited URLs gone (2026-11-15) https://thetoolsverse.com/blog/ai-citations-do-cited-urls-still-load ; rival feature https://ayzeo.com/features/url-health | **SKIP** (pain too small) |
| 15 | E-invoice (XRechnung/Factur-X/Peppol) validator API (B3/B6) | 3/2/2/5/4 = 16 | Free validator + API from EUR 19: https://normapi.com/en/pricing ; three Apify validators at $2.60-4.00 per 1,000 (e.g. https://apify.com/lerider/einvoice-validator) | **SKIP** |
| 16 | SMB lookalike-domain / typosquat monitor (B6) | 4/3/2/4/4 = 17 | DoppelDown "from $0/mo" https://doppeldown.com/ ; Have I Been Squatted Pro $199.99/yr https://haveibeensquatted.com/pricing ; openSquat https://opensquat.com/ ; Apify dnstwist actor 5 users/30d | **SKIP** (could become a feature inside #3) |

---

## 4. Rejected buckets in one line each (details in section 6)
FBA refunds, SLA credits, grants/tenders: need credentials or have no buyers where we can list. Merchant Center scanners, checkout/affiliate monitors, MCP/agent-readiness scanners: free incumbents. AI-citation 404s: tiny pain. Apify as a home for any check-type tool: usage data above.

---

## 5. Deep dive: top 4

### 5.1 #1 HighLevel "Silent Lead-Leak Auditor" (score 20)

**Exact product.** A HighLevel marketplace app (white-label wording rule applies to the public listing; see wave2-product README) that an agency installs on a client account. A daily read-only job checks the places leads leak, and posts one plain report plus an alert via workflow/webhook:
- Facebook/Google lead-form field-mapping gaps (leads that never reach contacts).
- Outbound messages marked failed or carrier-filtered (codes 30007, 30034 named by the vendor audit), and unregistered-number sends.
- Workflows whose last step errored or that stopped firing; expired integration tokens.
- Sending-domain SPF/DKIM/DMARC state (already designed as App 3, Domain & Site Health).
- "Speed to first reply" per lead source (median minutes), flagged against a user-set limit.

**Why it fits the formula.** Wallet: vendor audit says 98 of 114 inspected agency sub-accounts were silently dropping 30-60% of inbound leads, and agencies lose clients over it (vendor claim, grade B). Evidence that people pay humans: Fiverr gig and several agency-blog "10 places it dies quietly" posts (search results 12 Dec). AI edge: reading logs across hundreds of sub-accounts nightly is trivial for a bot and unaffordable for a human freelancer. Buyers search inside the marketplace and already pay monthly there.

**Cost per run.** Deterministic rules: $0 AI. AI used only to turn findings into 3 plain sentences, once per changed finding, cached (estimate < $0.01 per account per day with a small model; to be measured by DOM, never tested with paid calls before a customer exists).

**Target buyer and price.** HighLevel agency owners / account managers. Price (estimate, anchored only on "agencies pay for fixes by hand"): $19-$49 per month per agency, per-account tiers. **No verified HighLevel app-price benchmarks today**: DOM's note that agencies "pay $5-$50/mo inside the marketplace" is not something I verified; first action is to read live marketplace listings (read-only).

**Distribution.** HighLevel App Marketplace search (built in). Note from today's read of the official guidelines (https://marketplace.gohighlevel.com/docs/oauth/AppReviewGuidelines.md): requires a business account, accurate non-misleading claims, a Loom demo, direct support with first response within 24 h, an uninstall flow that calls the Uninstall API, developer identity / domain ownership verification, and "may request additional legal documentation". HighLevel can delist after approval. **No AI-code clause found.**

**Automatic feedback loop.**
1. Every alert has "fixed / not an issue" buttons; "not an issue" counts per rule.
2. Next-day re-scan records "was it fixed within 7 days?" and the change in leaked-lead share per account (outcome metric).
3. Weekly job: rules with a false-positive rate above a set limit are auto-demoted to "info"; rules never acted on are flagged for removal; new rule ideas come from support tickets.
4. Funnel: installs, 7-day retention, uninstall reasons, support-ticket topics, all split into outside customers vs our own test sub-account.

**Blind spots for DOM and Risk & Review.**
- **API feasibility is unproven:** do HighLevel's public APIs expose message delivery error codes, form-mapping status, workflow execution errors? If not, the product shrinks to domain health + speed-to-reply. A 1-day read-only spike (docs only, no calls) decides it.
- **PII:** conversations contain end-customer data. Store counts and status codes only, never message bodies. Needs a privacy line in the listing and a retention limit.
- **Developer identity / entity:** guidelines mention identity verification and legal documents; [redacted: private detail]. Check what GCOS-57 already passed.
- **Overlap:** HighLevel already shipped AI A2P validation (kill-log 29 Nov) and may ship native workflow monitoring. Revisit only features it lacks.
- **Our own account:** support SLA (24 h) must be met by the bots under the written support policy.
- **Evidence is vendor-written.** Treat 30-60% as marketing until the first real customer's data confirms.

### 5.2 #2 Platform Policy-Change Radar (score 19), internal first

**Exact product.** A curated watcher over ~25 platform pages we depend on or that our customers depend on (Polar AUP and review checklist, Apify terms, RapidAPI, HighLevel review guidelines, Chrome Web Store policy, Google Ads/Merchant Center/Meta policy, Stripe/Paddle prohibited lists, Gemini/OpenAI terms). Hash each page nightly; on change, produce a section-level diff with a plain summary ("what changed, who is affected, what to do"). Delivered as a feed, email, and an MCP tool `policy_changes(platform, since)`.

**Why it fits.** Wallet: our own incidents (Polar AUP human-service wording, Gemini grounded-results terms, monday.com's AI-code ban found late) cost days; for sellers, one rule change can freeze payouts (Stripe holds of 90-120 days are reported by merchants: https://frozenfunds.org/guides/stripe-account-frozen.html , grade B). AI edge: nightly hash is free; the model is used only when a page changes, so cost scales with real changes, not with pages. Distribution: Apify actor + MCP listing is cheap, but see caveat.

**Demand evidence is weak (grade B/C).** Generic monitors exist (TermGuard, ManageVendors, Visualping; links in row 2). A curated, agent-callable feed with human-quality summaries is not what I found, but I did not find buyers asking for it either. **Therefore: build for ourselves first** (it replaces the manual platform-terms.md refresh and cuts a recurring incident class), then publish the same feed as a free MCP/Apify actor and measure whether outsiders use it. Kill if fewer than 10 outside users in 60 days.

**Cost per run.** Fetch + hash $0. Summary: AI only on change (estimate: ~25 pages x maybe 1-3 real changes/month, so a few cents/month; this is a customer-value call, not a test).

**Automatic feedback loop.**
1. Golden set: 5-10 known past policy changes (e.g. Polar AUP 1 Oct 2026); weekly self-test must detect 100% or the run fails loudly.
2. Every alert is tagged "acted on / not relevant" by a bot or a user; precision per platform reported weekly; low-precision pages get tighter section filters.
3. Incident link: any incident in incidents-log.csv that cites a platform rule is checked against the radar's history ("did we have it, and when?"); misses become new golden cases.

**Blind spots.** Terms of the watched sites themselves (fetching public policy pages is normal but each site's robots/terms must be read; some pages are JS-only). Summaries are "not legal advice" and must say so. Risk & Review to confirm that summarising Google/Gemini policy pages with an AI model is within those sites' terms (it is not Gemini grounded output, but not checked). Risk of becoming a generic Visualping clone: keep it curated and agent-callable or kill it.

### 5.3 #3 Vendor / Payee Domain Trust Check (score 19), low confidence

**Exact product.** An agent-callable API/MCP tool: input a domain (and optionally a company name), output a deterministic 0-100 risk score with every reason listed: domain age and registrar (public RDAP), MX/SPF/DKIM/DMARC state, lookalike distance against a small list of the buyer's known vendors, redirect chain, TLS certificate age, parked/for-sale status. For accountants, procurement agents and AI agents that are about to pay a new vendor.

**Wallet pain with a real number.** FBI IC3 2025: business email compromise losses $3,046,598,558 over 24,768 complaints (https://rexxfield.com/bec-by-the-numbers-2025-ic3-report/, 2026-04-21; total reported losses ~$20.877B, https://pegahukuk.com/fbi-ic3-2025-internet-crime-report-statistics/, 2026-10-20; both are secondary reports of the FBI report, grade A-/B). **Honest limit:** domain signals catch fake-domain and lookalike cases, not a compromised real mailbox, which is a large share of BEC. Do not claim it "prevents BEC".

**Market reality.** Rivals: $30 per 1,000 on Apify (https://apify.com/tudorlane/website-due-diligence/pricing, 2026-10-22), Gecko Advisor API, ismalicious, DomainTools. Apify whois/domain-age actors have 5-31 users/30 days. So **the idea is a cheap add-on to our DNS engine, not a standalone line**; reuse what the bulk-dns/domain-checkup actors already compute. Best home: RapidAPI + MCP registries (agent-callable), where discovery is by function name, not by compliance topic.

**Cost per run.** $0 AI (all deterministic). Network lookups only.

**Automatic feedback loop.** Monthly retro-scoring: take every domain scored in the last 90 days and check whether it later appears on public phishing/malware lists (the check itself uses free public lists, subject to their terms); compute hit rate by score bucket; auto-adjust weights to maximise that rate; publish the monthly accuracy line on the product page (honest number, even if poor). Users' "wrong verdict" clicks feed a review queue.

**Blind spots.** Whois/RDAP rate limits and privacy redaction; the score must not defame a legitimate business (wording "signals found", never "scam"; Risk to review); false positives hit small real vendors; competitive price floor makes revenue tiny unless it rides on an agent platform with real call volume (unproven; x402/agent-payment volume was tiny in the earlier distribution research).

### 5.4 #4 Payment-rail pre-flight, Lemon Squeezy-sunset wedge (score 17), time-boxed test

**Exact product.** A free scan + one-time $19-$29 report (price is an estimate) that checks a SaaS/digital-product landing site against the written review checklists of the rails an ex-Lemon-Squeezy seller can move to (Polar, Paddle, Stripe Managed Payments, Creem, Dodo), e.g. refund/terms/privacy pages, delivery proof, prohibited-wording hits, named-human/company details. We have first-hand data: platform-terms.md, polar-cleanup-checklist, the review we lived through.

**Timing evidence.** Lemon Squeezy: every active store must migrate by 31 Mar 2027, no extensions, start by mid-January (official FAQ https://docs.lemonsqueezy.com/migration/faq, opened 12 Dec). Several migration guides already rank (https://alidropship.com/lemon-squeezy-alternatives/ and others), so **SEO competition is real** and the free tools in row 4 exist.

**Why only conditional.** Free incumbents, small AI edge (rules, not intelligence), and Polar's own AUP forbids human services, so the report must be fully automated and claim no approval guarantee. The wedge works only if it is live before mid-January and measurably better on LS-migrant questions.

**$0 test.** One static comparison page + free scan built from existing code paths, live ~15 Jan 2027, measured with the CR-dist-1 attribution (outside visitors only). Kill after 30 days if < 20 outside scans.

**Automatic feedback loop.** Day-14 follow-up email to report buyers ("approved / rejected / still waiting, and why?"): outcomes join the scan's rule hits; rules that did not predict any rejection are down-weighted; rules that predicted rejections are promoted. Public scoreboard line: "rule hit-rate vs real outcomes, n = ...".

**Blind spots.** Anything that sounds like a promise of approval; copying other tools' checklists (use only the platforms' own published pages); Polar review of our own wording ("scan", "report" vs "we fix it for you"); sequencing behind the stabilization freeze (needs CR-avc-polar-compliance-and-cleanup deployed first).

---

## 6. What to skip and why

| Idea | Why it fails |
|---|---|
| Merchant Center / Google Ads suspension scanner (row 5) | StoreVerifier (free scan, $39 report), GMCSuspension ($99, 2,400+ audits), StubGroup (free scanner, sells recovery). Seven named rivals. We have no data they lack. |
| Checkout / affiliate-link / pixel / SSL monitors (6) | Free tiers everywhere; Apify has 0-4 users per such actor; Shopify median first-quarter app revenue $0 (money-map, https://shopthemedetector.com/blog/shopify-app-store-statistics/, not re-opened today). |
| SLA-credit recovery (7) | Credit is only 10-30% of one service's bill, applied as future credit, and needs customer cloud access; fails Zero-ops and trust. |
| Grants / tenders feeds (8) | Apify usage 1-50; Israeli tenders already killed; no built-in buyers. |
| FBA reimbursement (9) | $29/mo rivals with 0% commission; needs seller authorisation; legal risk on Amazon's terms. |
| Amazon IP/trademark pre-check (10) | Free 45k-user rival; needs USPTO account (kill-log). |
| MCP security scanner, agent-readiness, llms.txt (11-12) | Free open-source and free web scanners; paid MCP listings do not pay (kill-log). Selling to the agent economy needs the buyer to pay, and these buyers do not. |
| Agent cost-runaway monitor (13) | Needs SDK/key integration; no marketplace search behind it. |
| AI-citation 404 finder (14) | Only ~0.8-0.9% of cited URLs; Ayzeo already ships it as a feature. |
| E-invoice validator (15) | Free validator + API from EUR 19; three Apify rivals at $2.60-$4.00 per 1,000. |
| Typosquat monitor (16) | DoppelDown from $0, HIBS $199.99/yr, openSquat; only a feature inside #3. |
| "Provoke people then sue" (Dvir's aside, 12 Dec) | Not researched; already explained to Dvir (bad faith, costs, reputation). |
| Selling anything that uses Gemini grounded text | Terms forbid caching/syndicating grounded results (platform-terms.md section 2). Any AI-answer product must show our own computed stats only. |

---

## 7. Sharpest blind spots to challenge (for DOM Architect and Risk & Review)

DOM Architect:
1. HighLevel API spike: which delivery/error/form-mapping/workflow-run fields are readable with allowed scopes? Without them idea #1 shrinks to what App 3 already does.
2. Is my Apify sample method sound enough to stop all new check-type Apify actors? Re-run it from a clean script; add a "publisher-excluded" variant (our own tests).
3. Can the Policy-Change Radar share the fetch + diff code with the platform-terms refresh and the GitHub Actions monitors (CR-ops-github-actions-monitors) so it is one build, not three?
4. Where would a feedback-loop store live (outcomes table) so loops in 5.1-5.4 are measured by the same pipeline as the weekly QA report?
5. Sequencing: none of this enters a build before Round 1 stabilization, a clean docs/qa/<date>.md and Risk & Review CLEAR.

Risk & Review:
1. HighLevel: read the full developer terms (not only the review guidelines) for data-use, PII, and entity requirements; confirm [redacted: private detail] is acceptable.
2. Domain trust check: defamation and "not advice" wording; whether public phishing-list use for retro-scoring is permitted.
3. Policy radar: terms/robots of each watched page; summaries must not be presented as legal advice.
4. Rail pre-flight: Polar AUP fit (automated digital report only), no approval-guarantee language, no copying competitor checklists.
5. Evidence holes I could not close: HighLevel marketplace competitor list and price points; whether any "lead leak" app already exists there; IC3 figures only via secondary sites; the 98/114 audit is a seller's marketing; StubGroup's Merchant Center numbers are its own estimate; audeza.com and checkoutready.dev pages returned errors when fetched (only search-result titles seen); Chrome Web Store and RapidAPI were not re-measured today (earlier numbers: 38 paid extensions averaged $31/mo, https://hustle-weekly.beehiiv.com/p/hustle-weekly-9-paid-chrome-extensions-38-of-them-earned-31-a-month-not-the-180-first-claimed, opened today; RapidAPI economics from money-map 8 Dec, not re-opened).

---

## 8. Cross-reference: the parallel lawsuit-exposure bucket

The other run covers ADA/WCAG/GDPR website lawsuit-exposure scanners. Where my findings touch it: (a) the same "check-type actors get almost no Apify use" evidence applies to any scanner shipped there; (b) the Merchant-Center and payment-rail checkers (rows 5, 4) are the closest neighbours and already crowded, so a lawsuit-exposure scanner will face the same free-incumbent problem; (c) if it ships, its feedback loop should use the same "was it fixed / was there an outcome" pattern as 5.1 and 5.4.

---

## 9. What I did not do
No spend, no sign-ups, no posts, no calls to any customer or platform API beyond public read-only pages and the public Apify Store API. No CR filed, nothing staged for 21:05 IST. No message sent to Dvir: this stays behind the Two-Eyes challenge.

## 10. Proposed next steps (all queue-only, none needs Dvir now)
1. DOM Architect + Risk & Review challenge sections 5 and 7 (priority: after tonight's batch).
2. Docs-only HighLevel API spike (read-only) to decide #1.
3. Stop planning new Apify check/monitor actors; tell Product and Revenue (changes the 5-actor push list priority).
4. If #1 survives: draft a CR (file-cr skill) as "App 3 extension", behind the go-live gate.
5. Put #4's calendar date (live by ~15 Jan 2027) on the post-stabilization queue only if Dvir wants a deadline-driven test.
