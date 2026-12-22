# Playbook: deploys to the Oracle VM

Sources: repo `docs/DEPLOYMENT.md`, `deploy/domain-api/README.md`, `ai-visibility-check/deploy/GO-LIVE.md`, `ghl-app/deploy/oracle/MIGRATE-PG-TO-SQLITE.md`, `ops/host-version-check.sh`, `ops/live-manifest.json` (updated 22 Dec 2026 20:55 IST). Written 23 Dec 2026 for the handover.

## What runs on the VM
| App | Folder on VM | Public address | Live commit (manifest, 22 Dec) | Rollback |
|---|---|---|---|---|
| Domain API | `/opt/domain-api` | domain-trading-api.92.4.213.108.sslip.io | 7.12.0 `d41941fe` | previous image |
| AI Visibility Check (AVC) | `/opt/avc` | check.answertrackerai.com | `2b95162a` | `0ef5e02d` |
| GHL App 1 | `/opt/ghl` | answertrackerai.com | `8c9f623b` | `0ef5e02d` |
| GHL App 2 | `/opt/audit` | audit.answertrackerai.com | unknown (inferred `bf7c516f`) | previous image |

All sit behind one Caddy container (`ghl-caddy-1`). Render no longer serves anything (404).

## How deploys worked until 22 Dec
- A push to `main` did **not** deploy. After CI passed, an operator connected to the VM over SSH from the Grok Bot machine and rebuilt the app at the signed-off commit.
- The SSH private part for that access exists only on the Grok Bot machine. It must reach Dvir before 26 Dec (see the private handover checklist; it is never put in git).
- **Dvir's decision, 23 Dec:** every push to the main branch deploys that code to the server. DOM builds this (for example a manual or automatic `deploy-vm.yml` with a deploy-only SSH entry that Dvir adds himself). Until it exists, a deploy is a manual SSH step.

## Gate before any deploy
1. QA report `docs/qa/<date>.md` says READY for that commit.
2. Risk & Review verdict CLEAR where the change touches customers or money (until 26 Dec, when the Risk bot ends).
3. Until `deploy-vm.yml` exists: Dvir's yes naming the product and the commit (after 26 Dec his own line). Once it exists (Dvir, 23 Dec), a green test run on `main` is the gate and the workflow deploys by itself; a failed post-deploy check rolls back and goes red.
4. New feature switches stay OFF on deploy unless Dvir said yes for that switch.

## Steps (same shape for every app)
1. Note the current live commit and keep its image as rollback.
2. Put the signed-off commit on the VM (`git archive <SHA>` into the app's `repo` folder).
3. Build the image with the commit baked in (`RENDER_GIT_COMMIT` for the domain API, `GIT_SHA` for AVC and GHL), otherwise the health output shows no commit.
4. Start the new container with the app's compose file. Never run `docker compose down`, `--remove-orphans` or `docker volume rm`; never touch other apps' folders or Caddy blocks.
5. Settings files on the VM (`/opt/avc/mode.env`, `/opt/ghl/.env`, `/opt/domain-api/domain-api.env`, mode 600) stay on the VM. Never print, log or commit them.
6. Loopback check on the VM, then the public check.

## Verify after deploy
- `sudo bash ops/host-version-check.sh` on the VM prints app, version and commit for AVC, GHL App 1 and GHL App 2 (loopback only).
- Public: domain API `/health/ping` shows version and commit; `check.answertrackerai.com/health` and `answertrackerai.com` answer 200.
- Update `ops/live-manifest.json` in the same change, and confirm `live-drift.yml` is green.

## Rollback
Start the previous image again (old images stay until pruned), then repeat the checks. For GHL App 1 storage moves, follow the Rollback section of `MIGRATE-PG-TO-SQLITE.md`.

## Never
- Never a paid smoke run (real engine call, real order, real Polar payment) without Dvir's yes for that run.
- Never set test or preview modes on the production AVC service.
