# CR-avc-e2e-customer-test-mode-2026-12-14: $0 end-to-end customer simulation (free check -> Polar sandbox checkout -> mock report email)

Status: APPROVED (Dvir, 14 Dec 2026, via Gavriel). Build right away; report on `/health/full` when built.
By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026.
Who builds: cloud DOM (the `@claude` issue workflows are off; this file is the request).
Rules: no secrets in any file; `$0` paid AI spend everywhere; test mode stays OFF on the production site; zero real charges; no setup steps for Dvir.

## 1. Goal (What & Why)
- Gavriel must walk the full purchase exactly like a real customer (landing page, free check, Buy, checkout, intake, report email) and spend `$0`, so we can prove the whole funnel works before and after each deploy.
- Today `testmode.py` + `POST /api/test/order` / `scripts/testmode_order.py` already replay a golden case through the real `on_paid -> run_job -> build_report -> send_buyer_email` path with a signed fake webhook. Missing: (a) the free check is not mocked, (b) there is no real checkout click (no Polar sandbox), (c) test traffic is not fully excluded from stats/snapshots, (d) `AIVIS_TEST_MODE` must never be on the live host, so there is no customer-like place to run it.

## 2. Scope & Constraints
1. **Separate test instance, never production.** Run the same image as a second instance (e.g. `/opt/avc-test`, its own port, own data dir, own `mode.env`) on a separate hostname Gavriel provides (e.g. `test.check.answertrackerai.com`), with `AIVIS_TEST_MODE=1`. `X-Robots-Tag: noindex, nofollow` and `Disallow: /` on every response of the test instance. Production `/opt/avc` keeps `AIVIS_TEST_MODE` unset; `golive_check.py` fails if `AIVIS_TEST_MODE=1` and the public base URL is the production host.
2. **Free check returns canned results in test mode.** When `testmode.on()`, `POST /api/check` serves a stored golden free-check answer set (`FreeSearchProvider` is never constructed, 0 network calls to any AI or search vendor), labelled "TEST" on the result page.
3. **Checkout through Polar sandbox.** When `testmode.on()`, `/go/<key>` (the interstitial from `CR-avc-go-interstitial-and-more-copy-2026-12-13`) points at Polar **sandbox** checkout links (`AVC_POLAR_SANDBOX_LINKS` / sandbox product ids, `sandbox-api.polar.sh`), and the webhook route verifies with the sandbox webhook secret. Sandbox test card only; never a production Polar product, link, token or webhook secret on the test instance (startup refuses if a production product id or `api.polar.sh` token is configured while `AIVIS_TEST_MODE=1`).
4. **Paid report = mock content, emailed to our own inbox only.** The sandbox `order.paid` drives the existing test path (`mark_order` golden case, `engine_calls 0`); the email goes only to `AVC_TEST_INBOX` (existing refusal for any other recipient stays).
5. **Test traffic never counts.** Every visitor, check, order, click, email and alert created on the test instance (or carrying `test: true`) is tagged `test` and excluded from `/api/stats`, the daily snapshot, the money board feeds, funnel counts and incidents; tests prove the production counters stay byte-identical after a full test walk.
6. **Trigger.** One documented command for Gavriel: open the test host in a browser and buy as a customer with the Polar sandbox test card; plus the existing headless `POST /api/test/order` (Bearer `AVC_TEST_TOKEN`) for the weekly QA agent. Document both in `deploy/GO-LIVE.md` (switch registry rows for any new names) and in DOM's answer in `docs/requests/DOM-TO-GAVRIEL.md`.

**Out of scope:** turning test mode on in production, any real Polar charge, any paid AI call, changing production Polar products.

## 3. Acceptance Tests (offline, fake data, $0)
1. With `AIVIS_TEST_MODE=1` and fake Polar sandbox fixtures: free check -> `/go/payLinkCheck` -> sandbox checkout URL -> signed sandbox `order.paid` -> intake -> report built with `engine_calls 0`, `spent $0` -> email to `AVC_TEST_INBOX` (outbox `.eml`).
2. Zero sockets to any AI/search vendor during the walk (netguard).
3. Production-config startup with a sandbox link, or test-mode startup with a production product id / production Polar token, refuses to start.
4. `/api/stats`, snapshot and funnel counters unchanged after a full test walk.
5. `AIVIS_TEST_MODE` unset: every new branch is dead; public pages byte-identical to today; full suite + `golive_check.py` green.

## 4. Feedback Loop
- Weekly `$0` QA runs the headless walk against the test instance after every deploy and records pass/fail + timings in `docs/qa/<date>.md`; a failed walk opens an incident line automatically.

## 5. Go-Live Gate
- Standard gate: DOM end-to-end sign-off + latest `docs/qa/<date>.md` READY before the test instance is started. Test instance setup on the VM is Gavriel's runbook step.

## 6. Owner Approvals Needed
- Dvir approved this CR on 14 Dec 2026 (via Gavriel). Creating the Polar sandbox org/products and the test hostname are account actions done by Gavriel, each with Dvir's one-tap yes. No setup step for Dvir.
