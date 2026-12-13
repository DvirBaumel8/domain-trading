Status: open

# CR-dom-ai-tld-live-check-2026-12-09: show whether the same name is live on .ai and .io, next to the other-endings check (display and logging only)

Status: written 9 Dec 2026 by DOM Architect, from Gavriel's relay of Dvir's idea (9 Dec 12:53). **Code and tests only**: one new read-only `GET` route in `src/`, tests, and the doc rows. **No score, rule, filter or picking change.** No paid service, no AI call, no new secret, no new environment variable, no new dependency, no write route, no Render or repo setting. Version bump: minor, done by DOM at release (the PR does not bump). At most 2 review rounds; DOM answers in this file.

## Why

Idea: AI companies often start on `name.ai` and buy `name.com` after they raise money, so a live `.ai` (or `.io`) on the same name may be a buyer sign for a `.com` candidate. Today the only related signal is GoDaddy's `exactMatchTlds` / `developedTlds` count (`src/prefilter/feed.ts`, `run.ts`, `score.ts`). Its source is Estibot, and neither the endings it counts nor how "developed" is judged is documented. The buy card's "other endings" step (`docs/requests/bot-logic/04-buyer-current-process.md`, step 4) is a manual look by the Buyer bot; nothing in `src/` does it.

**What was measured on 9 Dec 2026** (free sources only: RDAP, DNS, one plain GET; scripts and results in `/workspace/research/ai-tld-signal-2026-12-09/`, not in this repo; method and caveats in "Measurement" below):

| Signal (today) | Sold | Control A: any unsold listing | Control B: contested listing (3+ bids) |
|---|---|---|---|
| `.ai` registered (RDAP) | 151 / 560 (27.0%) | 6 / 562 (1.1%) | 47 / 427 (11.0%) |
| `.ai` live site of its own | 39 / 560 (7.0%) | 1 / 562 (0.2%) | 14 / 427 (3.3%) |
| `.ai` or `.io` redirects to the same-name `.com` | 10 / 560 (1.8%) | 0 / 562 | 0 / 427 |
| `.io` registered (RDAP) | 144 / 559 (25.8%) | 10 / 561 (1.8%) | 47 / 426 (11.0%) |
| `.io` live site of its own | 29 / 560 (5.2%) | 2 / 562 (0.4%) | 20 / 427 (4.7%) |

