# QA: live manifest and daily drift check (CR-live-manifest-and-drift-check-2026-12-19)

Date: 19 Dec 2026. $0: every test uses fakes (an injected fetch, a fake loopback server, a fake secret). Nothing live was changed or called; this box cannot reach api.apify.com or the hosts, so no live run was made here.

## What was built
- **`ops/live-manifest.json`** (schema `live-manifest/1`), 17 entries: all 12 Apify actors of `looped_kite` by name and actor id (8 `expected_public: true`, 4 false), AVC `check.answertrackerai.com`, GHL App 1 `answertrackerai.com`, GHL App 2 `audit.answertrackerai.com`, the domain API (sslip.io host, expected 7.12.0 / `d41941fe`) and the Chrome extension (0.1.0, not published). Each entry has `expected_public`, the expected build, version or commit (`unknown` always with a `_reason`), `live_source` and a note.
  - podcast-transcriber: `expected_public: true` (Dvir, 19 Dec 2026 09:48 IST, "leave it public for now"); expected build = the repo folder tree `61e24260`, not pushed; `known_drift` on `build` with `live_recorded: "0.1.6"` and the reason "owner chose to keep it public for now (19 Dec 2026 09:48 IST); new build not pushed". It is not marked "waiting for Dvir's yes", and it is not a visibility mismatch.
  - Known builds from the 18 Dec push records: bulk-domain-availability-checker 0.1.12, domain-checkup-report 0.1.13, ai-brand-mention-check 0.2.9, bulk-pagespeed-checker 0.1.10. The other 7 actors: `unknown` with the reason (no build number in the repo; the usage file records it from the next run).
