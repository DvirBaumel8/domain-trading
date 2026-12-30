# Playbook: deploys to the Oracle VM

Sources: repo `docs/DEPLOYMENT.md`, `deploy/domain-api/README.md`, `ai-visibility-check/deploy/GO-LIVE.md`, `ghl-app/deploy/oracle/MIGRATE-PG-TO-SQLITE.md`, `ops/host-version-check.sh`, `ops/live-manifest.json` (updated 22 Dec 2026 20:55 IST). Written 23 Dec 2026 for the handover.

## What runs on the VM
| App | Folder on VM | Public address | Live commit (manifest, 22 Dec) | Rollback |
|---|---|---|---|---|
| Domain API | `/opt/domain-api` | domain-trading-api.92.4.213.108.sslip.io | 7.12.0 `d41941fe` | previous image |
| AI Visibility Check (AVC) | `/opt/avc` | check.answertrackerai.com | `2b95162a` | `0ef5e02d` |
| GHL App 1 | `/opt/ghl` | answertrackerai.com | `8c9f623b` | `0ef5e02d` |
| GHL App 2 | `/opt/audit` | audit.answertrackerai.com | unknown (inferred `bf7c516f`) | previous image |
| Trader API (own repo `DvirBaumel8/trader`) | `/opt/trader` | trader.92.4.213.108.sslip.io | since 24 Dec 2026; deployed by hand with its own `deploy/oracle/deploy.sh` | previous image, automatic |

**Size (Dvir wants the free plan):** 2 OCPUs and 12 GB, Oracle's whole free A1 allowance ([docs](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm)); boot disk 50 GB. DOM resized it from 4 and 24 on 25 Dec 2026 through the Oracle API (key in `~/.oci/` on Dvir's Mac); the VM restarted once and every app came back by itself. The account is Pay As You Go, so anything above the allowance is charged: never enlarge it or add a second VM. `mem-floor.service` holds `FLOOR_GIB=2.8` (was 5.5) so Oracle does not see the VM as idle.

All sit behind one Caddy container (`ghl-caddy-1`). Render no longer serves anything (404).

