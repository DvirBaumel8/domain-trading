# Deployment (Render free, $0)

The service is `domain-trading-api` on Render's free plan, described by `render.yaml`. A push to `main` deploys after every check on the commit passes, so no workflow may wait for the deploy (it would block it); a push that only changes `docs/` does not deploy. There is no database, disk or migration. The one scheduled job runs in GitHub Actions (`prefilter`) and needs the repository secret `GOOGLE_WEB_RISK_API_KEY`; its check shows on the newest commit of `main`, so do not start it by hand while a deploy waits for checks.

## Environment (Render dashboard, or the Render API)
| Key | Value |
|---|---|
| `NODE_VERSION` | `26` (in `render.yaml`) |
| `PORKBUN_API_KEY`, `PORKBUN_SECRET_API_KEY` | Both or neither (with one only, the server does not start) |
| The source keys | `docs/contract/endpoints.md`; each is optional |

Remove the old `DATABASE_URL`, `DATABASE_SSL`, `API_TOKENS`, `JOB_TRIGGER_TOKEN`, `GITHUB_BACKUP_*`, `GODADDY_PAT`, `APP_ENV`, `PUBLIC_BASE_URL` and other keys: nothing reads them.

## Access
`data/access.json` maps a name to the sha256 of its token. To add a reader, commit its hash; to remove one, delete the line. The token itself is a long random value kept only by its owner, so the file gives nothing away.

## Sleep
Free services sleep after about 15 minutes. Wake it with `GET /health/ping` and wait up to 180 seconds before acting. Do not keep it warm: the 750 free hours a month are shared by the whole workspace.

## Record a change (a purchase, renewal, cost or sale)
1. Dvir approves in chat (purchase, renewal, sale).
2. DOM edits `data/state.json`: adds a ledger row with the next `id` (a purchase with its `source`), and the domain if it is new. A mistake is corrected with an `adjustment` row; rows are never edited or removed.
3. `npm run check-state && npm test`, then commit and push. CI repeats the checks, then Render deploys.

The repo is public, so the file has no private data: no floor price, walk-away, approval text, address or key; the schema refuses any unlisted field. `approval.ref` says where the approval is recorded.

## Oracle VM (built, not live)
`deploy/domain-api/` runs the same app as one container behind the VM's Caddy at `https://domain-trading-api.92.4.213.108.sslip.io`, $0, no sleep. Same keys as above in `/opt/domain-api/domain-api.env` (mode 600, never in git); `RENDER_GIT_COMMIT` is set at build time to the built SHA. It goes live only after Risk CLEAR and Dvir's deploy yes; steps and rollback in `deploy/domain-api/README.md`. On the VM a state commit needs a rebuild with the new SHA (Render deploys by itself). Render stays up until the VM passes its live check and Dvir says yes to deleting it.

## Rollback
Revert the commit and push. For the old database version: tag `v6.7.0`. The Neon project is idle and kept, and the last dump is `~/domain-trading-backups-keep/` on the Mac; neither is used or deleted.
