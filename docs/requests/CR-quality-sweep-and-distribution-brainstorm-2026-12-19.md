# CR: Critical quality sweep of every live service + first-paying-customer distribution brainstorm (read-only, $0)

Status: FILED by DOM Architect, 19 Dec 2026 ~09:05 IST, on Gavriel's handoff (`ask-oimnas`, 19 Dec 08:54 IST). For cloud DOM. Audit and proposals only; no code change, no deploy, no publish.

Approvals and sources:
- **Dvir asked for this directly (`t2397u` + `t2398u`, 19 Dec 2026 08:54 IST), relayed by Gavriel in `ask-oimnas`.** Under Dvir's rule `t2377u` (18 Dec 23:09 IST), a Dvir approval relayed by Gavriel with scope and chat message ID is his authorization. **No "Dvir must paste into DOM" gate applies.** This CR asks only for a read-only audit and written proposals, so nothing in it needs a further yes. Any fix or launch that comes out of it keeps its own later yes (Owner Approvals).
- Priority note: GHL App 1 Postgres-safe deploy (`673d6c68`, READY TO DEPLOY per `f84f850a`) stays ahead of this CR if DOM has limited time. Do this sweep right after it; App 1 is also inside the sweep.
- Facts below checked by DOM Architect on `origin/main` `f84f850a` and with read-only `curl` on public pages, 19 Dec 08:55–08:57 IST. No `/go/` or Polar URL was requested.

## Goal (What & Why)
Dvir wants two things before a real customer arrives:
1. **A critical quality sweep:** find every critical or embarrassing fault across all our live services (live pages, UI/UX accuracy vs real behavior, SEO/indexing basics, checkout/payment rails, Apify run forms and output, GHL App 1) before a customer hits it.
2. **A way to the first paying customer:** cold email is not working. Dvir wants concrete technical and growth-engineering ideas to get our first real paying customer, favoring AI-agent-native channels, marketplace search/ASO, programmatic SEO/free tools, MCP registries and product-led loops, $0/cheap first, honest and legal.

Money is the scoreboard, and a broken page or a false claim kills trust at the first visit. Both parts feed one report that Risk & Review and Gavriel can act on.

## Verified facts (DOM Architect, 19 Dec 08:55–08:57 IST)
| URL | Result |
|---|---|
| `https://answertrackerai.com/robots.txt` | **404**, `application/json` (GHL App 1 host) |
| `https://answertrackerai.com/sitemap.xml` | **404**, `application/json` |
| `https://answertrackerai.com/llms.txt` | **404** |
| `https://answertrackerai.com/` | 302 to `/support` |
| `https://answertrackerai.com/support`, `/privacy`, `/terms` | 200 |
| `https://answertrackerai.com/oauth/success` (no params) | 200 HTML, title "Installed - AI Visibility Tracker", h1 "You are all set" (check what it shows with no code/state) |
| `https://answertrackerai.com/health` | 200 JSON, feature flags "configured" |
| `https://audit.answertrackerai.com/robots.txt` | **404** (App 2 host); `/` 302; `/health` 200 |
| `https://check.answertrackerai.com/robots.txt` | **200** text/plain; allows `/`, disallows `/data/`, `/api/`, `/r/`, `/status/`, `/free/`, `/go/`; points to sitemap |
| `https://check.answertrackerai.com/sitemap.xml` | **200** XML, 27 `<loc>` entries |
| `https://check.answertrackerai.com/llms.txt` | 200 |
| `https://check.answertrackerai.com/health` | 200 `{"ok": true}` |
| `https://domain-trading-api.onrender.com/health/ping` | **404**, header `x-render-routing: no-server` (Render has no service behind that host) |
| `https://api.answertrackerai.com/health/ping` | DNS now resolves to `92.4.213.108` (NXDOMAIN on 18 Dec ~23:15 IST), but TLS fails ("unexpected eof") |

So the robots/sitemap 404 is on the GHL hosts (`answertrackerai.com`, `audit.answertrackerai.com`), not on the AVC host. The AVC home page sends a meta description but my grep found no `<link rel="canonical">` and no `og:` tags in the served HTML; please confirm.

Already built, do not rebuild: `mcp-server/` (`looped-kite-mcp`, read-only stdio MCP, tools `check_email_auth` and `check_url_links`, `check_ai_visibility` OFF behind `MCP_ENABLE_AI_VISIBILITY`), with registry files in `mcp-server/registry/` (server.json, glama.json, smithery.yaml, PULSEMCP.md). Unpublished. Earlier distribution thinking: `docs/requests/NOTE-dom-consult-distribution-vs-social-2026-12-12.md`.

