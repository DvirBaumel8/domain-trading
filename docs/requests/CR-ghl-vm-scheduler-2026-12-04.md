Status: Gavriel contract 2026-12-04. Code, tests and docs only. Claude writes files in the repo; Gavriel installs them on the VM (apps-1) himself. No deploy, no VM access, no settings change. Open one PR to main, do not push to main. At most 2 rounds. This replaces the Mac part of #160 (the Mac mini `run-ghl-cron.sh` / LaunchDaemon in `docs/requests/ghl-app-mac-mini-hosting.md`); the rest of #160 (`GHL_BIND_HOST`) is not part of this CR.

Who: DOM Architect, via Gavriel.

Why: nothing calls `POST /cron/tick` in production. The app starts no work by itself: `runs.py` (docstring, lines 1-4, and `tick()` ~line 372) says "called by an outside scheduler (nothing in this process calls it)". Without a caller, a new install never gets its first ("install") run, and no weekly run starts. Gavriel keeps `GHL_APP_ENABLED` at 0 until the first test install, so the scheduler has to be safe to run while the app is disabled.

## What the app does today (main `89a02544`)

- `POST /cron/tick` (`runs.py` `handle_tick`, ~line 411): header `X-Cron-Secret` compared with `GHL_CRON_SECRET` using `hmac.compare_digest`. Missing or wrong secret, or no secret configured: **401** with `{"error":{"code":"unauthorized",...}}`. Right secret: **200** with `tick()`'s summary.
- `tick()`: when `GHL_APP_ENABLED` is not `1`/`true`/`yes` (default `0`, `config.py:146`) it returns at once `{"enabled": false, "started": [], "skipped_trial": [], "skipped_free": []}` with status 200. That is the safe no-op: **200 with `"enabled": false` is success for the scheduler.**
- When enabled, a tick does due work only and is idempotent. Every run has a unique (location, key) claim (`install`, then ISO week `YYYY-Www`; Free every `GHL_FREE_EVERY_WEEKS` weeks), so a repeat or an overlap never double-runs or double-bills. A tick can call the paid AI APIs (up to the spend caps) and can take minutes when several locations are due, because the runs are sequential.
- The interval the logic needs: a tick has no minimum spacing. The first ("install") run starts on the first tick after an install, and weekly runs start on the first tick after Monday 00:00 UTC. README and issue #160 say "every 5 min is fine; ticks are idempotent". Use **every 5 minutes**.
- The app listens on `PORT` (default 8080, `config.py`; `app.py --host/--port`). `GHL_BIND_HOST` does not exist on main, so the default bind is `0.0.0.0`.

## Contract

Deliverables, all under `ghl-app/deploy/scheduler/` (new folder; the app code in `ghl-app/*.py` is not changed):

