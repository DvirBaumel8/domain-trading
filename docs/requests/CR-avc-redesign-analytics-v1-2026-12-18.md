# CR: AVC redesign + $0 analytics upgrade (v1) + fresh paid sample run

Status: FILED by DOM Architect, 18 Dec 2026 ~15:30 IST, on Gavriel's handoff of Dvir's go-ahead. Build and QA only. **No deploy.**

Approvals and sources:
- **Dvir's explicit go-ahead, 18 Dec 2026 15:19 IST (`t2354s12332`)**, answering the locked plan: (1) a fresh sample-report run on real paid-customer settings (about $4-$5 one time, estimate about $4.07, ceiling about $4.88) is APPROVED to close the open sample-report HIGH; (2) the primary homepage CTA is "Try the free quick check" (`#check`), and v1 is built on top of the held `bf7c516f`.
- Design teardown: box file `company/avc-redesign-2026-12-18/competitor-design-teardown.md` (not in the repo).
- Risk & Review Two-Eyes challenge with must-haves M1-M23: box file `research/risk-gate/2026-12-18/avc-redesign-two-eyes-challenge.md` (not in the repo). Every must-have is written out in this CR and mapped in the checklist below.
- Open HIGH: `docs/qa/2026-12-17-bf7c516f.md:35` (the sample was not made with customer settings).
- Verified by DOM Architect on `origin/main` `41d9982e`. No earlier CR covers this redesign.

## Goal (What & Why)
Dvir compared our live pages with competitors and found a large visual gap. He also flagged that the sample report opens with yellow warning boxes before the score, which hurts buyer trust. Yesterday's bot burst (17 Dec 18:16 IST: 23 raw GETs in 9 seconds, 0 beacon views) was counted as "1 checkout click". This CR asks cloud DOM to:
1. **Part A ($0):** rebuild the homepage, the sample and paid HTML reports, and the PDF in a clean card layout, and add aggregate, cookie-free funnel counts with bot/burst filtering. Build and QA now.
2. **Part B (paid, approved):** run one fresh public sample on the live paid-customer settings, so the sample-report HIGH can close for real.

## Scope & Constraints

### Base and sequencing
- Build on top of the held `bf7c516f` (which contains `374befcd`). Keep all its fixes: "Raleigh, NC" instead of "your city", the Divorce lawyer label, `/thanks.html` noindex, the `/more.html` link text, the sample PDF caveats, the sideways-scroll fix until the card layout replaces it, and the city-card headline fit.
- **Deviation from Risk M19, decided by Dvir:** M19 asked that `bf7c516f` deploy alone first. Dvir declined to deploy `bf7c516f` (18 Dec 13:53 IST) until the sample HIGH is fixed, and at 15:19 IST approved v1 on top of the held `bf7c516f`. So v1 ships together with `bf7c516f` in one later deploy, and that deploy needs Risk CLEAR and Dvir's yes naming the new SHA.
- Baseline for "before" screenshots: `bf7c516f`, not live `cbc0a810` (Risk A4.2).
- `report_pro.py` and `report_pdf.py` also render paid customer reports and agency reports. The redesign changes what paying customers and agencies receive, so QA renders those too.

### Part A: build and QA now, $0 AI spend

