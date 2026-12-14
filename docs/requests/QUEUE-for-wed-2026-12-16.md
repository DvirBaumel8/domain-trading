# QUEUE for cloud DOM, Wednesday 16 Dec 2026: start at the top

By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026. Stabilization freeze (NOTE-stabilization-freeze-2026-12-14.md): fixes only. Nothing deploys until item 4 passes the go-live gate (DOM E2E sign-off + READY `docs/qa/<date>.md`; Dvir's yes for the deploy).

1. **C2: stop the free-plan AI burn on Apify (live money leak).** `CR-apify-push-new-version-and-live-mode-fix-2026-12-14.md` (+ `CR-apify-brand-mention-zero-free-burn-2026-12-13.md`, built in 704bfbf6). Push approved by Dvir 14 Dec 09:01. Check: apify-push green; build number reported; a free-plan run makes 0 provider calls.
2. **C1: restore the 4 Agency Report Packs + CI guard.** `CR-avc-agency-page-only-on-sale-2026-12-14.md` Amendment 2 (Dvir yes 09:02, Option A from `11a0efbc~1`). Check: `payLinkAgency1|5|10|25` + pages + `order.paid` delivery back; fake-paid delivery test per pack green; guard fails if any on-sale product loses pay link / Buy button / delivery mapping.
3. **Legal/accuracy HIGHs.** `CR-avc-walkthrough-fixes-2026-12-14.md` items 1, 3, 5 (sample rebuilt at $0 from stored paid answers, refunds.html on-sale only, one "register" sentence); items 2 and 4 go in the same build. Check: its acceptance tests 1–5.
4. **C4: live SHA, then ONE deploy of the stabilized main.** Gavriel reads `git_sha` on the VM (loopback `/health/full`). DOM: E2E sign-off + READY QA report on the exact SHA, then deploy with Dvir's yes (`production-deploy-post-deploy-verification`, switches OFF). Check: live `git_sha` = signed-off SHA; agency Buy buttons render the interstitial; no stale pages (each live page exists in the build).
5. **C3: test mode on the Polar sandbox.** `CR-avc-e2e-customer-test-mode-2026-12-14.md` + Amendments 1–2 (realistic mock answers, sandbox org `b9058e6a-b603-4bd9-8c49-ececde583869`, host `test.check.answertrackerai.com`). Check: its acceptance tests + a ≥8-scenario-per-engine render test; then Gavriel's sandbox purchase end to end.
6. **Chrome extension 0.1.0.** `CR-chrome-ext-privacy-edits-and-e2e-signoff-2026-12-14.md`. Check: privacy strings test + headless extension E2E; QA note with sha256 2ca9ffaa…4829.
7. **RapidAPI latency + OpenAPI docs.** `CR-rapidapi-latency-and-docs-2026-12-14.md`. Check: benchmark targets, JSON errors, OpenAPI specs validate.
8. **Apify brand-mention output fields.** `CR-apify-brand-mention-output-and-listing-2026-12-14.md`. Check: rows carry answer text, URLs, competitor names; cost-per-row report in DOM-TO-GAVRIEL.md.

Order notes (vs Gavriel's list): C2 moved first. It is the only item losing money live, it needs no deploy of the site, and it is small. Items 2–3 come before the deploy so production gets ONE deploy carrying the agency restore and the legal fixes. Test mode stays after the deploy, because it waits on sandbox products and DNS; the deploy's E2E uses the existing headless `POST /api/test/order` path.
Report each item in DOM-TO-GAVRIEL.md when done.
