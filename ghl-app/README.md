# ghl-app

GoHighLevel Marketplace app: for each installed sub-account, asks AI engines about that business every week (Free plan: every 2 weeks after the latest run, `GHL_FREE_EVERY_WEEKS`) and shows answers and trend on a page inside HighLevel. Python 3.12, `cryptography` for webhook signatures, no network in tests.

Run: `python3 app.py` (listens on `0.0.0.0`, port from `PORT`, default 8080). Test: `python3 -m unittest discover -s tests -t .`.

| File | Job |
|---|---|
| `app.py` | Server, `GET /health` (public: `{ok, version}`; the `features` list only with `Authorization: Bearer <GHL_CRON_SECRET>`); an unknown GET from a browser (`Accept: text/html`, not `/api/`) gets an HTML 404; collects routes from the modules below (`register(routes)`), so a module issue never edits it |
| `landing.py` | Public site: `GET /` landing page (price, picture and install button only when `GHL_LISTING_URL` and `GHL_PRO_PRICE_USD` are both set, after the Marketplace approval; engines from `tiers.listed_engines()`), `/favicon.ico` (the 64 px logo), `/robots.txt`, `/sitemap.xml`, `/llms.txt` (bodies from `ghl_common.public`); `tests/test_landing.py` |
| `legal.py` | `/privacy`, `/terms`, `/support`, the `/oauth/success` page and the install error page; engine names follow `tiers.listed_engines()` (Perplexity only while its key is set), the first-check line follows `GHL_APP_ENABLED` |
| `ops.py` | `GET /api/ops/version` (`Authorization: Bearer <GHL_CRON_SECRET>`; `{app, version, sha}` from env `GIT_SHA`, a Docker build arg); else 404 |
| `config.py` | Every setting from env with safe defaults; `status(feature)` gives `configured` or `not_configured` |
| `oauth.py` | Install, token refresh and lifecycle webhooks, saved through the shared Store |
| `store.py` | The one shared Store (`get_store()`): installs, encrypted tokens, prompts, runs, spend, run claims; numbered migrations |
| `tiers.py` | Plans: `effective_plan`, `entitlements` (engines, prompts, cadence, locations per agency) |
| `runs.py` | Weekly runs (`YYYY-Www`), the four engine callers, scaling spend caps; claims and spend live in the shared Store |
| `page.py` | The in-app page (`GET /page`, `POST /page/view`, prompts, Run now): header with logo and business name, engine cards, trend chart, prompts table with `#2 of 5` positions and source domains |
| `static/` | `page.css`, `page.js`, `logo-64.png`, `logo-512.png`, served from `/page/static/` |
| `tools/seed_sample.py`, `tools/render_sample.py` | Fictional sample business (dummy keys, no network) and a local render of the page for screenshots: `python3 tools/render_sample.py [OUT_DIR]` |
| `tests/test_base.py` | Health, config, stubs register |
| `tests/test_page_polish.py` | Page polish contract on the sample (chart, positions, business name, labels, look, Gemini note) |
| `tests/test_page_polish_r2.py` | Page polish round 2: stacked cards below 600px, editor rows and auto-grow, distinct chart series, Free cadence (latest run + N weeks), table fit |
| `tests/test_page_polish_r3.py` | Page polish round 3: trend chart readable at 320-600px (three SVG variants from one function under one role="img" wrapper, one shown by the stylesheet; effective label size 11.3-18 CSS px at every width 320-600, with and without a 15px scrollbar; x-label thinning rule) |
| `Dockerfile`, `docker-compose.yml`, `.env.example` | Portable run: app + SQLite on a volume; build from the repo root, build arg `GIT_SHA` |
| `tools/pg_export.sql`, `tools/pg_to_sqlite.py` | One-off move of the old Postgres data (`0b36de36`, migrations 1-3) into a new SQLite file: read-only JSON-lines export through `psql`, then copy with ids unchanged, token ciphertext byte for byte, and verify (row counts, content hashes, token plaintext SHA-256, sequences, schema 1-6, integrity, active Pro count). Prints counts and hashes only; exit 0 ok, 1 a check failed, 2 refused |
| `deploy/oracle/` | Oracle VM, SQLite layout: `up-sqlite.sh <sha> config` / `build` / `start` (sparse `ghl-app` + `libs/py`, detached checkout, build from the repo root with `GIT_SHA`, `up -d --no-deps --no-build app`; never `git pull`), `check_config.py` (merged compose config, facts only, no values), `MIGRATE-PG-TO-SQLITE.md` (Gavriel's runbook: rehearsal, switch, scheduler, rollback) |
| `tests/test_pg_to_sqlite.py`, `tests/test_deploy_oracle.py` | The migration on a synthetic export and on a real Postgres 16 when `initdb` is installed (skipped otherwise); the deploy script and config check |
| `deploy/scheduler/` | VM scheduler: `tick.py` (one `POST /cron/tick`, stdlib only, never prints the secret, flock, failure count and alert), `ghl-tick.service`, `ghl-tick.timer` (every 5 min), `ghl-tick.logrotate`, `INSTALL.md` |
| `tests/test_scheduler.py` | `tick.py` against a stub on 127.0.0.1 (results, timeout, overlap, alert, secret never echoed) and the unit files |

`GHL_TOKEN_KEY` (token encryption; without it token writes fail) and `GHL_CRON_SECRET` (`X-Cron-Secret` header for `/cron/tick`; without it the tick returns 401) are set as server secrets, never in git.

New tests go in new files under `tests/`.  The app is portable (Docker).

## Run with Docker

1. `cp .env.example .env` and fill in the values you have (empty means `not_configured`).
2. `docker compose up -d --build` from this folder (the compose build context is the repo root, so the shared library `libs/py/ghl_common` is in the image; the same image builds with `docker build -f ghl-app/Dockerfile .` run from the repo root). App on port 8080, SQLite file on the `ghl-data` volume at `/data`).
3. `curl localhost:8080/health`.

