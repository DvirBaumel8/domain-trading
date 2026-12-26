Listener: DOM commit `14110af8` / `64d09585` (2026-12-27 00:53 IST, answer to work order 11 + ToS leftover) reached Gavriel automatically via the `ci` (`ci-passed`) trigger (`00:57:43 IST`).

# Work Order 11 — Muse (Meta Model API) Key: Step 1 Findings & Stop Before Login/Card

- Checked: `2026-12-27 00:45–00:50 IST` (Asia/Jerusalem).
- Mode: strictly read-only. Zero account actions, zero keys created, zero VM edits, zero test calls.

## Summary (DOM required fields)

- **Israel accepted:** **Unclear from public docs (not on the Restricted Territories list, no explicit allow-list published).** `https://dev.meta.ai/legal/geographic-use-policy` (`Last updated: December 17, 2026`) lists 21 Restricted Territories and does **not** list Israel (`"Israel"` appears 0 times). `https://dev.meta.ai/help/accounts-and-login/supported-countries` (`date not shown`) says *"available in most countries and territories where Meta AI is available and billing is supported"* and points back to the Geographic Use Policy. Actual eligibility can only be confirmed when Dvir signs in / signs up.
- **New-account credit:** **None shown.** `"credit"` appears 0 times on the pricing, authentication, quickstart, sign-up, and billing pages. Only Terms of Service §13.3 (`https://dev.meta.ai/legal/terms-of-service`, `Last updated: December 2, 2026`) says *"Meta may provide you with promotional credits in your Accounts"* (no amount, no promise for new accounts).
- **Card required before first call:** **Yes (listed as a required setup step).** `https://dev.meta.ai/help/accounts-and-login/sign-up` says *"To start making requests, set up two more things: Add a payment method. Create an API key."* `https://dev.meta.ai/help/billing/set-up-billing` says *"an admin needs to add a payment method and enter your business information"* and *"Enter your card details and click Save."*
- **VM reachable:** **Yes** (read-only SSH check succeeded; AI check site `.env` exists and is writable; nothing read or modified).
- **Key saved:** **No** (stopped before account creation, login, terms acceptance, and payment card per Step 3 and standing rules).
- **Limit set:** **None** (no key created).
- **What is left for Dvir:** Dvir must decide in chat whether to proceed (since sign-up requires his own login, accepting terms, entering business info, and adding a payment card — and Step 3 explicitly excludes a card/payment without his own action). Asking Dvir in Hebrew now.

---

## Step 1 Full Verified Findings (`dev.meta.ai`, signed out, read-only)


Order: DOM commit `38d7dc19` (2026-12-27 00:44 IST). Checked: 2026-12-27, 00:45–00:48 IST (UTC+2).
Method: strictly read-only, public pages, signed out. No sign-up, no login, no API call, nothing changed.
Fetcher: plain `curl -sSL` (follows redirects), one page at a time, `sleep 2` before each request. No HTTP 429 and no bot-check/challenge page on any request. No other fetcher was used on dev.meta.ai.

DOM brief: "Look first, change nothing: `dev.meta.ai` pages on authentication, pricing, and supported countries. 1. Is a developer from Israel accepted today? 2. Does a new account get credit, and is a card needed before the first call? Quote the exact sentence(s), page address(es), and date(s)."

### Top-line answers (evidence only)