**A1. Homepage (`site/index.html`, `site/discovery.py`)**
- Replace the hero `{{PRICE_CARD}}` (`index.html:15`) and the chat illustration (`index.html:17-22`) with a static inline HTML/CSS mini report preview. It is generated at sample-build time from the sample data (Part A: the stored sample; Part B: the fresh sample) and shows the score card and one question card.
- The preview card itself carries the visible label **"Sample report (example)"**, uses only anonymized "Practice A/B/..." names, and shows no customer, rating, logo or quote. If it is ever an image, the alt text says "Sample" (M5).
- The preview also shows, in normal text size and without a click, that it is a sample and the Gemini / "numbers will differ" facts (M3). Keep the homepage sample caption with the Gemini sentence (`index.html:44`) or an equal sentence that follows `AIVIS_GEMINI_MODE` the same way (`server.py` swaps it at serve time) (Risk A1.4).
- Primary CTA: **"Try the free quick check"** linking to `#check`. Secondary link: **"See a sample report"**. One Buy button lower down, in the existing `#buy` block (`index.html:69-71`). Drop the sticky-nav "$149" button on mobile only (`discovery.py:318-320`); keep it on desktop.
- `price_card_html()` is shared by the hero and the lower block (`discovery.py:331-338`). Changing the hero must not change the lower card's price, delivery line, refund line or buy link, and trade/city page buy links stay as they are (Risk A4.4).
- Keep the price exactly "$149" (M11). Keep the delivery line "Delivered within 2 business days after payment and completed intake." and the refund line next to the price wherever the price appears (Risk A2.3). "No ranking guarantees." may become a small line, but stays readable and next to the buy button (Risk A2.2).
- Honest trust row only (M12): links to the sample (web + PDF), the method line with the register qualifier ("Names are checked against the US NPI register only for dentists, orthodontists and chiropractors; for other trades names are not register-checked."), the refund policy link (non-delivery refund, never "money-back guarantee"), and "Not affiliated with OpenAI, Google or Anthropic." The sourced BrightLocal 45% stat (`index.html:66`) may stay in its own section with its source link.
- No fake logos, ratings, review counts, customer counts, press logos or stock customer avatars. No OpenAI, Google/Gemini or Anthropic/Claude logos: text badges only (M6).
- If the lower `#sample` section keeps `assets/sample-report.png`, regenerate it after the layout change (`build_sample.py --png`) so it never shows the old design (Risk A4.5).

**A2. Sample and full HTML report (`engine/aivis/report_pro.py`, `scripts/build_sample.py`)**
- Score-first summary card at the top: score ring, 3 KPI tiles, one-sentence verdict. Remove the loud yellow boxes from the top.
- **Material sample disclosures (M3):** these stay visible without a click and without scrolling past the score, in normal text size (not smaller or greyer than body text), on the sample HTML, the sample PDF and the homepage preview. They may sit right under the summary card, but never in a collapsed block or the footer:
  1. "This is a sample report";
  2. how the practice was chosen (today: "The practice was picked after the run from the businesses the AI named."; after Part B: the true pre-run choice, see Part B);
  3. today's paid reports ask Gemini without web search (follows `AIVIS_GEMINI_MODE`);
  4. a paid report uses more questions and repeats, and its numbers will differ;
  5. the empty-answer count, when it is not zero.
  Use a clean neutral style, not a yellow alert box.
- **Paid partial reports (M4):** the partial notice, including "Do not rely on these numbers.", stays at the top of that report, as prominent as today (`report_pro.py:307-309`, `report_pdf.py:127-129`). Neutral style is fine; a footnote is not.
- **Empty answers:** never fill in, hide, or swap a run to get 0 empty answers. Any real empty answer shows as a grey "No answer" badge on that engine for that question, plus a subtle footnote by the score with the count (for example "13 of 15 answers counted"). In Part A the stored sample keeps its 2 real empty Claude answers.
- Mobile (`<=640px`): one card per question, with text badges "Named" / "Not named" / "No answer" (colour plus text) and "AI named instead:" pills. Desktop: a fixed-width table, no mid-word breaks. Check at 375 px and 430 px (M9).
- Recommendations: numbered cards with the **evidence grade (`GRADE_LABEL`) and effort** badges. **No "impact" badges** (M7). Keep the sentence "No fix below has a proven, stable effect on whether AI names you..." (`report_parts.py:17`). Recommendation text stays "suggested steps", never a service we perform (Polar AUP, Risk A2.8).
- "Could not confirm": a `<details>` block "Show all N names" with chips. The explanatory sentence stays visible (the names could not be matched and may still be real businesses). Print and PDF show the list, up to `MAX_LISTED=60`.
- Render and check agency reports (branded and unbranded) as well: same layout, no broken branding options, disclosures kept.

**A3. PDF parity (`engine/aivis/report_pdf.py`, fpdf2 only)**
- Keep fpdf2. Do **not** add Playwright, Chromium or WeasyPrint to the image (the production image has no browser; the VM is arm64).
- Restyle the PDF to the same card layout: summary card, question blocks with per-engine status, recommendation cards, compact unconfirmed list. Core PDF fonts are Latin-1 only, so use text status labels ("Named", "Not named", "No answer") rather than ✓/✗ glyphs, or embed a font only if it is already a dependency (M8, Risk A1.10).
- Parity rule (M8): every headline number, notice and disclosure in the HTML appears in the PDF. Test it by extracting PDF text with pypdf. Render the sample, at least one paid fixture and one partial fixture, plus an agency PDF.