- **`ops/README.md`**: the manifest changes in the same change that deploys, pushes or publishes; prose notes never override it.
- **`scripts/live-drift-check.ts`** (Node built-ins only, like `scripts/ops-health.ts`): reads the public Store list, the newest `usage/<date>.json` of the `apify-usage` branch (stale after 2 days), the domain API `/health/ping` and `chrome-ext/manifest.json`. https allow-list (`api.apify.com` and the manifest's domain-API host), refuses `/go/`, `/r/`, `polar.sh`, http and credentials in a URL; 20 s a try, one retry only on 5xx/429/network, no auth header, reads no env secret. Prints the table surface | field | expected | live | status | note to stdout and `$GITHUB_STEP_SUMMARY`. Exit 1 on any MISMATCH or KNOWN DRIFT, 2 on a bad manifest, else 0. UNKNOWN is a warning row, never a match.
- **`apify-actors/tools/apify_usage.py`**: each actor in the usage file now also carries `build` (the `latest` tagged build number from the actor read it already makes with its token; no new call, no new secret, workflow unchanged). This is how the drift check gets build numbers without a token in the new workflow.
- **`.github/workflows/live-drift.yml`**: cron `40 6 * * *` (after `apify-usage` 06:00 UTC) and `workflow_dispatch`; `permissions: contents: read`; both checkouts `persist-credentials: false`; no secret; writes nothing.
- **`ops/host-version-check.sh`** (Part B.3): for Gavriel on the VM. Loopback only (refuses any other URL); AVC `git_sha` from `/health/full` inside the container (`AVC_CONTAINER`), App 1/App 2 `{app, version, sha}` from `/api/ops/version` with the cron secret read from `/opt/ghl/.env` / `/opt/audit/.env` inside the script, passed to curl on stdin (`-H @-`, never on a command line), unset after use; prints only allow-listed keys, SHAs hex only.
- **`.github/workflows/apify-push.yml`**: comments only. A new line names `ops/live-manifest.json` as the source of truth that the comments never override; "Already public and priced" became "Public and priced (manifest: expected_public true; podcast-transcriber's Store build is the old 0.1.6, known drift)". Trigger paths and options unchanged.
- **`docs/contract/ops-monitors.md`**: a `live-drift` section (the bots can see the new red/green job).

## Acceptance tests
| # | Test | Result | Evidence |
|---|---|---|---|
| 1 | Manifest podcast-transcriber `expected_public false`, live `isPublic true` -> non-zero, the row shows it | PASS | `tests/live-drift-check.test.ts` "1. manifest says podcast-transcriber expected_public false..." (row `apify podcast-transcriber \| public \| false \| true \| MISMATCH`, exit 1). Mocked fixture only; not the real intended state |
| 2 | A live public actor missing from the manifest -> non-zero | PASS | "2. a live public actor missing..." and "2b." (a private live actor not in the manifest, and a manifest actor missing live) |
| 3 | Build or commit differs -> non-zero; all equal -> 0 | PASS | "3. all equal: exit 0", "3. an actor build differs", "3. the domain API commit or version differs" (also a 40-char vs 8-char SHA of the same commit match) |
| 4 | Unreadable (timeout, 404, token missing) -> unknown, never a match | PASS | "4. unreadable values..." (timeout, HTTP 404, no build in the usage file, no usage file, a 9-day-old usage file); "a 503 is tried once more, a 404 is not" |
| 5 | No token or bearer value in output/logs (fake secret) | PASS | "5. no token or bearer value..." (fake `APIFY_TOKEN` in env: absent from output and URLs, no Authorization header sent; the script source reads no secret env); host script: "prints app, version and sha... the secret goes only in the header, never in the output" and the wrong/missing-secret case |
| 6 | Allow-list refuses `/go/` and `polar.sh` | PASS | "6. the allow-list refuses /go/, polar.sh, /r/, http, unknown hosts and credentials in the URL" |
| 7 | apify-push.yml trigger paths unchanged; workflow lint; existing tests green | PASS | "apify-push.yml: the trigger paths are unchanged" (exact list pinned), plus `apify-actors/tests/test_push_and_usage.py` and `test_cold_start_pack.py` workflow checks; `actionlint` 1.x on `live-drift.yml` and `apify-push.yml`: exit 0, no finding; `tests/ops-workflows.test.ts` now also covers `live-drift` (schedule + dispatch, contents read only, no secret, no push/curl, persist-credentials false, no 23:xx/00:xx cron) |
| - | The real manifest | PASS | "the real manifest" block: well formed, all CR surfaces, 8 public / 4 private, podcast known drift with Dvir's reason and no "waiting for Dvir", every `unknown` has a reason, no secret; a run with all-equal fake answers gives 0 MISMATCH and exactly 1 KNOWN DRIFT (podcast build) |

Test runs (all green):
- Root: `npm test` 36 files, **534 passed** (22 new in `tests/live-drift-check.test.ts`, 5 new in `tests/ops-workflows.test.ts`); `npx tsc --noEmit` clean; `npm run build` ok; `npm run check-state` ok (5 domains, 6 ledger rows).
- Apify: `apify-actors/tests` **691 passed** (new `test_usage_records_the_latest_build_number_or_null`); every actor suite green; `ruff check ai-visibility-check apify-actors`: all checks passed.
- A local run of `node scripts/live-drift-check.ts` against today's real usage file (network blocked here): 13 MATCH (all 12 `public` rows and the extension version), 1 KNOWN DRIFT (podcast build 0.1.6, read from the recorded value because today's usage file has no build yet), 14 UNKNOWN (builds not in the usage file yet; Store list and `/health/ping` unreachable from this box), 4 NOT CHECKED (AVC, App 1, App 2 SHAs; Web Store); exit 1.

## Open findings
- **The job is red every day by design** while podcast-transcriber's Store build is 0.1.6 (KNOWN DRIFT exits 1, the CR's default). Proposal for Risk, not built: a separate exit code (for example 3) for "only KNOWN DRIFT", so a new mismatch stands out from the known one. Until Risk accepts it, it fails loudly.
- **Builds stay UNKNOWN until the next `apify-usage` run after this lands** (it starts writing `build`). Then DOM copies the 7 unknown build numbers into the manifest in one reviewed change. If a number differs from what we believe, that is a real finding.
- **Safe public SHA, proposal only (needs Risk and Dvir):** add the short git SHA to the public `/health` of AVC/App 1/App 2 (as the domain API's `/health/ping` already shows `commit`). A commit id of a public repo is not a secret, but it tells an attacker which code version runs. Not built.
- The commit that changes `apify-push.yml` (comments) triggers one `apify-push` run on merge; `apify_changed.py` selects no actor for these files (checked: `select(...) == []`), so it ends at "Nothing to push".

## Not done, and why
- No live run of the check (this box cannot reach the Store API or the hosts). The first scheduled run on `main` is the live proof.
- AVC/App 1/App 2 expected SHAs stay `unknown` until Gavriel runs `ops/host-version-check.sh` on the VM and reports the lines.
- The scheduled workflow needs no new secret or permission (contents read only, the default token for the second checkout). Nothing needs Dvir.

Sign-off: READY
