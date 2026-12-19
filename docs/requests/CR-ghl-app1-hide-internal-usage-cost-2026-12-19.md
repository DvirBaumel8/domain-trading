# CR: GHL App 1 must not show our AI cost as Usage this month

Status: FILED by Gavriel, 19 Dec 2026 ~09:12 IST, from DOM's critical sweep docs/qa/2026-12-19-critical-sweep.md (finding G1, P0) and DOM-TO-GAVRIEL.md 19 Dec. Build and QA only. No deploy.

Approvals and sources:
- Dvir asked on 19 Dec 2026 08:54 IST (t2397u, t2398u) for a critical quality sweep before a customer arrives. This CR is a build on main only. Deploy and Marketplace resubmit each keep their own later yes.
- Finding: ghl-app/page.py:495 (also :243) prints "Usage this month: $X.XX" from st.spend_total, which is our AI spend for that account. The listing says "There are no other fees charged by the app" (listing/LISTING.md:23).

## Goal (What & Why)
The in-app page of a paid app shows our own AI cost as "Usage this month: $X.XX". A customer can read that as a charge, it reveals our cost per customer, and a Marketplace reviewer may question it. Remove that dollar sentence.

## Scope & Constraints
- Delete the "Usage this month: $" sentence. Keep "Run now is available once per day (UTC) while usage is within limits."
- Update the test that asserts the old sentence.
- $0. No AI calls. Do not change pricing, trial rules, or the listing in this CR.
- Out of scope: deploy of 673d6c68; G2 trial-cap wording; G3 kill switch; Marketplace resubmit.

## Acceptance Tests
Offline, $0:
1. The rendered in-app page does not contain "Usage this month: $".
2. The daily Run now limits sentence is still present.
3. ghl-app tests pass.

## Feedback Loop
Weekly QA checks the in-app page for any dollar figure that is our cost rather than the customer's price.

## Go-Live Gate
Build on main only. DOM stops at READY TO DEPLOY <sha> with a QA report marked READY. If this lands after 673d6c68, say whether the deploy SHA includes both. Live deploy needs QA READY, Risk & Review CLEAR, and Dvir's deploy yes naming the SHA.

## Owner Approvals Needed
- None for the build.
- Deploy, and any Marketplace resubmit: Dvir's yes, each separately, after QA READY and Risk CLEAR.
