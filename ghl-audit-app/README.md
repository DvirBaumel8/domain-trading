# ghl-audit-app: AI Visibility Prospect Audit (draft, not submitted)

A one-off lead-magnet scan. A visitor fills a funnel form, or a workflow action runs on a contact; the business is checked once; the installer gets the lead with a score and a report link; the installer is charged for each completed scan. It is **not** a monitor of an installed account (that is `ghl-app/`, "AI Visibility Tracker"). Separate folder, name, listing, scopes and host; nothing here touches app 1.

Python 3.12+, stdlib plus `cryptography` (token encryption, webhook signatures; `pip install cryptography`). Run `python3 app.py`; test `python3 -m unittest discover -s tests -t .` (from this folder).

**No live AI, no live billing.** The only scanner reads stored answers (`fixtures/stored_answers.json`). `AUDIT_LIVE_AI=1` makes every scan fail with `live_ai_not_approved`; no live scanner exists. `AUDIT_LIVE_BILLING` defaults to off (the charge is recorded as `disabled` and never posted). Both need Dvir's later written approval and a spend cap.

| File | Job |
|---|---|
| `app.py` | Server and routes: `/f/<installer>` form, `POST /f/<installer>/scan`, `POST /action/run` (header `X-Audit-Action-Secret`), `POST /trigger/subscribe` (header `X-Audit-Trigger-Secret`, from `AUDIT_TRIGGER_SECRET`; 503 when unset), `/r/<scan>?k=` report, `/usage/<installer>?k=` scans used versus caps |
| `service.py` | One scan in order: limits and reservation, scan, delivery, one charge, one event. Blocked, failed or undelivered scans stop before the charge and the event |
| `botcheck.py` | Public-form bot check: hidden field plus signed timestamp (4 s minimum; `AUDIT_FORM_SECRET` or a per-process key). No third party |
| `install.py` | Install and connection: `GET /oauth/callback`, `POST /webhooks/ghl` (Ed25519 `X-GHL-Signature`), `GET /setup/<location>?k=` (signed setup page: status, form link, embed snippet), `Installs.token(location)` (refresh before expiry, tokens encrypted per location) |
| `store.py` | SQLite: installer settings, scan ledger, `installs`, `company_tokens`, `webhooks_seen`. Visitor email is never stored (hash only) |
| `scan.py` | Questions, named / not named, score = share of questions that name the business. Stored-answer scanner only |
| `crm.py` | CRM calls through one injectable transport (contact, note, tag, field, charge, webhook, event). The API transport uses no proxy and follows no redirect |
| `netguard.py` | Outbound POST to installer-supplied or trigger URLs: https, port 443, no userinfo, no redirects (any 3xx fails), host resolved once and every address vetted, connect to the vetted IP with TLS and Host kept on the name. Block list copied from `ai-visibility-check/engine/aivis/safe_fetch.py` (a test fails if it drifts) |
| `texts.py` | Every visitor and installer-client string; the one place the wording test reads |
| `scheduler.py` | `tick(store, installs, crm, now)`: the two scheduler jobs, the lease, the status (see Scheduler) |
| `deploy/scheduler/` | `tick.py`, `audit-tick.service`, `audit-tick.timer`, `INSTALL.md`: the external systemd timer that posts to `/cron/tick` |
| `config.py` | Env settings and caps |
| `tests/` | `test_scans.py` (form, action, failures, limits, billing, safety), `test_netguard.py` (no redirects, vetted IP, drift), `test_followup.py` (not_installed, bot check, name, spend cap on stored answers), `test_trigger.py` (subscribe, fire, delete), `test_concurrency.py` (lock isolation with writers, no raw `.db.` access, app-level token isolation), `test_webhook_replay.py` (replay rules, named reinstall sequences, migration), `test_scheduler.py` (7-day runs, notices, alert delivery status, lease, status), `test_install.py` (install, refresh, failed refresh, uninstall, reinstall, bad signature, isolation, token-free logs; mocked HighLevel), `test_copy.py` (forbidden words, no promises, distinct from app 1) |
| `listing/LISTING.md`, `SCOPES.md`, `ci/audit-app-tests.yml` | Draft listing, scopes and why, CI source copy (installed as `.github/workflows/audit-app-tests.yml`; the check is `audit-app-tests`, Python 3.12) |

## Limits (all env, all enforced before any work)

