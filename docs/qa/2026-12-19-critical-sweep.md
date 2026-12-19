# Critical quality sweep + first-paying-customer brainstorm (19 Dec 2026)

Answers `docs/requests/CR-quality-sweep-and-distribution-brainstorm-2026-12-19.md` (`0ea3b248`). Read-only, $0. Nothing deployed, built, pushed to a Store or changed live.

**How it was checked.** This session's network policy refuses every `answertrackerai.com` host, the Render host and the Apify API, so DOM made **no live request** (no `/go/`, no Polar). Live status below comes from DOM Architect's own table (19 Dec 08:55–08:57 IST), from today's `ops-health` run log (`50452379655`), and from the read-only daily `apify-usage` branch (`usage/2026-12-18.json`). Everything else is code on `main` `0ea3b248`: pages served in memory from `site/server.py` (no socket), with the switches unset and again set as Gavriel read them on the VM. Test runs: `ghl-app` 326 OK, `ghl-audit-app` 230 OK, `ghl-health-app` 37 OK; AVC and `chrome-ext` could not run fully in this box (missing `fpdf2`, `pytest-socket` and `node_modules`), so the last green CI runs stand (`avc-tests` on `5a812986`, `chrome-ext-tests` on `b191309b`, no file changed since).

## Summary

| Service | P0 | P1 | P2 |
|---|---|---|---|
| AVC (`check.answertrackerai.com`) | 1 | 3 | 6 |
| GHL App 1 (`answertrackerai.com`) | 1 | 2 | 4 |
| GHL App 2 (`audit.answertrackerai.com`) | 0 | 2 | 3 |
| Apify actors | 1 | 2 | 4 |
| Domain API | 1 | 1 | 0 |
| Chrome extension, MCP server | 0 | 0 | 2 |
| **Total** | **4** | **10** | **19** |

**P0 list**
1. **AVC:** a buyer who has just paid and makes any intake mistake sees "Preview mode: not connected (…)" (`site/thanks.html:24`).
2. **GHL App 1:** the in-app page shows our own AI cost as "Usage this month: $X.XX" on a paid app whose listing says there are no other fees (`ghl-app/page.py:495`).
3. **Apify:** `podcast-transcriber` is **public and priced on the Store** (daily usage read), while every doc says it is unpublished; the Store build is the old copy, without the unticked consent box and the 15-minute line.
4. **Domain API:** the bots' contract names `https://domain-trading-api.onrender.com`, which now answers 404 `no-server`; the API is live on the VM (`docs/contract/README.md:18-19`).

Not live, so not swept: `ghl-health-app` (draft; `health.answertrackerai.com` has no DNS) and the RapidAPI relay (`apify-actors/shared/rapidapi_relay.py` is not deployed). The 3 `rapidapi-*` actors are private on Apify. Gavriel's 14 Dec check says their RapidAPI listings exist with paid plans only (they point at `*.p.rapidapi.com`, so no dead host).

## robots.txt / sitemap.xml / llms.txt (live, from DOM Architect's table)

| Host | robots.txt | sitemap.xml | llms.txt | Matters? |
|---|---|---|---|---|
| `check.answertrackerai.com` | 200 | 200, 27 URLs | 200 | Yes, this is the site people search for. In code, every sitemap URL serves 200 and none is disallowed. **But** `/privacy.html`, `/terms.html`, `/refunds.html` are listed while they carry `noindex` (P2 A6) |
| `answertrackerai.com` (App 1) | 404 JSON | 404 JSON | 404 | Barely. Marketplace apps are found in the Marketplace, not by Google. The only indexable pages are `/support`, `/privacy`, `/terms` |
| `audit.answertrackerai.com` (App 2) | 404 | — | — | No. Private pages carry `noindex` (`ghl-audit-app/texts.py:67`); report and setup links are token-gated |

Why `/free/` is disallowed on AVC: `/free/FREE-<hex>` is one visitor's own free-check result page. It holds the business name they typed, and each hit costs a read from the private result store (it is a rate-limited "unauthenticated token route", `site/server.py:290`, route at `:2521`). Keep it disallowed. **Any free-tool landing page must live on a new path such as `/tools/…`, never under `/free/`.**

## Render `no-server` 404 and `api.answertrackerai.com` TLS failure

