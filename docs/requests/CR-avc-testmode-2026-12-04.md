# CR-avc-testmode-2026-12-04: AVC $0 test mode for the whole customer path

Status: DOM request 2026-12-04; default case updated 2026-12-04 after C2 (#218) and the golden set (#221, `a8d1bc86`) landed. Build on main; reuse the golden cases and replay. The default case is `synthetic-dental-often` (0 blank). `raleigh-dental` is still a valid `--case`, but C2 holds any paid run with more than 10% blank answers (Raleigh has 2 of 15), so that case must come back `held` with no report email. Do not weaken the hold. Open ONE PR to main; do not push to main; do not deploy. No network, no paid engine calls, no real email in code or tests.

## Why
The hardening loop needs one trigger that walks a whole order the way a customer does (payment, intake, run, report, email) at $0, and returns the order id, the report link and the delivery status.

## Decisions already made (do not change)
- Payment is a **simulated Polar `order.paid` webhook**, signed with a per-run test secret (Standard Webhooks, same as `site/polar_adapter.verify`) and posted to the real `/api/polar/webhook` handler. **No Polar sandbox, no Polar account, no Polar API call, and no switch or option for one.**
- The test inbox comes from env **`AVC_TEST_INBOX`**. Never commit a real address; `.env.example`/docs use `test-inbox@example.com`.
- Customer email outside test mode is NOT approved yet (that is C7). This PR must not make the server email any customer.

## Env
- `AIVIS_TEST_MODE` - exact value `1` turns test mode on. Off by default. Docs say: never set on the production server.
- `AVC_TEST_INBOX` - required while test mode is on; the only address test mode will ever email.
- `AVC_TEST_TOKEN` - optional, >= 24 chars; enables the test endpoint (below).
- `AVC_OUTBOX_DIR` - where emails are written when no mail transport is set (command default: `<out>/outbox`).
- Optional mail transport for test mode only: `AVC_SMTP_HOST`, `AVC_SMTP_PORT`, `AVC_SMTP_USER`, `AVC_SMTP_PASSWORD`, `AVC_MAIL_FROM`. Unset -> outbox.

## Build
1. **Replay run.** A test order (record field `test: true`, created only by the test command or endpoint while test mode is on) runs through the real `delivery.on_paid` -> job -> `jobs.build_report` path, but with a stored-answer replay provider for a golden case (default `synthetic-dental-often`) and the case's roster from the fixture (no NPPES call). The paid providers are never constructed for a test order; cost is $0; the paid gate (`AIVIS_ALLOW_PAID`, engine keys) is not needed and not loosened for normal orders. Normal (non-test) orders behave exactly as today. If main already has a stored-answer reuse path (cost-control PR), use it.
2. **Delivery email** (new small module, e.g. `site/delivery_email.py`): composes "your report is ready" with the report link (`/r/<token>`, absolute with `AIVIS_PUBLIC_BASE_URL` or the local origin). Rules, checked in this order:
   - test mode off -> refuse (status `disabled`): customer email is not live.
   - test mode on and the recipient is not exactly `AVC_TEST_INBOX` (case-insensitive, trimmed) -> refuse (status `refused`), send nothing, alert once.
   - SMTP vars complete -> send via SMTP (status `sent`), else write an RFC 822 `.eml` file to `AVC_OUTBOX_DIR` (status `outbox`).
   Never log the address or credentials; the status record keeps a sha256 of the recipient only.
3. **One command:** `python3 ai-visibility-check/scripts/testmode_order.py --out DIR [--case synthetic-dental-often]`. It refuses unless `AIVIS_TEST_MODE=1` and `AVC_TEST_INBOX` are set. In its own process it uses a local orders store under `DIR/store` and turns off every external channel (unset `ORDERS_REPO`, `ORDERS_GITHUB_TOKEN`, the GitHub alert token and `ORDER_ALERT_WEBHOOK_URL`; alerts go to `DIR/alerts.log`), generates a random `whsec_` test secret, starts the real server on 127.0.0.1 (as `tests/server_base.py` does), then: POST `/api/intake` (business, city and niche from the case, email = `AVC_TEST_INBOX`), POST the signed `order.paid` webhook for the base product id from `site/products.py`, waits for `ready`, fetches `/r/<token>`, saves `DIR/report.html` and `DIR/report.pdf`, and prints and writes `DIR/result.json`:
   `{order_id, status, report_url, report_path, pdf_path, delivery_status, outbox_file, polar_event_id, case, engine_calls: 0, spent_usd: 0}`. Exit code 0 only if status is `ready` and delivery is `outbox` or `sent`.
4. **Optional endpoint:** `POST /api/test/order` with `Authorization: Bearer <AVC_TEST_TOKEN>` does the same in the running server and returns the same JSON. 404 unless `AIVIS_TEST_MODE=1` and the token is set (>= 24 chars) and matches (constant-time). `/health` adds a boolean `test_mode`.

## Tests (new file `ai-visibility-check/tests/test_testmode.py`)
1. Whole path: the command's main function, with sockets limited to loopback, returns `ready` + `outbox`, a readable report, an `.eml` addressed only to `AVC_TEST_INBOX` that contains the report link, `engine_calls == 0`.
2. The report's numbers equal the golden `summary.json` of the same case (score, target hits, answers, other businesses).
3. Bad signature -> 401 and no order paid; replayed webhook id -> no second run.
4. Refusals: test mode on + other recipient -> `refused`, no file; test mode off -> `disabled`; command refuses without `AIVIS_TEST_MODE=1` or `AVC_TEST_INBOX`.
5. Endpoint is 404 with test mode off, token unset, short or wrong; works with it on.
6. Paid provider classes patched to raise are never constructed; a normal (non-test) order with test mode on still follows today's gate.

## PR description
The command, an example `result.json`, the env vars, local test counts for both test folders, and ruff.
