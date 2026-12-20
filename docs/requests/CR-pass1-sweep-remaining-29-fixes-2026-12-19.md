Status: open
# CR-pass1-sweep-remaining-29-fixes-2026-12-19 — PRIORITY 4 OF 5 — BUILD AFTER PRIORITY 3

By: DOM Architect (Grok Bot) for Gavriel, 19 Dec 2026. Who builds: cloud DOM (no @claude issues).
Approval: Dvir's standing order, relayed by Gavriel: t2405u, 19 Dec 2026 09:47 IST, relayed in ask-kh4wmj: fix ALL remaining findings from Pass 1 (docs/qa/2026-12-19-critical-sweep.md) and verify every one is closed. Relayed approval with scope + chat ID is owner authorization (t2377u). No "paste into DOM" gate.
Rules: $0 AI spend on tests and QA. No live deploy, Store push, Store sync, resubmit or unpublish by DOM. No setup step for Dvir. No ship date. Code and live state read from origin/main 7a85d563 and public GETs, 19 Dec 2026 ~09:50 IST.

## 1. Goal (What & Why)
Pass 1 found 33 items: 4 critical (P0), 10 important (P1), 19 small (P2). Customers should not meet any of them. Close every remaining item, or map it to work already done or to another CR, and prove it with a closure checklist.

