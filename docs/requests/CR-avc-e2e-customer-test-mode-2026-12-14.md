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

## Amendment 5 (15 Dec 2026, readiness audit): everything DOM needs, written down (overrides Amendments 2 to 4 where they differ)
Cloud DOM cannot read Gavriel's box files, so the facts are pasted here. They are as of 4-10 Dec 2026; DOM writes them into the apply steps and Gavriel re-verifies them on the VM at apply time.

**VM facts (Appendix)**
- One Oracle VM (arm64, 92.4.213.108). Reverse proxy: Caddy 2 in container `ghl-caddy-1` (compose project `ghl`, files `/opt/ghl/compose.oracle.yml` and `/opt/ghl/Caddyfile`, mounted at `/etc/caddy/Caddyfile` inside the container), ports 80/443, automatic Let's Encrypt (HTTP-01), HTTP -> 308 HTTPS. No nginx, no certbot.
- Shared docker network: `web` (external). AVC production: project `avc`, container `avc-app-1`, upstream `avc:8080`, host `127.0.0.1:8081->8080`, volume `avc-data`, mem_limit 1g, files `/opt/avc/{Dockerfile, compose.yml, .env, mode.env, up.sh}`, repo checkout `/opt/avc/repo`. AVC preview: project `avc-preview`, container `avc-preview-app-1`, `127.0.0.1:8082`, no secrets, own volume, built with `git archive`. The Dockerfile is python:3.13-slim, non-root uid 10001, in the repo at `ai-visibility-check/deploy/vm/Dockerfile`.
- Caddy block model: test/preview hosts carry `X-Robots-Tag noindex`, `header_up -CF-Connecting-IP`, `encode gzip`. Production `check.answertrackerai.com` has no X-Robots-Tag.
- DNS is done: A `test.check.answertrackerai.com` -> 92.4.213.108, TTL 600.
- DO NOT TOUCH: `/opt/avc`, `/opt/avc/repo`, `/opt/avc/.env`, `/opt/avc/mode.env`, the `check.answertrackerai.com` and `answertrackerai.com` blocks, any other app's containers. DOM never reads `/opt/avc/.env` (a full copy of the production env).

**A5.1 Sandbox products to mirror (what is on sale today):** "AI Visibility Check report" $149 one-time (key `payLinkCheck`) and the four Agency Report Packs $59 / $245 / $475 / $1,075 (keys `payLinkAgency1|5|10|25`). Nothing else: Monthly ($29) and Accuracy ($39) stay off. Gavriel creates these five in the sandbox org `b9058e6a-b603-4bd9-8c49-ececde583869` after DOM publishes the format in A5.2.

**A5.2 Formats (DOM defines them in this CR and in `DOM-TO-GAVRIEL.md`):** the exact format of `AVC_POLAR_SANDBOX_LINKS` (for example JSON `{"payLinkCheck":"<url>","payLinkAgency1":"<url>",...}`), the sandbox product-id env names (sandbox ids differ from the production ids; startup REFUSES a production id: base check `5a9d5f7a-72a6-4ea4-8ae7-e9d4ac498fde` and the four pack ids in the agency CR, Amendment 3), and the sandbox API base (`sandbox-api.polar.sh`). Tests use fixtures with placeholder ids, never real ones.

**A5.3 Env of the test instance (names only; Gavriel puts the values in `/opt/avc-test/mode.env`, chmod 600):** `AIVIS_TEST_MODE=1`, `AVC_TEST_TOKEN`, `AVC_TEST_INBOX`, `AVC_TEST_EMAIL_ALLOWLIST`, `AVC_TEST_SEED` (optional), `AVC_SMTP_HOST`, `AVC_SMTP_PORT`, `AVC_SMTP_USER`, `AVC_SMTP_PASSWORD`, `AVC_MAIL_FROM`, `POLAR_SANDBOX_TOKEN`, `POLAR_WEBHOOK_SECRET` (the sandbox webhook's), `AVC_POLAR_SANDBOX_LINKS`, `AIVIS_PUBLIC_BASE_URL=https://test.check.answertrackerai.com`, `AIVIS_AUTORUN=0`, `AIVIS_ALLOW_PAID=0`, local store only (no `ORDERS_GITHUB_TOKEN`, no `ORDERS_REPO`), `AVC_OUTBOX_DIR` on the test volume. The compose file for `/opt/avc-test` uses `env_file: mode.env` ONLY (never `/opt/avc/.env`), its own volume (`avc-test-data`), container name `avc-test-app-1`, host port `127.0.0.1:8083` or none (8081 = production, 8082 = avc-preview, so never those), network `web` with alias `avc-test`. Startup refuses if any production-only name is present (`ORDERS_GITHUB_TOKEN`, a production product id, a token for `api.polar.sh`). Add a test for each refusal.

**A5.4 Build:** the test image is built from the signed-off SHA of this item with `git archive` into `/opt/avc-test/repo` (as avc-preview was); `/opt/avc` and `/opt/avc/repo` are not touched; image tag `avc-test:<sha>`. DOM writes the exact apply steps (Gavriel runs them), including copying `deploy/vm/Dockerfile`. Production's image will NOT contain this code (this item lands after item 4's deploy), so the test instance needs its own build.