- Sold against control A: p from 1e-42 to 0.03 (Fisher's exact); `.ai` registered p 1.6e-42, `.ai` live p 1.9e-11.
- Sold against control B, the fairer control: `.ai` registered 26.4% against 11.0% (p 7.8e-09); `.ai` live 7.1% against 3.3% (p 0.013); `.io` live 4.7% against 4.7% (p 1.0, no difference).
- Of the sold names where the RDAP creation date of the other ending is known, it was registered before the sale in 73 of 75 (`.ai`) and 74 of 75 (`.io`), so the registration is mostly older than the sale.
- **Partial:** when this CR was written the slow RDAP run had finished about 55% of the names (560 of 1,173 sold names). The percentages did not move when the count rose from 189 to 560, so the full run should not change the picture. The final numbers are in `/workspace/research/ai-tld-signal-2026-12-09/summary.md`.

So the signal exists and costs nothing to read. It does **not** yet tell us how to pick: control A holds many weak listings (any GoDaddy listing), so the lift against it is too large to trust; against control B (listings with 3 or more bids) the lift is about 2 to 3 times for registration and 2 times for a live `.ai`, but for `.io` live sites there is no lift. Also, we see the other endings as they are today, not as they were at the sale (survivorship), and the redirect rows are 5 or 6 names each. **Turning it into a picking rule needs Dvir's yes after a test on names the signal would have flagged before the sale.** This CR only shows the facts and logs them, so that test can be run from real cards.

## The change (small)

One route, `GET /other-endings?domain=name.com`. It reads the public registry (RDAP), public DNS and the candidate's own front page on `name.ai` and `name.io`, and says what it saw. It is for the Buyer's card; no other route, score, filter or rule calls it.

### Files (code map: update the rows in the same PR)
- `src/endings/probe.ts`: the three lookups (RDAP, DNS, one GET) and the page classifier. Each lookup takes its fetch / DNS function as an argument so tests inject fakes.
- `src/endings/check.ts`: `EndingsService`: runs the two endings, the cache, the limits, the log line.
- `src/endings/api.ts`: `registerEndings(app, service)`: the route and its presenter.
- `src/app.ts`: wire it. Add the optional dependencies `endings?: EndingsFn` (replace the whole check in tests) to `AppDeps`; nothing else changes. `/health` and `keys_set` are unchanged (no key).
- `docs/contract/endpoints.md`: one row for the route, and the section below copied in short form. `docs/internal/code-map.md`: the new rows. No `data/` file.

### Input and errors
- `domain` is normalised with the existing `normalizeDomain` (so only second-level `.com`; 400 `VALIDATION_ERROR` when missing, 422 `DOMAIN_INVALID` / `TLD_NOT_SUPPORTED` as `/check` does). The label (`name`) is the part before `.com`.
- The two names checked are exactly `name.ai` and `name.io`: the TLD is a constant, never taken from the input.
- A failing lookup never makes the route fail: the answer is 200 with `unknown` in the field. The route answers 4xx only for the input.

### Output shape (pinned)

```json
{
  "domain": "zivo.com",
  "checked_at": "2026-12-09T14:03:11+02:00",
  "cached": false,
  "endings": [
    {
      "tld": "ai",
      "name": "zivo.ai",
      "registered": "yes",
      "created": "2024-03-02",
      "resolves": "yes",
      "site": "live",
      "http_status": 200,
      "final_host": "zivo.ai",
      "unknown": []
    },
    { "tld": "io", "name": "zivo.io", "registered": "no", "created": null, "resolves": "no", "site": "none", "http_status": null, "final_host": null, "unknown": [] }
  ]
}
```

- Always exactly two entries, `ai` first, then `io`. Every key is always present; `null` where it does not apply. No other key. `checked_at` is ISO 8601 Asia/Jerusalem (`toJerusalemIso`). `cached` is true when the answer came from the cache; `checked_at` is then the time of the original check.
- `registered`: `"yes"` | `"no"` | `"unknown"`. From RDAP only. `"yes"` = HTTP 200 with a JSON body whose `ldhName` equals the name (same rule as `src/core/rdap.ts`). `"no"` = 404 **with** an RDAP/JSON content type. Anything else (429, 5xx, HTML, timeout, a different name) = `"unknown"`.
- `created`: `YYYY-MM-DD` of the RDAP `registration` event when `registered` is `"yes"` and the event exists; else `null`. (It shows how long the ending has been held; no rule uses it.)
- `resolves`: `"yes"` = an A or an AAAA answer; `"no"` = the name does not exist (NXDOMAIN) or has no A and no AAAA record (NODATA); `"unknown"` = SERVFAIL, timeout or any other error.
- `site`: one of
  - `"live"`: the final response is 200, the page is not parked (rules below), and its visible text is at least 200 characters; the final host is the name itself or a subdomain of it (for example `www.name.ai`);
  - `"parked"`: the final response is 200 and the page matches the parked rules, or the final host is a parking / sale host;
  - `"redirect_to_com"`: the chain left `name.tld` and ended on `name.com` or a subdomain of it, and the final response is 200 and not parked;
  - `"redirect_other"`: the chain left `name.tld` and ended on another site, final response 200, not parked;
  - `"none"`: `resolves` is `"no"` (no GET is made), or the GET got an answer that is not a usable page (status other than 200, empty page, connection refused, TLS error, a redirect chain longer than 5 or to a refused target);
  - `"unknown"`: `resolves` is `"unknown"` (no GET), or the GET timed out.
- `http_status`: the status of the final response (integer) when one arrived, else `null`.
- `final_host`: the lowercase host of the final URL when a response arrived, else `null`. Never the path, query or any page text. **No page title or text is returned or logged**: page text is untrusted third-party content.
- `unknown`: the list, in this order and without repeats, of the lookups that failed for this ending: `"rdap"`, `"dns"`, `"http"`. Empty when all worked. A field that is `"unknown"` must have its lookup named here.

### How the three lookups work (all free, all read-only)
1. **RDAP**: one `GET https://rdap.identitydigital.services/rdap/domain/<name.tld>` with `accept: application/rdap+json` and `user-agent: domain-trading-api`. This is the server the IANA bootstrap (`https://data.iana.org/rdap/dns.json`) gives for both `ai` and `io` on 9 Dec 2026; use the constant, do not fetch the bootstrap and do not use `rdap.org` (a redirector). Timeout 5 s. Do not follow a redirect (`redirect: 'manual'`): a redirect is `unknown`. **At most one RDAP request per 1.2 seconds**, one at a time, to that server (a single shared queue in the process, because both endings and every candidate use the same host). A request that would wait more than 6 s in the queue is not sent: `registered` is `"unknown"` and `unknown` has `"rdap"`. Read the body only for a 200, at most 256 KB.
2. **DNS**: `node:dns/promises` `Resolver`, `resolve4`, and `resolve6` only if `resolve4` found no address; 3 s timeout, 1 try. `ENOTFOUND` and `ENODATA` on both = `"no"`; other errors = `"unknown"`. The function is injected (`DnsFn`), so tests never touch the network and the UDP-blocked test setup is not a problem.
3. **One GET**, only when `resolves` is `"yes"`: `GET https://<name.tld>/`, no cookies, `user-agent: domain-trading-api`, `accept: text/html`, timeout 6 s for headers, **redirects followed by hand, at most 5 hops, as part of the same one lookup**, no `http://` fallback. Read at most 64 KB of the body (cancel the rest), stop after 3 s. Nothing is stored; only the classification above leaves the function.
   - **Hop rules (the service runs on Render, so a candidate's site must never reach our private network):** a hop is followed only if its URL is `https:` (or `http:` for a redirect hop), has no user info, the port is the default one, the host is a name (no IP literal, not `localhost`, not ending `.local`, `.internal` or `.localhost`), and **every address the host resolves to is public**. Resolve the hop host with the injected `DnsFn` before the request and refuse the hop (`site: "none"`) if any address is in `0.0.0.0/8`, `10/8`, `100.64/10`, `127/8`, `169.254/16`, `172.16/12`, `192.0.0.0/24`, `192.168/16`, `198.18/15`, `224/4`, `240/4`, `::1`, `::`, `fc00::/7`, `fe80::/10`, or an IPv4-mapped address in one of those. The first host (`name.tld`) goes through the same check. Known gap, accepted and to be written in the PR description: a host that changes its answer between our lookup and the connection (DNS rebinding) is not covered, because the app has only two runtime dependencies and `fetch` cannot pin an address. The answer is never returned, so this can only show up as a refused or odd `site`, not as data.
   - **Parked rules (a simple heuristic, pinned so tests can check it).** "Visible text" = the first 64 KB with `<script>`, `<style>` and `<noscript>` blocks and then all tags removed and white space collapsed. A page is parked if any holds: (a) the final host equals or is a subdomain of one of `sedo.com`, `sedoparking.com`, `dan.com`, `afternic.com`, `hugedomains.com`, `godaddy.com`, `atom.com`, `squadhelp.com`, `bodis.com`, `parkingcrew.net`, `above.com`, `namecheap.com`, `porkbun.com`, `spaceship.com`, `dynadot.com`, `undeveloped.com`, `domainmarket.com`, `buydomains.com`, `parklogic.com`, `namebright.com`, `uniregistry.com`, `park.io`, `sav.com`, `epik.com`, `fabulous.com`, `namesilo.com`, `ionos.com`, `register.com`, `networksolutions.com`; (b) the first 4,000 characters of visible text match, case-insensitively, `domain (name )?(is |may be )?for sale`, `buy this domain`, `is available for purchase`, `domain is parked`, `parked (domain|free|by)`, `domain parking`, `inquire about this domain`, `make an offer`, `purchase this domain`, `get this domain`, `domain (has )?expired`, `coming soon`, `under construction`, `website (is )?coming`, `default web site page`, `welcome to nginx`, `apache2 (ubuntu )?default`, `it works!`, `index of /`, `account suspended`, `future home of`, `this domain is registered`, `renew(al)? (this|your) domain`, `this (web )?site can.t be reached`, `lander`; (c) the HTML has a `meta refresh`, `window.location` or `location.href` in its first 3,000 characters **and** its visible text is under 200 characters.
   - The status line `403`, `429` or a bot-check page is not "live": `site` is `"none"` (the measurement counted them the same way; it makes the live rate a floor).

### Cache, limits, failure tolerance
- In-memory cache, key = the normalised `.com` name; **6 hours** when no `unknown` list has an entry, **5 minutes** when at least one does; at most 1,000 entries (drop the oldest first); a second request for a name already being checked waits for the same check (one outbound check per name at a time). Nothing is written to disk; the stateless tests stay green.
- At most **3 checks at once** in the process (others wait); a whole check has a deadline of **12 s**: at the deadline whatever has not finished becomes `unknown` with its lookup named, and the route answers with what it has. The existing token limit (60 a minute) applies as to every route; the 1.2 s RDAP spacing means about 30 uncached names a minute at most.
- Every outbound call has its own timeout (above) and its own `try/catch`: no exception from a lookup reaches the route handler; an unexpected exception inside one ending gives that ending the all-`unknown` entry with all three lookups named and is logged at `warn` with the error class only. The other ending is still answered.
- Never retry inside a check. The caller asks again later; `unknown` is never turned into `no`.

### Logging
One `app.log.info` line per uncached check, message `other-endings`, with fields `domain`, `ai` and `io`, each the string `registered=<v> resolves=<v> site=<v> status=<n|null> host=<final_host|null> unknown=<comma list or ->`. Nothing else: no page text, no headers, no token, no client address. This is the log the later test on real cards will read.

### On the buy card (not part of this PR)
Gavriel's Buyer adds one line to the card, next to the existing other-endings step, copied from the route: `Other endings (DOM /other-endings, <checked_at>): .ai registered=<v> site=<v> final_host=<h> | .io registered=<v> site=<v> final_host=<h>`. `unknown` is written as "unknown", never as "no". The card line does not change a verdict, a risk-gate code or a tier label. DOM tells Gavriel when the route is deployed; the bot-logic text (`docs/requests/bot-logic/`) belongs to the bots and is not touched here.

## Not in scope (do not change)
- No change to `src/prefilter/` (feed, score, run, history, comps), to `src/budget.ts`, to `/check` or any existing route, field, status or error code, to `data/`, to `.github/`, to `render.yaml`, to `package.json` (no dependency, no script), to the version or `CHANGELOG`. DOM releases it.
- No score term, no rank change, no filter, no kill, no tier label, no budget rule from this signal. It is not added to the prefilter's rows or to `shadow/*.jsonl`.
- No `.net`, `.org`, `.co`, `.app` or other endings; no WHOIS on port 43; no Wayback; no SERP; no traffic-estimate service; no registrar API; no marketplace page; no write route; no POST; no new key.
- No call to an AI service from the route or the tests.

## Acceptance (the tests are the contract; mocked network only)

All tests use the existing `msw` server (`tests/setup/network.ts` already fails any unhandled request) and an injected `DnsFn` and clock. **No test may open a socket to the real network.** CI stays as it is.

1. **Shape:** for each of the 6 outcomes of `site`, the route returns exactly the keys above, in the order above, with the right types and `null`s; two entries, `ai` then `io`; `checked_at` in Jerusalem time; invalid input gives 400 / 422 as `/check` does; no token gives 401 as every route does.
2. **RDAP:** 200 with matching `ldhName` gives `"yes"` and `created` from the registration event (and `null` when there is none); 404 with `application/rdap+json` gives `"no"`; 404 as HTML, 429, 500, a redirect, a body with another `ldhName`, a timeout and invalid JSON each give `"unknown"` with `"rdap"` in `unknown`. The request goes to `rdap.identitydigital.services`, never to `rdap.org`, and never follows a redirect.
3. **RDAP spacing:** with a fake clock, 4 lookups are sent at least 1.2 s apart and one at a time; a lookup that would wait over 6 s is not sent and is `unknown`.
4. **DNS:** A answer gives `"yes"`; no A but an AAAA gives `"yes"`; `ENOTFOUND` and `ENODATA` give `"no"`; `SERVFAIL` and timeout give `"unknown"` with `"dns"`. When `resolves` is not `"yes"` **no GET is made** (assert on the msw handler).
5. **Site classes:** live page (200, 300+ characters of text) is `live`; the same page behind `www.` of the name is `live`; 200 with "This domain is for sale" is `parked`; a final host on a parking host is `parked`; 200 with 100 characters of text is `none`; each phrase and each host of the parked list has a case in one table-driven test; a page with a `meta refresh` and little text is `parked`; 403, 404, 500 and a bot check are `none`; connection refused and a TLS error are `none`; a timeout is `unknown` with `"http"`.
6. **Redirects:** `name.ai` 301 to `https://name.com/` (200, real page) is `redirect_to_com`; to `https://www.name.com/` also; to `https://other.test/` is `redirect_other`; a 302 chain of 5 hops that ends well works, 6 hops is `none`; a redirect to a parked host is `parked`; a redirect to `http://127.0.0.1/`, `http://localhost/`, `https://10.0.0.5/`, `https://[::1]/`, a name that the fake DNS resolves to `10.0.0.5` or `169.254.169.254`, `http://x.test:8080/`, or a URL with user info is refused (`none`) and **no request is made to it**.
7. **Failure tolerance:** every lookup of one ending failing leaves the other ending answered; all six lookups failing gives 200 with `unknown` everywhere and never a 5xx; a thrown exception in a probe is caught and logged at `warn` without a page text; the 12 s deadline turns the unfinished lookups into `unknown` (fake timers).
8. **Cache:** a second request within 6 h (no `unknown`) makes no outbound call and has `cached: true` and the first `checked_at`; with an `unknown` it is asked again after 5 minutes and not before; 1,001 names evict the oldest; two simultaneous requests for one name make one set of outbound calls; at most 3 checks run at once.
9. **Only reads:** no test or code path sends anything but `GET`; `tests/unit/stateless.test.ts`, `no-llm.test.ts`, `no-topup.test.ts`, `removed-providers.test.ts` pass unchanged, and `dependencies` stays `fastify` and `zod`. The route changes no existing response (the existing route tests pass unchanged).
10. **Logging:** one `other-endings` info line per uncached check and none for a cached one; the line contains none of: the bearer token, `user-agent`, any page text, any path or query.
11. **Root checks:** `npm test`, `npx tsc --noEmit`, `npm run build` and `npm run check-state` are green. The PR description lists the known rebinding gap and says nothing was run against the real network.

## PR description must include
The files added, the table of the 6 `site` values with the test that covers each, the rebinding gap, a line that the parked list is a simple heuristic that can be wrong either way, and that no score, rule, filter or existing route changed.

## Measurement (the reason; not part of the build)

**Data.** Sold: the 1,173 sold .com names in `/workspace/research/sold-1k-cases.csv` (prices $1,000 to $5,000,000, mostly Oct-Dec 2026). Control pool: every .com listing in the four public GoDaddy auction files of 23 Nov 2026 (571,516 unique names, `pool.csv`), minus the sold names. **Control A**: one random listing per sold name. **Control B**: one listing per sold name among those with 3 or more bids at the snapshot (only 666 such names exist, so 505 sold names have one).
**Matching** (`build_sets.py`, fixed seed): same stratum = label length x name type x word count. Name type = has a digit/hyphen, or is made of dictionary words (`wordninja` + `wordfreq`), or coined. If the exact stratum is empty, length may move by up to 3. Control A is exact for 1,167 of 1,173; control B is exact for 329 of 505 and leans to longer names (mean label length 11.4 against 9.5).
**Sources:** RDAP at `rdap.identitydigital.services` (the IANA bootstrap server for `.ai` and `.io`, about 1.2 s between requests, sequential), DNS-over-HTTPS (the box's plain DNS answers with a sandbox address), one GET per ending with redirects followed, plus one GET of the .com. "Live" = final 200, the final host is the ending itself, not parked, at least 200 characters of text. Parked is a simple list of parking hosts and phrases (documented in `summary.md`).
**Caveats:** today's state of the .ai / .io is not the state at sale time; the controls are listings, not proven non-sales; the redirect rows are tiny; the parked rule can be wrong either way; the sold list is a collected list, not every sale.



## DOM answer (9 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`742b936e`). **No conflict with the founder rules:** one read-only `GET` route, no spend, no write, no key, no AI call, two runtime dependencies kept. Rule 10 ("sends nothing, contacts nobody"): a plain `GET` of a public front page sends no message and no data of ours, like the RDAP lookup `/check` already makes, so it is a lookup, not contact. It is not marketplace scraping and uses no undocumented endpoint. The display-only line is right: **no picking rule from this signal without Dvir's yes**, after the test on real cards.

**Who builds it:** one `@claude` run from an issue, not DOM, as for the other CRs written for a PR. Open the issue now: it touches only `src/endings/`, `src/app.ts`, tests and two doc files, so it does not overlap #309 or #310. Name this answer in the issue body. DOM reviews the PR and releases it (minor) after the merge; Render deploys it after CI passes, and DOM then tells you the route is live.

**Five gaps, and DOM's choice for each (the PR follows these):**
1. **The safety check must see IPv6 too.** `resolves` looks up AAAA only when A is empty, but `fetch` may connect over IPv6. For the hop check (the first host included), look up **both** A and AAAA with the injected `DnsFn`; every address found must be public, and a host with no address at all is refused. `resolves` keeps the rule as written. Add one test: A public, AAAA `fc00::1` is refused and no request is made.
2. **`lander` is too broad.** As a plain substring it matches "Islander", "Hollander", "philander". Match it as a whole word (`\blander\b`). Add one case: a live page with "Islander" stays `live`.
3. **Order inside a check.** Both endings run at the same time; inside one ending, RDAP and the DNS → GET path run at the same time; the RDAP queue is the one shared queue. The 12 s deadline covers the hop DNS lookups (3 s each) as part of `"http"`.
4. **Fake time.** Timeouts, the queue and the deadline take an injected clock and sleep (or vitest fake timers), the PR's choice; no test may wait on real time for more than 1 s in total.
5. **Connection refused and TLS error** both reach the code as the same `fetch` error under `msw` (`HttpResponse.error()`). One test for that error is enough; the PR says so in its description.

Nothing here needs Dvir: no money action, no `data/` change, and no rule uses the signal.