`AUDIT_IP_DAILY` 5, `AUDIT_VISITOR_DAILY` 3 (hash of email; for the action, of the contact id), installer day and month caps (`day_cap` / `month_cap` on the installer, defaults `AUDIT_DEFAULT_DAY_CAP` 50 and `AUDIT_DEFAULT_MONTH_CAP` 500, never above `AUDIT_MAX_DAY_CAP` 200 and `AUDIT_MAX_MONTH_CAP` 2000), and `AUDIT_GLOBAL_SPEND_CAP_USD` (20 per UTC month, all installers; `AUDIT_COST_PER_SCAN_USD` is reserved before work and settled to the measured cost). Failed attempts still count against IP and visitor limits, not against the installer's caps or the bill.

## Not built yet

- "Report ready" trigger, how it works: when an installer adds the trigger to a workflow, HighLevel POSTs CREATED / UPDATED / DELETED with `triggerData.targetUrl` and `extras.locationId` / `workflowId` to `/trigger/subscribe`; the app stores the target (table `trigger_targets`, https on `services.leadconnectorhq.com` only) and, after each completed scan, POSTs the event to every stored target of that installer. Still to verify in a draft app: the exact field that names the event, whether the Subscription URL can carry our secret header, and whether the execute call needs an auth header.
- Action request signing: the action uses a shared secret header; replace with the platform's signature once confirmed.
- Installer settings screen (an install creates default settings; edit them with `Store.put_installer`).
- Hosting: Oracle Always Free VM only; nothing deployed.

## Install and connection (code and tests only; nothing created in the portal)

**Behavior.** Install (agency or sub-account) -> tokens stored encrypted per location (Fernet, key `AUDIT_TOKEN_KEY`; the ciphertext is bound to its location id) -> the form for that location works. Tokens refresh when under 10 minutes remain. A rejected refresh (4xx, or an answer naming another location) marks the install `needs_reconnect`; a network or 5xx failure keeps the still-valid token and retries, and marks it once the token has expired. `needs_reconnect` and `uninstalled` both make the form, the action and the lead webhook answer `not_installed` (no scan, charge, CRM call, webhook or event). Uninstall deletes the tokens and the trigger targets and keeps a token-free status row and the scan ledger; the agency's settings row stays for a reinstall. A company uninstall removes the company token and every sub-account under it. Webhook ids are remembered, so a replay does nothing. Rows written by hand (never through the install flow) keep the old webhook-only path. Logs carry location ids, statuses and HTTP numbers only.

**Install types.** With the five approved scopes the supported path is a **location-level install** (token response `userType` = `Location`). An agency-level install (`userType` = `Company`) also needs `oauth.write` to mint location tokens (`POST /oauth/locationToken`, which the INSTALL webhook for future locations uses too). That is one more scope than Dvir approved, so it stays off until he says yes; no scope was added. The Company branch of the callback is kept and takes the location ids from `approvedLocations` in the token response (validated); it never calls `/oauth/installedLocations` (needs `oauth.readonly`).

**Code exchange and keys.** The `authorization_code` exchange sends `redirect_uri` (`<AUDIT_BASE_URL>/oauth/callback`), as the official `POST /oauth/token` schema lists. The two Ed25519 webhook keys match HighLevel's Webhook Integration Guide (key rotation 21 Dec 2026 07:30 UTC; both are accepted). The legacy RSA `X-WH-Signature` is not accepted.

**Refresh race.** HighLevel rotates the refresh token on use, so a double refresh can brick an install. `Installs.token` holds a per-location lock, and tests prove one refresh for two concurrent callers and a clean uninstall during a refresh. The lock is per process: run **one app process (and one `refresh_due` caller) per database**, because refresh tokens rotate. Several processes on one database are not covered.

**State / CSRF.** HighLevel's install URL template has no `state` parameter, and installs started from the marketplace go straight to our redirect URI with `code`. The callback trusts only a single-use `code` that must be exchanged with the client secret, and it binds nothing to a browser session. A forged callback can therefore only connect a location the forger already controls. No code change.

**Setup page.** `GET /setup/<location>?k=<signature>`: status (connected / needs reconnect / not connected), the form link and the embed snippet. The signature is an HMAC of the location id with `AUDIT_SETUP_SECRET`; a location install redirects there after the callback, a company install lists a link per sub-account. An in-HighLevel custom page (encrypted user context, as in `ghl-app/page.py`) is not built.

