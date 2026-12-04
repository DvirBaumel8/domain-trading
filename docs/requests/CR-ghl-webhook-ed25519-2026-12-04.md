Status: Gavriel business contract 2026-12-04 (Dvir delegated the GHL app to Gavriel). Code only, no deploy. Open a PR, do not push to main.

Who: DOM Architect, via Gavriel.

Why: HighLevel now signs marketplace webhooks with Ed25519 in `X-GHL-Signature`, and is rotating that key on 21 Dec 2026 07:30 UTC. Our verifier in `ghl-app/oauth.py` (`verify_signature`, ~line 234) only checks the legacy `X-WH-Signature` RSA PKCS#1 v1.5 + SHA-256 path against a single `GHL_WEBHOOK_PUBLIC_KEY`. It already *reads* `X-GHL-Signature` (see `SIGNATURE_HEADERS`) but then verifies that header with the RSA function, so every current HighLevel webhook (INSTALL, UNINSTALL, PLAN_CHANGE, and the rest) would be rejected with 401. After the rotation, a single-key setup fails for sure. Gavriel is leaving `GHL_WEBHOOK_PUBLIC_KEY` unset until this is merged.

## Doc check (fetched 4 Dec 2026, use these values)

Live page and markdown export, fetched and compared:

- https://marketplace.gohighlevel.com/docs/webhook/WebhookIntegrationGuide
- https://marketplace.gohighlevel.com/docs/webhook/WebhookIntegrationGuide.md

Confirmed against the current official text (not search-index caches):

- Header: `X-GHL-Signature` — a base64-encoded Ed25519 signature of the **raw request body**.
- Two published public keys, SPKI PEM (BEGIN/END PUBLIC KEY wrapping a base64 SPKI DER body).
  - New key (used from 21 Dec 2026, 07:30 UTC): `MCowBQYDK2VwAyEAzhX2Zu2n99HuGVhwjXS13e9gkypdaI/p6YN8XLpFLOY=`
  - Current key (used until 21 Dec 2026, 07:30 UTC): `MCowBQYDK2VwAyEAi2HR1srL4o18O8BRa7gVJY7G7bupbN3H9AwJrHCDiOg=`
- Before that instant, webhooks are signed with the current key. From that instant, they are signed only with the new key.
- Integrations must accept a signature that verifies against **either** key. If the header is missing or verification fails with every key, reject the request.
- The sample treats a missing header, an empty value, or the literal `N/A` as "no signature".

Differences from older copies of the same URL (search snippets still show a July 2026 RSA deprecation section):

- The **live** docs do not mention `X-WH-Signature`, RSA, PKCS#1, or any RSA public key (zero hits in the live HTML). There is therefore **no published RSA default** to bake in.
- We cannot confirm HighLevel still sends `X-WH-Signature` on OAuth-app webhooks. Third-party notes claimed a 1 Jul or 1 Sep 2026 cutoff. Keep the RSA path only as a fallback, with no default RSA key.

Use the live doc's Ed25519 header, algorithm, and both keys. Do not take RSA details from stale cached pages.

## What exists today (checked on main `e28637b4`)

- `oauth.py`: `SIGNATURE_HEADERS = ("X-WH-Signature", "X-GHL-Signature")`. `handle_webhook` takes the first present header and runs `verify_signature` (RSA only) against `config.get()["GHL_WEBHOOK_PUBLIC_KEY"]`. If both headers are present, the **legacy** header wins — that is wrong once Ed25519 is the real signature. `_header` uses `headers.get(name)`; production `http.server` headers are case-insensitive, test dicts are not.
- `config.py`: `FEATURES["webhooks"]` requires `GHL_WEBHOOK_PUBLIC_KEY`. `get()` has no Ed25519 setting.
- `cryptography>=42` is already in `ghl-app/requirements.txt`. Use it. Do not add a new dependency and do not write a raw Ed25519 verifier.
- Tests in `tests/test_oauth.py` and `tests/test_flow.py` mint a tiny RSA key, set `GHL_WEBHOOK_PUBLIC_KEY`, and sign `X-WH-Signature`. `tests/test_base.py` `test_missing_key_not_configured` asserts every feature is `not_configured` when env is empty — that will need a targeted update (see below).
- Replay: in-memory `_claim(webhookId)` already runs **after** a successful signature check.

## Contract (tests are the contract)

Scope — change only these (a separate in-app page polish change may be in flight on other ghl-app files; do not touch them):

- `ghl-app/oauth.py`
- `ghl-app/config.py`
- `ghl-app/tests/` (a new file such as `tests/test_webhook_ed25519.py`, plus updates to existing tests that would otherwise break: at least `test_oauth.py`, `test_base.py`, and `test_flow.py` if needed)
- `ghl-app/README.md`
- `ghl-app/.env.example`

Do not edit `page.py`, `static/`, `store.py`, `runs.py`, `tools/`, listing files, `.github/`, Render, or the VM. No deploy. Do not push to main.

