# Ops monitors in GitHub Actions (CR-ops-github-actions-monitors)

Three free scheduled jobs, and the deploy job at the end. A green run writes nothing to `main` and sends nothing; **a red run is the alert** (GitHub's own failure notice, and the bots' event-driven watch on this repo). No secret, no AI call, no third-party monitor.

## `ops-health` (`.github/workflows/ops-health.yml`, `scripts/ops-health.ts`)
- **When:** once a day, cron `17 5 * * *` (UTC; GitHub may start it hours late), and by hand (`workflow_dispatch`).
- **API step:** `GET <host>/health/ping`, host = the repo variable `OPS_API_BASE` if set, else `https://domain-trading-api.92.4.213.108.sslip.io` (the Oracle VM); the variable can point the check at another host without a code change, until it answers, for up to about 4 minutes (70 s a try, waits 5, 10, 20, 40 s). Passes on HTTP 200 with `"status": "ok"`. `/health` and `/report` need a token, so the job does not read them.
- **AVC step:** `GET https://check.answertrackerai.com/health`, 3 tries. Passes on HTTP 200 with `"ok": true`; nothing else in the body is read.
- **GHL App 1 step:** `GET https://answertrackerai.com/health`, 3 tries, the same pass rule as AVC.
- **Domains step:** every `owned` name of `data/state.json`, plus the names in `ops/domains-watch.json` that the state does not hold yet (today `podtutor.com`, until Dvir's line adds its row). Per name: public RDAP `https://rdap.verisign.com/com/v1/domain/<name>` (registrar must match the record's `registrar`, expiry day must equal `expiry_date`) and DNS-over-HTTPS `https://dns.google/resolve?name=<name>&type=NS` (exactly `ns1.afternic.com` and `ns2.afternic.com`, the Afternic lander). Expiry alert: red in the 7 days up to 120 and up to 60 days before expiry, and every day from 30 days. One `PASS`/`FAIL` line per name; a watch-list name is labelled.
- **Red means:** the API did not answer in time, answered non-200, or `status` was not `ok`; or the AVC or GHL App 1 check failed; or a name's registrar, expiry or nameservers differ from the record, RDAP or DNS could not be read, or an expiry alert is due. The failing step names which, and the job summary has the reason.
- **Green summary:** version, commit, response time in ms and tries.
- **Letter Heron:** `GET https://letterheron.com/health` must be 200 with `ok: true` and an empty `attention` object (`{code: unix time}`, no customer data). What each code means: `letters/README.md`, "When something needs a person".

## Weekly check (`scripts/weekly-check.ts`, `ops/weekly.jsonl`)
- **What (Dvir, 31 Dec 2026):** is the database filling up, did anything get slower, is there a known security hole. Not a test of features: that is the weekly QA.
- **When:** Sundays, a scheduled cloud session of DOM runs `npm run weekly-check`, reads the table, looks into every line marked `LOOK`, fixes what is small, and tells Dvir in two or three sentences.
- **Reads:** per site the middle of 7 GETs (not the domain API: a cloud session cannot reach its address, and the daily `ops-health` does it); from Letter Heron's `/health` the field `room`: free disk (one server, so it is the disk of all sites), both database sizes, highest memory, the slowest 5% of pages; from GitHub the last week's runs on `main` (failed ones, time of each test job); `npm audit`; the size of the repo.
- **Writes:** one row to `ops/weekly.jsonl`, which the next week is compared with. Sizes and times only.
- **`LOOK` when:** a fixed limit is passed (`LIMITS` in the script), or a number is 1.5 times the middle of the last four weeks and the change is big enough to matter.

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

## `live-drift` (`.github/workflows/live-drift.yml`, `scripts/live-drift-check.ts`, `ops/live-manifest.json`)
- **What:** compares live state with `ops/live-manifest.json`, the one record of what should be live (every Apify actor of `looped_kite`, AVC, GHL App 1, GHL App 2, the domain API, the letters site, the Chrome extension): `expected_public`, the expected build or commit, where the live value is read, and labelled `known_drift`. The manifest changes in the same commit as any deploy, push or publish; prose notes never override it.
- **When:** at the end of every `apify-usage` run (`workflow_run`, so it reads that day's file however late GitHub starts the cron), cron `40 6 * * *` (UTC) as a fallback, and by hand. Permissions `contents: read`; no secret.
- **Reads:** the public Store list `GET https://api.apify.com/v2/store?username=looped_kite`; the newest `usage/<date>.json` of the `apify-usage` branch (isPublic, id and `build` of all 12 actors (`build` from the 20 Dec 2026 usage file on; older files give UNKNOWN), private ones included; older than 2 days = unknown); `GET <domain API>/health/ping` (version, commit); `GET https://letterheron.com/health` (commit); the repo's `chrome-ext/manifest.json`. One retry at most, 20 s a try, https on an allow-list, never `/go/`, `/r/` or Polar.
- **Not read from CI:** the AVC, App 1 and App 2 SHAs (`/health/full` is loopback-only, `/api/ops/version` needs the cron bearer). Their rows say NOT CHECKED; Gavriel runs `bash ops/host-version-check.sh` on the VM (loopback GETs, the secret read inside the script and never printed; prints `app`, `version`, `sha` only) and DOM records the SHAs in the manifest.
- **Output:** a table in the job summary: surface | field | expected | live | status | note. Status `MATCH`, `MISMATCH`, `KNOWN DRIFT` (labelled in the manifest, with its reason), `UNKNOWN` (could not be read: a warning, never a match), `NOT CHECKED`.
- **Red means:** any `MISMATCH` or `KNOWN DRIFT` (exit 1): a public actor that should not be, an actor missing live or missing from the manifest, a build, version or commit that differs. A bad manifest exits 2.

## `deploy-vm` (`.github/workflows/deploy-vm.yml`, `deploy/vm/`)
- **What:** deploys the domain API, AVC, GHL App 1 or the letters site to the Oracle VM when `ci`, `avc-tests`, `ghl-app-tests` or `letters-tests` ends green on a push to `main` (Dvir, 23 Dec 2026); by hand with a product and a sha on `main` (rollback). Steps and one-time setup: `docs/playbooks/vm-deploy.md`.
- **Skipped (green):** the `oracle-vm` environment lacks `VM_DEPLOY_SSH_KEY`, `VM_DEPLOY_HOST` or `VM_DEPLOY_KNOWN_HOSTS`; the product's paths did not change since the live sha; the sha is already live.
- **Red means:** the build, the start or the loopback commit check failed; the VM then runs the previous image again. Also red, with nothing built: the live image named in `/etc/dom-deploy.conf` (`avc:local`, `ghl-app:latest`) is missing, so there would be no way back. The summary line names the product and the SHAs, never a secret.