**Env** (all unset by default; install routes answer `not_configured`): `AUDIT_GHL_CLIENT_ID`, `AUDIT_GHL_CLIENT_SECRET`, `AUDIT_TOKEN_KEY`, `AUDIT_SETUP_SECRET`, `AUDIT_BASE_URL`, optional `AUDIT_WEBHOOK_ED25519_KEYS` (blank = HighLevel's two published keys). `AUDIT_LIVE_AI` and `AUDIT_LIVE_BILLING` stay off.

### Webhook replay

INSTALL and UNINSTALL are signed (Ed25519), but a signed body can be sent again. Rules in `Installs.webhook`:

- **Freshness.** A payload with a `timestamp` (ISO 8601, or epoch seconds or milliseconds) older than `AUDIT_WEBHOOK_MAX_AGE` (default 300 s, our clock) or more than 60 s in the future is refused: `400` with error code `stale_webhook`, nothing changes and nothing is claimed. An unreadable timestamp counts as none.
- **With a `webhookId`:** the id is claimed once and kept with no expiry; a repeat answers `200 {"duplicate": true}` and does nothing.
- **Without a `webhookId`:** the claim is `wh:<sha256 of the raw body>` in the same table (`webhooks_seen`), so the same body twice is one effect. HighLevel's published INSTALL and UNINSTALL examples carry **no** `webhookId` and **no** `timestamp`, so this body-hash rule is what protects those. Hash claims remember their location (column `location_id`) and are never deleted, not even by a fresh OAuth install: a captured signed body (with a current timestamp, or with none) cannot be applied again after a reinstall. Id claims are never deleted.
- **Honest limit.** A second, byte-identical UNINSTALL with neither `webhookId` nor `timestamp` cannot be told apart from a replay, so it is treated as a duplicate. If HighLevel really did uninstall, the next token refresh fails, the location becomes `needs_reconnect`, scans and charges stop, and the operator notice goes out (`tests/test_scheduler.py`, `TestDuplicateUninstallThatWasReal`).
- **A bare INSTALL cannot reconnect.** For a location whose status is `uninstalled`, an INSTALL is applied only with a fresh timestamp or an unseen `webhookId`; otherwise `200 {"ok": true, "ignored": true}` and the location stays `uninstalled` until the OAuth callback runs again. A repeated UNINSTALL on an uninstalled location is a no-op.
- A failure while processing releases the claim (id or hash), so HighLevel's retry is processed.

### Scheduler

The app does not schedule itself: an external timer (`deploy/scheduler/`, systemd on the Always-Free host, see its `INSTALL.md`) posts `POST /cron/tick` every 5 minutes with header `X-Cron-Secret`. The secret is compared in constant time against `AUDIT_CRON_SECRET`; unset = `503`, wrong = `401`; it is never logged or returned. `GET /cron/status` (same header) returns the last run.

| Env | Default | Meaning |
|---|---|---|
| `AUDIT_CRON_SECRET` | unset | shared secret of `/cron/tick` and `/cron/status` (server env only) |
| `AUDIT_REFRESH_AHEAD` | 86400 | seconds: connected locations expiring within this are looked at; a token is renewed once under 10 minutes remain (`REFRESH_MARGIN`), so about once a day with a 5-minute timer, with no visitor traffic |
| `AUDIT_CHARGE_RETRY_DAYS` | 7 | only completed scans younger than this are retried |
| `AUDIT_CHARGE_RETRY_MIN` | 15 | at most one try per scan per this many minutes |
| `AUDIT_CHARGE_MAX_TRIES` | 700 | a scan is given up after this many tries; 700 x 15 min is longer than the 7 days, so by default the 7 days end it. A charge still pending then sends one `charge_unposted` notice |
| `AUDIT_ALERT_WEBHOOK_URL` | unset | https only, through `netguard`; one JSON notice `{"event":"needs_reconnect","location_id":...}` per location and one `{"event":"charge_unposted","scan_id":...,"location_id":...}` per charge still pending after the retry window, no tokens; a failed delivery is retried on later ticks (5 min, doubling to 1 h, 12 tries, then dropped; table `alert_outbox`) |
| `AUDIT_WEBHOOK_MAX_AGE` | 300 | seconds (see Webhook replay) |

- **Jobs.** (1) renew tokens, (2) retry pending charges. Each runs in its own `try/except`: a crash in one never stops the other; it is counted and logged by exception type only. Nothing in a tick calls the paid AI engine.
- **Retry state is in SQLite** (`scans.charge_tries`, `scans.charge_last_try`), so a restart or a repeated tick cannot make a second charge; the charge keeps `eventId` = scan id. A scan whose location is not `connected` is skipped.
- **Failed renewal.** A rejected refresh makes the location `needs_reconnect` (scans and charges stop). On that transition one operator notice is sent (flag `installs.reconnect_notified`, set whether or not a URL is configured, cleared when the location reconnects through OAuth).
- **Single instance.** Table `scheduler_lease`: one conditional `UPDATE` under the store lock takes a 10-minute lease; a second caller (another process, another start) gets `{"ran": false, "reason": "lease_held"}`. The lease is released at the end of the tick, and expires by itself if the holder dies. The one-process-per-database rule for refresh tokens stays.
- **Status without logs.** Table `scheduler_status`: last run time, renewed, failed, retried, charged, errors, last error type. Counts and a type name only: never a token, secret or ciphertext (tested).

### What Dvir or Gavriel must create later in the portal (one pass, after app 1's review)

1. A **new draft app** (never app 1, `6b12dd709ea384380ccfbb57`), install distribution: UNVERIFIED which Who-can-install setting produces location-level installs only (pick that one; see Install types).
2. **Redirect URL:** `<AUDIT_BASE_URL>/oauth/callback`
3. **Webhook URL (app webhooks):** `<AUDIT_BASE_URL>/webhooks/ghl`, events **INSTALL** and **UNINSTALL**.
4. **Scopes** (exactly these five; reasons in `SCOPES.md`): `charges.write`, `contacts.readonly`, `contacts.write`, `workflows.readonly`, `locations.readonly`. `locations.readonly` reads the sub-account name to label the default form.
5. Copy **client id** and **client secret** into `AUDIT_GHL_CLIENT_ID` / `AUDIT_GHL_CLIENT_SECRET` (server env only), make up `AUDIT_TOKEN_KEY` and `AUDIT_SETUP_SECRET` (long random strings).
6. The trigger and action URLs (`/trigger/subscribe`, `/action/run`) are separate and listed above.

### UNVERIFIED HighLevel points (taken from `ghl-app/oauth.py` or memory)

- `POST /oauth/token` for refresh sends `user_type`; not checked against the docs.
- Which Who-can-install setting in the portal produces location-level installs only.
- `approvedLocations` and `userType` in the token response come from the official token docs but were not seen live.
- INSTALL and UNINSTALL payload fields (`type`, `locationId`, `companyId`, `webhookId`) and that a company-level UNINSTALL carries `companyId` without `locationId`.
- That the INSTALL webhook may arrive before the OAuth callback (handled: it waits for the callback unless a company token exists).
- Token lifetimes: the 10-minute refresh margin assumes access tokens last about a day.

## Switches and cost

Every switch is OFF by default. With all of them off the app needs no key, makes no AI call, posts no charge and answers from `fixtures/stored_answers.json`.

| Name | Default | Effect | On `/health` |
|---|---|---|---|
| `AUDIT_LIVE_AI` | off | The live scanner (arrives in a later part; today a scan with it on is refused `502 failed`, nothing booked) | `live_ai` |
| `AUDIT_LIVE_BILLING` | off | The usage charge to HighLevel (also needs `AUDIT_APP_ID` and `AUDIT_METER_ID`) | `live_billing` |
| `AUDIT_AI_PAUSE` | off | Kill switch, env form: `1` makes every scan answer `503 paused` before a row is reserved or a cost booked. Needs a restart. Only acts while `AUDIT_LIVE_AI` is on | `ai_paused` |
| `AUDIT_AI_KILL_FILE` | `ai.kill` in the folder of `AUDIT_DB` (none for `:memory:`) | Kill switch, file form: if the file exists, scans answer `503 paused`. Checked on every scan, no restart | `ai_paused` |
| `AUDIT_COST_PER_SCAN_USD` | 0.25 | Reserved before a scan and the booking when the scanner reports no valid cost. With `AUDIT_LIVE_AI` on, a lower value is raised to 0.25 | `cost_per_scan_usd` |
| `AUDIT_GLOBAL_SPEND_CAP_USD` | 20 | Monthly (UTC) cap on spend, all installers. `0` refuses every scan; an unparseable value is 20, never "no cap" | `spend_cap_usd`, `spend_month_usd` |

- **Cost.** About $0.25 a scan (3 questions x 2 engines). $20 / $0.25 = **80 scans a month; the 81st is refused** (`429 global_cap`).
- **Booking.** A finished scan books what the scanner really spent; a failed scan books what it spent before failing (a scanner with no or invalid cost books the reservation); stored-answer scans book 0. The reservation is still checked at the start, so a cap below $0.25 refuses even free scans.
- **Kill step (the operator's):** `touch <folder of AUDIT_DB>/ai.kill` (or the path in `AUDIT_AI_KILL_FILE`); `rm` it to resume.
- **Warnings.** `/health` lists `warnings`; `billing_on_ai_off` appears when `AUDIT_LIVE_BILLING` is on and `AUDIT_LIVE_AI` is off (it would charge for fixture answers). `/health` shows only booleans and numbers, never a key or secret.
