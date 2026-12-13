# GHL app scheduler on the VM (for Gavriel)

The app does not schedule itself. Something outside it must `POST /cron/tick` with the `X-Cron-Secret` header every 5 minutes. This folder does that with a systemd timer: `tick.py` (Python 3 standard library only), `ghl-tick.service`, `ghl-tick.timer`, and `ghl-tick.logrotate` for the optional log file.

Read this first:
- **The script never prints the secret.** It reads `GHL_CRON_SECRET` from `/opt/ghl/.env` itself. Never `cat` that file, never paste the secret into a unit file, a command line or a chat. Keep `/opt/ghl/.env` at mode 600.
- **The scheduler never changes `GHL_APP_ENABLED`.** While it is `0`, every tick is a safe no-op (`result=ok-disabled`). `GHL_APP_ENABLED=1` makes ticks call the paid AI APIs, up to the spend caps, so only Dvir's decision turns it on.
- The tick goes to `http://127.0.0.1:<PORT>/cron/tick` (`PORT` from `/opt/ghl/.env`, default 8080). Any non-loopback URL is refused unless `GHL_TICK_ALLOW_REMOTE=1`.

## Install

1. Copy the folder (from a checkout of `main`):
   ```
   sudo mkdir -p /opt/ghl/scheduler
   sudo cp ghl-app/deploy/scheduler/tick.py ghl-app/deploy/scheduler/ghl-tick.service ghl-app/deploy/scheduler/ghl-tick.timer ghl-app/deploy/scheduler/ghl-tick.logrotate /opt/ghl/scheduler/
   sudo cp -r libs/py/ghl_common /opt/ghl/scheduler/
   ```
   Check: `ls /opt/ghl/scheduler` lists the four files and `ghl_common`.

2. Pick the account that can read `/opt/ghl/.env` (the owner of the file; not root unless only root can read it) and put it in the service:
   ```
   stat -c '%U %a' /opt/ghl/.env
   sudo sed -i 's/^User=CHANGE_ME_USER$/User=THE_ACCOUNT/' /opt/ghl/scheduler/ghl-tick.service
   ```
   Replace `THE_ACCOUNT` with the name from `stat`. Check: `grep '^User=' /opt/ghl/scheduler/ghl-tick.service` shows that name, and `stat` shows mode `600`.

3. Check that the account can read the env file, without printing it:
   ```
   sudo -u THE_ACCOUNT test -r /opt/ghl/.env && echo readable
   sudo -u THE_ACCOUNT grep -c '^GHL_CRON_SECRET' /opt/ghl/.env
   ```
   Check: `readable`, then `1` (the count only, never the value).

4. Install the units and start the timer:
   ```
   sudo cp /opt/ghl/scheduler/ghl-tick.service /opt/ghl/scheduler/ghl-tick.timer /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now ghl-tick.timer
   ```
   Check: `systemctl is-enabled ghl-tick.timer` says `enabled`.

5. Run one tick by hand and read the result:
   ```
   sudo systemctl start ghl-tick.service
   journalctl -u ghl-tick.service -n 20 --no-pager
   ```
   Expected while `GHL_APP_ENABLED=0`:
   ```
   2026-12-05T08:00:01Z ghl-tick result=ok-disabled status=200 ms=12 summary="enabled=false"
   ```
   Expected after Dvir has it switched on (counts, then one `location:key:status:cost` per started run):
   ```
   2026-12-07T00:05:02Z ghl-tick result=ok status=200 ms=48210 summary="enabled=true started=1 skipped_trial=0 skipped_free=0 L1:2026-W50:done:0.03"
   ```

6. See when it runs next: `systemctl list-timers ghl-tick.timer`. Check: `NEXT` is at most 5 minutes away.

## Results

| `result=` | Exit | Meaning and what to do |
|---|---|---|
| `ok-disabled` | 0 | Success. The app is off (`GHL_APP_ENABLED=0`), nothing ran. |
| `ok` | 0 | Success. Due runs started (or none were due). |
| `skipped` | 0 | The previous tick is still running; this one did nothing. |
| `fail-auth` | 1 | 401. The secret in `/opt/ghl/.env` is not the one the running app has. After changing the file, restart the app so it reads it. |
| `fail-http` | 1 | Another HTTP status (for example 500). Look at the app's own log. |
| `fail-body` | 1 | 200 but not the tick summary. Is something else listening on that port? |
| `fail-conn` | 1 | Could not connect. Is the app running, and on the `PORT` in `/opt/ghl/.env`? |
| `fail-timeout` | 1 | No answer within `GHL_TICK_TIMEOUT` seconds (default 900). The app may still finish the tick; the next tick is safe. |
| `fail-config` | 1 | No `GHL_CRON_SECRET` found, or a bad or non-loopback `GHL_TICK_URL`. |

After **3 failures in a row** (`GHL_TICK_ALERT_AFTER`) every further failure also logs `ALERT: N consecutive tick failures, last ok <time>` at error level and exits 2, so `systemctl --failed` shows the unit. One success resets the count (`ok-disabled` counts as success). The count lives in `/var/lib/ghl-tick/state.json`.

## Optional alert hook

Nothing is sent by default. To run your own command when the count first reaches the threshold, and once when it recovers:
```
sudo systemctl edit ghl-tick.service
```
and add:
```
[Service]
Environment=GHL_TICK_ALERT_CMD=/opt/ghl/scheduler/alert.sh
```
The command runs without a shell, with a 10 s limit, and gets a one-line message as its last argument (never the secret). Test it: `sudo systemctl start ghl-tick.service` with the app stopped, three times.

Optional log file: add `Environment=GHL_TICK_LOG_FILE=/var/log/ghl-tick.log` and `ReadWritePaths=/var/log/ghl-tick.log` the same way, create it with `sudo install -m 640 -o THE_ACCOUNT /dev/null /var/log/ghl-tick.log`, and install the rotation: `sudo cp /opt/ghl/scheduler/ghl-tick.logrotate /etc/logrotate.d/ghl-tick`.

## Stop or remove

Stop: `sudo systemctl disable --now ghl-tick.timer`. Check: `systemctl list-timers ghl-tick.timer` lists nothing.

Remove:
```
sudo systemctl disable --now ghl-tick.timer
sudo rm /etc/systemd/system/ghl-tick.service /etc/systemd/system/ghl-tick.timer /etc/logrotate.d/ghl-tick
sudo rm -rf /etc/systemd/system/ghl-tick.service.d /opt/ghl/scheduler /var/lib/ghl-tick
sudo systemctl daemon-reload
```

## Crontab alternative (a host without systemd timers)

In the crontab of `THE_ACCOUNT` (`crontab -e`), after creating `/var/log/ghl-tick.log` as above:
```
*/5 * * * * flock -n /run/lock/ghl-tick.lock /usr/bin/python3 /opt/ghl/scheduler/tick.py >> /var/log/ghl-tick.log 2>&1
```
Without the systemd folders, the script keeps its lock and state in `/tmp`.
