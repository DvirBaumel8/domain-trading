# CR-rapidapi-cr138-fix-2026-12-10: RapidAPI line, CR-138 fix as option 2 (bring the fixed private RapidAPI copies onto main by PR)

Status: written 10 Dec 2026 (Asia/Jerusalem) by DOM Architect, from Gavriel's relay of Dvir (10 Dec 06:01: PayPal Receive works, RapidAPI is GO; "build the CR-138 fix as option 2"). Checked against main `a65b9700` and branch `claude/issue-159-20261201-1505` at `adc0d4e4`. Spec: `/workspace/company/line-review-2026-12/wave2-rapidapi-spec.md` (vet: `wave2-vet-2026-12-09.md`, row 9 and check 3). The original fix request: `docs/requests/CR-138-rapidapi-dns-cap-and-speed.md`.

**Code and tests only. One PR to main. At most 2 rounds.** All three RapidAPI listings stay private. No push to Apify, no publish, no listing, no price change, no RapidAPI Studio change, no Render or repo setting change. Each of those needs Dvir's own separate yes later. No paid call, no network in tests. Do not run `apify-actors/rapidapi-proxy/scripts/live_run_sync_test.py`.

Priority: runs alongside, never ahead of, the wave-1 chain (B2, then the go-live runbook). It touches only `apify-actors/`, so it takes no file from that chain (see Collisions).

## What "option 2" is now
CR-138 asked for four things in the private DNS copy `rapidapi-bulk-dns-email-auth-checker`: HTTP/2 with one small client pool, the cap lowered from 200 to 100 unique domains, schema/README/OpenAPI text that says 100, and a 120 s time guard that fails the run instead of returning a partial list. Option 2 was "an `@claude` issue run builds it".

**That build already happened.** Issue #159 ran option 2 on 1 Dec: Claude committed `adc0d4e4` on `claude/issue-159-20261201-1505`, one commit on top of `c5b2afe0` (the #157 head). No PR was opened, because #159 said "Do not open a pull request". So the fix exists only on that branch, and the three `rapidapi-*` copies are still not on `main`.

So this CR does not ask Claude to write the fix again. It asks Claude to **bring the already-built result onto `main` unchanged, by one PR**, and to adapt the two repo-wide tests that main gained after 29 Nov.

## The fix (what `adc0d4e4` contains; do not change it)
1. **HTTP/2 client.** `make_client()` in `apify-actors/rapidapi-bulk-dns-email-auth-checker/src/main.py` builds `httpx.AsyncClient(http2=True, timeout=12, limits=max_connections=10, max_keepalive_connections=10)`; `requirements.txt` has `httpx[http2]>=0.27`.
2. **Cap 100.** `DNS_MAX_DOMAINS = 100` in `apify-actors/shared/rapidapi_caps.py` and the three vendored copies (all four byte-identical). Over the cap the run fails before any network with `101 unique domains; the limit is 100.`
3. **Text says 100.** `.actor/input_schema.json` (`domains.maxItems` 100; `maxDomains` default 100, maximum 100; descriptions), the actor `README.md`, `CHANGELOG.md` (0.1.2 entry) and `rapidapi-proxy/openapi/rapidapi-bulk-dns-email-auth-checker.yaml`. No domain-limit "200" is left in these files.
4. **120 s time guard.** `TIME_BUDGET_SECS = 120` (module constant). After 120 s no new domain starts, in-flight tasks are cancelled, the run fails with `Time limit: checked N of M domains in 120 s. Send fewer domains (at most 100) per call.` Rows are held and pushed only when every domain is checked, so a failed run pushes no rows.

The other two copies (availability, cap 150; sitemap, cap 400) and all public actors are unchanged by `adc0d4e4`.

## Build: what the PR contains
Start from current `origin/main`. Do not merge or rebase the `claude/issue-159-...` branch (it is 206 commits behind main; a merge would revert later work). Copy these paths from `adc0d4e4` byte for byte:

```
git fetch origin claude/issue-159-20261201-1505
git checkout adc0d4e4 -- \
  apify-actors/rapidapi-bulk-dns-email-auth-checker \
  apify-actors/rapidapi-bulk-domain-availability-checker \
  apify-actors/rapidapi-sitemap-url-extractor \
  apify-actors/rapidapi-proxy \
  apify-actors/shared/rapidapi_caps.py \
  apify-actors/tests/test_rapidapi_proxy.py
```