**A4. Checkout-link guardrail (INC-2026-12-13-01, M20, M21)**
- The server rewrites a buy link to `/go/<key>` only when `data-pay="<key>"` is followed directly by `href` (`server.py:122`, `_PAY_HREF`). Every new or moved CTA keeps `data-pay="payLinkCheck"` directly before `href`, and is a plain `<a>`, not a `<button>` with JS navigation.
- Add a render test (extend `tests/test_predeploy_go.py`): on the home, `/more.html`, trade (`/for/*`) and city pages, with `AVC_TRACK=1`, every buy CTA is served as `/go/payLinkCheck` with `rel="nofollow noopener"`, and no served page contains a `buy.polar.sh` href. Rendered HTML only; no request to `/go/` or Polar.
- Product/price parity (M21): `products.on_sale()` keys and the Polar product mapping are unchanged.

**A5. $0 cookie-free analytics upgrade (same SQLite, additive only)**
- Aggregate counts by UTC day and source/channel only (M14). No cookies, no `localStorage`, no new client ID, no per-person stitching, no visitor ID in Polar `reference_id` or metadata. sessionStorage keeps only the flags it uses today.
- Funnel as step totals: source -> beacon view -> sample view -> free check start/done -> buy click -> `/go/` -> Polar checkout -> paid. Sample views come from the beacon path `p`, which the beacon already sends but `_beacon` (`server.py:2358`) only allowlists. Store fixed page buckets: `home`, `sample`, `for/*`, `city/*`, `thanks`, `other`. The Polar checkout count stays a separate Polar source.
- **Checkout clicks (M15): no beacon-gating.** A real buyer who blocks JS still reaches `/go/` and buys. Keep the raw `checkout_click` count exactly as today. Add a separate **filtered** count next to it, from server-side signals only: the UA bot list, self UAs, prefetch/HEAD (HEAD is not counted today), and bursts (many `/go/` GETs in a short window from one daily origin hash, only when origins are on). A missing beacon alone never marks a click as filtered. Count excluded hits by reason, like `attrib_excluded`. Flag origins with many `view_raw` and 0 beacon views as `suspected_bot` (a flag, not a deletion).
- Report clicks as "clicks", not "people" (a reload of the `/go/` page counts again), and reconcile with Polar checkouts and paid orders (Risk A3.10).
- Every funnel number names its source (`/api/stats` field and time) and says whether internal traffic was excluded (INC-2026-12-13-04).
- **Production switch check (M16):** whether `AVC_TRACK_INTERNAL=1` (and the origin key, `AVC_ATTRIB`) is set in production is UNVERIFIED. `/health/full` shows `tracking` and `attrib`, but not `AVC_TRACK_INTERNAL`; `/api/stats` shows the `internal`, `all` and `origins` keys only when it is on (`GO-LIVE.md:147`). DOM cannot reach the VM and must not touch `/opt/avc` or VM env. DOM states in its reply which read the operator (Gavriel) should do; the operator records the result. No "outside only" claim before that.
- Privacy text stays true (M17): check every new counted event against the served privacy text (`server.py:127-138`). If a privacy text change is needed, do not make it; report it, because it needs Risk review and Dvir.
- Additive schema only (M23, Risk A4.6): new kinds, tables or columns are additive and ignored by the old code, and the current `/api/stats` and outcomes readers keep working.
- Sandbox and test orders never count; `AVC_TEST_INSTANCE` is never set in production (Risk A3.7).
- **Real-error-only alerting (M18):** an alert never-mute list with a test. Never silence: Polar webhook signature failures (401) and `webhook_failed`; unmatched, held or unknown-product payments; failed, blocked or stuck runs and report failures; spend-cap events (`free_cap`, paid order hold/partial); stale backups; 5xx on `/api/intake`, `/api/polar/webhook`, `/go/` and report delivery. Never alert on 404s or crawler bursts. Bot filtering applies to traffic counts only.

**A6. Copy diff table (M10)**
DOM puts a copy diff table in its reply or QA report: every changed or moved sentence, before and after, with its disclosure status. Risk reviews the **served** HTML (some text is swapped at serve time), not only the files.

