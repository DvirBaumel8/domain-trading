# GHL app: temporary hosting on the Mac mini

**Status:** setup pack, docs only. Not a CR. Do not write or change application code, do not open a PR, do not touch Render, and do not run anything on the Mac from a bot. Dvir runs the steps himself. Filed 1 Dec 2026 by DOM Architect, from Gavriel after Dvir suggested the Mac mini until an Oracle server is ready.

## 1. Purpose, hostname, undo

Temporary public HTTPS for `ghl-app/` (on `main`) on Dvir's Mac mini, until Oracle exists. The app is one Python process with a SQLite file. A second job POSTs `/cron/tick` so twice-a-month runs and first-install runs actually start.

Replace **HOSTNAME** everywhere with the stable name Dvir chooses, for example `ghl.example.com`. It must be a name he controls, reached with a **named Cloudflare Tunnel**. Never a trycloudflare quick tunnel (`cloudflared tunnel --url …`): that address changes on every restart and is what knocked the domain system's live server out in mid-November.

**Undo (no money, reversible):**

1. `sudo launchctl bootout system /Library/LaunchDaemons/com.dvir.ghl-app.plist` (and the same for `com.dvir.ghl-cron.plist` and `com.dvir.ghl-backup.plist`), then delete those three plists.
2. `sudo cloudflared service uninstall`, then `cloudflared tunnel delete ghl-app`, and remove the HOSTNAME CNAME in the Cloudflare dashboard.
3. Optionally delete the `ghlapp` user and `/Users/ghlapp`.

To move to Oracle later: keep the same HOSTNAME, point the named tunnel (or the DNS record) at the new server. GHL then sees no URL change.

## 2. Layout

Use a dedicated non-admin macOS user `ghlapp`. Jobs run as that user. Admin / `sudo` is only for the one-time setup (user, Homebrew packages, LaunchDaemons, power settings, Cloudflare service).

| Path | What |
|---|---|
| `/Users/ghlapp/domain-trading` | Full `git clone` of `DvirBaumel8/domain-trading` (branch `main`) |
| `/Users/ghlapp/ghl-app` | Symlink to `domain-trading/ghl-app` |
| `/Users/ghlapp/venv` | Python 3.12 venv (README: Python 3.12); kept outside the clone |
| `/Users/ghlapp/ghl-app.env` | Env file, owner `ghlapp`, mode `600` |
| `/Users/ghlapp/data/ghl-app.db` | SQLite file |
| `/Users/ghlapp/data/backups/` | Nightly `.backup` copies, keep 14 |
| `/Users/ghlapp/logs/` | App, cron, and backup logs |
| `/Users/ghlapp/bin/` | Wrapper scripts below |

```bash
sudo sysadminctl -addUser ghlapp -fullName "GHL App" -home /Users/ghlapp -shell /bin/bash   # will ask you to set a password; no need to log in as this user
sudo createhomedir -c -u ghlapp
# do not add ghlapp to admin
sudo mkdir -p /Users/ghlapp/{data/backups,logs,bin}
sudo -u ghlapp git clone https://github.com/DvirBaumel8/domain-trading.git /Users/ghlapp/domain-trading
sudo -u ghlapp ln -s /Users/ghlapp/domain-trading/ghl-app /Users/ghlapp/ghl-app
brew install python@3.12
sudo -u ghlapp "$(brew --prefix)/bin/python3.12" -m venv /Users/ghlapp/venv
sudo -u ghlapp /Users/ghlapp/venv/bin/pip install -r /Users/ghlapp/ghl-app/requirements.txt
sudo chown -R ghlapp:staff /Users/ghlapp/data /Users/ghlapp/logs /Users/ghlapp/bin /Users/ghlapp/venv
sudo chmod 700 /Users/ghlapp/data /Users/ghlapp/logs
```

(`ghl-app.env` is created in the next section; `chown` it after it exists.)

## 3. Env template

Copy to `/Users/ghlapp/ghl-app.env`, then fill in. **Dvir pastes secrets himself and never sends them to a bot.** Mode `600`, owner `ghlapp`.

`GHL_TOKEN_KEY` is any non-empty secret string. The app derives a Fernet key from it with HKDF-SHA256 (`store.py`); it is not itself a Fernet key. `GHL_CRON_SECRET` is also any secret string (compared with `hmac.compare_digest` to header `X-Cron-Secret`). Generate both with:

```bash
openssl rand -hex 32
```