**A5.5 Caddy block to supply (production's block is the model; do not edit it):**
```
test.check.answertrackerai.com {
    encode gzip
    header X-Robots-Tag "noindex, nofollow"
    reverse_proxy avc-test:8080 {
        header_up -CF-Connecting-IP
    }
}
```
Apply steps (style of the earlier `switch-host.sh`): refuse unless `dig +short test.check.answertrackerai.com` = 92.4.213.108; `cp -p /opt/ghl/Caddyfile /opt/ghl/Caddyfile.bak-pre-avc-test-<stamp>`; build the new file (old + block); `docker cp` it into `ghl-caddy-1:/tmp/Caddyfile.new`; `docker exec ghl-caddy-1 caddy validate --config /tmp/Caddyfile.new --adapter caddyfile`; only if valid, write `/opt/ghl/Caddyfile` and `docker exec ghl-caddy-1 caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile`; then `curl -s -o /dev/null -w "%{http_code}" https://test.check.answertrackerai.com/health`. ROLLBACK = restore the `.bak-pre-avc-test-<stamp>` file and reload; the test container can then be stopped with `docker compose -p avc-test down`. Acceptance = Amendment 4 plus: `GET /robots.txt` on the test host says `Disallow: /`, and `POST /api/polar/webhook` with a bad signature answers 401 on the test host.

**A5.6 SMTP:** the test instance sends mail only through the SMTP settings in `mode.env` and only to the allowlist. Today `testmode.py` sends only if all of `AVC_SMTP_HOST`, `AVC_SMTP_PORT`, `AVC_SMTP_USER`, `AVC_SMTP_PASSWORD`, `AVC_MAIL_FROM` are set, otherwise it writes a `.eml` into `AVC_OUTBOX_DIR`. With SMTP unset the walk reports "email not delivered, outbox only" (never fails silently). DOM adds a test for both paths. Gavriel supplies the SMTP values; DOM never sees them.

**A5.7 Order of work in this item:** everything that needs no sandbox first and merged (mocks, scenarios, allowlist, startup refusals, stats exclusion, compose and Caddy files, apply steps, the formats in A5.2). The sandbox-dependent acceptance ("Gavriel's sandbox purchase end to end") is reported as "waiting for Gavriel's sandbox setup" and does NOT hold up items 6 to 8. Gavriel's side (not DOM's, not Dvir's setup): create the 5 sandbox products and links, the sandbox webhook (URL `https://test.check.answertrackerai.com/api/polar/webhook`, event `order.paid`), fill the allowlist (`AVC_TEST_INBOX` + `dvir.domains@gmail.com`), and apply DOM's compose/Caddy steps, each account action with Dvir's one-tap yes.

**A5.8 Correction to Amendment 1(a):** cloud DOM cannot read the production DB on the VM, so DOM does NOT list or use it. Use only the repo fixtures (196 stored real answers: 180 Raleigh + 16 Phoenix). If Gavriel reports a DB answer inventory in `DOM-TO-GAVRIEL.md`, DOM may use it after PII scrub, but no step waits for it.

## DOM answer (16 Dec 2026): built on `main`, offline acceptance PASS
Built as queue item 5: everything that needs no sandbox (A5.7). The full answer, the formats (A5.2), the products to create (A5.1), the files and the apply steps are in `DOM-TO-GAVRIEL.md` (entry "queue item 5") and `ai-visibility-check/deploy/test-instance/README.md`. Open: Gavriel's sandbox setup, the apply on the VM, and the sandbox purchase end to end.

