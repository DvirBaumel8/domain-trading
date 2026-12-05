# ghl-audit-app: AI Visibility Prospect Audit (draft, not submitted)

A one-off lead-magnet scan. A visitor fills a funnel form, or a workflow action runs on a contact; the business is checked once; the installer gets the lead with a score and a report link; the installer is charged for each completed scan. It is **not** a monitor of an installed account (that is `ghl-app/`, "AI Visibility Tracker"). Separate folder, name, listing, scopes and host; nothing here touches app 1.

Python 3.12+, stdlib only. Run `python3 app.py`; test `python3 -m unittest discover -s tests -t .` (from this folder).

**No live AI, no live billing.** The only scanner reads stored answers (`fixtures/stored_answers.json`). `AUDIT_LIVE_AI=1` makes every scan fail with `live_ai_not_approved`; no live scanner exists. `AUDIT_LIVE_BILLING` defaults to off (the charge is recorded as `disabled` and never posted). Both need Dvir's later written approval and a spend cap.

| File | Job |
|---|---|
| `app.py` | Server and routes: `/f/<installer>` form, `POST /f/<installer>/scan`, `POST /action/run` (header `X-Audit-Action-Secret`), `POST /trigger/subscribe` (header `X-Audit-Trigger-Secret`, from `AUDIT_TRIGGER_SECRET`; 503 when unset), `/r/<scan>?k=` report, `/usage/<installer>?k=` scans used versus caps |
| `service.py` | One scan in order: limits and reservation, scan, delivery, one charge, one event. Blocked, failed or undelivered scans stop before the charge and the event |
| `botcheck.py` | Public-form bot check: hidden field plus signed timestamp (4 s minimum; `AUDIT_FORM_SECRET` or a per-process key). No third party |
| `store.py` | SQLite: installer settings, scan ledger. Visitor email is never stored (hash only) |
| `scan.py` | Questions, named / not named, score = share of questions that name the business. Stored-answer scanner only |
| `crm.py` | CRM calls through one injectable transport (contact, note, tag, field, charge, webhook, event). The API transport uses no proxy and follows no redirect |
| `netguard.py` | Outbound POST to installer-supplied or trigger URLs: https, port 443, no userinfo, no redirects (any 3xx fails), host resolved once and every address vetted, connect to the vetted IP with TLS and Host kept on the name. Block list copied from `ai-visibility-check/engine/aivis/safe_fetch.py` (a test fails if it drifts) |
| `texts.py` | Every visitor and installer-client string; the one place the wording test reads |
| `config.py` | Env settings and caps |
| `tests/` | `test_scans.py` (form, action, failures, limits, billing, safety), `test_netguard.py` (no redirects, vetted IP, drift), `test_followup.py` (not_installed, bot check, name, spend cap on stored answers), `test_trigger.py` (subscribe, fire, delete), `test_copy.py` (forbidden words, no promises, distinct from app 1) |
| `listing/LISTING.md`, `SCOPES.md`, `ci/audit-app-tests.yml` | Draft listing, scopes and why, CI file to install by hand |

## Limits (all env, all enforced before any work)

`AUDIT_IP_DAILY` 5, `AUDIT_VISITOR_DAILY` 3 (hash of email; for the action, of the contact id), installer day and month caps (`day_cap` / `month_cap` on the installer, defaults `AUDIT_DEFAULT_DAY_CAP` 50 and `AUDIT_DEFAULT_MONTH_CAP` 500, never above `AUDIT_MAX_DAY_CAP` 200 and `AUDIT_MAX_MONTH_CAP` 2000), and `AUDIT_GLOBAL_SPEND_CAP_USD` (20 per UTC month, all installers; `AUDIT_COST_PER_SCAN_USD` is reserved before work and settled to the measured cost). Failed attempts still count against IP and visitor limits, not against the installer's caps or the bill.

## Not built yet

- Install and OAuth: `CRM` takes a token-provider function; the default has no tokens, so live CRM calls fail `not_installed`. Reuse the pattern of `ghl-app/oauth.py`; keep tokens encrypted.
- "Report ready" trigger, how it works: when an installer adds the trigger to a workflow, HighLevel POSTs CREATED / UPDATED / DELETED with `triggerData.targetUrl` and `extras.locationId` / `workflowId` to `/trigger/subscribe`; the app stores the target (table `trigger_targets`, https on `services.leadconnectorhq.com` only) and, after each completed scan, POSTs the event to every stored target of that installer. Still to verify in a draft app: the exact field that names the event, whether the Subscription URL can carry our secret header, and whether the execute call needs an auth header.
- Action request signing: the action uses a shared secret header; replace with the platform's signature once confirmed.
- Installer settings screen (today rows are written with `Store.put_installer`).
- Hosting: Oracle Always Free VM only; nothing deployed.