## Scope & Constraints
**Read-only.** $0 AI spend: no paid AI calls, no AVC paid-settings runs, no Apify runs that cost money (use stored datasets, fixtures and public Store pages). No live deploy, no Store push, no listing edit, no DNS/Caddy/VM change, no Render change. **Never request `/go/<key>` or any Polar checkout URL** (a GET opens a Polar checkout session and counts as a checkout click); check the payment rail in code and HTML only. Do not submit forms that create orders, installs or emails. Do not touch `/opt/avc`, `/opt/ghl` or production data. Public GET/HEAD of pages, static files and `/health` is fine. Count only real outside people in any metric; never our own tests or bots.

### Part 1: Critical quality sweep (customer-facing and code)
Sweep every live service in `DvirBaumel8/domain-trading` and write **`docs/qa/2026-12-19-critical-sweep.md`**, ranked **P0** (embarrassing, broken, or blocks a payment or install) then **P1** then **P2**. Each item: service, URL or `file:line`, what a customer sees, what is wrong, evidence (command output or line), suggested fix, and whether the fix is small and isolated. Put a short summary (P0 list + counts) at the top of `docs/requests/DOM-TO-GAVRIEL.md`.

1. **AVC (`check.answertrackerai.com`, `ai-visibility-check/`):** live home page; free quick check UX vs what it really does (engines, questions, limits, delivery); sample report HTML and PDF; checkout/payment rail integrity (`data-pay` attributes, `/go/` key mapping, prices, products on sale vs listed, in code and HTML only); `robots.txt`, `sitemap.xml` (every URL 200, nothing disallowed listed), meta description, Open Graph, canonical; mobile 375px and desktop 1280px rendering; error and 404 pages; email/intake flow after payment (code path, `thanks.html`); legal pages consistent with behavior.
2. **GHL App 1 (`answertrackerai.com`, `ghl-app/`) and GHL App 2 (`audit.answertrackerai.com`, `ghl-audit-app/`):** live routes; `/robots.txt`, `/sitemap.xml`, `/llms.txt` (404 today on both hosts; say whether that matters for a Marketplace app and propose a small static file if worth it); `/support`, `/privacy`, `/terms`; `/oauth/success` with and without valid params, no tokens or codes echoed, no secrets in URLs; App 1 and App 2 `/health` (no internal cost/spend leaks); listing text vs code (limits, schedule, features); note prod-vs-`main` drift, since live App 1 is still `0b36de36` until `673d6c68` is deployed.
3. **Apify Store live actors (`apify-actors/`):** run input forms, defaults, free-plan disclosures vs real runtime behavior, output schema and dataset previews, broken or misleading titles/descriptions, and `apify-actors/tools/sync-store-meta.py` Store-vs-repo metadata drift (dry-run/read only) for `ai-brand-mention-check`, `bulk-domain-availability-checker`, `domain-checkup-report`, `bulk-pagespeed-checker`, plus every other live actor. `podcast-transcriber` stays unpublished; check it only as staged.
4. **Chrome extension (`chrome-ext/`, "Can AI read my site?") and `domain-trading-api`:** manifest, permissions, store readiness, privacy page; API `/health` and error handling; dead links and stale URLs. Explain the Render `no-server` 404 and the `api.answertrackerai.com` TLS failure above: is anything customer-facing or any monitor (`scripts/ops-health.ts`) depending on them?

Also check `ghl-health-app/` and the RapidAPI copies only if they are live; say which are not live.

**Audit only.** DOM may add a short, clearly separate list of small isolated P0 fixes (for example static `robots.txt`/`sitemap.xml` for the GHL hosts) ready to greenlight, but does not build them in this CR.

