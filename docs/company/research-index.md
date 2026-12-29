# Research and ideas index (kept for DOM)

Written 23 Dec 2026 by Gavriel for handover bundle 2; imported by DOM the same night. Purpose: so DOM does not research dead ends again and does not lose approved specs. The source files live on the Grok Bot machine under `/workspace/company/` and are **not** copied into the public repo; this index keeps the verdict, the date and the reason. Paths are relative to `/workspace/company/` unless they start with `docs/` or `ghl-` (repo).

Rule for any new idea: check the kill list below and the earlier verdicts first, and name the new evidence that changes a verdict (lesson from INC-2026-12-15-01).

**Graded evidence is in the repo:** `npm run knowledge` (`knowledge/README.md`), since 26 Dec 2026.

**Gavriel's income research of 8-12 Dec** (handover bundle 3, work order 4) is graded in `knowledge/0011-bundle3-income-2026-12-12.jsonl` (26 Dec 2026): 5 new questions (free check to paid, Apify check tools, agent channels, HighLevel search, Chrome extension income). DOM did not reopen those pages, so no row from them is better than "probable". On 26 Dec Gavriel's Checker reopened 6 of them (Apify search update, fade97, the free-tool Indie Hackers post, BigIdeasDB agents, Savvy Sales, HighLevel changelog) and confirmed all 6 word for word: their rows moved from "possible" to "probable" in `knowledge/0012-checks-2026-12-26.jsonl`. No question's answer changed.

**Trade check, work order 6 (26 Dec 2026), low certainty:** trade 1 (small dealers of used equipment, trailers, boats, motorcycles) and trade 2 (home bakers): **0 qualifying quotes each** in trade forums (Heavy Equipment Forums, TractorByNet, The Forestry Forum, DealerRefresh; The Fresh Loaf, Breadtopia). Several forums and open Facebook groups were closed to a visitor, so this is weak evidence, not a "no". Neither trade passes the gate in `options-map-2026-12-26.md` today. Bulk YouTube comment scans were not used as evidence (terms). Trades 3 to 6 add public store reviews of record apps as a source.

**Trade 3, pet groomers (work order 6, 26 Dec 2026), low certainty:** 9 different people in public App Store and Google Play reviews (2025-2026), all 9 reopened word for word by Gavriel's Checker. **Does not pass the gate:** 9 not 10, the pain is spread (fees, surprise charges, bugs, support, booking) rather than one record-keeping pain, and they switch between paid apps (MoeGo, DaySmart, Gingr, Groomer.io, GrooMore), not away from paper, so the leaders are not weak. Prices named: about $40-70 a month, $49 for reminders, a 3-5% payment fee refused.

**Trade check, work order 6, trade 4 (26 Dec 2026):** small livestock farms: 8 people, all reopened by Gavriel's Checker; 6 keep herd and calving records on paper, a pocket book, Excel or Google Sheets (NewAgTalk forum), and some left an app for them; 2 refuse a named price ($10 a month, $80 a year). **Nearest to the gate so far, not passed** (low to medium certainty); a follow-up for 2 more people and 1 more price is ordered after trades 5 and 6.

**Trades 5 and 6 (work order 6, 26 Dec 2026), low certainty:** auto locksmiths: 0 people (their apps sell key codes and lookups, not records; three forums closed). One-person contractors writing site reports: 3 people in App Store reviews, all reopened by Gavriel's Checker; 1 keeps job photos in phone albums, 1 refuses a $150 report fee and "may" type reports by hand, 1 leaves Spectora for Hive. Leaders (CompanyCam, Spectora, SafetyCulture, Procore, Fieldwire) are many and paid. **Neither passes. All 6 trades checked, none passes the gate;** trade 4 (livestock records) stays the nearest and its follow-up is the only open research toward a build.

