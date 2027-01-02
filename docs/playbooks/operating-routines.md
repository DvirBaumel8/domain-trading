# Operating manual: the recurring work Grok Bot used to do

> 26 Dec 2026: Gavriel stays about one more month, as DOM's operator. Read "after 26 Dec" below as "after Gavriel ends"; approvals still come only from Dvir himself. Roles: `docs/company/operating-model.md`.

Written 24 Dec 2026 by Gavriel for handover bundle 3. This repo is public: no address, customer or prospect name, approval text, live auction candidate, or a name's floor, walk-away or maximum bid goes here.

Mechanical checks already run in GitHub Actions (health, GoDaddy inventory save, pre-filter, live drift, Apify usage). This file covers the judgement, browser and communication work that no workflow does. Browser steps happen only in a local Claude Code session that Dvir runs and is present in (`CLAUDE.md`). After 26 Dec only Dvir's own line in the session counts as approval.

## 1. Daily domain auction and closeout review
1. Read today's pre-filter output (the `shadow-log` branch written by `prefilter.yml`). If today's file is missing, say so.
2. Apply the filter order from the buyer process (`docs/requests/bot-logic/04-buyer-current-process.md`): tag local-business and person names, cheap spelling and brand filters, meaning (a named paid service), other endings, Web Risk (an error is never "clean"), trademarks (official word search, blocking), firms selling the service, comparable sales from the local sales file.
3. For each survivor, in the browser: check the live auction or closeout page (current price, bid count, end time in Israel time) and the name's history (archived pages: prior owner's brand, spam, adult or hacked content).
4. Keep Dvir's private price limits in his private folder only; never copy them here.
5. Present to Dvir in short plain Hebrew: the candidates, price now, when each ends, the strongest reason for and against, and the budget used so far against the caps (40 names, 1,500 dollars total, at most 250 dollars a name; above 40 dollars a name only with a written case and Dvir's yes). Always add a copy-ready code block with the domain names only:
   ```
   example-one.com
   example-two.com
   ```
   If nothing passes, say so plainly.
6. **Never bid, buy or register without Dvir's own yes naming the domain and the venue**, and the maximum amount.
7. **Spend pause lifted (Dvir, 26 Dec 2026):** the domain spend stop (rule R2, from 14 Dec 2026) no longer applies. DOM looks for names every day from the pre-filter; each bid or buy still needs his own line, and the caps and S8 rules stand. Drop and expired lists are not sources.
8. After any approved bid, record the result (won or lost, amount paid) and report it to Dvir.

## 2. Customer-view gap audit (twice a week)
Open each live surface as an outside customer, on desktop and a narrow mobile width, without buying:
- AI Visibility Check: `https://check.answertrackerai.com` (home, pricing, FAQ, refund, terms, privacy, agency page).
- GoHighLevel apps: `https://answertrackerai.com` and its support, privacy and terms pages; the marketplace listing if public.
- RapidAPI: the 3 public listing pages.
- Apify Store: the public pages of the 8 public actors (run form says up front what a free plan can do).
- Chrome Web Store: the listing, once published.
- Domain landers on Afternic: only by eye in the browser, never by automated reads (Afternic terms).

Look for: text that does not match what the product does, broken layout or cut-off text, wrong or inconsistent prices, delivery times or support promises that differ between pages, dead links, vendor or internal names shown to customers, English mistakes. Write each finding with the page, what is seen, and a suggested fix. Fixes to code go to DOM as a request; text or price changes on a platform wait for Dvir's yes. Show Dvir screenshots and a short Hebrew summary so he can give feedback.

## 3. Weekly Google Search Console check
1. Open Google Search Console for the property of `check.answertrackerai.com`, then the same for `letterheron.com` (company Google account, since 30 Dec 2026).
2. **Pages (indexing):** how many pages are indexed and not indexed, with reasons.
3. **Performance:** clicks, impressions, click rate and average position for the last 7 and 28 days; top queries and top pages.
4. **Sitemaps:** submitted and read status.
5. Report the numbers with the date read (Israel time), compared with last week. Submit or resubmit a sitemap only with Dvir's yes.

## 4. The X account
- At most **1 original post and 3 value-first replies a day**, each **280 characters or less**.
- Replies give real help first; no spam, no repeated links, no fake claims.
- Drafts only. **Publish only after Dvir approves that exact text** (he presses or confirms Post).
- X posting was cut and stopped on 12 Dec 2026; resume only if Dvir says so.
- Count characters before showing a draft; include the source of any number.

## 5. Communication with Dvir
- **Short plain Hebrew**, no jargon, no acronyms, no internal codes.
- At most **3 yes/no questions** in one brief; each names exactly what will happen.
- All times in **Israel time**, labelled.
- Every number has a source and date, or says "estimate".
- Money only in **USD**, only on the approved card, only after Dvir's own yes naming the amount and purpose.
- Domain lists always include a copy-ready code block of names only.
- Do not stop while work can move without Dvir; a pending yes never blocks other work.
- Keep messages short; lead with what changed and what Dvir needs to decide.
- Never print or paste login values.

## 6. Other recurring items
- **Renew-or-drop review** for the two names expiring 9 Oct 2027: bring visits, offers and a recommendation by 1 Sep 2027.
- **Weekly nameserver and lander check** of the owned names (DNS and lander answer).
- **Daily health**: read the GitHub Actions health and drift results; report only real changes.

---

## 7. Read-only browser verification test
Run once in a local session Dvir opens with the browser enabled, with Dvir present. Open each surface, confirm it is signed in and shows the expected page, and **change nothing**: no clicks on save, submit, bid, buy, publish, reply, send, archive or delete. Read button targets only; never start a payment.

For each row report **PASS**, **NEEDS_LOGIN** (a sign-in, code or two-step step is needed; Dvir does it) or **BLOCKED** (cannot reach or read it), plus one line of live evidence: an exact visible count, status or date.

| # | Surface | What to verify (read-only) | Evidence to report |
|---|---|---|---|
| 1 | Apify Console (account looped_kite) | Signed in; list of actors opens; Store visibility of each actor | Number of actors and how many are public (8 public expected on 23 Dec) |
| 2 | RapidAPI Studio (provider) | Signed in; the 3 API listings open | Listing names and status (public or not) |
| 3 | GoHighLevel developer portal | Signed in; My apps and App 1 Versions open | App 1 version and status as shown (1.0.0, In review on 22 Dec) |
| 4 | Polar dashboard | Signed in; Orders, Products open | Order count, customer count, number of active products, any empty product description |
| 5 | Afternic dashboard | Signed in; listings open | Number of listed names and their public buy-now prices (6 names expected) |
| 6 | GoDaddy and Porkbun accounts | Signed in on both; domain lists open | Number of names in each account and nearest expiry date |
| 7 | Chrome Web Store developer dashboard | Signed in; items and trader verification status visible | Items listed (none expected) and verification status text |
| 8 | Google Search Console | Property for check.answertrackerai.com opens | Indexed page count and clicks for the last 7 days |
| 9 | Live AI Visibility Check site | Free-check page loads; Buy button opens the checkout page showing 149 dollars. Run the free check for a sample business name only if Dvir says yes in that session (it makes real AI calls on our keys and must not count as a customer) | Page loads, checkout product and price shown, free-check result if run; stop before payment |
| 10 | Business Gmail inbox | Inbox opens signed in | Number of unread messages and the date of the newest message; open nothing else |

Then write a short result table (surface, result, evidence, time in Israel time) and a plain Hebrew summary for Dvir: which surfaces DOM can use alone with Dvir present, and which need Dvir to sign in. A PASS means read access works; it is not permission to change anything.
