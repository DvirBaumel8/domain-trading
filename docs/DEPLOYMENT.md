# Deployment (Oracle VM, $0)

The service runs as one container on the Oracle VM behind its Caddy, at `https://domain-trading-api.92.4.213.108.sslip.io` (`deploy/domain-api/`; apply, update and rollback steps in its README). Gavriel runs the VM steps. A push to `main` does not deploy: after `ci` passes, the VM is rebuilt with the new SHA. A code change needs QA, Risk CLEAR and Dvir's deploy yes naming the SHA; a commit that only adds a `data/state.json` row (already approved by Dvir) needs only the rebuild. There is no database, disk or migration. The one scheduled job runs in GitHub Actions (`prefilter`) and needs the repository secret `GOOGLE_WEB_RISK_API_KEY`.

Render no longer serves the API: the service was deleted (Gavriel's read-only check, 19 Dec 2026) and its host answers 404 `no-server`. `render.yaml` was removed from the repo the same day.

## Environment (`/opt/domain-api/domain-api.env` on the VM, mode 600, never in git)
| Key | Value |
|---|---|
| `PORKBUN_API_KEY`, `PORKBUN_SECRET_API_KEY` | Both or neither (with one only, the server does not start) |
| The source keys | `docs/contract/endpoints.md`; each is optional |
| `RENDER_GIT_COMMIT` | Not in the env file: set at build time to the built SHA (`/health` shows it) |

## Access
`data/access.json` maps a name to the sha256 of its token. To add a reader, commit its hash; to remove one, delete the line. The token itself is a long random value kept only by its owner, so the file gives nothing away.

## Record a change (a purchase, renewal, cost or sale)
1. Dvir approves in chat (purchase, renewal, sale).
2. DOM edits `data/state.json`: adds a ledger row with the next `id` (a purchase with its `source`), and the domain if it is new. A mistake is corrected with an `adjustment` row; rows are never edited or removed.
3. `npm run check-state && npm test`, then commit and push. CI repeats the checks; then the VM is rebuilt with the new SHA (`deploy/domain-api/README.md`, steps 2 and 4).

The repo is public, so the file has no private data: no floor price, walk-away, approval text, address or key; the schema refuses any unlisted field. `approval.ref` says where the approval is recorded.

## Rollback
Start the previous SHA's image on the VM (`deploy/domain-api/README.md`), or revert the commit, push and rebuild. For the old database version: tag `v6.7.0`. The Neon project is idle and kept, and the last dump is `~/domain-trading-backups-keep/` on the Mac; neither is used or deleted.
