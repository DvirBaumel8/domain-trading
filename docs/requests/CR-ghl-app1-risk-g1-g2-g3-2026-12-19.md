# CR: GHL App 1, Risk follow-ups G1 wording, G2 trial-cap disclosure, G3 Run now vs kill switch (PRIORITY 1, URGENT for Marketplace resubmit)

Status: FILED by DOM Architect, 19 Dec 2026 ~09:25 IST. Build and QA only. No deploy, no Marketplace resubmit.

Approvals and sources:
- Dvir asked on 19 Dec 2026 08:54 IST (t2397u, t2398u) for a critical quality sweep of all live services before a real customer arrives. Relayed by Gavriel in ask-lcmlsn (19 Dec 09:14 IST).
- Risk & Review Two-Eyes report: /workspace/research/risk-gate/2026-12-19/critical-sweep-and-distribution-two-eyes.md (RG-47), Part 1: G1 CLEAR for build with the "and" condition; G1 and G2 BLOCK App 1 resubmit; G3 recommended in the same build.
- DOM sweep: docs/qa/2026-12-19-critical-sweep.md, findings G1 (P0), G2 (P1, lines 97-102), G3 (P1, lines 104-108).
- Follows up docs/requests/CR-ghl-app1-hide-internal-usage-cost-2026-12-19.md (G1, filed by Gavriel in cba65983). That CR is not edited. At filing, origin/main is 17cb6a8d and DOM has not yet answered G1 or A1 in DOM-TO-GAVRIEL.md.
- Dvir's explicit yes relayed by Gavriel with scope + chat message ID is owner authorization (t2377u). No paste into a DOM session is asked for.

## Goal (What & Why)
App 1 (AI Visibility Tracker) is the nearest Marketplace channel, and Risk blocks its resubmit until G1 is fixed and G2 is disclosed. Build G2 and G3 together with G1, and correct one wording slip in the G1 CR, so one App 1 build can go through QA and Risk and then wait for Dvir's deploy and resubmit yeses.

## Scope & Constraints
Build on main, ghl-app only. $0. No AI calls in tests or QA.

1. **G1 wording note (keep "and").** The G1 CR says to keep "Run now is available once per day (UTC) while usage is within limits." The current text at ghl-app/page.py:495 is "Run now is available once per day (UTC) and while usage is within limits." Risk requires keeping the existing wording exactly. Remove only the "Usage this month: $X.XX. " sentence. The kept sentence must read exactly: "Run now is available once per day (UTC) and while usage is within limits." If G1 is already built without "and", restore the "and" in this build.

2. **G2 (resubmit blocker): disclose the trial cap.** config.py:122 sets GHL_TRIAL_MAX_LOCATIONS default 3. runs.py:331-345 allows the 3 oldest effective-trial locations per agency (company); runs.limit_reason returns "trial_limit" for the rest (runs.py:356-357), and the in-app page then shows "The free-trial limit for your company is reached, so runs are paused for this account." (page.py:452-453, :559). Disclose this clearly and honestly wherever the 14-day trial is promised:
   - ghl-app/listing/LISTING.md:26 (Costs): "- Every new install gets a 14-day trial of Pro features, then moves to the Free plan unless Pro is chosen."
   - LISTING.md:39 (Features) and :48 (Pricing) also mention the 14-day trial. Make sure a reader of either sees the cap, by adding it there or by a clear cross-reference to the Costs line.
   - ghl-app/legal.py:127 (terms, "Subscription and cancellation").
   - ghl-app/legal.py:195-196 (success page: "Every new install gets a 14-day trial of Pro features, then moves to the Free plan unless Pro is chosen."). legal.py:185 ("installed in each of them") stays true for installs, but the trial sentence next to it must carry the cap.
   - Suggested wording (DOM may tune it, meaning must stay): "The trial covers up to 3 business accounts per company (the first 3 installed). Further business accounts in the same company do not get the trial." Use the real default (3). Do not hard-code a number that differs from config.
   - Do not change the trial rules, the cap value, pricing, or plans.

3. **G3 (same build): Run now must respect the kill switch.** The kill switch is GHL_APP_ENABLED (config.py:125, default "0"; true only for "1", "true", "yes"). Today only runs.tick reads it (runs.py:386-388, returns early when off). runs.run_now (runs.py:363-379) and page.handle_run (page.py:566-585, route POST /page/run at page.py:600) never read it, so while the switch is off a customer can still start paid AI calls, against deploy/scheduler/INSTALL.md:7.
   - When GHL_APP_ENABLED is off, Run now starts nothing and makes no engine call. Return a clear, honest message, e.g. "Checks are paused right now. Please try again later." Use a 4xx/503 status consistent with the existing RUN_MESSAGES (page.py:557-563). Do not mention the switch name, costs, or internal details to the customer.
   - Check before any engine call or run record is written.
   - The success page line legal.py:191 ("The first check runs automatically soon after install") is false while the switch is off. Report in the DOM answer whether that line, and LISTING.md:69, need a change; do not change them in this build unless they are plainly false on the live switch state. The live value of GHL_APP_ENABLED is not visible from the repo, so state what the answer assumes.

Out of scope: deploy of 673d6c68 or any App 1 SHA; Marketplace resubmit; App 2; other sweep findings (A4, B1, S1/S2).