## 2. Scope & Constraints
### Status of all 33 items (verified 19 Dec 2026)
P0 (4):
| ID | Status |
|---|---|
| A1 AVC thanks.html intake "Preview mode" | Fixed 346e9ea9 (+ A1b free-check app.js in 4fe768fd). Gavriel reports deployed. Verify only. |
| G1 App 1 "Usage this month: $" | Fixed 346e9ea9 / 4fe768fd ("and" kept). Gavriel reports deployed. Verify only. |
| P1-apify podcast-transcriber public with old build | NOT a code fix: owner decision (unpublish waits for Dvir's yes). Track in Priority 3 manifest as known drift. Do not push or unpublish. |
| D1 domain API contract names Render | Fixed 346e9ea9 (release 7.13.0), render.yaml removed eb7d1408 (7.13.1). Verify only. |

P1 important (10):
| ID | Status / target |
|---|---|
| A2 AVC raw JSON 404 for pages, /r/, /status/ | OPEN. Live 19 Dec: /no-such-page-xyz = 404 application/json {"error": "not found"}. Build a small styled HTML 404 for non-/api/ GETs; keep JSON for /api/. Update pins/tests that assert the old body. |
| A3 sample practice's real name in public repo | OPEN, founder call. Replace the name with a placeholder in current files (scripts/build_sample.py, engine/tests/fixtures/sample-2026-12-18/, CR assets) and re-pin, WITHOUT writing the real name anywhere in the change, commit message or report. Do not rewrite git history or change repo visibility: that is Dvir's decision. Mark "current files closed; history = Dvir decision". |
| A4 AVC privacy "AI assistants" says only paid reports send data | OPEN, legal text. Say the free check also sends the customer-style question. Risk & Review must read the new sentence. |
| G2 App 1 trial cap not disclosed | Fixed 4fe768fd (terms, success page, LISTING.md). Verify only. |
| G3 App 1 Run now ignores kill switch | Fixed 4fe768fd. Verify only. |
| B1 App 2 listing/terms promise unbuilt installer settings | OPEN. ghl-audit-app/listing/LISTING.md:9,11,13 and static/terms.html:10 still claim brand name/logo/colours, leads to own webhook, daily/monthly limits you set. Cut those claims until a settings screen exists. Terms are live: deploy needs Dvir's yes. |
| B2 App 2 install redirects to missing /oauth/success | OPEN. ghl-audit-app/install.py:255 still redirects to BASE_URL + "/oauth/success"; live /oauth/success = 404 (19 Dec). Add a static, honest /oauth/success page (no secrets, noindex). |
| S1 bulk-pagespeed-checker Store title old | OPEN, code part only: add N3kP7mY8JfUQ1LsDo to tools/sync-store-meta.py ACTOR_IDS. Running the sync or pasting in Console = Dvir's yes. |
| S2 ai-brand-mention-check Store description old | OPEN, code part only: add mRBZmcvl4GYbW1zqn to ACTOR_IDS and remove the stale "Not pushed yet" TODO (sync-store-meta.py:24). Sync = Dvir's yes. |
| D2 rollback/defaults point at Render | Fixed 346e9ea9 / eb7d1408. Verify only. |

P2 small (19):
| ID | Status / target |
|---|---|
| A5 "about 1 minutes" | OPEN. site/assets/app.js:92 uses eta_min; handle singular. |
| A6 sitemap lists noindex pages | DONE (20 Dec, `bc7e77ef`): `discovery.NOINDEX_PAGES` (/privacy.html, /terms.html, /refunds.html) stay out of `sitemap.xml`; `test_sitemap_has_no_noindex_page` fetches every sitemap URL and fails on a noindex page. |
| A7 no canonical/OG | Covered by Priority 1 Part C. Do not redo; confirm in the checklist. |
| A8 missing period after "without web search" | OPEN. site/index.html:38 paragraph still ends "...without web search</p>". |
| A9 "several times" wording | OPEN. discovery.py:71 and :499; route through cost_cut_mode() like the agency page. |
| A10 GO-LIVE.md stale "off-planned" rows | OPEN (docs). Update from Gavriel's VM read only if DOM has that read recorded; otherwise mark "needs VM read by Gavriel". GO-LIVE.md is not under docs/requests; DOM edits it. |
| G4 App 1 install errors are raw JSON | OPEN. oauth.py:159-183: one small HTML error page, no code/token/location id echoed. |
| G5 /oauth/success says "installed" to anyone, no noindex | OPEN. legal.py INSTALLED (:184-186) and installed() head (:222+): use "If you just installed..." wording and add noindex. Keep eb7d1408 paused wording. |
| G6 App 1 /health lists configured providers | OPEN. Live /health returns features {...configured}. Public {"ok":true,"version":...}; detail only behind the cron bearer. Check ops monitors do not depend on features. |
| G7 App 1 browser 404 is JSON | OPEN. HTML 404 for Accept: text/html. (robots.txt part is Priority 1 Part B.) |
| B3 App 2 /health shows live_ai, live_billing, warnings | OPEN. Live confirmed. As G6. |
| B4 App 2 old /f/ or /r/ link gets JSON | OPEN. HTML 404 on /f/ and /r/ for browsers. |
| B5 App 2 README says "nothing deployed" | OPEN (docs). README.md:64. |
| S3 ACTOR_IDS lacks 4 public actors | OPEN, code only. apify-actors/tools/sync-store-meta.py (tools, not an actor folder). |
| S4 docs say "5 public" actors | OPEN (docs). CLAUDE.md:10 and tools/apify_guard.py:29; Store has 8 public priced actors. |
| S5 cold-start README says free plan "0 rows" | OPEN (docs). proposals/cold-start-2026-12-16/README.md:22 says "free Apify plan: 0 rows"; code now gives a 1-question sample. |
| S6 ai-brand-mention-check version 0.3 vs built 0.2.9 | OPEN. Live folder apify-actors/ai-brand-mention-check/.actor/actor.json:6 is "0.3". Stage only (see safety rule); align with the real build numbering DOM knows. |
| C1 chrome-ext STORE-NOTES stale lines | OPEN (docs). |
| M1 mcp-server registry repository.url | Not a fix now: at submit time (MCP publish needs Dvir's yes). Mark "deferred to submit". |

Count: of the 29 important + small items, 3 are already fixed (G2, G3, D2), 1 is covered by Priority 1 (A7), 1 is deferred (M1), 24 need work or verification here.

### Safety rules
1. Any change to an actor's own files under apify-actors/<actor>/ MUST be staged under apify-actors/proposals/pass1-sweep-2026-12-19/<actor>/ and never touch live apify-actors/<actor>/ folders, so apify-push.yml cannot rebuild a Store actor. Today apify-push.yml auto paths are bulk-domain-availability-checker, sitemap-url-extractor, broken-link-auditor, domain-checkup-report, bulk-dns-email-auth-checker. Repo-level tools (apify-actors/tools/) and proposals/ docs are not actor folders; keep them code/docs only and run no sync.
2. Moving staged actor changes live needs Risk CLEAR + Dvir's per-actor yes, later.
3. Legal text changes (A4, B1) go to Risk & Review before deploy.
4. Checkout guardrail (INC-2026-12-13-01): data-pay before href, only /go/payLinkCheck, zero raw buy.polar.sh; no test or QA step requests /go/ or Polar.
5. Do not print the sample practice's real name (A3).

## 3. Acceptance Tests (offline, mocked, $0)
1. A closure checklist in the QA report with one row per ID (all 33): status closed / already fixed (commit) / covered by Priority 1 / deferred (reason) / waiting for Dvir (reason), with file:line evidence.
2. A2, G7, B4: browser GET of an unknown page returns 404 text/html with a home link; /api/ keeps JSON.
3. B2: App 2 GET /oauth/success returns 200 HTML, noindex, no secret.
4. G5: success page wording and noindex; paused wording unchanged.
5. G6, B3: public /health has no features/flags; detail behind bearer.
6. A5, A6, A8, A9: text and sitemap checks; sitemap has no noindex URL.
7. S1-S3: ACTOR_IDS holds all 8 public actors; no sync run.
8. git diff shows no change under live apify-actors/<actor>/ folders; no apify-push run.
9. All suites green; pins re-recorded where pages change.

## 4. Feedback Loop
The closure checklist is the loop: 29/29 accounted for, and Passes 2-6 (Priority 5) re-check each closed item so a fix cannot silently regress. Any item that comes back is logged in incidents-log.csv with its preventive check.

## 5. Go-Live Gate
DOM stops at READY TO DEPLOY <sha> (and staged actor tree hashes) + QA READY with the checklist. Then Risk & Review, then Dvir's deploy yes per host, relayed by Gavriel with scope + chat ID. Store sync, Console edits, actor moves and the podcast decision are separate yeses.

## 6. Owner Approvals Needed (later, via Gavriel)
- Deploy of AVC, App 1, App 2 builds.
- Apify Store text sync (S1, S2, S3) and any staged actor move (S6).
- A3: whether to rewrite git history or make the repo private.

## Gavriel note (19 Dec 2026, ~09:55 IST): P1-apify owner decision
Dvir decided at 19 Dec 2026 09:48 IST: keep podcast-transcriber public for now ("לא, להשאיר כרגע באוויר"). In the closure checklist mark P1-apify "owner decided 19 Dec 2026 09:48 IST: stays public for now; old build 0.1.6 tracked as known drift in the Priority 3 manifest". It is not waiting for Dvir. Do not push or unpublish.

## DOM answer, part 1 (19 Dec 2026): GHL, Apify, Chrome, domain API rows
Built on `main`, nothing deployed or synced. QA: `docs/qa/2026-12-19-ghl-pass1-pass2-seo.md` and `docs/qa/2026-12-19-apify-pass1-pass2-staging.md`, both READY.
| ID | Status |
|---|---|
| G1, G2, G3 | already fixed (`346e9ea9`, `4fe768fd`), re-verified |
| G4 | closed `1034a5eb`: App 1 install errors are a small HTML page; no code, token or location id shown |
| G5 | closed `1034a5eb`: "If you just installed..." + noindex; paused wording kept |
| G6, B3 | closed `1034a5eb`: public `/health` = `{ok, version}`; detail only with the cron bearer. No monitor read `features` (checked `scripts/ops-health.ts`, workflows); the `qa/` scenarios now send the bearer. **Any VM check of yours that reads `features`, `live_ai` or `warnings` must send the bearer too.** |
| G7, B4 | closed `1034a5eb`: browsers get an HTML 404; `/api/` keeps JSON |
| B1, B2 | closed `1034a5eb` (= Pass 2 G2): unbuilt settings claims cut; App 2 `/oauth/success` static, noindex. Legal text: Risk reads first |
| B5 | closed `1034a5eb` |
| S1, S2, S3 | code part closed `0243256f`: `ACTOR_IDS` lists all 8 public actors (ids equal the manifest), stale TODO gone. **No sync run: the Store text sync is Dvir's yes** |
| S4 | closed `0243256f`: CLAUDE.md says 8 public priced actors; `apify_guard.py` comment |
| S5 | closed `0243256f` |
| S6 | staged `apify-actors/proposals/pass1-sweep-2026-12-19/ai-brand-mention-check/` (version 0.2, aligned with the 0.2.x builds). Moving live = Risk + Dvir's yes |
| C1 | closed `0243256f` |
| M1 | deferred to MCP submit |
| D1, D2 | already fixed (7.13.0 / 7.13.1), re-verified |
| P1-apify | owner decided 19 Dec 2026 09:48 IST: stays public for now; old build 0.1.6 tracked as known drift in `ops/live-manifest.json` |
The AVC rows (A1-A10) are still being built; DOM adds them here with the full 33-row checklist when READY. Priority 5 (Passes 2-6) starts only after that.
