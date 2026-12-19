Status: open
# CR-avc-executive-report-fixpack-2026-12-19 — AVC $149 REPORT: BOARDROOM-GRADE EXECUTIVE REPORT (HTML + PDF) + $0-AI COPY-PASTE FIX PACK — BUILD RIGHT AFTER PASS 2

By: DOM Architect (Grok Bot) for Gavriel, 19 Dec 2026. Who builds: cloud DOM (no @claude issues).
Authorization: Dvir explicitly approved **Option B** on 19 Dec 2026 13:53 IST (t2453s12677, relayed by Gavriel): keep AVC at **$149** and rebuild the HTML + PDF deliverable into a boardroom-grade executive report plus a $0-AI Copy-Paste Fix Pack (`site/fixpack.py`); keep the **$39 R1 Accuracy Audit** and the **$79/mo Monthly Retainer** parked **OFF** until the first $149 sales. A relayed Dvir approval with scope + chat ID is owner authorization (t2377u). There is no "paste into DOM" gate. No setup step for Dvir. No ship date: report when READY.
Queue position: **build this CR right after Pass 2 `docs/requests/CR-pass2-customer-eye-fixes-2026-12-19.md`** (pushed b9889f49 + 4a78a514). Priority 0 and Priorities 1-5 keep their existing order. Build each overlap with Pass 2 once (see "Builds on Pass 2" below).
Rules: $0 AI spend on every build, test and QA step. No live deploy, no VM /opt/avc, mode.env or Caddy edit by DOM. Code read from origin/main 4a78a514 (19 Dec 2026 11:36 IST).

## 1. Goal (What & Why)
Dvir (19 Dec 12:22 IST, t2452u): "either it's too expensive OR it needs to be a PERFECT document." The evidence agrees. The live sample PDF (6 pages, checked 19 Dec 12:23 IST) is a plain Helvetica text export: page 1 opens with a raw "(refunds.html)", code labels "(web-search)" / "(model-memory)", no charts, no executive summary, and generic fixes ("Give each service it offers its own page"). A competitor gives away a free 9-page PDF with a branded cover, a you-vs-competitor chart and a color-coded matrix. AVC has 0 paid orders and 13 confirmed outside visits since 8 Dec (Revenue/daily snapshot, 19 Dec). Dvir chose to keep $149 and make the document match the price. This CR turns the paid report into a document a busy owner can forward to a partner or web developer, and adds ready-to-paste drafts tied to that buyer's own run.

## 2. Scope & Constraints
### Sources (on the bot box; DOM cannot read these files, so the specs are copied into this CR)
1. /workspace/research/sweeps/owner-avc-price-vs-deliverable.md (AVC Owner, 19 Dec ~12:35 IST): teardown 2.1-2.5, Option B plan steps 1-7.
2. /workspace/research/sweeps/owner-avc-pass3-growth-spec.md (AVC Owner, 19 Dec ~11:32 IST, revised after Risk): section 1.2 item 3 Fix Pack contents + honesty line, 1.3 fixpack.py, Tool A/B guardrails.
3. /workspace/research/sweeps/pass3-risk-verdict.md (Risk & Review, 19 Dec ~11:55 IST, delta re-check: 1a CLEAR on spec text, with build conditions).
4. /workspace/research/strategy/2026-12-19-paid-audit-deliverable-pricing-research.md (19 Dec ~12:30 IST): section 2b anatomy, section 4 "perfect $149 document" spec.
5. Supporting, for item 5 only: /workspace/research/sweeps/owner-avc-honest-opinion.md "Upgrade 2" (free-check gap preview, Google grounding terms).

