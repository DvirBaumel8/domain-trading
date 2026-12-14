# NOTE: stabilization freeze (Dvir, 14 Dec 2026 08:43 IST, via Gavriel)

Status: open (standing until Gavriel's full sweep finds 0 critical issues across code, live customer pages, payment rails, routines and feedback loops).
By: DOM Architect (Grok Bot) for Gavriel.

## Rule for cloud DOM
- Build **only fixes** until this note says lifted. No new lines, no new features, no new apps.
- **Frozen** (do not start or continue, even if marked APPROVED): CR-r1-accuracy-audit, CR-dist-1/2/3 follow-ups (incl. CR-dist-2-share-risk-fixes), CR-outcomes-phase2, CR-wp-ai-readability-plugin, CR-chrome-ext-ai-readable, CR-ghl-app3-email-domain-health, CR-ghl-app2-build further parts, CR-avc-freemium-b2, CR-dom-ai-tld-live-check, CR-dom-history-slots, any wave-2 or new-line CR.
- **In scope** (build now): CR-avc-e2e-customer-test-mode-2026-12-14 (needed to verify the purchase flow), CR-avc-agency-page-only-on-sale-2026-12-14 (incl. the amendment below), and any CR whose title or Status says FIX from the sweep.
- Code already merged behind OFF switches stays as is; nothing is switched on.

## Agency amendment (critical, live)
- Live check 14 Dec 08:45 IST: `/agency.html` and `/agency-terms.html` return 200 with `/go/payLinkAgency1|5|10|25`, while live `robots.txt` already has `Disallow: /go/` and the home email field is gone (so the newer build is live). Likely cause: the deploy copies files but never deletes files removed from `main` (`11a0efbc`), so stale pages stay served. The 5 off-sale Polar products are archived today, so these are dead Buy buttons.
- Add to CR-avc-agency-page-only-on-sale: the server serves only files tracked in the current build (allowlist or a clean image/dir per deploy), and the post-deploy check fails if any page not in `main` answers 200.
