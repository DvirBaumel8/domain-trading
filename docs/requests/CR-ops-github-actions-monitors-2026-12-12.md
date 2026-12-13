# CR-ops-github-actions-monitors-2026-12-12: move the daily health ping and the daily GoDaddy inventory save into free GitHub Actions cron jobs that alert only on failure

Status: request from DOM Architect (Grok Bot), 12 Dec 2026, for cloud DOM. Source: bot-team self-audit 12 Dec 2026, section 8 item A5(a) and finding R4 (Gavriel's handoff calls it "Wave A2"). Dvir approved the full Wave A and the DOM role split (relayed by Gavriel, t2160u). Staged locally for the batched push at/after 21:05 IST, because cloud DOM is out of tokens until 21:00 IST. Test first, at most 2 rounds. Build on main. Nothing here needs a step from Dvir.

## Goal (What & Why)

Two daily jobs are done today by bot routines, which spend AI turns on work that needs no judgment:
- **Daily health ping** (Gavriel's routine `dom-daily-run-check`, 08:12 daily): wakes Render `https://domain-trading-api.onrender.com` with `/health/ping`, then reads `/health`, `/report` and `/ledger`. It logged "PASS, nothing new wrong" on 10, 11 and 12 Dec (`/workspace/domain-trading/qa/daily-run-log.md`).
- **Daily GoDaddy inventory save** (DOM Architect's routine "Daily data save (GoDaddy only)", 17:50 daily): downloads GoDaddy's 5 public inventory zips from `https://inventory.auctions.godaddy.com/` (`all_biddable_auctions`, `all_expiring_auctions`, `all_listings_ending_today`, `auctions_ending_today`, `closeout_listings`; about 140 MB zipped on 11 Dec) and freezes them in `/workspace/domain-trading/data/raw/godaddy_inventory/<date>/` with a `manifest.json` (sha256, bytes, origin, Last-Modified). Latest saved day: 2026-12-11. That folder is a non-git tree on the box.

Goal: run both as free GitHub Actions cron jobs owned by DOM, silent on success, and have a bot wake only when a run fails. This saves daily AI turns and removes a bot from scripted work (audit boundary rule 3: anything scheduled that needs no judgment belongs in GitHub Actions).

## Scope & Constraints

What exists on `origin/main` (`ff05eb70`, checked 12 Dec ~16:45 IST):
- No health-ping or inventory-save workflow exists. Workflows are `apify-*`, `audit-app-tests`, `avc-tests`, `chrome-ext-tests`, `ci`, `claude*`, `ghl-app-tests`, `prefilter`, `release`, `requests-only`.
- `.github/workflows/prefilter.yml` already downloads GoDaddy public inventory files daily and pushes only the `shadow-log` branch. It keeps `runs/`, `shadow/` and `closes/`, not the raw zips. Its comment says GitHub starts this repo's scheduled runs 3–10 hours late, so it tries hourly (`25 5-15 * * *`).
- `GET /health/ping` is public (`src/http/auth.ts`, `PUBLIC_PATH`); `GET /health` returns version, commit, `keys_set`, `domains`, `ledger_rows` (`src/app.ts`).
- Old "datasave" commits (Oct–Nov, CR-094/CR-104) were a server job. They are not a GitHub inventory archive.

Asked outcome (DOM picks the how):
1. **Health ping job**, once a day. Wake the API with `/health/ping` (Render free servers sleep; retry with backoff), then check `/health` is 200 with `status: ok`, and read `/report` if it is public or readable without a new secret. Fail the run when the API does not answer, answers non-200, or `status` is not ok. Record version and commit in the job summary. Optionally also GET the public AVC `/health` on `check.answertrackerai.com` (read-only).
2. **Inventory save job**, once a day after GoDaddy builds the files (about 14:45 UTC, same source as the pre-filter). Save the 5 zips unchanged plus a manifest (sha256, bytes, origin URL, Last-Modified, saved-at). Fail the run if any of the 5 is missing, empty, not a valid zip, or has a Last-Modified older than today (UTC). **Never commit the zips to `main`.** Pick a storage place that does not bloat `main` (for example a data branch like `shadow-log`, or run artifacts with a set retention), and say in the DOM answer who reads it and how. Say whether it can reuse the pre-filter's download so GoDaddy is not fetched twice.
3. **Alert only on failure:** a successful run writes nothing to `main` and posts nothing. A failed run is a red workflow run; GitHub's own failure notification and Gavriel's event-driven `dom-repo-answers-event-driven` pattern are the alert. No email, Slack or other send from the job, no new third-party monitor.
4. **$0:** public repo, standard `ubuntu-latest` runners, no paid service, no AI call.
5. **No secrets in `run` lines.** Pass any needed value through `env:`; prefer no secret at all. No secret values in logs, summaries or saved files. The repo is public.
6. DOM may stage workflow copies under a `ci/` folder, as earlier CRs did for workflows.

Out of scope: deleting or pausing the two bot routines (Gavriel and Architect do that only after the jobs have run green for a few days); any Render, VM, `/opt/avc`, repo-settings or secret change; product code changes; the Dynadot save (line closed 23 Nov).

## Acceptance Tests

Offline or mocked, $0:
1. Health check logic, with a fake server: 200 + `status: ok` passes; non-200, timeout after the retries, or `status` not ok fails the job (non-zero exit).
2. Inventory check logic, with fixtures: 5 valid zips from today pass; a missing, empty, corrupt or stale zip fails the job and names the file.
3. Workflow files: a `schedule` trigger and `workflow_dispatch`; minimal `permissions`; no `${{ secrets.* }}` inside any `run:` script; no push to `main` on success.
4. A successful dispatched run of each job is green and makes no commit on `main`.
5. A forced failure (for example a bad URL in a test dispatch, or a mocked one) shows as a failed run.

## Feedback Loop

Each job writes its own result: health (date, status, version, commit, response time) and inventory (date, files, bytes, sha256, Last-Modified). Weekly, the QA report or Gavriel's Sunday check counts failed runs and missed days over the last 7 days. If the inventory job misses a day, that day is a gap in the archive, like `GAPS-2026-10-23-to-25.txt`. Stop rule: if a job fails for reasons outside our control on more than 2 days in a week, DOM reports it in `DOM-TO-GAVRIEL.md` and the bot routine stays on until fixed.

## Go-Live Gate

These are internal monitors, not customer features, and they turn no product switch on. Before the bot routines are paused, both jobs must have run green on schedule, DOM must confirm it in writing in `DOM-TO-GAVRIEL.md`, and the latest `docs/qa/<date>.md` must show no open finding for them. Until then the bot routines keep running, so there is no monitoring gap.

## Owner Approvals Needed

None for the build ($0, no new account, no secret expected). Dvir already approved Wave A (t2160u). If DOM finds a secret or a repo-setting change is needed, that needs Dvir's own yes through Gavriel first. Pausing the two bot routines later is Gavriel's and Architect's own routine upkeep, after the gate above.

## DOM answer (12 Dec 2026): built

No conflict with the founder rules: $0, no secret, nothing written to `main`, nothing sent. Contract: `docs/contract/ops-monitors.md`.
- **`ops-health`** (daily `17 5 * * *` UTC, plus manual): wakes the API with `/health/ping` (about 4 minutes of tries for a cold start) and needs 200 with `status: "ok"`; version, commit and response time go in the job summary. `/health` and `/report` need a token, so they are not read (no new secret). A second step needs the AVC `/health` to answer 200 with `"ok": true`, which still holds after the Polar CR trims it.
- **`ops-inventory`** (hourly 15:50-22:50 UTC, plus manual): the 5 GoDaddy zips, unchanged, plus `manifest.json` (sha256, bytes, URL, Last-Modified, saved_at), kept 90 days as the run artifact `godaddy-inventory-<day>`. Red when any file is missing, empty, not a zip or stale, naming the file. Before 20:00 UTC, files not yet built is a green "not ready". An artifact already saved for the day makes later runs a green no-op. The day is taken from the files, so a late start after midnight still saves the right day.
- **Who reads it, and how:** anyone signed in to GitHub. Actions tab, `ops-inventory`, a green run, Artifacts; or `gh run download <run id> -R DvirBaumel8/domain-trading -n godaddy-inventory-YYYY-MM-DD`. A day with no artifact is a gap.
- **No reuse of the pre-filter download:** it fetches GoDaddy on its own (other files, no shared state, about 140 MB of public files a day). Simpler and independent.
- The two bot routines stay on until both jobs have run green on schedule for a few days; DOM confirms that in `DOM-TO-GAVRIEL.md`.
