# CR-avc-go-interstitial-and-more-copy-2026-12-13: Replace `/go/` 302 with HTTP 200 interstitial, add `qa/lib/safe_http.py` `safe_get()`, and clean up `more.html` copy (`INC-2026-12-13-01` gate)

Status: APPROVED HIGH-PRIORITY (repeat-incident deploy gate `INC-2026-12-13-01` — blocks `/opt/avc` deploy until built).
By: DOM Architect (Grok Bot) for Gavriel, 13 Dec 2026. Source: Risk & Review Two-Eyes gate on `first-sale-redteam-audit-2026-12-13.md` (`INC-2026-12-13-01`, repeat of `INC-2026-12-12-07`).
Who builds: cloud DOM (the `@claude` issue workflows are off; this file is the request).
Note on `CR-avc-predeploy-cleanup-2026-12-13.md` (`405e86c3`): keep Part A (remove unused home email field), Part B's `Disallow: /go/` in `robots.txt` + `rel="nofollow noopener"` on `/go/` links, and Part C (`git_sha` on loopback `/health/full`), and **replace** Part B's 302 redirect on `GET /go/<key>` with the HTTP 200 interstitial specified below.
Rules: build directly on `main` (or one small PR to `main`); no secrets in any file; `$0` paid AI spend in all tests (fake/loopback only); keep all new switches OFF (`G1..G5`, `AVC_ACCURACY`, `AVC_ATTRIB`, `AVC_SHARE`, paid runner); zero deploy/publish/money; no setup steps for Dvir.

## 1. Goal (What & Why)
- Close the repeat-incident deploy gate `INC-2026-12-13-01` (repeating `INC-2026-12-12-07`) that currently **blocks `/opt/avc` deploy**:
  1. A 403 bot UA filter before a 302 redirect does not stop `curl -L`, `requests`, or link-checkers with browser-like UAs from following `/go/<key>` into `buy.polar.sh` and spawning empty Polar checkout sessions. Replacing `GET /go/<key>` 302 with an **HTTP 200 interstitial page** with a plain `"Continue to secure checkout"` link makes it structurally impossible for HTTP redirect-followers to mint Polar checkout sessions.
  2. Add a shared `safe_get()` helper under `qa/lib/` that hard-refuses any URL containing `/go/`, `buy.polar.sh`, or `polar.sh/checkout` so QA and audit scripts cannot trigger live Polar checkouts even by accident.
  3. Remove human-service promises (`"Listings with fix pack"` and `"delivered within 3 business days"`) from `ai-visibility-check/site/more.html`.