**Trade 4 follow-up (work order 6, 26 Dec 2026), low to medium certainty:** 10 more livestock keepers (NewAgTalk 2, CattleToday 8), all reopened by Gavriel's Checker, all on paper or sheets: 16 of 18 people now share one pain (herd and calving records by hand). Google Play top 5 for "cattle records", "herd management", "goat records": small free-with-purchases apps, the biggest 1.65K reviews, some rated 3.2 and 2.5, so the leaders are weak (small rather than bad). Named prices still 2 ($10 a month and $80 a year, both refused), the gate needs 3. **Two of three gate parts pass; one price short.** Work order 6c looks for the third price only.

**Trade 4, work order 6c (26 Dec 2026), medium certainty:** the third price found and reopened by Gavriel's Checker: $15 paid for the premium upgrade of Cattle & Livestock Manager, a herd record app (Google Play review, 2026-09-28). Prices with an amount: 3 ($10 a month refused, $80 a year refused, $15 paid), all small. 0 more prices on the other CattleToday pages. **Trade 4 passes the gate, narrowly,** on one condition: CattleToday (8 of the 16 by-hand people) shows a Cloudflare challenge to plain `curl`, so Gavriel opens its three threads once in a normal browser as a visitor; if they do not open, those 8 come out and the gate fails again. Next: DOM's build plan, no code before it. **Condition met (26 Dec 2026, 22:32 IST):** Gavriel opened all 3 CattleToday threads in his own browser as a signed-out visitor (an automatic check cleared by itself, no box clicked); the 8 quotes stay. **Trade 4 passes the gate (medium certainty, narrow: small prices).**

**Shopify App Store test, work order 5 (26 Dec 2026), medium certainty for this sample:** about 137 listings and 1,781 recent 1 or 2 star reviews read as a visitor: **0 of 3** narrow jobs where a paid app has 10 merchants complaining of one same missing thing. Paid apps' bad reviews are mostly price rises, billing and support. The nearest clusters were in free apps (Shopify Bundles cannot publish bundles to Google, Facebook and other channels: 15 merchants; a barcode label app's print default: 9). 163 pages were rate limited and not read. **The cheap test failed: the Shopify app stays waiting**, no new evidence to reopen it.

**Paid-only check and job-board terms, work order 10 (26 Dec 2026):** RapidAPI Studio, seen by Gavriel: on all 3 public APIs Basic is $9 a month (50 requests), Pro $25, Ultra $75, Mega $150; **no $0 plan**, 0 outside subscribers (high certainty, first-hand). Job-board terms, 19 pages, all reopened by the Checker (medium-low certainty, not legal advice): **Lever** says published postings "may be scraped by third parties" (github.com/lever/postings-api, no date); **Greenhouse** board API needs no key to read, its terms are silent on outside readers (customer MSA binds customers only); **Ashby** says "We don't support tools that aggregate postings from our Job Postings API" (developers.ashbyhq.com/docs/integration-partners, about 11 Dec 2026). No page speaks of resale by an outsider. **DOM: the career-site jobs gate passes for Lever and Greenhouse only;** Ashby stays out.

**Which way to thousands a month:** `options-map-2026-12-26.md` (26 Dec 2026), with verdicts on resale of goods, vending, prediction-market bots, Roblox, directories and buying a business.

## 1. Approved or specced products not yet live