### Builds on Pass 2 (do not redo, do not contradict)
- Pass 2 S1 (anonymizer alias bug), S2 (remove "lowest NPI" rule), S3 (sites.duke.edu), S4 (broken question English; "No fix below has a proven, stable effect" moved/reworded; the website note), S5 (sample nav/end block/footer), S6 ("In your paid report these are the real business names."), S7 (PDF refund line -> "check.answertrackerai.com/refunds.html"; "By AI assistant" kept on one page), S8 (sample first screen: verdict, 3 KPI tiles, top-6 chart, one-line "About this sample", plain mode labels "Web search" / "Model knowledge", no placeholder chip wall, US dates). This CR keeps all of those and puts them into the new executive template.
- Pass 2 held items stay held except the two Dvir approved in t2429s12625 (agency $59 tier removal, support@ email). Publisher-name unification stays held.
- Contact email in the report footer/contact line: `support@answertrackerai.com` (approved t2429s12625), never dvir.domains@gmail.com.

### Code facts on origin/main 4a78a514 (so DOM does not re-discover them)
- PDF: engine/aivis/report_pdf.py is fpdf2 with core fonts only ("Text is limited to the PDF core font (Latin-1)", :5; Helvetica set at :79-:267). requirements.txt pins fpdf2>=2.8,<3, pillow, pypdf (tests). No font files are in the repo today.
- report_pdf.build already accepts brand, logo_png, accent, prepared_for, contact_line, footer (:3).
- Refund text: engine/aivis/report_parts.py:34-35 REFUND_LINE contains "(refunds.html)". Mode note :30-31 uses "web-search" / "model-memory".
- Website intake already exists: site/thanks.html:11 `<label>Website</label><input name="website" maxlength="200">`; engine/aivis/order.py intake_website():170 rejects bad URLs, ports other than 80/443 and userinfo; a literal IP is treated as no website (:219-221). The website check runs only when given (:784-795) and never fails an order. order.py:871-872 sets WEBSITE_NOT_READ when a website was given but not read.
- Missing-website text: engine/aivis/reasons.py:121-124 NO_WEBSITE "Your website was not part of this check."; sample wording "The practice's website was not part of this check."
- Website signals: engine/aivis/signals.py AI_BOTS :9, LOCAL_TYPES :10, blocked_ai_bots :52, analyze :82, fetch_and_analyze :98 (uses safe_fetch.py SSRF guards). Cited hosts: engine/aivis/sources.py.
- Stored fixture for $0 tests: engine/tests/fixtures/sample-2026-12-18/ (answers.json, order-log.json, register-snapshot.json).
- "done-for-you fix pack": site/monthly_copy.py:26 TERMS_FIXPACK is a strip guard (removed at :206-211). monthly_copy.py:116 and :129 say the monthly plan "does not include a fix pack".
- Switches follow the AVC_* pattern (AVC_MONTHLY, AVC_SHARE, AVC_FUNNEL ...), default off.

### Feature switch
- One new switch, e.g. **`AVC_EXEC_REPORT`**, **default OFF** (unset = off). With it off, every paid report, the PDF, the public sample and the free-check result render exactly as after Pass 2 (byte-identical where pinned).
- It covers all six items below: executive page 1, designed PDF, Copy-Paste Fix Pack, website-intake wording, free-check bridge, new sample.
- Turning it on is a later step (Go-Live Gate). DOM does not set it anywhere live.

### Item 1 — Branded cover / executive Page 1 (HTML + PDF)
Page 1 (HTML first screen and PDF page 1) contains, in this order:
1. Clean executive header: "AI Visibility Check" brand mark, "Prepared for [business name]", "[trade] · [city, state]", report date written out ("December 18, 2026"), report ID small.
2. Headline visibility verdict in one plain sentence built only from this run, e.g. "AI named [business] in 0 of 72 answers; it named [top competitor] in 18% of answers." Paid reports use real business names.
3. KPI tiles (3): answers that named this business (e.g. "0 of 72"), other businesses AI named instead, top competitor share. Labels in plain English (Pass 2 S8 labels).
4. **Visual bar chart: the buyer vs the top 3 named local competitors**, share of answers, buyer bar visually distinct, values printed next to bars. If fewer than 3 competitors were named, show the ones that exist; invent nothing.
5. **"Top 3 findings"**: three short findings, each tied to evidence in this run (counts/sources from the stored result).
6. **"3 first actions"** ("Do these first"): the top 3 rows of the Ranked Action Table (item 3), each naming who does it.
7. Move off page 1: raw methodology, engine/mode explanations, the sample explanation box, disclaimers, and the refund text. Put them at the end (methodology/appendix) or as one short footnote. Refund text uses the full-URL wording from Pass 2 S7 ("Refund policy: check.answertrackerai.com/refunds.html").
8. Zero leaks anywhere in the report: no "refunds.html" filename, no "(web-search)" / "(model-memory)" labels, no internal file names, no ISO-only dates in customer text, no repeated disclaimer (the medical/not-advice line once, at the end).