| Where | Before (on `bf7c516f`) | After (wanted) | Disclosure status |
|---|---|---|---|
| Home hero | price card + chat illustration "Illustration. Names hidden." | mini report preview labelled "Sample report (example)", primary CTA "Try the free quick check", secondary "See a sample report" | preview must carry the sample facts (M3, M5) |
| Home nav | "$149" buy button on all sizes | hidden on mobile, kept on desktop | buy link guardrail (M20) |
| Home sample caption | "... today's paid reports ask Gemini from the model's own knowledge, without web search" | kept, or equal text following the switch | keep |
| Sample top | yellow "2 answers came back empty and were not counted. ..." before the score | grey "No answer" badges + footnote by the score with the count | keep visible (M3 item 5) |
| Sample note | yellow "This is a sample report. ... picked after the run ... Gemini ... without web search ... numbers will differ" | neutral note, visible under the summary card, not collapsed | keep all four (M3) |
| Paid partial | yellow partial notice with "Do not rely on these numbers." | stays at top, as prominent, neutral style allowed | keep (M4) |
| Recommendations | numbered list, evidence + effort tags | numbered cards, evidence grade + effort badges | keep "no proven, stable effect" sentence (M7) |
| Could not confirm | full list in a red box | `<details>` "Show all N names" with chips; explanation visible | keep explanation |
| Trust row | register qualifier, refund link, operator line | sample links (web + PDF), register qualifier, refund link, "Not affiliated..." | M12 |

### Part B: fresh paid sample run (approved by Dvir, `t2354s12332`, 18 Dec 15:19 IST)
- One fresh public sample run on the **live paid-customer settings**: `AIVIS_ROUNDS=adaptive` (round 1 plus up to 8 re-asks), `AIVIS_PROMPTS=24`, `AIVIS_GEMINI_MODE=memory` (DOM, `DOM-TO-GAVRIEL.md` line ~331: customers get 24 questions, 1 round plus up to 8 re-asks, Gemini from memory). Before running, DOM confirms these are the settings a paid order uses and states them in its reply.
- Cost: estimate about $4.07, hard ceiling about $4.88. One run only. Use the approved-run path (`approved_fresh_paid=True` with an explicit cap of $4.88); stop if the projection is over the ceiling. No re-run to get nicer numbers. If a run fails and must be repeated, stop and report; a repeat needs Dvir's yes.
- **Target chosen before the run:** the earlier walk-through CR banned "picked after the run" (`CR-avc-walkthrough-fixes-2026-12-14.md:10,18`). Pick the target practice by a fixed written rule that does not depend on any answer (for example a practice from the NPI register for the chosen trade and city, picked by a stated rule), and record the rule and the choice before the run. The sample note then states truthfully how the practice was chosen.
- Save the answers, the register snapshot used, and the labels, so the sample can be rebuilt later at $0.
- Render the fresh sample with the new layout (HTML, PDF, PNG, hero preview), anonymized "Practice A/B/..." names only, with a method note that states the real settings, date and counts. Show any real empty answers honestly (footnote + grey "No answer"); never fake 0 empty answers.
- Archive the current 4 Dec sample (as `site/archive/sample-2026-12-04/` was done before). Update pins and goldens.
- The HIGH closes only when the fresh sample is in the SHA and QA confirms it was made with customer settings. Until then every QA report keeps it listed as OPEN (M2).
- **Money gate:** paid AI spend is a money action. DOM builds and QAs **Part A at $0 right away, without waiting for Part B**. If DOM needs Dvir's own 1-line confirmation in a DOM session before the paid run (as it did for the Apify move), DOM stops before Part B, reports Part A status and the exact 1-line confirmation it needs in `docs/requests/DOM-TO-GAVRIEL.md`, and runs Part B once Dvir types that line. If DOM accepts Dvir's recorded approval `t2354s12332`, it may run Part B within the ceiling and reports the real spend.
- If Part B has not run when Part A is ready, DOM may report Part A as READY with the sample HIGH still OPEN.

### Out of scope
- Any deploy to `/opt/avc`, and any change to `/opt/avc`, Caddy or VM env vars.
- Price or pricing-policy changes (A2, $149 vs $59, stays with Dvir).
- Privacy policy text changes.
- Third-party analytics, CDNs, fonts or trackers.
- GHL and Chrome changes from `374befcd` (separate lines).
- No setup steps for Dvir. No ship dates.

