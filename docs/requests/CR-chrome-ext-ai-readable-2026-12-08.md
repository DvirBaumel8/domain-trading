Status: done

# CR-chrome-ext-ai-readable-2026-12-08: free Chrome extension "Can AI read my site?" (line L5)

Status: filed 8 Dec 2026 by DOM Architect, from Gavriel's ask (the money map and the shortlist agree on L5). **Code and tests only.** No store listing, no developer account, no spend, no upload, no paid AI call (not in the extension, not in tests), no deploy. Open ONE PR to main; do not push to main. **At most 2 rounds.** Nothing in `ai-visibility-check/` changes.

Who: DOM Architect, via Gavriel. Context: `docs/requests/LINES-buildable-shortlist-2026-12-08.md` (section 0: the line must be built and run by bots, with zero ongoing work from Dvir) and `/workspace/company/digital-products/money-map-2026-12-08.md`.

## Why

L5 is the one new line with its own traffic (Chrome Web Store search) that costs nothing to run: no server, no AI call, no payment inside the extension. It is a free technical check of one page. Its job is to lead site owners to the AVC free check, which answers the question the extension cannot: whether ChatGPT, Gemini and Claude actually mention the business. The extension is honest about that gap. Real outside traffic to the site today is about 0, so this is a bet on a new channel, not a measured win.

## Decisions already made (do not change)

1. **Manifest V3. No server of ours, no analytics, no remote code, no account, no storage.** Nothing about the page or the user is sent anywhere. The only network requests are ones the user's browser makes to the **same website the user is checking** (listed in "Network" below).
2. **Permissions: exactly `activeTab` and `scripting`.** No `host_permissions`, no `optional_host_permissions`, no `content_scripts`, no `background` service worker, no `storage`, no `tabs`, no `web_accessible_resources`. Why (see "Permission design"): the page's own files are fetched **from inside the open tab**, which is same-origin, so no host permission is needed; `activeTab` shows no install warning and is granted only when the user opens the popup.
3. **Free, no payment, no login.** Nothing is sold in the extension. Its only money path is a link to the AVC free check.
4. **Every link to `check.answertrackerai.com` carries `?ref=ext-chrome`** and nothing else (no utm, no page address, no business name). One constant, one helper, one test.
5. **A check that could not run says "unknown". It never says "pass".** Never a fake score. Never "will rank in ChatGPT".
6. **New top-level folder `chrome-ext/`**, its own `package.json`, its own tests, its own CI job (staged workflow file, see "CI").
7. **Plain JavaScript (ES modules) with JSDoc. No bundler, no TypeScript build, no framework, no runtime dependency.** What the tests run is what the zip ships.

## What exists today (build on it)

- Site: `check.answertrackerai.com`. `GET /?ref=<tag>` and `GET /sample-report.html?ref=<tag>` are public pages. The ref sanitizer is `ai-visibility-check/site/refs.py::clean_ref`: `[A-Za-z0-9._-]{1,32}`, lower-cased, invalid input dropped. TRACK (`site/track.py`) buckets a ref by shape: `allowed()` accepts the prefixes `x-`, `apify-`, `ghl-`, `reddit-`, `dir-`, `yt-`, a few names, `email-...` and `e01..e99`. **`ext-chrome` is a valid ref but is not an allowed shape today: TRACK counts it under `other`.** This CR does not change that (it touches no AVC code); see "Open question 1".
- Precedent for a staged workflow file the bots cannot install: `ghl-app/ci/ghl-app-tests.yml`. Precedent for a drift test against another folder's source: `ghl-audit-app` `netguard`.
- The root Node project (`package.json`, `vitest.config.ts` with `include: ['tests/**/*.test.ts']`, `tsconfig.json`) does not see `chrome-ext/`. Keep it that way: do not edit any root file.

## What the user sees

One popup, 360 px wide, opened by the toolbar icon. Order top to bottom:

1. **Header:** "Can AI read my site?" and the site's host name (text only, escaped).
2. **Summary** (one sentence, see "Summary"), then the always-present line: "This is a technical check of what a crawler can read. It does not show whether ChatGPT, Gemini or Claude mention your business."
3. **Three groups of rows**, 21 rows in all: "AI crawlers (robots.txt)" 12 rows, "This page" 7 rows, "Files" 2 rows. Each row: a status icon **and the status word** (never colour alone), the check name, one plain sentence, and for warn and fail one line starting "How to fix:". Rows with `info` or `pass` have no fix line.
4. **Button "Check again"** (re-runs everything; no cache).
5. **Call to action** (a link styled as a button): "See if ChatGPT, Gemini and Claude actually mention your business" → `https://check.answertrackerai.com/?ref=ext-chrome`.
6. **Footer links:** "See a sample report" → `https://check.answertrackerai.com/sample-report.html?ref=ext-chrome`; "How these checks work" → the bundled `about.html` (lists every check, what it reads and its source URL; no site link, no network).

Both site links open in a new tab with `rel="noopener noreferrer"`. That is the complete list of links to the site (**2 links, both `ext-chrome`**). The extension adds no address, host name or page data to any link.

### Status words (the whole vocabulary)

| Status | Word shown | Meaning | Counts in the summary |
|---|---|---|---|
| `pass` | Pass | Nothing to fix | yes |
| `warn` | Worth fixing | Does not block reading, but weakens it or is a gap | yes |
| `fail` | Problem | Likely stops a bot from reading the page, or keeps the page out of search | yes |
| `unknown` | Couldn't check | The check could not run; the reason is shown | counted separately |
| `info` | Info | Informational only (llms.txt; a training bot blocked on purpose) | no |

`pass` is only ever produced when every input the check needs was read successfully.

### Pages the extension cannot check