### Item 2 — Designed print/boardroom PDF
1. Embedded clean typography instead of Helvetica: vendor one open-license font family (e.g. Inter or Source Sans 3, SIL OFL) with regular + bold, plus its license file, under the AVC tree. Subset-embed through fpdf2 add_font. No network fetch at build or render time. Keep proper dashes/quotes if the font supports them (today report_pdf.py replaces them).
2. Real styled tables: header row, row striping or rules, aligned numbers. The question-by-question evidence is a table, not "Claude: Not named; Gemini: Not named" lines.
3. Vector bar charts drawn by fpdf2 (no headless browser, no external image service): buyer vs top 3 competitors, and cited sources by type (practice sites / directories / review sites) where the data exists.
4. Clean page breaks: never split a table heading from its rows, never split "By AI assistant" mid-table, keep headings with the block that follows, no orphan section title at the bottom of a page.
5. **Color-coded question-by-engine matrix**: rows = questions, columns = ChatGPT / Gemini / Claude, cells = named / not named / could not check, with a small marker plus text (not color alone, for print and color-blind readers). Where an answer gave a reason, show the quoted excerpt labelled "Excerpt from the AI answer" (verbatim, as Pass 2 S4 says).
6. **Competitor matrix**: competitor x question type (service, quality, price, emergency, location ...), share of answers; quoted reason where one exists; if none, say what the cited sources show instead. No invented reasons.
7. Header with business name, footer with page "n of N", report ID and refund URL. Scorecard tiles do not wrap labels mid-phrase.
8. HTML and PDF show the same numbers and the same section order.

### Item 3 — Built-in deterministic $0-AI Copy-Paste Fix Pack (`ai-visibility-check/site/fixpack.py`)
New module. Input: the buyer's stored run result (result.json / stored answers) + website signals if a website was given and read. Output: an HTML section "Your copy-paste fixes" in the paid report, PDF pages, and plain-text copy blocks. Templates only, **no LLM call, no new AI spend**. Same input gives the same output (deterministic). Each item says: what we checked, what we found (evidence from this run), and the text to paste. Priority, effort and owner per item.

Contents:
1. **LocalBusiness JSON-LD draft** (matching schema.org type from signals.LOCAL_TYPES: Dentist, Attorney, HVACBusiness, Plumber ...): business name, trade, city/state; phone/website/address only if the buyer gave them, else placeholders like "[street address]". Shown when no local schema was found, or when the website was not checked (then say "we could not check whether your site already has this").
2. **FAQPage JSON-LD draft + FAQ text**: 5-8 questions from the run's own question list for the trade; **answers are placeholders only** (e.g. "[Your answer: hours, services, insurance accepted]"). The generator never writes claims about the business.
3. **Service-page outline templates** for the question types where competitors were named and the buyer was not: headings plus placeholder sentences the owner fills with true facts.
4. **Opt-in robots.txt AI-crawler snippet** (OAI-SearchBot, ChatGPT-User, GPTBot, PerplexityBot, ClaudeBot, Google-Extended) **only if** a website was given and signals.blocked_ai_bots found a block. Presented as the buyer's choice. It is added to the buyer's existing robots.txt; it never replaces or removes existing rules.
5. **llms.txt draft**: business name, one-line description placeholder, links to service pages (from the sitemap only if readable within the existing safe fetch).
6. **Cited-directories checklist**: the exact directories/review sites AI cited for competitors in this run (e.g. yelp.com, healthgrades.com), with citation counts from the stored run, each with "check your own listing there". A list only.
7. **Ranked Action Table**: columns Action / Impact / Effort / Owner, Owner is "You" or "Your web developer". Ordered by priority. Every row points to its draft or checklist item.

