# CR: HighLevel App 1 (AI Visibility Tracker) post-install next-steps page + App 2 readiness note

> **PRIORITY 1 OF 3 — URGENT, BUILD & QA FIRST.** Build and QA this CR before Priority 2 (`CR-avc-homepage-sample-quick-fixes-2026-12-18.md`) and Priority 3 (`CR-apify-trust-clarity-copy-pack-2026-12-18.md`), filed in the same commit.

Status: FILED by DOM Architect, 18 Dec 2026 ~20:40 IST, on Gavriel's handoff. Build and QA only. **No deploy, no Marketplace resubmit.**

Approvals and sources:
- **Dvir approved this as #1 URGENT priority** ("כן כן דחוף זה הכי חשוב !"), relayed by Gavriel on 18 Dec 2026 ~20:16 IST (`ask-4rzbau`).
- **Trigger:** the HighLevel Marketplace Team disapproved `AI Visibility Tracker` on 18 Dec 2026 16:05 IST for one reason: *"After installing the redirect URL just give a success response without showing the next steps."*
- Verified by DOM Architect on `origin/main` `26175251` and on the live host, 18 Dec 2026 ~20:30 IST. No earlier CR covers this page.

## Goal (What & Why)
After install, HighLevel sends the installer to our redirect URL, and today that ends on a bare JSON line. The reviewer refused the app for exactly that. Replace it with a clean, mobile-friendly HTML page that confirms the install and tells the installer what to do next, so the app can be resubmitted.

## Scope & Constraints

### What the code does today (verified)
- `ghl-app/oauth.py:30` `SUCCESS_PATH = "/oauth/success"`.
- `ghl-app/oauth.py:167-185` `handle_callback` (`GET /oauth/callback?code=`): exchanges the code, saves the install (one location, or every installed location on a company install), then returns `302` with `Location: /oauth/success` (`:185`).
- `ghl-app/oauth.py:188-189` `handle_success` returns `200` and the JSON dict `{"ok": true, "message": "AI Visibility Tracker is installed. You can close this window."}`. A dict is sent as `application/json` (`libs/py/ghl_common/http.py:41-42`).
- Live check, `curl https://answertrackerai.com/oauth/success`: `200 application/json` with that exact JSON. This is the response the reviewer saw.
- Routes that exist: `GET /` -> `302 /support` (`legal.py:179-180`), `GET /privacy`, `GET /terms`, `GET /support` (`legal.py:183-187`); the in-app page `GET /page` (`page.py:595-604`); `POST /webhooks/ghl`.
- Existing tests that touch the page: `ghl-app/tests/test_oauth.py:134` (callback 302 target, and `handle_success` status 200), `test_oauth.py:292` (route set), `test_whitelabel.py:146` (public routes incl. `/oauth/success`, checks headers and banned words).

### What to build
Make `GET /oauth/success` return an HTML page (use the `page.Html` response type, as `legal.py` does, with the same security headers: nosniff, CSP, no-store). Keep the `302` from the callback and the path `/oauth/success` unchanged. Keep error responses of the callback as they are.
1. **Confirmation:** a clear line that AI Visibility Tracker is installed for their HighLevel account. For a company install that covers several business accounts, one generic confirmation is enough; do not list locations.
2. **Next steps**, matching the real app behaviour below. Use only these facts:
   - Open the app from the menu of the business account (sub-account). The app page is shown by HighLevel inside that account; `listing/LISTING.md` setup steps 3-5 use this wording. The app shows "Open this page from inside your CRM account." when opened outside HighLevel (`page.py` `NOT_IN_HL`), so the next-steps page must not link to `/page` as a way in.
   - The page shows the business name and city (`page.py` `_business_line`). The user cannot edit them in the app, so say "review", never "edit your business details".
   - Questions: the app shows the tracked questions; the user can edit them (one per line, up to the plan limit) and press **Save prompts** (`page.py` "Edit prompts"). If no defaults can be built (no category or city on file), the list can be empty, and Run now then says "Save at least one prompt first."
   - **Run now** starts a check; it is available once per day (UTC) while usage is within limits (`page.py` editor text and `RUN_MESSAGES`).
   - Scheduled runs: the scheduler runs every 5 minutes (`deploy/scheduler/ghl-tick.timer`) and gives each install one first ("install") run, then Pro/trial weekly and Free every 2 weeks (`runs.py:6`, `:384`, `tiers.py`). So say the first check runs automatically soon after install, not "instantly".
   - Plan facts only if shown: every new install gets a 14-day trial of Pro features, then the Free plan unless Pro is chosen (`LISTING.md` Costs). Optional.
