# AVC test instance (`test.check.answertrackerai.com`)

A second copy of the AI Visibility Check site where anyone on the test allowlist can walk the whole purchase like a customer and
spend $0: free check, Buy, Polar **sandbox** checkout, intake, report email. Request: `docs/requests/CR-avc-e2e-customer-test-mode-2026-12-14.md`
(Amendments 1-5). DOM supplies these files; Gavriel applies them on the VM with Dvir's yes. DOM never touches the VM.

## What the test host does differently (`AIVIS_TEST_MODE=1` and `AVC_TEST_INSTANCE=1`)
`AIVIS_TEST_MODE=1` alone is the in-process walk host (`POST /api/test/order`, `scripts/testmode_order.py`, the `qa/` sandbox): its
free check keeps the normal engine path and startup refuses nothing. The stored-answer free check and the startup refusals below
need `AVC_TEST_INSTANCE=1` as well; `apply.sh` refuses a `mode.env` without it.
- **Free check:** answers come from stored scenarios (`engine/tests/fixtures/golden/testmode/scenarios.json`, built from real
  stored answers by `scripts/build_test_scenarios.py`); no AI or search vendor is called, no register lookup; the result says `test: true`.
- **Checkout:** every Buy button goes to `/go/<key>`, which shows only the sandbox link from `AVC_POLAR_SANDBOX_LINKS`. A production
  checkout link never appears on a page, in `config.js` or at `/go/`.
- **Payment:** a signed sandbox `order.paid` for `AVC_POLAR_SANDBOX_PRODUCT_CHECK` turns the matching intake into a scenario order
  (`test_case: scenarios:<seed>`): 10 questions x 3 engines from stored answers, `engine_calls 0`, `spent $0`. A production product
  id is refused (unknown product, nothing runs). Any other payment keeps today's gate.
- **Email:** only to an address on `AVC_TEST_EMAIL_ALLOWLIST` (exact addresses, case-insensitive; default `AVC_TEST_INBOX` alone).
  Anything else is refused and logged as `refused_recipient`. SMTP set: sent; SMTP unset: a `.eml` in `AVC_OUTBOX_DIR` and the
  order says `outbox` ("email not delivered, outbox only").
- **Never counted:** no visitor, check, click, order or attribution count, no lead line; a TEST strip and noindex on every page,
  `X-Robots-Tag: noindex, nofollow` on every response, `robots.txt` = `Disallow: /`.
- **Startup refusals** (`site/testmode.py` `startup_problems`): test mode with a production-only name, a production Polar product id
  or `buy.polar.sh` / `api.polar.sh` value, `AIVIS_ALLOW_PAID=1` or the production base URL; and production with any test-only name
  (`AVC_TEST_INSTANCE`, `AVC_TEST_EMAIL_ALLOWLIST`, `AVC_POLAR_SANDBOX_LINKS`, `AVC_POLAR_SANDBOX_PRODUCT_CHECK`, `POLAR_SANDBOX_TOKEN`). The process exits 2
  and names the setting, never its value. `deploy/golive_check.py` also says `test mode: broken` for the production cases.

## Formats
- `AVC_POLAR_SANDBOX_LINKS`: one-line JSON object, keys from `payLinkCheck`, `payLinkAgency1`, `payLinkAgency5`, `payLinkAgency10`,
  `payLinkAgency25`; each value a sandbox checkout link `https://sandbox-api.polar.sh/v1/checkout-links/polar_cl_<id>/redirect`
  (the link Polar's sandbox dashboard gives for a checkout link). Other keys or hosts are ignored.
- `AVC_POLAR_SANDBOX_PRODUCT_CHECK`: the sandbox product id (UUID) of the $149 check.
- Agency packs: `AIVIS_AGENCY=1` and `AIVIS_AGENCY_PRODUCT_<1|5|10|25>` set to the **sandbox** pack ids (the production ids are refused).
- Sandbox API base: `https://sandbox-api.polar.sh` (token name `POLAR_SANDBOX_TOKEN`; the site itself makes no Polar API call).

## Files
- `compose.yml`: project `avc-test`, container `avc-test-app-1`, image `avc-test:<sha>`, `env_file: mode.env` only, volume
  `avc-test-data`, `127.0.0.1:8083`, network `web` with alias `avc-test`.
- `Caddyfile.block`: the new site block (automatic HTTPS from the existing Caddy). Production's blocks are not edited.
- `mode.env.example`: the names Gavriel fills in `/opt/avc-test/mode.env` (root, chmod 600).
- `apply.sh <sha>`: checks DNS and `mode.env`, builds from the signed-off commit with `git archive` of the public repo into
  `/opt/avc-test/repo`, starts the container, appends the Caddy block after a backup and `caddy validate`, reloads, then prints the
  acceptance checks (test `/health` 200, `robots.txt`, bad-signature webhook 401, noindex header, production `/health` 200 and
  production `git_sha` unchanged).
- `rollback.sh`: restores the newest `Caddyfile.bak-pre-avc-test-<stamp>`, validates, reloads, and stops the test instance.

## Headless walk (weekly QA)
`POST https://test.check.answertrackerai.com/api/test/order` with `Authorization: Bearer <AVC_TEST_TOKEN>` (body `{"case": "<id>"}`
optional). Same walk in-process; the result JSON gives status, delivery status, engine calls and spend.