**Risk & Review guardrails (pass3-risk-verdict.md 1a items 5-7, 1b Tool B items 1-4, delta re-check "1. AVC Pass 3"; growth spec 1.2 item 3). All are build conditions:**
- R1 Wording: call it **"copy-paste fix drafts"** / "Copy-Paste Fix Pack of ready-to-paste drafts". Never "done-for-you", "we fix", "we will fix", "fix it for you", "we submit listings". (Polar AUP: no done-for-you or outreach services.)
- R2 **Automated test proving "done-for-you fix pack" never renders**: no served page or report output (terms, refunds, home, more, thanks, paid report HTML, PDF text, public sample HTML/PDF, free-check result, monthly plan page) contains "done-for-you fix pack", in **every** switch state (AVC_EXEC_REPORT, AVC_MONTHLY, AVC_SHARE, AVC_ACCURACY on and off). Keep the monthly_copy.py:26 strip guard.
- R3 Honesty line on every Fix Pack (HTML and PDF): "These are ready-to-paste drafts. You or your web person add them to your site and listings. We do not change your website, and no fix guarantees that an AI assistant will name your business." Keep the no-guarantee line, but do not open the fix section with a discouraging caveat (Pass 2 S4).
- R4 Not included, and said so: no done-for-you edits, no posting, no outreach, no ranking promise. **Zero outreach instructions** and **zero review-solicitation instructions**; the citation checklist contains no instruction to create reviews or to create listings on behalf of others.
- R5 **Zero ranking/revenue guarantees**: no "will rank", "will be named", "more customers", "guarantee".
- R6 FAQ drafts: placeholders only, never auto-written claims about the business (FTC). Not offered as a way to get rich results or AI mentions. Honesty line next to the FAQ draft.
- R7 robots.txt snippet: "Allowing AI crawlers is your choice." Never removes existing rules silently.
- R8 JSON-LD output safety: inside JSON-LD string values escape `</script>` and `<!--` (e.g. as `<\/script>` and `\u003C!--`) so buyer-supplied text (business name, city, website) cannot break out of the script block. Escape HTML in every preview/copy block of JSON-LD, llms.txt and FAQ text. Length-limit buyer fields.
- R9 Privacy/logging: if any Fix Pack or intake field is handled server-side, POST only, never put field values in the URL query string, and do not log field values (name, address, phone, website).
- R10 Private only: named competitors and the Fix Pack appear only in the buyer's private report (HTML/PDF). Never on a public page. The public sample uses the masked aliases from Pass 2.
- R11 Scope note next to copy buttons: drafts help machines read business details; check the output before publishing; the buyer is responsible for what they publish.
- R12 Monthly plan untouched: do not change monthly_copy.py wording, MONTHLY_PRICE_USD, or AVC_MONTHLY. The monthly Fix Pack and its copy changes are parked (see Out of scope).

### Item 4 — Optional website URL at intake
- The website field already exists on thanks.html:11. Make it clearly invited and optional: label "Your website (optional, lets the report include website checks and tailored fix drafts)", placeholder "https://www.example.com".
- Keep the existing validation (intake_website: http/https, ports 80/443 only, no userinfo, literal IPs dropped). If the site is fetched, use only the existing safe_fetch path (SSRF guards: private/loopback/link-local/metadata IPs blocked, redirect re-check, size and time caps). If the website is used only to fill drafts, no fetch is needed. Website failures never fail an order.
- With a website read: the report and Fix Pack use the website findings.
- Without a website: no website checks run, and the report says so in **one** plain line in the methodology/notes, not as a numbered fix: "Website not provided. Add your website to your order and we'll include website checks (search-engine access, structured data, city mentions)." (Pass 2 S4 wording).
- No paid report (HTML or PDF) says "The practice's website was not part of this check." or "Your website was not part of this check." as a fix.
- If a privacy wording change is needed because the website is fetched for the Fix Pack, list the exact sentence for Risk & Review; do not ship new privacy text without its read.