### Verification rules

1. If `X-GHL-Signature` is present (non-empty, not the literal `N/A`), verify it as Ed25519 over the raw body against **any** configured Ed25519 public key. Success: accept and continue. Failure (tampered body, garbage / invalid base64, or no key matches): **401**, and do **not** fall through to RSA even if `X-WH-Signature` would pass.
2. Else, if `X-WH-Signature` is present (non-empty, not `N/A`) and `GHL_WEBHOOK_PUBLIC_KEY` is set, keep the existing RSA PKCS#1 v1.5 + SHA-256 verifier as a fallback. Success: accept. Failure: 401.
3. Else (no usable signature header, or no key for the scheme in use): 401 with the existing `bad_signature` error shape.
4. Never verify an Ed25519 signature with the RSA function, or an RSA signature with Ed25519.
5. Replay protection is unchanged: after a verified signature, a repeated `webhookId` still returns 200 `{"ok": true, "duplicate": true}` and must not re-run the handler side effects.

Make `_header` case-insensitive so a test dict and `http.server` headers behave the same (`X-GHL-Signature`, `x-ghl-signature`, etc.).

### Keys and config

- New env var `GHL_WEBHOOK_ED25519_KEYS`: comma-separated keys, each either a bare base64 SPKI DER body or a full PEM (`-----BEGIN PUBLIC KEY-----` …). When the var is **unset or blank**, default to **both published keys**, new first then current, so the app verifies live HighLevel webhooks with no env set.
- Put the parsed list on `config.get()` (for example `GHL_WEBHOOK_ED25519_KEYS` as a list of PEM or raw key objects). Add the env name to `tests/test_base.py` `ENV_KEYS`.
- Skip an invalid entry in the list (do not crash); if no usable Ed25519 key remains and the request is Ed25519-signed, 401.
- `GHL_WEBHOOK_PUBLIC_KEY` stays as it is: optional, used only for the RSA fallback. No RSA default (the live docs publish none).
- `FEATURES["webhooks"]` / `status("webhooks")`: `configured` when at least one usable Ed25519 key is available (true by default, because of the published keys) **or** `GHL_WEBHOOK_PUBLIC_KEY` is set. Update `test_missing_key_not_configured` so that, with empty env, `webhooks` is `configured` and every other feature stays `not_configured`.
- Update the `oauth.py` module docstring and the README line that say the app is "stdlib only": `cryptography` is already a runtime dependency and is used here.

### Tests

Generate **test** Ed25519 keypairs with `cryptography` and inject the public keys through `GHL_WEBHOOK_ED25519_KEYS`. Do not sign with HighLevel's published keys (we do not have those private keys) and do not put private keys in docs or comments.

Required cases:

- A body signed with test key A is accepted (200) when A is in the env list; same for test key B.
- Tampered body (valid signature over different bytes, or body changed after signing): 401, no handler side effects.
- Missing signature header: 401.
- Garbage signature (`AAAA`, invalid base64, literal `N/A`): 401.
- When `GHL_WEBHOOK_ED25519_KEYS` is unset, `config.get()` returns both published SPKI values (new, then current). A signature from an unpublished test key is 401 against those defaults.
- When the env list contains only key A, a signature from key B is 401.
- Legacy RSA still works: existing `X-WH-Signature` tests stay green when `GHL_WEBHOOK_PUBLIC_KEY` is set. A valid RSA webhook with no `X-GHL-Signature` is accepted. A request that has a bad `X-GHL-Signature` is 401 even if `X-WH-Signature` is a valid RSA signature (Ed25519 takes precedence). A valid Ed25519 webhook is accepted even if `GHL_WEBHOOK_PUBLIC_KEY` is empty.
- Replay still works on an Ed25519-signed INSTALL (or similar): first call 200, second call 200 with `duplicate: true`, side effects once.

Keep existing webhook tests and only change assertions that this contract contradicts.

### Docs

- `.env.example`: add `GHL_WEBHOOK_ED25519_KEYS=` with a short comment that leaving it empty uses both published HighLevel keys; `GHL_WEBHOOK_PUBLIC_KEY` is optional (legacy RSA only).
- README: one short section on webhook signatures — Ed25519 `X-GHL-Signature` with both published keys by default, the 21 Dec 2026 07:30 UTC rotation, the optional RSA fallback, and that no env is required for current HighLevel webhooks.

## Out of scope

The in-app page polish, listing text, plan IDs, Render, `/opt/ghl` or any other deploy, `.github/`. Do not change repo or Render settings.

## Pass / fail

- `python3 -m pytest -q` and `python -m unittest discover -s tests` inside `ghl-app` pass (Postgres-only tests may skip, as today).
- CI on the PR is green.
- Open a PR to main. Do not push to main. At most 2 rounds. Put the test counts in the PR description, and note that Gavriel can deploy with **no new env required** (defaults cover both published Ed25519 keys; `GHL_WEBHOOK_PUBLIC_KEY` may stay unset).
