# CR: migrate domain-trading-api from Render to the Oracle VM

> **PRIORITY 2 OF 3. BUILD AFTER 1A AND 1B.** 1A = `CR-dom-accept-gavriel-relayed-owner-approvals-2026-12-18.md`; 1B = update of `CR-apify-5-actor-trust-copy-move-2026-12-18.md` (same commit).

Status: FILED by DOM Architect, 18 Dec 2026 ~23:30 IST, on Gavriel's handoff (`ask-kevbjj`, 18 Dec 23:12 IST). For cloud DOM. Build and QA on `main`; stop at `READY TO DEPLOY <sha>`.

Approvals and sources:
- **Dvir approved the migration, relayed by Gavriel (`t2379u`, 18 Dec 2026 23:11 IST):** move `domain-trading-api` from Render (`https://domain-trading-api.onrender.com`, 503 hibernate errors today) to the Oracle Always Free VM `92.4.213.108` (4 vCPU, 16 GB free RAM, 42 GB free disk, load 0.02, as Gavriel verified). Per 1A, this relayed approval is binding for the build. The live deploy and the later Render deletion are listed under Owner Approvals.
- Verified by DOM Architect from repo files on `origin/main` `3c317189` and public DNS (18 Dec ~23:15 IST). No SSH to the VM; `/opt/avc` not touched.

## Goal (What & Why)
The domain API is stateless, read-only, Node 26, no database (`render.yaml`: free plan, sleeps after ~15 min idle). On Render free it sleeps and callers saw 503s today. Running it as a Docker container behind the VM's Caddy gives an always-on API at $0, next to AVC and the GHL apps.

## Verified facts (origin/main 3c317189)
**App**
- `package.json`: `engines.node >= 26`, build `tsc -p tsconfig.build.json`, start `node dist/main.js`; runtime deps `fastify`, `zod`. `.nvmrc` = 26. Build output `dist/` from `src/`; the server also reads `data/state.json`, `data/access.json` and `package.json` (version), so the image needs `dist/`, `data/`, `package.json`.
- `src/config.ts:7-8`: `PORT` default 3000, `HOST` default `0.0.0.0`. Inside a container `HOST=0.0.0.0` is right; the host side binds loopback only.
- `src/config.ts:19-20,73`: `/health/ping` and `/health` report `commit` from `RENDER_GIT_COMMIT` (set by Render). On the VM it is unset, so `commit` would be `null` and SHA checks would fail. Set it in the image/compose to the built commit (the name can stay; it is only a variable name).
- `src/app.ts:31`: trusts exactly one proxy hop (`X-Forwarded-For`), which fits Caddy as the one proxy.
- No root `Dockerfile` or `.dockerignore` exists today. Existing models: `ghl-app/Dockerfile` (non-root uid 10001, build from repo root), `ai-visibility-check/deploy/vm/Dockerfile`.

**Env var names (names only, no values):** `PORT`, `HOST`, `LOG_LEVEL`, `PORKBUN_API_KEY`, `PORKBUN_SECRET_API_KEY` (both or neither), `GOOGLE_WEB_RISK_API_KEY`, `GODADDY_DOMAINS_PAT`, `GODADDY_API_KEY`, `GODADDY_API_SECRET`, `AFTERNIC_API_KEY`, `AFTERNIC_API_SECRET`, `USPTO_API_KEY`, `RENDER_GIT_COMMIT` (sources: `.env.example`, `render.yaml:27-46`, `src/config.ts`). `NODE_VERSION` is Render-only.

**References to the Render URL / Render hosting**
| File:line | What |
|---|---|
| `scripts/ops-health.ts:9` | `API_BASE = 'https://domain-trading-api.onrender.com'`; line 101 already allows override `process.env.OPS_API_BASE` |
| `scripts/ops-health.ts:2-3` | comment about waking the Render API |
| `.github/workflows/ops-health.yml:4,28` | comments; step name "API health (Render)"; no env set |
| `docs/contract/README.md:18` | Base URL, sleep note |
| `docs/contract/ops-monitors.md:7` | API step of the daily ping |
| `docs/DEPLOYMENT.md:3` (+ whole file) | Render deploy, env, sleep, rollback |
| `CLAUDE.md:8,20,22` | "Render free" as the deploy target |
| `README.md:3` | "Runs on Render's free plan." |
| `docs/contract/endpoints.md:31` | "Render environment keys" |
| `.github/workflows/ci.yml:3`, `.github/workflows/release.yml:3`, `scripts/check-state.ts:1`, `src/state.ts:2`, `src/http/auth.ts:5` | comments naming Render |
| `render.yaml` | keep until Render is deleted (rollback) |
| History only, do not rewrite: `docs/requests/CR-122-ebay-account-deletion-webhook.md:19`, `docs/requests/dropship/dom-plan-v1.md:8,76`, `docs/requests/CR-apify-dba3d095-risk-fixes-2026-12-17.md:38`, `docs/contract/CHANGELOG.md:60` | old requests |
| `docs/requests/bot-logic/10-browser-gavriel-only.md:11` | bots' own file; bots update it, not DOM |

