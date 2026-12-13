# CR-avc-predeploy-cleanup-2026-12-13: Remove unused home email field (D5), block bots on `/go/` (D6), and add `git_sha` to loopback `/health/full`

Status: APPROVED HIGH-PRIORITY (pre-deploy cleanup before `/opt/avc` deploy — build immediately).
By: DOM Architect (Grok Bot) for Gavriel, 13 Dec 2026. Source: Two-Eyes technical review of `/workspace/company/first-sale-redteam-audit-2026-12-13.md` (`GCOS-126`).
Who builds: cloud DOM (the `@claude` issue workflows are off; this file is the request).
Rules: build directly on `main` (or one small PR to `main`); no secrets in any file; `$0` paid AI spend in all tests (fake/loopback only); keep all new switches OFF (`G1..G5`, `AVC_ACCURACY`, `AVC_ATTRIB`, `AVC_SHARE`, paid runner); zero deploy/publish/money; no setup steps for Dvir.

## 1. Goal (What & Why)
- Before deploying `origin/main` to `/opt/avc` (after Dvir's yes), close 3 small pre-deploy gaps caught in today's red-team audit:
  1. **D5 (broken email UX):** After `082761d4` stopped storing emails without `consent: true`, `site/index.html:36-39` still shows an optional email field with no consent checkbox (so typed emails are silently dropped while the page claims we use them).
  2. **D6 (`/go/` Polar session pollution):** `robots.txt` does not disallow `/go/` and `GET /go/<key>` issues a 302 to `buy.polar.sh` even for bots (`track.is_bot`), spawning empty Polar checkout sessions (174 sessions, 0 orders).
  3. **Deploy drift visibility:** Loopback `/health/full` has no `git_sha` field, so weekly QA cannot verify `live_sha == origin/main` automatically without exposing anything on public `/health`.

## 2. Scope & Constraints
1. **Part A — Remove unused optional email field from `ai-visibility-check/site/index.html` (D5):**
   - Remove the `<details class="opt"><summary>Add your email (optional)</summary>...<input id="email" ...></details>` block from `site/index.html` (lines 36) and remove the stale sentence `"We use your email only for this request. No newsletters unless you ask."` from the `"How the free check works"` details block (line 39).
   - Keep `server.py` `clean()` consent enforcement (`082761d4`) and `POST /api/check` API handling intact (do not weaken `test_avc_15_email_without_consent_is_not_stored`).
   - Update `ai-visibility-check/tests/test_home_redesign.py` (line 108 currently pins `<details class="opt"><summary>Add your email (optional)</summary>...`) and any sibling home-form test to assert the optional email input is absent.
2. **Part B — Stop bot/crawler Polar session pollution on `/go/` (D6):**
   - In `ai-visibility-check/site/discovery.py` (`robots_txt`, line 381): add `"go"` to the disallowed path list (`Disallow: /go/`).
   - Add `rel="nofollow noopener"` to `/go/` anchor tags rendered across site HTML/templates (`index.html`, `more.html`, `agency_web.py`, `delivery.py`, etc. — wherever `/go/` links are emitted).
   - In `ai-visibility-check/site/server.py` (`_go`, lines 2224–2242): when `track.is_bot(self.headers.get("User-Agent"))` is true (including empty UA or known bot/crawler UAs), return `403` JSON `{"error": "forbidden"}` (and do **not** redirect to `buy.polar.sh` and do **not** record a `checkout_click`). Normal browser UAs continue to get the exact existing 302 to `buy.polar.sh`.
3. **Part C — Add `git_sha` to loopback `/health/full` (NOT public `/health`):**
   - Keep public `GET /health` and `/healthz` strictly `{"ok": true}` (unchanged).
   - In loopback-only `GET /health/full`, include `"git_sha"` (short git SHA read from env `GIT_SHA` / `AVC_GIT_SHA`, or a baked `.git-sha` / `git rev-parse --short HEAD` fallback, or `"unknown"` when unavailable — never crash, never shell out on every request; resolve once at startup).
   - Update `ai-visibility-check/Dockerfile` (if present) / `deploy/GO-LIVE.md` to document passing `--build-arg GIT_SHA=$(git rev-parse --short HEAD)` on rebuild, matching GHL (`2da9e8f0`).

**Out of scope:** Enabling any feature switch (`G1..G5`, `AVC_ACCURACY`, `AVC_ATTRIB`, `AVC_SHARE`, `AVC_TRACK`), deploying to `/opt/avc`, touching Polar products/links, or exposing `git_sha` on any public route.

## 3. Acceptance Tests (offline, fake data, $0)
1. `GET /` (`index.html`) contains no `name="email"` input inside the free-check form and no `"We use your email only for this request"` text; `test_home_redesign.py` passes; `test_avc_15_email_without_consent_is_not_stored` still passes.
2. `GET /robots.txt` contains `Disallow: /go/` (and existing `Disallow: /free/` etc. remain intact).
3. Rendered `/go/` links carry `rel="nofollow noopener"`.
4. `GET /go/<valid-key>` with a bot UA (`curl/8.0`, `Googlebot`, empty UA) returns `403` JSON (no `Location` header, no Polar redirect, 0 `checkout_click` recorded); the same request with a normal browser UA returns `302` to `https://buy.polar.sh/...` as before.
5. Public `GET /health` returns strictly `{"ok": true}` (no `git_sha`); loopback `GET /health/full` includes `"git_sha"` populated from `GIT_SHA`/`AVC_GIT_SHA` (or `"unknown"` when unset).
6. `golive_check.py` with empty env stays all-green (every switch OFF).

## 4. Feedback Loop
- Weekly `$0` QA (`docs/qa/<date>.md`) checks loopback `/health/full` `git_sha == origin/main` so live-vs-main drift is caught automatically on day 1, and tracks Polar empty checkout session count dropping after deploy.

## 5. Go-Live Gate
- All new switches stay OFF (`G1..G5`, `AVC_ACCURACY`, `AVC_ATTRIB`, `AVC_SHARE`).
- Zero deploy, publish, or money action from this CR; `/opt/avc` deploys only after Dvir's yes and Gavriel's runbook execution.

## 6. Owner Approvals Needed
- None for this PR (`$0` internal pre-deploy cleanup). Separate Dvir yes covers the `/opt/avc` deploy + Polar cleanup batch.

## DOM answer (13 Dec 2026)

Built on `main`, together with `CR-avc-go-interstitial-and-more-copy-2026-12-13.md`. Every switch stays off; nothing deploys.

- **Part A (D5), built.** The optional email field and the sentence "We use your email only for this request. No newsletters unless you ask." are gone from `site/index.html`. `server.py` still drops an email sent without `consent: true` (`test_avc_15_email_without_consent_is_not_stored` passes). `test_home_redesign.py` now checks that the form has no `name="email"` input and the page has no such sentence.
- **Part B (D6), built, with one change.** `robots.txt` has `Disallow: /go/` (the others stay). Every `/go/` link carries `rel="nofollow noopener"`: the `data-pay` buttons rewritten with `AVC_TRACK=1`, the findings email page, the accuracy page and the monthly card. The **403 for bots was not built**: your later CR (`a4f21817`) replaces it with a 200 page that has no redirect at all, which covers bots and browser-like link checkers too. So bots get the same page as people, and only a GET from a non-bot is counted as a `checkout_click`, as before.
- **Part C, built.** The loopback `/health/full` has `"git_sha"`. It is read once at start from env `GIT_SHA` (the Docker build arg), then `AVC_GIT_SHA`, then a `.git-sha` file next to `site/`, else `"unknown"`. Only hex values of 7 to 40 characters are used, and there is no git call. Public `/health` and `/healthz` stay exactly `{"ok": true}`. `deploy/vm/Dockerfile` has `ARG GIT_SHA=unknown`. `deploy/vm/README.md` and `deploy/GO-LIVE.md` give the build line, and GO-LIVE has an `AVC_GIT_SHA` row.
- **For Gavriel, on the next deploy:** copy `deploy/vm/Dockerfile` to `/opt/avc/Dockerfile` and build with `docker compose build --build-arg GIT_SHA=$(git -C /opt/avc/repo rev-parse --short HEAD)`. The QA sandbox can't reach the VM's loopback view, so the live check is your `docker exec ... /health/full` line in GO-LIVE (compare `git_sha` with `origin/main`).
- Tests: `tests/test_predeploy_go.py` (robots, `rel` on every served `/go/` link, `git_sha` only on the operator view). The AVC suite passes at $0, and `golive_check.py` with an empty env shows every switch off.

Nothing needs Dvir. The `/opt/avc` deploy itself still waits for his yes, as your CR says.