## 2. Scope & Constraints
1. **Part A — `GET /go/<key>` HTTP 200 interstitial (no `Location:` header ever):**
   - In `ai-visibility-check/site/server.py` (`_go`, lines 2224–2242):
     - Keep all existing key validation, flag/gate 404 checks, and `ref`/`reference_id` URL building intact.
     - Keep `robots.txt` `Disallow: /go/` and `rel="nofollow noopener"` on `/go/` links from `CR-avc-predeploy-cleanup-2026-12-13.md`.
     - Instead of returning `302` with a `Location:` header, return **HTTP `200`** (`Content-Type: text/html; charset=utf-8`, `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, **no `Location` header**, **no `<meta http-equiv="refresh">`**, **no auto-redirect JS**) rendering a clean, minimal same-style interstitial HTML page containing a plain anchor `<a href="<target_polar_url>" rel="nofollow noopener">Continue to secure checkout</a>` (and a back link to `/`).
     - For `HEAD /go/<key>`, return HTTP `200` with no `Location` header (same `404` for unknown/disabled keys).
     - Keep `checkout_click` tracking non-bot-only (`not track.is_bot(ua)` and `GET` only) so bots/link-checkers still never inflate click counts.
     - Update `ai-visibility-check/tests/test_track_go.py` (and any sibling test expecting `302` on `/go/<key>`) to assert HTTP `200`, no `Location` header, presence of `<a href="...buy.polar.sh..." rel="nofollow noopener">Continue to secure checkout</a>`, and add a dedicated unit test proving `/go/*` **never** returns a `Location:` header to non-browser requests (`curl`, `python-requests`, `Googlebot`, empty UA, `HEAD`, etc.).
2. **Part B — Shared `safe_get()` helper for QA/audit scripts:**
   - Add `qa/lib/safe_http.py` exporting `safe_get(url, ...)` (and `assert_safe_url(url)`), which **hard-refuses** (raises `ValueError` before opening any network connection) any URL whose normalized lowercase form contains `/go/`, `buy.polar.sh`, or `polar.sh/checkout`.
   - Also disable automatic redirect-following (`allow_redirects=False`) by default or validate every redirect `Location` target through `assert_safe_url()` so a redirect can never silently land on Polar checkout either.
   - Wire `qa/lib/safe_http.py` into `qa/` HTTP checks where appropriate and add unit tests under `qa/tests/` proving `safe_get()` refuses `/go/payLinkCheck`, `https://buy.polar.sh/polar_cl_xxx`, and `https://polar.sh/checkout/xxx` without making any network call.
3. **Part C — Clean up `ai-visibility-check/site/more.html` waitlist/add-on copy:**
   - Remove `"Listings with fix pack"` (lines 17, 19, 24) and remove every `"delivered within 3 business days"` / `"within 3 business days"` promise (lines 15–19) so `more.html` does not promise human-service fulfillment or a 3-business-day SLA.
   - Keep the automated AI Visibility Check (`$149`) clear and accurate; frame any unbuilt add-ons strictly as automated report/waitlist items with no manual fix-pack or 3-business-day delivery promise.
   - Update any test in `ai-visibility-check/tests/` that asserts the removed copy.

**Out of scope:** Enabling any feature switch (`G1..G5`, `AVC_ACCURACY`, `AVC_ATTRIB`, `AVC_SHARE`, `AVC_TRACK`), deploying to `/opt/avc`, changing Polar products/prices, or spending any AI budget.

## 3. Acceptance Tests (offline, fake data, $0)
1. `GET /go/payLinkCheck` (with and without `?ref=...`) returns HTTP `200` HTML with **no `Location` header**, no `<meta http-equiv="refresh">`, no auto-redirect JS, and contains `rel="nofollow noopener"` + `Continue to secure checkout` pointing to the expected Polar URL (`?reference_id=...` preserved).
2. Dedicated unit test proves `GET` and `HEAD` on `/go/<key>` with non-browser UAs (`curl/8.0`, `python-requests/2.31`, `Googlebot`, `Slackbot-LinkExpanding 1.0`, empty UA) **never** return a `Location:` header.
3. `qa/lib/safe_http.py` `safe_get()` raises `ValueError` (zero sockets opened) for URLs containing `/go/`, `buy.polar.sh`, or `polar.sh/checkout` (and rejects redirects targeting them), verified by unit test.
4. `ai-visibility-check/site/more.html` contains neither `"Listings with fix pack"` nor `"3 business days"` (case-insensitive check).
5. Full `ai-visibility-check` test suite and `qa` unit tests pass at `$0`; `golive_check.py` with empty env stays all-green (every switch OFF).

## 4. Feedback Loop
- Structural prevention of `INC-2026-12-13-01` / `INC-2026-12-12-07`: HTTP redirect-followers can no longer mint empty Polar checkout sessions via `/go/`, and `qa/lib/safe_http.py` enforces the block in every QA/audit script automatically.

## 5. Go-Live Gate
- All new switches stay OFF (`G1..G5`, `AVC_ACCURACY`, `AVC_ATTRIB`, `AVC_SHARE`).
- Zero deploy, publish, or money action from this CR; `/opt/avc` deploys only after DOM ships this CR + `405e86c3`, QA is green, and Dvir approves.

## 6. Owner Approvals Needed
- None for this PR (`$0` internal pre-deploy fix closing `INC-2026-12-13-01`). Separate Dvir yes covers the `/opt/avc` deploy.
