# qa/ - local QA sandbox

Starts every service of this repo on localhost with ALL paid or external things faked, runs a baseline suite of live
scenarios (HTTP and headless Chromium), and diffs the result against `baseline.json`. Nothing here changes product code.

## Money and safety guarantees
- Every service starts through `env -i`: only `PATH`, `HOME`, `TMPDIR`, the variables of `qa/env/<service>.env` and QA-computed ones.
  No key from your shell can reach a service. All keys in `qa/env` are `qa-fake-...`. `AIVIS_ALLOW_PAID` is never set (a scenario checks).
- Python (services and actors): `netguard/sitecustomize.py` on `PYTHONPATH` patches `getaddrinfo`, `socket.connect`, `ssl wrap_socket` and httpx.
  Loopback is allowed; hosts in `netguard/hosts.txt` (AI vendors, GitHub, GHL, RDAP, DoH, Wayback, fake `*.qa-sites.test` sites...) are
  redirected in plain HTTP to the fake server with Host and path kept; everything else is REFUSED (`QAGuardRefused`).
- Node domain API: `netguard/node-guard.mjs` via `NODE_OPTIONS=--import` does the same for fetch, http/https and raw sockets.
- Every decision is one JSON line in `$QA_STATE/net.log`. After EVERY scenario a fixture fails the scenario on any `refused` line or host not in hosts.txt.
- Browser scenarios abort every non-loopback request.
- The domain API runs on a temp copy of `dist/` and `data/` with a QA token hash; the repo's `data/access.json` is untouched.
- Limits: a native extension doing its own sockets (Rust/C) would bypass the Python guard; none is used with network on the paths exercised.
  The guard is a safety net on top of the fake keys, not the only barrier.

## Commands
- `qa/setup.sh` idempotent: `npm ci`, venv `qa/.venv` (all requirements, playwright chromium), QA Ed25519 keypair in `qa/.state/keys`.
- `qa/up.sh [service...]` fresh state dir `qa/.state/<timestamp>` (symlink `qa/.state/current`), starts services, writes `services.json`.
  `qa/down.sh` stops them. `qa/reset.sh` = down + new state + up. Every `up` starts from empty data (the memory/DB reset).
- `qa/run.sh [--keep] [pytest args]` setup check, reset, scenarios, compare, net.log check, stop. Exit 1 on regression.
- `python3 qa/compare.py [--update]` diff `results.json` with `baseline.json`; `--update` rewrites the baseline (known failures keep their reason).

## Ports
fakes 8900 | domain API 8901 | AVC 8902 | ghl-app 8903 | ghl-audit-app 8904. State: `$QA_STATE` (logs/, net.log, fake-calls.jsonl, results.json, shots/, actors/).

## Fake server (`fakes/server.py`)
OpenAI Responses, Anthropic Messages, Gemini generateContent (plain and grounded), Perplexity agent, GitHub contents, GHL OAuth/locations/contacts/charges/
triggers, RDAP, DoH, Wayback/CDX, pagespeed, fake customer sites and a podcast feed. Deterministic, seeded by prompt. `QA_FAKE_TARGETS` sets business names that appear in answers.
Failure modes: `QA_FAKE_MODE` or `$QA_STATE/fake-mode.json` `{"default":"ok","hosts":{"api.openai.com":"error500"}}`; modes `ok|slow|error500|garbage|empty|ratelimit`.
Every call is a line in `$QA_STATE/fake-calls.jsonl` with `est_cost_usd` (the "would-have-cost" figure). Control: `/__qa/health|mode|calls|charges|reset`.

## Webhooks and helpers (`lib/qa.py`)
`polar_headers(body)` Standard Webhooks signature with the QA secret; `ghl_webhook_headers(body)` Ed25519 `X-GHL-Signature` (public key passed to both GHL apps via env);
`ghl_context(location)` encrypted in-app context; `call()` loopback-only HTTP; `lib/run_actor.py` runs an Apify actor locally in a clean env.

## Add a scenario
Add `def test_<area>_NN_name()` to a `scenarios/s_*.py` (ids are the function names: keep them stable). Use `qa.call`, `qa.url("avc")`, `fake_calls()`, `set_fake_mode()`.
Then `qa/run.sh`, and `python3 qa/compare.py --update` to add it to the baseline. A scenario that finds a real bug stays; its baseline status is `known_fail` with a reason.

## Known limits and blocked items
- AVC's own daily free-check USD slice (not env-configurable) allows about 4 billed free checks per sandbox day; scenarios budget for it
  (the fake charges its estimate per call) and skip, not fail, when it is hit. `qa/reset.sh` gives a new day's budget.
- AVC paid orders: only the test-mode path (`/api/test/order`, golden answers, $0) can run to a report; a real signed webhook for a non-test
  order is checked to NOT call any paid engine (AIVIS_ALLOW_PAID off). The paid engines' response parsing is therefore not exercised.
- `AUDIT_LIVE_AI` stays off (stored answers); live scan parsing of ghl-audit-app is not exercised.
- Apify platform features (charging, proxies, push) are not available locally: actors run `python -m src` with local storage; charge calls are ignored by the SDK.
- Nothing is blocked on product code changes.