- **The domain API has already moved to the Oracle VM.** Today's `ops-health` run reads `OPS_API_BASE=https://domain-trading-api.92.4.213.108.sslip.io` and passes: `status ok, version 7.12.0, commit d41941fe, 593 ms`. All 8 runs since 12 Dec are green. `src/` and `data/` have not changed since `d41941fe`, so the VM image is current.
- **Render:** `x-render-routing: no-server` means Render's edge has no service bound to that host name. The Render service was deleted or suspended after the move, so **the documented rollback to Render no longer exists**. The move's live-check results and a "switch done" note were never written into `CR-migrate-domain-trading-api-render-to-oracle-2026-12-18.md`. DOM's last entry still calls Render the live host.
- **Who still points at Render:** the bots' contract (`docs/contract/README.md:18`), `docs/requests/bot-logic/10-browser-gavriel-only.md:11`, the `ops-health` default when the variable is empty (`scripts/ops-health.ts:9`), `docs/contract/ops-monitors.md:7`, `deploy/domain-api/README.md:3,25`, `render.yaml`, `docs/DEPLOYMENT.md:28` and the CLAUDE.md products row. **No customer-facing page, extension, actor or MCP file uses it.** The monitor is fine only because the repo variable is set.
- **`api.answertrackerai.com`:** an A record to the VM (`92.4.213.108`) was added outside the repo after 18 Dec. The VM's Caddy has no site block for that name; the only new block is the sslip.io one (`deploy/domain-api/Caddyfile.snippet`). So Caddy has no certificate for that name and closes the handshake, which shows up as "unexpected eof". Nothing in the repo uses that name, so there is no impact today. Either add a Caddy block for it (a VM change: Gavriel, after Dvir's yes; the contract then moves to it) or remove the DNS record so nobody shares a URL that fails.

## Findings

Format: **ID. Severity. Service. Location.** What a customer sees / what is wrong / evidence / fix / small and isolated.

### P0

**A1. P0. AVC. `ai-visibility-check/site/thanks.html:24`.**
- **What the customer sees:** someone who just paid $149 and mistypes their email, enters a non-US city, or hits any 400/429/500 sees *"Preview mode: not connected (That email doesn't look right.)."* At the moment of payment, it reads as if the order went nowhere.
- **Evidence:** `} catch(err) { m.textContent = "Preview mode: not connected (" + (err.message||err) + ")."; }`. In memory, `POST /api/intake` with `email:"bad"` returns `400 {"error": "That email doesn't look right."}`.
- **Fix:** show the server's `error` text as it is, and a plain fallback for network errors ("Could not send. Please try again, or contact support.").
- **Small and isolated:** yes. One page pin in `tests/fixtures/page_pins.json` may need re-recording.

**G1. P0. GHL App 1. `ghl-app/page.py:243,495`, live and `main`.**
- **What the customer sees:** "Usage this month: $0.37" (for example) on the in-app page.
- **What is wrong:** that number is **our** AI spend for their account (`st.spend_total`). On a paid app whose listing says "There are no other fees charged by the app" (`listing/LISTING.md:23`), it reads like a charge, it reveals our cost per customer, and a Marketplace reviewer may question it.
- **Fix:** delete the dollar sentence and keep "Run now is available once per day (UTC) while usage is within limits."
- **Small and isolated:** yes, one line plus its test.

**P1-apify. P0. Apify, `podcast-transcriber` (`UmFPTSBE8dWmESgmP`).**
- **What is wrong:** the daily usage read shows `isPublic: true` with pay-per-event prices, and the code map (line 84) says "now LIVE (public, pay-per-event, build 0.1.5)". But DOM-TO-GAVRIEL (18 Dec), the CR and Risk's verdict treat it as unpublished, with its publish a later yes.
- **What the customer sees:** the Store build is older than the repo folder. A visitor gets the old copy, without the 15-minute free-plan line and without the unticked consent box that Risk required.
- **Why it matters:** a consent/rights claim on a live public page is the kind of thing that hurts trust and platform standing.
- **Evidence:** `apify-usage` branch, `usage/2026-12-18.json`. 0 outside runs and 2 owner runs, so nobody outside has used it yet.
- **Fix, Dvir picks one:**
  - (a) Gavriel unpublishes it in Console until the publish yes.
  - (b) Dvir's yes for a manual `apify-push` of the repo folder, after Gavriel's Console daily-test result.
- **Small and isolated:** no, it needs a decision.