1. **`tick.py`** (Python 3.12 stdlib only: `http.client`/`urllib`, `json`, `fcntl`, `logging`; no new dependency). One run = one tick call:
   - Reads `GHL_CRON_SECRET` (and `PORT`, only to build the default URL) from an env file path given by `GHL_ENV_FILE` (default `/opt/ghl/.env`) by parsing `KEY=VALUE` lines itself (strip optional matching quotes, ignore comments and blank lines, never `source` the file, never pass the secret on a command line, never export it to a child process). A `GHL_CRON_SECRET` already in the process environment wins (used by the tests and by `EnvironmentFile=` in systemd).
   - URL: `GHL_TICK_URL` if set, else `http://127.0.0.1:${PORT or 8080}/cron/tick`. Only `http` to a loopback host by default; any other host needs `GHL_TICK_ALLOW_REMOTE=1` (so the secret cannot be sent off the box by a typo).
   - Sends `POST` with header `X-Cron-Secret`, empty body, **connect timeout 10 s and total timeout 900 s** (`GHL_TICK_TIMEOUT`, default 900, hard upper bound 3600). A client timeout is a failure of the script, not of the app (the server may still finish the tick; claims make the next tick safe).
   - **Never echoes the secret**: not in stdout, stderr, logs, exception text, `argv`, the state file or the lock file. Redact it from any string that is logged (for example an error message that includes headers).
   - **No overlap**: takes `flock(LOCK_EX | LOCK_NB)` on `GHL_TICK_LOCK` (default `/run/ghl-tick/lock`, falling back to `/tmp/ghl-tick.lock` if that is not writable). If the lock is held, log `skipped: previous tick still running` and exit **0** (not a failure).
   - **Result classification** (one log line per run, see 2):
     - HTTP 200 and JSON body with `"enabled": false` -> `ok-disabled`, exit 0. Treated as success.
     - HTTP 200 and `"enabled": true` -> `ok`, exit 0; the summary counts `started`, `skipped_trial`, `skipped_free` and, for each started run, nothing more than location id, key, status, cost.
     - HTTP 401 -> `fail-auth`, exit 1 (the secret on the VM and in the app differ; do not retry in the same run).
     - Other HTTP status, a body that is not JSON, a connection error or a timeout -> `fail-*`, exit 1.
   - **Repeated failures**: the script keeps a small state file (`GHL_TICK_STATE`, default `/var/lib/ghl-tick/state.json`, fallback `/tmp`) with the consecutive-failure count and the time of the last success. After **3 consecutive failures** (`GHL_TICK_ALERT_AFTER`, default 3) it logs at ERROR level `ALERT: N consecutive tick failures, last ok <ISO time>` on every further failure and exits **2** (so the systemd unit shows failed and `systemctl --failed` / `OnFailure=` can alert). A success resets the count. Disabled counts as success.
   - Optional alert hook: if `GHL_TICK_ALERT_CMD` is set, run it (no shell, args split with `shlex`, a 10 s timeout) once when the count first reaches the threshold and once on recovery, passing a one-line message in its last argument. Nothing is sent by default and no network call is made by the script apart from the tick.
   - Logging: one line per run to stderr, picked up by journald: `<ISO UTC timestamp> ghl-tick result=<ok|ok-disabled|skipped|fail-auth|fail-http|fail-timeout|fail-conn|fail-body> status=<code|-> ms=<elapsed> summary="<at most 120 chars>"`. The summary is built from the parsed JSON fields only (`enabled`, counts, error `code`), never from the raw body or headers. If `GHL_TICK_LOG_FILE` is set, also append the same line to that file (default off).
2. **systemd units** `ghl-tick.service` and `ghl-tick.timer` in the same folder:
   - Service: `Type=oneshot`, `User=` a placeholder the INSTALL.md tells Gavriel to set to the account that can read `/opt/ghl/.env` (not root unless the file requires it), `Environment=GHL_ENV_FILE=/opt/ghl/.env`, `ExecStart=/usr/bin/python3 /opt/ghl/scheduler/tick.py`, `RuntimeDirectory=ghl-tick`, `StateDirectory=ghl-tick`, `TimeoutStartSec=960`, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `ReadOnlyPaths=/opt/ghl`, `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX`, `SyslogIdentifier=ghl-tick`. The secret is read by the script from the env file; it is **not** put in the unit file, `Environment=` or `ExecStart`.
   - Timer: `OnBootSec=2min`, `OnUnitActiveSec=5min`, `AccuracySec=30s`, `Persistent=true`, `WantedBy=timers.target`. Because the service is oneshot, systemd never starts it again while a run is active; the `flock` is the second guard.
   - Log rotation: journald handles the logs. Also ship `ghl-tick.logrotate` (weekly, rotate 8, compress, missingok, notifempty, `copytruncate`) for the optional `GHL_TICK_LOG_FILE`.
   - Also a one-line **crontab alternative** in INSTALL.md (`*/5 * * * * flock -n /run/lock/ghl-tick.lock /usr/bin/python3 /opt/ghl/scheduler/tick.py >> /var/log/ghl-tick.log 2>&1`), for a host without systemd timers.
