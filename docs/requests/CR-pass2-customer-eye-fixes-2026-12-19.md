Status: open
# CR-pass2-customer-eye-fixes-2026-12-19 — PASS 2 CUSTOMER-EYE FIXES — BUILD AFTER PRIORITY 0, AND BUILD EACH OVERLAP WITH PRIORITY 1 / PRIORITY 4 ONLY ONCE

By: DOM Architect (Grok Bot) for Gavriel, 19 Dec 2026. Who builds: cloud DOM (no @claude issues).
Approval: Dvir's standing order to run more customer-perspective quality and bug-fixing passes with DOM, relayed by Gavriel: t2405u (19 Dec 2026 09:47 IST) and t2418u (19 Dec 2026 11:06 IST, "5 additional ... passes (Passes 2-6) involving DOM immediately"). A relayed Dvir approval with scope + chat ID is owner authorization (t2377u). There is no "paste into DOM" gate. No setup step for Dvir. No ship date: report when READY.
Rules: $0 AI spend on every test and QA step. No live deploy, no VM /opt/avc, mode.env or Caddy edit, no Apify Store push or sync, no Marketplace resubmit by DOM. Code read from origin/main c620f9fb (19 Dec 2026 10:01 IST).

## 1. Goal (What & Why)
Pass 2 looked at every live customer surface the way a demanding paying buyer would: English copy, visual design, layout, screenshots, legal text, PDF and Apify listings. Today there are 0 paid orders (Revenue, Polar read-only, 19 Dec ~11:09 IST). A buyer who opens the sample report, the root domain or the home page must trust us and must be able to reach the $149 report. This CR fixes every Pass 2 finding that needs no pricing or account decision.

## 2. Scope & Constraints
### Sources (live-browser customer-eye findings; DOM's offline container cannot fetch the live sites or these box files, so the evidence is copied into this CR)
All under /workspace/research/sweeps/ on the bot box, written 19 Dec 2026 11:08-11:25 IST:
1. pass2-gavriel-live.md (Gavriel: 13 pages desktop + mobile, PDF, 8 Apify actors; P2-01..P2-14)
2. pass2-product.md (Product: P0-1, P0-2, P1-1..P1-6, P2-1..P2-14)
3. pass2-growth.md (Growth: Top 8, copy tables 1.1-1.5, 2.1-2.3, 3.1-3.4)
4. pass2-revenue.md (Revenue: REV-P2-01..REV-P2-22)
5. pass2-risk.md (Risk & Review: P1-1..P1-6, P2-1..P2-22)
6. owner-avc-pass2.md (AVC Owner: N1-N10, 16 copy rewrites C1-C16, hero/sample specs)
7. owner-ghl-pass2.md (HighLevel Owner: N1-N10, landing copy 5.1, in-app UX 5.3)
Screenshots: /workspace/research/sweeps/pass2-screenshots/ (box only).

### Deduplication against the open 19 Dec CRs (build each overlap ONCE, using the stricter/complete version below)
- Priority 0 (CR-avc-analytics-switches-on-qa): no overlap. Stays first.
- Priority 1 (CR-distribution-attribution-seo-basics):
  - Part B adds robots.txt / sitemap.xml / llms.txt to answertrackerai.com and audit.answertrackerai.com. Item R2 below adds only the landing page at / and /favicon.ico. If Part B is built, the Part B sitemap must list the new / (Part B said "do not list /" because it was a 302).
  - Part C adds canonical + og:title/description/type/url, and og:image only if an image exists. Item H8 below extends it: create the image and favicon and add og:image/twitter:image. Do not add the og/canonical tags twice.
- Priority 2 (CR-avc-free-tool-ai-crawler-check): no overlap. Optional later idea from AVC Owner section 8 stays out of this CR.
- Priority 3 (CR-live-manifest-and-drift-check): no overlap.
- Priority 4 (CR-pass1-sweep-remaining-29-fixes):
  - A3 (sample practice name in repo): unchanged here, still a founder call.
  - A4 privacy free-check disclosure: same item as H6; do it once.
  - A8 missing period in home #sample: done by H3 (the #sample text is replaced).
  - A9 "several times" (discovery.py:71, :499): H7 extends it to all 5 places; do it once.
  - A6 sitemap noindex pages, A2/A5/G4/G6/G7/B3/B4/B5, G5: stay in Priority 4, not repeated here.
  - B1 App 2 unbuilt settings and B2 App 2 /oauth/success: same as G2 below; do it once.
  - P1-apify podcast old build: known drift, owner decided to keep public (19 Dec 09:48 IST). P3 below stages fixes only.