**D1. P0 (bots, not customers). Domain API. `docs/contract/README.md:18-19`, `docs/requests/bot-logic/10-browser-gavriel-only.md:11`.**
- **What the bots see:** Gavriel and the other bots are told the base URL is Render, which now answers 404. Line 19 still says the VM host is "built, not live".
- **Fix:** name the sslip.io host as the base URL, drop the "sleeps / wait 180 s" text, add a contract CHANGELOG line, and release. **Until then, use `https://domain-trading-api.92.4.213.108.sslip.io`** (it passes the daily monitor).
- **Small and isolated:** yes, docs only.

### P1

**A2. P1. AVC. `site/server.py:1884` and the GET fall-through; `/r/<bad>`, `/status/<bad>` (around `:2519`).**
- **What the customer sees:** every miss shows the raw text `{"error": "not found"}`. That includes a mistyped URL, an old or mistyped report or status link from an email, and a switched-off page.
- **What is fine:** no stack trace leaks (`send_error` is overridden; exceptions are logged by type name only).
- **Fix:** a small styled HTML 404 for non-`/api/` GETs, with a home link and, for `/r/` and `/status/`, "check the link in your email or contact support".
- **Small and isolated:** yes, but many tests and pins assert the current body.

**A3. P1. AVC. The sample practice's real name is in the public repo.**
- **What is wrong:** the home page, the sample HTML and the PDF all say "name withheld", and the sample shows a 0/100 score. The real name sits in `scripts/build_sample.py:35`, `engine/tests/fixtures/sample-2026-12-18/` (order log and register snapshot), `CR-avc-redesign-analytics-v1-2026-12-18.md` with its assets, and older DOM-TO-GAVRIEL text. The selection rule (lowest NPI, Raleigh) is also published.
- **Why it matters:** anyone can tie a named practice to a public 0/100 score.
- **Fix:** a placeholder name in the script and fixtures, then re-pin.
- **Founder call:** git history keeps the name. A real removal needs a history rewrite or a private repo, and that is Dvir's decision.
- **Small and isolated:** medium (touches fixtures).

**A4. P1 (legal text). AVC. `site/privacy.html`, "AI assistants".**
- **What is wrong:** the page says only paid reports send data to OpenAI, Google and Anthropic. The free check also sends the question to Gemini, or to OpenAI as a fallback (`engine/aivis/order.py:4`).
- **Fix:** "the free check and paid reports".
- **Small and isolated:** yes, one sentence, but it needs Risk & Review.

**G2. P1. GHL App 1. A trial is capped at 3 business accounts per company, and no customer text says so.**
- **Where:** `config.py` sets `GHL_TRIAL_MAX_LOCATIONS=3`, and `runs.limit_reason` then returns `trial_limit`.
- **What the customer sees:** account 4 shows "The free-trial limit for your company is reached…" (`page.py:452`).
- **What is wrong:** the listing, the terms and `/oauth/success` all promise every install a 14-day Pro trial, and the success page adds "installed in each" account.
- **Fix:** add "Trial: up to 3 business accounts per company" to the listing Costs, the terms and the success page.
- **Small and isolated:** yes, text only (the listing change rides the resubmit).

**G3. P1. GHL App 1. Run now ignores the `GHL_APP_ENABLED` kill switch.**
- **Where:** `runs.run_now` and `page.handle_run` never read it; it is only read at `runs.py:386`.
- **What is wrong:** while the switch is 0, a customer can still start paid AI calls (up to the caps), against `deploy/scheduler/INSTALL.md:7` ("only Dvir's decision turns it on"). And the success page's "first check runs automatically soon after install" is false.
- **Fix:** refuse Run now when the switch is off, with a clear message.
- **Small and isolated:** yes. The live value is not visible from here.

**B1. P1. GHL App 2. `ghl-audit-app/listing/LISTING.md:9,11,13`, `static/terms.html:10`.**
- **What is wrong:** the listing and terms promise installer settings that do not exist: brand name, logo and colours; leads sent to your own webhook; daily and monthly limits you set and can watch. No route writes any of them; only tests call `Store.put_installer`. The README lists "Installer settings screen" under "Not built yet".
- **Why it matters now:** the app is not submitted, but the terms are live.
- **Fix:** cut those claims until a settings screen exists.
- **Small and isolated:** yes.

**B2. P1. GHL App 2. `ghl-audit-app/install.py:255`.**
- **What is wrong:** with `AUDIT_SETUP_SECRET` unset, a location install redirects to `/oauth/success`, which App 2 does not have. The installer lands on `404 {"error":{"code":"not_found",…}}`. `CR-ghl-app1-post-install-onboarding-2026-12-18.md:44` records that live 404.
- **Fix:** a static `/oauth/success` page.
- **Small and isolated:** yes.