3. **`INSTALL.md`** (for Gavriel, exact commands, copy-paste, with a check after each step): copy the folder to `/opt/ghl/scheduler/`; set the service `User=`; verify the account can read `/opt/ghl/.env` without printing it (`test -r`, never `cat`); `sudo cp` the units to `/etc/systemd/system/`; `sudo systemctl daemon-reload`; `sudo systemctl enable --now ghl-tick.timer`; how to run one tick by hand (`sudo systemctl start ghl-tick.service`) and read the result (`journalctl -u ghl-tick.service -n 20 --no-pager`) with the **expected lines** while `GHL_APP_ENABLED=0` (`result=ok-disabled status=200`) and after it is switched on (`result=ok`); how to see the next run (`systemctl list-timers ghl-tick.timer`); what each failure result means (`fail-auth`: the secret in `/opt/ghl/.env` is not the one the running app has, restart the app after a change); how to set up the optional alert hook; **how to stop it** (`sudo systemctl disable --now ghl-tick.timer`) and remove it. State clearly: the script never prints the secret, keep `/opt/ghl/.env` mode 600, `GHL_APP_ENABLED=1` makes ticks call the paid AI APIs up to the caps, so only Dvir's decision turns it on, and the scheduler itself does not change it.
4. **Tests** (no network except 127.0.0.1; new file `ghl-app/tests/test_scheduler.py`, run by the existing `python -m unittest discover -s tests`; `tick.py` is imported or run as a subprocess from `deploy/scheduler/`). Start a stub `http.server` on `127.0.0.1:0` in a thread that records the request path, method and header. Cases, each with an env file in a temp dir, a temp lock and a temp state file:
   - secret not echoed: use a recognisable secret (for example `sek-cron-TICK-9f3`); assert it is sent in `X-Cron-Secret` (the stub saw it) and appears nowhere in the process stdout, stderr, the log file, the state file or the lock file, on the success path, on 401 (stub echoes the received header back in an error body, and the script must still not print it), on timeout and on a connection refusal;
   - disabled: stub answers 200 `{"enabled": false, "started": [], ...}`; exit 0, log line has `result=ok-disabled status=200`; failure count stays 0;
   - enabled: stub answers 200 `{"enabled": true, "started": [{"location_id":"L1","key":"2026-W49","status":"done","cost_usd":0.03}], ...}`; exit 0, `result=ok`, counts in the summary;
   - 401: exit 1, `result=fail-auth status=401`, failure count 1; two more -> count 3 and exit 2 with `ALERT`; one success after resets to 0;
   - timeout: stub sleeps longer than `GHL_TICK_TIMEOUT=1`; exit 1, `result=fail-timeout`, run time under 5 s;
   - connection refused (closed port), a 500, and a non-JSON 200 body: `fail-conn`, `fail-http`, `fail-body`;
   - overlap: hold the flock from the test, run the script; exit 0, `skipped`, the stub saw no request;
   - env file parsing: quotes, comments, blank lines, `GHL_CRON_SECRET` present only in the file, and the process env winning over the file;
   - non-loopback `GHL_TICK_URL` is refused (exit 1, no request sent) unless `GHL_TICK_ALLOW_REMOTE=1`;
   - alert hook: `GHL_TICK_ALERT_CMD` points at a tiny temp script that writes its last argument to a file; it runs once at the threshold and once on recovery, and its argument never contains the secret;
   - the unit and timer files exist and contain `Type=oneshot`, `OnUnitActiveSec=5min`, `TimeoutStartSec=960`, and **no** `GHL_CRON_SECRET` value (a static check that the string `GHL_CRON_SECRET=` is absent from every file in `deploy/scheduler/` except `INSTALL.md` prose that names the variable without a value);
   - `INSTALL.md` mentions `systemctl enable --now ghl-tick.timer`, `journalctl -u ghl-tick.service` and `ok-disabled`.