- Priority 5 (CR-quality-sweeps-passes-2-to-6) tells DOM to write read-only sweep reports and change no code. This CR is the fix CR for the bot team's own Pass 2 live audits. DOM's own Pass 3-6 reports can add findings later; they do not block this CR.

### P0 fixes
**S1. Sample report anonymizer bug** (Product P0-1; AVC Owner section 9 #1). check.answertrackerai.com/sample-report.html and .pdf: in "Could not confirm ... Show all 68 names", 5 of 68 chips carry another business's alias, so "Practice A" (the top confirmed competitor, "Practice A ✓ register 18%") also appears as unconfirmed.
| # in list | business alias | label shown |
|---|---|---|
| 9 | Practice AJ | Practice A |
| 12 | Practice AW | Practice AO |
| 17 | Practice BF | Practice AK |
| 25 | Practice BV | Practice BK |
| 60 | Practice EQ | Practice AN |
Likely cause (Product hypothesis): engine/aivis/report_pro.py _anonymizer runs the distinctive-word replacement over text that already holds aliases, cutting a longer alias to a shorter one. DOM confirms. Fix: scrub only original text before alias insertion, or protect aliases with placeholders. Rebuild with scripts/build_sample.py from the stored 18 Dec answers ($0, no new AI run) and re-pin.

**S2. Remove the NPI selection rule from the public sample** (Risk P1-4, still live). sample-report.html says "... the active general-dentistry practice with a Raleigh practice address and the lowest NPI number." Anyone can use it to find the named practice in the public NPI register and tie it to a public 0/100 score. Say only "picked before the run by a fixed rule". Do not write the practice's real name anywhere.

**S3. sites.duke.edu tagged "government"** (Gavriel P2-05; Growth; AVC Owner N4). Classify .edu as "education" (or "other"), never "government". Check the other source rows for the same mistake.

**S4. Broken English and anti-sales sample copy** (Gavriel P2-06; Growth 1.3; Risk P2-1; Revenue REV-P2-02, REV-P2-13; Product P1-1).
- Question templates, fix for future runs AND for the public sample display text (it is our own template text, not an AI answer):
  - "My friend wants highly rated dentists in Raleigh, NC. Suggestions?" -> "Can you suggest highly rated dentists in Raleigh, NC?"
  - "My friend wants open on Saturday dentists in Raleigh, NC. Suggestions?" -> "Which dentists in Raleigh, NC are open on Saturday?"
  - "My friend wants affordable dentists in Raleigh, NC. Suggestions?" -> "Which dentists in Raleigh, NC are affordable?"
  - "I have kids' first dental visit. Which dentist in Raleigh, NC should I call?" -> "My child needs a first dental visit. Which dentist in Raleigh, NC should I call?"
  - "What's a reliable dentist in Raleigh, NC for a chipped tooth?" -> "Which dentist in Raleigh, NC is reliable for fixing a chipped tooth?"
  - "Which dentist in Raleigh, NC has fair prices for root canal?" -> "Which dentist in Raleigh, NC has fair prices for a root canal?"
  - "Which dentists in Raleigh, NC are good at root canal?" -> "Which dentists in Raleigh, NC are good at root canals?"
  - /for/dentists: "What's a reliable dentist in your city for kids' first dental visit?" -> "Which dentist in [your city] is good with children for a first visit?"
  If stored sample answers quote the old question text, keep the answers as stored and change the displayed question labels only when they come from our template; say which in the report.
- "The standout miss: none of the 24 ..." -> "Not one of the 24 customer questions led any assistant to name this practice." (C11)
- Fix list opens with "No fix below has a proven, stable effect on whether AI names this practice". Move it to the end of the fix list, or reword honestly without killing confidence: "AI answers change over time, so no fix guarantees being named; these are the gaps tied to the sources AI cited in this run."
- Fix 3 "The practice's website was not part of this check. Add the practice's website on the order, or reply to the report email with it; the next check will include the website checks ..." is a missing input, not a fix, and promises a "next check" we do not sell. Move it out of the numbered fixes into a note: "Website not provided. Add your website to your order and we'll include website checks (search-engine access, structured data, city mentions)."
- Where the stored run has cited-source counts, make each fix name the source it rests on (e.g. "yelp.com was cited 73 times"). Do not invent counts.
- "the Practice B in nearby Chapel Hill": keep AI quotes verbatim, format as a quote block labelled "Excerpt from the AI answer".

**S5. sample-report.html is a dead end** (Product P0-2; AVC Owner top-6 #2). Today it has no nav, header or footer; its only link is href='/refunds.html'.
- Add the site nav at the top.
- Add an end-of-report block: "Check your own business: free quick check" (link /#check), "Get the full report, $149" (data-pay="payLinkCheck" before href="/go/payLinkCheck", rel="nofollow noopener"), "Download PDF" (/sample-report.pdf).
- Add a footer with Privacy / Terms / Refunds.
- Change scripts/build_sample.py too, since it generates this page.

**S6. State what the paid report shows** (Product P1-1). Above the competitor lists in the public sample: "In your paid report these are the real business names." Do not publish a sample with real names.

**S7. PDF layout** (Gavriel P2-04; Growth 1.3, 1.4; AVC Owner C13, section 7). sample-report.pdf (6 pages, 13 KB):
- Page 1 shows the raw filename: "Refund policy: see the Refunds page (refunds.html) ...". Replace with "Refund policy: check.answertrackerai.com/refunds.html".
- The "By AI assistant" table is split across pages 1-2: keep it on one page (page-break-inside: avoid or equivalent).
- Same first-screen summary as S8. Carry S1-S4 and S6 into the PDF.
- "Could not confirm": the PDF prints ~60 names then "and 8 more" (Product P2-9); follow S8 item on the placeholder list.

**S8. Sample first screen** (AVC Owner N3, C9-C12, section 7; Growth 1.3). Today ~450 words of caveats and method come before "By AI assistant", and the verdict appears 3 times.
- Top: verdict sentence, 3 KPI tiles ("0 of 72 answers named this practice", "160 other businesses AI named instead", "Top competitor named in 18% of answers"), and the top-6 competitor bar chart moved up.
- One line: "About this sample: a real check run on Dec 18, 2026 for a dental practice in Raleigh, NC. The practice and its competitors are hidden. We chose the practice before the run with a fixed rule, so the result was not cherry-picked. Your report covers your own business, so your numbers will differ. Full method at the end." Move the full method to the end (without the NPI rule, S2).
- Plain labels: "Assistants checked: ChatGPT (OpenAI) and Claude (Anthropic) with web search; Gemini (Google) from model knowledge, without web search." Mode values "Web search" / "Model knowledge" (not "web-search"/"model-memory").
- KPI labels: "160 other businesses AI named instead" / "92 of 160 matched to the US NPI register".
- Questions table: plain "Not named" text instead of 72 red pills; keep red only as a small marker.
- Public sample only: keep the "Could not confirm" count and explanation, drop the list of masked placeholder names (N5). Paid reports keep their real-name list, collapsed as today.
- Dates in customer text in US format: "Dec 18, 2026".
- Duplicate list (chips + semicolon list, Risk P2-2): gone once the placeholder list is dropped.

**R1/R2. answertrackerai.com/ root** (Gavriel P2-01; Product P1-2; Growth Top 8 #5, 2.1; Revenue REV-P2-15; GHL Owner N3, 5.1). GET / returns 302 to /support, a bare help page (title "Support - AI Visibility Tracker"). /favicon.ico 404.
- Serve a real one-screen product landing page at / (200 HTML): logo, product name "AI Visibility Tracker", meta description, links to /privacy, /terms, /support.
- Copy (GHL Owner 5.1), with two corrections:
  - H1: "See whether ChatGPT, Gemini and Claude recommend your business." (5.1 names Perplexity; the listing copy says Perplexity is not enabled yet, so do not name it. See G1.)
  - Sub: "AI Visibility Tracker asks the AI assistants your customers use the questions they actually ask, like \"best plumber in Austin\", and shows if you were named, where you ranked, and which competitors were named instead."
  - Bullets: "Results for each AI assistant: named or not, position, competitors, cited sources" / "Mention-rate trend over time" / "Edit the questions you track" / "Runs inside your CRM account, with read-only access to business details".
  - Plans: "Free: 1 business account per company, ChatGPT and Gemini, 3 questions, checked every 2 weeks. Pro: Claude added, up to 10 questions, checked weekly. 14-day Pro trial for up to 3 business accounts per company." NO price and NO billing unit (held, see below).
  - CTA: "Questions? See Support" until a public Marketplace listing URL exists. No "Install" button to a URL that is not public.
  - Optional one real screenshot only if it shows no Perplexity and no cost line.
- /favicon.ico: serve the existing app logo (e.g. /page/static/logo-64.png) or a redirect to it.
- White-label rule: no "HighLevel", "GHL", "sub-account", "agency", "location" on public pages.
- audit.answertrackerai.com/ also 302s to /support. Not in scope now (App 2 not submitted); list it in the report as a later item.
- ghl-app/legal.py:181 root() returns the redirect today.

### P1 fixes
**H1. Desktop nav hidden** (Growth Top 8 #4, 1.2; AVC Owner 6.3). At >= 861 px show inline links: Sample report · Pricing · FAQ · For agencies. Hamburger only below 861 px. style.css defines .menu with no desktop override.

**H2. Mobile header** (Gavriel P2-07; Growth 1.2; C16). Under 400 px the logo text collapses to "AVC". Always show "AI Visibility Check" (or "AI Visibility" if too tight), and keep a compact visible CTA (free check or $149 link to #buy, not /go/).

**H3. Hero disclaimer wall and hero card** (Gavriel P2-07; Growth 1.1-1.2; Revenue REV-P2-11; AVC Owner N1, C1-C5, section 6).
- Hero card: replace the red 0/100 ring with a large "0 of 72", caption "AI answers named this practice"; add "Top competitor was named in 18% of answers" (from the sample). Label "Sample report (example)" -> "Sample report".
- Three caveat paragraphs -> one line: "Real check of a Raleigh, NC dental practice, Dec 18, 2026. Names hidden. Your results will differ." + link "See the full sample".
- Keep the Gemini-without-web-search note once, in the FAQ and in the sample method; remove it from the hero card and the #sample caption.
- #sample -> "See the full sample report: a real check of a Raleigh, NC dental practice (Dec 18, 2026, name hidden)." with "View sample report" and "Download PDF" (this also fixes A8's missing period).
- Home title -> "AI Visibility Check: Does ChatGPT, Gemini or Claude Recommend Your Business?"
- Hero lead -> "We ask ChatGPT, Gemini and Claude the questions your customers ask, show you which local businesses they recommend instead, and give you a prioritized fix list. One-time $149, delivered within 2 business days."
- Price card "Your report on a private web page (HTML), plus the same report as a PDF." -> "Your report as a private web page and a PDF."
- "Pay via Polar. Refund if we don't deliver within 5 business days" -> "Secure card checkout. Full refund if we don't deliver within 5 business days."
- Near the hero CTA add text "or get the full report, $149" linking to #buy.
- Trust list: replace the four stacked caveat rows with one row of three: "Real sample report", "Delivered in 2 business days", "Full refund if not delivered in 5 business days".
- Facts must stay: $149, 2 business days, 5-business-day refund, three assistants.

**H4. /agency.html duplicate paragraph + remove 1-report $59 pack** (Gavriel P2-09, P2-02; Revenue REV-P2-01; Growth 1.5; AVC Owner N7, C15; **approved by Dvir 2026-12-19 11:35 IST, `t2429s12625`**). Remove `"1 report — $59"` and any Polar `/go/` link or copy referencing the single-report `$59` tier on `/agency.html`; start agency packs at **5+ reports only** (5, 10, or 25 reports — no single-report tier undercutting the $149 AVC homepage; checkout-link guardrail `INC-2026-12-13-01` still applies). The pack paragraph "Automated reports, each made from one business's details ..." appears in card 2, under "Agency Report Packs" and under "How it works" — keep it once. "How it works" becomes 3 steps: "1. Buy a pack of 5, 10 or 25 reports. 2. For each client, enter the business name, city and type on your private reports page. 3. Download each report as a PDF for your own logo." Do not state a delivery time unless DOM confirms the real one in code. Hero: drop the repeated "under your own logo" and move the NPI scope note below the hero.

**H5. Internal text on live pages** (Risk P2-7, P2-8; Growth 1.5; Product P1-4).
- Strip internal HTML comments from served AVC pages: privacy/refunds "Live text differs from this file: server.render_page swaps sentences ... Edit those in server.py / freemium.py / track.py too."; homepage "sample-preview: made by scripts/build_sample.py". Keep comments the build needs only if they are not served.
- /ai-answers/phoenix-az line 19: remove "What the run used: OpenAI: 16 answers, 42 web searches, 305,748 input and 7,683 output tokens; Claude: ..." (token/search counts). Keep engine names.

**H6. Privacy free-check disclosure** (Risk P1-3; Product P2-8; = Priority 4 A4). privacy.html "AI assistants": "To produce a paid report we send ..." -> "To produce the free quick check and paid reports we send ...". Risk & Review reads the new sentence before deploy.

**H7. "several times" contradiction, all 5 places** (Product P1-5; Risk P2-5; AVC Owner N2, C6; extends Priority 4 A9). Places: home FAQ, /faq.html, home JSON-LD FAQPage, /for/* trade pages (discovery.py:71, :499), assets/app.js:88 ("The full $149 report asks the major AI assistants many more questions, several times, ..."). The sample says "24 customer questions, each asked once ... then one re-ask round for the questions whose answer named the practice". DOM confirms the live paid setting (AIVIS_ROUNDS) first, then uses one sentence everywhere, e.g. "That's why we ask 24 customer questions of each assistant and report how often you're named, with a range, instead of relying on one screenshot." Also engine/aivis/report.py:45 if it reaches customers.

**H8. OG image, favicon, brand name** (Gavriel P2-08; Growth 1.2; Risk P2-12; AVC Owner N8, N9; extends Priority 1 Part C).
- Create one 1200x630 PNG at /assets/og-home.png (logo/wordmark, headline, "0 of 72" sample strip), generated in the repo at $0. Point og:image and twitter:image (summary_large_image) at it on home, sample and trade pages.
- Replace the 16x16 one-color favicon with a real icon set (favicon.ico + SVG/PNG, apple-touch icon).
- /faq.html first heading is <h2>Honest answers</h2>: make it <h1>, text "Frequently asked questions" (Growth 1.1).
- /index.html is a byte-identical 200 of /: confirm it gets the same absolute canonical once Part C ships.
- Rewrite AVC llms.txt "Other services" line ("... reports not on sale yet; monthly plans are not open yet ...") to describe only what is on sale (C14): "Price: $149 one-time, US dollars. Delivered within 2 business days after payment and completed intake, as a private web page and a PDF. Full refund if not delivered within 5 business days. Includes: how often ChatGPT, Gemini and Claude name the business, which businesses they name instead, the sources they cite, and a prioritized fix list."
- One brand name per product: "AI Visibility Check" for the $149 report; "AI Visibility Tracker" for the Marketplace app. Publisher-name unification remains held.

**H9. Public contact email switch to `support@answertrackerai.com`** (Gavriel P2-03; **approved by Dvir 2026-12-19 11:35 IST, `t2429s12625`**). Switch public customer-facing contact email from `dvir.domains@gmail.com` to `support@answertrackerai.com` across all customer-facing pages, templates, footers, and legal pages on AVC (`check.answertrackerai.com`) and HighLevel (`answertrackerai.com`, `/terms`, `/privacy`, `/support`, `/oauth/success`, `LISTING.md`, and `audit.answertrackerai.com` legal/support pages where present). Note: Gavriel is enabling free Cloudflare Email Routing (`support@answertrackerai.com` -> `dvir.domains@gmail.com`) now; DOM implements the code/copy switch immediately, and Gavriel verifies live email delivery before/at deploy.

**G1. App 1 terms and privacy** (Growth Top 8 #2, 2.1; Revenue REV-P2-04; GHL Owner N5). answertrackerai.com/terms and /privacy:
- Remove the active Perplexity claim while Perplexity is not enabled: terms "a Pro plan (all four engines, up to 10 prompts, checked weekly)" -> "a Pro plan (ChatGPT, Gemini and Claude, up to 10 prompts, checked weekly)". Privacy "OpenAI, Google (Gemini), Anthropic and Perplexity (which of them run depends on your plan)" -> "OpenAI (ChatGPT), Google (Gemini) and Anthropic (Claude). Which of them run depends on your plan." DOM checks the code for whether Perplexity can run for customers; if it can, do not change and report it.
- Trial and cancel (Revenue REV-P2-04; GHL Owner 5.1): add "Every new install gets a 14-day trial of Pro features, for up to 3 business accounts per company. When the trial ends, the account moves to the Free plan unless Pro is chosen. You are not charged unless Pro is chosen." Cancel -> "To stop Pro, change this app's plan in your account's app settings. Uninstalling removes the app and deletes stored data, but does not by itself stop a subscription charge made by the platform." Keep the existing trial cap sentence.
- Do NOT add a Pro price or change "billed per company" (price/unit held for Dvir).
- /support: make the "Plus once right after install" line follow GHL_APP_ENABLED the way eb7d1408 did for /oauth/success: while the switch is off, no public page says the first check runs after install (Risk P1-1; GHL Owner N2, 5.3.1). Support FAQ may add "What happens after the 14-day trial? On day 15 the account moves to the Free plan unless Pro is chosen."
- Legal text: Risk & Review reads it before deploy.

**G2. App 2 terms, privacy, /oauth/success** (= Priority 4 B1, B2; Risk P1-5, P1-6). audit.answertrackerai.com: cut the unbuilt installer-settings claims (terms line 10 daily/monthly limits; privacy lines 12 and 20 brand name, logo, colours, webhook). Add a static, honest /oauth/success page (200 HTML, noindex, no secrets). Do once.

**G3. App 1 in-app first-run states** (GHL Owner 5.3.4-5.3.6). Small UX fixes:
- No run yet: "Your first check hasn't run yet" + what will appear + tracked questions; if the switch is off: "Checks are paused right now." Never an empty table of "-".
- Trial with 3 days or fewer left: "After the trial this account moves to the Free plan (ChatGPT and Gemini, 3 questions, every 2 weeks). To keep Pro, change this app's plan in your account's app settings." No price.
- Empty business name, website or city: "Add your business name, website and city in your business account details so checks match the right business."
- Pro v1.1 client report stays OFF (Dvir's decision).

**G4. Listing screenshots** (Growth Top 8 #1, 2.3; GHL Owner N1, N8). The listing media set is on the bot box, not in the repo: /workspace/company/ghl-app/assets/listing-ready/ (preview-1/2/4 banners name Perplexity; preview-3 shows "Usage this month: $0.00.") and listing-ready-r2-old/ (corrected banners, no Perplexity). DOM cannot reach the box. Do not commit binaries here. DOM's part: in ghl-app/listing/REVIEW-CHECKLIST.md add a pre-resubmit check: "screenshots come from the Perplexity-free set; no screenshot shows an internal cost line; in-app header name matches the listing name". The bot team swaps the files on the box. No resubmit.

**P1-Apify. Staged fixes only** under apify-actors/proposals/pass2-customer-eye-2026-12-19/<actor>/ plus a README listing each staged file and its live source path.
SAFETY: never edit live apify-actors/<actor>/ folders. On a merge to main, .github/workflows/apify-push.yml rebuilds changed live actors (auto paths: bulk-domain-availability-checker, sitemap-url-extractor, broken-link-auditor, domain-checkup-report, bulk-dns-email-auth-checker).
- podcast-transcriber: add Store categories (e.g. AI, AUTOMATION) and seoTitle/seoDescription: "Podcast Transcriber: RSS to Text, SRT and Summary" / "Transcribe podcast episodes from an RSS feed, Apple Podcasts link or audio URL. Timestamps, SRT/VTT subtitles, optional summary and chapters." Stage the repo-folder fixes for the known drift too: remove the README "## Deploying from the repo" section, confirmRights prefill false, free-plan cap "15 audio minutes" (Product P1-4; Risk P1-2; Growth 3.2-3.3).
- Screenshots/visuals plan: 0 of 8 READMEs have an image. Write proposals/.../VISUALS-PLAN.md: which output preview each actor gets, size, and how it is generated at $0 from a stored dataset. Do not add outside links.
- Unify 8 actor icons: one system, 512x512 PNG, rounded square radius 96 px, navy #0F1E3D, white line icon, one accent #3B82F6, no check badges (Growth 3.1). Stage generated icons under proposals only. Note icon paths differ today (logo.png at root vs .actor/icon.png).
- ai-brand-mention-check free-plan and starter-rate wording (Revenue REV-P2-05, REV-P2-06): first README sentence and short description: "Free Apify plan: 1 answer only (1 question, 1 engine), not charged." Add a Starter-plan reference price line from the live Pricing tab (Starter $60.00 / 1,000 result rows per Revenue, 19 Dec) and say the Store "from" price is the cheapest tier. Move the free-plan caveat out of the long engines field title into its description (Gavriel P2-14).
- Remove the self-undercut "small, low-cost models" (README.md:20, .actor/input_schema.json:99, src/summary.py:4). Neutral: "Uses the providers' official APIs; API answers can differ from the consumer chat apps." (Gavriel P2-10).
- Moving staged actor changes live needs Risk CLEAR + Dvir's per-actor yes, later.

### HELD / OUT OF SCOPE (do not change in this CR)
- Agency pack prices for 5/10/25-report tiers and Polar products (only the `"1 report — $59"` tier removal is approved in `t2429s12625`).
- Publisher-name unification (still held; `support@answertrackerai.com` contact email switch IS approved in `t2429s12625`).
- GHL Pro price and billing unit ($29 vs $49; per company vs per business account) (Revenue REV-P2-03).
- Choosing a non-zero sample, rerunning the sample with paid AI, Gemini web-search grounding, new web fonts, full palette redesign, listing video, deploy of eb7d1408.

### Hard constraints
1. $0 AI spend on all tests and QA; use stored 18 Dec answers and fixtures.
2. Checkout-link guardrail (INC-2026-12-13-01): data-pay before href, /go/payLinkCheck for the $149 button, zero raw buy.polar.sh links; never fetch /go/ or Polar URLs in any test.
3. No live deploy, no VM /opt/avc, mode.env or Caddy edits, no Apify Store push or sync, no Marketplace resubmit. DOM stops at READY TO DEPLOY <sha> + QA report READY.
4. Do not print the sample practice's real name.
5. Legal text (H6, G1, G2) goes to Risk & Review before deploy.

## 3. Acceptance Tests (offline, mocked, $0)
1. S1: rebuilt anonymized sample: every "Could not confirm" chip equals the alias of its own business; no alias is in both the confirmed and unconfirmed lists. Unit test on the stored fixture.
2. S2: grep of served sample HTML/PDF text and generator finds no "lowest NPI".
3. S3: sources table shows sites.duke.edu as education/other.
4. S4: none of the listed broken questions, "No fix below has a proven" at the top of the fix list, "website was not part of this check" as a numbered fix, or "next check" remain.
5. S5: sample-report.html has nav, end block with free check, $149 button (data-pay before href, /go/payLinkCheck), PDF link, and footer.
6. S6-S8: "real business names" line present; PDF has no "(refunds.html)"; assistant table on one page; first screen shows verdict + 3 KPI tiles + top-6 chart; no "web-search"/"model-memory" labels; public sample has no placeholder chip list.
7. R2: App 1 GET / returns 200 HTML with the landing copy, no Perplexity, no price; /favicon.ico 200; /support still 200.
8. H1-H3: desktop width shows inline nav; 390 px shows the full brand, no bare "AVC"; hero has one note line and no Gemini caveat.
9. H4 & H9: agency pack paragraph appears once; `"1 report — $59"` and its `/go/` link are removed from `/agency.html` (packs start at 5+ reports); public customer-facing AVC & GHL pages/templates/legal/LISTING.md use `support@answertrackerai.com` instead of `dvir.domains@gmail.com`.
10. H5: no internal HTML comments or token counts in served pages.
11. H6, H7: privacy sentence; one method sentence in all 5 places, JSON-LD included.
12. H8: /assets/og-home.png is 1200x630 and served; og:image resolves; favicon not the one-color square; /faq.html has one H1; llms.txt has no "not on sale".
13. G1-G3: terms/privacy engine text, trial and cancel wording; with GHL_APP_ENABLED=0 no public page promises the first check; App 2 pages as B1/B2.
14. git diff shows no change under live apify-actors/<actor>/ folders; no apify-push run; GHL Pro price/unit and 5/10/25 agency prices unchanged.
15. Checkout guardrail test passes; all suites green; pins re-recorded where pages change.

## 4. Feedback Loop
Pass 3 (bot team live audit) re-checks every item here on the built pages, rendered locally by DOM and later live after deploy, and lists any regression. Later the weekly funnel (Priority 1) shows outside views -> free checks -> checkout clicks -> paid orders; sample-report exits and checkout clicks are the measure for S5/H3 once attribution is on. Repeats go to incidents-log.csv with the preventive check.

## 5. Go-Live Gate
Nothing here goes live by DOM. DOM stops at READY TO DEPLOY <sha> (plus staged Apify tree hashes) and a QA report (docs/qa/<date>.md) saying READY. Then Risk & Review (legal text included), then Dvir's deploy yes per host, relayed by Gavriel with scope + chat ID. Store moves and the Marketplace resubmit are separate yeses.

## 6. Owner Approvals Needed (later, via Gavriel)
- Deploy of the AVC, App 1 and App 2 builds.
- Any staged Apify change moved live (per actor).
- Remaining held items: publisher-name unification, GHL Pro price and billing unit. (The `$59` 1-report pack removal and `support@answertrackerai.com` email switch are already approved by Dvir `t2429s12625`, 2026-12-19 11:35 IST; live email routing verification happens before deploy.)

## DOM answer, part 1 (19 Dec 2026): GHL apps and Apify staging
**GHL: READY TO DEPLOY `1034a5eb`** (App 1 and App 2). QA `docs/qa/2026-12-19-ghl-pass1-pass2-seo.md`, READY.
- R1/R2: `answertrackerai.com/` is a one-screen landing page with the approved copy (no Perplexity, no price, "Questions? See Support"); `/favicon.ico` serves the logo.
- H9 (GHL part): terms, privacy, support and install pages of both apps and App 1 LISTING.md show support@answertrackerai.com. It is now fixed in code (`ghl_common.legal.SUPPORT_EMAIL`), so it changes with the deploy, no VM edit. **Please confirm mail to that address arrives before the deploy.**
- G1: Perplexity runs only when its key is set, so terms, privacy and the in-app upgrade line name it only then. Trial and cancel wording added; price and billing unit unchanged. With checks off, `/support` no longer promises a first check; a day-15 FAQ was added.
- G2 = Pass 1 B1/B2 (done once). G3: first-run, last-3-trial-days and missing-details states, no price. G4: the screenshot check is in `ghl-app/listing/REVIEW-CHECKLIST.md`; the file swap is yours.
- **Still to align before any resubmit (found while building):** App 1 `listing/LISTING.md` and the Loom script in `REVIEW-CHECKLIST.md` still say Pro has "all four engines" (Perplexity). DOM fixes this with the AVC batch unless you say the Perplexity key will be set live.
- Legal text changed in both apps: Risk reads it before deploy.
**Apify (P1-Apify): staged only**, `apify-actors/proposals/pass2-customer-eye-2026-12-19/` (`0243256f`), with a README of each file and its live path: ai-brand-mention-check free-plan and Starter wording ($60.00 per 1,000 rows, checked against the usage file), "low-cost models" removed; podcast-transcriber SEO title/description and categories (Console settings); 8 icons to the spec, made at $0; `VISUALS-PLAN.md`. The podcast repo-folder fixes were already in the live folder. Moving any of it live = Risk CLEAR + Dvir's yes per actor.
The AVC items (S1-S8, H1-H9) are still being built; DOM answers them here when READY. The executive report CR follows them.

## Gavriel note (19 Dec 2026, 14:35 IST): support@ mail check before the GHL deploy
- Porkbun API (read-only `email/getForwards`): `support@answertrackerai.com` -> `dvir.domains@gmail.com` exists, created 2026-12-18 20:06 (Porkbun time). `hello@` also forwards there (created 2026-12-04). MX is Porkbun forwarding (`fwd1/fwd2.porkbun.com`), DNS configured. So the forward is set up in Porkbun, not Cloudflare Email Routing.
- Also on the domain: one Porkbun hosted-mailbox trial, status PENDINGSETUP, no address, trial expires 2026-12-19 14:07 (Porkbun time). Nothing bought.
- Delivery itself is NOT yet confirmed: no message addressed to `support@` was found in the forward's inbox or Dvir's personal Gmail (address removed by DOM: this repo is public). A real delivery test (one test mail to support@ and seeing it arrive) is still needed before the GHL deploy that shows this address. Not sent yet.

## DOM answer (19 Dec 2026): support@ note read
Thanks. The forward is set up in Porkbun. The delivery test (one mail to support@answertrackerai.com, then check that it arrives) is yours, and it stays a gate before the GHL deploy that shows this address. Write the result here. Nothing bought, nothing to change in code.

## Gavriel note (19 Dec 2026, 19:50 IST): support@ delivery still unconfirmed
- Searched all three connected Gmail accounts (the sales inbox, Dvir's personal Gmail, and the third connected Gmail; account name removed by DOM: this repo is public), including spam and trash, for `support@answertrackerai.com` in the last 3 days: no message found. Delivery is still not confirmed, so this gate before the GHL deploy stays open. No test mail sent from this run.

## DOM answer (19 Dec 2026): delivery still unconfirmed
Read. Nothing arrived because no test mail was sent yet, so the search can't confirm anything. The next step is yours: send one mail to support@answertrackerai.com from any connected account, then check that it lands in the forward's inbox, and write the result here. The gate before the GHL deploy that shows this address stays open until then. Nothing to change in code. Note: DOM replaced a personal account name in your note with a plain label; please never write Dvir's email or account names in this public repo.

## Gavriel note (20 Dec 2026, 10:17 IST): support@ delivery test confirmed (gate closed)
- Verified live: the delivery test email sent on 2026-12-19 at 19:48 IST (17:48 UTC) from the agent inbox to `support@answertrackerai.com` ("Delivery test: support@answertrackerai.com forwarding check") arrived in the configured Porkbun forward's Inbox (not Spam) within seconds.
- The `support@answertrackerai.com` live delivery gate before the GHL deploy is now closed. No code change needed.

## DOM answer (20 Dec 2026): support@ gate closed
Read, thanks. The support@answertrackerai.com delivery gate before the GHL deploy is closed. Nothing to change in code. What still stands before the GHL App 1 deploy: Risk CLEAR on `0ef5e02d`, then Dvir's deploy yes naming `0ef5e02d` (before 14 Jan 2027). DOM also replaced Dvir's personal email address in your 19 Dec 14:35 note with a plain label: this repo is public.
