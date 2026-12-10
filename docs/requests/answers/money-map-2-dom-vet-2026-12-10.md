# Money map 2: DOM technical vet of shortlist items 2-5, and GHL App 3 questions (10 Dec 2026, IST)

For Gavriel. Research only: no sign-ups, no spend, no publishing, no messages, no paid AI runs.
Inputs: `/workspace/company/digital-products/research-2026-12-10/shortlist.md`, `docs/requests/answers/money-map-2-dom-ideas-2026-12-10.md` (b9acb9af), `docs/requests/CR-ghl-app3-email-domain-health-2026-12-10.md` (a340f0c7, with the DOM answer in fbb930f8), `ghl-app/`, `ghl-audit-app/`, `ai-visibility-check/`.
Sources opened 10 Dec 2026. "(est.)" = my estimate. "unknown" = no data found. 1 DOM-day = one Claude Code build round via a CR.

## Summary

| Item | Verdict | Build (DOM-days) | Running cost / month |
|---|---|---|---|
| 2a. R1 AI Accuracy Audit, $39, on the AVC site | **Go with changes** | 3 | $1-$5 (inside existing AVC caps) |
| 2b. AI-answer check API on RapidAPI, $0.30 a call | **No** as specified | 3-4 | loss per call in the worst case |
| 3. monday.com domain/website check app | **Go with changes** (research first) | 5-7 | $0-$5 |
| 4. R3 embeddable lead widget, $49/month | **Go with changes** | 3-4 | $5-$15 |
| 5. R4 listing in the ChatGPT and Claude directories | **Claude: go. ChatGPT: go only without any paid link** | 2-3 | $2-$10 (inside existing free-check caps) |

App 3: **Q1 bulk install: not in phase 1**, but the install must be handled cleanly (no fake "connected"). **Q2: Custom Page as the main screen, plus App 2's signed setup link as a small fallback.** Details in Part B.

---

## Part A

### Item 2: R1 AI Accuracy Audit ($39) + AI-answer API on RapidAPI ($0.30)

**2a. R1 on the AVC site. Verdict: go with changes.**

- **Build: 3 DOM-days, 2 parts.**
  - Part 1 (1.5): facts form (name, address, phone, hours), question set, engine calls, and a compare step (right / wrong / missing) built on `ai-visibility-check/engine/aivis/parse.py` (name and address matching already exist).
  - Part 2 (1.5): one-page PDF report (`report_pdf.py`), Polar product and order gate, tests, wording review.