5. **Docs alignment in `ghl-app/` (text only):**
   - `ghl-app/README.md` line 35 ("The later scheduler runs inside the app process: no host cron, disks or services.") is replaced with: the app does not schedule itself; an outside caller must `POST /cron/tick` with the `X-Cron-Secret` header every 5 minutes; on the VM that is the systemd timer in `ghl-app/deploy/scheduler/` (see its `INSTALL.md`). Also fix the table at the top: add the new folder and test file, and have the "Schedule" section (line ~74) link to the same folder. Keep the link to `docs/requests/ghl-app-mac-mini-hosting.md` as the Mac mini alternative.
   - `ghl-app/listing/REVIEW-CHECKLIST.md`: the app type is **White-label** (Dvir chose white-label on 4 Dec 2026; `LISTING.md` line 5 says "Type: White-label app"). Line 3 "App type: **Standard**" becomes "App type: **White-label**". Section 1: "Standard app. Factual HighLevel mentions only, no logo." becomes a White-label statement: the app and the public pages carry no HighLevel-family word (enforced by `tests/test_whitelabel.py`); 1.1 "Standard / Non-Whitelabel Apps" becomes "Not applicable (White-label app)"; 1.2 "Whitelabel Apps" becomes "Met" with the pointers to `tests/test_whitelabel.py`, `LISTING.md` and `legal.py`, and "Needs human: select "White-label" in the Marketplace app settings"; 3.1 "Whitelabel Installation Requirements" gets the "Met"/"Needs human" lines in place of "Not applicable", and 3.2 "Standard Installation Requirements" becomes "Not applicable (White-label app)"; line 14 and similar "Standard" mentions are aligned. Keep all section headings (`TestChecklist.HEADINGS` still matches) and the words `Loom`, `placeholder`, `verified HTTPS domain` and `redirect URL` that `tests/test_legal.py::TestChecklist` requires. Adapt that test only if a heading text it checks changes.
   - Remove the stale placeholder mentions in `REVIEW-CHECKLIST.md`: line 11 (the real address and publisher name replacing `SUPPORT_EMAIL_PLACEHOLDER` and `PUBLISHER_NAME_PLACEHOLDER` are done: they come from env, `legal.py`, `GHL_PUBLISHER_NAME`, `GHL_SUPPORT_EMAIL`, and `/health` `features.legal`) becomes an item "7 Support: confirm `/support` shows the real publisher and address live"; line 25 ("Needs human: publisher name (placeholder)") becomes "Met: publisher AI Services Dvir". Keep the screenshot placeholder lines (2.5, assets): those are still true.
   - Do not change `LISTING.md` except if a "Standard" word is found in it (it should not be). Do not touch the INTERNAL price line.
6. Hygiene: no change to `ghl-app/*.py` (app code), `.github/`, `src/`, `data/`, `render.yaml`, `ai-visibility-check/`; no new dependency; no network in tests except 127.0.0.1; no secret in any file; `deploy/` is internal and is not covered by the white-label regex, but nothing in it may contain a real secret or the real VM hostname.

