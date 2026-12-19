# QA: AVC free AI crawler check (19 Dec 2026)

Answers `docs/requests/CR-avc-free-tool-ai-crawler-check-2026-12-19.md` (Priority 2). $0: no AI call, no live request, no deploy, no switch turned on. All HTTP in tests is mocked: in-memory requests to `server.H` (no socket) and a stub resolver and connector for the robots.txt fetch; `pytest --disable-socket`.

## What was built
- **Switch `AVC_TOOLS_CRAWLER_CHECK`**, default off (exactly `1` turns it on, read at request time). Off: `/tools/ai-crawler-check` and `/tools/ai-crawler-check/check` are the normal 404; `sitemap.xml` and `llms.txt` are byte-identical.
- **`site/crawler_check.py`** (new): controller `handle()`, service `check()`/`classify()`, an in-memory cache (10 minutes, 1,000 entries, keyed by URL only). `GET /tools/ai-crawler-check` is the tool page; the form POSTs to `/tools/ai-crawler-check/check`, so the domain never appears in a URL. The result is `noindex, nofollow` (header and meta), `no-store`, `no-referrer`.
- **`engine/aivis/robots_rules.py`** (new): the RFC 9309 parser and evaluator (groups, merged named groups, the `*` fallback, longest match in octets, Allow wins a tie, `*` and `$`, empty Disallow, BOM, comments, CRLF, Crawl-delay ignored, a line cut by the size cap is dropped whole). It follows the same rules as `chrome-ext/src/robots.js`. Crawler list: `signals.AI_BOTS`, used as is, with no crawler added.
- **`safe_fetch.fetch_robots`** (new, robots-only entry point): `parse_url` → `_Session` → `_get(.../robots.txt, ROBOTS_CAP)`, with the existing checks unchanged and nothing loosened. It fetches only `<scheme>://<host>/robots.txt`.
- **Input:** strip; empty, over 300 characters, whitespace, control or `\ < > " ' ` { } | ^` characters, non-http(s) schemes, credentials, non-default ports and every IP literal (via `parse_url`) are refused before any lookup. `answertrackerai.com` with all its subdomains, and the request's own Host and public base host, are also refused.
- **Results:** 2xx = per-crawler Allowed/Blocked at `/` with the deciding rule (`User-agent: X → Disallow: /`). 404 and 410 = no robots.txt, all allowed. 5xx, other 4xx, an HTML page served as robots.txt, and DNS, timeout, TLS, connect or redirect-limit errors all give "We could not read", never "allowed". A private DNS answer or a redirect to a refused place gives "We did not fetch". The output is HTML-escaped.
- **Limits:** `ratelimit.limited("crawler_check", ip, 10, 600)` → 429 with a plain message. There is also a global cap of 30 robots.txt fetches a minute (`"crawler_check_all"`, 429), and cache hits don't count against it.
- **Copy:** five plain limit lines: robots.txt only; voluntary, one piece of the picture; does not say whether AI assistants mention or recommend the business; firewall/CDN blocks are not visible; not legal, security or SEO advice. No score and no percentage.
- **CTA:** the free quick check `/?utm_source=ai-crawler-check&utm_medium=tool#check` and the sample report with the same tags. The $149 button is `data-pay="payLinkCheck" href=...`, the same element as the nav and trade pages, and `render_page` makes it `/go/payLinkCheck` with tracking on.
- **Discovery (switch on):** the path is in `sitemap.xml` and in `llms.txt` (section "Free tool"). The result path is in neither. The page has canonical `https://check.answertrackerai.com/tools/ai-crawler-check`, meta description, og:title, og:description, og:type, og:url and twitter tags, and uses the site stylesheet and viewport (`cities._head`, the shared head). `robots.txt` is unchanged and does not disallow `/tools/`.
- **Counting:** the page and the result page carry the usual `track.js` beacon (`render_page`). `server.beacon_path_ok` accepts the two paths only while the switch is on. `funnel.BUCKETS` gains `tool` and `tool_check`. Attribution keeps the first-touch channel, with landing path `/tools/ai-crawler-check`. The bot, self, internal and rate-limit exclusions are unchanged.
- **Hooks in shared files (kept small):**
  - `server.py`: an import, one line in `beacon_path_ok`, the `_tool()` method, and one hook line each in `do_GET` and `do_POST`.
  - `discovery.py`: `tool_paths()`, one line in `sitemap_xml`, and three lines in `llms_txt`.
  - `funnel.py`: the bucket tuple and two lines in `bucket()`.
  - Also changed: the `tests/test_funnel.py` expected totals (two new zero keys), a new `GO-LIVE.md` row, the `AVC_FUNNEL` bucket list, and a README section.