**S1. P1. Apify, `bulk-pagespeed-checker`.**
- **What the customer sees:** the Store still shows the old title "Core Web Vitals for Every Page in Your Sitemap, as CSV". The actor never reads a sitemap: `runner.py` takes `urls` only.
- **Why:** `apify-push` does not set Store fields, and `tools/sync-store-meta.py` `ACTOR_IDS` lacks this actor. The new description and `logo.png` are not on the Store either.
- **Fix:** add `N3kP7mY8JfUQ1LsDo` to `ACTOR_IDS`, then sync (Dvir's yes) or Gavriel pastes the text in Console; Gavriel uploads the logo.
- **Small and isolated:** yes.

**S2. P1. Apify, `ai-brand-mention-check`.**
- **What the customer sees:** the Store description still reads "A fast sample on small models". The code runs 1 uncharged question on the free plan (`runner.py:183-189`), and only the README says so.
- **What is wrong:** `ACTOR_IDS` lacks `mRBZmcvl4GYbW1zqn`, and `sync-store-meta.py:24` has a stale "Not pushed yet" TODO.
- **Fix:** as S1.
- **Small and isolated:** yes.

**D2. P1. Domain API. The rollback and the defaults still point at Render.**
- **Where:** `scripts/ops-health.ts:9`, `docs/contract/ops-monitors.md:7`, `deploy/domain-api/README.md:3,25`, `render.yaml`, `docs/DEPLOYMENT.md:28`, the CLAUDE.md products row.
- **What is wrong:** if the repo variable is ever cleared, the monitor goes red on Render instead of watching the API, and the written rollback cannot work.
- **Fix:** make the VM host the default (keep the override), rewrite the rollback as "redeploy the previous SHA on the VM", and mark Render gone. Gavriel writes the live check into the migrate CR.
- **Small and isolated:** yes, one test plus docs.

### P2

| ID | Service | Location | What is wrong | Fix (all small and isolated) |
|---|---|---|---|---|
| A5 | AVC | `site/assets/app.js:94` | The free-check wait reads "about 1 minutes" (`eta_min: 1`) | "about a minute" / handle the singular |
| A6 | AVC | `discovery.PUBLIC_PAGES` → `sitemap.xml` | `/privacy.html`, `/terms.html`, `/refunds.html` are in the sitemap but serve `noindex`. Search Console flags "Submitted URL marked noindex" | Drop them from the sitemap |
| A7 | AVC | page heads | No canonical or Open Graph on `/`. No description, canonical or OG on `/sample-report.html`, `/agency.html`, `/reserve.html`. No canonical or OG on `/faq.html`, `/more.html`. (The `/for/<trade>` and city pages are fine.) | Home page canonical + OG first, then the rest; re-pin |
| A8 | AVC | `site/index.html` `#sample` | The paragraph ends "…without web search" with no period | Add the period |
| A9 | AVC | `site/discovery.py:71`, `:499` | The FAQ and trade pages say questions are asked "several times". With `AIVIS_ROUNDS=adaptive` each is asked once plus a re-ask round. These pages are not routed through `cost_cut_mode()` like the agency page (the VM value is not verified) | Route both sentences through `cost_cut_mode()` |
| A10 | AVC (internal) | `deploy/GO-LIVE.md` | It lists G3, tracking and freemium as "off-planned, no date". Gavriel's VM read shows `AIVIS_GEMINI_MODE=memory`, tracking on, freemium on | Update the table from the VM read |
| G4 | GHL App 1 | `oauth.py:159-183` | Install errors are raw JSON in the installer's browser (400 `missing_code`, 502 "platform rejected", 503 `not_configured`). No code, token or location id is echoed | One small HTML error page |
| G5 | GHL App 1 | `legal.installed()` | `/oauth/success` says "installed" to anyone (it is static), and it has no `noindex` | Say "If you just installed…" and add `noindex` |
| G6 | GHL App 1 | `app.py:17` | `/health` lists which providers and keys are configured (no values, no cost) | Public `{"ok":true,"version":…}`; detail behind the cron bearer |
| G7 | GHL App 1 | `app.py:34-36` | A browser 404 gets JSON. Optional: a static `robots.txt` with `Disallow: /oauth/ /page /cron/` | HTML 404 for `Accept: text/html` |
| B3 | GHL App 2 | `app.py:136-140` | `/health` shows `live_ai`, `live_billing`, `ai_paused` and warnings such as `token_key_missing` | As G6 |
| B4 | GHL App 2 | `app.py:205` | A lead clicking an old `/f/` form or `/r/` report link gets JSON | HTML 404 on `/f/` and `/r/` |
| B5 | GHL App 2 (internal) | `README.md:64` | Says "nothing deployed", but the app is live | Docs |
| S3 | Apify | `tools/sync-store-meta.py:20` | `ACTOR_IDS` lacks 4 public actors: `broken-link-auditor`, `bulk-pagespeed-checker`, `ai-brand-mention-check`, `podcast-transcriber` | Add the ids |
| S4 | Apify (internal) | CLAUDE.md products row; `tools/apify_guard.py:29` | Say "5 public"; the Store has **8 public**, priced actors. The 3 not usually named are `bulk-dns-email-auth-checker`, `sitemap-url-extractor` and `broken-link-auditor` | Correct the count |
| S5 | Apify (internal) | `proposals/cold-start-2026-12-16/README.md:19` | Says the free plan gives "0 rows"; the code now gives a 1-question sample | Docs |
| S6 | Apify | `ai-brand-mention-check/.actor/actor.json` | Version is `0.3`, but the 18 Dec push built `0.2.9` | Align the version |
| C1 | Chrome ext (internal) | `chrome-ext/STORE-NOTES.md:27,43`, code map line 42 | Stale lines: says a privacy page needs a request (it exists: `site/chrome-ext-privacy.html`); points to the `@claude` issue path (off); names a `make-icons.mjs` that does not exist | Docs |
| M1 | MCP server | `mcp-server/registry/server.json` | `repository.url` points at a repo that does not exist yet (created at release, `docs/mcp-release-checklist.md:28`) | At submit time |

### Checked and clean
- **AVC checkout rail:**
  - The only `data-pay` key on the pages is `payLinkCheck`. The agency packs use `/go/payLinkAgency<N>`. Unknown or switched-off keys return 404.
  - `site/onsale.py` guard: ok (unset) and ok (agency). The add-ons on `more.html` say "Not on sale yet" and have no button.
  - Prices: $149 is the same everywhere and matches `products.PRODUCTS`. The agency packs ($59, $245, $475, $1,075) match `AGENCY_BUNDLE_PRICES_USD`.
- **AVC claims and pages:**
  - The free-check copy ("one AI model with web search, asked once") matches `FREE_QUESTIONS = 1`.
  - The delivery promise ("2 business days after payment and completed intake") is the same on 4 pages. The refund trigger is 5 business days.
  - The sample HTML and the 6-page PDF agree.
  - Every page has a viewport meta, and the CSS breakpoints go down to 340px. Nothing fixed-width breaks at 375px.
- **GHL App 1 legal pages:** the privacy page matches the code (12 runs kept, uninstall deletes, 4 engines, 300-character excerpt). The terms and support pages match the plans: Free = 1 account, 2 engines, 3 prompts, every 2 weeks; Pro = 4 engines, 10 prompts, weekly. Run now is once per UTC day.
- **GHL redirects:** no secret appears in any redirect.
- **GHL App 2 privacy page:** matches the code.
- **Apify input forms:** the default Run of each of the 4 named actors works with no edits. Dataset schemas match what the code pushes. The pagespeed default needs `PAGESPEED_API_KEY` on the live actor; this was not checkable offline, and without it the run stops with a clear message.
- **Chrome extension:**
  - Only `activeTab` and `scripting`, with no host permissions and no remote code.
  - The only outside links are 2 `?ref=ext-chrome` links to AVC.
  - `PRIVACY.md` matches the behaviour.
- **Live App 1 vs `main`:**
  - What customers see is the same, apart from `/oauth/success`: `0b36de36` returns JSON there, while today's live check got the HTML page from `4a4934cb`. **So live App 1 is at least `4a4934cb`, not `0b36de36`.** Gavriel confirms with `/api/ops/version` after the `673d6c68` deploy.
  - HighLevel's webhook key changes on 21 Dec 07:30 UTC. Live already carries both keys.

### Small isolated fixes ready to greenlight (not built in this CR)
1. **G1:** remove the "Usage this month: $" line (App 1; ride the `673d6c68` deploy or the next one).
2. **A1:** the honest intake error on `thanks.html` (AVC).
3. **D1 + D2:** the contract and defaults to the VM host, plus a release (docs and one test; no live change).
4. **G2, B1:** listing/terms text (the 3-account trial cap; cut App 2's unbuilt settings claims).
5. **B2:** a static `/oauth/success` on App 2.
6. **A6 + A7:** sitemap without noindex pages; canonical and OG on the home page.
7. **S1, S2, S3:** add the 4 missing ids to `ACTOR_IDS` (code only). Running the sync is Dvir's yes.

Each is a separate CR from Gavriel. Building it on `main` is DOM's work; deploying it to a live host is Dvir's yes.

---

## Part 2: The first paying customer

### The starting point (facts, not guesses)
- **Apify:** 8 public priced actors, **0 outside runs and 0 outside users in 30 days on every one** (`apify-usage`, `usage/2026-12-18.json`). Being listed is not being found.
- **AVC:**
  - The visit counter and channel attribution are built (`AVC_TRACK`, `AVC_ATTRIB`, `AVC_FUNNEL`).
  - The opt-in share link and score badge are built too (`AVC_SHARE`, `/s/<id>/badge.svg`).
  - Gavriel's VM read says tracking is on. `AVC_ATTRIB`, `AVC_FUNNEL` and `AVC_SHARE` are off.
- **GHL App 1:** not approved in the Marketplace yet. It has an upgrade banner already (`ghl-app/page.py:387`).
- **MCP server:** built and unpublished. Nothing in the Apify outputs points to a paid product.

### Rule zero: fix the leaks and switch on attribution first
P0s A1 and G1 sit exactly on the two paths where money changes hands. **No channel should be launched before they are fixed.**
- **Measurement first:** turn on `AVC_ATTRIB=1` and `AVC_FUNNEL=1`. Both are built and off; they need Risk & Review and Dvir's yes. Without them, no channel below can be judged.
- **What they give:** first-touch referrer group, utm and landing path, and a checkout-click count with bots and our own traffic filtered out.
- **Cost:** $0.

### Proposals, ranked by likely speed to a first real payment

Each proposal gives five fields: who (the buyer and their pain), where in the repo, cost, the metric with its day-30 stop rule, and the platform terms.

**1. GHL App 1 live on `673d6c68` (with G1, G2) and resubmitted to the Marketplace.**
- **Who:** HighLevel agencies, who already pay monthly with a card on file. Their pain: clients ask "does ChatGPT mention us?", and they have nothing to show.
- **Where:** `ghl-app/` (listing `listing/LISTING.md`, upgrade loop `page.py:387` `_upgrade_copy`, trial `tiers.py`).
- **Cost:** $0 to build. AI cost per install is capped (`tiers.py`). Deploy and resubmit are each Dvir's yes.
- **Metric:** installs from outside companies, trial-to-paid, and upgrade clicks.
  - **Stop rule:** none for approval itself. If 30 days after approval there are 0 outside installs, rework the listing keywords.
- **Terms:** a normal Marketplace app; billing goes through the platform.
- **Why #1:** the only channel where the buyer's billing is already wired.

**2. Apify Store search optimisation, plus one honest line in each output that points to the paid product.**
- **Who:** marketers and SEO freelancers searching the Store for "AI visibility", "ChatGPT brand mention", "domain availability bulk", "Core Web Vitals bulk". Their pain: they need a quick answer without building a script.
- **Where:**
  - Store text: `apify-actors/*/.actor/actor.json` (title, description, categories), each README's first 3 lines, and `tools/sync-store-meta.py` for the push.
  - Output line: `ai-brand-mention-check` and `domain-checkup-report` add one final dataset or log line, "Full 24-question report: check.answertrackerai.com/?ref=apify-<actor>".
- **Cost:** $0. Each Store text change is Dvir's yes.
- **Metric:** outside runs per actor (the daily usage read already counts them), plus `ref=apify-*` visits on AVC.
  - **Stop rule:** an actor with 0 outside runs 30 days after its rewrite drops to maintenance only.
- **Terms:**
  - Apify allows links in README and output.
  - No keyword stuffing and no claims beyond what the code does (titles must match behaviour; see S1).
- **Note:** a pay-per-event run by an outside user **is** a paying customer, a few cents at a time.

**3. Free deterministic "Can AI read my site?" tool page on AVC, at `/tools/ai-crawler-check`, with JSON-LD and a sitemap entry.**
- **Who:** small-business owners and web freelancers searching "is my site blocked from ChatGPT", "GPTBot robots.txt check". Their pain: they fear being invisible to AI search.
- **Where:**
  - A new page in `ai-visibility-check/site/` and a route in `server.py`. The check is the same robots.txt / AI-crawler parsing the Chrome extension already does (`chrome-ext/`), moved into shared code once and not copied.
  - The CTA goes to the free AI check, then the $149 report.
  - Not under `/free/` (see above).
- **Cost:** $0. No AI call: it fetches the visitor's own public robots.txt with the same SSRF guards as the existing checks.
- **Metric:** outside tool uses → free checks → checkout clicks (with `AVC_FUNNEL`).
  - **Stop rule:** 0 outside organic visits by day 30 after Search Console indexing.
- **Terms:**
  - It reads only a public file the visitor names.
  - It makes no claim about AI answers without a real run.
  - Search Console is a new account: Dvir's yes.
- **Do this, not this:** do not mass-produce city×vertical pages. The 15+ `/for/<trade>` pages already exist; measure them first (attribution). New pages come only with real stored data behind them.

**4. Opt-in share link and score badge (`AVC_SHARE`, built and off).**
- **Who:** a business that ran a check and wants to show it, or an agency showing a client. The loop: every badge is a backlink and a "check yours" entry point.
- **Where:** `ai-visibility-check/site/share.py`, `/s/<id>`, `/s/<id>/badge.svg`; its counts are under `GET /api/stats?by=share`.
- **Cost:** $0. It needs Risk & Review on the page and the deny list, then Dvir's yes (GO-LIVE row `AVC_SHARE`).
- **Metric:** shares created, and visits with `ref=share`/`badge` that lead to a free check.
  - **Stop rule:** fewer than 3 outside shares in 30 days, switch it off.
- **Terms:**
  - Strictly opt-in; the visitor chooses to make it public.
  - The business name is visitor-supplied, so the deny list matters.
  - The 90-day expiry is built in.
- **Pairs with GHL App 1:** later, a "share this result with your client" link inside App 1.

**5. MCP: publish `mcp-server/` (`looped-kite-mcp`) to the Official MCP Registry, and rely on Apify's own MCP server for the actors.**
- **Who:** developers and AI agents looking for email-auth, link-check or domain tools. The honest view: **this is discovery, not a payment rail.**
- **Where:** `mcp-server/` with `registry/server.json`. PulseMCP picks it up from the Official Registry. `glama.json` and `smithery.yaml` are also ready.
- **Agents that pay:** these exist only through Apify. Apify's MCP server lets agents call any public Store actor, billed to the agent owner's Apify account per event. Our 8 public actors are already reachable that way with no work. Their Store descriptions are what an agent reads when picking a tool, so proposal 2 serves agents too.
- **Cost:** $0. It needs a PyPI account and a GitHub repo `looped-kite-mcp` (accounts = Dvir's yes). Listing on the Official Registry, Glama and Smithery is free as far as we know: those pages were not fetched (`registry/SOURCES.md`), so Gavriel confirms before the submit.
- **Metric:** PyPI downloads, and `ref=mcp` visits.
  - **Stop rule:** none needed (it is free to keep). Count it as $0 revenue in plans.
- **Terms:** an open-source MIT package. It is read-only and sends nothing.

### Unlikely to pay (say no, or park)
- **Paid MCP or per-call agent APIs outside Apify:** pennies per call, and only Apify fits our payout setup (13 Dec research).
- **Chrome Web Store:** the extension is free with no billing; it is a funnel at best (`?ref=ext-chrome` already exists). Publish it when convenient, but do not count on it.
- **RapidAPI:** paid-only plans with no traffic. Park it until an Apify actor shows outside demand.
- **WordPress plugin directory:** a new product (PHP), a long review queue and a different buyer. Not now.
- **Social posting and cold email:** already measured at 0. Keep them paused.

### Top 5 picks
1. App 1 deploy + resubmit (with G1/G2 fixed).
2. Apify Store text sync + one `?ref=apify-*` line in two actors' outputs.
3. `/tools/ai-crawler-check` free page on AVC + Search Console.
4. `AVC_SHARE` badge loop.
5. MCP registry publish (discovery only).

Before any of them: fix A1 and G1, and turn on `AVC_ATTRIB` and `AVC_FUNNEL`.