#### Q1. Is a developer from Israel accepted today?
**Not stated by name. Israel is not on the published restricted list, and no page publishes a list of accepted countries.**
- The Geographic Use Policy (https://dev.meta.ai/legal/geographic-use-policy, "Last updated: December 17, 2026") lists 21 "Restricted Territories" (section 3) and model-specific blocks (section 2.2). **Israel does not appear anywhere on that page** (0 matches for "Israel" in the page HTML). Israel is also not mentioned in the Terms of Service or the supported-countries help page.
- The same policy says access depends on where Meta has enabled it: "You may access the Services only in jurisdictions where Meta has enabled access." and "The Services are not available in all jurisdictions."
- The help page for countries (https://dev.meta.ai/help/accounts-and-login/supported-countries) gives no country list: "Meta Model API is available in most countries and territories where Meta AI is available and billing is supported." It names the Geographic Use Policy as "the authoritative source".
- So the pages show Israel is **not listed as restricted**, but they do **not** say in so many words that Israel is enabled. Whether billing works from Israel is not stated on any page read.

#### Q2. Does a new account get credit, and is a card needed before the first call?
**Credit: not shown.** No page read says a new account gets free or starter credit. The word "credit" appears 0 times on the pricing, authentication, quickstart, overview, sign-up, billing-setup, billing and help-index pages. The Terms of Service only say Meta "may" give promotional credits (section 13.3), with no amount and no statement that new accounts get them.
**Card / payment method: the sign-up help page lists adding a payment method as a step "To start making requests".**
- https://dev.meta.ai/help/accounts-and-login/sign-up: "To start making requests, set up two more things:" then "Add a payment method." and "Create an API key."
- https://dev.meta.ai/help/billing/set-up-billing: "To set up billing for Model API, an admin needs to add a payment method and enter your business information." and "Enter your card details and click  Save ."
- https://dev.meta.ai/docs/muse-code/auth.md, "How to add payment": "A team admin needs to complete two steps:" "**Add a payment method.**" then "**Create an API key.**"
- Counterpoint on the pricing page: pay-as-you-go is described "with no minimums or upfront commitment." That is about minimum spend, not about whether a card must be on file.
- No page says outright "a card is required before the first API call". The closest evidence is the sign-up page's "To start making requests" list, which includes "Add a payment method."

### Pages checked

| # | URL | HTTP | How opened | Checked (IST) | Stated date |
|---|-----|------|-----------|---------------|-------------|
| 1 | https://dev.meta.ai/llms.txt | 200 | plain curl, text/plain | 2026-12-27 00:45:50 | date not shown |
| 2 | https://dev.meta.ai/docs/authentication.md | 200 | plain curl, text/markdown | 2026-12-27 00:45:57 | date not shown |
| 3 | https://dev.meta.ai/docs/pricing-rate-limits.md | 200 | plain curl, text/markdown | 2026-12-27 00:46:01 | date not shown |
| 4 | https://dev.meta.ai/legal/geographic-use-policy | 200 | plain curl, text/html | 2026-12-27 00:46:08 | Last updated: December 17, 2026 |
| 5 | https://dev.meta.ai/help | 200 | plain curl, text/html | 2026-12-27 00:46:15 | date not shown |
| 6 | https://dev.meta.ai/help/accounts-and-login/supported-countries | 200 | plain curl, text/html | 2026-12-27 00:46:23 | date not shown |
| 7 | https://dev.meta.ai/help/billing/set-up-billing | 200 | plain curl, text/html | 2026-12-27 00:46:31 | date not shown |
| 8 | https://dev.meta.ai/help/accounts-and-login/sign-up | 200 | plain curl, text/html | 2026-12-27 00:46:35 | date not shown |
| 9 | https://dev.meta.ai/help/api-keys/create-api-key | 200 | plain curl, text/html | 2026-12-27 00:46:40 | date not shown |
| 10 | https://dev.meta.ai/docs/quickstart.md | 200 | plain curl, text/markdown | 2026-12-27 00:46:45 | date not shown |
| 11 | https://dev.meta.ai/docs/overview.md | 200 | plain curl, text/markdown | 2026-12-27 00:46:50 | date not shown |
| 12 | https://dev.meta.ai/help/billing/api-bill | 200 | plain curl, text/html | 2026-12-27 00:46:55 | date not shown |
| 13 | https://dev.meta.ai/docs/muse-code/auth.md | 200 | plain curl, text/markdown | 2026-12-27 00:47:03 | date not shown |
| 14 | https://dev.meta.ai/docs/muse-code/subscriptions.md | 200 | plain curl, text/markdown | 2026-12-27 00:47:08 | date not shown |
| 15 | https://dev.meta.ai/help/accounts-and-login/travel-access | 200 | plain curl, text/html | 2026-12-27 00:47:12 | date not shown |
| 16 | https://dev.meta.ai/help/billing/refunds | 200 | plain curl, text/html | 2026-12-27 00:47:19 | date not shown |
| 17 | https://dev.meta.ai/legal/terms-of-service | 200 | plain curl, text/html | 2026-12-27 00:47:24 | Last updated: December 2, 2026 |
| 18 | https://dev.meta.ai/help/accounts-and-login/age-requirement | 200 | plain curl, text/html | 2026-12-27 00:47:37 | date not shown |
| 19 | https://dev.meta.ai/help/billing/spend-limit-alert | 200 | plain curl, text/html | 2026-12-27 00:47:41 | date not shown |

No redirects: every final URL equals the requested URL. Closed pages: none. The `.md` URLs are the markdown versions of the docs pages listed in llms.txt (for example https://dev.meta.ai/docs/authentication is the same page).

### A. Supported countries

#### A1. https://dev.meta.ai/legal/geographic-use-policy
Checked 2026-12-27 00:46:08 IST. Plain curl, HTTP 200. Stated date: "Last updated: December 17, 2026".

> This Meta Model API Model Designation and Geographic Use Policy ( “Policy” ) describes where you may use the Services and where you may deploy your Integrated Products.

> 2.1  General Availability . The Services are not available in all jurisdictions. Meta controls where the Services are available through technical and other means, and may enable or restrict access in any jurisdiction at any time in its sole discretion.

> You may access the Services only in jurisdictions where Meta has enabled access. You may not use technical measures to circumvent, bypass, or otherwise evade geographic access controls.

> Meta may publish informational resources indicating current availability. Any such resource is provided for convenience only, is not part of this Policy or the Terms, does not guarantee continued access in any jurisdiction, and may not reflect real-time availability.

> 2.2  Model-Specific Availability . Certain Meta Models are not available in all jurisdictions where the Services are otherwise available. [...]
> Muse Wonder: South Korea
> Muse Wonder Full: South Korea
> Muse Video 2: Illinois, Texas

> 3. Restricted Territories
> You may not access the Services from, and you may not make Integrated Products available to or knowingly permit access by End Users located in, any of the following territories ( "Restricted Territories" ):
> Afghanistan; Belarus; Cambodia; People's Republic of China (including Hong Kong SAR and Macau SAR); Cuba; Eritrea; Ethiopia; Haiti; Iran; Iraq; Libya; Myanmar; Nicaragua; North Korea; Pakistan; Russia; Somalia; Syria; The Crimea, Donetsk, and Luhansk regions of Ukraine; Venezuela; Western Sahara

(The list is shown one per line on the page; joined here with semicolons.)

> You are solely responsible for determining whether the Services may lawfully be accessed or Integrated Products may lawfully be made available in any jurisdiction not listed in Section 2.

Israel: not listed (0 matches for "Israel").

#### A2. https://dev.meta.ai/help/accounts-and-login/supported-countries
Title: "What countries and territories is Model API available in?" Checked 2026-12-27 00:46:23 IST. Plain curl, HTTP 200. Date not shown.

> Meta Model API is available in most countries and territories where Meta AI is available and billing is supported.
> The Meta Model API Geographic Use Policy is the authoritative source for it.

The page shows no country list. Israel is not mentioned.

#### A3. https://dev.meta.ai/help/accounts-and-login/travel-access
Checked 2026-12-27 00:47:12 IST. Plain curl, HTTP 200. Date not shown.

> If you are traveling to a region that is not currently supported, you will not be able to log in to your account.
> Here's a list of supported countries and regions.

The "list of supported countries and regions" link goes to /help/accounts-and-login/supported-countries (A2), which has no list.

#### A4. https://dev.meta.ai/help/accounts-and-login/sign-up (eligibility)
Checked 2026-12-27 00:46:35 IST. Plain curl, HTTP 200. Date not shown.

> Before you start, make sure you're eligible:
> You're  18 or older .
> You're in a   supported country or territory  . Sign-up is for team owners in supported regions.

#### A5. https://dev.meta.ai/help/accounts-and-login/age-requirement
Checked 2026-12-27 00:47:37 IST. Plain curl, HTTP 200. Date not shown.

> You have to be at least 18 years of age to sign-up and access Model API platform.

#### A6. https://dev.meta.ai/legal/terms-of-service
Checked 2026-12-27 00:47:24 IST. Plain curl, HTTP 200. Stated date: "Last updated: December 2, 2026".

> (v) access, use, or make the Services, Outputs, Actions, or Integrated Products available in any country or geographic area not permitted by the   Meta Model API Model Designation and Geographic Use Policy  ;

### B. Authentication

#### B1. https://dev.meta.ai/docs/authentication.md
Checked 2026-12-27 00:45:57 IST. Plain curl, HTTP 200. Date not shown.

> Every request to Meta Model API needs an API key. Add your key and start building.

> Create and manage keys in the Model API dashboard:
> 1. Log in and open the **API keys** tab.
> 2. Click **Create API key**, give it a descriptive name, and click **Create**.
> 3. Copy the key right away. You only see it once.

> API keys start with `LLM_`, followed by a numeric ID and the secret, separated by underscores:

> Pass the key as a Bearer token in the `Authorization` header:

> Keys on the same team share rate limits.

No mention of credit, card, payment or country on this page.

#### B2. https://dev.meta.ai/help/api-keys/create-api-key
Checked 2026-12-27 00:46:40 IST. Plain curl, HTTP 200. Date not shown.

> An API key authenticates your requests to Meta Model API. Keys are scoped to your team, so anyone on the team can use a team key.
> Go to the   API keys   page. You must be signed in to an account with access to Model API.

#### B3. https://dev.meta.ai/help/accounts-and-login/sign-up
Checked 2026-12-27 00:46:35 IST. Plain curl, HTTP 200. Date not shown.

> You sign up for Meta Model API on the   Model API website  . Signing up creates your account and a team for it.

> To sign up, go to the   Model API website   and select  Start building . On the  How will you use the Model API?  screen, keep  Individual  selected and choose how you want to create your account:
> Use mobile number or email address  — sign up with your email or mobile number. If you use email, we'll send a confirmation to that address; follow it to finish creating your account.
> Continue with Facebook ,  Continue with Google , or  Continue with GitHub  — create your account with an existing Facebook, Google, or GitHub account.

> To start making requests, set up two more things:
> Add a payment method.  See   How can I set up billing?  .
> Create an API key.  See   How do I create an API key?  .
> From there, try the   Playground   or follow the   Quickstart   to make your first API call.

#### B4. https://dev.meta.ai/docs/muse-code/auth.md ("Authentication and billing")
Checked 2026-12-27 00:47:03 IST. Plain curl, HTTP 200. Date not shown.

> Muse Code needs a Meta credential before it can call the model. On first run it prompts you to choose how to authenticate: a browser sign-in or an API key.

> Meta Managed Account (MMA) users, who sign up through **Business & Enterprise** on the Model API sign-in screen, must authenticate with an API key: MMA accounts can't use the browser sign-in flow.

### C. Pricing, credits, billing

#### C1. https://dev.meta.ai/docs/pricing-rate-limits.md
Checked 2026-12-27 00:46:01 IST. Plain curl, HTTP 200. Date not shown.

> Use our models with pay-as-you-go billing on Meta Model API and in Muse Code, or in Muse Code with a monthly subscription. This page covers pay-as-you-go: Model API bills the reasoning models (Muse Wonder, Muse Spark, and Muse Ember) per token, image generation per image, video generation per second of video, Muse Voice Transcribe by the hour of audio processed, Muse Realtime Voice by the minute of session time, and Segment Anything Model (SAM) per image or video frame segmented, with no minimums or upfront commitment.

> In Standard mode, you pay standard prices and your content is not used to train Meta models. Every model on this page is available in Standard mode, and on Model API it's the only mode.

> The Contributor-mode variants of Muse Spark, `muse-spark-1.3-contributor` and `muse-spark-1.2-contributor`, were removed from Model API and Muse Code pay-as-you-go on December 16, 2026, and requests to them fail.

Standard-mode prices (per 1M tokens):

| Model | Cached input | Input | Output |
|---|---|---|---|
| Muse Wonder `muse-wonder-1.0` | $0.20 | $4.00 | $20.00 |
| Muse Spark `muse-spark-1.3`, `1.2`, `1.1` | $0.15 | $1.25 | $4.25 |
| Muse Ember 1.1 `muse-ember-1.1` | $0.002 | $0.07 | $0.35 |
| Muse Ember 1.0, up to 200K input tokens | $0.004 | $0.10 | $0.50 |
| Muse Ember 1.0, over 200K input tokens | $0.012 | $0.30 | $1.50 |

Other prices on the page: web search grounding "$2.50 per 1,000 search queries"; `muse-image-2.0` / `muse-image-1.0` "$0.01 per image"; video "$0.08 per second" (generated and input); Muse Voice Transcribe "$0.18 per hour"; Muse Realtime Voice "$0.02 per minute"; SAM image segmentation "$2.50 per 1,000 images"; video segmentation "$0.20 per 1,000 frames".

No mention of free credit, starter credit, trial or card on this page ("credit": 0 matches).

#### C2. https://dev.meta.ai/help/billing/set-up-billing
Checked 2026-12-27 00:46:31 IST. Plain curl, HTTP 200. Date not shown.

> To set up billing for Model API, an admin needs to add a payment method and enter your business information. Your business information is the legal business name and address you use on your tax documents. If you’re not a registered business, enter your legal name and mailing address.
> To set up billing:
> Go to   Billing   from your account.
> Click  Add payment method .
> Enter your card details and click  Save .
> Enter your business information, i.e. name and address, and click  Save .

#### C3. https://dev.meta.ai/docs/muse-code/auth.md, "How to add payment"
Checked 2026-12-27 00:47:03 IST. Plain curl, HTTP 200. Date not shown.

> A team admin needs to complete two steps:
> 1. **Add a payment method.** Go to Billing and add a payment method. See How to set up billing for detailed instructions.
> 2. **Create an API key.** See Authentication for instructions.
> Only team admins can manage payment methods and business information.

#### C4. https://dev.meta.ai/help/billing/api-bill
Checked 2026-12-27 00:46:55 IST. Plain curl, HTTP 200. Date not shown.

> Meta Model API charges are based on  token usage  — the amount of text processed by the model in your API requests.

> Charges accrue as you use the API. Your payment method is charged in one of two situations:
> Payment threshold reached.  Whenever your current balance reaches your payment threshold amount, your payment method is charged for that amount.
> Monthly bill date.  Any remaining balance is automatically charged on the 1st of each month.

#### C5. https://dev.meta.ai/legal/terms-of-service, section 13
Checked 2026-12-27 00:47:24 IST. Plain curl, HTTP 200. Stated date: "Last updated: December 2, 2026".

> 13.3  Promotional Credits . Meta may provide you with promotional credits in your Accounts that can only be used with the Services. Such credits (i) are not legal tender or currency; (ii) are not redeemable, refundable, or exchangeable for any sum of money or monetary value; and (iii) have no equivalent value in fiat currency. Unused promotional credits may expire within a set period of time as stated in your Account or otherwise indicated in the Supplemental Managed Account Terms, and cannot be reinstated.

> (ii)  Pre-Payment . Meta may allow you to pay for Services in advance. Such Services are available to you immediately upon payment. Pre-payment is non-refundable except where required by law.

#### C6. https://dev.meta.ai/help/billing/refunds
Checked 2026-12-27 00:47:19 IST. Plain curl, HTTP 200. Date not shown.

> Refunds are not available. However, please   contact support   for more information.

#### C7. https://dev.meta.ai/help/billing/spend-limit-alert
Checked 2026-12-27 00:47:41 IST. Plain curl, HTTP 200. Date not shown.

> Meta Model API doesn't currently offer a spending limit that places a hard cap on usage. You can, however, set a monthly spend limit alert to receive an email when your usage costs reach an amount you choose.

#### C8. https://dev.meta.ai/docs/muse-code/subscriptions.md
Checked 2026-12-27 00:47:08 IST. Plain curl, HTTP 200. Date not shown.

> With a Muse Code subscription, you pay a flat monthly rate for usage of Muse Code, instead of paying per token. Subscription benefits and availability may vary by region.

No free trial or credit mentioned.

### Notes
- Quote spacing: on the HTML help pages, link text is separated by extra spaces in the extracted text (e.g. "The   Meta Model API Geographic Use Policy"); wording is unchanged.
- Raw scratch copies are in /workspace/wo11-scratch (outside the research folder), to be deleted after Risk & Review Checker finishes.

---

## Checker verification (Risk & Review, 2026-12-27 00:49:29–00:49:50 IST)
- **8 of 8 key `dev.meta.ai` URLs `"confirmed"`** (signed-out, read-only plain `curl -sS -L`, one page at a time with 2.5s pause between pages: **0 HTTP 429s, 0 bot-check or challenge pages, $0**).
- Confirmed verbatim: Geographic Use Policy (`Dec 17, 2026`, 21 Restricted Territories, 0 matches for Israel), Supported Countries (`date not shown`, 0 matches for Israel), Sign-up (`Add a payment method` + `Create an API key`), Set up billing (`Enter your card details and click Save` + business info), Authentication (`API keys start with LLM_`, `You only see it once`), Pricing (`Muse Wonder 1.0`, `Muse Spark 1.3`, `Muse Ember 1.1`, 0 matches for `credit`), Terms of Service (`Dec 2, 2026`, §13.3 Promotional Credits), and Muse Code Auth (`Add a payment method` + `Create an API key`).
- Raw scratch folder (`/workspace/wo11-scratch`) deleted from the box at `2026-12-27 00:50 IST` and never committed to the repo.

---

## Work Order 11 Leftover — Meta Model API Terms of Service Quotes (Outputs, Search Source Links, and Model Comparisons)

- **Source:** `https://dev.meta.ai/legal/terms-of-service`
- **Stated date:** `"Last updated: December 2, 2026"`
- **Opened:** `2026-12-27 00:58 IST` (signed-out, read-only plain `curl -sS -L`, HTTP 200, 0 bot checks, $0).
- **Pause confirmed:** Work Order 11 remains paused at Step 1 (no sign-up, no key, no VM change; will not ask Dvir again about card, terms, or monthly amount).

### 1. Showing the model's Outputs and search source links to our customers inside a report we sell

- **Commercial use & incorporating Outputs into Integrated Products (Section 1 — Services):**
  > "The Services are intended for your commercial use, except where Meta expressly makes the Services available for personal or consumer use, including through a consumer subscription."
  > "You may incorporate Outputs, but not the Downloadable Materials themselves, within Integrated Products in accordance with the terms and restrictions of these Terms."
  > "where applicable law requires labeling, disclosure, provenance marking, or classification of AI-generated or AI-assisted content or systems, you are responsible for meeting those requirements with respect to your Actions, Outputs and Integrated Products, including any Outputs provided to End Users through such Integrated Products."

- **Ownership of Outputs & third-party materials inside Outputs (Section 4.1 — Content Rights):**
  > "To the extent permitted by applicable law, and as between the parties, you own all rights, title, and interests in and to your Inputs and Outputs, each as defined below (collectively, “Content”), and Meta does not claim any ownership of your Content."
  > "You are responsible for your use of any responses generated from the Services (“Outputs”) and any actions caused by the Outputs or otherwise taken on your behalf as a result of your use of the Services (“Actions”). ... Outputs may include materials subject to third-party licenses, including open source licenses."

- **Restriction on standalone resale / proxy (Section 10.1(i) — Restrictions):**
  > "(i) access or use the Services on behalf of any third party, or grant access to the Services (including any related Meta Model API key) to any third party other than allowing End Users to interface with the Meta Materials through use of your Integrated Products. For the avoidance of doubt, you may not resell, or otherwise provide access to the Services (including the Meta Models or any Meta Model API key) to any third party on a standalone basis, or through any model aggregator, API gateway, proxy, or similar offering, in each case except as expressly authorized by Meta in writing;"

- **Search source links / citations / grounding:**
  - **Silent in this Terms of Service page** (`"search"`: 0 matches, `"grounding"`: 0 matches, `"source link"`: 0 matches in the full Terms of Service text).
  - Closest general clauses: Section 4.1 (*"Outputs may include materials subject to third-party licenses"*) and Section 4.3 (*"Your use of any Third-Party Features is at your own risk and subject to any terms, conditions, or policies (including privacy policies) applicable to such Third-Party Features."*).

### 2. Comparing / benchmarking the model with other models

- **Evaluation & benchmarking carve-out (Section 10.1(ix) — Restrictions):**
  > "(ix) use or facilitate the use of the Services (including by taking Actions), or the Outputs of the Services, to train, fine-tune, distill, or otherwise improve or create any artificial intelligence or machine learning model or other product or service that competes with Meta’s models or services, or systematically collect Outputs or other data to build training datasets for use in developing competing models or services, without Meta's prior written authorization. For the avoidance of doubt, using Services or Outputs solely for evaluation, benchmarking, or quality assessment of your own systems does not constitute a prohibited use under this Section;"

- **Publicly disseminating performance benchmarks or evaluations (Section 10.1(xi) — Restrictions):**
  > "(xi) publicly disseminate performance benchmarks or evaluations of the Services for the purpose of promoting or marketing a competing product or service, without Meta's prior written authorization;"

- **Related anti-probing clause (Section 10.1(x) — Restrictions):**
  > "(x) reverse engineer, decompile, disassemble, or otherwise attempt or assist others to derive the underlying models, harnesses, algorithms, weights, systems, or source code of the Services, including through systematic querying, model extraction techniques, reverse engineering, probing of inputs and outputs, or any other method designed to reconstruct or approximate the proprietary components of the Services;"
