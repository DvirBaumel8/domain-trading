# Domain API on the Oracle VM (built, not live)

CR-migrate-domain-trading-api-render-to-oracle-2026-12-18. The same app as on Render, as one container behind the VM's Caddy, $0. Render stays up as the rollback until the live check passes and Dvir says yes to deleting it.

| File | What |
|---|---|
| `Dockerfile` | Node 26 slim, two stages, production deps only, user `node` (uid 1000), `HEALTHCHECK` on `/health/ping`. Holds `dist/`, `data/`, `shared/`, `package.json`; no key |
| `Dockerfile.dockerignore` | Allow-list for this Dockerfile only (other images keep their own context) |
| `compose.yml` | Project `domain-api`, `restart: unless-stopped`, 512 MB, read-only root, port `127.0.0.1:8094`, network `web` alias `domain-api`, keys from `/opt/domain-api/domain-api.env` |
| `Caddyfile.snippet` | One new site block, `domain-trading-api.92.4.213.108.sslip.io` -> `domain-api:3000` (no DNS record needed) |

**State on the VM.** The image holds `data/state.json` as of the built commit. Render redeployed by itself after each state commit; the VM does not: after a commit that changes `data/`, rebuild and restart with the new SHA (steps 2 and 4).

## Apply (Gavriel, after Risk CLEAR and Dvir's deploy yes)
Never touch `/opt/avc`, its env files, other apps' containers, or the existing Caddy blocks.
1. Check port 8094 is free: `ss -ltn | grep -c ':8094 '` prints 0.
2. Code: `SHA=<signed-off sha>`; `mkdir -p /opt/domain-api && cd /opt/domain-api && rm -rf repo && mkdir repo && git -C <a clone> archive "$SHA" | tar -x -C repo`.
3. Keys: create `/opt/domain-api/domain-api.env` (owner root, mode 600) with the names in `docs/DEPLOYMENT.md` and the values copied from the Render dashboard. Never print, log or commit them. No `RENDER_GIT_COMMIT` line (the image has it).
4. Build and start: `cd /opt/domain-api/repo && docker build -f deploy/domain-api/Dockerfile --build-arg RENDER_GIT_COMMIT=$SHA -t domain-api:$SHA . && DOMAIN_API_SHA=$SHA docker compose -p domain-api -f deploy/domain-api/compose.yml up -d`.
5. Loopback check: `curl -s 127.0.0.1:8094/health/ping` shows `"status":"ok"` and `"commit":"<SHA>"`.
6. Caddy: `cp /opt/ghl/Caddyfile /opt/ghl/Caddyfile.bak-domain-api`; append `Caddyfile.snippet` to a copy; `docker exec ghl-caddy-1 caddy validate --config <copy> --adapter caddyfile`; only if valid, put the copy in place and `docker exec ghl-caddy-1 caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile`.
7. Live check: `https://domain-trading-api.92.4.213.108.sslip.io/health/ping` 200 with `commit` = SHA; with a reader token `/health`, `/portfolio`, `/ledger`, `/report` answer as on Render; `check.answertrackerai.com/health` and `answertrackerai.com` unchanged. Write the results in `docs/requests/`; DOM then points `ops-health` and the docs at the new host.

## Rollback
Restore `/opt/ghl/Caddyfile.bak-domain-api` and reload Caddy; `docker compose -p domain-api -f deploy/domain-api/compose.yml down`; callers and the repo variable `OPS_API_BASE` go back to `https://domain-trading-api.onrender.com`.