The database is reached only via `DATABASE_URL` (a `sqlite:///` file path, SQLite is the only store; default `sqlite:///ghl-app.db`, compose puts it on the `ghl-data` volume; a Postgres URL is refused). The app does not schedule itself: an outside caller must `POST /cron/tick` with the `X-Cron-Secret` header every 5 minutes. On the VM that is the systemd timer in `deploy/scheduler/` (see its `INSTALL.md`).

## Plans (`tiers.py`)

| stored `plan` | effective |
|---|---|
| `pro` | `pro` |
| `paid` (legacy value) | `pro` |
| `free` | `free` |
| `trial`, installed less than 14 days ago | `trial` (Pro features) |
| `trial`, 14 days or more | `free` (downgrade, never an error) |
| anything else or empty | `free` (fail closed: unknown never gets Pro) |

| | Free | Pro and trial |
|---|---|---|
| engines | ChatGPT (`openai`), Gemini | + Claude (`anthropic`), Perplexity |
| prompts per run | `GHL_FREE_MAX_PROMPTS` (3) | 10 |
| checks | every `GHL_FREE_EVERY_WEEKS` weeks (2) | weekly |
| locations per agency | `GHL_FREE_MAX_LOCATIONS` (1), oldest installs first | no limit (trial: `GHL_TRIAL_MAX_LOCATIONS`, 3) |

Plans are set from the platform's webhooks: `INSTALL` (`planId`) and `PLAN_CHANGE` (`newPlanId`). An id listed in
`GHL_PRO_PLAN_IDS` (comma-separated) gives `pro`, one in `GHL_FREE_PLAN_IDS` gives `free`; an unknown id changes
nothing (an install stays `trial`). With both lists empty every install is `trial` for 14 days and then Free, and nobody is ever Pro.

## Webhook signatures
HighLevel signs webhooks with Ed25519 (`X-GHL-Signature`, base64, over the raw body). Both published public keys are
built in (the new key signs from 21 Dec 2026 07:30 UTC, the current one until then) and a signature that verifies
against either is accepted, so no env is required. `GHL_WEBHOOK_ED25519_KEYS` (comma-separated base64 SPKI or PEM)
overrides the list. A bad `X-GHL-Signature` is a 401 and never falls back to RSA. Only when that header is absent, the
legacy RSA `X-WH-Signature` is checked, and only if `GHL_WEBHOOK_PUBLIC_KEY` is set (no default).

## Legal pages
`/privacy`, `/terms` and `/support` print the publisher from env (no code default) and the fixed public address
`support@answertrackerai.com` (`ghl_common.legal.SUPPORT_EMAIL`; Dvir, 19 Dec 2026). Set on the server:
`GHL_PUBLISHER_NAME=AI Services Dvir`. Without it the pages return 503 and `/health` (with the operator bearer) shows
`features.legal: not_configured`. `GET /` is the landing page (`landing.py`).

## Schedule

Runs: once at install (key `install`), then once per ISO week (key `YYYY-Www`, week starts Monday 00:00 UTC) for Pro and trial,
and on weeks where `(Monday ordinal // 7) % GHL_FREE_EVERY_WEEKS == 0` for Free. A scheduler outside the app calls
`POST /cron/tick`; repeating it within a week starts nothing new. A location installed mid-week waits for the next week.
On the VM the caller is the systemd timer in [`deploy/scheduler/`](deploy/scheduler/INSTALL.md) (every 5 minutes); the Mac mini alternative is in
[`docs/requests/ghl-app-mac-mini-hosting.md`](../docs/requests/ghl-app-mac-mini-hosting.md).

## Spend caps (USD per UTC month)

`app_cap = min(GHL_MONTHLY_CAP_USD, GHL_FREE_POOL_USD + GHL_PER_LOCATION_CAP_USD x active paid locations)`, paid = effective `pro` or `trial`.
Checked before every call: the location's own cap (`GHL_PER_LOCATION_CAP_USD` 2.50 for Pro/trial, `GHL_FREE_LOCATION_CAP_USD` 0.30 for Free),
for Free also the shared `GHL_FREE_POOL_USD` (3.00), and the app cap. `GHL_MONTHLY_CAP_USD` (20.00) is the hard ceiling.
With the defaults the scaling stops at 7 paid locations (3.00 + 2.50 x 7 = 20.50 > 20). Spend only grows with customers if the
owner raises `GHL_MONTHLY_CAP_USD` (for example 60 covers about 20 paid locations: 3.00 + 2.50 x 20 = 53).
Per-call prices (`GHL_PRICE_OPENAI_USD`, `_GEMINI_`, `_ANTHROPIC_`, `_PERPLEXITY_`) and their sources are in `config.py`; reconcile with each provider's billing after the first live week.

## Gemini

`GEMINI_API_KEY` must be a **paid-tier** key: free-tier Gemini keys let Google train on prompts and are not allowed for EEA/UK users.
The app calls plain `generateContent` with no tools: never Google Search or Maps grounding (grounded results may not be stored or tracked).
Answers reflect the model's own knowledge (no live web search). Model: `GHL_GEMINI_MODEL` (default `gemini-3.5-flash-lite`).
