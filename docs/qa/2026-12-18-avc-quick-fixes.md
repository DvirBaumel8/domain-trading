# QA 2026-12-18: AVC homepage & sample quick-fix pack

DOM's end-to-end sign-off for ONE commit, **`5a812986f0287f000d1e0e14cea67f79e046210a`** (`main`; it adds this file) for `CR-avc-homepage-sample-quick-fixes-2026-12-18.md` (Priority 2 of 3). Base: `origin/main` `a2f46efd` (holds the held `a9a6f2be` redesign + sample). Code only: nothing deployed to `/opt/avc`, no VM, env or `AVC_FUNNEL` change, no setup step for Dvir. The sample was rebuilt from the stored 18 Dec paid-settings answers: **no AI call, $0**.

**Verdict: READY. READY TO DEPLOY `5a812986` once Risk & Review gives CLEAR and Dvir gives his deploy yes naming it** (Go-Live Gate of the CR). It sits on the held `a9a6f2be` (with `4a5936d8`, `374befcd`, `bf7c516f`), so one deploy of `5a812986` ships them all. Re-checked on `main` after the merge: AVC `tests` 1610 passed, 2 skipped; `engine/tests` 722 passed.

## 1. What changed, per item
1. **Old screenshot removed.** `site/index.html` `#sample` keeps the caption and "See the sample report" link, no `<img>`. `build_sample.py` no longer has `--png`, the PNG code or the `png_width`/`png_height` pins. Nothing referred to `site/assets/sample-report.png` any more, so it is deleted (the copy in `docs/requests/assets/avc-sample-2026-12-18/` stays as an old screenshot). CSS: `.sample img` rule gone, `.sample p` max 760 px.
2. **"What arrives & when"** inside the $149 price card, above the buy button (`discovery.arrives_html`): web report on a private page (HTML) plus the same report as a PDF; a prioritized fix list with evidence grade and effort; "Delivered within 2 business days after payment and completed intake." (`DELIVERY_TIMING`, the exact words of `thanks.html`; the old one-line delivery sentence of the card moved into the block, so the timing appears once). $149, refund link, "Secure checkout by Polar" and "No ranking guarantees." unchanged; `data-pay="payLinkCheck"` still directly before `href`.
3. **Sample-only third person.** `report_parts.third_person` (one table of phrase rules) runs only when `render(sample=True)` / `report_pdf.build(sample=True)`; text inside “...” (questions and AI answers, quoted as asked) is never touched. Covers summary, engines line, per-engine "Named this practice", cited-pages line, "Not this practice.", "Could not confirm; check these by hand", fixes, evidence lines, refund line (PDF), method/confirmation/pool lines. The run note now says a paid report asks "about the business that ordered it". Paid and agency reports: **byte-identical** to `a2f46efd` for all 5 golden cases (HTML and PDF hashes pinned in `engine/tests/test_quick_fixes_1218.py`).
4. **Verdict:** "Rarely named: AI assistants named this practice in 0 of the 72 answers we counted." (HTML, PDF, hero); the summary starts "This practice scores 0 out of 100...".
5. **Score framing** under the verdict (HTML, PDF and hero preview): "The score measures how often AI named this practice, not how good it is. The report shows who AI names instead and lists the concrete fixes, each with its evidence grade; no fix promises a ranking." Score still 0/100. The no-proof sentence stays, in the sample's third person: "No fix below has a proven, stable effect on whether AI names this practice; ..." (conflict between items 3 and 5 resolved by DOM: same sentence, same meaning, no "you"; paid reports keep it word for word).
6. **FAQ:** "A report on a private web page and the same report as a PDF (its length depends on the run): ..."; no page number left. The test fails if a page count comes back that does not match the sample PDF.
7. **Polish.**
   - "Dental Anxiety": fixed at the source, `parse.drop_question_phrases`, called in `audit.run_audit` and `audit.result_from_saved`: an **unverified** "name" that is a whole phrase of the run's own questions is not a business (a register match is always kept; the drop is counted in `dropped`). It applies to every report; it changes none of the 5 golden paid/agency reports and no engine pin.
   - Fragment quotes: an anonymized report keeps only quotes that read as a sentence (`report_parts.readable_quote`: starts with a capital, digit or quote mark, not with a credential such as DDS/PLLC). Practice C now reads "no reason was given in the answers". Nothing rewritten or invented. Paid reports unchanged (the name is printed there, so the line reads correctly).
   - Questions paragraph: the sample says "This practice appears for none of the 24 questions." (HTML and PDF); the cards/table carry the rest. **Paid reports keep the full "You appear for / You never appear for" line** (DOM's call: goldens unchanged; proposed as a later paid-report CR).

## 2. Count changes (deliberate, consistent everywhere)
| Number | Before | After | Where |
|---|---|---|---|
| Other businesses named | 161 | **160** | KPI tile, summary, findings ("160 other businesses were named"), table header "Top 6 of 160", pins, HTML, PDF |
| Confirmed in the register | 92 of 161 | **92 of 160** | KPI, HTML, PDF |
| Could not confirm | 69 of the 161 | **68 of the 160** | HTML (chips, "Show all 68 names"), PDF |
| Sample PDF pages | 7 | **6** | the one-line question summary is shorter; the FAQ carries no page number |
Unchanged: score 0, 72 answers (0 empty), 0/72 named, 24 questions, 0 re-asks. The hero preview shows no other-business count. A paid report of the same 18 Dec run would also say 160 (the filter is in the engine).

## 3. Results (observed in this container)
- `python3 ai-visibility-check/scripts/build_sample.py`: reruns cleanly; HTML, PDF, `index.html` preview and pins byte-identical on a second run. `record_pins.py --check`: up to date (re-recorded: `/`, `/index.html`, `/faq.html`, `/for/plumbers*`, `/assets/style.css`, `/sample-report.html`, `/sample-report.pdf`).
- **Suites** (as `avc-tests.yml`, `--disable-socket --allow-hosts=127.0.0.1,localhost`): AVC `tests` **1610 passed, 2 skipped** (base 1598 + 2 skipped); `engine/tests` **722 passed** (base 712); opslog OK; `ruff` clean. `npm run check-state` OK.
- New tests: `ai-visibility-check/tests/test_quick_fixes_1218.py` (13: acceptance 1-4, 6-8), `engine/tests/test_quick_fixes_1218.py` (10: acceptance 5 golden hashes and "you" kept, third-person rules, readable quotes, question-phrase filter). `test_sample_raleigh.py`: PNG tests replaced by `test_home_has_no_full_page_picture`.
- Changed tests (the sample wording changed on purpose): `test_round1_quality` (appear line read from a paid render; sample one-liner), `test_register_c5` (both headings), `test_sample_fixes`, `test_redesign_v1` (sample verdict, score line, third-person no-proof), `test_round2_minor_fixes` (FAQ, "This practice scores"), `test_cost_cut_copy` (no PNG), `test_home_redesign` (price card holds a nested div), `test_surface_fixes_1217` (dead PNG branch).
- **Guardrails:** `test_predeploy_go.CheckoutGuardrail` (every buy CTA `/go/payLinkCheck`, no raw `buy.polar.sh` with `AVC_TRACK=1`) green; the 4 sample disclosures, Gemini caption, partial notice, evidence grade + effort (no impact), claims lint green; 4 Dec archives still 404 and unlisted.
- **QA sandbox** (`bash qa/run.sh`): **87 of 87 pass**, 0 regressions, `net.log` 307 entries, 0 refused or unexpected, $0.

## 4. Screenshots (`docs/requests/assets/avc-quick-fixes-2026-12-18/`)
Playwright Chromium, deviceScaleFactor 1, served by `server.H` locally (`AIVIS_GEMINI_MODE=memory`, no support address). "before" from `a2f46efd`, "after" from this commit. Page width equals the viewport at both sizes (no sideways scroll). PDF pages rendered with `pdftoppm` at 375 and 1280 px wide.
- `before-/after-home-{375,1280}.png`
- `before-/after-sample-{375,1280}.png`, `before-/after-sample-questions-{375,1280}.png`
- `before-/after-pdf-p1-{375,1280}.png`, `before-/after-pdf-questions-{375,1280}.png` (the questions start on page 2)

## 5. Open items
1. **Deploy:** push, `READY TO DEPLOY <sha>` in `DOM-TO-GAVRIEL.md`, Risk & Review CLEAR, then Dvir's fresh deploy yes naming the SHA; pre-deploy `/health/full` read and `avc:rollback-<live-sha>` tag (live last read `cbc0a810`). This build stops before the push.
2. **Paid report follow-up (proposal, not built):** the paid "You appear for / You never appear for" line repeats the question table; DOM proposes the same one-liner for paid reports in a later CR (changes the goldens on purpose).
3. Other heading phrases that are not question phrases ("Implants & Complex Restorative Work") are still counted as names; a parser CR with golden cases remains open from `docs/qa/2026-12-18-a9a6f2be.md` item 2.
4. Weekly QA: re-check the sample's third person, no fragment quotes, and FAQ/PDF consistency (covered by the new tests).
