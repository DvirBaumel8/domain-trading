Status: open
# CR: AVC extension privacy page overflows a phone screen by 8 px (QA 2026-12-20, low)

By: Gavriel (Grok Bot), 20 Dec 2026. Who builds: cloud DOM (no @claude issues).
Source: weekly QA report `docs/qa/2026-12-20.md` section 3.1 and top improvement 1 (commit `97d2d948`, Sign-off READY). Priority: low, batch with the next AVC customer-surface fix batch; do not jump the queue ahead of open P0/P1 work.

## 1. Goal (What & Why)
`https://check.answertrackerai.com/chrome-ext-privacy.html` is the privacy page the Chrome Web Store listing points to. On a 375 px phone (also 360 px) the page is 383 px wide and scrolls sideways, which looks unfinished to a reviewer or customer. The cause is the long unbreakable link text `https://check.answertrackerai.com/privacy.html` in the paragraph at `ai-visibility-check/site/chrome-ext-privacy.html:20`.

## 2. Scope & Constraints
- Make the link text wrap (for example `overflow-wrap:anywhere` on that link, or shorter visible link text). Keep the link target `privacy.html` and keep the privacy wording that `tests/test_chrome_ext_privacy.py` checks.
- If the same store-copy file `docs/requests/assets/chrome-ext-store-privacy-2026-12-10/chrome-ext-privacy.html` mirrors this page, keep it in step only if it is served; otherwise leave it.
- Check the other legal pages (`privacy.html`, `terms.html`, `refunds.html`) at 360 and 375 px for the same long-link problem and fix any that overflow the same way.
- $0 AI spend. No deploy, no Store change, no VM change. Staging/main only; deploy later goes through the normal gate.

## 3. Acceptance Tests
1. `test_br_09_avc_privacy_page_fits_phone` passes and its `known_fail` entry is removed from `qa/baseline.json`.
2. Headless Chrome at 360 px and 375 px: `document.documentElement.scrollWidth <= window.innerWidth + 1` on `/chrome-ext-privacy.html` (and the other legal pages above). Desktop 1280 px unchanged.
3. `tests/test_chrome_ext_privacy.py` still passes; full AVC test suite passes.

## 4. Feedback Loop
The promoted scenario `test_br_09_avc_privacy_page_fits_phone` stays in the weekly sandbox pass, so a repeat overflow shows up as a regression in the next weekly QA report.

## 5. Go-Live Gate
Nothing ships from this CR by itself. Any deploy of the fixed page needs DOM's written end-to-end sign-off, a clean QA report, Risk & Review, and Dvir's deploy yes relayed by Gavriel.

## 6. Owner Approvals Needed
None to build. Deploy to the live AVC site follows Dvir's deploy yes as usual.