## Risk & Review must-haves M1-M23
| # | Must-have (short) | Where covered |
|---|---|---|
| M1 | Sample data unchanged unless from a real run; empty answers stay visible as "No answer" | A2 empty answers; Part B replaces the data only with the approved real run |
| M2 | Sample HIGH stays OPEN in every QA report until fresh paid run or Dvir's waiver naming the SHA | Part B; Acceptance 14 |
| M3 | Sample, selection, Gemini, "numbers will differ", empty count visible without click, normal size, HTML + PDF + preview | A1 preview; A2 disclosures |
| M4 | Paid partial notice stays at top, as prominent | A2 partial |
| M5 | Preview labelled "Sample report (example)"; anonymized names only | A1 |
| M6 | No engine logos; text badges only | A1 |
| M7 | No impact badges; evidence + effort; keep "no proven, stable effect" | A2 recommendations |
| M8 | PDF parity rule + pypdf test; paid and partial fixtures | A3 |
| M9 | 375 and 430 px: no mid-word breaks, cards stack; desktop fixed columns | A2; Acceptance 10 |
| M10 | Copy diff table; review served HTML | A6 |
| M11 | No new or changed price string; A2 untouched | A1; Out of scope |
| M12 | Trust row limited to honest items; register qualifier | A1 |
| M13 | Claims lint test | Acceptance 8 |
| M14 | Aggregate funnel only; no client ID, cookie, localStorage | A5 |
| M15 | No beacon-gating; excluded hits counted by reason | A5 checkout clicks |
| M16 | Record production tracking switches | A5 switch check |
| M17 | Privacy text stays true | A5 privacy |
| M18 | Alert never-mute list with a test | A5 alerting |
| M19 | Sequence: bf7c516f alone first | **Changed by Dvir** (15:19 IST): v1 on top of held bf7c516f; one later deploy naming the new SHA |
| M20 | `data-pay` directly before `href`; `/go/payLinkCheck`; no `buy.polar.sh` | A4 |
| M21 | On-sale keys and Polar mapping unchanged | A4 |
| M22 | Pre-deploy `/health/full` read, rollback tag, post-deploy checks | Go-Live Gate |
| M23 | Rollback = previous live SHA; additive analytics schema | A5 schema; Go-Live Gate |

## Acceptance Tests (offline, $0, fake providers or stored fixtures only)
1. Homepage render: hero has the preview labelled "Sample report (example)" with anonymized names only; primary CTA "Try the free quick check" -> `#check`; secondary "See a sample report"; one Buy button in `#buy`; nav "$149" button hidden at `<=640px`; lower price card unchanged; Gemini caption present in served HTML for both `AIVIS_GEMINI_MODE` values.
2. Disclosure test: on the sample HTML, sample PDF text and homepage preview, the M3 items appear outside any `<details>` and before or right after the summary card; font size not below body text.
3. Partial fixture: the partial notice with "Do not rely on these numbers." is at the top of the paid HTML and PDF.
4. Empty answers: stored sample still shows its 2 empty Claude answers as "No answer"; the count footnote is present; a fixture with 0 blanks shows no empty-count note.
5. Layout: question cards rendered for mobile and fixed table for desktop; recommendation cards have evidence grade + effort and no "impact"; "could not confirm" uses `<details>` with the explanation outside it.
6. Agency reports (branded, unbranded) render with the new layout and keep their branding options.
7. PDF: pypdf parity test for headline numbers, notices and disclosures on the sample, one paid fixture, one partial fixture and one agency PDF; PDF output stays deterministic for the sample build.
8. Claims lint (M13): fails on "guarantee" (except "No ranking guarantees"), "money-back", "#1", "boost", "trusted by", "rated", "reviews", star glyphs, and "impact" badges in homepage, sample HTML and PDF text.
9. Checkout guardrail (A4) and on-sale parity (M21) pass.
10. Screenshots before (`bf7c516f`) and after at 375 px and 1280 px (plus 430 px for M9) of the homepage, sample report HTML, sample report PDF (page renders) and the questions breakdown; saved under `docs/requests/assets/` or named in the QA report.
11. Analytics: new counts are aggregate by day and source; no `Set-Cookie`, no `localStorage`, no new client storage in served JS; page-bucket counts recorded from the beacon path; raw `checkout_click` unchanged for the same requests; filtered count shown beside it; a `/go/` GET with no beacon is **not** filtered for that reason; excluded hits counted by reason; old `/api/stats` keys unchanged; old DB readable after the additive change.
12. Burst replay: a fixture of 23 raw GETs in 9 seconds with 0 beacon views, including one `/go/` GET with a browser UA, gives raw click 1, filtered click 0 or flagged `suspected_bot`, with the reason recorded.
13. Alert never-mute test: each listed real-error kind still alerts; 404s and bursts raise no alert.
14. Golden HTML, page pins and sample pins updated; all AVC and engine suites green; QA sandbox green; $0 AI spend.
15. QA report `docs/qa/<date>-<sha>.md` with the M1-M23 checklist ticked, the copy diff table, and the sample HIGH listed OPEN until Part B is verified.
16. Part B (when run): run settings, target-choice rule, real spend and saved files recorded; sample note matches the real settings; no empty answer hidden.