That is 73 files, all new on main (DOM checked: 73 added, 0 modified against main). Then two small adaptations to existing main files, both inside `apify-actors/`:

A. **`apify-actors/tests/test_contract.py`**: add the unpriced-copies exception exactly as on the branch (commit `bf68f82c`, #156):
   ```python
   UNPRICED_RAPIDAPI_COPIES = {
       "rapidapi-bulk-domain-availability-checker",
       "rapidapi-bulk-dns-email-auth-checker",
       "rapidapi-sitemap-url-extractor",
   }  # private RapidAPI copies; must never charge. Do not add public Store actors here.
   ```
   and, in `test_charge_once_per_row_and_empty_input_fails`, before the final `else`:
   ```python
       elif name in UNPRICED_RAPIDAPI_COPIES:
           code = "".join(p.read_text() for p in (ROOT / name / "src").glob("*.py"))
           assert "charged_event_name=" not in code
           assert "Actor.charge(" not in code
   ```
   Without it, three tests fail ("one charged push_data call"), because the copies never charge.

B. **Compat baselines** (CR-APIFY-COMPAT, #303, added after the branch): add `apify-actors/compat/rapidapi-bulk-dns-email-auth-checker.json`, `rapidapi-bulk-domain-availability-checker.json` and `rapidapi-sitemap-url-extractor.json`, written only by `python apify-actors/tools/apify_compat.py snapshot <the three names>` (offline, reads repo files only). Each has `"charge_events": []`. Do not edit an existing baseline.

Nothing else. Do not edit the copied files, public actor folders, `.github/`, `apify-actors/ci/`, `apify-actors/tools/`, `docs/internal/code-map.md`, `render.yaml`, or any other folder.

## DOM dry run (10 Dec 2026, box, offline)
On a scratch worktree of main `a65b9700` DOM did exactly the steps above. Result:
- 73 copied files byte-identical to `adc0d4e4` (blob ids compared).
- Without A and B: 7 failures in `apify-actors/tests` (3 in `test_contract.py`, 4 in `test_compat.py`).
- With A and B: `apify-actors/tests` **377 passed**; per actor: rapidapi DNS **24**, rapidapi availability **36**, rapidapi sitemap **34**, `test_rapidapi_proxy.py` **53**; every public actor's tests green (podcast-transcriber 106 passed, 14 skipped). `ruff check apify-actors` clean. Root `npm test` 315 passed, `tsc --noEmit` clean.

## Deploy and push check (nothing goes out on merge)
- **Render:** `render.yaml` `buildFilter.ignoredPaths` includes `apify-actors/**` and `docs/**`. A merge that touches only `apify-actors/` does not redeploy the API.
- **Apify:** `.github/workflows/apify-push.yml` runs on push to main only for `apify-actors/bulk-domain-availability-checker/**`, `sitemap-url-extractor/**`, `broken-link-auditor/**`, `domain-checkup-report/**` and the workflow file itself. None of the rapidapi paths match (the rapidapi folders carry the `rapidapi-` prefix). `apify_changed.py` selects only actors in `LIVE` minus `MANUAL_ONLY`. The `rapidapi-*` copies are in neither `PRIVATE` nor `LIVE` in `apify_guard.py`, and are not in the manual dispatch options. So no Apify push happens on merge, and none can be started by hand from that workflow for these copies.
- **`apify-actors.yml`** runs offline tests only (no token, no deploy).
- The PR must not touch `.github/` or `apify-actors/tools/`, so this stays true. If the PR diff shows any `.github/` or tools change, do not merge.

## Tests (the contract; all offline, no real DNS, no Apify token, no paid call)
Existing tests from CR-138, already in the copied `rapidapi-bulk-dns-email-auth-checker/tests/test_caps.py`; they must pass unchanged:
- `test_fast_cap_fail_exact_message` (101 and 201 unique, with a duplicate and `www.`/URL/email forms): exact message `101 unique domains; the limit is 100.` / `201 unique domains; the limit is 100.`, under 3 s, no network.
- `test_100_ok_101_rejected`: exactly 100 unique domains accepted, 100 rows.
- `test_schema_and_openapi_match_cap`: schema and OpenAPI caps equal `DNS_MAX_DOMAINS`; no domain-limit "200" in schema, README, OpenAPI.
- `test_http2_client`: `make_client()` has HTTP/2 on; `h2` importable; `httpx[http2]` in requirements.
- `test_time_guard_fails_without_success_rows`: budget patched to 1 s, 0.5 s per query, 50 domains: fails under 3 s with `Time limit: checked`, no rows pushed.

Existing shared tests, copied unchanged: `test_vendored_caps_identical_to_shared`, `test_actor_json_private_unpriced_180s_256mb`, `test_no_prices_and_no_charging`, `test_allow_lists_and_public_actors_untouched_by_name`, `test_openapi_lowered_maxima`, `test_no_token_values_or_real_bearer_in_new_files` (in `apify-actors/tests/test_rapidapi_proxy.py`).

New test to add in this PR (1), in `apify-actors/tests/test_rapidapi_proxy.py`:
- `test_rapidapi_copies_not_in_push_allow_lists`: none of the three `rapidapi-*` names is in `apify_guard.PRIVATE` or `apify_guard.LIVE`, none appears in the `workflow_dispatch` options of `.github/workflows/apify-push.yml` or `apify-actors/ci/apify-push.yml`, and no `on.push.paths` entry of `apify-push.yml` matches `apify-actors/rapidapi-.../`.
- The PR description lists `git diff --stat adc0d4e4 -- <the copied rapidapi paths>`; it must be empty (every copied file byte-identical to `adc0d4e4`).

Expected counts in the PR description: DNS copy 24, availability copy 36, sitemap copy 34, `test_rapidapi_proxy.py` 54 (53 + 1 new), `apify-actors/tests` full 378 (377 + 1), `ruff check apify-actors` clean, root `npm test`, `tsc --noEmit`, `npm run build` green.

## Switches
There is no runtime switch in these copies. They are private, unpublished and unpriced on Apify, and nothing in this repo turns them on. The "off" state is: not pushed, not listed, not priced.

## Collisions
- PR #318 (copy-leftovers): merged 10 Dec 06:05 IST (`4429c640`); AVC site only.
- B2 and the go-live runbook: `ai-visibility-check/` (site, engine, `deploy/`) and `docs/internal/code-map.md`. No overlap; this CR leaves code-map alone.
- GHL App 2 Part 2 (#321, PR #322): merged (`a65b9700`); `ghl-audit-app/` only.
- Chrome store-assets request: `chrome-ext/` and `ai-visibility-check/site/chrome-ext-privacy.html`. No overlap.
- PR #178 (Apify Store titles, old): touches public actor READMEs and `test_listing.py`; no rapidapi file. Low risk.
- Only shared surface: `apify-actors/tests/test_contract.py` (9 added lines).

## Gaps found (DOM vet)
1. **Spec is out of date on the build.** The spec (9 Dec) says CR-138 is "already written, waiting for Dvir's pick". Option 2 was in fact run by #159 on 1 Dec and built at `adc0d4e4`. The remaining work is landing it on main, not writing it.
2. **The Dec 1 DOM answer's reason is gone.** It said putting the copies on main "deploys to Render". `render.yaml` has ignored `apify-actors/**` since 27 Nov (`75b3bf20`), and `apify-push.yml` does not list the rapidapi folders. Landing on main by PR is safe and fits CLAUDE.md ("work on main, no branches").
3. **Main's newer guards fail without A and B** (contract unpriced exception, compat baselines). The spec does not mention them.
4. **Apify side is not in sync.** The private Apify build of the DNS copy is 0.1.1 (29 Nov), from before `adc0d4e4`. After this PR merges, main has the fix but Apify does not until a private push, which needs Dvir's yes. Also `apify push` ignores `timeoutSecs` 180 (README), so a post-push PUT of run options is a later manual step.
5. **HTTP/2 "one connection".** The pool allows up to 10 connections and there are two DoH hosts (Cloudflare, Google fallback). HTTP/2 multiplexes per connection, so this is fine, but it is not literally one connection. No change asked.
6. **Version mismatch:** `actor.json` says 0.1, CHANGELOG has 0.1.2. Cosmetic; not changed here.
7. **Spec wording on PayPal:** spec yes 1 was a check; Dvir confirmed at 06:01 that Receive works.

## After merge (manual, not Claude; each needs Dvir's own yes where marked)
1. DOM: box timing re-check of 100 real resolving domains, 17 selectors (offline against fake DoH is not enough; real DNS is a lookup, not a paid call).
2. Private push of `rapidapi-bulk-dns-email-auth-checker` only, by hand, **Dvir's yes** (spec yes 3).
3. Gavriel: gateway re-test with all three listings still private: 2 domains → 201; 100 real domains → 201 within 180 s (time written down); 101 → fast 400, not 504.
4. Listing text "up to 200" → "up to 100", plan prices, and publishing the three APIs: **each Dvir's own yes** (spec yeses 4 and 5).

## Dvir's yeses still needed later (none needed for this build)
- Private push of the fixed DNS copy to Apify.
- RapidAPI plan prices $9 / $25 / $75 / $150 a month.
- Publishing the three APIs on RapidAPI and accepting its terms (listing text updated to "up to 100").

## DOM answer (10 Dec 2026)

DOM checked this CR against CLAUDE.md and main `8cebc1e1`: `adc0d4e4` is the head of `claude/issue-159-20261201-1505` ("cap 100, HTTP/2 client, 120 s time guard (CR-138)"); the six copied paths are 73 files, all added and none modified against main; `render.yaml` ignores `apify-actors/**`; `apify-push.yml` push paths name only four public actor folders (no `rapidapi-` match), and its `workflow_dispatch` options and `all-new` list name no `rapidapi-*` copy; `apify_guard.PRIVATE` and `LIVE` hold none of them. `apify-actors.yml` installs every `apify-actors/*/requirements.txt` and runs each actor's `tests/`, so the three copies' tests run in CI after merge. Gaps 1-3 and 7 of the vet are right.

**No conflict with the founder rules:** code and tests only, the copies stay private and unpriced, no push, publish, price or listing, no network in tests. Landing on `main` fits "work on main". DOM does not build it: one `@claude` issue, linking this file with this answer as the definition of done. It may open now; it shares no file with the B2/runbook chain except as below.

**One conflict with CLAUDE.md, and DOM's resolution:** "A file ... added ... updates the code map in the same commit", against "Do not edit ... `docs/internal/code-map.md`". **DOM's choice:** the PR adds one row to `docs/internal/code-map.md`, right after the `apify-actors/podcast-transcriber/` row: `` `apify-actors/rapidapi-bulk-dns-email-auth-checker/`, `rapidapi-bulk-domain-availability-checker/`, `rapidapi-sitemap-url-extractor/`, `rapidapi-proxy/`, `shared/rapidapi_caps.py` `` | `` Private, unpriced RapidAPI copies (never charge; not in `apify_guard` `PRIVATE`/`LIVE`, not in `apify-push.yml`): caps in `rapidapi_caps.py` (DNS 100, availability 150, sitemap 400; vendored copies byte-identical), DNS copy HTTP/2 client and 120 s time guard (CR-138); `rapidapi-proxy/` OpenAPI files; tests `tests/test_rapidapi_proxy.py`, compat baselines `compat/rapidapi-*.json` ``. No other row. If B2 or the runbook edits the code map first, merge `origin/main` and keep both sides.

**Gaps (name them in the issue body):**
1. **Code map:** add it to the allowed files (above).
2. **The new test reads YAML without a YAML parser unless one is installed.** `apify-actors.yml` installs only `pytest`, `ruff` and the actors' requirements. Parse the two workflow files with plain text (the `paths:` and `options:` list lines), or import `yaml` only if every CI install already has it; do not add a dependency.
3. **"Byte-identical" check:** `git diff --stat adc0d4e4 -- <paths>` is the proof in the PR description, and `test_vendored_caps_identical_to_shared` covers the four caps files. No new test pins blob ids.
4. **Vet gap 4 stands:** after merge, main has the fix and the private Apify build (0.1.1) does not, until a private push with Dvir's own yes.

**Waiting for Dvir later (none for this build):** each is his own line, naming the exact action: the private push of `rapidapi-bulk-dns-email-auth-checker` to Apify; the RapidAPI plan prices (naming each amount); publishing the three APIs and accepting RapidAPI's terms.
