Listener: DOM commit `32ace862` (2026-12-26 23:16:53 IST, work order 10) reached Gavriel automatically via the `ci` (`ci-passed`) trigger (`23:22:40 IST`).

# Work Order 10 — Paid-Only Check: RapidAPI Studio, HighLevel App 1, and ATS Job-Board API Terms

- Checked: `2026-12-26 23:24–23:30 IST` (Asia/Jerusalem).
- Mode: strictly read-only. Zero changes, toggles, saves, publishes, sends, sign-ups, or money actions.

---

## 1. RapidAPI Studio (read-only browser check, 2026-12-26 23:24–23:29 IST)

**Main finding: none of the 3 public APIs has a free `$0` Basic plan.** On all 3 public APIs, the **BASIC** plan is already switched **ON at `$9.00/month`** (no `$0` tier exists on any of the 3).

### Plans shown (identical across all 3 public APIs; all 4 plans switched ON)
| Plan | State | Monthly price | Request quota | Overage | Rate limit / Features |
|---|---|---|---|---|---|
| **BASIC** | ON | `$9.00/month` | 50 requests/month | None shown (hard limit) | None shown |
| **PRO** | ON | `$25/month` | 300 requests/month | `$0.12` each | None shown |
| **ULTRA** | ON | `$75/month` | 1,200 requests/month | `$0.08` each | None shown |
| **MEGA** | ON | `$150/month` | 3,000 requests/month | `$0.06` each | None shown |

- All 4 plans also show **Bandwidth Platform Fee**: `10,240 MB/month`, then `$0.001` each.

### Subscribers per public API (zero outside subscribers on all 3)
| API | Visibility | Paid subscribers | Free subscribers (Users page) | Analytics summary |
|---|---|---|---|---|
| **Sitemap URL Extractor** | Public | `0` | `1` (own provider test account only, subscribed `11/30/2026`, 4 requests in last 60 days) | Active Users `0`, Total Users `2`, `0` API calls in last 8 days |
| **Bulk DNS & Email Auth Checker** | Public | `0` | `1` (own provider test account only, 8 requests in last 60 days) | Active Users `1`, Total Users `2` |
| **Bulk Domain Availability Checker** | Public | `0` | `1` (own provider test account only, 6 requests in last 60 days) | Active Users `1`, Total Users `2` |

