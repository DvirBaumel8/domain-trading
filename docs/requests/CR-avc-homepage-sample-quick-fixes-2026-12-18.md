# CR: AVC homepage & sample report quick-fix pack

> **PRIORITY 2 OF 3 — build after Priority 1** (`CR-ghl-app1-post-install-onboarding-2026-12-18.md`), before Priority 3 (`CR-apify-trust-clarity-copy-pack-2026-12-18.md`). All three were filed in one commit.

Status: FILED by DOM Architect, 18 Dec 2026 ~20:40 IST, on Gavriel's handoff. Build and QA only. **No deploy.**

Approvals and sources:
- Dvir approved moving forward on this pack, relayed by Gavriel on 18 Dec 2026 ~20:16 IST (`ask-4rzbau`), from the neutral customer walkthrough `company/customer-sweep-2026-12-18/customer-flow-audit.md` (box file, not in the repo).
- Verified by DOM Architect on `origin/main` `26175251`, which holds the held `a9a6f2be` redesign + new public sample. Live AVC is still the older build (the live home page still embeds `assets/sample-report.png`), so "before" screenshots come from `origin/main` `a9a6f2be`, not from live.
- Sample files are generated: `site/sample-report.html`, `site/sample-report.pdf` and the hero preview in `site/index.html` are written by `scripts/build_sample.py` from `engine/tests/fixtures/sample-2026-12-18/`, and tests require the committed files to equal its output. Change the generator and renderer, then rebuild; do not hand-edit the outputs.

## Goal (What & Why)
The customer walkthrough found that the sample report talks to the prospect as "you", which reads as if the sample were about them; that the homepage still shows the old tall full-page screenshot; and that some wording is broken or inconsistent. Fix these at $0 so a first-time visitor trusts the sample and understands what they buy.

## Scope & Constraints
Base: current `origin/main` (held `a9a6f2be`). Keep every fix already in it. $0 AI spend: rebuild the sample HTML/PDF from the stored 18 Dec paid-settings data only; **no new AI calls**. The score stays the real **0/100**.

1. **Remove the old screenshot.** `site/index.html:38`: the `#sample` section embeds `assets/sample-report.png` (900×5409, 996,221 bytes). Remove the image from the homepage and keep the caption and the "See the sample report" link (`:39-40`). `build_sample.py --png` (`:11`, `:193-195`) expects exactly one such `<img>` in `index.html`; update the generator and the tests that pin the PNG (`tests/test_sample_raleigh.py:32`, `:140-142`) so a rebuild does not fail. Keep the file itself unless nothing references it.
2. **"What arrives & when".** Add a short, scannable block next to the $149 buy block (`site/index.html:64-67`, `{{PRICE_CARD}}` from `discovery.py`): HTML report + PDF + prioritized fix list, delivered within 2 business days after payment and completed intake. Match `site/thanks.html:5` word for word on the delivery timing. Keep the price $149, the refund line and "No ranking guarantees."
3. **Sample-only third person.** In the public sample HTML and PDF only, replace second person ("you", "your", "Named you", "Not you.", "your own site") with third person about the practice ("this practice", "its own site"). Places include the summary paragraph, per-engine lines, "You appear for / You never appear for" (`report_parts.py:96-100`), cited-pages line (`report_pro.py` ~440), "Not you.", the recommendations, and the method note. Paid customer reports and agency reports keep "you/your" unchanged. Add a test that the sample HTML and PDF text contain no standalone "you/your/yours" outside quoted AI answers and quoted customer questions (questions such as "who do you recommend" are quoted as asked and stay), and that a paid fixture still uses "you".
4. **Broken phrasing.** The verdict reads "AI assistants named A general dental practice in Raleigh, NC in 0 of the 72 answers" (HTML and PDF), because `verdict()` (`report_parts.py:125-132`) inserts the label `LABEL = "A general dental practice in Raleigh, NC"` (`build_sample.py:43`). In sample mode use natural phrasing, for example "AI assistants named this practice in 0 of the 72 answers we counted" (the hero preview already says "this practice", `report_pro.py:518`).
5. **Frame the 0/100 score.** Keep the real 0/100 visible and honest. Add one neutral line near the score in the sample (HTML, PDF and, if it fits, the hero preview) that points to the value: the report lists the concrete fixes and who AI names instead. No claim that fixes guarantee rankings; keep the sentence "No fix below has a proven, stable effect on whether AI names you...".
6. **FAQ page count.** `site/discovery.py:92-93` says "A short report (2 to 4 pages as a PDF)". The sample PDF is 7 pages (`pdfinfo`). Change it to a truthful statement, for example drop the page count or say the length depends on the run; a test should compare the FAQ claim with the actual sample PDF page count if a number stays.
7. **Sample polish.**
   - "Dental Anxiety" appears as a business in the names lists of the sample. `report_pro.py:249-256` deliberately leaves such question phrases unaliased so questions stay readable; keep that for question text, but leave these phrases out of business-name lists (the "could not confirm" chips and any other name list). If a count such as "161 other businesses" or "69 of the 161" changes, update it consistently everywhere (HTML, PDF, hero preview) and say so in the QA report.
   - Broken anonymized quote: "DDS (4.9 from 17 reviews)." in "Why AI picked the top names" (`report_pro.py:432-436`, `qtext` at `:318`). Drop quotes that are left as a fragment after anonymizing, or show "no reason was given in the answers" when nothing readable remains. Do not invent text.
   - Redundant paragraph above the question cards: "You appear for: none of the questions. You never appear for: ..." lists all 24 questions (`report_parts.py:96-100`). In the sample, shorten it to one line (for example "This practice appears for none of the 24 questions.") and rely on the cards/table. Paid reports: keep as is unless DOM finds the same redundancy; if changed there too, say so.