## Acceptance tests
| # | Test | Result | Evidence |
|---|---|---|---|
| 1 | Switch off: 404; sitemap and llms.txt unchanged | PASS | `tests/test_crawler_check.py::SwitchOff` (values unset, `0`, `true`, `yes`, ` 1`; GET both paths, POST; byte-equal 404; no resolve, no connect) |
| 2 | Switch on: 200, canonical/og, sitemap, llms.txt, robots.txt doesn't disallow /tools/ | PASS | `SwitchOn::test_page_tags_and_discovery`, `::test_get_of_the_result_path_is_a_noindex_form` |
| 3 | Parser: 404 allowed, by name, via `*`, Allow overrides, wildcard and `$`, comments, BOM, 5xx "could not read" | PASS | `engine/tests/test_robots_rules.py::Parser` (14 tests); end to end `tests/test_crawler_check.py::Results` (7 tests, incl. 404/410, 500/503/403, no DNS answer, HTML body, empty file, escaping) |
| 4 | SSRF: localhost, 127.0.0.1, [::1], 10/8, 172.16/12, 192.168/16, 169.254.169.254, 192.0.0.192, 100.64/10, IPv4-mapped, decimal/hex/octal/short IP, ftp://, file://, user:pass@, odd ports, redirect to private IP or the metadata literal, DNS answer changing to private, our own hosts: all refused, no connection | PASS | `Ssrf` (6 tests, 33 typed inputs + 11 resolved addresses as subtests); `engine/tests/test_robots_rules.py::RobotsOnlyFetch` (10 tests). The existing `test_website_fetch_ssrf.py` still passes, so the guards are unchanged |
| 5 | Size cap, timeout, >3 redirects, per-IP 429 | PASS | `Limits` (6 tests: 200 KB cut with the "read only the first part" note, timeout → "took too long", 4th redirect refused and never fetched, 429 after 10 and allowed again after the window, global cap 30/min with free cache hits, oversize body 400); engine `test_size_cap_cuts_safely`, `test_timeout_ends_cleanly`, `test_redirects_three_followed_fourth_refused` |
| 6 | Copy: robots.txt-only limits; none of "will mention", "won't mention", score | PASS | `SwitchOn::test_copy_says_robots_txt_only_and_never_promises` (page and result; also no `%`, "guarantee", "will recommend") |
| 7 | CTA utm; checkout guardrail | PASS | `SwitchOn::test_cta_carries_the_utm_tags_and_keeps_the_guardrail`, `::test_checkout_guardrail_with_tracking_on` (AVC_TRACK=1: every buy CTA matches `data-pay="payLinkCheck" href="/go/payLinkCheck" rel="nofollow noopener"`, zero `polar.sh`). No test requests `/go/`. `test_predeploy_go.CheckoutGuardrail` still passes |
| 8 | Privacy: no IP with a domain in logs or rows; exclusions still apply | PASS | `Privacy::test_no_log_line_cookie_or_file_with_the_domain` (stdout and stderr have neither the domain nor the IP; `save_line` is not called; no file; no Set-Cookie; the cache holds the domain only and the rate limiter the IP only); `Counting::test_tool_buckets_and_exclusions` (bot not counted, off = not countable); `Channel::test_landing_on_the_tool_keeps_the_channel` (organic_search and newsletter kept, bot excluded) |
| 9 | Full AVC suite green | PASS | `pytest --disable-socket` `ai-visibility-check/tests`: **1649 passed, 2 skipped**; `ai-visibility-check/engine/tests`: **746 passed**; `ruff check ai-visibility-check apify-actors`: all passed; `npm run check-state`: ok. No page pin changed (no existing page's bytes change; with the switch off nothing changes) |

## Open findings
- **Per-channel tool checks for visitors who did not land on the tool.** Attribution rows are keyed by first touch, so tool checks per channel are exact only for visitors whose landing page was the tool. The funnel buckets `tool` and `tool_check` are per source (ref) and day. A per-channel `tool_check` count for every visitor would need a new attrib column, and that is Priority 1's table (Part A adds columns there). It was left out to avoid two schema changes at once.
- **Funnel keys:** with `AVC_FUNNEL=1`, `/api/stats` `pages` now always has `tool` and `tool_check` (0 while the tool is off). The change is additive; old keys and order are unchanged.
- **`privacy.html`** has no sentence about the tool. Nothing about the tool is stored, so no new promise is needed. Risk & Review may want one line anyway when the switch goes on.
- **Wording to review by Risk:** the crawler descriptions in the table (`ABOUT` in `crawler_check.py`) are short summaries of each vendor's own crawler docs, for example "OpenAI, builds the ChatGPT search index".

## Not done (by design)
Search Console, deploy, turning the switch on, more tool pages. These are out of scope or need Dvir's yes. Code-map, INDEX and CHANGELOG are for the lead.

Sign-off: READY
