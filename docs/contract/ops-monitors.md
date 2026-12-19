# Ops monitors in GitHub Actions (CR-ops-github-actions-monitors)

Two free scheduled jobs. A green run writes nothing to `main` and sends nothing; **a red run is the alert** (GitHub's own failure notice, and the bots' event-driven watch on this repo). No secret, no AI call, no third-party monitor.

## `ops-health` (`.github/workflows/ops-health.yml`, `scripts/ops-health.ts`)
- **When:** once a day, cron `17 5 * * *` (UTC; GitHub may start it hours late), and by hand (`workflow_dispatch`).
- **API step:** `GET <host>/health/ping`, host = the repo variable `OPS_API_BASE` if set, else `https://domain-trading-api.92.4.213.108.sslip.io` (the Oracle VM); the variable can point the check at another host without a code change, until it answers, for up to about 4 minutes (70 s a try, waits 5, 10, 20, 40 s). Passes on HTTP 200 with `"status": "ok"`. `/health` and `/report` need a token, so the job does not read them.
- **AVC step:** `GET https://check.answertrackerai.com/health`, 3 tries. Passes on HTTP 200 with `"ok": true`; nothing else in the body is read.
- **Red means:** the API did not answer in time, answered non-200, or `status` was not `ok`; or the AVC check failed. The failing step names which, and the job summary has the reason.
- **Green summary:** version, commit, response time in ms and tries.

## `ops-inventory` (`.github/workflows/ops-inventory.yml`, `scripts/ops-inventory.ts`)
- **What:** GoDaddy's 5 public inventory zips at `https://inventory.auctions.godaddy.com/<name>.json.zip` (`all_biddable_auctions`, `all_expiring_auctions`, `all_listings_ending_today`, `auctions_ending_today`, `closeout_listings`), saved byte for byte, plus `manifest.json`: `day`, `source`, `saved_at`, and per file `name, file, url, bytes, sha256, last_modified`. It fetches GoDaddy on its own, apart from the pre-filter (other files, no shared state; about 140 MB once a day).
- **When:** cron `50 15-22 * * *` (UTC) and by hand. GoDaddy builds the files at about 14:45 UTC and GitHub starts this repo's scheduled runs 3-10 hours late, so it tries every hour; the first run that finds the day's files saves them.
- **The day:** from 15:00 UTC the expected day is today (UTC), before that yesterday. Each file's HTTP `Last-Modified` (a `HEAD` request, no download) must be on that day, all five the same day.
- **Outcomes:**
  - *saved* (green): all five downloaded and checked; uploaded as the run artifact `godaddy-inventory-<YYYY-MM-DD>`, kept **90 days**.
  - *already saved* (green): the artifact for that day already exists; nothing downloaded.
  - *not ready* (green): from 14:00 to 20:00 UTC a file is missing or older than the expected day.
  - *failed* (red): a file is missing, empty (0 bytes), not a valid zip (no end-of-central-directory record or a bad one), or its `Last-Modified` is older than the expected day outside that window. Each problem names the file. Nothing is uploaded.
- **Where:** run artifacts of this repo, never a branch. Actions tab -> `ops-inventory` -> a green run -> Artifacts, or:
  `gh api repos/DvirBaumel8/domain-trading/actions/artifacts?name=godaddy-inventory-YYYY-MM-DD` then `gh run download <run_id> -R DvirBaumel8/domain-trading -n godaddy-inventory-YYYY-MM-DD`. Downloading an artifact needs a signed-in GitHub account (any account for a public repo). A day with no artifact is a gap in the archive.