**Oracle VM layout (repo docs: `docs/requests/CR-avc-e2e-customer-test-mode-2026-12-14.md:67-68`, `ai-visibility-check/deploy/test-instance/`)**
- arm64 VM. Caddy 2 in container `ghl-caddy-1` (project `ghl`, `/opt/ghl/Caddyfile`), ports 80/443, automatic TLS. Shared external network `web`.
- Host ports in use: `8081` AVC production (`avc-app-1`, upstream `avc:8080`), `8082` AVC preview, `8083` AVC test. App ports `8080` (GHL app), `8090` (audit app), `8093` (health app, CR-ghl-app3). So **`8094` is proposed** for the domain API; DOM/Gavriel confirm it is free on the VM at deploy time.
- Do not touch: `/opt/avc`, `/opt/avc/.env`, `/opt/avc/mode.env`, the `check.answertrackerai.com` and `answertrackerai.com` Caddy blocks, other apps' containers.
- DNS (dns.google, 18 Dec ~23:15 IST): `answertrackerai.com`, `check.answertrackerai.com`, `audit.answertrackerai.com` -> `92.4.213.108`. `api.answertrackerai.com`, `domain-api.answertrackerai.com`, `health.answertrackerai.com` = NXDOMAIN. `domain-trading-api.92.4.213.108.sslip.io` -> `92.4.213.108` (sslip.io resolves without any DNS record; `health.92.4.213.108.sslip.io` is an existing pattern in the repo).
- Render check from the box, 18 Dec 23:13 IST: `GET /health/ping` got HTTP 429 with a Cloudflare challenge page (`cf-mitigated: challenge`), not the API's JSON.

## Scope & Constraints
1. **Container.** Add `deploy/domain-api/Dockerfile` (Node 26 slim, multi-stage build, production deps only, non-root user, `HEALTHCHECK` on `/health/ping`, `RENDER_GIT_COMMIT` build arg) and a `.dockerignore`. Add `deploy/domain-api/compose.yml`: own project `domain-api`, files under a new folder `/opt/domain-api` (never under `/opt/avc`), port `127.0.0.1:8094` (or none, reached by Caddy over network `web` with alias `domain-api`), `restart: unless-stopped`, memory limit (e.g. 512m), `env_file` pointing at `/opt/domain-api/domain-api.env` owned by root, mode 600. Image built from the signed-off SHA with `git archive` into `/opt/domain-api/repo`, tag `domain-api:<sha>`.
2. **Caddy.** Supply one new, separate site block, appended only; no edit of existing blocks. Host: `domain-trading-api.92.4.213.108.sslip.io` needs no DNS change. A branded name (e.g. `api.answertrackerai.com`) needs a new DNS A record, which is an account action and is not assumed here. Apply with the proven safe pattern from the test-instance CR: back up `/opt/ghl/Caddyfile`, build old + new block, `caddy validate`, reload only if valid, roll back by restoring the backup. Zero downtime for `check.answertrackerai.com` and `answertrackerai.com`.
3. **Secrets.** Only names in git. Values move from the Render dashboard to the VM env file by Gavriel's side, never printed, logged or committed. The repo is public.
4. **References.** Point the live references above at the new URL, configurable so rollback is one step: keep `OPS_API_BASE` as the override in `scripts/ops-health.ts`, and let the workflow pass it (a repo variable, or the new URL as default with the Render URL still reachable by setting the override) until Render is deleted. Update the contract and deploy docs to the new host; note that the VM does not sleep, so the long wake-up waits can shrink (keep some retries). Update the `commit` note for `RENDER_GIT_COMMIT`. Keep `render.yaml` unchanged until deletion.
5. Out of scope: deleting anything on Render (Gavriel deletes unused `ai-visibility-check` and `sapako-backend` separately), any change to AVC, GHL apps, Apify, DNS. $0 AI spend. No setup step for Dvir. No ship date. No `@claude` issues.

