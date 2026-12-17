# CR: non-Apify customer-surface fixes from the 17 Dec full-surface bug hunt (AVC, RapidAPI docs, Chrome extension, GHL health)

Status: FILED by DOM Architect, 17 Dec 2026 ~21:45 IST, on Gavriel's handoff (17 Dec 21:33 IST). Build, stage and QA only. **No deploy, no publish, no marketplace push.**
Source: `/workspace/company/qa-team/full-surface-bug-hunt-2026-12-17.md` (17 Dec 2026 full non-Apify audit, ~20:33-20:50 IST; this box file is pasted in summary per item below, because cloud DOM cannot read the box).
Verified by DOM Architect on `origin/main` `6e4d1c42`. No overlap: no earlier CR covers these items, except item 4 (see there).

## Goal (What & Why)
Tonight's audit found no P0, but found P1/P2 bugs that buyers see: the sample report table is unreadable on a phone, the city share card runs off the screen, the agency sample PDF lacks the caveats the HTML sample has, the RapidAPI customer OpenAPI still names a real domain, small template-looking wording, and internal cost figures on a public GHL `/health`. Fix them so the pages are clean before the next sale push.

## Scope & Constraints

### Item 1 (P1-1): AVC `/sample-report.html` table on mobile
- `ai-visibility-check/site/sample-report.html` is generated, not hand-written: `ai-visibility-check/scripts/build_sample.py` renders it with `aivis.report_pro`, and `tests/test_sample_raleigh.py` `test_build_sample_reproduces_the_public_files` requires the committed file to equal the script output.
- The mobile rule is in the shared CSS `engine/aivis/report_pro.py:48-51` (inline on `sample-report.html` line 27): `table{font-size:12px;table-layout:fixed;width:100%}th,td{word-break:break-word;overflow-wrap:anywhere}`. At 375px the 5-column "What was asked, question by question" table breaks headers mid-word ("Anthropi / c", "Gemi / ni") and cuts off the "AI named instead" column.
- `tests/test_sample_raleigh.py:214-216` requires the sample to carry the renderer's mobile block, so fix the CSS in `report_pro.py` and re-run `build_sample.py` (no `--png`), so paid HTML reports get the same fix.
- Wanted: at 375px every column is readable, no word broken in the middle, no column cut off. A horizontally scrollable wrapper around each table (with a visible hint that it scrolls) or a stacked layout both work; keep desktop and print unchanged.

### Item 2 (P1-2): AVC `/city/*` share card
- `ai-visibility-check/site/cities.py:207-208`: `<img src="/city/{slug}/card.svg" width="600" height="315" ...>`. No CSS makes it fit; `.sample img` in `site/assets/style.css:49` is only for the home page.
- Wanted: the card scales to the viewport (`max-width:100%;height:auto` or equivalent), keeps its aspect ratio, and no longer overflows at 375px. Keep the `width`/`height` attributes or not, DOM's choice, as long as layout does not jump.

