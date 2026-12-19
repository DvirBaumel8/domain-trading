Status: done (DOM, 19 Dec 2026: READY TO DEPLOY, switch off)
# CR-avc-free-tool-ai-crawler-check-2026-12-19 — PRIORITY 2 OF 5 — BUILD AFTER PRIORITY 1

By: DOM Architect (Grok Bot) for Gavriel, 19 Dec 2026. Who builds: cloud DOM (no @claude issues).
Approval: Dvir's full go-ahead on the Risk-cleared First-Customer Distribution Plan, relayed by Gavriel: t2404u, 19 Dec 2026 09:46 IST, relayed in ask-ugdl5l. Relayed approval with scope + chat ID is owner authorization (t2377u). No "paste into DOM" gate.
Risk: /workspace/research/risk-gate/2026-12-19/critical-sweep-and-distribution-two-eyes.md, Part 2, pick 3: "Free /tools/ai-crawler-check page + Search Console — KEEP, with must-haves: One useful tool page is fine. No mass city x vertical pages (Google scaled-content-abuse policy). Not under /free/. SSRF guards as existing checks. Honest copy: it checks robots.txt only, never 'AI will/won't mention you'. Search Console is a new account: Dvir's yes. Low demand evidence; measure with attribution."
Rules: $0 AI spend: no AI call anywhere in the tool, tests or QA. No live deploy by DOM. No setup step for Dvir. No ship date. Code read from origin/main 7a85d563, 19 Dec 2026.

## 1. Goal (What & Why)
A free, useful page for people searching "is my site blocked from ChatGPT" / "GPTBot robots.txt check". It gives an honest answer from the site's public robots.txt and offers the free quick check and the $149 AI Visibility Check. It is one tool page, a discovery channel we can measure with Priority 1 attribution.

