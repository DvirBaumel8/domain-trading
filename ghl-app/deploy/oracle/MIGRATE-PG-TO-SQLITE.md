# GHL App 1: move `/opt/ghl` from Postgres (`0b36de36`) to `main` on SQLite, zero data loss (for Gavriel)

CR: `docs/requests/CR-ghl-app1-postgres-safe-deploy-2026-12-18.md`. Run this only after **QA READY**, **Risk & Review CLEAR** and **Dvir's deploy yes naming the SHA**. Below, `SHA` is that full 40-character SHA from `READY TO DEPLOY` in `docs/requests/DOM-TO-GAVRIEL.md`.

Rules for the whole run:
- **Never print `/opt/ghl/.env`**, a token, a key or the export file. The tool prints counts and hashes only.
- **Never touch** `ghl-db-1` (except the read-only export), its volume, `ghl-caddy-1`, the Caddyfile, `/opt/avc` or `/opt/avc/mode.env`. Never run `docker compose down`, `--remove-orphans`, `docker volume rm` or `/opt/ghl/up.sh` in this run.
- **Stop rule:** any check below that does not show what it says, stop there, leave what runs as it is, and write the output (no secrets) into the CR. If the app is already switched, do the Rollback section.
- The only downtime is step 5 (app stopped while the data is copied), about a minute.

What changes: `main` builds from the repo root (it needs `libs/py`), reads `DATABASE_URL=sqlite:////data/ghl-app.db` on the volume `ghl_ghl-data`, and refuses a Postgres URL. The data is copied once from Postgres with `ghl-app/tools/pg_export.sql` (read-only) and `ghl-app/tools/pg_to_sqlite.py` (run inside the new image). Postgres keeps running untouched as the fallback.

## 0. Before you start (read-only)

```
W=/opt/ghl/backups/migrate-$(date -u +%Y%m%dT%H%M%SZ); sudo install -d -m 700 -o 10001 $W; echo $W
docker ps --format '{{.Names}} {{.Image}} {{.Status}}' | grep -E '^ghl-'
ls /opt/ghl/backups/pre-4a4934cb-20261218T194104Z/
docker image ls ghl-app:rollback-0b36de36 --format '{{.Repository}}:{{.Tag}}'
docker volume ls --format '{{.Name}}' | grep -E '^ghl_'
```
Check: `ghl-app-1`, `ghl-db-1`, `ghl-caddy-1` are `Up`; the backup folder lists `ghl.dump .env compose.oracle.yml up.sh STATE.txt`; the rollback image exists; note whether `ghl_ghl-data` already exists (if it does, step 5 refuses a non-empty database: stop and tell DOM, do not add `--replace` on your own). Keep `$W` for every later step (it is mode 700, owned by the app user 10001 so the tool in the container can read the export).

## 1. Install the new deploy script and check out `SHA` (the running app is not touched)

```
git -C /opt/ghl/repo fetch --quiet origin main
git -C /opt/ghl/repo show SHA:ghl-app/deploy/oracle/up-sqlite.sh | sudo tee /opt/ghl/up-sqlite.sh >/dev/null
sudo chmod 755 /opt/ghl/up-sqlite.sh
sudo /opt/ghl/up-sqlite.sh SHA config
```
`up-sqlite.sh` runs `git sparse-checkout add libs/py` (keeps `ghl-app`), checks out `SHA` detached (no `git pull`), and checks `ghl_common`, `opslog`, `aicore` are there. `config` prints only checked facts, never a value.

Check: every line starts with `ok` and the last line is `config: ok`. Expected: `DATABASE_URL: sqlite:////data/ghl-app.db`, `GHL_TOKEN_KEY set: True`, `GHL_CRON_SECRET set: True`, `volumes: ['ghl-data:/data']`, `build: /opt/ghl/repo ghl-app/Dockerfile`, `ports: ['127.0.0.1:8080->8080']`, `depends_on: []`.

If a line says `FAIL`, `/opt/ghl/compose.oracle.yml` overrides it. Fix only that line in the overlay (keep the old file: it is in the 21:41 backup):
- `DATABASE_URL: NOT SQLITE`: delete the `DATABASE_URL` line under `app: environment:` in the overlay (and from `/opt/ghl/.env` if it is there: `sudo grep -c '^DATABASE_URL' /opt/ghl/.env` counts it without printing it; remove it with `sudo sed -i '/^DATABASE_URL=/d' /opt/ghl/.env`). `main` sets the SQLite URL itself.
- `depends_on: ['db']`: delete the `depends_on:` block of `app` in the overlay.
- `build:` not the repo root: delete the `build:` block of `app` in the overlay.
- `volumes` without `ghl-data:/data`: delete the `volumes:` block of `app` in the overlay.
- `ports` not `127.0.0.1:8080->8080`: the overlay must keep `ports: !override` with `- "127.0.0.1:8080:8080"` (Caddy proxies to it).
- `GHL_TOKEN_KEY set: False` or `GHL_CRON_SECRET set: False`: stop. The env file is not reaching the app; tell DOM.
Run `config` again until it shows `config: ok`. If the fix is not one of these, stop and send DOM the output.

