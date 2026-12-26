# Playbook: GoHighLevel marketplace (developer portal, browser)

Written 24 Dec 2026 by Gavriel for handover bundle 3. This repo is public: no address, no login value, no screenshot with an account name goes here. State of each app: `docs/company/listings-status.md` section 3 (dated 23 Dec 2026). What is live on the server: `ops/live-manifest.json`.

Browser rule (`CLAUDE.md`): DOM drives a browser only in a local Claude Code session that Dvir runs and is present in. Never in a cloud or scheduled session.

## State at handover (23 Dec 2026)
- **App 1 "AI Visibility Tracker", version 1.0.0: In review.** Portal screenshots 20 Dec 21:53 IST and 22 Dec 08:43 IST (Versions: 1.0.0, In review, 1 install, last updated 19 Dec 2026). First submitted 5 Dec; disapproved 18 Dec for one reason (the page after install showed no next steps); fixed and resubmitted 19 Dec.
- **App 2 "AI Audit" (prospect audit): not submitted.** Dvir's rule (5 Dec): submit App 2 only after App 1 is approved. HighLevel's guidance: do not submit a second, similar app while the first is in review. A 19 Dec product-owner recommendation (not a decision by Dvir) was to consider pausing App 2.
- **App 3 "Email Domain Health": not live, not submitted.** Build after App 1 is approved (19 Dec recommendation).

## Dvir's approval rule (every app)
Nothing is submitted, resubmitted, published, unpublished, priced, repriced or deleted in the portal without **Dvir's own yes in the session, naming the app and the action**. After 26 Dec only Dvir's own line counts; a relayed approval does not. Reading and reporting never needs a yes.

## 1. Check App 1 review status (read-only, twice a week or when Dvir asks)
1. Open the GoHighLevel developer portal (marketplace developer site) and sign in as Dvir if asked. If a sign-in, code or two-step step appears, stop and let Dvir do it.
2. Open **My apps**. Write down the app name, version and status exactly as shown.
3. Open App 1, then **Versions**. Write down version, status, installs and last-updated date.
4. Open any **review comments** or reviewer messages on the version. Copy the reviewer's text word for word into the report (no account details).
5. Check the business inbox for a HighLevel review message (see `support-and-outreach.md`); report sender name, subject and date only.
6. Report: status, date and time checked (Israel time), and any comment. Change nothing.

## 2. If App 1 is approved
1. Report to Dvir the approval, the date, and what the portal says to do next (for example payout onboarding). Do not start payout onboarding; that is Dvir's own step.
2. Open the public marketplace listing as a customer would. Check: name, description, price and trial match the listing text in `ghl-app/listing/LISTING.md`; screenshots load; the support, privacy and terms links open.
3. Check the live host health: `https://answertrackerai.com/health` answers 200 and shows the live checks on. If it is off, the post-install page says checks are paused, which is wrong for a public app. Report it; do not flip any switch without Dvir's yes.
4. Install test: only with Dvir's yes, in a test business account Dvir provides. Then check the install flow, the page after install (it must show next steps, the 18 Dec rejection reason) and that a check runs.
5. Ask Dvir whether to submit App 2 (his 5 Dec rule allows it only now).

## 3. If App 1 is disapproved
1. Copy every rejection reason word for word.
2. For each reason, write a fix request under `docs/requests/` for DOM to build, or a listing-text fix.
3. After the fix is deployed and QA is READY, re-check the live pages, then bring Dvir the resubmission as one yes/no question.

## 4. App 2 submission checklist (only after App 1 is approved and Dvir says yes)
Do all checks, write the result of each, and bring Dvir one list. Submit only after his yes.
1. **Live health first:** the App 2 host `https://audit.answertrackerai.com/health` answers 200; note which features it reports on. On 23 Dec the root redirected to `/support`.
2. **Go-live gate:** DOM's written end-to-end sign-off and the latest weekly QA report `docs/qa/<date>.md` with no open finding for App 2.
3. **Listing text:** clear, honest, says what the app does and what it costs (pricing A or the price Dvir chose); no promise of results.
4. **Screenshots:** current, show the real app, readable on desktop; no account names, no internal hosts, no test data of real people.
5. **Legal pages:** privacy, terms and support pages open publicly on our own domain, and match what the app really stores and deletes.
6. **No vendor leaks:** listing text, screenshots and legal pages contain none of the platform's trademarked names where the review rules forbid them, no hosting-provider host names, no internal tool names.
7. **Not-affiliated disclaimer** present in listing and page footers.
8. **Support contact** on the pages matches the business inbox that someone reads within 24 hours.
9. **Scopes:** only the scopes the app uses.
10. **Charges:** failed, blocked or undelivered checks are never charged (test evidence from QA).
11. Record the submission date and the portal status after submitting, in `docs/company/listings-status.md`.

## 5. Replacing the app's credentials (HighLevel's request to app owners, 19 Dec 2026)
HighLevel asked all app owners to replace the client id and secret and the shared secret. **Done for App 1 on 19 Dec 2026** (Gavriel, read only, 26 Dec): the portal shows one client pair, `rotation-2026-12`, Default, created 19 Dec; the old pair is gone. The portal shows no date for the shared secret; the operator's own 19 Dec rotation record says it was rotated and updated on the server the same morning. The portal allows a second client pair while a version is in review. For any future replacement (needs Dvir's yes and his login), the order, so the app does not stop:
1. Create the new client pair; keep the old one.
2. Put the new values in the VM's environment (`GHL_CLIENT_ID`, `GHL_CLIENT_SECRET`) and restart. Check `/health` and one install in a test account.
3. Check that an existing install still refreshes its token, and that the client id's first part (used as the app id, `ghl-app/oauth.py`) still matches the app.
4. Only then delete the old pair.
5. Replace the shared secret and `GHL_SHARED_SECRET` together, at a quiet hour: the page inside HighLevel does not open while they differ.

The webhook signing key that HighLevel changed on 21 Dec needs nothing: both keys are in `libs/py/ghl_common/webhook.py` and in the live build.

## Never
- Never submit, resubmit, publish, change pricing or delete an app without Dvir's own yes naming the app and the action.
- Never enter a card, a payout detail or an identity document; those are Dvir's own steps.
- Never paste a login value, a code or an address into the repo or a report.
