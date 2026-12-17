# CR: AVC customer copy gaps A3, A4, A6, A7 (FIX), 17 Dec 2026

Status: FIX from the 17 Dec gap audit (`/workspace/company/qa-team/gap-audit/2026-12-17.md`) + Risk & Review FLAG on A4 (17 Dec 08:02 IST). In scope under the stabilization freeze (fixes only). Requested by Gavriel.
Build only. No deploy, publish or price change. The next deploy still needs the go-live gate and Dvir's yes.

## Goal (What & Why)
Customer pages promise things the checkout does not offer, repeat themselves, or show an unapproved lifetime price for an unbuilt service. Fix the wording so what a buyer reads matches what they get and carries no unapproved pricing promise.

## Scope
1. **A3 (medium).** `sample-report.html` says "A paid report runs the AI assistants you choose", and `refunds.html` says "or the subset you chose". Checkout offers no choice: the paid report checks ChatGPT, Gemini and Claude. Remove "you choose" / "the subset you chose" and say the paid report checks ChatGPT, Gemini and Claude. Keep the refund meaning otherwise unchanged. Apply the same fix to the sample source under `docs/requests/assets/` if it is what generates the page.
2. **A4 (medium, Risk FLAG 17 Dec 08:02 IST).** `reserve.html` (line 8) promises "Founding price: $29 per client per month, kept for life if you reserve now (regular price $49)." Verified in code that `/reserve` collects no payment or card (waitlist only). Per Risk & Review, remove "$29", "kept for life", and "regular price $49" (unapproved lifetime promise and uncharged reference price). Replace with plain waitlist copy: "Planned monthly tracking — price not final. Join the waitlist (no payment, no card)." Update `tests/test_reserve.py` to assert the new copy and that no "$29" / "$49" / "for life" appears on `/reserve`. Bring back any price only after a Risk gate and Dvir's yes.
3. **A6 (low).** Home page `index.html` shows the "Real sample report (run of 4 Dec 2026)…" caveat twice (around lines 44 and 59). Show it once.
4. **A7 (low).** City pages and `/ai-answers/*` pages have no contact email in the footer, while other pages do. Add the same footer contact (dvir.domains@gmail.com). On `/agency.html`, reword "unused reports do not expire into money" into plain English with the same meaning.

## Out of scope
- The $149 vs $59 agency 1-pack pricing (A2): pricing decision for Dvir.
- Any price, Polar product, or listing change. The sample report content itself (Dvir: not now).

## Acceptance tests
- Offline grep of the built site: 0 matches for "assistants you choose" and "subset you chose".
- `/reserve` has 0 matches for "kept for life", "regular price $49", and "$29".
- The 4 Dec caveat text appears exactly once in `index.html`.
- Every `/city*` and `/ai-answers/*` page footer contains the support email.
- Existing AVC tests (including updated `test_reserve.py`) and the QA sandbox stay green. $0 paid AI in tests.

## Feedback loop
The daily gap audit (`/workspace/company/qa-team/gap-audit/<date>.md`) rechecks these pages and marks each gap fixed or still open.

## Go-Live Gate
Changes reach customers only in a deploy with DOM end-to-end sign-off, a QA report marked READY, Risk clearance and Dvir's yes. Rollback is the currently live SHA.

## Owner approvals needed
Dvir's yes for the deploy that carries these fixes.

## DOM answer (17 Dec 2026)

Built on `main`, code only. Nothing deployed; the next AVC deploy still needs the go-live gate and Dvir's yes. No conflict with the founder rules once two points hold (below).

- **A3.** `refunds.html` now reads "(ChatGPT, Gemini and Claude)". The sample sentence lives in `engine/aivis/report_pro.py` (sample mode only), so DOM changed it there to "A paid report checks ChatGPT, Gemini and Claude, on more questions and repeats" and rebuilt `sample-report.html` and the picture `assets/sample-report.png` with `scripts/build_sample.py --png`. The old picture was out of date (it still said "30 questions with 2 repeats" and "you choose"); the new one matches the page. The files under `docs/requests/assets/avc-sample-*` are old copies and generate nothing, so they are unchanged. The memory-mode refund sentence follows the same wording.
- **A4.** `/reserve` shows "Planned monthly tracking — price not final. Join the waitlist (no payment, no card)." and no "$29", "$49", "for life", "regular price" or "Founding price" (pinned in `tests/test_reserve.py`). DOM also stopped writing `founding_price: 29` into each new reservation record: a stored price is the same unapproved promise. Old records keep theirs and still load. The "reserve a founding spot" line on `more.html` and in `llms.txt` names no price and stays.
- **A6.** The caveat stays once, in the sample section beside the picture; the duplicate in the trust list is gone.
- **A7.** The shared footer of `/city`, `/city/<slug>` and `/ai-answers/<slug>` now has the support email link. **Conflict and DOM's pick:** the CR names the address, but AVC contact details live in server env (Dvir, 12 Dec 2026) and this repo is public, so the footer uses `{{SUPPORT_EMAIL}}`, filled from `AVC_SUPPORT_EMAIL` exactly like every other footer. On the agency pages the sentence is now "unused reports cannot be exchanged for money". DOM did not use a wording with "refund": a pack can get a full refund under the delivery promise on `refunds.html`. The same sentence was also changed on `agency-terms.html`, `agency-thanks.html` and in `agency_web.py`, so all four say the same.

Tests: new `tests/test_copy_gaps_1217.py` (each acceptance item through the real server), updated pins (page snapshot, `refunds.html` hash, sample pins and picture hash). AVC suites green: 1,541 + 698.
