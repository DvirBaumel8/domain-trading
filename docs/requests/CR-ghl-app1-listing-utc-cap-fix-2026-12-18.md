# CR: GHL App 1 listing, fix the Run now limit wording (listing text only)

> **PRIORITY 1 OF 2 — URGENT, LAND FIRST.** Priority 2 is `CR-apify-risk-followups-and-icon-2026-12-18.md`, filed in the same commit. Build this one first.

Status: FILED by DOM Architect, 18 Dec 2026 ~21:50 IST, on Gavriel's handoff (`ask-w4ws5s`, 18 Dec 21:38 IST). Listing-text-only change. **No code change, no deploy, no Marketplace resubmit by DOM.**

Approvals and sources:
- Dvir approved deploying GHL App 1 (`4a4934cb`) and App 2 (`bf7c516f`) today (relayed by Gavriel, 18 Dec 21:38 IST). Risk & Review cleared `4a4934cb` for deploy and flagged this one line before the Marketplace resubmit; Risk noted a listing-text-only commit needs no code re-review.
- Verified by DOM Architect on `origin/main` `988d15fd`.

## Goal (What & Why)
App 1 (`AI Visibility Tracker`) will be resubmitted to the HighLevel Marketplace after the post-install next-steps fix. One setup step in the listing still describes the Run now limit differently from the app and the rest of the listing. Make the listing say one thing, so the reviewer sees no contradiction.

Verified on `origin/main` `988d15fd`:
- `ghl-app/listing/LISTING.md:69`: `5. The first check starts right after install. Press Run now for another one (once every 24 hours).`
- The same wording appears **nowhere else** in `LISTING.md`. Line 58 ("First response within 24 hours") is the support reply time and stays as is.
- The rest already says "once per day (UTC)": `LISTING.md:36`, `LISTING.md:44`, `legal.py:159` and `:192` (support page), `page.py:495` and `:562`, `listing/assets/screenshot-3.svg`.
- Code: `ghl-app/runs.py:376` builds the manual run id as `"manual-" + now.strftime("%Y-%m-%d")` from UTC time, and `:378` returns `already_ran_today` for a second press on the same UTC day. So the limit is one per UTC calendar day, not a rolling 24 hours.

## Scope & Constraints
- Change only `ghl-app/listing/LISTING.md:69`: `(once every 24 hours)` -> `(once per day (UTC))`, giving `5. The first check starts right after install. Press Run now for another one (once per day (UTC)).` Keep the rest of the sentence unchanged.
- **Zero code changes.** Do not touch `runs.py`, `page.py`, `legal.py`, tests or any other file, except that DOM may add a small test asserting `LISTING.md` does not contain "every 24 hours" (optional; `tests/test_legal.py:248` already checks this for the support page).
- No deploy. The listing text is submitted to the Marketplace by Gavriel; it is not served by the app.
- $0 AI spend. No setup step for Dvir. No ship date.
- No Marketplace resubmit by DOM. Gavriel and Dvir handle the resubmit after live verification and Dvir's resubmit yes.

## Acceptance Tests
Offline, $0:
1. `git diff` of DOM's commit touches only `ghl-app/listing/LISTING.md` (plus the optional test), and the only changed line is line 69.
2. `grep -n "every 24 hours" ghl-app/listing/LISTING.md` finds nothing; line 69 contains "once per day (UTC)".
3. The full `ghl-app` test suite stays green (unchanged counts).

## Feedback Loop
- Record any HighLevel Marketplace review comment on the resubmission (wording or Run now limit) so listing text and app behaviour are checked together next time.

## Go-Live Gate
Nothing is deployed by this CR. DOM reports `READY FOR RESUBMIT <sha>` in `docs/requests/DOM-TO-GAVRIEL.md` right away after landing it, with the test result. The resubmit itself needs live verification of the deployed App 1 and Dvir's own resubmit yes.

## Owner Approvals Needed
- Marketplace resubmit of App 1: Dvir's own yes (handled by Gavriel). Not part of this CR.