## Feedback Loop
- Daily aggregate funnel in the morning report: source -> beacon view -> sample view -> free check start/done -> buy click -> `/go/` -> Polar checkout (Polar source) -> paid, with raw and filtered checkout clicks side by side, excluded counts by reason, and the source and time of each number.
- Compare homepage -> free check and sample -> buy step totals before and after the redesign (outside traffic only, once the production switch check is recorded).
- Real-error-only alerts as in A5; weekly QA re-checks the checkout guardrail and the claims lint.

## Go-Live Gate
**NO production deploy.** Cloud DOM stops at `READY TO DEPLOY <sha>` in `docs/requests/DOM-TO-GAVRIEL.md`, with written end-to-end sign-off, a QA READY report and the 375/1280 px screenshots. Deploy needs QA READY + Risk & Review CLEAR + Dvir's fresh deploy yes naming the exact SHA.
- Pre-deploy (M22): read the loopback `/health/full` (`git_sha` and switches) and write them down; live is reported as `cbc0a810`. Tag the running image `avc:rollback-<live-sha>`.
- Post-deploy: `/health/full` `git_sha` equals the deployed SHA; home page renders; buy CTAs point to `/go/` in the server's own rendered HTML (not by opening `/go/`); no 5xx in logs.
- Rollback (M23): redeploy the previously live SHA (`cbc0a810` unless the pre-deploy read shows otherwise). Analytics changes are additive, so the old code ignores them.

## Owner Approvals Needed
- Part B fresh paid sample run (about $4-$5, ceiling about $4.88): approved by Dvir on `t2354s12332` (18 Dec 15:19 IST). If DOM requires Dvir's own 1-line confirmation in a DOM session for paid AI spend, it asks for it in `DOM-TO-GAVRIEL.md` and waits; Part A does not wait.
- Production deploy to `/opt/avc`: Dvir's fresh yes naming the final SHA, after QA READY and Risk CLEAR.
- Any VM env var change (for example `AVC_TRACK_INTERNAL`): Dvir's fresh OK on that exact change.
- Any privacy text change, if a new counted event needs one: Risk review and Dvir.


## DOM answer (18 Dec 2026)

**Part A built on `main`: `4a5936d8`, sign-off READY with the sample HIGH OPEN (`docs/qa/2026-12-18-4a5936d8.md`). Part B not run. No deploy.**

- **Built:** A1-A6 as written (details, copy diff and the M1-M23 table in the QA file). Acceptance 1-15 pass; 16 waits for Part B.
- **Conflicts and DOM's picks:**
  1. **A5 sits behind a new switch `AVC_FUNNEL` (off, needs `AVC_TRACK=1`).** Existing tests pin `/api/stats` byte for byte; the switch keeps every current reader and page byte-identical while off. Turning it on is a VM env change: Risk & Review, then Dvir's own OK naming `AVC_FUNNEL=1`.
  2. **Gemini sentence on the home page twice.** The CR keeps the sample caption and asks the hero preview to show the same fact (M3). The earlier "one caveat on `/`" (CR-avc-copy-gaps A6) counts the caption, which stays once; both sentences follow `AIVIS_GEMINI_MODE`.
  3. **Claims lint:** "rated" and "reviews" are linted on the home page only; the report's own customer questions ("highly rated dentists") and source types ("review site") use them as facts. Quotes from AI answers are never linted.
  4. **M18:** a Polar webhook 401 and 5xx on `/api/intake`, `/api/polar/webhook`, `/go/` and report pages have no alert in code today (`ALERT_GAPS`). Not added here: a 401 alert needs a rate limit first (anyone can post unsigned webhooks). Proposed as a follow-up CR.