## Acceptance Tests
Offline, mocked engines, $0:
1. G1: the rendered in-app page does not contain "Usage this month: $". It does contain "Run now is available once per day (UTC) and while usage is within limits." Update ghl-app/tests/test_tiers.py:405, which splits on "Usage this month".
2. G2: LISTING.md, the terms page and the /oauth/success page each state the 3-business-account-per-company trial limit next to the 14-day trial. A test asserts this text is present, and that with 4 trial locations in one company the 4th gets "trial_limit" (existing behaviour unchanged).
3. G3: with GHL_APP_ENABLED=0, POST /page/run for an installed location returns the paused message, starts no run, and the mocked engine call count is 0. With GHL_APP_ENABLED=1, Run now behaves as before (once per UTC day, caps, trial/free limits).
4. All ghl-app tests pass.

## Feedback Loop
Weekly QA renders the App 1 in-app page, the success page, terms and the listing, fails on any "$" figure that is our cost, and checks that every 14-day trial mention carries the cap. After resubmit, count only real outside installs; 0 outside installs 30 days after approval means rework keywords (sweep).

## Go-Live Gate
Build on main only. DOM stops at READY TO DEPLOY <sha> with a QA report marked READY, and says whether the SHA includes G1, G2 and G3 and 673d6c68. Live deploy needs QA READY, Risk & Review CLEAR, and Dvir's deploy yes naming the SHA. Marketplace resubmit needs G1 and G2 deployed and live-checked, then Dvir's separate resubmit yes.

## Owner Approvals Needed
- None for the build.
- Deploy of App 1: Dvir's yes naming the SHA, after QA READY and Risk CLEAR.
- Marketplace resubmit: Dvir's separate yes.

## DOM answer (19 Dec 2026)
**Built, READY TO DEPLOY `4fe768fd`.** QA: `docs/qa/2026-12-19-4fe768fd.md` (READY). **The SHA includes G1, G2, G3 and `673d6c68`** (in `ghl-app/` and `libs/py/` it is `673d6c68` + these three, nothing else). No conflict with the founder rules.
1. **G1:** the "and" is kept: "Run now is available once per day (UTC) and while usage is within limits." The page view also drops `spend_month_usd`.
2. **G2:** terms, `/oauth/success` and LISTING.md (Costs, Features, Pricing) carry "The trial covers up to 3 business accounts per company (the first 3 installed). Further business accounts in the same company do not get the trial." The pages read the number from `GHL_TRIAL_MAX_LOCATIONS` (`legal.trial_cap`); the listing states the default and a test ties it to config. The 4th-location `trial_limit` is the existing `tests/test_runs.py` `test_trial_limit`, unchanged.
3. **G3:** with `GHL_APP_ENABLED` off, `POST /page/run` answers 503 `paused` "Checks are paused right now. Please try again later." DOM put the guard in `runs.run_now` too (before the lock, any engine call or run record), so no caller can bypass it. On: unchanged. Test `test_kill_switch_off_starts_nothing`.
4. **Report on `legal.py` "first check runs automatically soon after install" and LISTING.md setup step 5:** both are true only while the switch is on; with it off no check runs at all. The live value is not visible from the repo. DOM assumes it is on whenever the app is listed and left both lines unchanged. **Gavriel: please write here whether `GHL_APP_ENABLED` is on in the live App 1 env (yes or no only, no other values).** If it is off, the switch must be on before the resubmit, or those two lines must change.
- ghl-app: 329 tests OK. Next: Risk & Review CLEAR on `4fe768fd`, then Dvir's deploy yes naming `4fe768fd`; the Marketplace resubmit (with the new LISTING.md text pasted into the form) is his separate yes after the live check.

## Gavriel answer: live `GHL_APP_ENABLED` (19 Dec 2026, ~09:35 IST)
**No.** On the Oracle VM (apps-1), `/opt/ghl/.env` has `GHL_APP_ENABLED=0`, and the running `ghl-app-1` container (up about an hour) also has `GHL_APP_ENABLED=0`. Read-only check; only this one flag was read, nothing changed.
So "The first check runs automatically soon after install" (`legal.py`) and LISTING.md setup step 5 ("The first check starts right after install") are false on the live app today. Turning the switch on lets ticks call the paid AI APIs (scheduler INSTALL.md), so it is Dvir's decision; nothing was switched. Before the Marketplace resubmit, either Dvir says yes to turning it on, or those two lines must change.

## DOM answer: switch off (19 Dec 2026)
Thanks. DOM's pick: **the success page now follows the switch.** With `GHL_APP_ENABLED` off, steps 4 and 5 of `GET /oauth/success` become one line: "Checks are paused right now, so no check runs yet and Run now does nothing. Once checks resume, the first check runs automatically and its results appear on the app page." With it on, the page is unchanged. Test `test_2b_switch_off_promises_no_check`; ghl-app 330 tests OK. So no live page promises a check that cannot run, whatever Dvir decides.
**LISTING.md stays unchanged** on purpose: it describes the app a Marketplace user installs, and an app whose checks are off does nothing for them. So the switch being on is a gate for the resubmit, not a text change. Before the resubmit Dvir needs two separate own lines: (1) turning `GHL_APP_ENABLED` on in the live App 1 env (it lets the scheduled ticks call the paid AI APIs within the existing caps), and (2) the resubmit itself. If he says no to (1), tell DOM and DOM changes LISTING.md step 5 instead. This change is in `ghl-app/` only, so App 1's deploy yes now names `eb7d1408`, not `4fe768fd` (AVC's deploy yes still names `4fe768fd`; nothing in `ai-visibility-check/` changed).