`GHL_WEBHOOK_PUBLIC_KEY` is the PEM from the GHL portal. The app accepts a single line with `\n` (`oauth.py` does `pem.replace("\\n", "\n")`). Keep it on one line as shown.

`DATABASE_URL` must use **four** slashes for an absolute path: `sqlite:////Users/ghlapp/data/ghl-app.db`. Three slashes would be treated as a relative path (`store.py` strips only `sqlite:///`). If this is left empty, the default is `sqlite:///ghl-app.db` (relative to the process cwd).

`GHL_APP_ENABLED` must be `1` or ticks no-op (default in code is `0`). Caps below are the code defaults; change only if Dvir says so. `POSTGRES_PASSWORD` from `.env.example` is Docker-only; omit it here.

```bash
# /Users/ghlapp/ghl-app.env  — chmod 600, owner ghlapp
# Dvir pastes the values himself. Never commit this file. Never send it to a bot.

GHL_CLIENT_ID=
GHL_CLIENT_SECRET=
GHL_SHARED_SECRET=
GHL_WEBHOOK_PUBLIC_KEY="-----BEGIN PUBLIC KEY-----\nPASTE_KEY_HERE\n-----END PUBLIC KEY-----\n"
DATABASE_URL=sqlite:////Users/ghlapp/data/ghl-app.db
GHL_TOKEN_KEY=
GHL_CRON_SECRET=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
PERPLEXITY_API_KEY=
GHL_MONTHLY_CAP_USD=20
GHL_PER_LOCATION_CAP_USD=2
GHL_TRIAL_MAX_LOCATIONS=3
PORT=8080
GHL_APP_ENABLED=1
```

## 4. Wrapper: bind to localhost

Start command from README / `app.py`: `python3 app.py`. Default bind is `0.0.0.0`, port from `PORT` (default 8080). There is a CLI flag `--host` (and `--port`); there is **no env var** for the bind address. The wrapper therefore passes `--host 127.0.0.1` so only the tunnel (and local curl) can reach the app.

Save each block as the path named just above it. The first line of each file must be `#!/bin/bash`.

`/Users/ghlapp/bin/run-ghl-app.sh`:

```bash
#!/bin/bash
set -euo pipefail
ENV_FILE=/Users/ghlapp/ghl-app.env
set -a
# quoted values only; do not use export $(cat ...) — a PEM would break
source "$ENV_FILE"
set +a
cd /Users/ghlapp/ghl-app
exec /Users/ghlapp/venv/bin/python3 app.py --host 127.0.0.1 --port "${PORT:-8080}"
```

`/Users/ghlapp/bin/run-ghl-cron.sh` — reads `GHL_CRON_SECRET` from the env file (do not put the secret in the plist; do not quote that value in the env file):

```bash
#!/bin/bash
set -euo pipefail
ENV_FILE=/Users/ghlapp/ghl-app.env
secret=$(awk -F= '$1=="GHL_CRON_SECRET"{print substr($0,index($0,"=")+1); exit}' "$ENV_FILE")
[ -n "$secret" ] || { echo "GHL_CRON_SECRET missing" >&2; exit 1; }
exec curl -fsS -X POST -H "X-Cron-Secret: ${secret}" http://127.0.0.1:8080/cron/tick
```

`/Users/ghlapp/bin/run-ghl-backup.sh`:

```bash
#!/bin/bash
set -euo pipefail
DB=/Users/ghlapp/data/ghl-app.db
DEST=/Users/ghlapp/data/backups
KEEP=14
mkdir -p "$DEST"
[ -f "$DB" ] || exit 0
DAY=$(date +%F)
sqlite3 "$DB" ".backup '$DEST/ghl-app-$DAY.db'"
# keep the 14 newest dated files
ls -1t "$DEST"/ghl-app-*.db | tail -n +$((KEEP + 1)) | xargs -n 1 rm -f
```

```bash
sudo chmod 755 /Users/ghlapp/bin/run-ghl-app.sh /Users/ghlapp/bin/run-ghl-cron.sh /Users/ghlapp/bin/run-ghl-backup.sh
sudo chown ghlapp:staff /Users/ghlapp/bin/run-ghl-app.sh /Users/ghlapp/bin/run-ghl-cron.sh /Users/ghlapp/bin/run-ghl-backup.sh
```

## 5. launchd: LaunchDaemons, so they survive reboot without login

