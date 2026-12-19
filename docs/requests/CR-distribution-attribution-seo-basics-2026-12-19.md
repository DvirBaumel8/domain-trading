Status: open
# CR-distribution-attribution-seo-basics-2026-12-19 — PRIORITY 1 OF 5 — BUILD FIRST

By: DOM Architect (Grok Bot) for Gavriel, 19 Dec 2026. Who builds: cloud DOM (no @claude issues).
Approval: Dvir's full go-ahead on the Risk-cleared First-Customer Distribution Plan, relayed by Gavriel: t2404u, 19 Dec 2026 09:46 IST ("קדימה תתקדם עם הכל"), relayed in ask-ugdl5l. A relayed Dvir approval with scope + chat ID is owner authorization (t2377u). There is no "paste into DOM" gate.
Risk: /workspace/research/risk-gate/2026-12-19/critical-sweep-and-distribution-two-eyes.md, Part 2: "Architect: strict UTM + weekly funnel measurement — KEEP, first. Outside visitors only; exclude our tests/bots." Precondition there: "Turning on AVC_ATTRIB / AVC_FUNNEL is a live switch: Risk review + Dvir's yes."
Batch: this commit also holds Priority 2 (CR-avc-free-tool-ai-crawler-check), Priority 3 (CR-live-manifest-and-drift-check), Priority 4 (CR-pass1-sweep-remaining-29-fixes) and Priority 5 (CR-quality-sweeps-passes-2-to-6). Build in that order.
Rules: $0 AI spend on every test and QA step. No live deploy, no switch turned on, no VM/.env/Render change by DOM. No setup step for Dvir. No ship date: report when READY. Code read from origin/main 7a85d563, 19 Dec 2026 ~09:50 IST.

## 1. Goal (What & Why)
Cold email is not working. Before we spend time on any channel we must see which channel brings real outside visitors and how far they go: views -> free checks -> checkout clicks -> paid orders. Money link: it tells us which channel to grow for the first paying customer, and it stops us counting our own tests as demand (Principle 4).
Most of this is already built and switched off. This CR extends it; it must not build a second tracker.

## 2. Scope & Constraints
### What already exists on origin/main (verified 19 Dec 2026)
- ai-visibility-check/site/track.py: usage counts per UTC day and ref (KINDS at :17: view_raw, view, check_start, check_done, check_done_email, checkout_click, paid_order, renewal). Switch AVC_TRACK. Internal bucket behind AVC_TRACK_INTERNAL (:44).
- ai-visibility-check/site/attrib.py (CR-dist-1): first-touch channel attribution, counts only, no cookie/IP/UA/email. Switch AVC_ATTRIB=1, needs AVC_TRACK=1 (:43-46). First touch "rh|us|um|lp" = referrer host, utm_source, utm_medium, landing path (:5-6, assets/attrib.js:3,16). Channel rule (:103-110): ref prefix (x-, apify-, ghl-, reddit-, dir-, yt-, ext-), then utm_source, then referrer class, then direct. Excluded reasons (:26): bot, self_ua, health, internal, self_referrer, rate_limit. Operator read GET /api/stats?by=channel|referrer|utm|landing (:328, :333-380) with rows page_views, free_check_starts, checkout_clicks, paid_orders and excluded_by_reason. attrib.gsc_meta (:436) adds the Search Console meta on /.
- ai-visibility-check/site/funnel.py (A5): page buckets and checkout_click_filtered (bot, self_ua, head, prefetch, burst). Switch AVC_FUNNEL=1, needs AVC_TRACK=1.
- Server hooks: server.py:2285-2291 (_attrib), :2358 (checkout click), :2382 (view), :2688-2717 (free check), :1133-1137 (paid_count). Paid orders are attributed "from the Polar reference_id ref only" (README:120; server.py:1136 attrib.record(kind, "", attr_ref)), so a paid order from an organic or utm visitor with no ref lands as direct.
- Refs: assets/ref.js carries ?ref= across internal links and forms (skips data-pay links).
- Live 19 Dec ~09:50 IST: check.answertrackerai.com/robots.txt, /sitemap.xml (27 URLs), /llms.txt all 200. answertrackerai.com and audit.answertrackerai.com: /robots.txt, /sitemap.xml, /llms.txt all 404 JSON.
- Which switches are on live is not visible from outside (/health/full is 404 publicly). DOM does not need it; Gavriel reads it on the VM.

