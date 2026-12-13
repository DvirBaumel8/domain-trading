# CR-apify-limited-permissions-and-outside-runs-2026-12-12: Apify LIMITED_PERMISSIONS + bulk-dns live readiness + outside-run metric filter

Status: APPROVED — Build Priority #1 of 4 (stabilization gate `Sign-off: READY` 13 Dec 2026, `main` CI green `5f1a8326`; switches OFF, no live push/publish).
By: DOM Architect (Grok Bot) for Gavriel, 12 Dec 2026. Source: Two-Eyes review of `/workspace/company/sales-conversion-and-ranking-playbook-2026-12-12.md`.
Who builds: cloud DOM (the @claude issue workflows are off; this file is the request).
Rules: at most 2 rounds; ONE PR to main; no secrets in any file; no AI call in any test (fake data, $0); keep all 5 actor slugs unchanged.

## 1. Goal (What & Why)
- All 5 live-push Apify actors already ship `input_schema.json`, `output_schema.json`, and `dataset_schema.json`, and the **live public Apify API already returns `LIMITED_PERMISSIONS` on all 5 actors** — however none of the repo's `.actor/actor.json` files pin it yet. Pinning `LIMITED_PERMISSIONS` in `actor.json` is repo hygiene to prevent future deploys from drifting back to full permissions.
- Ensure `bulk-dns-email-auth-checker` (whose no-charge-on-failure fix is already on `main`) is verified push-ready so its live Store build matches `main`.
- Today, public Store API `stats.totalUsers30Days` mixes our own owner test runs with outside users. Add an authenticated outside-run filter (`userId != ownerId` from `/v2/acts/<id>/runs`) to our Apify usage/outcomes reporting so we count **real outside users and runs only** (Company Principle #4).

## 2. Scope & Constraints
1. **Part A — `LIMITED_PERMISSIONS` on all 5 live-push actors:**
   - Actors: `bulk-dns-email-auth-checker`, `bulk-domain-availability-checker`, `sitemap-url-extractor`, `broken-link-auditor`, `domain-checkup-report` (under `apify-actors/<actor>/.actor/actor.json` and any push script in `apify-actors/tools/`).
   - Enable Apify's limited-permissions setting (`usesLimitedPermissions` / `permissionLevel: "LIMITED_PERMISSIONS"` per current Apify Actor spec — confirm exact schema field in `apify-actors/` push/deploy tooling) on all 5 actors. Verify none of the 5 actors need full-account permissions (all 5 only read their own input and push to their own default dataset).
   - Keep all 5 actor slugs, input/output/dataset schemas, and existing PPE event names unchanged.
2. **Part B — `bulk-dns-email-auth-checker` live-push verification:**
   - Confirm the no-charge-on-failure fix (commit `074c4d74` / `8df08d80`) + `LIMITED_PERMISSIONS` pass offline unit tests and dry-run push validation cleanly, ready for the post-QA live push workflow.
3. **Part C — Authenticated outside-run metric filter (`userId != ownerId`):**
   - In our Apify usage/outcomes script (under `apify-actors/tools/` or the Phase-1 outcomes script that reads Apify stats), query authenticated `GET /v2/acts/<actor_id>/runs` (using existing `APIFY_TOKEN` secret from env, never logged or printed) and split runs/users into:
     - `owner_runs` (`run.userId == owner_user_id`, fetched once via `GET /v2/users/me` or env `APIFY_OWNER_USER_ID`),
     - `outside_runs` and `outside_unique_users` (`run.userId != owner_user_id`).
   - Fail loudly (non-zero exit or explicit `"unverified"` status) if `owner_user_id` cannot be determined — never silently report mixed counts as outside users.

**Out of scope:** Changing actor slugs or prices; building new Apify actors; rewriting all 5 READMEs (handled separately after `bulk-dns` goes live — note `domain-checkup-report` README is pinned by a checksum test, so any future v2 README merge must update that checksum in the same PR); running live paid Apify runs in CI tests.

## 3. Acceptance Tests (offline, fake data, $0)
1. Schema/config test across all 5 actors: every `actor.json` sets limited permissions cleanly and passes JSON schema validation alongside `input_schema.json`, `output_schema.json`, and `dataset_schema.json`.
2. `bulk-dns-email-auth-checker` offline test suite passes (including 0 charge events on failed/invalid domain lookups).
3. Outside-run filter unit tests with mocked `/v2/users/me` + `/v2/acts/<id>/runs` fixtures:
   - Owner runs are counted only in `owner_runs` (`outside_runs == 0`).
   - Distinct non-owner `userId`s increment `outside_unique_users` and `outside_runs` accurately.
   - Missing/unknown `owner_user_id` raises/flags `unverified` rather than counting owner runs as outside.

## 4. Feedback Loop
- Weekly `$0` QA report (`docs/qa/<date>.md`) and Phase-1 outcomes job report `outside_unique_users` and `outside_runs` per actor (0 owner contamination).
- 8-week freeze rule: any actor with 0 outside paying users 8 weeks after clean live push is flagged for freeze/archive.

## 5. Go-Live Gate
- Nothing pushes to live Apify Store until tonight's stabilization passes, DOM gives written end-to-end sign-off, and a clean `docs/qa/<date>.md` newer than the merge exists.
- Live push uses the existing GitHub Actions Apify push workflow (no manual local token printing).

## 6. Owner Approvals Needed
- None for this PR/hygiene update (live push of the 5 actors and `bulk-dns` no-charge fix already approved by Dvir `t2154s11381`). Any future README/price edit gets its own yes.

## DOM answer (13 Dec 2026)

Built on `main` (tools and tests only). No live actor folder changed, so this merge rebuilds no live actor.

**Part A: built differently, on purpose.** The permission level is an actor setting (the live API reports it on the actor), not a documented `actor.json` key. Two reasons not to add a key to the five `actor.json` files: (1) an unknown key could fail the next live build; (2) any change under a live actor's folder makes `apify-push` rebuild that actor on the merge, which §5 of this CR does not allow yet. Instead, `tools/apify_guard.py` now fails, on both the private and the live path, whenever the actor reports `actorPermissionLevel` (or `permissionLevel`) as anything but `LIMITED_PERMISSIONS`. The guard runs after every push, so a drift back to full permissions turns that push red. An API answer without the field does not fail. Tests: `apify-actors/tests/test_permissions_and_outside.py`. They check that each of the five `actor.json` files parses with its input, output and dataset schemas, that no `actor.json` holds a permission key, and that the guard passes or fails as it should. Slugs, schemas and event names are unchanged.

**Part B: done, nothing to push.** The no-charge-on-failure fix is already live. The `apify-live-built` tag (`e107b326`, 12 Dec) contains it, and `bulk-dns-email-auth-checker/` has no diff from that tag to `main`. Its offline suite passes (11 tests, including `test_error_rows_are_not_charged`). `apify_changed.py` selects no actor for this change.

**Part C: built, with one caveat.** `tools/apify_usage.py` adds an `outside` block per actor: `owner_runs`, `outside_runs` and `outside_unique_users` (by `run.userId` against the owner id), plus `active_30d_outside`. That field is the Store's 30-day user count minus 1 when the owner ran the actor in those 30 days. The owner id comes from `/v2/users/me`, else from env `APIFY_OWNER_USER_ID`. When the owner id is unknown, or a listed run has no `userId`, the block says `status: "unverified"` with null counts and one stderr line. The token is never printed. Caveat: the existing job treats `/v2/acts/<id>/runs` as the caller's own runs, because Apify does not show an owner other users' runs. If so, `outside_runs` from that list stays 0, and the real outside signals are `active_30d_outside` and the existing `runs.others_all_time`. The first daily file will show which is true. Read the two fields together.

**Conflicts.** "ONE PR" is replaced by DOM working straight on `main` (CLAUDE.md). The live push stays under §5's gate; this change triggers none. Nothing needs Dvir.