Use **LaunchDaemons** under `/Library/LaunchDaemons/` with `UserName` `ghlapp`, not LaunchAgents. Daemons start at boot, even if nobody logs in. Agents start only after a login (or auto-login), so a power cut would leave the app down until Dvir signs in.

Plists must be owned by `root:wheel`, mode `644`. No secrets in the plists.

`runs.py` does due work only: an `"install"` run after a new install, then scheduled slots on UTC day 1 and 15 (`period_key`). Repeating a tick the same day starts nothing new. There is no in-process scheduler (the README line about that is stale). Tick every **5 minutes** (`StartInterval` 300) so a new install is picked up quickly. The handler is `POST /cron/tick` with header `X-Cron-Secret`.

Nightly backup: `StartCalendarInterval` at 03:00 local (Asia/Jerusalem on this Mac).

```xml
<!-- /Library/LaunchDaemons/com.dvir.ghl-app.plist -->
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.dvir.ghl-app</string>
  <key>UserName</key>
  <string>ghlapp</string>
  <key>GroupName</key>
  <string>staff</string>
  <key>WorkingDirectory</key>
  <string>/Users/ghlapp/ghl-app</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/ghlapp/bin/run-ghl-app.sh</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>StandardOutPath</key>
  <string>/Users/ghlapp/logs/ghl-app.out.log</string>
  <key>StandardErrorPath</key>
  <string>/Users/ghlapp/logs/ghl-app.err.log</string>
</dict>
</plist>
```

```xml
<!-- /Library/LaunchDaemons/com.dvir.ghl-cron.plist -->
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.dvir.ghl-cron</string>
  <key>UserName</key>
  <string>ghlapp</string>
  <key>GroupName</key>
  <string>staff</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/ghlapp/bin/run-ghl-cron.sh</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>StartInterval</key>
  <integer>300</integer>
  <key>StandardOutPath</key>
  <string>/Users/ghlapp/logs/ghl-cron.out.log</string>
  <key>StandardErrorPath</key>
  <string>/Users/ghlapp/logs/ghl-cron.err.log</string>
</dict>
</plist>
```

```xml
<!-- /Library/LaunchDaemons/com.dvir.ghl-backup.plist -->
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.dvir.ghl-backup</string>
  <key>UserName</key>
  <string>ghlapp</string>
  <key>GroupName</key>
  <string>staff</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/ghlapp/bin/run-ghl-backup.sh</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Hour</key>
    <integer>3</integer>
    <key>Minute</key>
    <integer>0</integer>
  </dict>
  <key>StandardOutPath</key>
  <string>/Users/ghlapp/logs/ghl-backup.out.log</string>
  <key>StandardErrorPath</key>
  <string>/Users/ghlapp/logs/ghl-backup.err.log</string>
</dict>
</plist>
```

```bash
sudo chown root:wheel /Library/LaunchDaemons/com.dvir.ghl-app.plist \
  /Library/LaunchDaemons/com.dvir.ghl-cron.plist \
  /Library/LaunchDaemons/com.dvir.ghl-backup.plist
sudo chmod 644 /Library/LaunchDaemons/com.dvir.ghl-app.plist \
  /Library/LaunchDaemons/com.dvir.ghl-cron.plist \
  /Library/LaunchDaemons/com.dvir.ghl-backup.plist
# load app first, then cron (cron will retry every 5 minutes if the app is not up yet)
sudo launchctl bootstrap system /Library/LaunchDaemons/com.dvir.ghl-app.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/com.dvir.ghl-cron.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/com.dvir.ghl-backup.plist
```

## 6. Named Cloudflare Tunnel

Never `cloudflared tunnel --url`. Dvir must sign in to Cloudflare in the browser on the Mac (`tunnel login`). Install the tunnel as a system service so it starts at boot.

```bash
brew install cloudflared
cloudflared tunnel login
cloudflared tunnel create ghl-app
cloudflared tunnel route dns ghl-app HOSTNAME
# copy the credentials file named in the create output (UUID.json) to /etc/cloudflared/
sudo mkdir -p /etc/cloudflared
sudo cp ~/.cloudflared/TUNNEL_ID.json /etc/cloudflared/
sudo chmod 600 /etc/cloudflared/TUNNEL_ID.json
```

`/etc/cloudflared/config.yml`:

```yaml
tunnel: ghl-app
credentials-file: /etc/cloudflared/TUNNEL_ID.json
ingress:
  - hostname: HOSTNAME
    service: http://127.0.0.1:8080
  - service: http_status:404
```

