# NOTE: stabilization freeze (Dvir, 14 Dec 2026 08:43 IST, via Gavriel)

Status: open (standing until Gavriel's full sweep finds 0 critical issues across code, live customer pages, payment rails, routines and feedback loops).
By: DOM Architect (Grok Bot) for Gavriel.

## Rule for cloud DOM
- Build **only fixes** until this note says lifted. No new lines, no new features, no new apps.
- **Frozen** (do not start or continue, even if marked APPROVED): CR-r1-accuracy-audit, CR-dist-1/2/3 follow-ups (incl. CR-dist-2-share-risk-fixes), CR-outcomes-phase2, CR-wp-ai-readability-plugin, CR-chrome-ext-ai-readable, CR-ghl-app3-email-domain-health, CR-ghl-app2-build further parts, CR-avc-freemium-b2, CR-dom-ai-tld-live-check, CR-dom-history-slots, any wave-2 or new-line CR.
- **In scope** (build now): CR-avc-e2e-customer-test-mode-2026-12-14 (needed to verify the purchase flow), CR-avc-agency-page-only-on-sale-2026-12-14 (items 2-3 only; agency removal on HOLD, see the CR amendment), and any CR whose title or Status says FIX from the sweep.
- Code already merged behind OFF switches stays as is; nothing is switched on.

## Agency amendment (critical, live)
- CORRECTED 08:55 IST: nothing was archived in Polar and the agency packs are still active and approved by Dvir. See the HOLD amendment in CR-avc-agency-page-only-on-sale. Live check 14 Dec 08:45 IST: `/agency.html` and `/agency-terms.html` return 200 with `/go/payLinkAgency1|5|10|25`, while `main` has no `payLinkAgency` key since `11a0efbc`.
- The stale-file fix (serve only files in the current build) is also on HOLD for the agency pages until Dvir decides.

## Deploy hold (Gavriel, 14 Dec 08:48 IST)
- Until Dvir answers C1, no deploy to live may drop `payLinkAgency*` or the agency `order.paid` delivery. If a deploy must go out first, its agency behaviour comes from `11a0efbc~1`. Gavriel runs the live SHA check on the VM.
- Sweep fix CRs filed 14 Dec: CR-avc-walkthrough-fixes, CR-apify-brand-mention-output-and-listing, CR-rapidapi-latency-and-docs.

## C1 answered (14 Dec 09:02 IST, Dvir)
- Keep the agency packs: restore from `11a0efbc~1` (agency CR Amendment 2). The deploy hold stays until the restore is on main and tested. Cloud DOM is out until Wed 16 Dec; work order in QUEUE-for-wed-2026-12-16.md.