## Made by hand on the VM (Gavriel, 25 Dec 2026)
Copies in `deploy/vm/host/` since 30 Dec 2026; the VM holds the live ones, so copy again after a change there.
- **systemd:** `mem-floor.service` (`/usr/local/bin/mem-floor.py`, holds `FLOOR_GIB` GiB against Oracle's idle reclaim; nice 19, MemoryMax 6G; not in the repo). `ghl-tick.timer` and `audit-tick.timer` (every 5 minutes, POST `/cron/tick` to GHL App 1 and 2): same as `ghl-app/deploy/scheduler/` and `ghl-audit-app/deploy/scheduler/` (the GHL service file differs only in its user line). No cron jobs.
- **Files made by hand (copies in `deploy/vm/host/`):** `/opt/ghl/compose.oracle.yml` (app on loopback 8080, Caddy `ghl-caddy-1` on 80/443), `/opt/ghl/Caddyfile` (one block per public host), `/etc/iptables/rules.v4` (in: 22, 80, 443, ICMP only). Docker network `web`. Many `.bak-*` copies next to live files.
- **Deploy setup:** user `dom-deploy`, `/usr/local/sbin/dom-deploy`, sudoers line, `/etc/dom-deploy.conf`, clone `/opt/dom-deploy/src` are in place; and since 30 Dec 2026 `authorized_keys` and the 3 GitHub secrets too: automatic deploys work (Letters went up by itself the same day).
- **Extra containers:** `avc-test-app-1` (`/opt/avc-test`, test.check.answertrackerai.com, Polar sandbox, $0): keep. `ghl-db-1` (old Postgres of GHL App 1, before SQLite on 19 Dec): keep as the fallback until an off-VM backup of `ghl-app.db` exists and a restore was tried; retiring it is Dvir's yes. `avc-preview-app-1` (`/opt/avc-preview`, the 4 Dec preview): not needed; DOM stops it (files kept) in a session with SSH.
- **Backups: none automatic and none off the VM** (no timer, no boot-volume backup policy, no bucket). Manual copies before deploys sit on the same disk: `/opt/ghl/backups/`, `/opt/audit/backups/`. AVC orders live in the private orders repo on GitHub. No data restore was ever tried. Gap B-1.

## How deploys work (Dvir, 23 Dec 2026: every push to `main` deploys)
- **`deploy-vm.yml`** runs when a product's test workflow ends green on a push to `main`: `ci` deploys the domain API (`api`), `avc-tests` AVC (`avc`), `ghl-app-tests` GHL App 1 (`ghl`), `letters-tests` Letters (`letters`, from its first install: `letters/README.md`). Each test workflow is already path-scoped. GHL App 2 (`/opt/audit`) is not deployed by it.
- The job reads three secrets of the GitHub environment **`oracle-vm`**: `VM_DEPLOY_SSH_KEY` (deploy-only private key), `VM_DEPLOY_HOST` (`user@host`), `VM_DEPLOY_KNOWN_HOSTS` (the VM's host key line, pinned). **Any one missing: the run says "deploy not configured, skipped" and stays green.** Nothing deploys until Dvir adds them.
- It runs `deploy/vm/deploy-client.sh`, which makes one SSH call carrying only `<product> <sha>`. On the VM the key can run one program only, `/usr/local/sbin/dom-deploy` (a copy of `deploy/vm/dom-deploy.sh`). It:
  1. accepts only `api|avc|ghl|letters` and a 40-hex sha that is on `origin/main`;
  2. skips when the product's paths did not change since the live sha, or the sha is already live;
  3. builds that sha (`domain-api:<sha>`; `letters:<sha>`; AVC with `GIT_SHA`; GHL through `/opt/ghl/up-sqlite.sh`) and starts **only** that product's container. AVC and GHL keep the running image (`AVC_IMAGE:AVC_IMAGE_TAG`, today `avc:local`; `GHL_IMAGE:GHL_IMAGE_TAG`, today `ghl-app:latest`) as `<image>:dom-prev` first, and build nothing when that image is missing;
  4. checks the live commit on loopback (`/health/ping` for the API, `/health` for Letters, `ops/host-version-check.sh` for AVC and GHL);
  5. on a failed build, start or check, starts the previous image again and exits 1, so the run is red and GitHub emails Dvir.
- It never writes or prints an env file, `mode.env` or a Caddy file, never deletes an image or volume, never runs `down` or `--remove-orphans`. **A switch never changes by a deploy**: turning one on still needs Dvir's yes (`deploy/GO-LIVE.md`). Build output stays on the VM in `/var/log/dom-deploy.log`; the run log shows product, step and SHAs only.
- Note: the first deploy of each product after setup brings it to the newest green `main`, which can be newer than the commit in the table above.

## One-time setup (24-25 Dec 2026, Gavriel on the VM while he has SSH, then Dvir in GitHub)
Gavriel, on the VM (as the sudo user). Ask Dvir's yes for this setup first. Print no env file and no key.
1. User and program: `sudo useradd --system --create-home --shell /bin/bash dom-deploy`; `sudo install -o root -g root -m 755 <repo>/deploy/vm/dom-deploy.sh /usr/local/sbin/dom-deploy`.
2. Sudo, one line only: `echo 'dom-deploy ALL=(root) NOPASSWD: /usr/local/sbin/dom-deploy' | sudo tee /etc/sudoers.d/dom-deploy && sudo chmod 440 /etc/sudoers.d/dom-deploy && sudo visudo -cf /etc/sudoers.d/dom-deploy`.
3. Source clone (public repo, root-owned): `sudo mkdir -p /opt/dom-deploy && sudo git clone https://github.com/DvirBaumel8/domain-trading.git /opt/dom-deploy/src`.
4. Settings: `sudo install -m 600 <repo>/deploy/vm/dom-deploy.conf.example /etc/dom-deploy.conf`, then set `AVC_SERVICE`, `AVC_IMAGE`, `AVC_IMAGE_TAG`, `AVC_CONTAINER`, `GHL_IMAGE` and `GHL_IMAGE_TAG` to what runs today (image name and tag apart: AVC runs as `avc:local`, GHL App 1 as `ghl-app:latest`) (`docker ps --format '{{.Names}} {{.Image}}'`; `docker compose -f /opt/avc/compose.yml config --services`). Check that `/opt/avc/repo` and `/opt/ghl/repo` are git checkouts (`git -C <dir> rev-parse HEAD`) and that `/opt/ghl/up-sqlite.sh` is installed.
5. Dvir makes the key on **his own machine**: `ssh-keygen -t ed25519 -N '' -C dom-deploy -f dom-deploy`. He sends Gavriel only the public half (`dom-deploy.pub`).
6. Gavriel adds one line to `/home/dom-deploy/.ssh/authorized_keys` (dir 700, file 600, owner `dom-deploy`):
   `command="/usr/local/sbin/dom-deploy",no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding,no-user-rc ssh-ed25519 AAAA... dom-deploy`
7. Gavriel gives Dvir the host key line: `ssh-keyscan -t ed25519 <public host name or IP>` (public data, safe to paste).
8. Dvir, in GitHub: Settings → Environments → `oracle-vm` (created by the first run) → add the secrets `VM_DEPLOY_SSH_KEY` (the whole private file `dom-deploy`), `VM_DEPLOY_HOST` (`dom-deploy@<host>`), `VM_DEPLOY_KNOWN_HOSTS` (the line from step 7). Then he deletes the private file from his machine or keeps it only in his password manager. Optional: under the environment, "Deployment branches" = `main` only.
9. Dry run: Actions → `deploy-vm` → Run workflow, product `letters`, sha = the full live Letters commit (not `api` until its next deploy: its image tag is a short sha, so dom-deploy would rebuild it and has no way back that one time). Expect "already live ... nothing to do", green. That proves the key, host key, sudo and settings without changing anything.

### Steps 5 to 9 by DOM on Dvir's Mac (27 Dec 2026, replaces the hand work above)
Why there: only that machine has the VM's SSH entry, and a cloud session's GitHub access cannot read or write environment secrets. Dvir asks for it in a local Claude Code session, is present, and does any GitHub login himself. DOM never prints or reads the private file.
1. `gh auth status`. Not logged in: Dvir runs `gh auth login` himself. Find the VM's SSH entry in `~/.ssh/config`; use the public address already in `~/.ssh/known_hosts` as `$HOST`.
2. `d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; ssh-keygen -q -t ed25519 -N '' -C dom-deploy -f "$d/k"` (all steps in one script, so the trap covers them).
3. Over SSH, look first: `sudo ls -la /home/dom-deploy/.ssh`. If `authorized_keys` is there, stop and ask. Else add the step 6 line with `$d/k.pub` (dir 700, file 600, owner `dom-deploy`).
4. Host key line: take it from the Mac's own `known_hosts` (`ssh-keygen -F "$HOST"`, the `ed25519` line, as `$HOST ssh-ed25519 ...`), which was trusted before; not a fresh scan alone.
5. `gh secret set <NAME> --env oracle-vm --repo DvirBaumel8/domain-trading` three times, each value from stdin (`< "$d/k"` for the key), never as an argument.
6. The dry run of step 9 with product `api` and the live sha. Green "nothing to do" = done. Then push nothing by hand: AVC goes up with the next green `avc-tests` on `main`, or run the workflow with `avc`.

## Gate before any deploy
1. The product's test workflow is green on `main` (the automatic gate, Dvir 23 Dec). The weekly QA report checks what shipped.
2. Risk & Review verdict CLEAR where the change touches customers or money (until 26 Dec, when the Risk bot ends).
3. New feature switches stay OFF on deploy unless Dvir said yes for that switch.

## Verify after deploy
- `deploy-vm.yml` does the loopback check itself. By hand: `sudo bash ops/host-version-check.sh` on the VM prints app, version and commit for AVC, GHL App 1 and GHL App 2 (loopback only).
- Public: domain API `/health/ping` shows version and commit; `check.answertrackerai.com/health` and `answertrackerai.com` answer 200.
- Update `ops/live-manifest.json` in the same change, and confirm `live-drift.yml` is green.

## Rollback
Automatic on a failed check (above). By hand: Actions → `deploy-vm` → Run workflow with the product and the full previous sha (it must be on `main`); `dom-deploy` rebuilds it if its image is gone. Or on the VM: `sudo dom-deploy <product> <sha>`. For GHL App 1 storage moves, follow the Rollback section of `MIGRATE-PG-TO-SQLITE.md`.

## Never
- Never a paid smoke run (real engine call, real order, real Polar payment) without Dvir's yes for that run.
- Never set test or preview modes on the production AVC service.
