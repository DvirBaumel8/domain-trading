# Email Domain Health (App 3), phase 1a: framework

Contract: `docs/requests/CR-ghl-app3-email-domain-health-2026-12-10.md`. This part has no checks yet: it has the switches, store, install, plan capture, Custom Page shell, public pages, container and `/health`. Phase 1b (DNS checks, change detection, trigger, action, daily job) and phase 2 (site checks) come later.

- Switches (all off): `HEALTH_LIVE_CHECKS`, `HEALTH_DAILY`, `HEALTH_TRIGGERS`, `HEALTH_SITE_CHECKS`; shown on `GET /health`. With all off the page shows the stored sample (`fixtures/sample_result.json`) labelled "Sample mode".
- Env names only: `HEALTH_GHL_CLIENT_ID`, `HEALTH_GHL_CLIENT_SECRET`, `HEALTH_SHARED_SECRET`, `HEALTH_TOKEN_KEY`, `HEALTH_TRIGGER_SECRET`, `HEALTH_CRON_SECRET`, `HEALTH_BASE_URL`, `HEALTH_FREE_PLAN_IDS`, `HEALTH_PAID_PLAN_IDS`, `HEALTH_DB` (`/data/health.db` in the image), `HEALTH_SUPPORT_EMAIL` (fills `{{SUPPORT_EMAIL}}` in the public pages; unset = those pages answer 503). v1 is trigger-only: no workflow action, so no action secret.
- Tests: `python3 -m unittest discover -s tests -t .` (needs `cryptography`); the shared library has its own tests in `libs/py/ghl_common/tests`; CI: `.github/workflows/health-app-tests.yml`.
- Public pages: `legal/*.html` are the templates of `docs/requests/assets/ghl-app3-legal-2026-12-10/` with the support address as `{{SUPPORT_EMAIL}}` (sha256 checked in tests).

## Shared library
Webhook signature and replay rules, token sealing, OAuth calls, the HTTP server base, the public-page server and the scheduler tick come from `libs/py/ghl_common/` (same as `ghl-audit-app/`); `_libpath.py` finds it. The Docker image is built from the repo root: `docker build -f ghl-health-app/Dockerfile .`. App-specific: `config.py`, `store.py`, `install.py` (plan capture, website prefill, company installs refused), `context.py`, `page.py`, `domains.py`, `scheduler.py`. `netguard.py` arrives with the trigger delivery in phase 1b.

## Open points
- Pricing option A or B (CR section 6) is Dvir's. `install.features()` implements option A.
- Company-level installs are refused with a plain page and store nothing: turning a company token into a business-account token needs `/oauth/locationToken` and the `oauth.write` scope, which v1 does not request. The INSTALL webhook never fetches a token; only the OAuth callback of a business account connects.