3. **Links:** Support `/support`, Privacy `/privacy`, Terms `/terms` (same footer as `legal.py:23-24`).
4. **Safety:** the page is static. It never reads or echoes the query string (`code`, `state`, ids), tokens, secrets or location ids, and logs none of them. No external scripts, fonts or images. Mobile-friendly at 375 px (viewport meta, same stylesheet `/page/static/page.css` is fine). Honest copy only: no claims about rankings, results or guarantees; keep the "not affiliated with OpenAI, Google, Anthropic or Perplexity" disclaimer line.

### Out of scope
- No change to OAuth, webhooks, the scheduler, plans or the in-app page.
- The App 2 (`ghl-audit-app`) rebuild and the public root -> `/support` landing page are not part of this CR.
- $0 AI spend. No live deploy. No setup step for Dvir. No ship date.

### App 2 readiness (note only)
`ghl-audit-app` has no `/oauth/success` route (live `https://audit.answertrackerai.com/oauth/success` returns 404), so this fix is App 1 only. App 2 status is reported separately to Gavriel.

## Acceptance Tests
All offline, $0, mocked token endpoint:
1. `GET /oauth/success` returns `200` with `Content-Type: text/html`, and the body is not JSON.
2. The page contains the install confirmation, a "Next steps" list with the steps above, the exact button label **Run now**, and links to `/support`, `/privacy` and `/terms`.
3. `GET /oauth/callback?code=...` (mocked) still returns `302` to `/oauth/success` for a location install and for a company install.
4. `GET /oauth/success?code=SECRET123&state=XYZ` renders the same page and neither value appears in the body, headers or logs. No token value appears anywhere (extend `test_oauth.py` test 6).
5. The callback error paths (missing code, not configured, rejected code) are unchanged.
6. The page at 375 px has no horizontal scroll. Before/after screenshots of `/oauth/success` at 375 px and 1280 px, saved under `docs/requests/assets/ghl-app1-post-install-2026-12-18/`.
7. Whitelabel and legal tests stay green (`test_whitelabel.py`, `test_legal.py`), and the full `ghl-app` suite passes.

## Feedback Loop
- Record the Marketplace review outcome after resubmission (approved / disapproved with the reason) in the CR's DOM answer or `DOM-TO-GAVRIEL.md`.
- After go-live, count installs from the app's own install records per week (no per-person tracking) and note whether installers reach the in-app page and first run; report in the weekly QA.

## Go-Live Gate
**NO deploy and NO Marketplace resubmit.** DOM stops at `READY TO DEPLOY <sha>` in `docs/requests/DOM-TO-GAVRIEL.md`, with written end-to-end sign-off, a QA READY report and the before/after screenshots. Deploy needs QA READY + Risk & Review CLEAR + Dvir's fresh yes naming the SHA.
- Before deploy: record the live App 1 version (bearer `GET /api/ops/version`, or the running image tag) and tag the running image for rollback.
- After deploy: `/oauth/success` returns HTML with the next steps; `/health` ok; no 5xx.
- Rollback: redeploy the App 1 version recorded before the deploy.

## Owner Approvals Needed
- Deploy of App 1 with this fix: Dvir's fresh yes naming the SHA, after QA READY and Risk CLEAR.
- Resubmitting `AI Visibility Tracker` to the HighLevel Marketplace: Dvir's fresh yes.

## DOM answer (18 Dec 2026 ~20:30 IST)
- **Built on `main`: `4a4934cb`.** `GET /oauth/success` now returns a static HTML next-steps page (confirmation, 5 next steps, trial line, disclaimer, Privacy | Terms | Support). The callback still sends `302 /oauth/success`; its errors are unchanged. Nothing deployed, no resubmit, $0.
- **QA: `docs/qa/2026-12-18-4a4934cb.md`, READY.** Acceptance 1-7 pass; screenshots in `docs/requests/assets/ghl-app1-post-install-2026-12-18/`.
- **Conflicts and DOM's picks:** "your CRM account", not "HighLevel account" (white-label rule bans the platform name on user pages); "business account", not "sub-account" (listing wording rule).
- **Next:** Risk & Review CLEAR on the QA file, then Dvir's deploy yes naming `4a4934cb`, then Dvir's yes to resubmit.
