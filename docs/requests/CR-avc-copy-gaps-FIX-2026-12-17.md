# CR: AVC customer copy gaps A3, A6, A7 (FIX), 17 Dec 2026

Status: FIX from the 17 Dec gap audit (`/workspace/company/qa-team/gap-audit/2026-12-17.md`). In scope under the stabilization freeze (fixes only). Requested by Gavriel.
Build only. No deploy, publish or price change. The next deploy still needs the go-live gate and Dvir's yes.

## Goal (What & Why)
Customer pages promise things the checkout does not offer, or repeat themselves. Fix the wording so what a buyer reads matches what they get.

## Scope
1. **A3 (medium).** `sample-report.html` says "A paid report runs the AI assistants you choose", and `refunds.html` says "or the subset you chose". Checkout offers no choice: the paid report checks ChatGPT, Gemini and Claude. Remove "you choose" / "the subset you chose" and say the paid report checks ChatGPT, Gemini and Claude. Keep the refund meaning otherwise unchanged. Apply the same fix to the sample source under `docs/requests/assets/` if it is what generates the page.
2. **A6 (low).** Home page `index.html` shows the "Real sample report (run of 4 Dec 2026)…" caveat twice (around lines 44 and 59). Show it once.
3. **A7 (low).** City pages and `/ai-answers/*` pages have no contact email in the footer, while other pages do. Add the same footer contact (dvir.domains@gmail.com). On `/agency.html`, reword "unused reports do not expire into money" into plain English with the same meaning.

## Out of scope
- `/reserve` "$29 per client per month, kept for life" (A4): a pricing promise. Held until Dvir decides.
- The $149 vs $59 agency 1-pack pricing (A2): pricing decision for Dvir.
- Any price, Polar product, or listing change. The sample report content itself (Dvir: not now).

## Acceptance tests
- Offline grep of the built site: 0 matches for "assistants you choose" and "subset you chose".
- The 4 Dec caveat text appears exactly once in `index.html`.
- Every `/city*` and `/ai-answers/*` page footer contains the support email.
- Existing AVC tests and the QA sandbox stay green. $0 paid AI in tests.

## Feedback loop
The daily gap audit (`/workspace/company/qa-team/gap-audit/<date>.md`) rechecks these pages and marks each gap fixed or still open.

## Go-Live Gate
Changes reach customers only in a deploy with DOM end-to-end sign-off, a QA report marked READY, Risk clearance and Dvir's yes. Rollback is the currently live SHA.

## Owner approvals needed
Dvir's yes for the deploy that carries these fixes.
