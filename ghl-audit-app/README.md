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
| `config.py` | Env settings and caps |
| `tests/` | `test_scans.py` (form, action, failures, limits, billing, safety), `test_netguard.py` (no redirects, vetted IP, drift), `test_followup.py` (not_installed, bot check, name, spend cap on stored answers), `test_trigger.py` (subscribe, fire, delete), `test_install.py` (install, refresh, failed refresh, uninstall, reinstall, bad signature, isolation, token-free logs; mocked HighLevel), `test_copy.py` (forbidden words, no promises, distinct from app 1) |
| `listing/LISTING.md`, `SCOPES.md`, `ci/audit-app-tests.yml` | Draft listing, scopes and why, CI file to install by hand |

## Limits (all env, all enforced before any work)

`AUDIT_IP_DAILY` 5, `AUDIT_VISITOR_DAILY` 3 (hash of email; for the action, of the contact id), installer day and month caps (`day_cap` / `month_cap` on the installer, defaults `AUDIT_DEFAULT_DAY_CAP` 50 and `AUDIT_DEFAULT_MONTH_CAP` 500, never above `AUDIT_MAX_DAY_CAP` 200 and `AUDIT_MAX_MONTH_CAP` 2000), and `AUDIT_GLOBAL_SPEND_CAP_USD` (20 per UTC month, all installers; `AUDIT_COST_PER_SCAN_USD` is reserved before work and settled to the measured cost). Failed attempts still count against IP and visitor limits, not against the installer's caps or the bill.

## Not built yet

- "Report ready" trigger, how it works: when an installer adds the trigger to a workflow, HighLevel POSTs CREATED / UPDATED / DELETED with `triggerData.targetUrl` and `extras.locationId` / `workflowId` to `/trigger/subscribe`; the app stores the target (table `trigger_targets`, https on `services.leadconnectorhq.com` only) and, after each completed scan, POSTs the event to every stored target of that installer. Still to verify in a draft app: the exact field that names the event, whether the Subscription URL can carry our secret header, and whether the execute call needs an auth header.
- Action request signing: the action uses a shared secret header; replace with the platform's signature once confirmed.
- Installer settings screen (an install creates default settings; edit them with `Store.put_installer`). A scheduler for `Installs.refresh_due()` (tokens also refresh on first use).
- Hosting: Oracle Always Free VM only; nothing deployed.

## Install and connection (code and tests only; nothing created in the portal)

**Behavior.** Install (agency or sub-account) -> tokens stored encrypted per location (Fernet, key `AUDIT_TOKEN_KEY`; the ciphertext is bound to its location id) -> the form for that location works. Tokens refresh when under 10 minutes remain. A rejected refresh (4xx, or an answer naming another location) marks the install `needs_reconnect`; a network or 5xx failure keeps the still-valid token and retries, and marks it once the token has expired. `needs_reconnect` and `uninstalled` both make the form, the action and the lead webhook answer `not_installed` (no scan, charge, CRM call, webhook or event). Uninstall deletes the tokens and the trigger targets and keeps a token-free status row and the scan ledger; the agency's settings row stays for a reinstall. A company uninstall removes the company token and every sub-account under it. Webhook ids are remembered, so a replay does nothing. Rows written by hand (never through the install flow) keep the old webhook-only path. Logs carry location ids, statuses and HTTP numbers only.

**Install types.** With the five approved scopes the supported path is a **location-level install** (token response `userType` = `Location`). An agency-level install (`userType` = `Company`) also needs `oauth.write` to mint location tokens (`POST /oauth/locationToken`, which the INSTALL webhook for future locations uses too). That is one more scope than Dvir approved, so it stays off until he says yes; no scope was added. The Company branch of the callback is kept and takes the location ids from `approvedLocations` in the token response (validated); it never calls `/oauth/installedLocations` (needs `oauth.readonly`).

**Code exchange and keys.** The `authorization_code` exchange sends `redirect_uri` (`<AUDIT_BASE_URL>/oauth/callback`), as the official `POST /oauth/token` schema lists. The two Ed25519 webhook keys match HighLevel's Webhook Integration Guide (key rotation 21 Dec 2026 07:30 UTC; both are accepted). The legacy RSA `X-WH-Signature` is not accepted.

**Refresh race.** HighLevel rotates the refresh token on use, so a double refresh can brick an install. `Installs.token` holds a per-location lock, and tests prove one refresh for two concurrent callers and a clean uninstall during a refresh. The lock is per process: run **one app process (and one `refresh_due` caller) per database**, because refresh tokens rotate. Several processes on one database are not covered.

**State / CSRF.** HighLevel's install URL template has no `state` parameter, and installs started from the marketplace go straight to our redirect URI with `code`. The callback trusts only a single-use `code` that must be exchanged with the client secret, and it binds nothing to a browser session. A forged callback can therefore only connect a location the forger already controls. No code change.

**Setup page.** `GET /setup/<location>?k=<signature>`: status (connected / needs reconnect / not connected), the form link and the embed snippet. The signature is an HMAC of the location id with `AUDIT_SETUP_SECRET`; a location install redirects there after the callback, a company install lists a link per sub-account. An in-HighLevel custom page (encrypted user context, as in `ghl-app/page.py`) is not built.

**Env** (all unset by default; install routes answer `not_configured`): `AUDIT_GHL_CLIENT_ID`, `AUDIT_GHL_CLIENT_SECRET`, `AUDIT_TOKEN_KEY`, `AUDIT_SETUP_SECRET`, `AUDIT_BASE_URL`, optional `AUDIT_WEBHOOK_ED25519_KEYS` (blank = HighLevel's two published keys). `AUDIT_LIVE_AI` and `AUDIT_LIVE_BILLING` stay off.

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