### Item 3 (P1-3): AVC `/sample-report.pdf` caveats
- The PDF is the static file `ai-visibility-check/site/sample-report.pdf`, built by `build_sample.py` (`report_pdf.build(result, ..., anonymize=True, target_label=LABEL)`). It has no sample note.
- Today the PDF says "Every answer used web search." (page 1) and "Method: engines used: ...; every answer used web search." (page 3).
- The HTML sample (`sample-report.html` line 29, from `RUN_NOTE` in `build_sample.py:32-37`) says: "all three with live web search on that run ... Today's paid reports ask ChatGPT and Claude with web search and Gemini from the model's own knowledge, without web search. A paid report asks 20 or more questions per assistant, so its ranges are much tighter."
- Wanted: the public sample PDF carries the same sample note (both caveats: today's Gemini answers without web search, and 20 or more questions per assistant), and no longer states "every answer used web search" without saying that was that run only. Build the note from the same `RUN_NOTE` text so the two cannot drift.
- **$0 only:** re-render with `build_sample.py` from the stored golden answers (`raleigh-dental`). No AI call, no new run.
- Paid PDFs keep their own method footer; do not change paid report content beyond what item 5 asks.

### Item 4 (P1-6): RapidAPI `openapi.public.json:75`: ALREADY FIXED IN STAGING, do not redo
- Live `apify-actors/rapidapi-bulk-domain-availability-checker/openapi.public.json:75` still says "giving getrentguitar.com" (also lines 56, 83, 134, 286, 289; same in `openapi.json:50,69,77,128,280,283`).
- The staged copy `apify-actors/proposals/surface-fixes-2026-12-17/rapidapi-bulk-domain-availability-checker/openapi.public.json` (from `dba3d095`/`849ad60d`) already has **0** hits for "guitar"; line 75 reads "giving getexamplebrand.com". Same for staged `openapi.json`, `README.md` and `.actor/input_schema.json`. The lint `apify-actors/tests/test_surface_fixes.py` covers `openapi.json` and `openapi.public.json`.
- **This CR changes nothing for item 4.** Do not edit the live `rapidapi-bulk-domain-availability-checker/` folder and do not edit the staged folder: a second edit would conflict with the pending move of `849ad60d`. Only confirm in your answer that the staged file is still clean. `.github/workflows/apify-push.yml` does not list the rapidapi folders, but keep them untouched anyway.
- Uploading the public OpenAPI in RapidAPI Studio is a listing change and needs Dvir's yes later.

### Item 5: AVC P2 quick cleanups
- **P2-1 "your city":** `sample-report.html` line 29 (15 times) and the PDF (subtitle, summary, every question). Source: `report_pro.py:110` `CITY_LABEL = "your city"`, used by the anonymizer because the fixture city must stay hidden (`engine/tests/test_round2_quality.py:73`). The public header already says "A general dental practice in Raleigh, NC". Fix **only in the public sample build** (`build_sample.py`), e.g. show "Raleigh, NC"; do not change `CITY_LABEL` for other anonymized renders.
- **P2-1 "site02.example, site04.example":** in the "Observed: 142 of 150 cited pages ..." finding, HTML and PDF page 3. These are the anonymized hosts in the stored fixture. On the public sample only, use wording that does not look like an unfilled placeholder (e.g. drop the example hosts or say "practice websites"). Never put real practice domains in.
- **P2-2 "cited 1 times":** PDF page 2, from `engine/aivis/report_pdf.py:178` `"cited {d['count']} times"`. Use "time" when the count is 1. This is grammar only; it may apply to all PDFs.
- **P2-4 `/more.html`:** `site/more.html:18` "reserve a founding spot free at <a href="/reserve">/reserve</a>." Make the link text readable words (e.g. "the reserve page"), keep the link target.
- **P2-5 trade name:** `site/index.html:32` and `site/thanks.html:10` option text "Family law attorney"; the footer and `/for/divorce-lawyers` say "Divorce lawyers". Change the visible option text to "Divorce lawyer"; keep `value="family_law_attorney"`.
- **P2-6 `/thanks.html`:** no `noindex` (`agency-thanks.html:4` has `noindex,nofollow`); add `<meta name="robots" content="noindex">` (or nofollow). `site/thanks.html:14` "Payment reference (from your Polar receipt)" is not marked optional; add "(optional)".

### Item 6: Chrome extension `PRIVACY.md` and GHL `/health`
- `chrome-ext/PRIVACY.md:11`: "Contact: {{CONTACT_ADDRESS}}. Effective date: {{DATE}}." Also `chrome-ext/STORE-NOTES.md:39` tells the uploader to fill them, and "The address must not be a founder's personal mailbox."
- **Contact address conflict, for DOM to resolve without inventing anything:**
  - The public contact on the live AVC pages, including `/chrome-ext-privacy.html`, and on the GHL privacy pages is `dvir.domains@gmail.com` (audit saved pages, 17 Dec). The repo source does not hold it: AVC pages use `{{SUPPORT_EMAIL}}`, filled at serve time.
  - But `chrome-ext/tests/docs.test.js:8,16-18,32-36` forbids any email address in `PRIVACY.md` and requires the two placeholders, and STORE-NOTES says the address must not be a founder's personal mailbox.
  - Recommended: make `PRIVACY.md` point to the hosted privacy page `https://check.answertrackerai.com/chrome-ext-privacy.html` for contact (it already shows the contact), and set the effective date to "16 December 2026" (the date on that live page). Update `docs.test.js` and `STORE-NOTES.md:39` to match. If DOM sees a better way that writes no email into the repo, use it and say why.
  - Leave the extension unpublished. `PRIVACY.md` is not in the built zip.
- **GHL `/health`:** App 2 (`ghl-audit-app/app.py:109-116`) returns `cost_per_scan_usd`, `spend_cap_usd`, `spend_month_usd` (plus `live_ai`, `live_billing`, `ai_paused`, `ai_ready`, `warnings`). Remove the three cost keys from the public `/health`. Tests that pin them: `ghl-audit-app/tests/test_switches.py:75-76`; update them. No monitor in the repo reads those keys (checked `ops-health.yml`, `docs/contract/`, schedulers). `GET /api/ops/version` stays as it is.
  - App 1 (`ghl-app/app.py:17-18`) shows only `features` as "configured"/"not configured" and no cost figures: leave it.

### Out of scope
- Policy/pricing: **A2 ($149 vs $59 agency pack)** and any other price or policy text.
- Audit items not in this CR: P1-5 podtutor.com DNS, P2-3 home caption period, P2-7 other SEO/404, P2-8 publisher name, P2-10 App 1 "Usage this month", P2-11 GHL listing placeholders, P2-13 MCP README.
- Any paid AI run or new sample run. Any deploy to the Oracle VM `/opt/avc`. Any Chrome Web Store, Apify, RapidAPI or GHL publish. Moving staged Apify files into live folders.
- $0 AI spend on all tests and re-renders. No setup steps for Dvir. No ship dates.

## Acceptance Tests (offline, mocked)
1. Item 1: headless Chrome at 375px wide on the rebuilt `sample-report.html`: `document.documentElement.scrollWidth <= 375`; the question table's headers and cells show no mid-word break (or the table sits in a scroll container whose own width fits). Plus a CSS assertion that the mobile block no longer forces `table-layout:fixed` with `overflow-wrap:anywhere` on a 5-column table without a scroll or stack fallback. Desktop (1280px) and print look unchanged. Save the 375px screenshot path in the QA report.
2. Item 2: at 375px on `/city/dentists-austin-tx` (local server), the card `img` rendered width is <= the viewport content width, and the page `scrollWidth <= 375`.
3. Item 3: `pdftotext` of the rebuilt `sample-report.pdf` contains "without web search" and "20 or more questions"; it contains the sample note; no bare "Every answer used web search." without the run-date context.
4. Item 4: `grep -ci guitar` on the staged `openapi.public.json` and `openapi.json` is 0 (confirm only).
5. Item 5: public sample HTML and PDF text contain no "your city", no "site02.example"/"site04.example"; PDF has no "cited 1 times"; `more.html` has no link whose text is "/reserve"; no "Family law attorney" on `index.html`/`thanks.html`; `thanks.html` has a robots noindex meta and "Payment reference" label includes "optional". The anonymizer tests (`test_round2_quality.py`) still pass.
6. Item 6: `chrome-ext/PRIVACY.md` has no `{{...}}`; no email address written into it; `chrome-ext` tests green. App 2 `/health` JSON has none of `cost_per_scan_usd`, `spend_cap_usd`, `spend_month_usd`, still 200 with `ok: true`.
7. `build_sample.py` output equals the committed sample files (existing reproduce test). Full suites green: AVC, engine, ghl-app, ghl-audit-app, chrome-ext, apify-actors tests, QA sandbox; $0.

## Feedback Loop
Add CI regression tests that fail if: a `{{...}}` placeholder returns to `chrome-ext/PRIVACY.md` or any public AVC page; the sample PDF lacks either caveat that the sample HTML has (HTML/PDF caveat drift); a public page ships an `<img>` with a fixed pixel width and no responsive rule (hardcoded mobile-breaking widths); a public GHL `/health` returns a key with `cost` or `spend` in its name; the public sample shows "your city" or "siteNN.example". The weekly QA report runs the 375px check on `/sample-report.html` and one `/city/*` page after the next deploy.

## Go-Live Gate
**NO deploy to the Oracle VM `/opt/avc`, and NO store or marketplace push.** Cloud DOM stops at `READY TO DEPLOY <sha>` in `docs/requests/DOM-TO-GAVRIEL.md`, with written end-to-end sign-off and a QA READY report `docs/qa/<date>-<sha>.md` ($0 AI). Any live deploy or push needs DOM sign-off + QA READY + Risk & Review CLEAR + Dvir's fresh yes.

## Owner Approvals Needed
- Dvir's fresh yes before deploying the AVC or GHL changes, and before publishing the Chrome extension, or uploading the RapidAPI OpenAPI or any Apify change. Routed through Gavriel.

## DOM answer (17 Dec 2026)

Built on `main` as **`374befcd`**. QA READY: `docs/qa/2026-12-17-374befcd.md`. No conflict with the founder rules. Code only: nothing was deployed and nothing went to a store or marketplace. $0 spent, no AI call; the sample was re-rendered from the stored answers.
- **Item 1.** Every report table now sits in a `.tw` box. On a phone the box scrolls sideways, and a hint above the question table says so. `table-layout:fixed` and the mid-word break are gone. Desktop and print are unchanged, and paid HTML reports get the same fix. At 375 px the page is 375 px wide; the table scrolls inside its own box.
- **Item 2.** The city card has `max-width:100%;height:auto` (the `width`/`height` attributes are kept, so the layout does not jump). The page-link `<code>` was also 3 px too wide, so long code now wraps. At 375 px the page fits and the card is 331 px wide.
- **Item 3.** The sample PDF prints the same sample note as the HTML, from one function (`report_pro.sample_notice`), so the two cannot drift. Both web-search lines now say "on that run". Paid PDFs are unchanged.
- **Item 4.** Confirmed only: the staged `openapi.public.json`, `openapi.json`, `README.md` and `input_schema.json` have 0 hits for "guitar". Nothing was edited.
- **Item 5.**
  - Public sample only: "Raleigh, NC" replaces "your city" (`CITY_LABEL` is unchanged elsewhere). The anonymized evidence line drops "(for example host, host)".
  - Every PDF: "cited 1 time".
  - `/more.html`: the link text is "the reserve page".
  - "Divorce lawyer" is the visible option text; the value is kept.
  - `/thanks.html`: `noindex,nofollow`, and the payment reference says "(optional, ...)".
- **Item 6.** DOM took your recommendation. `PRIVACY.md` sends readers to `https://check.answertrackerai.com/chrome-ext-privacy.html` for contact and is dated 16 December 2026. No address is in the repo, so the founder-mailbox rule and the no-email test both hold. `docs.test.js` and `STORE-NOTES.md` were updated to match. GHL App 2 `/health` has no cost or spend key; the cap is still enforced.
- **Feedback loop.**
  - New guard tests: `ai-visibility-check/tests/test_surface_fixes_1217.py`. It fails if a served page has a `{{...}}` placeholder, if a wide `<img>` has no responsive rule, if the PDF and HTML caveats drift, or if the sample shows "your city", "siteNN.example" or "cited 1 times". Also new: a GHL test that `/health` has no `cost`/`spend` key, and the chrome-ext placeholder test.
  - `docs/qa/checklist.json` has the new rows.
  - The weekly QA agent now always runs the 375 px check on `/sample-report.html` and one `/city/*` page.
- **Found, not fixed (out of scope):** the city card SVG's 54 px headline is wider than the 1200 px card (it ends at about x = 1275), so its last letters are clipped at any size. File a CR if you want it fixed (a smaller font or a two-line title).