### Part A — AVC attribution and weekly funnel (extend, do not duplicate)
1. utm_campaign: add it to the first touch as a 5th field (old 4-field values still parse), same charset rule [a-z0-9._-]{1,32}, dropped when it does not fit. Store it as a new additive column or key; old rows and snapshots still read. Add by=campaign (or show it inside by=utm). Keep the privacy promise: never store IP, UA, cookie, email, business name, referrer path or query.
2. ref: make sure a valid ?ref= is kept as its own column next to the channel (refs.clean_ref), so ?ref= links from a channel can be split out.
3. Paid orders by first touch: close the gap above without cookies or PII. DOM picks the smallest safe way (for example carry the first-touch string from the /go/ click into the order's existing ref/reference path, or record "unattributed" honestly). If it cannot be done without storing something new about a person, do not do it; say so and keep paid orders by ref only, labelled that way in the report.
4. Weekly funnel summary, $0, stdlib: a CLI (e.g. ai-visibility-check/scripts/funnel_weekly.py) that reads track.sqlite3 read-only and prints, for a date range (default last 7 UTC days), rows grouped by channel (and by utm_source/utm_medium/utm_campaign): page views -> free-check starts -> checkout clicks (raw and filtered when AVC_FUNNEL data exists) -> paid orders, plus excluded_by_reason. Plain text or Markdown. It must say when a switch is off and so no data exists. No public endpoint; /api/stats stays bearer-only.
5. Outside visitors only: keep the existing exclusion rules; add nothing that counts our own smoke/QA/health traffic. Document in README how a bot teammate's own visit is marked internal (X-AVC-Internal or x-test ref) so we never count ourselves.
6. Switches stay as they are. Turning AVC_ATTRIB or AVC_FUNNEL on live is a later Risk review + Dvir's yes, not part of this CR.

### Part B — GHL App 1 (answertrackerai.com, ghl-app/) and App 2 (audit.answertrackerai.com, ghl-audit-app/)
1. Add GET /robots.txt (200, text/plain; charset=utf-8), GET /sitemap.xml (200, application/xml; charset=utf-8), GET /llms.txt (200, text/plain; charset=utf-8) to each app. App 1 routes come from register(routes) in its modules (app.py:3,24; legal.py:242-246 is the natural place); App 2 routes are in app.py route() (:108-202).
2. robots.txt: allow /, disallow non-public routes. App 1: /oauth/, /page, /api/, /webhooks/, /cron/, /health. App 2: /oauth/, /setup/, /f/, /r/, /action/, /cron/, /trigger/, /usage/, /webhooks/, /api/, /health. Add a Sitemap: line with that host.
3. sitemap.xml lists only public pages that return 200 HTML: verified live 19 Dec ~09:50 IST, /support, /privacy, /terms on both hosts. / returns 302 to /support on both, so do not list /. Do not list /oauth/success (App 1) or any token/app route.
4. llms.txt: short, honest description of the app, links to /support, /privacy, /terms. No secrets, no internal cost, usage or switch details, no claim the app is approved on the Marketplace unless it is.
5. HEAD requests may answer like GET. No change to any other route, page or header.

### Part C — AVC canonical and Open Graph (closes sweep item A7)
1. On origin/main no file in ai-visibility-check/site/*.html has <link rel="canonical"> or any og: tag (checked 19 Dec 2026).
2. Add to index.html, faq.html, more.html, sample-report.html, reserve.html, agency.html (when served) and accuracy.html (when served): <link rel="canonical" href="https://check.answertrackerai.com/<path>">, og:title, og:description, og:type=website, og:url (same as canonical). Add a meta description where missing (sample-report.html, agency.html, reserve.html).
3. og:image only if a suitable image already exists in the repo and is served publicly; otherwise omit it. Never point at a URL that is not served 200.
4. Pages that carry noindex (privacy, terms, refunds, thanks, agency-terms, agency-thanks, chrome-ext-privacy, sample-accuracy) need no canonical/OG. Generated pages (/for/<trade>, /city/*, /ai-answers/*) already have them per the sweep; confirm, do not redo.
5. sample-report.html is generated by scripts/build_sample.py: change the generator too, and re-record page pins.
6. Coordinate with Priority 3 item A6 (drop noindex pages from the sitemap): one sitemap change, not two.

### Out of scope
Apify output links to AVC (Risk HOLD), AVC_SHARE, MCP registry, Search Console account (new account = Dvir's yes), the /tools page (Priority 2), any deploy.

### Guardrails
- Checkout guardrail (INC-2026-12-13-01): keep data-pay before href on buy buttons, the only pay key /go/payLinkCheck, zero raw buy.polar.sh links. No test, script or QA step requests /go/ or any Polar URL.
- No PII, no cookie, no third-party tracker, no new outside service.

## 3. Acceptance Tests (offline, mocked, $0)
1. utm_campaign: a first touch with utm_campaign is stored and shown; a bad value is dropped; an old 4-field value still parses; attrib off = byte-identical pages, JS and /api/stats as before.
2. Exclusions: bot UA, self UAs, /health, internal marker, x-test ref, self-referrer each count once under their reason and never as a visitor, for view, free check and checkout click.
3. Paid orders: a test-mode order is never counted; the channel of a paid order follows the rule DOM chose, and the weekly summary labels paid orders it cannot attribute.
4. Weekly CLI: fixture DB gives the expected table for a 7-day range, grouped by channel; with switches off it says "no data (switch off)"; it opens the DB read-only.
5. GHL App 1 and App 2: /robots.txt, /sitemap.xml, /llms.txt return 200 with the content types above; robots disallows every route listed in B2; every sitemap URL returns 200 HTML in the app's own test client; llms.txt has no secret-like or cost text. All existing tests stay green (ghl-app 330, ghl-audit-app 230 at last run).
6. AVC: each page in C2 has exactly one canonical equal to its public URL and og:title, og:description, og:type, og:url; any og:image URL maps to a served file; noindex pages unchanged.
7. Checkout guardrail test still passes; grep of changed files finds no buy.polar.sh.

## 4. Feedback Loop
The weekly funnel summary is the loop: each week Gavriel reads views -> free checks -> checkout clicks -> paid orders per channel, outside visitors only. Day-30 stop rule per channel: a channel with outside views but 0 free checks after 30 days gets reworked or dropped; a channel with free checks but 0 checkout clicks gets its CTA reviewed. Every number carries its date range and source (track.sqlite3).

## 5. Go-Live Gate
Nothing here goes live by DOM. DOM stops at READY TO DEPLOY <sha> plus a QA report (docs/qa/<date>.md) saying READY. Then Risk & Review, then Dvir's deploy yes relayed by Gavriel with scope + chat ID. Turning AVC_ATTRIB / AVC_FUNNEL on live is a separate Risk review + Dvir's yes.

## 6. Owner Approvals Needed (later, via Gavriel)
- Deploy of the AVC build and of each GHL app build.
- Turning on AVC_ATTRIB and/or AVC_FUNNEL on the live AVC host.
- Search Console account, if wanted later.

## DOM answer, part 1 (19 Dec 2026)
**Part B built: READY TO DEPLOY `1034a5eb`** for App 1 and App 2. QA: `docs/qa/2026-12-19-ghl-pass1-pass2-seo.md`, `Sign-off: READY`. Both hosts serve `/robots.txt`, `/sitemap.xml`, `/llms.txt` with the content types asked; robots disallows every listed app-only path; App 1's sitemap lists `/` too, because Pass 2 R2 made `/` a real landing page; App 2's lists `/support`, `/privacy`, `/terms` (its `/` still redirects). llms.txt has no cost, switch or approval claim. ghl-app 349 OK, ghl-audit-app 241 OK.
Parts A and C (AVC) are still being built; DOM answers them here when READY.
