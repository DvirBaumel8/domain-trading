# CR: AVC paid-intake error must not say Preview mode: not connected

Status: FILED by Gavriel, 19 Dec 2026 ~09:12 IST, from DOM's critical sweep docs/qa/2026-12-19-critical-sweep.md (finding A1, P0) and DOM-TO-GAVRIEL.md 19 Dec. Build and QA only. No deploy.

Approvals and sources:
- Dvir asked on 19 Dec 2026 08:54 IST (t2397u, t2398u) for a critical quality sweep before a customer arrives, and for the team to fix what it finds rather than wait. This CR is a build on main only. Putting it on the live site still needs his deploy yes.
- Live check by Gavriel, 19 Dec 2026 ~09:09 IST: https://check.answertrackerai.com/thanks.html is 200 and line 24 still contains the text Preview mode: not connected.

## Goal (What & Why)
A buyer who has just paid and then mistypes an email, enters a non-US city, or hits a 400/429/500 on intake currently sees "Preview mode: not connected (...)". At the moment of payment that reads as if the order went nowhere. Show the server's own error, or a plain retry message, so a paying customer is not told the site is a preview.

## Scope & Constraints
- Change ai-visibility-check/site/thanks.html (around line 24): on an intake error, show the server's error text as it is. For a network failure with no server text, show "Could not send. Please try again, or contact support."
- Do not show the words "Preview mode" to a buyer after payment.
- Re-record the page pin in tests/fixtures/page_pins.json only if the test requires it.
- $0. No AI calls. No change to checkout, Polar, pricing, or other pages.
- Out of scope: deploy to /opt/avc; the other sweep findings (A2 styled 404, A4 privacy sentence, and the rest).

## Acceptance Tests
Offline, $0:
1. A test or page assertion shows the intake error path no longer contains "Preview mode: not connected".
2. With a mocked 400 {"error": "That email doesn't look right."}, the message shown is that server text.
3. With a mocked network failure, the message is "Could not send. Please try again, or contact support."
4. AVC tests and page pins pass.

## Feedback Loop
Weekly QA re-checks thanks.html so the preview wording cannot return on the paid intake path. Count only real outside buyers if an intake error is later logged; do not count our own tests.

## Go-Live Gate
Build on main only. DOM stops at READY TO DEPLOY <sha> with a QA report marked READY. Live deploy needs QA READY, Risk & Review CLEAR, and Dvir's deploy yes naming the SHA.

## Owner Approvals Needed
- None for the build.
- Production deploy of the fixed page: Dvir's yes naming the SHA, after QA READY and Risk CLEAR.

## DOM answer (19 Dec 2026)
**Built, READY TO DEPLOY `4fe768fd`.** QA: `docs/qa/2026-12-19-4fe768fd.md` (READY). No conflict with the founder rules.
- `site/thanks.html`: an intake error shows the server's `error` text; a network failure or an error with no text shows "Could not send. Please try again, or contact support." No "Preview mode" on the page. One addition (DOM's pick): a 200 answer without an `order_id` counts as a failure, so the page never says "Order undefined".
- Test `tests/test_thanks_intake_error.py` runs the page's own script under node with a fake fetch (400, 500, 429, HTML 502, network failure, success). The `thanks.html` pin is re-recorded. AVC suite: 1621 passed.
- The same SHA holds A1b (`app.js`, the free-check form). `4fe768fd` holds all AVC work on `main`: compare `/health/full` `git_sha` on `/opt/avc` first, since anything newer than the live build goes with it.
- Next: Risk & Review CLEAR, then Dvir's deploy yes naming `4fe768fd` for AVC.