### Item 5 — Personalized free-check result bridge ($0 extra AI)
On the free-check result screen (12 of 13 outside visitors ran a free check; snapshot 19 Dec):
1. New block "What the full report adds for [business name]": uses the visitor's own business name, trade, city and the competitor names the free check already returned. Lists paid sections with the visitor's own labels, e.g. "24 customer questions for [trade] in [city], asked of ChatGPT, Gemini and Claude", "Which of these [N] competitors AI names most", "Which sites AI cites for [city] [trade]", "Your copy-paste fix drafts". If the free check returned no competitor names, leave that line generic; do not invent names.
2. **Zero invented numbers**: show only counts that come from the visitor's own result or from the fixed paid-report settings (24 questions x 3 assistants). No blurred fake content, no fake scores.
3. **Private to that result** (Google grounding terms, owner-avc-honest-opinion Upgrade 2): the block renders only for the visitor who ran the check, on that result and its own private result link. Noindex, no shareable public page, not stored for reuse, never used in outreach.
4. Delivery and refund reassurance right beside the $149 CTA, matching the site's current promises: "Delivered within 2 business days after payment and completed intake. Full refund if we do not deliver within 5 business days." Use the exact existing wording from discovery.py:95/:101 if it differs.
5. The $149 button keeps the checkout guardrail (data-pay="payLinkCheck" before href="/go/payLinkCheck").
6. No email capture field in this block (13 Dec red-team D5 consent finding; AVC has no mailer).
7. $0 extra AI: no extra model call; built from the free-check result JSON already returned.

### Item 6 — Sample report regeneration
- Regenerate the public `sample-report.html` and `sample-report.pdf` with the new executive template and a sample Fix Pack, from the **stored 18 Dec answers** via scripts/build_sample.py ($0, no new paid run).
- Zero PII/NPI leakage: keep the Pass 2 S1 anonymizer fix (every alias correct), S2 (no NPI selection rule), masked competitor aliases, no real practice name anywhere, no placeholder chip wall (Pass 2 S8).
- Keep Pass 2 S5 (nav, end block with free check, $149 button, PDF link, footer) and S6 ("In your paid report these are the real business names.").
- The new sample is committed but only served when AVC_EXEC_REPORT is on; with the switch off the Pass 2 sample is served. Publishing it live is part of the deploy yes.
- If build_sample.py --png or the sample PNG pin depends on the page, update the generator and pins together.

### OUT OF SCOPE / PARKED OFF
- AVC price stays **$149**. No price test, no new tier.
- **$39 R1 Accuracy Audit** and **$79/mo Monthly Retainer**: parked OFF until the first $149 sales. No monthly wording, price, Polar product or AVC_MONTHLY change. No monthly upsell placements.
- Faster delivery promise ("same day / minutes"): strategy item, not approved here. Keep the current delivery wording.
- Agency white-label PDF redesign: not in this CR. If the shared renderer changes agency output, keep agency output unchanged while the switch is off and report any difference.
- Gemini web-search grounding change, new paid sample run, listing video, publisher-name unification.
- Zero extra AI spend per report; $0 AI spend on all tests/QA (stored fixtures and fake providers only).
- Checkout-link guardrail (INC-2026-12-13-01): data-pay before href, /go/payLinkCheck, zero raw buy.polar.sh; never fetch /go/ or Polar URLs in any test.
- No live deploy, no /opt/avc, mode.env or Caddy edits. DOM stops at READY TO DEPLOY <sha> + docs/qa/<date>.md saying READY.

