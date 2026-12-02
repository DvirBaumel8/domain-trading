# ghl-app

GoHighLevel Marketplace app: for each installed sub-account, asks AI engines about that business twice a month and shows answers and trend on a page inside HighLevel. Python 3.12, stdlib only, no network in tests.

Run: `python3 app.py` (listens on `GHL_BIND_HOST`, default `0.0.0.0`; port from `PORT`, default 8080; `--host` overrides the env). Test: `python -m unittest discover -s tests`.

| File | Job |
|---|---|
| `app.py` | Server, `GET /health`; collects routes from the modules below (`register(routes)`), so a module issue never edits it |
| `config.py` | Every setting from env with safe defaults; `status(feature)` gives `configured` or `not_configured` |
| `oauth.py` | Install, token refresh and lifecycle webhooks, saved through the shared Store |
| `store.py` | The one shared Store (`get_store()`): installs, encrypted tokens, prompts, runs, spend, run claims; numbered migrations |
| `runs.py` | Twice-a-month runs; claims, spend and caps all live in the shared Store |
| `page.py` | Page data (`page_view`, `save_prompts`, `run_now`) from the Store; routes still a stub |
| `tests/test_base.py` | Health, config, stubs register |
| `Dockerfile`, `docker-compose.yml`, `.env.example` | Portable run: app + Postgres |
| `ci/ghl-app-tests.yml` | CI job, to be installed under `.github/workflows/` |

`GHL_TOKEN_KEY` (token encryption; without it token writes fail) and `GHL_CRON_SECRET` (`X-Cron-Secret` header for `/cron/tick`; without it the tick returns 401) are set as server secrets, never in git.

New tests go in new files under `tests/`.  The app is portable (Docker) and does not touch the root `render.yaml`.

## Hosting on a Mac mini

Bind to `127.0.0.1` (`GHL_BIND_HOST=127.0.0.1`) and put an HTTPS name in front. An external caller must POST `/cron/tick` with `X-Cron-Secret`. Keep `GHL_APP_ENABLED=0` until a first test install. For a public HTTPS name use Tailscale Funnel (temporary, test only) or a named Cloudflare Tunnel (needs an owned domain). Steps: `docs/requests/ghl-app-mac-mini-hosting.md`.

Publisher name and support email shown on `/privacy`, `/terms` and `/support` come from `GHL_PUBLISHER_NAME` and `GHL_SUPPORT_EMAIL` (placeholders while unset).

## Run with Docker

1. `cp .env.example .env` and fill in the values you have (empty means `not_configured`).
2. `docker compose up -d --build` (app on port 8080, Postgres 16 in the `db` service).
3. `curl localhost:8080/health`.

The database is reached only via `DATABASE_URL` (sqlite file by default for local runs and tests; compose points it at `db`). There is no in-app scheduler: an external caller must POST `/cron/tick` with the `X-Cron-Secret` header (every 5 minutes is fine; ticks are idempotent). See `docs/requests/ghl-app-mac-mini-hosting.md`.