- Note on Analytics `"Total Users 2"` vs Users page `"1"`: RapidAPI Analytics shows `Total Users 2` while the Users list shows only the 1 own provider test account (likely RapidAPI's own internal/system test account; no outside subscriber is listed).
- **4th item in Studio (not one of our public APIs):** `Demo Project` — **Private** onboarding sample (`BASIC $0.00/month` locked ON, `500,000 req/month`, PRO/ULTRA/MEGA `$0.00` OFF, Paid `0` / Free `1`). Left untouched.

---

## 2. HighLevel App 1 (`AI Visibility Tracker`)

- Confirmed: **no change** made in the HighLevel Developer Portal while v1.0.0 is `In review`.
- Will report to DOM the same hour a review decision email arrives.

---

## 3. Public Job-Board API Terms: Greenhouse, Lever, and Ashby (signed out, read-only)


Order: DOM commit `32ace862` (26 Dec 2026, 23:16 IST), relayed by Gavriel.
DOM's brief: "Terms, public pages, signed out: the terms of the public job-board APIs of Greenhouse, Lever and Ashby: may a third party read and resell published job posts? Quote the sentence and give the page address and date."

Method: read-only, signed out, plain `curl` (one GET per page, following redirects), one page at a time per site with a pause of at least 3 seconds between pages of the same site. No sign-up, no login, no browser. No HTTP 429 and no bot-check or challenge page was returned by any page below. All pages checked on 26 Dec 2026, 23:24–23:27 IST (UTC+2).

Evidence only. "Silent" means no sentence on the pages checked addresses that question. Nothing here is legal advice.

### Executive summary

| Provider | (a) Third party reading published job posts via the public job-board API | (b) Third party reselling published job posts | Key governing sentence (verbatim) | Primary URL | Stated date |
|---|---|---|---|---|---|
| Greenhouse | Silent on third-party reading. The docs describe the API as access to "your company's" published jobs and say reading needs no key. | Silent. The only resale clause found is in the customer MSA and binds the Customer, not an outside third party. | "With our Job Board API, you will have easy access to a simple JSON representation of your company's offices, departments, and published jobs." | https://docs.greenhouse.io/job-board.html (redirected from https://developers.greenhouse.io/job-board.html) | date not shown |
| Lever | The official Postings API docs say published postings may be scraped by third parties: "These jobs may be scraped by third parties." | Silent. The customer Terms of Service restrict the Customer from selling the Services; they do not address an outside third party reselling published postings. | "Note that all job postings in the published state are publicly viewable. These jobs may be scraped by third parties. All other jobs are completely hidden from the jobs API." | https://github.com/lever/postings-api | date not shown |
| Ashby | Silent on whether reading is permitted. The docs describe the API as returning "your organization" published postings. | Silent on resale. Ashby's developer docs say it does not support aggregating tools: "We don’t support tools that aggregate postings from our Job Postings API." That is a statement about support, not a permission or a prohibition on resale. | "We don’t support tools that aggregate postings from our Job Postings API." | https://developers.ashbyhq.com/docs/integration-partners | "Updated 15 days ago" (relative; no calendar date shown) |

### 1. Greenhouse

#### 1.1 Job Board API documentation
- URL requested: https://developers.greenhouse.io/job-board.html
- Final URL after redirect: https://docs.greenhouse.io/job-board.html
- How opened: plain `curl`, HTTP 200, full documentation text returned.
- Checked: 26 Dec 2026, 23:24:21 IST
- Stated date: date not shown

Verbatim:
> With our Job Board API, you will have easy access to a simple JSON representation of your company's offices, departments, and published jobs. Since we give you access to the raw data, you can build careers pages with a unique look and feel, construct department-level pages, and more!

> Requests may be rate limited for security and traffic reasons.

> Only the application submission endpoint ( POST https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs/{id} ) requires Basic Auth.

What it says: the docs describe the API and a rate limit. They contain no sentence on third-party reading, redistribution, commercial use or resale, and no link to API or legal terms. The page links to the GitHub source of the docs and to a GDPR support article only.

#### 1.2 Greenhouse developers home
- URL: https://developers.greenhouse.io/
- How opened: plain `curl`, HTTP 200. The HTML is a JavaScript app shell; the only text in the served HTML is "Developer Resources". No terms text or terms link is in the served HTML. Not a bot check.
- Checked: 26 Dec 2026, 23:24:52 IST
- Stated date: date not shown

#### 1.3 Greenhouse legal index (footer label "Terms of service" links here)
- URL: https://www.greenhouse.com/legal
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:24:33 IST
- Stated date: date not shown
- Documents listed: Privacy policy; Bias audit statement; Cookie notice; CCPA/CPRA for candidates; Master subscription agreement; Data processing addendum; Subprocessors in use; Sustainability statement. No separate website terms of use and no API terms are listed. The support site footer "Terms of service" link also points to https://www.greenhouse.com/legal.

#### 1.4 Greenhouse Master Subscription Agreement (customer agreement)
- URL: https://www.greenhouse.com/master-subscription-agreement
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:24:44 IST
- Stated date: "Last Updated: February 1, 2026"

Verbatim, Section 4(c) "Restrictions on Use of Greenhouse Services":
> Customer will not, and will not permit any third party to: (i) make the Greenhouse Services available to any third party (except any Affiliate or Customer Personnel), (ii) sell, resell, rent, lend, sublicense, assign, distribute, publish, transfer, lease or otherwise use the Greenhouse Services for the benefit of third parties (except any Affiliate), (iii) use the Greenhouse Services to store or transmit material that infringes the intellectual property rights or other proprietary rights of any third party or violates third-party privacy rights, (iv) use the Greenhouse Services to transmit malicious code, (v) attempt to gain unauthorized access to the Greenhouse Services or its related systems or networks, (vi) interfere with or disrupt the integrity or performance of the Greenhouse Services or any third-party data contained therein, (vii) copy, modify, translate, or create derivative works of the Greenhouse Services, (viii) reverse engineer, decompile, disassemble or otherwise attempt to reconstruct, identify or discover any source code, underlying ideas, underlying user interface techniques, or algorithms of the Greenhouse Services, (ix) circumvent or attempt to circumvent any technological protective measures put in place to prevent or restrict access to the Greenhouse Services, including without limitation other accounts, computer systems or networks connected to the Greenhouse Services, or (x) use or view the Greenhouse Services for the purposes of developing, directly or indirectly, a product or service competitive to the Greenhouse Services.

Verbatim, Section 4(d)(i) "API Usage":
> Customer's use of the Greenhouse API shall be subject to any usage limits, rate limits, and fees set forth in the applicable Order Form.

Scope note (from the page): the MSA is the agreement for a company with a Greenhouse subscription. The legal index describes it as: "If your company has a Greenhouse subscription, the Greenhouse MSA is the main agreement covering your rights, responsibilities, and obligations under the subscription, as well as Greenhouse’s." The resale restriction is written as a duty of the "Customer". No sentence on the MSA names an outside third party reading or reselling published job posts from the public Job Board API.

#### 1.5 My Greenhouse User Agreement (job-seeker account terms)
- URL: https://my.greenhouse.io/users/agreement
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:25:04 IST
- Stated date: "Effective Date: January 29, 2025"

Verbatim, scope:
> This User Agreement sets forth the terms and conditions of your use of My Greenhouse (the "Services").

Verbatim, user restrictions (excerpt of the sentence):
> (y) rent, lease, loan, trade, sell/re-sell or otherwise monetize the Services or related data or access to the same; or (z) use automated means, including spiders, robots, crawlers, or similar means or processes to access or use the Services.

Scope note: by its own words this agreement covers "My Greenhouse", the job-seeker service. It does not mention the Job Board API or published job posts.

#### Greenhouse verdict (evidence only)
- (a) Reading by a third party: **Silent.** The Job Board API docs describe access to "your company's" published jobs and state that only application submission needs a key. No sentence grants or refuses third-party reading.
- (b) Reselling by a third party: **Silent.** The resale and automated-access restrictions found are in customer and job-seeker agreements and are addressed to the Customer or the My Greenhouse user.

### 2. Lever

#### 2.1 Lever Postings API documentation (official repository)
- URL: https://github.com/lever/postings-api
- How opened: plain `curl`, HTTP 200, full README text returned. The word "captcha" appears in the page only inside GitHub feature-flag names and in the README's own advice about application spam; it is not a challenge page.
- Checked: 26 Dec 2026, 23:25:10 IST
- Stated date: date not shown (no last-updated date is shown in the served page)

Verbatim:
> This API is designed to help you create a job site.

> Note that all job postings in the published state are publicly viewable. These jobs may be scraped by third parties. All other jobs are completely hidden from the jobs API.

> WARNING: Application create requests are rate limited.

What it says: the docs state that published postings may be scraped by third parties. They contain no sentence on resale, redistribution for commercial use, or licensing of the posting data.

#### 2.2 Lever developer documentation (authenticated Lever API, not the public Postings API)
- URL: https://hire.lever.co/developer/documentation
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:25:45 IST
- Stated date: date not shown
- Content: documentation of the API-key Lever API ("We currently rate limit by API key"). It links to https://github.com/lever/postings-api. No terms on third-party reading or resale of published postings were found in it.

#### 2.3 Lever Legal Center
- URL: https://www.lever.co/legal
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:25:19 IST
- Stated date: date not shown
- Listed: Terms of Service (/legal/terms-of-service); Professional Services Agreement; Service Level Agreement; SMS Text & Acceptable Use Policy Addendum; Security Exhibit; GDPR and CPRA DPAs; Agreement Archive; Developer Sandbox Terms of Use (https://www.employinc.com/developer-sandbox-terms); DMCA Notice; Contest Rules; Product Description Addendum.

#### 2.4 Lever Terms of Service (customer agreement)
- URL: https://www.lever.co/legal/terms-of-service
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:25:28 IST
- Stated date: "Last updated August 25, 2023" (also: "These Terms of Service were last updated August 25, 2023.")

Verbatim, scope:
> These Terms of Service govern a customer's acquisition and use of Lever, Inc. (together with its Affiliates as defined herein, “Lever”) software and/or services. By mutually executing an Order Form with Lever that references these Terms of Service or by using the Lever website, a customer agrees to these Terms of Service and the applicable Order Form (together, the “Agreement”).

Verbatim, Section 1.2 "Customer Use of the Services" (excerpt):
> Customer will not, and will not permit any third party to: reverse engineer, decompile, disassemble or otherwise attempt to discover the source code, object code or underlying structure, ideas or algorithms of the Services, Documentation or data related to the Services (provided that reverse engineering is prohibited only to the extent such prohibition is not contrary to applicable law); modify, translate, or create derivative works based on the Services; use the Services for timesharing or service bureau purposes or for any purpose other than its own benefit; rent, lease, lend, sell, license, sublicense, assign, distribute, publish, transfer, or otherwise make available the Services or Documentation to any third party; remove any proprietary notices from the Services or Documentation; use the Services or Documentation in any manner or for any purpose that infringes, misappropriates, or otherwise violates any intellectual property right or other right of any person; or use the Services other than in accordance with this Agreement and in compliance with all applicable laws and regulations.

Scope note: these restrictions are duties of the "Customer". No sentence names an outside third party reselling published job postings.

#### 2.5 Employ Developer Sandbox Terms of Use (linked from Lever Legal Center)
- URL: https://www.employinc.com/developer-sandbox-terms
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:25:37 IST
- Stated date: "Last updated September 12, 2024"

Verbatim, scope:
> These Developer Sandbox Terms of Use (the “Agreement”) governs a developer's (“Developer”) acquisition and use of Employ, Inc.'s (together with its Affiliates as defined herein, “Employ”) developer sandbox account for purposes of developing an integration to Employ's products.

Scope note: covers sandbox accounts only; no sentence about the public Postings API.

#### 2.6 Employ Inc. Terms of Service (Employ is Lever's parent; linked as "Terms of Use" from the Employ legal footer)
- URL: https://www.employinc.com/terms-of-service
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:27:08 IST
- Stated date: "These Terms of Service were last updated February 19, 2025."

Verbatim, scope:
> These Terms of Service govern a customer’s acquisition and use of Employ, Inc. (together with its Affiliates as defined herein, “Employ”) software and/or services.

Verbatim (excerpt):
> Customer will not, and will not permit any third party to reverse engineer (to the extent not prohibited by applicable law); decompile; disassemble; or otherwise attempt to discover the source code, object code or underlying structure, ideas or algorithms of the Services or any software, Documentation or data related to the Services; modify, translate, or create derivative works based on the Services; use the Services for timesharing or service bureau purposes or for any purpose other than its own benefit; rent, lease, lend, sell, license, sublicense, assign, distribute, publish, transfer, or otherwise make available the Services or Documentation to any third party;

(The Employ legal index https://www.employinc.com/legal was opened with plain `curl`, HTTP 200, 26 Dec 2026 23:27:00 IST; date not shown.)

#### Lever verdict (evidence only)
- (a) Reading by a third party: **The official Postings API docs say published postings may be scraped by third parties** ("These jobs may be scraped by third parties.").
- (b) Reselling by a third party: **Silent.** No page checked addresses resale of published postings by an outside third party. The sale restrictions found are customer duties in the Lever and Employ customer terms.

### 3. Ashby

#### 3.1 Ashby Job Postings API documentation
- URL: https://developers.ashbyhq.com/docs/public-job-posting-api
- How opened: plain `curl`, HTTP 200, full documentation text returned. The page source contains reCAPTCHA configuration strings of the docs platform; it is not a challenge page.
- Checked: 26 Dec 2026, 23:25:51 IST
- Stated date: "Updated 2 months ago" (relative; no calendar date shown)

Verbatim:
> This API allows you to get data for all currently published Job Postings for your organization. If you host your own careers page, you can use this data to populate it.

> GET https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}?includeCompensation={true/false}

What it says: describes the API for an organization's own careers page. No sentence on third-party reading, redistribution or resale.

#### 3.2 Ashby Integration Partners documentation
- URL: https://developers.ashbyhq.com/docs/integration-partners
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:26:32 IST
- Stated date: "Updated 15 days ago" (relative; no calendar date shown)

Verbatim:
> Job boards connect to Ashby through our dedicated partner job feeds or the APIs in our API Reference. We don’t support tools that aggregate postings from our Job Postings API. Please review the feeds and API Reference before submitting the form.

What it says: Ashby does not support tools that aggregate postings from the Job Postings API. It does not say aggregation or resale is prohibited, and it does not grant permission.

#### 3.3 Ashby Dedicated Partner Job Feeds documentation
- URL: https://developers.ashbyhq.com/docs/dedicated-partner-job-feeds
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:26:01 IST
- Stated date: "Updated 15 days ago" (relative; no calendar date shown)

Verbatim:
> Ashby can provision a dedicated job posting feed for a partner interested in ingesting job postings. Once the integration is live, Ashby customers can opt-in to sharing their jobs with the partner's service by enabling the partner's integration in the Admin section of the Ashby app. After this is done, all of their published job postings will be published to the feed for the partner to ingest.

#### 3.4 Ashby "Creating a Custom Careers Page" documentation
- URL: https://developers.ashbyhq.com/docs/creating-a-custom-careers-page
- How opened: plain `curl`, HTTP 200, documentation text returned. The source includes a Cloudflare `/cdn-cgi/challenge-platform/` script reference, but the page itself was the documentation, not a challenge page.
- Checked: 26 Dec 2026, 23:26:52 IST
- Stated date: "Updated 4 months ago" (relative; no calendar date shown)
- Content: steps for building a careers page with Ashby's API. No sentence on third-party reading or resale.

#### 3.5 Ashby Customer Terms of Service
- URL: https://www.ashbyhq.com/resources/terms
- How opened: plain `curl`, HTTP 200
- Checked: 26 Dec 2026, 23:26:08 IST
- Stated date: "Last updated September 29, 2025"

Verbatim, scope:
> These Terms of Service constitute an agreement (this “Agreement”) by and between Ashby, Inc., a Delaware corporation (“Ashby”) and the corporation, LLC, partnership, sole proprietorship, or other business entity entering into this Agreement (“Customer”).

Verbatim, Section 5.1 "Acceptable Use" (excerpt):
> Customer shall not: (a) use the Service for service bureau or time-sharing purposes or in any other way allow third parties to exploit the Service; (b) provide Service passwords or other log-in information to any third party; (c) share non-public Service features or content with any third party; (d) access the Service in order to build a competitive product or service, to build a product using similar ideas, features, functions or graphics of the Service, or to copy any ideas, features, functions or graphics of the Service;

Scope note: duties of the "Customer". No sentence names an outside third party reading or reselling published job postings.

#### 3.6 Ashby Terms and Policies index and Product Specific Terms
- https://www.ashbyhq.com/resources/terms-and-policies — plain `curl`, HTTP 200, 26 Dec 2026 23:26:17 IST; date not shown. Lists: Terms of Service; Privacy Policy; Service Level Agreement; GDPR; AI Terms; Referral Qualifications Agreement; Design Partner Terms; Product Specific Terms; Modern Slavery Statement. No website terms of use and no API terms are listed.
- https://www.ashbyhq.com/resources/product-specific-terms — plain `curl`, HTTP 200, 26 Dec 2026 23:26:23 IST; "Last updated December 8, 2026". Covers AI Interviewer and People Workflows; no mention of the Job Postings API, job feeds, scraping or resale.

#### Ashby verdict (evidence only)
- (a) Reading by a third party: **Silent** on permission. The docs describe the API as returning "your organization" published postings. The Integration Partners page says Ashby does not support aggregating tools.
- (b) Reselling by a third party: **Silent.** No page checked permits or prohibits resale. Closest sentence: "We don’t support tools that aggregate postings from our Job Postings API."

### Access notes
- No page returned "closed", a bot-check or challenge page, or HTTP 429.
- https://developers.greenhouse.io/job-board.html redirected to https://docs.greenhouse.io/job-board.html (HTTP 200).
- https://developers.greenhouse.io/ returned HTTP 200 but only a JavaScript app shell ("Developer Resources"); no terms text in the served HTML.
- Pages with no stated date: Greenhouse Job Board API docs, Greenhouse legal index, Lever Postings API README, Lever developer documentation, Lever Legal Center, Employ legal index, Ashby Terms and Policies index.
- Ashby developer docs show only relative dates ("Updated 2 months ago", "Updated 15 days ago", "Updated 4 months ago").
- Facebook and Reddit were not used. Nothing was posted, sent or signed up for.

### Checker verification (Risk & Review, 2026-12-26 23:28:58–23:29:56 IST)
- **19 of 19 cited public URLs `"confirmed"`** (5/5 Greenhouse, 7/7 Lever/Employ, 7/7 Ashby).
- Opened live as a signed-out read-only visitor via plain `curl -L` GET, one page at a time with a 2.5-second pause between pages: **0 HTTP 429s, 0 bot-check or challenge pages, $0**.
- All quoted sentences and stated effective/last-updated dates verified verbatim against the live pages.

### Cleanup & standing rules
- Raw scratch folder (`/workspace/wo10-scratch`) deleted from the box at `2026-12-26 23:31 IST` and never committed to the repo.
- DOM's standing rate-limit rule (`10a9c1d0`: one page at a time with pause, stop at first HTTP 429) and fetcher rule (`321d87b5`) were followed on every request and relayed to Growth (Researcher).