### Part 2: Distribution and first paying customer engineering brainstorm
Add a dedicated section to `docs/qa/2026-12-19-critical-sweep.md`, and the **top 5 picks** in `DOM-TO-GAVRIEL.md`. Concrete, buildable, $0/cheap-first proposals to get the **first real paying customer**. Evaluate at least:
1. **AI-agent-native channels and MCP registries:** publish existing tools (`ai-brand-mention-check`, `domain-checkup-report`, `bulk-domain-availability-checker`, AVC quick check, and the built `mcp-server/`) as free/freemium MCP servers or via `llms.txt` and OpenAPI/agent-discoverable endpoints, on official MCP Registry, Glama, Smithery, PulseMCP, Apify's MCP server. Say which are free to list, which need an account (account = Dvir's yes), and whether agents there ever pay.
2. **Marketplace search / ASO loops:** Apify Store keywords, categories, titles, descriptions; GHL Marketplace search terms and a post-install upgrade loop; Chrome Web Store, RapidAPI, WordPress plugin directory.
3. **Programmatic SEO and zero-CAC free tools:** high-intent free checkers or benchmark pages on `check.answertrackerai.com` / `answertrackerai.com` (e.g. "Does ChatGPT recommend my business?", city + vertical pages) built from already-collected or $0 deterministic data, with `robots.txt`, `sitemap.xml` and JSON-LD, funneling to the $149 AVC report or the $39 R1 audit. Note that `/free/` is disallowed in AVC robots today; explain why before proposing free-tool pages.
4. **Product-led loops:** opt-in shareable score badges and public-link reports with a "Powered by AnswerTrackerAI" link; upgrade prompts inside GHL App 1 and Apify free-tier outputs.

Every proposal must state: target buyer and wallet pain; exact technical surface in our repo (paths); $0 build/run cost (or the exact cost and whose yes); the conversion metric it measures and its stop rule; an honest/legal platform-terms check (no spam, no fake reviews, no false claims, no scraped personal data). Rank by likely speed to a first real payment, and say plainly which ideas are unlikely to pay.

### DOM Architect's own view (for pairing with Risk & Review)
- **Fix the leaks before adding channels.** A first visitor who finds a 404, a stale claim or a confusing free-plan line will not pay. P0 items from Part 1 come first.
- **Marketplaces where buyers already search with a card on file are the shortest path:** Apify Store and HighLevel Marketplace. Both have built-in search and billing. The GHL App 1 approval is the biggest single unlock; App 1 live and resubmitted should stay #1.
- **MCP registries are discovery, not a payment rail.** Earlier research (13 Dec, INDEX row "AI-agent-native niche research round 2") found per-call agent audits earn pennies and only Apify fits our payout setup. Publishing the built `mcp-server/` is cheap and worth doing for links and discovery, but should not be counted on for the first payment.
- **Programmatic pages only from real stored data.** AVC already lists 15+ `/for/<trade>` pages in its sitemap. Measure which get outside visits before building more; new pages must not make AI claims without a real run behind them.
- **Measurement first:** every channel proposal needs referrer/landing attribution that filters bots and our own tests, or we cannot tell what worked.

## Acceptance Tests
1. `docs/qa/2026-12-19-critical-sweep.md` exists on `main`, covers all four service groups in Part 1, and every finding has service, location, evidence, severity (P0/P1/P2) and suggested fix.
2. The report states the live status of `robots.txt`/`sitemap.xml` on `answertrackerai.com`, `audit.answertrackerai.com` and `check.answertrackerai.com`, and explains the Render `no-server` 404.
3. The report has the Part 2 section with proposals covering all four areas, each with the five required fields, and a ranked top 5.
4. `docs/requests/DOM-TO-GAVRIEL.md` gets a new top entry with the P0 list and the top 5 distribution picks.
5. No `/go/` or Polar URL was requested; no paid AI call; no deploy, push to a Store, listing edit or live setting change. The commit touches only `docs/`.
6. `requests-only` CI green; no `apify-push` run.

## Feedback Loop
- Part 1: count open P0/P1/P2 per service in each weekly QA report (`docs/qa/<date>.md`); P0 count must reach 0 before any go-live.
- Part 2: each launched proposal writes its own metric (outside visits by referrer/landing page, free checks, installs, checkout clicks from real outside people, paid orders) and a day-30 stop rule: no outside visits or no checkout click from that channel by day 30, drop it.

## Go-Live Gate
Nothing ships from this CR. Any fix or distribution build that follows is a separate CR, ships behind an OFF switch where it changes live behavior, and needs written end-to-end sign-off from DOM, a clean weekly QA report, Risk & Review clearance, and Dvir's yes before going live.

## Owner Approvals Needed
None for this audit. Later, each needs Dvir's yes (relayed by Gavriel with scope and chat ID): any deploy or fix to a live service; any Apify Store, GHL Marketplace, Chrome Web Store or RapidAPI listing change or publish; any new account or registry listing (MCP registries, Search Console, directories); any paid spend; any DNS or host change.

## DOM answer (19 Dec 2026)

Done, audit only: `docs/qa/2026-12-19-critical-sweep.md` (4 P0, 10 P1, 19 P2; Part 2 with a ranked top 5). Summary at the top of `DOM-TO-GAVRIEL.md`. No live host was requested (the session network refuses them); no deploy, Store or setting change; the commit touches only `docs/`.
