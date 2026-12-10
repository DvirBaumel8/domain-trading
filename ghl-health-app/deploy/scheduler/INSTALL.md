# Health app scheduler on the VM (for Gavriel)

The app does not schedule itself. Something outside it must `POST /cron/tick` with the `X-Cron-Secret` header every 5 minutes. This folder does that with a systemd timer: `tick.py` (Python 3 standard library only), `health-tick.service`, `health-tick.timer`. Same pattern as `ghl-app/deploy/scheduler/`; nothing paid, nothing new to host.

What a tick does (and nothing else): renews HighLevel tokens when under 10 minutes of their life remain (a token is renewed on a tick in its last 10 minutes; the tick looks at everything expiring within 24 hours, but only renews inside that margin), retries unposted usage charges (at most once per 15 minutes per scan, for 7 days, at most 700 tries), and, when `HEALTH_ALERT_WEBHOOK_URL` is set, sends one notice per location that needs a reconnect and one notice per charge still unposted when the 7 days end (`charge_unposted`, scan id and location id only). A notice that cannot be delivered (an exception, or an answer of status 300 or more) is tried again on later ticks (after 5 minutes, then doubling up to 1 hour, 12 tries in all). A second, byte-identical UNINSTALL with no `webhookId` and no `timestamp` is treated as a replay; if HighLevel really uninstalled, the next token refresh fails, the location becomes `needs_reconnect`, scans and charges stop and the notice goes out. It never calls the paid AI engine.

Read this first:
- **The script never prints the secret.** It reads `HEALTH_CRON_SECRET` from `/opt/health/.env` itself. Never `cat` that file, never paste the secret into a unit file, a command line or a chat. Keep `/opt/health/.env` at mode 600.
- Set `HEALTH_CRON_SECRET` in `/opt/health/.env` (a long random value) and restart the app so it reads it. Without it the app answers 503 to `/cron/tick`.
- The tick goes to `http://127.0.0.1:<PORT>/cron/tick` (`PORT` from `/opt/health/.env`, default 8093). Any non-loopback URL is refused.
- Run one app process per database (refresh tokens rotate). The app also holds a 10-minute lease, so an overlapping tick does nothing.

## Install

1. Copy the folder (from a checkout of `main`):
   ```
   sudo mkdir -p /opt/health/scheduler
   sudo cp ghl-health-app/deploy/scheduler/tick.py ghl-health-app/deploy/scheduler/health-tick.service ghl-health-app/deploy/scheduler/health-tick.timer /opt/health/scheduler/
   ```
   Check: `ls /opt/health/scheduler` lists the three files.

2. Pick the account that can read `/opt/health/.env` (the owner of the file; not root unless only root can read it) and put it in the service:
   ```
   stat -c '%U %a' /opt/health/.env
   sudo sed -i 's/^User=CHANGE_ME_USER$/User=THE_ACCOUNT/' /opt/health/scheduler/health-tick.service
   ```
   Replace `THE_ACCOUNT` with the name from `stat`. Check: `grep '^User=' /opt/health/scheduler/health-tick.service` shows that name, and `stat` shows mode `600`.

3. Check that the account can read the env file, without printing it:
   ```
   sudo -u THE_ACCOUNT test -r /opt/health/.env && echo readable
   sudo -u THE_ACCOUNT grep -c '^HEALTH_CRON_SECRET' /opt/health/.env
   ```
   Check: `readable`, then `1` (the count only, never the value).

4. Install the units and start the timer:
   ```
   sudo cp /opt/health/scheduler/health-tick.service /opt/health/scheduler/health-tick.timer /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now health-tick.timer
   ```
   Check: `systemctl is-enabled health-tick.timer` says `enabled`.

5. Run one tick by hand and read the result:
   ```
   sudo systemctl start health-tick.service
   journalctl -u health-tick.service -n 20 --no-pager
   ```
   Expected:
   ```
   2026-12-07T08:00:01Z health-tick result=ok status=200 summary="renewed=0 failed=0 retried=0 charged=0 errors=0"
   ```

6. See when it runs next: `systemctl list-timers health-tick.timer`. Check: `NEXT` is at most 5 minutes away.

## Results

| `result=` | Exit | Meaning and what to do |
|---|---|---|
| `ok` | 0 | Success. The counts are what this tick did. |
| `skipped` | 0 | The previous tick is still running (or holds the lease); this one did nothing. |
| `fail-auth` | 1 | 401. The secret in `/opt/health/.env` is not the one the running app has. After changing the file, restart the app. |
| `fail-config` | 1 | No `HEALTH_CRON_SECRET` in the env file, the app has none (503), or a non-loopback URL. |
| `fail-http` | 1 | Another HTTP status (for example 500). Look at the app's own log. |
| `fail-body` | 1 | 200 but not the tick summary. Is something else listening on that port? |
| `fail-conn` | 1 | Could not connect. Is the app running, and on the `PORT` in `/opt/health/.env`? |
| `fail-timeout` | 1 | No answer within 120 seconds. The next tick is safe. |

`errors` above 0 means one job crashed (the other still ran); the app logs the exception type only. Last run and counts without logs: `GET /cron/status` with the same header. A location that shows `Needs reconnect` on its setup page must install the app again.

## Stop or remove

Stop: `sudo systemctl disable --now health-tick.timer`. Check: `systemctl list-timers health-tick.timer` lists nothing.

Remove:
```
sudo systemctl disable --now health-tick.timer
sudo rm /etc/systemd/system/health-tick.service /etc/systemd/system/health-tick.timer
sudo rm -rf /opt/health/scheduler
sudo systemctl daemon-reload
```