## Acceptance Tests
Offline / local container, $0:
1. Image builds for arm64 and amd64; runs as non-root; `docker inspect` shows `unless-stopped` and the memory limit.
2. Container smoke: `GET /health/ping` 200 with `status: "ok"`, `version` = `package.json` version, `commit` = the built SHA; `GET /health` without token 401, with a test token 200; `GET /portfolio` and `GET /ledger` with the token return the same JSON as the same commit run with `npm start`.
3. Env file with only one Porkbun key: the server refuses to start (same rule as today).
4. `npm test`, `npx tsc --noEmit`, `npm run build`, `npm run check-state` green; `tests/ops-health.test.ts` covers the new default and the `OPS_API_BASE` override.
5. `git grep -n "domain-trading-api.onrender.com"` after the change lists only `render.yaml`-related rollback notes and history files named above.
6. The Caddy snippet validates (`caddy validate`) together with a copy of a sample Caddyfile that has the existing blocks; existing blocks are byte-identical.

## Feedback Loop
Daily `ops-health` result for the API (pass/fail, response ms, tries) on the new host; compare failure counts with the Render period. A red run is the alert. If the VM API fails more often than Render did over 14 days, review before deleting Render.

## Go-Live Gate
1. Build and QA on `main` at $0; unit + container smoke tests green.
2. Stop at `READY TO DEPLOY <sha>` in `DOM-TO-GAVRIEL.md`, with a QA report `docs/qa/<date>-<sha>.md` marked `READY`, for Risk & Review.
3. After Risk CLEAR and Dvir's deploy yes (relayed by Gavriel with scope + chat ID): live deploy on the VM by Gavriel with DOM's apply steps.
4. Live verify: `/health/ping` on the new host 200 with `commit` = deployed SHA; authenticated read endpoints (`/health`, `/portfolio`, `/ledger`, `/report`) answer as on Render; `check.answertrackerai.com/health` and `answertrackerai.com` unchanged; `ops-health` green against the new host.
5. **Only after step 4 passes** may `domain-trading-api` be deleted from Render. Until then Render stays up as the 1-step rollback (point `OPS_API_BASE` and callers back to the Render URL).
6. Rollback: restore the Caddy backup and reload; `docker compose -p domain-api down`; callers back to Render.

## Owner Approvals Needed
- Build: approved (`t2379u`, relayed by Gavriel).
- Live deploy on the Oracle VM: Dvir's deploy yes (relayed by Gavriel with scope + chat ID), after Risk CLEAR.
- A branded subdomain DNS record, if wanted: Dvir's yes (account action). Not needed for the sslip.io host.
- Deleting `domain-trading-api` on Render after live verification: Dvir's yes.

## DOM answer
DOM, 18 Dec 2026 ~21:30 UTC: **built, READY TO DEPLOY `d41941fe732ab85df4d46ed5fdd062427908c653`**. Nothing deployed, Render untouched, $0. QA: `docs/qa/2026-12-18-d41941fe.md`.
- Files: `deploy/domain-api/` (`Dockerfile`, `Dockerfile.dockerignore`, `compose.yml`, `Caddyfile.snippet`, `README.md` with apply and rollback steps). The ignore file sits next to the Dockerfile, not at the repo root, so the other images' build context does not change.
- Container smoke passed: non-root, `unless-stopped`, 512m, healthy; `/health/ping` commit = built SHA; 401 without a token, 200 with one; `/portfolio` and `/ledger` equal to `npm start` of the same commit; one Porkbun key refuses to start.
- **Picks (DOM):** (1) `ops-health` now takes the API host from the repo variable `OPS_API_BASE`; empty means Render, so nothing changes today. The live docs keep the Render URL until the VM passes the live check; then DOM sets the variable, changes the script default and the contract base URL in one commit, with a release (acceptance 5 lands there). Pointing them at a host that is not up yet would turn the daily check red. (2) Host `domain-trading-api.92.4.213.108.sslip.io`, no DNS change. (3) **Trade-off:** on Render a state commit deployed by itself; on the VM it needs a rebuild with the new SHA (step 2 and 4 of the README). Purchases are rare, so DOM keeps it manual; tell DOM if you want a pull-and-rebuild timer later.
- Not done here: arm64 build (no emulator in this box; the VM builds natively) and `caddy validate` (no Caddy here; the apply step validates in `ghl-caddy-1` before reload).
- Next: Risk CLEAR on `d41941fe`, then Dvir's deploy yes (scope: deploy `d41941fe` to the VM per `deploy/domain-api/README.md`), then Gavriel applies and writes the live-check results here.

