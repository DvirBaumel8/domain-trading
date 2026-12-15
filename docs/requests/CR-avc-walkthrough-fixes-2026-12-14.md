# CR-avc-walkthrough-fixes-2026-12-14: FIX customer walk-through findings on AVC public pages

Status: FIX (stabilization sweep, Gavriel customer walk-through 14 Dec 08:48 IST, read-only). Build now.
By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026. Who builds: cloud DOM (`@claude` workflows off). Rules: FIX under the 14 Dec stabilization freeze; no secrets; `$0` AI spend (tests fake/offline); no new switches turned on; zero deploy/publish/money; no setup steps for Dvir. Nothing goes live without DOM's E2E sign-off + a READY `docs/qa/<date>.md`.

## 1. Goal
A real buyer reading our public pages must see only true, consistent claims and only what is on sale.

## 2. Scope & Constraints
1. **Sample report (severity HIGH)** `site/sample-report.html` + `.pdf` (+ `assets/sample-report.png`): today it is the 4 Dec web-search run (13 answers, 2 empty, 95% ranges up to 0–43% and 6–79%, 4 of 48 names confirmed, "picked after the run"), and its method differs from what a paid report does (Gemini from memory, no search). Rebuild it at `$0` from the stored paid-method answers already in the repo (`docs/requests/CR-avc-paid-quality-r3-2026-12-08.assets/raleigh-r3-answers.json` + `raleigh-r3-name-labels.json`, from the Dvir-approved 8 Dec paid test) through today's paid report path (`report_pro`/`report_pdf`), names masked as now. No new engine call. Drop "picked after the run"; the method notice states exactly the paid method. If those answers cannot reproduce a paid-method report, stop and say what is missing in DOM-TO-GAVRIEL.md (a fresh paid run needs Dvir's yes).
2. **Home caveat repeated 3x (LOW):** keep the free-check vs paid-report caveat once on `/`.
3. **Refunds (HIGH, legal page):** `site/refunds.html:13` names the add-ons (Maps, two Listings, Content, Bundle). Make the policy cover only products the site sells (the same on-sale registry as CR-avc-agency-page-only-on-sale item 2). Agency packs: leave their refund wording as is while C1 is on HOLD.
4. **/reserve vs "Monthly plans: coming soon" (MEDIUM):** DEC-050 (27 Nov, in force) keeps a no-payment `/reserve` founding list at $29/client/month. Keep `/reserve` and change `more.html:18` to point to it ("Monthly plans are not open yet; reserve a founding spot free at /reserve") instead of "coming soon, email us". `/reserve` stays in `PUBLIC_PAGES` / sitemap. (If Dvir later drops DEC-050, remove `/reserve` from the sitemap instead.)
5. **Register claim (HIGH, accuracy):** "check those names against official registers where we can" (`site/terms.html:15`, trade pages `/for/<trade>`, sample method footer) overstates it for trades with no register. Use one sentence everywhere: names are register-checked only for dentists, orthodontists and chiropractors (US NPI); for other trades they are not register-checked (as `more.html:14` already says).
6. **agency.html (LOW, HOLD):** "How it works" shown twice and "every practice in a city" vs per-business packs. HOLD with C1; do not touch agency pages until Gavriel relays Dvir's answer.

## 3. Acceptance Tests ($0, offline)
1. Sample built offline with engine_calls 0; its method notice matches the paid config; no "picked after the run"; page pins re-recorded.
2. `/` has the caveat once. `refunds.html` names no product missing from the on-sale registry.
3. `more.html` links `/reserve`; no "coming soon" contradiction; sitemap unchanged for `/reserve`.
4. No page says "where we can"/implies register checks for non-register trades (grep test over rendered pages).
5. Full suite + `golive_check.py` green.

## 4. Feedback Loop
Weekly QA adds a copy-consistency grep (on-sale registry vs refunds/more/sitemap; register wording) and records it in `docs/qa/<date>.md`.

## 5. Go-Live Gate
Standard: DOM E2E sign-off + READY QA, then the next `/opt/avc` deploy with Dvir's yes (agency lane kept per C1 HOLD).

## 6. Owner Approvals Needed
None for code. A fresh paid sample run, if item 1 needs one: Dvir's yes.

## Amendment 1 (15 Dec 2026, readiness audit): HOLD lifted, refunds text, fallback
- A1.1 Item 6 and the "leave agency refund wording while C1 is on HOLD" line in item 3 are VOID: the agency packs are back on sale (agency CR, Amendment 2). Item 3's on-sale registry is now: AI Visibility Check ($149) + the four Agency Report Packs ($59 / $245 / $475 / $1,075). `refunds.html` must name only those: remove the sentence about Maps, Listings, Content and the Bundle, and add one sentence for the agency packs (same 5-business-day delivery promise and the same "no refund because an AI answer does not name you" rule, per pack, with the pack size in the text). Check that the refund text in `agency-terms.html` says the same.
- A1.2 Edit EVERY source of the refunds text: `site/refunds.html` AND the sentence swaps done at serve time in `server.render_page` (and `freemium.py` / `track.py` if they swap it too). The file's own comment says the live text is swapped there, so editing only the HTML would not change the live page. Add a test that renders `/refunds.html` THROUGH THE SERVER and asserts no registry-missing product name appears (and that "$149" and the pack sizes do).
- A1.3 Item 1 fallback: if the stored answers cannot reproduce a paid-method report, log the missing piece in `DOM-TO-GAVRIEL.md`, leave `sample-report.*` unchanged, and carry on with the rest of this item AND the queue (this must not stop item 4 or later). The sample then stays an open HIGH for Gavriel to bring to Dvir (a fresh paid run needs his yes).
- A1.4 Inputs are in the repo: `docs/requests/CR-avc-paid-quality-r3-2026-12-08.assets/raleigh-r3-answers.json` and `raleigh-r3-name-labels.json` (copies in `ai-visibility-check/engine/tests/fixtures/golden/r3/`).
