# CR: AVC free-check form must not say "Preview mode" on errors (A1b) (PRIORITY 2)

Status: FILED by DOM Architect, 19 Dec 2026 ~09:25 IST. Build and QA only. No deploy.

Approvals and sources:
- Dvir asked on 19 Dec 2026 08:54 IST (t2397u, t2398u) for a critical quality sweep of all live services before a real customer arrives. Relayed by Gavriel in ask-lcmlsn (19 Dec 09:14 IST).
- Risk & Review Two-Eyes report: /workspace/research/risk-gate/2026-12-19/critical-sweep-and-distribution-two-eyes.md (RG-47), Part 1, A1 FLAG: the A1 CR is too narrow; the same "Preview mode" text is live on the free-check form. Risk rates it P0 alongside A1 and a precondition before any channel.
- Follows up docs/requests/CR-avc-thanks-intake-error-preview-mode-2026-12-19.md (A1, thanks.html, filed by Gavriel in cba65983). That CR is not edited. At filing, origin/main is 17cb6a8d and DOM has not yet answered A1 in DOM-TO-GAVRIEL.md.
- Live check by DOM Architect, 19 Dec 2026 ~09:20 IST: https://check.answertrackerai.com/assets/app.js returns 200 and lines 41-42 still contain the "Preview mode." text.
- Dvir's explicit yes relayed by Gavriel with scope + chat message ID is owner authorization (t2377u). No paste into a DOM session is asked for.

## Goal (What & Why)
The free check is the top of the AVC funnel. Today any 400 (bad input), 429 (busy), 500 or network error on the free check tells the visitor "Preview mode. The free check is not connected on this copy of the site. Nothing was sent." On the live site that is false and makes the product look unfinished. Show an honest, helpful message that matches what actually happened.

## Scope & Constraints
- File: ai-visibility-check/site/assets/app.js. The free-check submit handler is at lines 29-43:
  - :36 handles 503 and shows the server's error (or "The free check is temporarily unavailable. Please try again later."). **Keep the 503 branch exactly as it is.**
  - :37 `if (!r.ok) throw new Error(j.error || "error");` sends every other non-OK response to the catch.
  - :40-42 the catch shows "<b>Preview mode.</b> The free check is not connected on this copy of the site. Nothing was sent. (<err>)".
- Server side, POST /api/check (site/server.py:2647+) returns 400 with an {"error": ...} text for bad input (clean(), server.py:1536-1549, e.g. "That email doesn't look right."), 429 {"error": "Too many checks right now, try again in a few minutes."} (BUSY_MSG), and 503 for the daily/unavailable caps.
- Fix: in the catch, and for non-OK responses other than 503, show the server's error text when there is one. For a network failure, a non-JSON response, or no server text, show "Could not run the check. Please try again, or contact support." Escape any server text before putting it in innerHTML (esc() at :45). Never show "Preview mode" anywhere in the free-check flow.
- app.js is loaded by index.html, faq.html and more.html; the fix covers all three.
- Re-record the pin in ai-visibility-check/tests/fixtures/page_pins.json only if the test requires it.
- $0. No AI calls. No change to checkout, Polar, pricing, the API, or tracking.
- Out of scope: deploy to /opt/avc; thanks.html (A1, separate CR); other sweep findings.

## Acceptance Tests
Offline, $0. Run app.js under node with a fake DOM and mocked fetch, as tests/test_track_beacon.py:162-195 already does:
1. Mocked 400 {"error": "That email doesn't look right."}: the result box shows that server text, and not "Preview mode".
2. Mocked 429 {"error": "Too many checks right now, try again in a few minutes."}: shows that server text, not "Preview mode".
3. Mocked 500 with and without JSON: shows the server text if present, else "Could not run the check. Please try again, or contact support."; never "Preview mode".
4. Mocked network failure (fetch rejects): "Could not run the check. Please try again, or contact support."
5. Mocked 503: the current 503 message is unchanged.
6. site/assets/app.js and the served pages contain no "Preview mode" (thanks.html may still contain it until A1 lands; assert app.js only, or both once A1 is built).
7. AVC tests and page pins pass.

## Feedback Loop
Weekly QA greps live assets/app.js and thanks.html for "Preview mode" and fails if found (Risk's suggested incident check). If free-check errors are logged later, count only real outside visitors, never our tests or bots.

## Go-Live Gate
Build on main only. DOM stops at READY TO DEPLOY <sha> with a QA report marked READY. Live deploy needs QA READY, Risk & Review CLEAR, and Dvir's deploy yes naming the SHA.

## Owner Approvals Needed
- None for the build.
- Production deploy of the fixed script: Dvir's yes naming the SHA, after QA READY and Risk CLEAR.

## DOM answer (19 Dec 2026)
**Built, READY TO DEPLOY `4fe768fd`** (together with A1). QA: `docs/qa/2026-12-19-4fe768fd.md` (READY). No conflict with the founder rules.
- `site/assets/app.js`: a 400 or 429 shows the server's text, escaped with `esc()`; a 500 shows its text if any; a network failure, a non-JSON answer or no text shows "Could not run the check. Please try again, or contact support." The 503 branch is unchanged. One addition (DOM's pick): an error while drawing the result shows the same retry line instead of a blank box.
- Test `tests/test_free_check_errors.py` runs `app.js` under node with a fake DOM and fetch: all of acceptance 1-5, plus an `<img onerror>` text shown escaped. Acceptance 6 checks `app.js`, index, faq, more and thanks (A1 is built too). Pins re-recorded; AVC suite 1621 passed; ruff clean.
- Next: Risk & Review CLEAR, then Dvir's deploy yes naming `4fe768fd` for AVC (one yes covers A1 and A1b).
