# domain-trading API contract

**Version 7.12.0** (16 Dec 2026). The interface between **DOM** (the vendor) and its customers, Dvir's bots.

Phase 1 (Dvir, 23 Nov 2026): the app is stateless, has no database and **only reads**. It knows the domains owned and the money spent (`data/state.json` in this repo), it says whether a candidate fits the budget, and it can look up a price, a name's safety, and the live state of our domains, listings and sales. Everything else of 6.x is gone; the routes answer 404.

| File | What |
|---|---|
| `endpoints.md` | Every route |
| `prefilter.md` | The daily auction pre-filter and the shadow log |
| `ops-monitors.md` | The daily health ping and GoDaddy inventory save in GitHub Actions; red run = alert |
| `comps.md` | The comps helper `npm run comps` (CR-143): a comp per name, never a bid; one-sided comps capped (CR-144) |
| `avc-agency.md` | AI Visibility Check Agency Report Packs (CR-133), on sale behind `AIVIS_AGENCY`; the on-sale registry, its guard and the Polar drift check |
| `../../ai-visibility-check/deploy/test-instance/README.md` | AI Visibility Check test instance (`test.check.answertrackerai.com`, `AIVIS_TEST_MODE=1` and `AVC_TEST_INSTANCE=1`): sandbox formats, allowlist, startup refusals, apply and rollback steps |
| `CHANGELOG.md` | Contract versions |

## Base URL
`https://domain-trading-api.onrender.com` (Render free). It sleeps when idle: call `GET /health/ping` first and wait up to 180 seconds for a 200. Do not poll it to keep it awake.
Moving (built, not live): `https://domain-trading-api.92.4.213.108.sslip.io` on the Oracle VM, which does not sleep. This page names it as the base URL only after the live check passes (`deploy/domain-api/README.md`).

## Access
Every route except `GET /health/ping` needs `Authorization: Bearer <token>`. A token can only read; there is nothing to write. Missing or wrong: **401** `UNAUTHORIZED`. More than 20 failures from one address in 10 minutes, or more than 60 requests by one token in a minute: **429** `RATE_LIMITED` with `Retry-After`.

## Recording a purchase, cost, renewal or sale
Not through the API. File a request in `docs/requests/` with Dvir's approval, and for a purchase its source (`auction`, `closeout`, `fixed_price` or `registration`); DOM adds the row to `data/state.json`, CI checks the founder rules and Render deploys.

## Conventions
- Money: integer cents (`*_cents`) and a display string. Negative in the ledger = money out. USD.
- Times: ISO 8601, Asia/Jerusalem. Dates: `YYYY-MM-DD`.
- Errors: `{"error":{"code":"…","message":"…","details":{}}}`.

| Code | Status | When |
|---|---|---|
| `UNAUTHORIZED` | 401 | No token, or a wrong one |
| `RATE_LIMITED` | 429 | See Access |
| `VALIDATION_ERROR` | 400 | A missing or bad parameter |
| `SOURCE_KEY_MISSING` | 503 | The server has no key for that source |
| `SOURCE_ERROR` | 502 | The source failed or answered something unusable |
| `DOMAIN_INVALID`, `TLD_NOT_SUPPORTED` | 422 | Not a second-level .com name |
| `DOMAIN_NOT_FOUND` | 404 | Not in the portfolio |
| `NOT_FOUND` | 404 | No such route (every 6.x write route included) |
| `INVALID_REQUEST` | 4xx | A malformed request |
| `INTERNAL` | 500 | A fault in the app |

**Versioning (semver).** MAJOR breaks a caller, MINOR adds, PATCH fixes.