```bash
sudo cloudflared service install
# if install asks for a config path: sudo cloudflared --config /etc/cloudflared/config.yml service install
```

## 6b. Alternative to section 6 (no domain): Tailscale Funnel

For testing only, when no domain is owned yet.

```
brew install --formula tailscale
sudo brew services start tailscale
sudo tailscale up --hostname=ghl-app
sudo tailscale funnel --bg 8080
sudo tailscale funnel status
```

- Funnel works on macOS only with the open source `tailscaled` variant (the formula above), not the App Store or Standalone app.
- HOSTNAME is then the `*.ts.net` name shown by `funnel status`.
- Limits and terms: Funnel is beta, bandwidth limits are not published, only ports 443, 8443 and 10000 are allowed, and Tailscale's Personal plan is "non-commercial use" per its pricing FAQ. Use it for testing, not for paying customers.
- Sources: https://tailscale.com/kb/1223/funnel , https://tailscale.com/kb/1065/macos-variants , https://tailscale.com/pricing
- ngrok's free plan was rejected: it shows an interstitial on browser GETs (OAuth redirect, the iframe page and its css/js), and its Traffic Policy may not add the skip header on free accounts. Sources: https://ngrok.com/docs/pricing-limits/free-plan-limits , https://ngrok.com/docs/traffic-policy/actions/add-headers.md
- For later: a public Marketplace listing needs the redirect URL on a "verified domain" (https://marketplace.gohighlevel.com/docs/oauth/AppReviewGuidelines), which a `ts.net` name probably is not.

## 7. Power

So a sleep or a power cut does not drop GHL installs and webhooks:

```bash
sudo pmset -a sleep 0 disksleep 0 autorestart 1 womp 1
sudo pmset -g
```

**Note only (do not treat as a required command):** turn off automatic macOS updates that restart at a bad time (System Settings → General → Software Update). Still install security updates by hand, at a convenient time.

## 8. GHL developer portal

Set these on the Marketplace app (can be done from a phone once HOSTNAME already answers `/health`):

| Field | URL |
|---|---|
| OAuth redirect | `https://HOSTNAME/oauth/callback` |
| Webhook | `https://HOSTNAME/webhooks/ghl` |
| Custom page | `https://HOSTNAME/page` |
| Privacy | `https://HOSTNAME/privacy` |
| Terms | `https://HOSTNAME/terms` |
| Support | `https://HOSTNAME/support` |

Other live routes, for reference: `GET /health`, `GET /oauth/success`, `POST /page/view`, `POST /page/prompts`, `POST /page/run`, `GET /page/static/page.css`, `GET /page/static/page.js`. `GET /store/todo` is a stub (501) and is not a portal URL.

## 9. Verify

```bash
curl -fsS http://127.0.0.1:8080/health
# expect: {"ok": true, "version": "0.1.0"}
curl -fsS https://HOSTNAME/health
# same body
sudo launchctl print system/com.dvir.ghl-app | grep -E 'state =|pid ='
sudo launchctl print system/com.dvir.ghl-cron | grep -E 'state =|pid ='
# cron log should show a JSON tick body (started: [] is normal when nothing is due)
cat /Users/ghlapp/logs/ghl-cron.out.log
# do not wait until 03:00; run one backup now and check the file
sudo -u ghlapp /Users/ghlapp/bin/run-ghl-backup.sh
ls -l /Users/ghlapp/data/backups/ghl-app-$(date +%F).db
```

A first real install from Dvir's GHL test account is still required before any customer install (signed-login / SSO path). That is outside this pack.

## 10. רשימה לדביר (עברית)

הכתובת הקבועה של האפליקציה מסומנת כאן כ-HOSTNAME. בכל פקודה, החלף את המילה HOSTNAME בכתובת שבחרת, למשל `ghl.yourdomain.com`.

- **אפשר מהטלפון:** בחירת הכתובת, ואחר כך הזנת הכתובות באתר המפתחים של GHL (רק אחרי שהבדיקה בכתובת מצליחה).
- **כל השאר במק,** עם המשתמש הרגיל שלך (יש סיסמת מנהל). האפליקציה עצמה תרוץ תחת משתמש נפרד בלי הרשאות מנהל.

**1. (טלפון או מק)** בחר כתובת קבועה תחת דומיין שלך ב-Cloudflare. אל תשתמש בכתובת זמנית שמשתנה אחרי הפעלה מחדש.

**2. (מק)** צור משתמש חדש בלי הרשאות מנהל, בשם `ghlapp`. הפקודה תבקש סיסמה למשתמש החדש; אין צורך להיכנס איתו למק.

```bash
sudo sysadminctl -addUser ghlapp -fullName "GHL App" -home /Users/ghlapp -shell /bin/bash
sudo createhomedir -c -u ghlapp
```

**3. (מק)** צור תיקיות, העתק את הקוד, והתקן פייתון:

```bash
sudo mkdir -p /Users/ghlapp/{data/backups,logs,bin}
sudo -u ghlapp git clone https://github.com/DvirBaumel8/domain-trading.git /Users/ghlapp/domain-trading
sudo -u ghlapp ln -s /Users/ghlapp/domain-trading/ghl-app /Users/ghlapp/ghl-app
brew install python@3.12
sudo -u ghlapp "$(brew --prefix)/bin/python3.12" -m venv /Users/ghlapp/venv
sudo -u ghlapp /Users/ghlapp/venv/bin/pip install -r /Users/ghlapp/ghl-app/requirements.txt
```

**4. (מק) סודות — אתה מדביק בעצמך, לעולם לא שולחים אותם לבוט.** צור את הקובץ `/Users/ghlapp/ghl-app.env` לפי התבנית בפרק 3 באנגלית. את שני הסודות הפנימיים מייצרים כך (כל הרצה נותנת ערך אחד; הרץ פעמיים):

```bash
openssl rand -hex 32
```

הדבק גם את מפתחות GHL ואת מפתחות שירותי הבינה מהחשבונות שלך. אחר כך נעל את הקובץ:

```bash
sudo chown ghlapp:staff /Users/ghlapp/ghl-app.env
sudo chmod 600 /Users/ghlapp/ghl-app.env
sudo chown -R ghlapp:staff /Users/ghlapp/data /Users/ghlapp/logs /Users/ghlapp/bin /Users/ghlapp/venv
```

**5. (מק)** שמור את שלושת הסקריפטים מפרק 4 ב-`/Users/ghlapp/bin/` והפוך אותם לניתנים להרצה:

```bash
sudo chmod 755 /Users/ghlapp/bin/run-ghl-app.sh /Users/ghlapp/bin/run-ghl-cron.sh /Users/ghlapp/bin/run-ghl-backup.sh
sudo chown ghlapp:staff /Users/ghlapp/bin/run-ghl-app.sh /Users/ghlapp/bin/run-ghl-cron.sh /Users/ghlapp/bin/run-ghl-backup.sh
```

**6. (מק)** שמור את שלושת קובצי השירות מפרק 5 ב-`/Library/LaunchDaemons/` (בבעלות root), ואז:

```bash
sudo chown root:wheel /Library/LaunchDaemons/com.dvir.ghl-app.plist /Library/LaunchDaemons/com.dvir.ghl-cron.plist /Library/LaunchDaemons/com.dvir.ghl-backup.plist
sudo chmod 644 /Library/LaunchDaemons/com.dvir.ghl-app.plist /Library/LaunchDaemons/com.dvir.ghl-cron.plist /Library/LaunchDaemons/com.dvir.ghl-backup.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/com.dvir.ghl-app.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/com.dvir.ghl-cron.plist
sudo launchctl bootstrap system /Library/LaunchDaemons/com.dvir.ghl-backup.plist
```

**7. (מק)** דאג שהמק לא ייכנס לשינה, ושידלק לבד אחרי הפסקת חשמל:

```bash
sudo pmset -a sleep 0 disksleep 0 autorestart 1 womp 1
```

הערה: כדאי לכבות עדכון אוטומטי שמפעיל את המק מחדש בשעה לא צפויה. עדכוני אבטחה עדיין מתקינים ידנית, בזמן נוח.

**8. (מק)** התקן את החיבור הקבוע ל-Cloudflare. כאן תצטרך להיכנס לחשבון Cloudflare בחלון דפדפן. אחרי `tunnel create` יופיע מזהה (UUID) — השתמש בו במקום `TUNNEL_ID`, והחלף גם את HOSTNAME:

```bash
brew install cloudflared
cloudflared tunnel login
cloudflared tunnel create ghl-app
cloudflared tunnel route dns ghl-app HOSTNAME
sudo mkdir -p /etc/cloudflared
sudo cp ~/.cloudflared/TUNNEL_ID.json /etc/cloudflared/
sudo chmod 600 /etc/cloudflared/TUNNEL_ID.json
```

צור את `/etc/cloudflared/config.yml` לפי פרק 6, ואז:

```bash
sudo cloudflared service install
```

**9. (מק)** בדוק שהכל חי:

```bash
curl -fsS http://127.0.0.1:8080/health
curl -fsS https://HOSTNAME/health
sudo launchctl print system/com.dvir.ghl-app | grep -E 'state =|pid ='
cat /Users/ghlapp/logs/ghl-cron.out.log
sudo -u ghlapp /Users/ghlapp/bin/run-ghl-backup.sh
ls -l /Users/ghlapp/data/backups/
```

התשובה הצפויה בבדיקת הבריאות: `{"ok": true, "version": "0.1.0"}`.

**10. (טלפון או מק)** באתר המפתחים של GHL, הגדר:

- כתובת החזרה אחרי התחברות: `https://HOSTNAME/oauth/callback`
- כתובת ההודעות: `https://HOSTNAME/webhooks/ghl`
- כתובת העמוד: `https://HOSTNAME/page`
- פרטיות / תנאים / תמיכה: `https://HOSTNAME/privacy` , `https://HOSTNAME/terms` , `https://HOSTNAME/support`

**ביטול, אם צריך:** כבה את שלושת השירותים, מחק את החיבור ב-Cloudflare ואת רשומת ה-DNS. פירוט בפרק 1 באנגלית. כשיהיה שרת Oracle, משאירים את אותה כתובת HOSTNAME ומעבירים אליו את החיבור — ב-GHL לא משנים דבר.

## Items for Claude (not part of this pack; do not build now)

1. **Bind address.** `app.py` defaults `--host` to `0.0.0.0` and has no env for it. The Mac wrapper passes `--host 127.0.0.1`, so hosting is unblocked. A small later change: read e.g. `GHL_BIND_HOST` (default `0.0.0.0`) so Docker stays container-friendly and the Mac can set localhost in the env file.
2. **Legal placeholders.** `legal.py` still has `PUBLISHER_NAME_PLACEHOLDER` and `SUPPORT_EMAIL_PLACEHOLDER` on `/privacy`, `/terms`, and `/support`. Replace before any real customer sees those pages.
3. **README stale line.** README says the scheduler will run inside the app process with no host cron. The live trigger is external `POST /cron/tick`. Docs-only fix, when convenient.

## DOM answer (1 Dec 2026)

Read and checked against `ghl-app/` on `main`. The pack is correct and Dvir can follow it as written: `app.py --host` exists, `POST /cron/tick` with `X-Cron-Secret` is in `runs.py`, and `sqlite:////Users/...` gives the absolute path (`store.py` strips only `sqlite:///`). Nothing is built; the three "Items for Claude" wait until you ask for them.

**Conflicts and what DOM decided:**

1. **"No Mac server" (CLAUDE.md).** That line is about the domain API. Resolution: the Mac mini may host `ghl-app` only. The domain API stays on Render; nothing from `data/`, `src/` or the pre-filter runs on the Mac, and the Mac never holds a domain-system key.
2. **HOSTNAME costs nothing only if Dvir already owns a domain on Cloudflare DNS (free plan).** Buying a new domain for it is a money action that needs Dvir's own line, and never through Cloudflare Registrar (founder rule 5). A name from the trading inventory in `data/state.json` may be used only if Dvir says so, because its DNS would change.
3. **`GHL_APP_ENABLED=1` lets ticks call the paid AI APIs**, up to the caps in the env file (20 USD a month, 2 USD a location). Paid use needs Dvir first, so he sets that line himself, knowing this. Until the first test install, `0` is the safe value.
4. **Legal placeholders (item 2).** The support email must not be Dvir's personal address and must not go into git (the repo is public). Resolution for when you ask: the publisher name and support email come from env vars (`GHL_PUBLISHER_NAME`, `GHL_SUPPORT_EMAIL`) set only in the Mac env file. No customer install before that.

**Two small additions for Dvir:**

- If `PORT` is ever not 8080, change it in three places: the env file, `run-ghl-cron.sh` and `/etc/cloudflared/config.yml`.
- To update the app later: `sudo -u ghlapp git -C /Users/ghlapp/domain-trading pull --ff-only`, then `sudo -u ghlapp /Users/ghlapp/venv/bin/pip install -r /Users/ghlapp/ghl-app/requirements.txt`, then `sudo launchctl kickstart -k system/com.dvir.ghl-app`.