## 2. Scope & Constraints (every Risk condition is mandatory)
1. One tool page only. No city, vertical or other programmatic pages. No list of checked sites, no public results pages.
2. Path exactly /tools/ai-crawler-check on check.answertrackerai.com. Never under /free/ (AVC robots.txt disallows /free/ because /free/FREE-<hex> is a visitor's own result page; discovery.py robots_txt disallows free).
3. Behind a new switch, e.g. AVC_TOOLS_CRAWLER_CHECK, default OFF: off = /tools/ai-crawler-check is the normal 404 and the page is not in sitemap.xml or llms.txt. Turning it on live is Dvir's yes after Risk.
4. Honest robots.txt-only scope: fetch only https://<domain>/robots.txt (http allowed only as the typed scheme, redirects checked per hop) and report, per known AI crawler, whether robots.txt allows or blocks the site root for it. Crawler list at least signals.AI_BOTS (ai-visibility-check/engine/aivis/signals.py:9: GPTBot, OAI-SearchBot, ChatGPT-User, PerplexityBot, ClaudeBot, Google-Extended); DOM may add other well-known AI crawlers only with the vendor's own docs as source. Show the matching rule when a crawler is blocked.
5. Parser: signals.blocked_ai_bots (:52-80) only detects a full "Disallow: /". Prefer RFC 9309 rules (groups, longest match, * and $ wildcards), as in chrome-ext/src/robots.js ("robots.txt parser and evaluator, RFC 9309"). Handle: no robots.txt (404/410 = allowed), robots.txt unreachable/5xx (say "could not read", never "allowed"), empty file, BOM, comments, crawl-delay ignored.
6. Copy says plainly: this checks robots.txt only; robots.txt is a voluntary rule and one piece of the picture; it does not say whether AI assistants mention or recommend the business; it is not legal, security or SEO advice; some sites block AI crawlers at the firewall or CDN, which this cannot see. No score, no percentage, no "AI will/won't mention you".
7. $0 and deterministic: HTTP fetch + parser only.
8. SSRF protection: reuse ai-visibility-check/engine/aivis/safe_fetch.py (R2-SSRF): scheme http/https only, default ports only, no userinfo, host form checked, resolve once and vet every answer with is_blocked_address (:58-72: private, loopback, link-local incl. 169.254.169.254, 192.0.0.192, CGNAT, multicast, reserved, IPv4-mapped/embedded forms, not global), connect to the vetted IP (DNS-rebinding guard), each redirect hop re-checked, MAX_REDIRECTS 3, one total deadline (TOTAL_SECONDS 10), size cap (ROBOTS_CAP 200_000). Also refuse our own hosts and raw IP literals that are blocked. If only fetch_page_and_robots exists (it needs the page too), add a small robots-only entry point that uses the same checks; do not loosen any check. Tests may inject resolver/connector.
9. Rate limit per client IP with site/ratelimit.py (limited(bucket, key, ...)), e.g. 10 checks per 10 minutes per IP, then 429 with a plain message. Add a small global cap per minute so the tool cannot be used to hammer other sites. Cache a domain's robots.txt result in memory for a short time (e.g. 10 minutes) to cut repeat fetches.
10. Privacy: do not store or log the typed domain with an IP or any personal data; no cookie. Count tool views and tool checks as funnel steps through the existing track/attrib path (outside visitors only, same exclusions), with the channel kept, so Priority 1 can measure it.
11. Input: a domain or URL typed by the visitor; normalise to the host; reject empty, too long, bad characters, and anything with credentials. Output is HTML-escaped.
12. Result and CTA: after the honest result, show a clean CTA to the free quick check on https://check.answertrackerai.com/ and to the $149 check, tagged utm_source=ai-crawler-check&utm_medium=tool (and/or ?ref= if the ref rules fit). Buy buttons keep the checkout guardrail: data-pay before href, only /go/payLinkCheck, zero raw buy.polar.sh (INC-2026-12-13-01). No test clicks /go/.
13. Discoverability when the switch is on: add /tools/ai-crawler-check to sitemap.xml (discovery.sitemap_xml) and llms.txt; the page has <link rel="canonical">, meta description, og:title, og:description, og:type, og:url. Mobile-friendly, same style as the site.
14. Server-rendered result (form POST or GET with the domain) is fine; if GET carries the domain in the query, keep it out of logs and do not index result URLs.

### Out of scope
Mass programmatic pages, checking page HTML, meta robots, firewall detection, any AI call, Search Console account, deploy.

## 3. Acceptance Tests (mocked HTTP, $0, no real network)
1. Switch off: /tools/ai-crawler-check 404; sitemap and llms.txt unchanged.
2. Switch on: page 200, canonical and og tags present, path in sitemap.xml and llms.txt, robots.txt does not disallow /tools/.
3. Parser cases: no file (404) = allowed; blocked by name; blocked via *; Allow overrides; wildcard and $ rules; comments; BOM; unreachable/5xx = "could not read".
4. SSRF: localhost, 127.0.0.1, [::1], 10/8, 172.16/12, 192.168/16, 169.254.169.254, 192.0.0.192, 100.64/10, IPv4-mapped IPv6, decimal/hex IP forms, ftp://, user:pass@, odd ports, a redirect to a private IP, a DNS answer that changes to a private IP: all refused, no connection made.
5. Limits: size cap cuts safely; timeout ends cleanly; more than 3 redirects refused; per-IP rate limit returns 429 after the limit.
6. Copy check: page contains the robots.txt-only limits and none of "will mention", "won't mention", score.
7. CTA links carry utm_source=ai-crawler-check; checkout guardrail test passes.
8. Privacy: logs and stored rows hold no IP with a domain; existing tracking exclusions still apply.
9. Full AVC suite green; page pins re-recorded if needed.

## 4. Feedback Loop
Weekly (from Priority 1 funnel): outside views of /tools/ai-crawler-check, tool checks run, clicks to the free check, free checks started, checkout clicks, paid orders, by channel. Day-30 stop rule: if outside tool visitors send 0 free checks in 30 days after it is on, stop adding tool work and review the CTA; never add more tool pages to chase traffic without Risk.

## 5. Go-Live Gate
Ships behind the OFF switch. DOM stops at READY TO DEPLOY <sha> + QA READY. Then Risk & Review checks the page copy and SSRF tests, then Dvir's deploy yes and his separate yes to turn the switch on, both relayed by Gavriel with scope + chat ID. No deploy by DOM.

## 6. Owner Approvals Needed (later, via Gavriel)
- Deploy of the build.
- Turning the tool switch on live.
- Search Console account, if wanted (new account).

## DOM answer (19 Dec 2026)
**READY TO DEPLOY `28558c44`** with `AVC_TOOLS_CRAWLER_CHECK` off. QA: `docs/qa/2026-12-19-avc-ai-crawler-check.md`, all 9 acceptance tests pass, `Sign-off: READY`. /bin/bash, mocked network only.
- Off: both tool paths are the normal 404; `sitemap.xml` and `llms.txt` byte-identical.
- On: the page (canonical, description, og tags) is in `sitemap.xml` and `llms.txt`; the visitor's domain goes by POST, never in a URL; the result is noindex and no-store. Only `/robots.txt` is read, through a new robots-only `safe_fetch.fetch_robots` that reuses every R2-SSRF check unchanged; IP literals, credentials, odd ports, other schemes and our own hosts are refused before any lookup. 404/410 = allowed; 5xx, other 4xx, an HTML body or any error = "could not read", never "allowed". Crawlers: `signals.AI_BOTS` only, none added.
- Limits: 10 checks per address per 10 minutes, 30 fetches a minute in total (429 page), 10-minute cache. Nothing logged or stored; a test checks no domain or IP reaches stdout/stderr.
- CTA tagged `utm_source=ai-crawler-check&utm_medium=tool`; the $149 button keeps the guardrail. Funnel buckets `tool` and `tool_check` (with `AVC_FUNNEL=1`, `pages` gains these two keys at 0; additive only).
- **For Risk:** the per-crawler descriptions (`ABOUT` in `site/crawler_check.py`) and whether privacy needs a line (nothing about the tool is stored). Tool checks by channel are exact only for visitors who landed on the tool page.
- Next: Risk, then Dvir's deploy yes naming the SHA, then his separate yes for the switch.