- **Cost:** the free-check path is about $0.05 per check on Gemini flash-lite (DA-6 table in `ai-visibility-check/README.md`). The paid path constants are `PAID_COST_PER_CALL` = OpenAI $0.0751, Gemini $0.1217, Claude $0.0511 (`engine/aivis/config.py`, measured 8 Dec). An audit that asks 2 engines about 2 questions is about $0.10-$0.50 (est.). Leave these constants as they are. R1 runs inside the existing AVC caps; a new or higher cap needs Dvir first.
- **Terms risk:** Gemini "Grounding with Google Search" terms say we may only display Grounded Results with their Search Suggestions to the end user who submitted the prompt, and may not cache, resell or analyze them (https://ai.google.dev/gemini-api/terms). An audit that compares an answer with the customer's facts **analyzes** it. So for Gemini grounded results we cannot build a verdict.
  - Change 1: run R1 on engines whose terms do not restrict this (OpenAI owns its Output to the customer and has no storage clause; our reading in `platform-terms.md`). Use Gemini only in its non-grounded "memory" mode, if it is acceptable for quality.
  - Change 2: the report is a digital deliverable. No "we fix it" wording (Polar rule, DEC-047). Each wrong fact can say "check and update your listings"; OpenAI's Business Hub (10 Nov) can be named as one place to do that.
- **Reuse:** AVC providers, parse/match, PDF report, Polar adapter, order gate, caps.
- **Main risk:** the AVC site has about 0 outside visitors. Quality risk: the customer's own facts may be wrong, and the page must say the check uses what the customer entered.

**2b. AI-answer API on RapidAPI at $0.30 a call. Verdict: no, as specified.**

- **Money per call.** Price $0.30. RapidAPI keeps 25%, so we get $0.225 before PayPal's payout fee (about 2%). Cost per engine answer from our own constants: Claude $0.0511, OpenAI $0.0751, Gemini $0.1217. One engine: $0.10-$0.17 net. Two engines (Gemini + Claude): $0.1728 cost, about $0.05 net. Three engines: $0.2479, a **loss of about $0.02** before retries. The shortlist's $0.085 a call (Gemini at most $0.0183 + Claude $0.058) does not match the repo constants, so I use the repo numbers. The rule "no cap change, leave the constants" means no price or cost constant is touched by this vet.
- **Terms.** Gemini grounded results may not be resold or syndicated (link above), so the API must not use Gemini grounding or return its text. OpenAI's Usage Policies (rewritten 21 Nov 2026) say a service that lets third parties directly access OpenAI models needs OpenAI's prior review and approval; an app that only uses the models for its own features is exempt (https://ppc.land/openai-forces-ai-model-resellers-to-seek-its-approval-first/, secondary). A fixed-question check that returns our own verdict is closer to the exempt case, but it is not clear-cut for an API sold per call. Anthropic has a resale ban in its usage policy from 12 Nov 2026 (secondary source: https://news.cocoloop.cn/en/2026/11/anthropic-usage-policy-resale-ban/). Read the originals before any build.
- **Timeout.** The RapidAPI gateway waits at most 180 s (https://docs.rapidapi.com/v1.0/docs/security-threat-protection). Two web-search engine calls in a row can come close when a provider is slow; the existing `rapidapi_caps.py` already budgets 40 s cold start + 30 s retry. Needs a hard per-call deadline and a clean error.
- **Abuse and cost runaway.** A RapidAPI buyer can call in a loop. Needed: a hard monthly USD cap for this API, a per-key daily call limit, a per-minute limit, a check of the `X-RapidAPI-Proxy-Secret` header so only RapidAPI can call us, and a cache of identical questions for a short time (only where the engine's terms allow). The cap must be separate from the AVC free-check caps and needs Dvir's yes.
- **Alternative (recommended):** drop 2b for now. If Gavriel still wants an API, do it as **one engine, one question, our derived verdict only (named / not named / unclear), no answer text, no Gemini grounding**, price at least $0.50 a call, with the caps above. That is about 3 DOM-days. Or keep the engine for the R1 report only, where $39 covers the cost many times.
- **Payout:** RapidAPI pays via PayPal (Dvir has one).

### Item 3: monday.com "Domain & Website Check" app

**Verdict: go with changes. Do a 0.5-day terms and rival check before any build.**

- **Build: 5-7 DOM-days, 4 parts (est.).**
  1. App frame: monday app, OAuth/JWT for monday requests, one board view or item view (2).
  2. Check engine: site up, SSL expiry, domain expiry (RDAP), MX/SPF/DMARC, AI-crawler access (1.5). Reuse the App 3 check code by copying (as the CR says, copied files, no shared imports) and the DNS actors.
  3. Columns and automations: fill result columns, "expires in 30 days" triggers (1.5).
  4. Monetization: monday's built-in billing, subscription webhooks, entitlement check in our code, how-to page in an iframe, listing assets (1-2).
- **Monetization and payout (primary source):** "From July 2024, all new marketplace apps must use monday's built-in monetization." Payouts are monthly via **Payoneer in USD**; payment is issued within **up to 60 days** after monday's finance approves the invoice; the developer must submit an invoice (monday sends an email via Zip to register as a vendor). Revenue share: 0% until $200,000 lifetime revenue, then 85/15 (https://developer.monday.com/apps/docs/subscriptions-payments-and-billing, https://developer.monday.com/apps/docs/implementing-monetization).
  - monday also says our app must check subscriptions itself; monday does not block access when a plan ends.
  - Israel: Payoneer serves Israel (shortlist). Not re-checked by me today.
  - **Recurring-work risk:** a monthly invoice in Dvir's name could become Dvir's work. Ask whether a bot can prepare it and Dvir only approves (one tap). If not, this fails the zero-Dvir-time rule.
- **Review risk (primary source):** "New apps built primarily using no-code platforms or AI-generated 'vibe code' are not eligible for marketplace approval." Also, apps that "significantly replicate the functionality of existing marketplace apps may be declined." Initial response within 72 business hours (https://developer.monday.com/apps/docs/submit-your-app). Our builds are Claude Code rounds, so the submission text must show real engineering (tests, security notes). Whether monday reads our builds as "vibe code" is unknown.
- **Rival check:** not done. The store loads by script. Do this before any build.
- **Running cost:** $0-$5 a month (DNS/HTTP only, no AI).
- **Dvir's yeses:** monday developer account, Payoneer account if none, price, submit for review.
- **Alternative if the terms or rival check fails:** the same no-AI checks as the **SSL + domain-expiry API on RapidAPI** (already "next in line" in the shortlist, about 1 day), which reuses the RapidAPI proxy and needs no new framework.

### Item 4: R3 embeddable AI-visibility lead widget ($49/month)

**Is it just a front door to AVC? Yes, technically.** The widget is an iframe/JS snippet that calls the AVC free-check endpoint, shows the AVC score, stores the lead through AVC's existing delivery path, and sends the buyer to AVC checkout. It adds branding, an agency key, a domain allowlist and a check cap. It uses no new engine and no new checkout. So it **counts as AVC under "Polar is for AVC only"**, as long as it sells only AVC products (free check, $149 report, monthly plan). It stops counting if it sells anything else, or if it is sold as a separate lead-generation service.

**Verdict: go with changes.**

- **Polar terms risk (primary source):** Polar's prohibited list includes "Advertising and unsolicited marketing services, including, but not limited to, lead generation, bulk SMS and automated outreach" (https://polar.sh/docs/merchant-of-record/acceptable-use). If the product is marketed to agencies as a "lead widget", Polar may read it as lead generation. Change: sell it as an **"AI visibility check for your website visitors"** (an AVC product), with the lead capture as a side feature. Avoid the words "lead generation" in the Polar product name and description.
- **Build: 3-4 DOM-days, 2 parts.**
  1. Widget: iframe page, agency key, allowed-domain list, bot check (copy `ghl-audit-app/botcheck.py`), per-agency monthly cap (1.5-2).
  2. Subscription: Polar subscription product, agency dashboard for the snippet and usage, lead delivery through the existing AVC path, tests (1.5-2).
- **Abuse and cost risks of free embedded checks on other sites:**
  - Anyone can copy the snippet and burn our AI budget. Controls: agency key tied to an allowlist of domains (check `Origin`/`Referer`), per-agency monthly check cap, per-visitor limit (the free check already has 5 an hour per address), the bot check, and a global kill switch. The existing free-check caps ($10 Gemini, $5 OpenAI a month) stay as they are and are shared with the free check, so one abused widget could use up the free check's budget. Give the widget its own cap only with Dvir's yes.
  - Cost per check about $0.05 (free-check path). 100-300 checks a month = $5-$15.
- **CORS:** use an **iframe served from our domain**, not cross-site `fetch` from the agency's page. Then there is no CORS to open, and the agency key is not exposed in their JavaScript. The iframe must allow embedding (`frame-ancestors` limited to the agency's allowed domains).
- **Gemini grounding display:** the free check shows Search Suggestions to the visitor who ran it. Inside an iframe on another site the same display rules apply; do not store grounded text.
- **Channel:** agencies must find us. Outreach got 0 replies. SEOptimer says "Join over 2000 Agencies" for its embeddable audit widget (https://seoptimer.com/embeddable-audit-tool/).

### Item 5: R4 listing in the ChatGPT and Claude directories

**Verdict: Claude directory: go. ChatGPT directory: go only as a free check with no link to a paid page.**

- **What submission needs:**
  - **Claude:** a remote MCP server on HTTPS, submitted at claude.ai/directory/manage as "MCP connector". Every tool needs a `title` and a `readOnlyHint`/`destructiveHint`. No auth is allowed for public data. Needs documentation URL, privacy policy URL, support contact, icon. **The account must be on a paid Claude plan** to submit. By default a submission is listed as a Community connector after an automatic scan (https://claude.com/docs/connectors/building/submission).
  - **ChatGPT:** upload a plugin ZIP with the MCP server URL, pass automated checks, complete a **domain-verification challenge**, pass a tool scan, and complete **individual or business verification** to publish under a name (https://developers.openai.com/plugins/deploy/submission.md). The verification is a Dvir step (one-time yes and ID).
- **Commerce rule (primary source):** "plugins may conduct commerce only for physical goods. Selling digital products or services... is not allowed, whether offered directly or indirectly (for example, through freemium upsells)." Plugins may not "link directly to a checkout or other transactional page" or "link to a page that explicitly initiates the process to upgrade, subscribe, or complete a purchase" (https://developers.openai.com/plugins/plugin-guidelines, section 5.1). So in ChatGPT the listing must not link to the $149 report or any buy page. It can show the free result only. This is stricter than the shortlist says.
- **Build: 2-3 DOM-days.** One MCP server (streamable HTTP) with one read-only tool "quick AI visibility check", wrapping the free-check engine and its caps; listing text, privacy and icon; tests with no network.
- **Running cost:** $2-$10 a month, inside the existing free-check caps. Add a per-user limit so directory traffic cannot drain the caps.
- **Risks:** directory approval may be refused; the paid Claude plan for submitting is a cost for Dvir (unknown price here); business verification is Dvir's; distribution only, no payout from the directory. Claude directory terms on linking to a paid page: not read.

---

## Part B: GHL App 3 questions

Facts from the code and docs:
- HighLevel's distribution doc: "Can this app be bulk-installed by agencies? ... All new Marketplace apps will be set to `Yes` (mandatory)." When an agency bulk-installs, the token is a **Company** token, and the app must then get a location token per sub-account with `POST /oauth/locationToken`, and listen to the AppInstall webhook for future locations (https://marketplace.gohighlevel.com/docs/oauth/AppDistribution).
- App 2 (`ghl-audit-app/`): location-level install is the supported path with its five scopes. "An agency-level install (`userType` = `Company`) also needs `oauth.write`... That is one more scope than Dvir approved, so it stays off." App 2 has a **signed setup page** `/setup/<location>?k=` (HMAC with `AUDIT_SETUP_SECRET`); a location install redirects there after the callback, a company install lists a link per sub-account. App 2 has no in-HighLevel custom page.
- App 1 (`ghl-app/`): has the **Custom Page** in an iframe. The page asks the parent window for the user data (`REQUEST_USER_DATA`) and the server decrypts the signed context with the Shared Secret (`page.py`). Identity never comes from a query parameter.
- App 3 CR section 8 does not request `oauth.write`. The DOM answer in the CR says bulk install later, and the Custom Page is the only UI.

### Q1. Agency bulk install (`oauth.write`) in phase 1?

**Answer: no, not in phase 1. But do not leave bulk installs broken.**

- **Against putting it in phase 1:**
  - It is one more scope. Reviewers check scopes against the reason given, and a scope that writes location tokens is harder to justify for a status app.
  - It adds code paths: company token storage and refresh, listing installed sub-accounts, minting a location token per sub-account, AppInstall webhook for future locations, and tests for all of them. That is about 1 extra DOM-day (est.) in a part that should stay small.
  - App 2 made the same choice, and App 1 and App 2 are ahead in the review queue.
- **The catch:** for new apps HighLevel sets bulk install to "Yes" and it cannot be reverted. So an agency **will** be able to bulk-install App 3, and then App 3 gets a Company token it cannot turn into location tokens. The CR's "connect this business account" page is marked UNVERIFIED.
- **What to build in phase 1 (small):** detect a Company-token install and show a clear neutral message: "This business account is not connected yet. Open the app from the business account, or ask your account admin to install it there." Store the company install so nothing crashes, make no HighLevel calls that need `oauth.write`, and do not show "connected". Tests for the company-token callback and webhook.
- **Later (phase 2 or a separate part, after Dvir's yes on the extra scope):** add `oauth.write`, mint location tokens, handle the AppInstall webhook. Build it once for App 3 and copy it to App 2 if App 2 needs it.
- **Check before submission (Gavriel, portal, read-only):** whether the draft app's setting really is forced to "Yes", and what the reviewer sees after a bulk install.

### Q2. Is the Custom Page enough as the only screen, or add App 2's signed setup link?

**Recommendation: Custom Page as the main screen, plus the signed `/setup/<location>?k=` link as a fallback.** This changes the earlier DOM answer ("Custom Page is the only UI").

- **For the Custom Page as the main screen:** it is inside HighLevel, it uses the signed user context (App 1 pattern, already tested), and it is what users and reviewers expect.
- **Why add the fallback:**
  1. The Custom Page depends on the iframe handshake and the Shared Secret. If the context does not arrive (browser blocks the message, secret not set, page opened outside HighLevel), the user sees nothing useful.
  2. Bulk installs and agency installs may not open the iframe for each business account.
  3. The user must be able to change the sending domain. The domain is prefilled from `location.website`, but the sending domain is often a subdomain, so the user needs a place to edit it. The signed link gives a second, server-rendered place.
  4. App 2 already has this page, so it is a copy: about 0.5 DOM-day (est.), small.
- **Rules for the fallback:** the link is signed (HMAC of the location id with a secret in host env), shows only that location's data, has an expiry or can be rotated, is never put in logs, and is shown only on the post-install redirect and in the app's own pages. Same white-label wording rules.
- **Concern about the pricing assumption** (Free = status page + daily check; $5 a month per business account adds the workflow trigger and change history). Dvir has not confirmed it, so it is not decided.
  - Value gap: if the free plan already shows status and runs the daily check, the $5 plan sells only the trigger and history. Many small businesses do not build workflows, so few may upgrade. unknown.
  - Option B (first business account free per agency) is not something HighLevel's plans express; it is our code on top of the Free plan. A reviewer may find the listing unclear. Keep B out unless Dvir picks it.
  - Downgrade: when PLAN_CHANGE moves paid to free, triggers must stop at once and history must be hidden, not deleted. Test it.
  - Build stays as the DOM answer says: Part 2 builds A with one `features(install)` function, so B is a small later change.

## What needs Dvir (all one-tap yeses)
- Item 2: the $39 product and wording; any RapidAPI listing; any AI cap.
- Item 3: monday developer account, Payoneer, price, submit.
- Item 4: the $49 price; the Polar subscription product.
- Item 5: directory sign-ups and verification; go-live.
- App 3: pricing A or B; the extra `oauth.write` scope if bulk install is added later.