| Item | State on 23 Dec 2026 | Where the spec is |
|---|---|---|
| **R1 AI Accuracy Audit, 39 dollars one time** (local business facts checked against ChatGPT, Gemini, Claude) | Built in 3 parts (PRs #332, #336, #339, merged 12 Dec) behind `AVC_ACCURACY`, which is off. `/accuracy` returns 404 on 23 Dec 00:48 IST. Parked OFF on 19 Dec when Dvir chose to keep the 149-dollar check and rebuild its report as an executive report. Turning it on needs Dvir's yes. | `r1-accuracy-audit/spec-v1.md` (11 Dec); repo `docs/requests/CR-r1-accuracy-audit-2026-12-12.md` |
| **AVC executive report + copy-paste fix pack** | Built behind `AVC_EXEC_REPORT`, off (19 Dec). | repo `docs/requests/CR-avc-executive-report-fixpack-2026-12-19.md` |
| **GHL App 2 "AI Audit" / Prospect Audit** | Deployed at `audit.answertrackerai.com`, not submitted to the marketplace. 19 Dec recommendation (not a decision): consider pausing it. | `ghl-app2/`; `wave2-product-2026-12-12/ghl-app2-*.md`; repo `ghl-audit-app/` |
| **GHL App 3 "Email Domain Health"** | Phase 1a merged 13 Dec (PR #342); not live, not submitted. Price open. | `ghl-app3/CR-ghl-app3-email-domain-health-2026-12-10.md`; `wave2-product-2026-12-12/ghl-app3-*.md`; repo `ghl-health-app/` |
| **RapidAPI "AI answer check" API** (local business + city, 3 engines, wraps the AVC engine) | Draft CR, held off `main` since 13 Dec. Answers DOM's 10 Dec objections (cost per call, resale terms, gateway timeout, abuse caps). | `CR-rapidapi-ai-answer-api-2026-12-12.md` |
| **Chrome extension "Can AI read my site?" 0.1.0** | Built, not uploaded; blocked on trader verification (see `listings-status.md`). | `chrome-web-store-launch-pack-2026-12-12.md`; repo `chrome-ext/` |
| **Apify cold-start pack** (listing text, README examples, weekly attribution) | Built and staged 16 Dec (queue item 9); Store text sync done 21 Dec. | `apify-cold-start-pack-2026-12-12.md`; repo `docs/requests/CR-apify-cold-start-pack-2026-12-16.md` |
| **Distribution drafts** dist-1 attribution (live switch on 20 Dec), dist-2 shareable result + badge, dist-3 MCP server wrappers (staged, unpublished), dist-4 cold-start seeding | dist-1 to dist-3 filed 13 Dec behind off switches; dist-4 held off `main`. | `next-cr-drafts/CR-dist-*.md` |
| **RapidAPI free-plan caps and breaker** | Built behind an off switch; no free plan is live. Offering a free plan is Dvir's decision. | repo `docs/requests/CR-rapidapi-free-tier-caps-and-cu-breaker-2026-12-12.md` |

## 2. Rejected, closed or dropped directions (do not re-research without new evidence)

| Direction | Date | Why | Reopen only if |
|---|---|---|---|
| Bug bounty / vulnerability research | 5 Nov | Dvir does not want it | never |
| Drops strategy (expired / dropping .com names) | 22 Nov | not profitable on evidence | not to be reopened |
| Dropshipping (eBay US with CJ supplier) | 24–25 Nov | paused, then closed before any sale | Dvir asks |
| Nine unused integrations and providers (incl. Dynadot, Sedo) | 23 Nov | cut to what is used | a named need |
| Consulting / selling hours; custom web apps | Sept | revenue must not equal Dvir's time | never as the product |
| Domain-sales dataset / API as a product | 27 Nov | free competitors; we do not own the data | we own original data |
| RapidAPI "copy what sells" | 27 Nov | top APIs scrape or license data | use RapidAPI only as a second shop for tools that already work |
| Paid MCP server as a product | 27 Nov | directories do not pay | MCP is free distribution only |
| Paid MCP marketplaces, selling inside ChatGPT, Chrome Web Store self-billing | 26 Nov | terms or payout limits | platform terms change |
| Scrapers against terms (Semrush / Ahrefs / Moz, Google Ads Transparency, eBay sold comps, sports scores, DataForSEO resale) | 26 Nov | terms ban it | an official route opens |
| Automated trademark searches on WIPO / TMview / USPTO web search | 27 Nov | terms and undocumented endpoints | official bulk or API route with Dvir's yes |
| Wayback domain history as a public actor | 26 Nov | Internet Archive terms | written permission (actor stays private) |
| monday.com app "Domain & Website Check" | 12–13 Dec | dropped from the post-stabilization wave (INDEX, 13 Dec); the 12 Dec networks research also applied a filter that dropped monday.com | Dvir asks; draft kept at `CR-monday-domain-check-2026-12-12.md`, rival scan in `monday-competition-2026-12-12/` |
| Payee Domain Trust Gate / signals (Apify) | 13 and 15 Dec | rejected twice: no buyer evidence, liability, payment-provider risk | new buyer evidence |
| Payment-rail pre-flight + policy radar | 13 and 15 Dec | repeat of a rejection; legal-advice risk | none expected |
| HighLevel lead-leak auditor | 15 Dec | vendor-grade evidence only | after App 1 approval and a demand probe |
| Vendor Records from Public DNS (Apify probe) | 15–16 Dec | only small probe left; a rival already reads DNS; our actors have 0–1 users in 30 days | discovery improves |
| Replacement screen of 8 Apify ideas (expired-domain data, email verifier, link checker, PDF/OCR, sports MCP, SEO authority, transcription, AI answer scrapers) | 15 Dec | none strong enough: commodity, incumbent, terms, or already ours | discovery, not product count, is the limit |
| WordPress AI-readability plugin | 10 Dec | wave 3 vet; not built | Dvir asks |
| Commission sales agent for wholesalers / surplus stock | 4 Dec | hypothesis only; needs Dvir's hours | evidence from a cheap test |
| X as a sales channel | 12 Dec | low reach; posting cut, later stopped | Dvir asks |
| Cold outreach blasts | 26 Nov | legal risk | small personal batches only; outreach stops 26 Dec |

| Shopify app | 26 Dec | not rejected, **waits**: `npm run knowledge -- income-shopify-app-now` says NOT PROVEN, leans to wait. Most new apps get no users, and our open problem is being found | the cheap test was run (work order 5, 26 Dec): 0 of 3 jobs found, so it stays waiting; reopen only on new evidence |
| Job-board change monitor (Apify; built, not published) | 27 Dec | stopped: 30 tools of the same shape, at most 8 users ever each (`knowledge/0016`) | a tool of this exact shape passes 20 users in 30 days |
| One connection to every AI assistant (Poppy, MCP, WebMCP) for service businesses, with the "who do assistants offer" report | 27 Dec | built for our own site only; **not sold as a service**: 0 owners asking for it found, and the platforms give it away (`knowledge/0017`, `0019`) | 10 owners in their own words and 3 prices, or a paid request |
| AI answers with their sources (Apify) | 27 Dec | **stopped before code:** rivals sell an answer at $0.004-0.008, our cost is about $0.015 (`knowledge/0018`) | an official API with web search under about $0.003 an answer, resale allowed |
| Automated work so that AI names a business | 27 Dec | **not now:** 5 of 14 sellers earn $14,000+ a month, 9 earn under $500; no way to buyers yet (`knowledge/0020`) | when we have our own buyers |
| Record tool for people who buy and resell | 27 Dec | general resellers: **no** (they pay for deals and automation, not records); small car dealers: **no**, work order 12 failed: 0 of 10 owners, 0 of 3 paying; dealers pay $79+ a month for a whole dealer system, not per-car records (`knowledge/0021`, `0022`; medium certainty) | 10 owners in their own words, 3 who pay $15+ a month today |
| Muse (Meta Model API) in our AI checks | 27 Dec | **paused**, not rejected: no new-account credit, card before the first request, no hard spend cap (alert only), Israel not confirmed (work order 11, 19 dev.meta.ai pages, 8 reopened; high certainty on the pages, low on Israel). Terms (2 Dec 2026) allow its answers inside a report we sell (s.1, 4.1); no public ranking of Muse against other models (10.1(xi)); silent on source links (medium certainty, not legal advice) | Dvir signs up, adds his card and names a monthly amount; our own hard cap is built first |
| A checker or publisher for poppy.json / WebMCP (agent-wave tools) | 27 Dec | **not opened:** a free scanner, a WooCommerce plugin and many audit sites already exist; 0 builders on X state earnings from the new agent platforms (work order 13 part 1, `knowledge/0024`; medium certainty) | a builder stating real earnings, or a gap no tool covers |
| A design kit for checkout inside AI assistants (Dvir's example) | 27 Dec | **no:** ChatGPT and Claude style the chat themselves (accents and icon only, no custom fonts), Muse describes no look; Anthropic's own kit is free (22,184 uses), Gumroad has 0 paid kits (work order 13 part 2, `knowledge/0025`; high certainty). The seller's own approve-and-pay page stays open | a platform opens checkout styling to businesses |
| Gavriel's 3 agent-wave ideas: print-and-mail bridge, agent-ready Shopify/WooCommerce app, cross-host proxy with spend caps | 27 Dec | **not opened:** none has 3 small sellers earning $1,000+ a month; the Shopify file cannot be edited, the platforms give the proxy away, the letter was dropped by Dvir (work order 13 part 4) | a seller stating real earnings in that shape |
| A designed approve-and-pay page for sellers that assistants hand buyers to, with a signed approval record (Dvir's direction) | 27 Dec | **not opened:** the buyer lands on the seller's existing hosted checkout, already brandable; designed checkout has strong paid leaders (SamCart, ThriveCart, CartFlows); the signed record is in AP2 today and planned in Poppy (8.1); 0 agent-specific sellers found (work order 13 item 5, `knowledge/0026`; high certainty on platform pages, medium on stores) | 3 small sellers earning from this exact page, or a platform that lets sellers replace its approval step |
| Moving and street permits filed for the customer, by city | 29 Dec | **not opened (work order 17, `knowledge/0036`, high certainty on the city pages, low on demand):** Easy Moving Permits $28,377 in 12 months, city fees inside (`knowledge/0035`). In Boston, Philadelphia, DC and Seattle the applicant posts the signs in the street, and New York has no permit; only San Francisco (city fee $355, city posts) works with nobody on the ground, and two sellers already charge $115 to $125 there. We would also pay each city fee in advance | a way to post signs with nobody in the city, or a city that posts them with no seller there |
| Property tax appeal packet, flat fee, by county | 29 Dec | not opened: 5 or more sellers at $39 to $129, the one with public numbers has $0 (`knowledge/0035`, medium) | A small seller shows sales |
| A site that prints and posts a letter, pay per letter | 28 Dec | **opened by Dvir the same evening as cancellation letters (`letters/`, demo).** **Work order 15 (28 Dec, night, `knowledge/0033`, high certainty on Lob and PayPal pages):** Lob costs $1.066 a letter, +$6.95 certified, +$9.86 with return receipt, and its terms allow sending for our own customers; PayPal lists Israel for guest card payments (archived page, sandbox still needed); the rival Postbye claims 24,410 cancellations a month (self-reported), CancelStamp sells at our exact prices and is new; both cover every non-gym category except a timeshare hub and HOA. **Work order 16 (`knowledge/0034`, high certainty on sitemaps):** 5 notices have no page on either leader (HOA records, credit freeze, tenant repair, mortgage notice of error, medical records); mail accepted, never required; HOA records and mortgage error letters added to the demo; a certified letter with return receipt sells at $11.34 to $17.50, about our cost. **Timeshare cancellation, work orders 17 and 18 (`knowledge/0036`, `0037`, high certainty on official texts):** 8 states in the demo (Florida, Arizona, California, Hawaii, Virginia, Maryland, West Virginia, Louisiana); Maine out (silent on when mail counts); before live a lawyer reads the preparer rules of California, Arizona (ACJA 7-208: no exemption found for mailing a person's own form) and Tennessee. About $9.75 stays from a $19.95 certified letter (estimate). Morning view, plain posting: 3 small sellers earn over $1,000 a month, but about $2 stays per letter, so $3,000 a month needs about 1,400 letters (estimate); charging is possible by PayPal, not by Polar or Stripe (`knowledge/0031`); leaders hold search; Australia has 5 sites (`knowledge/0023`, `0027`, `0030`, order 14; medium certainty on Stripe) | Dvir wants it, or a narrow need no leader covers |
| AI security checks for small businesses | 27 Dec | not a product of its own: permission, liability, large rivals, no proof of small self-serve buyers (`knowledge/0014`) | proof of such buyers |

Full lists: `docs/requests/handover-2026-12/bundle-3/kill-log.md` (company, in the repo since 26 Dec) and `/workspace/strategy/kill-log.md`.

## 3. Research worth keeping (reference, not decisions)

| File | Date | What it gives |
|---|---|---|
| `docs/requests/handover-2026-12/bundle-3/money-map-2026-12-08.md` (in the repo since 26 Dec), `launch-waves-2026-12-08.md` | 8 Dec | 42 models, 6 launch waves; its 90-day ranges are estimates, not evidence |
| `docs/requests/handover-2026-12/bundle-3/wallet-pain-ai-opportunities-2026-12-12.md` | 12 Dec | scored opportunity list; the 373-tool Apify sample (graded in `knowledge/0011`) |
| `ai-agent-native-niche-research-r2-2026-12-13.md` | 13 Dec | agent-native niches with two-eyes verdicts |
| `ai-agent-networks-and-distribution-2026-12-12.md`, `social-channels-research-2026-12-12.md` | 12 Dec | distribution channels; MCP registries as free distribution |
| compliance and legal-tools research, 12 Dec | 12 Dec | compliance-scan ideas; do not open a new line yet |
| `hiring-signals-arbitrage-and-twists-2026-12-12.md` | 12 Dec | hiring-signal plays; demand unproven |
| `apify-public-data-extractors-deep-dive-2026-12-12.md`, `apify-exposure-upgrade-2026-12-12.md` | 12 Dec | Apify niche pricing and exposure |
| `docs/requests/handover-2026-12/bundle-3/automated-business-wins-and-postmortems-2026-12-12.md` | 12 Dec | wins and failures of automated businesses (graded in `knowledge/0011`) |
| `docs/requests/handover-2026-12/bundle-3/sales-conversion-and-ranking-playbook-2026-12-12.md` | 12 Dec | marketplace conversion and ranking; official ranking rules of Apify, Chrome, HighLevel, RapidAPI |
| `first-sale-redteam-audit-2026-12-13.md` | 13 Dec | first-sale blockers from a customer view |
| `staged-crs-2026-12-16/SHORTLIST.md`, `REPLACEMENT-SCREEN-2026-12-15.md` | 15–16 Dec | last product shortlist and its verdicts |
| `knowledge/platform-terms.md` | 15 Dec | platform terms notes |
| `/workspace/research/sold-1k-cases.csv`, `sold-1k-learning-log.md` | 22 Dec | domain sales cases and learning log for buy scoring |

## 4. Open waits at handover

| Wait | Since | Next step | Who |
|---|---|---|---|
| Chrome Web Store trader verification reset | 21 Dec 18:58 IST | Google said within a few days (around 24 Dec, not promised); then finish verification and upload | Dvir |
| GHL App 1 review result | resubmitted 19 Dec | watch the portal and inbox; In review on 22 Dec 08:43 IST | Dvir |
| RapidAPI Hub documentation text | 22 Dec | Dvir's own yes naming the listings; check Studio does not overwrite the live Base URL | Dvir |
| podtutor.com missing from `data/state.json` (GoDaddy auction won 13 Dec 2026 for $11 USD, Completed, in the account; Gavriel, 26 Dec) | found 21 Dec | Dvir's own line in a DOM session naming the domain, registrar, purchase date, amount and purpose | Dvir |
| 3 flagged domain auction candidates from the 22 Dec search, closing 23 Dec evening IST (names kept off the public repo; 2 others rejected as a prior owner's brand) | 22 Dec 18:58 IST | none is clear; no bid without Dvir's own yes, and the domain spend stop (R2) still applies | Dvir |
| Domain buying after 26 Dec | 23 Dec | stays open; each bid needs Dvir's own line | Dvir + DOM |
| Access before 26 Dec: server access, logins, two-step verification, alert inboxes | 22 Dec | see `docs/playbooks/accounts.md`, "Before 26 Dec" | Dvir |