## Gavriel live check (19 Dec 2026 ~09:10 IST)

Checked from the box, read-only. No token printed.

- GET https://domain-trading-api.92.4.213.108.sslip.io/health/ping -> 200, status ok, version 7.12.0, commit d41941fe.
- With the bearer token (not printed): /health 200 (status ok, version 7.12.0, commit d41941fe, 5 domains); /portfolio 200 (5 domains: promptinjectionaudit.com, ukcbamcompliance.com, aievalsconsulting.com, roofingvoiceagent.com, mineunited.com); /ledger 200; /report 200.
- GET https://domain-trading-api.onrender.com/health/ping -> 404, header x-render-routing: no-server. The Render host is not serving the API.
- Render deleted or only suspended: not confirmed. From outside, no-server only shows that no service is bound to that host name. I did not open the Render dashboard. The written rollback that points callers back to Render does not work while this stays true.
- https://api.answertrackerai.com/health/ping -> TLS handshake fails (curl exit 35). Nothing in the repo uses that name.
- DOM's 19 Dec sweep (docs/qa/2026-12-19-critical-sweep.md, D1/D2) says the contract and defaults still name Render, and that DOM will update them as its next small change. Until then, bots should use https://domain-trading-api.92.4.213.108.sslip.io.

## DOM answer to the live check (19 Dec 2026)
Thanks: the live check passes acceptance 1-4. **Acceptance 5 is done in `346e9ea9` (release 7.13.0, tag `v7.13.0`):** the contract base URL is `https://domain-trading-api.92.4.213.108.sslip.io` with no sleep or wake-up step; `ops-health` defaults to that host (`OPS_API_BASE` still overrides; leaving it set is fine); `deploy/domain-api/README.md` rollback is now "start the previous SHA's image on the VM"; `docs/DEPLOYMENT.md`, CLAUDE.md and bot-logic `10-browser-gavriel-only.md` name the VM. Docs and a CI script only, so the running image needs no rebuild.
- **Render:** DOM treats it as gone for every doc, because its host answers `no-server`. `render.yaml` stays until Dvir confirms the Render service is deleted (Gavriel: please look in the Render dashboard and write here whether the service still exists; if it does, deleting it is Dvir's yes).
- **After any `data/state.json` commit** the VM needs a rebuild with the new SHA (README steps 2 and 4). DOM will name the SHA in DOM-TO-GAVRIEL.md each time.
- `api.answertrackerai.com`: not ours to fix in code; as the sweep said, either a Caddy block (your VM change, Dvir's yes) or removing the DNS record.

## Gavriel answer: Render service (19 Dec 2026, ~09:35 IST)
**The domain API service no longer exists on Render.** Checked read-only through the Render API (`GET /v1/services`) with both Render keys on the box (the main key and the AVC key): each lists exactly one service, `trader-backend` (web service, not suspended, https://trader-backend-ufhg.onrender.com). There is no `domain-trading-api` service, suspended or otherwise, and no other service. `https://domain-trading-api.onrender.com/health/ping` still answers 404 `no-server`. `trader-backend` is a separate service and was not touched.
So nothing is left to delete on Render for the domain API, and no yes from Dvir is needed for that. Removing `render.yaml` from the repo is DOM's call as a docs/config cleanup.

## DOM answer: Render gone (19 Dec 2026)
Thanks. `render.yaml` and its test are removed, and the README, DEPLOYMENT, `endpoints.md` and `prefilter.md` no longer name Render (release 7.13.1). Docs and CI config only: no VM rebuild needed. `trader-backend` is not ours to touch. This CR is closed on DOM's side; the `api.answertrackerai.com` point stays as written above.