If `scripting.executeScript` is refused or fails (browser pages such as `chrome://`, the Chrome Web Store, the PDF viewer, `file://` without file access, a blank tab, another extension's page), show **no rows and no summary**, only: "This page can't be checked. Chrome does not let extensions read browser pages, the Web Store or local files. Open the website you want to check and click the icon again." This is the "permission denied" path: nothing may show "pass".

## Permission design (and why)

- **`activeTab`:** granted only when the user opens the popup (a user gesture), only for that tab, and revoked when the tab navigates to another origin (https://developer.chrome.com/docs/extensions/develop/concepts/activeTab). It shows no warning at install. It is what lets the popup read the tab's URL and inject code.
- **`scripting`:** to run one bundled function in the open tab with `chrome.scripting.executeScript({ target: { tabId, allFrames: false }, func: collectPageFacts })` (https://developer.chrome.com/docs/extensions/reference/api/scripting). `func` runs from the extension's own package: it is not remote code.
- **Why no host permission:** the injected function runs in the page's origin, so `fetch('/robots.txt')` and `fetch(location.href)` are **same-origin** requests and need no extension permission. Content scripts follow the page's origin and CORS rules since Chrome 85 (https://developer.chrome.com/docs/extensions/develop/concepts/network-requests, https://www.chromium.org/Home/chromium-security/extension-content-script-fetches/); host permissions would not lift that anyway. A popup `fetch` to the site would be cross-origin and would need a host permission, which is why the popup never fetches.
- **Why not `optional_host_permissions` requested on click:** it works, but it adds a permission prompt per site, adds a "denied" branch, and widens the store review ("request the narrowest permissions" — https://developer.chrome.com/docs/webstore/program-policies/permissions). It is the **documented fallback** if the manual smoke test (below) shows that same-origin fetches from the tab are blocked on common sites: `optional_host_permissions: ["https://*/*","http://*/*"]`, requested with `chrome.permissions.request` on a "Check robots.txt and files" click, with "denied" → those rows "unknown". Do not build the fallback in round 1. If the smoke test forces it, it is the round-2 item.
- **Known limits, shown as "unknown" and never as "pass":** a cross-origin redirect of `/robots.txt` (for example to another host) fails under CORS; a page whose own service worker or security policy blocks the request; a request that times out (8 s each).

### Network (the complete list, all from the open tab, all same-origin, all `credentials: 'omit'`, all `GET`)

1. the open page's own URL (to read the raw HTML and the response headers, with `Accept: text/html`);
2. `/robots.txt`;
3. `/llms.txt`;
4. `/sitemap.xml`, plus at most 2 further **same-origin** `Sitemap:` URLs found in robots.txt (a cross-origin one is not fetched).

At most 6 requests, each with an 8 s timeout and a size cap (page 3 MiB, robots.txt 512 KiB, the other files 64 KiB read, then the stream is cancelled). No retries. No other request of any kind (`XMLHttpRequest`, `sendBeacon`, `WebSocket`, `EventSource` and `fetch` to any other origin are forbidden and a test scans for them).

## The checks (21 rows). Name, input, rule, exact words.

Everything below is the contract; tests compare the strings in `src/messages.js` verbatim. `{x}` is a placeholder. Text from the page (title, URLs, names) is shown as text only (`textContent`), never as HTML, and cut at 120 characters.

### Group 1: AI crawlers (robots.txt), 12 rows

Input: the `/robots.txt` response and the open page's path and query. Rules follow RFC 9309 (https://www.rfc-editor.org/rfc/rfc9309.html); see "Robots parser".

| Bot (robots.txt token) | Class | What it is, and what blocking it does | Source |
|---|---|---|---|
| `OAI-SearchBot` | search | OpenAI's search crawler. Sites opted out "will not be shown in ChatGPT search answers, though can still appear as navigational links". | https://developers.openai.com/api/docs/bots |
| `GPTBot` | training | OpenAI's crawler for training its models. Independent of OAI-SearchBot. | https://developers.openai.com/api/docs/bots |
| `ChatGPT-User` | user | Fetches a page when a person asks ChatGPT about it. OpenAI: "robots.txt rules may not apply" to it. | https://developers.openai.com/api/docs/bots |
| `Claude-SearchBot` | search | Anthropic's search crawler. Disabling it "may reduce your site's visibility and accuracy in user search results". | https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler |
| `ClaudeBot` | training | Anthropic's crawler for model training. | same page |
| `Claude-User` | user | Fetches a page when a person asks Claude about it. Disabling it may reduce visibility "for user-directed web search". | same page |
| `PerplexityBot` | search | Perplexity's crawler "designed to surface and link websites in search results"; "not used to crawl content for AI foundation models". | https://docs.perplexity.ai/docs/resources/perplexity-crawlers |
| `Google-Extended` | training | A robots.txt control token only (no separate crawler): whether crawled content may train future Gemini models or be used for Gemini Apps and Vertex AI grounding. It does not affect inclusion in Google Search. | https://developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers, https://www.seroundtable.com/google-extended-seo-36865.html |
| `Applebot-Extended` | training | A control token only: it "does not crawl webpages"; pages that disallow it "can still be included in search results" (Applebot does the search crawling). | https://support.apple.com/en-us/119829 |
| `CCBot` | training | Common Crawl's crawler; Common Crawl publishes an open web archive that others can use. | https://commoncrawl.org/ccbot |
| `Bingbot` | search | Bing's crawler. Copilot uses Bing's search index, so blocking Bingbot "can prevent" use by Copilot; Bing lists blocking Bingbot as a practice to avoid. | https://www2.bing.com/webmasters/help/Webmaster-Guidelines-30fba23a |
| `Googlebot` | search | Google Search's crawler. Google says AI Overviews and AI Mode use the same crawling and indexing as Search. | https://developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers, https://searchengineland.com/google-says-normal-seo-works-for-ranking-in-ai-overviews-and-llms-txt-wont-be-used-459422 |

Added to Gavriel's list on purpose: **`Claude-User`** (Anthropic documents three robots: ClaudeBot, Claude-User, Claude-SearchBot) and **`Googlebot`** (the real gate for Google's AI features). `Claude-SearchBot` is documented, so it is in. `Perplexity-User` is left out (Perplexity says it "generally ignores robots.txt").

Per bot, compute `state`: `allowed`, `blocked_site` (the rule for `/` disallows), `blocked_page` (`/` allowed, but the open page's path is disallowed), or the file state (`missing` = 404/410/401/403, which RFC 9309 treats as allowed; `unreachable` = 5xx or 429, which RFC 9309 treats as "everything disallowed"; `html` = a 200 with an HTML content type, treated as missing; `error`/`timeout` = could not read). Then:

| Class | allowed / missing / html | blocked_page | blocked_site | unreachable | error or timeout |
|---|---|---|---|---|---|
| search | pass | warn | **fail** | warn | unknown |
| user | pass | warn | warn | warn | unknown |
| training | pass | info | info | warn | unknown |

Words (`{Bot}`, `{Product}` and `{effect}` come from the table above):

- **pass** (search, user): "Allowed. {Bot} can read this page." For `missing` add " (no robots.txt found, so nothing is blocked)."
- **pass** (training): "Allowed. {Bot} may use this page for training. Block it only if you want that."
- **fail** (search, `blocked_site`): "Blocked. Your robots.txt tells {Bot} not to read your site{rule}. {effect}" Fix: "Remove the `Disallow: /` that applies to {Bot}{or *}, or add a group `User-agent: {Bot}` with `Allow: /`."
- **warn** (search, `blocked_page`): "This page is blocked for {Bot} by the rule `{rule}`." Fix: "Remove or narrow that rule if you want this page used."
- **warn** (user, `blocked_page` or `blocked_site`): "Blocked. {Bot} fetches a page when a person asks about it. {effect}" Fix: "Allow {Bot} in robots.txt if you want people to be able to ask about your site."
- **info** (training, blocked): "Blocked. Your site is excluded from training for this crawler. That is a valid choice, and it does not stop the search or answer bots, which are listed separately."
- **warn** (`unreachable`): "robots.txt returned a server error ({status}). Crawlers that follow the standard treat that as 'everything blocked' until it recovers." Fix: "Make /robots.txt answer 200 or 404."
- **unknown**: "Couldn't read robots.txt ({reason})." (no fix line) The reason is one of: "the request was blocked", "it took longer than 8 seconds", "it redirected to another site".

`{rule}` is " by `Disallow: /`" with the pattern and, if the winning group was the wildcard, " (the `*` group)".

### Group 2: This page, 7 rows

**2.1 `meta-robots` "Indexing rules (meta robots and X-Robots-Tag)".** Input: `<meta name="robots|googlebot|bingbot|applebot" content>` from the **raw HTML**, and every `X-Robots-Tag` response header value (an optional leading `agent:` token targets one bot). Directives read: `noindex`, `none` (= noindex + nofollow), `nosnippet`, `max-snippet:0`. Case-insensitive, comma-separated, multiple tags combined. Sources: https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag, https://support.apple.com/en-us/119829, https://www2.bing.com/webmasters/help/Webmaster-Guidelines-30fba23a.
- fail: "This page tells search engines not to index it: {directive}{ for {bot}} in the {meta tag|X-Robots-Tag header}." Fix: "Remove {directive} from the {source}. A page that is not indexed is not shown in Google or Bing results." (`noindex` or `none` for `robots`, `googlebot` or `bingbot`.)
- warn: "Snippets are limited: {directive} is set{ for {bot}} in the {source}." Fix: "Remove {directive} if you want search and answer engines to quote this page." (`nosnippet` or `max-snippet:0` on those; also `noindex` aimed only at `applebot`.)
- pass: "No noindex or nosnippet rule found in the meta tags or the response headers."
- unknown: if the raw HTML could not be read: "Couldn't read the page's HTML ({reason})." If only the headers are missing and the meta tags are clean: "Couldn't read the response headers ({reason}). The meta tags show no noindex or nosnippet." Fail and warn stay fail and warn even when the other half is unknown.
- Hint line on fail and warn: "If robots.txt blocks the page, crawlers never see these tags."

**2.2 `js-text` "Text without JavaScript".** Input: word counts of the main text in the raw HTML (R) and in the rendered DOM (D), same function for both (below). Rule, in this order:
1. raw fetch failed, timed out, or was truncated at 3 MiB → unknown ("Couldn't compare the page's HTML with the finished page ({reason})." reasons: "the request was blocked", "it took longer than 8 seconds", "the page is larger than 3 MiB").
2. D < 20 → warn: "This page has very little text ({D} words), so there is little for any crawler to read." Fix: "Add the text a customer looks for: what you do, where, and how to contact you."
3. R ≥ 50 and R/D ≥ 0.8 → pass: "{R} of {D} words are already in the page's HTML, so crawlers that don't run JavaScript can read it."
4. R ≥ 50 and 0.4 ≤ R/D < 0.8 → warn: "Only {R} of {D} words are in the page's HTML. The rest appears after JavaScript runs." Fix: "Put the main content in the HTML the server sends (server-side rendering or pre-rendering)."
5. otherwise (R < 50 or R/D < 0.4), with D ≥ 100 → **fail**: "Most of this page's text ({missing} of {D} words) only appears after JavaScript runs. Several AI crawlers have been observed not running JavaScript." Fix: same as 4. Source line in `about.html`: Vercel and MERJ, Dec 2024 (OpenAI, Anthropic and Perplexity crawlers did not execute JavaScript; Applebot and Googlebot render; Common Crawl does not; no vendor documents it, no public replication since, and a Nov 2026 test saw some exceptions): https://vercel.com/blog/the-rise-of-the-ai-crawler, https://jsseo.dev/.
6. otherwise (20 ≤ D < 100 and low ratio) → warn with the text of rule 4.

**Main text** (one function, used on both documents): clone the document body; remove `script, style, noscript, template, svg, iframe, nav, header, footer, aside, form, [hidden], [aria-hidden=true]`; use the first `main, [role=main], article`, else the body; split `textContent` on whitespace; count tokens containing at least one letter or digit (Unicode-aware). Counts are shown as numbers; the text itself never leaves the function.

**2.3 `title`.** Input: `<title>` from the raw HTML, and from the rendered DOM. pass: "Title: “{title}”." (raw has a non-blank title). warn: raw blank or missing, rendered has one: "The title is only added by JavaScript." Fix: "Put the <title> in the HTML the server sends."; both missing: "No title found." Fix: "Add a <title> that says what the page is and who you are." unknown: raw unavailable: "Couldn't read the page's HTML ({reason})." Length is not checked (no source sets a limit).

**2.4 `meta-description`.** Same pattern on `<meta name="description" content>`. pass: "Meta description found ({n} characters)." warn missing: "No meta description. Search and answer engines will write their own snippet." Fix: "Add a short description of the page; Google may use it as the snippet." warn JS-only: "The meta description is only added by JavaScript." Fix as 2.3. unknown as 2.3. Source: https://developers.google.com/search/docs/appearance/snippet.

**2.5 `canonical`.** Input: every `<link rel~=canonical href>` in the raw head (rendered as fallback, same JS-only rule as 2.3). Resolve `href` against the page URL; compare origin + path (host lower-cased, trailing slash and `#fragment` ignored, query ignored) with the open page. pass: "The canonical address is this page." warn: none: "No canonical tag." Fix: "Add `<link rel="canonical" href="{this page}">`."; different: "The canonical tag points to a different address: {href}." Fix: "If that is not intended, change it to this page's address."; several that disagree: "{n} different canonical tags." Fix: "Keep one canonical tag."; JS-only: as 2.3. unknown as 2.3. Source: https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls.

**2.6 `structured-data` "Business details in JSON-LD".** Input: every `<script type="application/ld+json">` in the raw HTML (rendered as fallback, same JS-only rule). Parse with `JSON.parse` inside try/catch; flatten arrays and `@graph`. A node counts if its `@type` (string or array) is `Organization`, `Corporation`, `LocalBusiness`, or a LocalBusiness subtype in `src/schema-types.js` (a static list of the schema.org LocalBusiness subtypes, with the schema.org release it was taken from in a comment; no network at build or test time). Required fields: `name`, `address` (a string, or an object with at least `streetAddress` or `addressLocality`), `telephone`. Take the best node (most required fields present). Sources: https://developers.google.com/search/docs/appearance/structured-data/local-business, https://schema.org/LocalBusiness.
- pass: "Found {Type} markup with name, address and phone."
- warn (partial): "Found {Type} markup, but missing: {name, address, phone}." Fix: "Add {missing} to the JSON-LD."
- warn (none): "No Organization or LocalBusiness JSON-LD found." Fix: "Add JSON-LD with your business name, address and phone."
- warn (invalid): "A JSON-LD block could not be read (invalid JSON)." Fix: "Fix the JSON, then check again."
- warn (other type only): "Found schema type {Type}, which this check does not count as Organization or LocalBusiness." Fix: "If this is a business, add Organization or LocalBusiness markup."
- warn (JS-only): "The business markup is only added by JavaScript." Fix as 2.3.
- unknown: raw unavailable.
- Note on `about.html`: a business that is not local (no street address) will see a warn on `address`; that is a gap in markup, not a failure.

**2.7 `https`.** Input: the open tab's URL scheme. pass: "This page uses HTTPS." warn: "This page uses plain HTTP." Fix: "Serve the site over HTTPS and redirect HTTP to it." (Mixed content is not checked.)

### Group 3: Files, 2 rows

**3.1 `sitemap`.** Candidates in order: same-origin `Sitemap:` lines from robots.txt (max 2), then `/sitemap.xml`. A candidate is valid when the response is 200 and its first 64 KiB contains a `<urlset` or `<sitemapindex` root (https://www.sitemaps.org/protocol.html). pass: "Sitemap found: {url}." warn: nothing found: "No sitemap found at /sitemap.xml or in robots.txt." Fix: "Add a sitemap.xml and list it in robots.txt with a `Sitemap:` line."; listed but invalid: "{url} is listed but did not return a valid sitemap (status {s})." Fix: "Make it return a sitemap in XML." unknown: "Couldn't check the sitemap ({reason})."; only a cross-origin one is listed: "The sitemap is listed at another site ({host}) and was not checked."

**3.2 `llms-txt` "llms.txt (optional)".** Input: `/llms.txt`: found = 200, a non-HTML content type, non-empty. **Always `info` or `unknown`, never pass, warn or fail.** info found: "llms.txt found. This file is not a known ranking factor: Google says it is not needed for its AI features, and the OpenAI, Anthropic and Perplexity pages we checked do not say they use it." info missing: "No llms.txt. That is fine: it is optional and not a known ranking factor." unknown: "Couldn't check llms.txt ({reason})." Sources: https://llmstxt.org/, https://www.searchenginejournal.com/googles-llms-txt-guidance-depends-on-which-product-you-ask/575431/, https://www.seroundtable.com/google-ai-llms-txt-39607.html. (Google's Lighthouse now has an experimental audit for it; say nothing more than the sentence above.)

### Summary

Counts are over `pass`, `warn`, `fail`, `unknown` (not `info`). The line, first match wins:
1. no checks ran (page cannot be checked): the message above, no summary;
2. `fail` ≥ 1: "{n} problem(s) to fix first, {w} more worth fixing." (omit the second part if `warn` = 0; add " {u} could not be checked." if `unknown` > 0);
3. `warn` ≥ 1: "No blockers found. {w} thing(s) worth fixing." (same `unknown` suffix);
4. `unknown` > 0: "No problems found in the checks that could run. {u} could not be checked.";
5. otherwise: "No problems found in these checks."
Then the fixed disclaimer line. **No number out of 100, no grade, no colour-only verdict.** A banned-word test (below) guards the copy.

## Robots parser (`src/robots.js`)

`parseRobots(text) → { groups: [{ agents: string[], rules: [{ type: 'allow'|'disallow', pattern }] }], sitemaps: string[] }` and `evaluate(parsed, token, pathWithQuery) → { allowed, rule, groupKind: 'specific'|'wildcard'|'none' }`. Rules (RFC 9309):
- Lines are `key: value`; key case-insensitive; spaces around the colon and value ignored; `#` starts a comment; CRLF, CR and LF all end a line; a leading BOM is ignored. Unknown keys (`crawl-delay`, `host`, `noindex`, anything) are ignored and do **not** end a group. `Sitemap:` lines are collected globally and do not end a group.
- A group starts with one or more `user-agent` lines; a `user-agent` line after rules starts a new group. Rules before the first `user-agent` line are ignored.
- The crawler token is matched case-insensitively and exactly against the group's agents. If at least one group matches, **only the matching groups** apply (the `*` group is ignored); if several groups match the same token they are **combined**. If none match, the `*` group applies (several `*` groups are combined). If there is no `*` group, everything is allowed.
- A rule's pattern is matched as a prefix of the path plus query; `*` matches any run of characters; `$` at the end anchors the end. An empty `Disallow:` allows everything; an empty `Allow:` is ignored.
- Among the rules that match, the **longest pattern wins** (length in characters, wildcards and `$` counted); on a tie, **`Allow` wins**. No matching rule: allowed.
- Only the first 512,000 bytes of the file are parsed (RFC 9309 asks for at least 500 KiB).
- Response handling is in `analyze.js`, not the parser: 200 plus a non-HTML type → parse; 200 plus `text/html` → `html` (no rules); 404/410/401/403 and other 4xx except 429 → `missing`; 5xx and 429 → `unreachable`; network failure, refused, timeout, cross-origin redirect → `error` or `timeout`.

## Build (files)

```
chrome-ext/
  manifest.json                 MV3, name "Can AI read my site?", version 0.1.0, minimum_chrome_version 110,
                                action.default_popup popup.html, icons, permissions exactly ["activeTab","scripting"]
  popup.html  popup.css  popup.js   (type=module; the only DOM code; textContent only)
  about.html                    bundled, static, lists every check, what it reads, source URL
  src/collect.js                collectPageFacts(doc = document, doFetch = fetch, loc = location): self-contained
  src/robots.js  src/analyze.js  src/messages.js  src/bots.js  src/main-text.js
  src/jsonld.js  src/schema-types.js  src/site-links.js
  icons/icon-16.png icon-48.png icon-128.png   placeholders made by scripts/make-icons.mjs (stdlib only)
  scripts/build-zip.mjs  scripts/make-icons.mjs
  tests/ (vitest + jsdom), tests/fixtures/pages/*.html, tests/fixtures/robots/*.txt, tests/fixtures/expected/*.json
  PRIVACY.md  STORE-NOTES.md  README.md
  ci/chrome-ext-tests.yml       staged copy of the workflow (see CI)
  package.json  package-lock.json
```

- `collectPageFacts` is **one self-contained function** (all helpers nested inside it, no imports, no outer variables), because `executeScript({ func })` serialises it. Its parameters default to the page's `document`, `fetch` and `location`, so tests pass fakes. It returns plain JSON: counts and short strings, **never the HTML**, and it never throws (every failure becomes a field value).
- `site-links.js` exports `SITE_ORIGIN = "https://check.answertrackerai.com"`, `SITE_REF = "ext-chrome"` and `siteUrl(path)`, which returns `SITE_ORIGIN + path + "?ref=" + SITE_REF`. It is the only place a site address is built.
- `popup.js` calls `chrome.tabs.query({ active: true, currentWindow: true })`, then `chrome.scripting.executeScript`, then `analyze()` and renders. No `fetch` in `popup.js`.
- Dev dependencies only, exact versions, lockfile committed: `vitest`, `jsdom`, and one small zip library (or none, if a stdlib-only deterministic zip writer is under about 80 lines). The extension package contains no `node_modules`.
- `PRIVACY.md` holds the privacy statement (text below). `STORE-NOTES.md` holds the store notes (below). Both are text for later; nothing is submitted.

### Zip script

`npm run build:zip` writes `chrome-ext/dist/can-ai-read-my-site-<version>.zip` (`dist/` is already git-ignored). It zips only: `manifest.json`, `popup.*`, `about.html`, `src/**` and `icons/**`. **Deterministic:** sorted entries, fixed timestamps, so two builds have the same SHA-256. It refuses to run if the manifest permissions differ from the two allowed, or if a banned pattern is found in the shipped files. **It uploads nothing and needs no token.**

## Privacy statement (draft text for `PRIVACY.md`, for later)

> **Can AI read my site? — Privacy**
> This extension reads the page you have open only when you click its icon. It looks at the page's HTML, its response headers, and three public files on the same website (robots.txt, llms.txt and sitemap.xml) so that it can show you the results in the popup. All of this happens in your browser.
> The extension has no server, no account, no analytics, no ads and no tracking. It does not send the page, its address or anything about you anywhere, and it stores nothing. The only requests it makes are to the website you are checking, from your browser and without cookies; that website may see them in its own logs.
> If you click "See if ChatGPT, Gemini and Claude actually mention your business" or "See a sample report", your browser opens check.answertrackerai.com, which receives a normal visit (including your IP address, as any website does). The link carries the tag `ref=ext-chrome` so that visits from this extension can be counted. We add no page data to the link. How that site handles visits is in its own privacy page.
> Contact: {{CONTACT_ADDRESS}}. Effective date: {{DATE}}.

(`{{CONTACT_ADDRESS}}` is filled by Gavriel later; it must not be Dvir's personal inbox. See Open question 3.)

## Chrome Web Store policy notes (for `STORE-NOTES.md`; Gavriel uses them later)

- **Single purpose** (text for the dashboard): "Checks whether AI crawlers and search engines can read the website you have open: robots.txt rules for known AI crawlers, indexing tags, page text, title, description, canonical, business markup, HTTPS, sitemap and llms.txt." Every feature serves that one purpose (https://developer.chrome.com/docs/webstore/program-policies/quality-guidelines-faq). The call-to-action link is a link, not a feature.
- **Permission justifications:** `activeTab`: "Used only when the user opens the popup, to read the URL of the open tab and run the checks on it. Access ends when the tab goes to another site." `scripting`: "Runs one bundled function in the open tab that reads the page's HTML and fetches robots.txt, llms.txt and sitemap.xml from the same website." Host permissions: none requested. (https://developer.chrome.com/docs/webstore/cws-dashboard-privacy)
- **Remote code:** "No, I am not using remote code." All logic is in the package (https://developer.chrome.com/docs/webstore/program-policies/mv3-requirements); a test bans `eval`, `new Function`, script tags with remote `src` and string timers.
- **Data use:** the extension transmits no user data. Page content is read in the browser and shown in the popup. Gavriel confirms in the dashboard which boxes apply and certifies Limited Use (https://developer.chrome.com/docs/webstore/program-policies/limited-use); also confirm whether a privacy-policy URL is needed when nothing is transmitted (Open question 3).
- **Listing rules to respect later:** the name has no third-party trademark ("Can AI read my site?" has none); the listing may name ChatGPT, Gemini and Claude only to say what the free check covers, and must say "Not affiliated with OpenAI, Google or Anthropic" (as the AVC pages do); no keyword stuffing; no claim that a site "will rank" or "will appear in ChatGPT"; free, so no payment disclosure. Program policies index: https://developer.chrome.com/docs/webstore/program-policies.
- **Review and support:** store reviews, review rejections and user questions go to Gavriel; a code fix is a new `@claude` issue reviewed by DOM. Nothing here needs Dvir after the one-time steps below.

## CI

Bots cannot write `.github/workflows/`. Stage the workflow as `chrome-ext/ci/chrome-ext-tests.yml` (precedent: `ghl-app/ci/ghl-app-tests.yml`), to be installed as `.github/workflows/chrome-ext-tests.yml` by Gavriel or Dvir. Job name `chrome-ext-tests`; triggers: `pull_request` and `push` to main with `paths: ['chrome-ext/**', '.github/workflows/chrome-ext-tests.yml']`; `permissions: contents: read`; Node 26 (same as `ci.yml`); `working-directory: chrome-ext`; `npm ci`, `npm test`, `npm run build:zip`, then a step that fails if the zip's SHA-256 changes on a second build. No secrets, no upload step, no artifact publish.

## Acceptance (the tests are the contract)

Manifest and permissions
1. `manifest.json` parses; `manifest_version` is 3; `permissions` equals exactly `["activeTab","scripting"]`; there is no `host_permissions`, `optional_host_permissions`, `content_scripts`, `background`, `web_accessible_resources`, `externally_connectable`, `commands` or `storage` key; no custom `content_security_policy` that weakens the default.
2. A static scan of every shipped file finds none of: `eval(`, `new Function`, `setTimeout("` / `setInterval("` with a string, `XMLHttpRequest`, `sendBeacon`, `WebSocket`, `EventSource`, `importScripts`, `<script src="http`, `innerHTML =` fed from page data, `chrome.storage`, `chrome.runtime.sendMessage` to an outside id. `fetch(` appears only inside `src/collect.js`.
3. Every absolute `http(s)://` string in shipped files is on an allowlist (the two site links built by `siteUrl`, the check's source URLs in `about.html` and `bots.js`).

Network (no egress)
4. A full run on each page fixture with a recording fake `fetch` shows only: the page URL, `/robots.txt`, `/llms.txt`, `/sitemap.xml`, and at most 2 more **same-origin** sitemap URLs; at most 6 requests; every request same-origin as the fixture URL; every request `GET` with `credentials: 'omit'`; none to another origin even when robots.txt lists a cross-origin `Sitemap:`.
5. A request that never answers ends at 8 s (injected clock) and gives `timeout`; a response past its size cap is cut and, for the page, marks `truncated`.
6. `collectPageFacts` evaluated by `window.eval(collectPageFacts.toString())` in a fresh jsdom window (no module scope) returns the same facts as the direct call (it is self-contained), and its result is JSON-serialisable and contains no HTML (no value longer than 300 characters except the title/description fields cut at 120/300).

Robots parser (`tests/robots.test.js`, all with the exact expected output)
7. Empty file, whitespace-only file, no groups: everything allowed, `groupKind: 'none'`.
8. `User-agent: *` + `Disallow: /`: GPTBot blocked, `groupKind: 'wildcard'`.
9. A specific group beats the wildcard: `GPTBot` `Disallow: /` and `*` `Allow: /` → GPTBot blocked, CCBot allowed. And the reverse: `*` `Disallow: /` plus `User-agent: OAI-SearchBot` / `Allow: /` → OAI-SearchBot allowed, GPTBot blocked.
10. A specific group with an empty `Disallow:` replaces the wildcard: allowed although `*` disallows all.
11. Several `User-agent` lines in one group share the rules (GPTBot and CCBot both blocked).
12. The same token in two groups: rules are combined (`/a` blocked by the first, `/b` by the second).
13. Case-insensitive tokens and keys: `user-agent: gptbot`, `DISALLOW: /`.
14. Precedence: `Disallow: /` + `Allow: /public/` → `/public/x` allowed, `/private` blocked; equal-length `Allow: /p` and `Disallow: /p` → allowed; `Allow: /a*` (3) vs `Disallow: /abc` (4) → `/abc` blocked.
15. Wildcards: `Disallow: /*.pdf$` blocks `/a/b.pdf` but not `/a/b.pdf?x=1`; `Disallow: /*?` blocks `/p?x=1` but not `/p`; `$` mid-pattern is literal; prefix matching: `Disallow: /private` blocks `/private-area`.
16. Comments, extra spaces, `User-agent : GPTBot # note`, CRLF, CR-only, a leading BOM.
17. Rules before any `user-agent` line are ignored; unknown keys and `Crawl-delay` do not end a group; `Sitemap:` lines are collected (in any position) and do not end a group.
18. A rule placed after byte 512,000 is ignored; one before it applies.
19. Response handling: 404, 410, 401, 403 → `missing` (allowed); 500, 503, 429 → `unreachable`; 200 with `text/html` → `html` (allowed, no rules); thrown fetch error → `error`; abort → `timeout`.

Checks and words (`tests/analyze.test.js`, with golden JSON in `tests/fixtures/expected/`)
20. Every one of the 21 rows has the exact `pass`/`warn`/`fail`/`unknown`/`info` strings above (a table test over `messages.js`, and a row-by-row golden test for each fixture below).
21. Crawler matrix: for `robots-open`, `robots-block-ai-training` (GPTBot, ClaudeBot, CCBot, Google-Extended, Applebot-Extended blocked; search bots allowed), `robots-block-all` (`*` disallow all), `robots-allow-search-only`, `robots-partial` (the open page's path disallowed), `robots-gotchas` (comments, BOM, CRLF, multi-agent, split groups), and the 404, 500, soft-404 (HTML) and network-error responses, each bot has the status in the class table (search → fail on `blocked_site`, user → warn, training → info) and `unreachable` gives warn on all 12.
22. Meta robots: `noindex` in a `robots` meta → fail; `googlebot` meta `noindex` → fail; `bingbot` `nosnippet` → warn; `applebot` `noindex` only → warn; `none` → fail; `max-snippet:0` → warn; `X-Robots-Tag: noindex` → fail; `X-Robots-Tag: googlebot: noindex` → fail; `X-Robots-Tag: otherbot: noindex` → pass; multiple tags combine; header unreadable and meta clean → unknown (not pass); raw HTML unreadable → unknown.
23. JS text: a server-rendered fixture (R ≈ D) → pass; a fixture with an empty `<div id="root">` and 300 words added by script → **fail**; a half-rendered one (R/D about 0.6) → warn; a 12-word page → warn "very little text"; raw truncated or failed → unknown; the boundary values (R = 50, R/D = 0.8, 0.4, D = 20, D = 100) land in the rule given above. Both documents use the same main-text function: a test feeds the same HTML to both and gets R = D.
24. Title, description, canonical, structured data: present in the raw HTML → pass; only in the rendered DOM → warn "only added by JavaScript"; absent in both → warn; raw unavailable → unknown. Canonical: same page → pass; different path → warn; cross-site → warn; two different canonicals → warn; relative `href` resolves; trailing slash and `#fragment` ignored. JSON-LD: a LocalBusiness with name, address and telephone → pass; `@graph` and array `@type` are found; a `Dentist` (listed subtype) counts; missing telephone → warn naming it; invalid JSON → warn; `Product` only → warn; none → warn.
25. HTTPS: `https:` → pass; `http:` → warn.
26. Sitemap: valid `/sitemap.xml` → pass; valid sitemap index → pass; listed in robots.txt only → pass; 404 and none listed → warn; listed but HTML or 404 → warn; only a cross-origin one listed → unknown; fetch error → unknown. llms.txt: found → info with the exact sentence; 404 → info; HTML soft-404 → treated as missing; fetch error → unknown; **never pass, warn or fail** (property test over every response shape).
27. **Unknown is never pass:** a property test makes each input (raw page, headers, robots.txt, llms.txt, sitemap) fail in turn and asserts that every row depending on it is `unknown` or a worse status, never `pass`.
28. **Denied path:** `executeScript` rejecting (or the tab URL being `chrome://`, `https://chromewebstore.google.com/...`, `file://`, `about:blank`, `edge://`) shows the "can't be checked" message and renders **zero rows and no summary**.
29. Summary: each of the five cases above gives its exact line; counts ignore `info`; the disclaimer line is always present.
30. **Copy guard:** no string in `messages.js`, `popup.html` or `about.html` matches `/\b(score|grade|ranks?|ranked|will appear|will show up|guarantee[sd]?|boost|ensure)\b/i` (the phrase "ranking factor" in the llms.txt sentence is allowed), and none says a site "will" appear or rank. (The disclaimer uses "does not show whether".)

Links and ref
31. Exactly 2 links to `check.answertrackerai.com` exist in `popup.html` and the rendered popup, and `about.html` has none; each is `siteUrl(...)`; each URL has exactly one query parameter, `ref=ext-chrome`; no `utm_`, no fragment, no page data. `SITE_REF` matches `^[A-Za-z0-9._-]{1,32}$` and equals its lower-cased form (the `clean_ref` rule). Both links have `target="_blank"` and `rel` containing `noopener`.
32. Drift test: if `../ai-visibility-check/site/refs.py` exists, its `_OK = re.compile(r"[A-Za-z0-9._-]{1,32}")` line is unchanged (so `ext-chrome` stays a valid ref); skipped, not failed, if the file is absent.
33. The call-to-action text is exactly "See if ChatGPT, Gemini and Claude actually mention your business".

Popup rendering (jsdom)
34. Every status renders its icon, its **word** and a distinct class; warn and fail rows have a "How to fix:" line; pass, info and unknown rows do not. Page-derived text is escaped (a title of `<img src=x onerror=...>` renders as text, no element).
35. "Check again" re-runs the whole flow and replaces the rows; loading state "Checking…" shows until done; a double click does not start two runs.

Build
36. `npm run build:zip` produces a zip with `manifest.json` at its root and only the allowed files; no `tests/`, `scripts/`, `node_modules/`, `package*.json`, `*.map` or `ci/`; the manifest `version` is in the file name; size under 500 KB; building twice gives the same SHA-256; the script exits non-zero when a banned pattern or an extra permission is planted in a temp copy.
37. `PRIVACY.md` contains the sentences "does not send the page, its address or anything about you anywhere" and "stores nothing" and the ref value; `STORE-NOTES.md` has the single-purpose text and a justification for each of the two permissions; neither file contains a real address, name, token or key.

Whole suite
38. `npm test` in `chrome-ext/` passes offline: the test setup replaces the global `fetch` with a function that throws, and blocks `node:net` and `node:dgram` connections. Root `npm test`, `tsc --noEmit` and `npm run build` are unchanged and green; no root file is edited.

## Tests (no network, injected clock)

`chrome-ext/tests/`: `robots.test.js`, `analyze.test.js` (+ per-check files if Claude prefers), `collect.test.js`, `popup.test.js`, `links.test.js`, `manifest.test.js`, `build.test.js`, `copy.test.js`. Fixtures: `fixtures/pages/` at least `ssr-business.html` (full LocalBusiness JSON-LD), `ssr-no-schema.html`, `spa-empty-root.html` (+ the script that fills it, run in jsdom with scripts enabled for the rendered side), `half-rendered.html`, `noindex-meta.html`, `nosnippet-bing.html`, `canonical-other.html`, `two-canonicals.html`, `bad-jsonld.html`, `product-only-jsonld.html`, `tiny-page.html`, `js-only-head.html` (title, description and JSON-LD added by script); `fixtures/robots/` the files named in test 21. A helper builds the pair "raw HTML string + rendered jsdom" and a fake `fetch` from a table of URL → response.

## Manual smoke test (not part of this PR; Gavriel, after merge)

Chrome UI work is Gavriel's. Load the unpacked folder (or the zip's contents) in Chrome and click the icon on: (1) a server-rendered business site, (2) a JavaScript-only single-page app, (3) a site with a strict Content-Security-Policy (`connect-src 'self'` and one with `default-src 'none'`), (4) a site served by a service worker, (5) a site whose `/robots.txt` redirects to another host, (6) `chrome://extensions`, (7) a plain-HTTP site. Record which rows show "Couldn't check" unexpectedly. If (3), (4) or (5) block the same-origin fetches on common sites, DOM writes the round-2 item that switches the three files to the `optional_host_permissions` fallback above. This is the only open technical risk of the design.

## Keep

- No change to `ai-visibility-check/`, `ghl-app/`, `ghl-audit-app/`, `apify-actors/`, `src/`, `data/`, root `package.json`, `vitest.config.ts`, `tsconfig.json`, `render.yaml`, `.github/` or any env, cap, price or host setting.
- No paid AI call, no AI call of any kind. No new runtime dependency (dev dependencies only, as listed).

## Out of scope

The Chrome Web Store listing, screenshots and promo images, the developer account, the $5 fee, the privacy-page URL, any upload or publish, a paid tier or licence check, Edge and Firefox ports, a score, a site-wide crawl (the extension checks one page and three files), sending anything to our server, an AVC change (including the `ext-` ref bucket), final icon art.

## Ordering

- **It touches no AVC code, so it runs in parallel with B1 (#298).** B1 changes `_process_paid`, `server.py`, the README and the `/health` pin; this CR changes only `chrome-ext/`. No file overlaps and no merge order is needed. Only one fact is shared: the ref `ext-chrome`, which already passes `clean_ref`.
- It is also independent of CR-AVC-TRACK-INTERNAL (it waits for #298 because it edits `_process_paid`; this CR does not). Nothing breaks if either merges first.
- Opening it now is safe: nothing is public until Dvir's one-time yeses (below), which come after merge.

## Before going live (not part of this PR)

Dvir's one-time yeses, in this order: (1) the $5 Chrome developer registration fee and the developer account (https://developer.chrome.com/docs/webstore/register); (2) the listing text, the name, and the privacy statement (with its contact address); (3) publishing. Gavriel does the sign-up and the dashboard forms (browser work), with Dvir's yes. The EU "trader" declaration, if it shows contact details publicly, is checked at sign-up (not verified here). No spend before that yes.

## PR description must include

Test count and result for `chrome-ext/` (`npm test`), the root `npm test`, `tsc --noEmit` and `npm run build` results (unchanged), the exact `permissions` array from the manifest, the list of files in the zip and its SHA-256 (twice), the network list from test 4, the list of the 21 check ids, the two site links with their `?ref=`, the dev dependencies and versions, confirmation that no root or AVC file changed, and the 3 open items for the manual smoke test.

## Open questions (for Gavriel and Dvir)

1. **Ref bucket.** `ext-chrome` is a valid ref and is logged, but TRACK buckets it as `other` until `ext-` is added to `_PREFIXES` in `ai-visibility-check/site/track.py` (one line, a test, a README line). Suggest adding it to the CR-AVC-TRACK-INTERNAL issue, which already edits `track.py`; not urgent, because nothing is public before the store steps.
2. **Same-origin fetch from the tab** under some security policies or service workers is the one assumption I could not prove from docs. The manual smoke test decides; the fallback is written down.
3. **Privacy-policy URL and contact address.** The AVC pages name Dvir's own Gmail. Under the zero-ongoing-work rule the extension's contact must be a bot- or Gavriel-run address. Where to host the statement (a page on the AVC site is an AVC change and needs its own CR; the public repo URL of `chrome-ext/PRIVACY.md` is an option) is for Gavriel and Dvir.
4. **Installing the workflow.** Gavriel or Dvir copies `chrome-ext/ci/chrome-ext-tests.yml` to `.github/workflows/`. Note that a push touching `chrome-ext/**` also triggers the existing `ci` workflow and a Render redeploy of the unchanged API, as `ghl-app/**` pushes already do, because neither `ci.yml` nor the `render.yaml` buildFilter ignores the folder. Adding `chrome-ext/**` to both ignore lists would stop that; it edits `render.yaml`, so it needs Dvir's own yes, and it is not part of this CR.
5. **Icons** are generated placeholders; final art is part of the listing step.

## DOM answer (8 Dec 2026)

DOM read the CR against CLAUDE.md and checked its facts on `main`: `refs.py` `_OK` is `[A-Za-z0-9._-]{1,32}` (`ext-chrome` passes), `track.py` `_PREFIXES` has no `ext-` yet, `ci.yml` uses Node 26, `dist/` is in the root `.gitignore`, `ghl-app/ci/ghl-app-tests.yml` and `ghl-audit-app/netguard.py` exist, and the root `tsconfig.json` and `vitest.config.ts` do not see `chrome-ext/`. All correct.

**Founder rules: no conflict.** Code and tests only: no spend, no account, no upload, no AI call, no key. The $5 fee, the developer account, the listing text, the privacy statement and publishing stay Dvir's own yeses, one by one, after merge. DOM builds nothing here; as with the other 8 Dec CRs, an `@claude` run builds it as one PR. Link this file, including this answer, as the definition of done.

**One sequencing note.** DOM's shortlist answer said "send DOM a CR for L5 when Dvir says yes". There is no recorded yes for L5 yet. DOM's resolution: building the code costs $0 and is not a money action, so the PR may go ahead now; nothing goes public without the three yeses above.

**Gaps closed (the builder follows these):**
1. **Code map.** CLAUDE.md requires every added folder, file or test in the code map in the same commit. The PR adds one `chrome-ext/` row to `docs/internal/code-map.md` (files, tests, staged CI file). That is the only file outside `chrome-ext/` the PR may touch.
2. **Static links vs `siteUrl` (tests 3 and 31).** `popup.html` is static, so it cannot call `siteUrl`. The two anchors carry literal `href`s in `popup.html`; a test asserts each one equals `siteUrl("/")` or `siteUrl("/sample-report.html")` exactly. `about.html` has none.
3. **Injected clock (test 5).** Keep the signature `collectPageFacts(doc, doFetch, loc)`; use the global `setTimeout` and `AbortController` inside it and drive time with `vi.useFakeTimers()`. No fourth parameter, no clock object in the shipped code.
4. **Copy guard on `about.html` (test 30).** `about.html` explains the checks, so it must also avoid the banned words: write "no number out of 100" instead of "no score". URLs are excluded from the copy scan (the Search Engine Land source URL contains "ranking").
5. **`collectPageFacts` result (test 6).** "No HTML" also means no raw `Sitemap:` or canonical text longer than 300 characters; URLs are cut at 120 like titles.

**Open questions, DOM's answers:**
1. **Ref bucket:** already handled. Commit `93dd3014` added `ext-` to CR-AVC-TRACK-INTERNAL; that CR is answered in its own file.
2. **Same-origin fetch:** agreed, the manual smoke test decides; the fallback stays round 2.
3. **Contact address:** never Dvir's own mailbox, and not written into this repo until Gavriel has a bot- or Gavriel-run address. Hosting the statement at the public URL of `chrome-ext/PRIVACY.md` is fine; an AVC page needs its own CR.
4. **CI and deploy:** DOM owns deploys, so this is DOM's call, not Dvir's. DOM has added `chrome-ext/**` to the `paths-ignore` of `ci.yml` and to the `render.yaml` `buildFilter` (this commit), so extension commits no longer run the API CI or redeploy the API. After the PR merges, DOM installs `chrome-ext/ci/chrome-ext-tests.yml` as `.github/workflows/chrome-ext-tests.yml`; Gavriel need not copy it.
5. **Icons:** placeholders are fine.

## DOM addendum (8 Dec 2026): four more gaps

A second DOM read found four more. Name them in the issue body too; they add to the answer above.

6. **Raw page behind a login or redirect.** `fetch(location.href)` with `credentials: 'omit'` gets a login page or another page on any signed-in site, and the JS-text, title, description, canonical and JSON-LD rows would then compare two different pages. Rule: if the raw response is not 2xx, or its final URL (`response.url`) differs from the tab URL in origin or path, the raw HTML is unavailable and those rows are `unknown` with the reason "the page needs a login or redirected". Test: a fixture whose raw fetch returns 200 from `/login` gives `unknown`, never `pass` or `fail`.
7. **JS-text rule 3 for short pages.** With `R ≥ 50` in rule 3, a 40-word page fully in the HTML (R = D = 40) falls to rule 6 and says "the rest appears after JavaScript runs", which is false. Rule 3 becomes `D ≥ 20 and R/D ≥ 0.8` (no `R ≥ 50`); rules 4 to 6 unchanged. Boundary test added: R = D = 40 → pass.
8. **Plurals in the summary.** The words are pinned exactly: "1 problem" / "{n} problems", "1 thing" / "{w} things", "1 more worth fixing" / "{w} more worth fixing", "1 could not be checked" / "{u} could not be checked". Test 29 checks the 1 and 2 forms.
9. **Sitemap stops at the first valid candidate.** Candidates are fetched in the order given and the check stops at the first valid one, so `/sitemap.xml` is fetched only when no listed same-origin sitemap is valid. The 6-request cap in test 4 is unchanged.