## 3. Acceptance Tests (offline, mocked, $0)
1. Switch off: paid report HTML, PDF, public sample HTML/PDF and free-check result are identical to the Pass 2 build (pins unchanged).
2. Switch on, page 1 (HTML + PDF text of page 1): "Prepared for", written-out date, one verdict sentence, 3 KPI tiles, buyer-vs-top-3 chart, "Top 3 findings", "3 first actions"; no methodology paragraph, no refund text, no sample box on page 1.
3. Whole report HTML + extracted PDF text: 0 hits for "refunds.html)", "(refunds.html", "web-search", "model-memory"; each disclaimer appears at most once.
4. PDF fonts: pdffonts shows embedded fonts, not only Helvetica. Tables render as tables; charts are vector.
5. Page breaks: render every PDF page to PNG (pdftoppm) for the stored fixture and for a fixture with many competitors; "By AI assistant" and each table stay on one page unless longer than a page; no heading orphaned at a page bottom.
6. Matrix: question-by-engine matrix has one cell per question x assistant, text marker plus color; quoted reasons are verbatim excerpts.
7. fixpack.py: deterministic (same fixture twice = identical output); no network and no provider call (network guard in tests); JSON-LD parses as JSON; a business name containing `</script>` or `<!--` is escaped in JSON-LD and HTML-escaped in previews; FAQ answers are placeholders only; robots.txt snippet only when a block was found; llms.txt present; checklist lists only hosts cited in the fixture with stored counts.
8. Ranked Action Table has Impact, Effort and Owner columns; Owner values only "You" or "Your web developer"; rows ordered by priority.
9. Wording: case-insensitive grep of all rendered outputs finds none of "done-for-you", "done for you", "we fix", "we will fix", "fix it for you", "guarantee", "will rank", "ask for reviews", "leave a review", "request reviews", "contact the directory", "outreach". Honesty line present on every Fix Pack. R2 test passes in every switch state.
10. Website: intake accepts a normal https URL, rejects bad schemes/ports/userinfo, drops literal IPs; with no website, exactly one plain note and no "website was not part of this check" fix; with a website, no such line. SSRF tests for the fetch path stay green.
11. Free-check bridge: rendered from a stored free-check result; contains the visitor's business name/trade/city and returned competitor names; every number shown exists in that result or is the fixed 24 x 3 setting; result carries noindex; no email field; delivery + refund line beside the CTA; $149 button has data-pay before href and /go/payLinkCheck.
12. Sample: regenerated sample HTML/PDF built from stored 18 Dec answers; anonymizer test from Pass 2 S1 still passes; no "lowest NPI"; no real practice name; served only with the switch on.
13. Price and parked products: $149 unchanged; AVC_ACCURACY and AVC_MONTHLY untouched; monthly_copy.py unchanged.
14. Checkout guardrail test passes; all AVC suites green; pins re-recorded where pages change on purpose, and listed in the QA report.

## 4. Feedback Loop
- Measure with the existing funnel/attribution (AVC_FUNNEL / AVC_ATTRIB, Priority 0 QA CR), counting only real outside people: free-check result views -> $149 checkout clicks -> paid orders, per source, before vs after the switch is on.
- After each real paid order, record refunds, support questions about the report, and delivery time (counts only, no customer data in public files).
- Review after the rebuilt report is live and about 100 confirmed outside visits (estimate threshold from the strategy file): if outside visitors reach checkout but none buys, report it to Gavriel; any price test is Dvir's decision.
- Visual regressions found by later passes go to incidents-log.csv with the preventive check.

## 5. Go-Live Gate
Nothing here goes live by DOM, and the switch stays OFF. DOM stops at **READY TO DEPLOY <sha>** and a QA report **docs/qa/<date>.md saying READY**, which includes the visual PDF check: side-by-side screenshots of the HTML report and every PDF page (switch off vs on), the page-break check, and pdffonts output. Then: Risk & Review reads the built report, Fix Pack wording, intake wording, bridge and sample; then Dvir's deploy yes naming the SHA; then Dvir's separate yes to turn AVC_EXEC_REPORT on. DOM's written end-to-end sign-off and the latest weekly QA report must both exist before go-live.

## 6. Owner Approvals Needed (later, via Gavriel)
- Deploy of the build that contains this CR (SHA named by DOM).
- Turning AVC_EXEC_REPORT on.
- Any later price change or un-parking of the $39 R1 or $79/mo plan.