## 2. Build the image (the running app is not touched)

```
sudo /opt/ghl/up-sqlite.sh SHA build
docker image ls ghl-app --format '{{.Repository}}:{{.Tag}} {{.CreatedSince}}'
```
Check: the last line says `built <SHA>`; `ghl-app:latest` was created seconds ago. The old app keeps running on its own image (and `ghl-app:rollback-0b36de36` stays tagged).

## 3. Rehearsal on the 21:41 backup (throwaway containers, live untouched)

```
B=/opt/ghl/backups/pre-4a4934cb-20261218T194104Z
head -c 5 $B/ghl.dump; echo        # PGDMP = custom format
docker run -d --name ghl-rehearsal-pg --network none -e POSTGRES_USER=ghl -e POSTGRES_DB=ghl -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16-alpine
sleep 8
docker exec ghl-rehearsal-pg pg_isready -U ghl
```
Restore (custom format, `PGDMP`): `docker exec -i ghl-rehearsal-pg pg_restore -U ghl -d ghl --no-owner < $B/ghl.dump`. Plain SQL instead: `docker exec -i ghl-rehearsal-pg psql -X -q -U ghl -d ghl < $B/ghl.dump`. Check: no `ERROR` lines.

```
sudo sh -c "docker exec -i ghl-rehearsal-pg psql -X -q -At -v ON_ERROR_STOP=1 -U ghl -d ghl < /opt/ghl/repo/ghl-app/tools/pg_export.sql > $W/rehearsal.jsonl"
sudo chown 10001 $W/rehearsal.jsonl; sudo chmod 600 $W/rehearsal.jsonl
docker volume create ghl-rehearsal-data
docker compose -p ghl -f /opt/ghl/repo/ghl-app/docker-compose.yml -f /opt/ghl/compose.oracle.yml run --rm --no-deps -T \
  -v ghl-rehearsal-data:/data -v $W:/in:ro app \
  python3 tools/pg_to_sqlite.py --source /in/rehearsal.jsonl --target /data/ghl-app.db --expect-active-pro 1 | tee $W/rehearsal-verify.txt
```
Check: the last line is `{"result": "ok", ...}`, exit 0, every line has `"ok": true`; `rows` shows `installs` and `company_tokens` at least 1; `tokens` shows `mismatched: 0`; `schema_versions` is `[1, 2, 3, 4, 5, 6]`; the `source` line shows `versions: [1, 2, 3]`. A `"result": "refused"` or `"fail"` is a stop: send DOM `rehearsal-verify.txt`.

Clean up the rehearsal: `docker rm -f ghl-rehearsal-pg && docker volume rm ghl-rehearsal-data` (only these two names).

## 4. Fresh backup right before the switch

```
docker exec ghl-db-1 pg_dump -U ghl -Fc ghl | sudo tee $W/ghl-pre-switch.dump >/dev/null
sudo chmod 600 $W/ghl-pre-switch.dump; ls -l $W/ghl-pre-switch.dump; head -c 5 $W/ghl-pre-switch.dump; echo
```
Check: the file is larger than 1 KB and starts with `PGDMP`.

## 5. Switch (the only downtime)

```
docker stop ghl-app-1                                  # no writes from here; db and caddy keep running
sudo sh -c "docker exec -i ghl-db-1 psql -X -q -At -v ON_ERROR_STOP=1 -U ghl -d ghl < /opt/ghl/repo/ghl-app/tools/pg_export.sql > $W/export.jsonl"
sudo chown 10001 $W/export.jsonl; sudo chmod 600 $W/export.jsonl
docker compose -p ghl -f /opt/ghl/repo/ghl-app/docker-compose.yml -f /opt/ghl/compose.oracle.yml run --rm --no-deps -T \
  -v $W:/in:ro app \
  python3 tools/pg_to_sqlite.py --source /in/export.jsonl --target /data/ghl-app.db --expect-active-pro 1 | tee $W/verify.txt
```
Never start the new app before this copy: its first start creates an empty database, and the tool then refuses (`target exists`).