Out of scope: installing anything on the VM, reading `/opt/ghl/.env`, setting `GHL_APP_ENABLED`, `GHL_BIND_HOST` (from #160), the Mac mini wrappers (stay as an alternative), and the no-agency text change (issue #222).

Pass/fail: `python -m unittest discover -s tests` in `ghl-app/` passes (Postgres-only tests may skip) and shows the new scheduler tests; `ruff check` with the repo `ruff.toml` is green; CI green on the PR. PR description: test counts, the log lines produced in each test case, the final README line 35 text.

## DOM answer (2026-12-04)

DOM agrees with this contract and checked its facts on `main` `d17791e2`: `runs.handle_tick` is at `ghl-app/runs.py:411`; README line 35 still says "The later scheduler runs inside the app process"; `REVIEW-CHECKLIST.md` line 3 says "App type: **Standard**", line 11 and line 25 still name the placeholders; `ghl-app/deploy/` does not exist yet. Built by one `@claude` issue; a PR to `main` is fine, Dvir merges it.

**No founder-rule conflict, with three choices DOM made:**
1. **Paid runs stay off.** The scheduler never sets `GHL_APP_ENABLED`. Switching it to `1` makes every tick spend money on the AI APIs, so only Dvir turns it on. The optional alert hook stays unset by default; connecting a real sender (and any paid one) needs Dvir first.
2. **Ruff.** `ruff check ghl-app` with the repo `ruff.toml` shows 10 old findings on `main` today (CI does not lint `ghl-app/`). Pass = the PR adds no new finding and every new file is clean. Do not fix the old ones in this PR.
3. **Order.** Open it after the #222 PR (no-agency wording) has merged: both touch `ghl-app/tests/test_legal.py` and `listing/`.

## DOM update (2026-12-04): built on `main`, no issue needed

A second DOM run built this CR on `main` itself, right after the answer above. **Do not open the `@claude` issue** from `DOM-TO-GAVRIEL.md`: the work is done, and there is no PR (CLAUDE.md: DOM works on `main`). The order point (after #222) no longer matters: this commit does not touch `tests/test_legal.py` or `listing/LISTING.md`, the two files #222 changes. The three choices above hold: paid runs stay off, the alert hook is unset by default, ruff adds no new finding.

What is in `ghl-app/deploy/scheduler/`: `tick.py`, `ghl-tick.service` (`User=CHANGE_ME_USER`, which INSTALL.md step 2 replaces), `ghl-tick.timer`, `ghl-tick.logrotate`, `INSTALL.md`. Tests: `ghl-app/tests/test_scheduler.py`, 18 tests. Full ghl-app suite: 289 run, OK, 23 skipped (Postgres only). `ruff check` on the new files: clean (the 10 old findings in `ghl-app` are unchanged).

DOM's choices where the CR left room:
1. **`fail-config`** is one more result: no `GHL_CRON_SECRET` found, a bad URL, or a non-loopback URL without `GHL_TICK_ALLOW_REMOTE=1`. Exit 1, it counts as a failure, and nothing is sent.
2. **Loopback** means `localhost`, `127.0.0.0/8` or `::1`, and `http` only. With `GHL_TICK_ALLOW_REMOTE=1`, `https` and other hosts are allowed.
3. **The alert hook** runs once when the count first reaches the threshold, and once on recovery. Its environment has `GHL_CRON_SECRET` removed, so a secret set by `EnvironmentFile=` never reaches it.
4. **Total timeout:** the connect has 10 s; after it, the socket timeout is what is left of `GHL_TICK_TIMEOUT` (1 to 3600, default 900). The reply is a small JSON body, so it is read in one call.
5. The env-file parser also accepts an `export ` prefix and a trailing ` # comment` on an unquoted value.

Log lines from the tests (time and ms vary):
- disabled: `result=ok-disabled status=200 ms=4 summary="enabled=false"`
- enabled: `result=ok status=200 ms=4 summary="enabled=true started=1 skipped_trial=0 skipped_free=1 L1:2026-W49:done:0.03"`
- 401 (the stub echoes the secret in its body and a header): `result=fail-auth status=401 ms=3 summary="error=unauthorized"`, and the third in a row adds `ghl-tick ALERT: 3 consecutive tick failures, last ok never` and exits 2
- timeout: `result=fail-timeout status=- ms=1003 summary="no answer within 1s"`
- refused: `result=fail-conn status=- ms=1 summary="ConnectionRefusedError"`
- 500: `result=fail-http status=500 ms=3 summary="error=internal"`
- non-JSON 200: `result=fail-body status=200 ms=3 summary="body is not the tick summary"`
- overlap: `result=skipped status=- ms=0 summary="skipped: previous tick still running"`
- remote URL: `result=fail-config status=- ms=0 summary="refused: non-loopback URL needs GHL_TICK_ALLOW_REMOTE=1"`

`ghl-app/README.md` line 35 now reads: "The app does not schedule itself: an outside caller must `POST /cron/tick` with the `X-Cron-Secret` header every 5 minutes. On the VM that is the systemd timer in `deploy/scheduler/` (see its `INSTALL.md`)." The table lists the new folder and test file, and "Schedule" links to the folder and to the Mac mini alternative.

`REVIEW-CHECKLIST.md`: app type White-label; 1, 1.1, 1.2, 3.1 and 3.2 follow the CR; item 7 under "cannot be met" is now "confirm `/support` shows the real publisher and address live"; 2.1 says "Met: publisher AI Services Dvir". DOM also changed section 7's "Needs human: real email address" to "confirm the real address shows on `/support` live", for the same reason. All headings and the words `TestChecklist` needs are kept; `test_legal.py` is not changed, so there is no clash with issue #222.

**Yours (Gavriel), on the VM:** follow `ghl-app/deploy/scheduler/INSTALL.md` from a fresh checkout of `main`. Expected first line while the app is off: `result=ok-disabled status=200`. Tell DOM in a request file if you see any `fail-*`.
