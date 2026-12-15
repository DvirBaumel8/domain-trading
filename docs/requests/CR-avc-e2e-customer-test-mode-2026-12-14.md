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

## Amendment 1 (14 Dec 2026, Dvir's requirement via Gavriel): realistic, varied mock answers
Added acceptance criteria:
- (a) Mock answers are built from real AI answers we already store, $0 new AI spend, customer PII scrubbed (business names, phones, addresses, emails, URLs of the customer). Stored real answers in the repo today: `engine/tests/fixtures/golden/r3/raleigh-r3-answers.json` = 180 (openai 60, gemini 60, claude 60; Raleigh dental, paid method, 8 Dec) and `fixtures/golden/phoenix-hvac-run-anon.json` = 16 (openai 8, claude 8; Phoenix HVAC, 4 Dec, no Gemini). `synthetic-dental-often.json` (15) is made up and does not count as real; `raleigh-paid-180-anon.json` holds rates only. DOM: also list what the production DB on the VM holds (free checks, paid order answers) and use it only after PII scrub and only on the test instance; never copy a real customer's identifiable answer.
- (b) At least 8 scenarios per engine (openai, gemini, claude): business named first; named among competitors; not named; wrong facts (phone/address/hours); outdated info; refusal or "I don't know"; non-English or mixed-language answer; engine timeout/error. Where no real stored answer shows a scenario (likely wrong facts, outdated, non-English, refusal, Gemini for HVAC), derive it by editing a real answer and mark it `derived: true` in the fixture.
- (c) Scenario picked by seed (e.g. `AVC_TEST_SEED` or per-order id): the same seed gives the same report; different seeds vary the mix.
- (d) A test renders the free check and the paid report (HTML + PDF) for every scenario, error ones included, with no exception and the right wording (e.g. "no answer" for timeout).

## Amendment 2 (14 Dec 2026): sandbox and hostname facts
- Polar SANDBOX org (created by Gavriel, Dvir's yes 14 Dec 09:01): "AI Visibility Check Test", slug `ai-visibility-check-test`, org id `b9058e6a-b603-4bd9-8c49-ececde583869`. No products yet: DOM states in DOM-TO-GAVRIEL.md which sandbox products/prices to create (mirror only what is on sale), Gavriel creates them.
- Test hostname: `test.check.answertrackerai.com` (A record to the same VM as production, added by Gavriel). Caddy gets a separate site block for it pointing at the test instance port; DOM supplies the block.
- Secrets live only on the VM in the test instance's own env file (e.g. `/opt/avc-test/mode.env`, chmod 600, root-owned), never in the repo, chat, CI logs or `/opt/avc`. Names: `POLAR_SANDBOX_TOKEN`, `POLAR_WEBHOOK_SECRET` (the sandbox webhook's secret), `AVC_POLAR_SANDBOX_LINKS`, `AVC_TEST_TOKEN`, `AVC_TEST_INBOX`, `AIVIS_TEST_MODE=1`. Sandbox webhook URL: `https://test.check.answertrackerai.com/api/polar/webhook`, event `order.paid`.

## Amendment 3 (14 Dec 2026, Gavriel for Dvir): report-email allowlist so Dvir can walk the paid flow
- Replace the single-recipient rule with an allowlist: env `AVC_TEST_EMAIL_ALLOWLIST` (comma-separated, in the test instance's `mode.env` only), default = `AVC_TEST_INBOX` alone. Gavriel sets it to `AVC_TEST_INBOX` + `dvir.domains@gmail.com`.
- In test mode, every outgoing email (report, receipt, intake, alerts) goes ONLY to an allowlisted address; anything else is refused and logged (`refused_recipient`), never sent. Real customers can never get test mail.
- The allowlist is ignored and refused outright unless `AIVIS_TEST_MODE=1`; production (`/opt/avc`) never reads it. Exact, case-insensitive address match; no wildcards or domains.
- Tests: allowlisted address gets the `.eml`; a non-allowlisted address (incl. one typed at sandbox checkout) is refused; allowlist set without test mode is refused at startup; empty allowlist = `AVC_TEST_INBOX` only.

## Amendment 4 (15 Dec 2026): VM proxy = Caddy (not nginx); DNS live
- DNS done (Dvir's yes 15 Dec): Porkbun A `test.check.answertrackerai.com` -> 92.4.213.108, TTL 600.
- The VM's reverse proxy is Caddy: container `ghl-caddy-1` (compose project `ghl`), config `/opt/ghl/Caddyfile`, apps join the shared docker network `web` (source: `/workspace/company/ghl-app2/vm/compose.yml` and `switch-host.sh`, which validate with `docker exec ghl-caddy-1 caddy validate --config <file> --adapter caddyfile`). No nginx.
- TLS: Caddy's automatic HTTPS issues the cert for the new site block; no cert files, no certbot.
- DOM supplies: (1) the new `test.check.answertrackerai.com { reverse_proxy <test-container>:<port> }` block only, (2) a compose file for the test instance under `/opt/avc-test` on network `web`, (3) apply steps for Gavriel in the style of `switch-host.sh`: back up the Caddyfile, append the block, `caddy validate`, then reload; never edit the production `check.answertrackerai.com` block or `/opt/avc`. The `/api/polar/webhook` route is served by the test instance itself (same app route as production, sandbox secret).
- Acceptance: `curl -sI https://test.check.answertrackerai.com/health` gives 200 with a valid cert; production `/health` still answers with an unchanged `git_sha`.