Check: the same as the rehearsal (`result: ok`, all `ok: true`), and the `rows` counts are the rehearsal's or more. **If not ok: `docker start ghl-app-1` (the old app comes back on Postgres, nothing lost), stop, send DOM `verify.txt`.**

Start `main`:
```
sudo /opt/ghl/up-sqlite.sh SHA start
docker ps --format '{{.Names}} {{.Image}} {{.Status}}' | grep -E '^ghl-'
```
Check: `ghl-app-1` runs image `ghl-app` and is `Up`; `ghl-db-1` and `ghl-caddy-1` were not recreated (their `Up` time did not reset).

## 6. Live checks

```
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/health
curl -s http://127.0.0.1:8080/oauth/success | head -c 60; echo
for p in privacy terms support; do curl -s -o /dev/null -w "$p %{http_code}\n" https://answertrackerai.com/$p; done
docker logs ghl-app-1 --since 10m 2>&1 | grep -c '"level": "error"'
```
Check: `200`; `/oauth/success` starts with `<!doctype html>` (the next-steps page, not the old JSON line); `privacy 200`, `terms 200`, `support 200`; 0 error lines. Then `GET /api/ops/version` with the cron bearer the way you call it for the other apps (the secret read from `/opt/ghl/.env` inside your command, never echoed): `sha` must be `SHA`.

The install and the company token, in the running app, counts only:
```
docker exec ghl-app-1 python3 -c "import store; s=store.get_store(); c=s.conn; print('active_pro', c.execute(\"SELECT COUNT(*) FROM installs WHERE status='active' AND plan='pro'\").fetchone()[0], 'company_tokens', c.execute('SELECT COUNT(*) FROM company_tokens').fetchone()[0])"
```
Check: `active_pro 1 company_tokens 1` (the numbers from `verify.txt`).

## 7. Scheduler (one timer, no second cron line)

Keep the installed `/opt/ghl/scheduler/tick.py` as it is: it is the `0b36de36` stdlib script and calls the same `POST /cron/tick` (DOM ran it against `main`: `result=ok-disabled`). Do not copy the new `tick.py` now; if you ever do, copy `libs/py/ghl_common` beside it in the same step (`deploy/scheduler/INSTALL.md` step 1), or every tick fails with `ModuleNotFoundError`.
```
sudo systemctl start ghl-tick.service
journalctl -u ghl-tick.service -n 5 --no-pager
systemctl list-timers ghl-tick.timer --no-pager
sudo crontab -l 2>/dev/null | grep -c tick.py; crontab -l 2>/dev/null | grep -c tick.py
```
Check: the last line says `result=ok-disabled` (or `result=ok`); one `ghl-tick.timer` listed; both counts `0`.

## 8. Record

Write into the CR (counts and hashes only): `$W/rehearsal-verify.txt` and `$W/verify.txt`, the `/api/ops/version` SHA, the step 6 and 7 results. Keep `$W` (mode 700) with the backups. Over the next 24 hours: tick results and any 5xx. Leave `ghl-db-1` and its volume running; retiring them is a separate yes.

## Rollback (instant; Postgres still holds everything up to step 5)

1. Are there writes since the switch? Counts only:
   ```
   docker exec ghl-app-1 python3 -c "import store; c=store.get_store().conn; print({t: c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ('installs','company_tokens','prompts','runs','answers','spend','run_claims')})"
   ```
   Compare with the `source` line of `$W/verify.txt`. Same counts: nothing is lost by rolling back. Higher `runs`/`answers`/`spend` only: roll back and list the extra counts in the CR (runs are made again by the next tick). A higher `installs` or `company_tokens` count (someone installed after the switch): do not roll back on your own; keep `main` running and tell DOM, who writes the copy-back step.
2. Roll back:
   ```
   docker stop ghl-app-1 && docker rm ghl-app-1
   git -C /opt/ghl/repo checkout --quiet --detach 0b36de36
   docker tag ghl-app:rollback-0b36de36 ghl-app:latest
   ```
   then run the `docker compose` line of `/opt/ghl/backups/pre-4a4934cb-20261218T194104Z/up.sh` with `up -d --build` replaced by `up -d --no-build --no-deps app`, and the overlay `-f` pointing at the backed-up `compose.oracle.yml` in that folder.
3. Check: `curl -s http://127.0.0.1:8080/health` gives `200`; `curl -s http://127.0.0.1:8080/oauth/success` is the old JSON line; one tick `result=ok-disabled`. The `ghl_ghl-data` volume stays (do not remove it); write what happened into the CR.