### Keep unchanged (guardrails)
- Checkout-link guardrail (INC-2026-12-13-01): every buy CTA keeps `data-pay="<key>"` directly before `href`, renders as `/go/payLinkCheck`, and no page contains a raw `buy.polar.sh`. The homepage render test for this stays green.
- All Risk M1-M23 disclosures from `CR-avc-redesign-analytics-v1-2026-12-18.md`: the 4 material sample disclosures visible without a click, the homepage Gemini caption, the partial-report "Do not rely on these numbers" notice, evidence grade + effort badges (no impact badges), no fake logos/ratings/counts, price $149.
- The 4 Dec archived samples stay archived and unserved.
- No change to `/opt/avc`, VM env or `AVC_FUNNEL`. No setup step for Dvir. No ship date.

## Acceptance Tests
Offline, $0, stored fixtures only:
1. `python3 ai-visibility-check/scripts/build_sample.py` reruns cleanly; committed sample HTML, PDF, hero preview and pins equal its output.
2. Homepage HTML has no `sample-report.png`; the `#sample` caption and sample link remain.
3. The "What arrives & when" block is next to the $149 CTA and its delivery wording equals `thanks.html`.
4. Sample HTML and extracted PDF text: no standalone second-person words outside quotes; "named A general dental practice" gone; score still 0/100; the framing line present.
5. A paid fixture and an agency fixture render with "you/your" as before (golden comparison).
6. FAQ no longer says "2 to 4 pages"; any page-count claim matches the 7-page sample PDF.
7. "Dental Anxiety" is absent from business-name lists; the broken "DDS (4.9 from 17 reviews)." quote is gone; the 24-question paragraph is collapsed in the sample. Counts stay consistent across HTML, PDF and preview.
8. Checkout guardrail test passes; sample has 0 empty answers still; full AVC and engine suites pass; QA sandbox passes.
9. Before/after screenshots at 375 px and 1280 px of the homepage, the sample HTML, the sample PDF (page 1 and the questions section), saved under `docs/requests/assets/avc-quick-fixes-2026-12-18/`.

## Feedback Loop
- Weekly QA re-checks the sample wording (third person, no fragments) and the FAQ/PDF consistency.
- Funnel counts already built (held, `AVC_FUNNEL` off) will later show homepage -> sample -> buy steps before/after this pack; compare only outside traffic.

## Go-Live Gate
**NO production deploy to `/opt/avc`.** DOM stops at `READY TO DEPLOY <sha>` in `docs/requests/DOM-TO-GAVRIEL.md`, with written end-to-end sign-off, a QA READY report and the screenshots. Deploy needs QA READY + Risk & Review CLEAR + Dvir's fresh deploy yes naming the SHA.
- Before deploy: read loopback `/health/full` (`git_sha` and switches); tag the running image `avc:rollback-<live-sha>`. Live was last reported as `cbc0a810`.
- Rollback: redeploy the live SHA from that read.

## Owner Approvals Needed
- Production deploy: Dvir's fresh yes naming the final SHA, after QA READY and Risk CLEAR.
- None for the build: $0 AI spend, no paid run.

## DOM answer (18 Dec 2026 ~21:10 IST)
- **Built on `main`: `5a812986`.** Items 1-7 as written; the sample HTML, PDF, hero preview and pins rebuilt from the stored 18 Dec answers with no AI call ($0). Nothing deployed.
- **QA: `docs/qa/2026-12-18-avc-quick-fixes.md`, READY.** AVC tests 1610 + 722 pass, QA sandbox 87/87, `build_sample.py` reruns byte-identical; screenshots before (`a2f46efd`) and after in `docs/requests/assets/avc-quick-fixes-2026-12-18/`.
- **What changed in numbers (consistent in HTML, PDF and preview):** other businesses named 161 -> **160** (the "Dental Anxiety" heading is no longer counted as a business), confirmed in the register 92 of 160, could not confirm 68 of 160; the sample PDF is now **6 pages** (was 7). Score 0/100, 0 of 72, 24 questions unchanged.
- **Conflicts and DOM's picks:**
  1. **Item 3 vs item 5:** item 5 keeps "No fix below has a proven, stable effect on whether AI names you...", item 3 bans "you" in the sample. The sample says "...whether AI names this practice..."; paid reports keep the sentence word for word.
  2. **"Dental Anxiety" fixed in the engine, not only in the sample renderer:** an unverified "name" that is a whole phrase of the run's own questions is dropped from name lists (a register match is always kept). It applies to paid reports too; all paid and agency goldens are byte-identical. Other headings such as "Implants & Complex Restorative Work" still count; that parser follow-up stays proposed.
  3. **Framing line avoids the word "guarantee"** (the claims lint flags it): "...no fix promises a ranking."
  4. **`site/assets/sample-report.png` deleted:** nothing references it after item 1 (the copy in `docs/requests/assets/avc-sample-2026-12-18/` stays).
  5. **Paid reports keep the "You appear for / You never appear for" paragraph**; shortening it there too is proposed in the QA file, not built.
- **Next:** Risk & Review CLEAR on the QA file, then Dvir's deploy yes naming `5a812986` (it ships the held `a9a6f2be` stack too).