- **Part B (paid sample run): not run, stopped at the money gate.** Paid AI spend is a money action; DOM runs it only on Dvir's own line typed in a DOM session (as for the Apify move), not on a relayed approval. The settings it would use are the live paid set from Gavriel's VM read of 16 Dec 17:58 IST: `AIVIS_ROUNDS=adaptive`, `AIVIS_PROMPTS=24`, confirm max 8, `AIVIS_GEMINI_MODE=memory`, no answer pool (projected $4.07, ceiling $4.88). Dvir's line must name: the AVC fresh public sample run, one run only, the $4.88 cap, those settings, and the target-choice rule below. **Target rule DOM proposes (no answer used):** trade dentist, city Raleigh, NC; from the US NPI register, active organisation records (entity type 2) with taxonomy General Practice Dentistry and a practice address in Raleigh, sorted by NPI number ascending; the first one with a practice name. DOM records the rule and the pick in this file before the run.
- **M16:** the read for Gavriel is in the QA file, section 5.

## DOM answer, Part B (18 Dec 2026 ~16:00 IST)
- **Dvir's own line came in a DOM session:** the paid sample run on the real customer settings (adaptive, 24 questions, Gemini memory), cap $4.88, one run only, no re-run for a nicer result.
- **Target fixed before the run** by the rule above (NPI register, Raleigh general dentists, active organisations, lowest NPI): NPI `1003852922`, `SMITH & TART, DDS, PA` (read 2026-12-18 13:55:52 UTC; 335 records, 188 eligible).
- **$0 dry run on the live set:** projected $4.07, hold line $4.15, cap $4.88: GO.
- **Who runs it:** Gavriel, on the VM in the live container (the AI keys exist only there), with the exact commands in `DOM-TO-GAVRIEL.md`. He returns `answers.json` and `order-log.json` to `CR-avc-redesign-analytics-v1-2026-12-18.assets/fresh-sample/`; DOM then builds the sample at $0.

## DOM answer, Part B run received (18 Dec 2026 ~16:20 IST)
- **The one approved run is done (Gavriel, `4b55f3f1`):** live settings as approved, 72/72 answers, 0 blank, real spend **$3.0064** (cap $4.88). Score **0**: the practice was named in none of the 72 answers (DOM checked the texts). DOM keeps this honest result; no re-run.
- **Sample build waits on one $0 step:** the register snapshot the run used was not saved and this cloud session cannot reach the NPI register. Gavriel saves it from the live container (command in `DOM-TO-GAVRIEL.md`), then DOM builds the sample at $0. The sample HIGH stays OPEN.

## DOM answer, sample built (18 Dec 2026 ~16:45 IST)
- **Built at $0 on `main`: `a9a6f2be`.** The public sample (HTML, PDF, PNG, hero preview, home caption) is rebuilt from the one approved run's stored answers and Gavriel's register snapshot (read 14:17:39 UTC, 574 entries), replayed through the real paid path on the live settings with no provider call. Score 0, 0 of 72, 161 other businesses, 92 confirmed in the register, 0 empty answers, 0 re-asks. The method note states the date, settings, counts and the pre-run target rule. The 4 Dec sample is archived (`site/archive/sample-2026-12-04-v3/`); pins, page pins and tests updated. Inputs saved in `engine/tests/fixtures/sample-2026-12-18/`.
- **QA: `docs/qa/2026-12-18-a9a6f2be.md`. The sample HIGH is CLOSED in this SHA.** READY TO DEPLOY `a9a6f2be` after Risk & Review CLEAR and Dvir's deploy yes naming the SHA.
- **Follow-up proposed (not built):** a few heading phrases are counted as businesses by the parser (for example "Dental Anxiety"); a paid-quality CR with golden cases.

