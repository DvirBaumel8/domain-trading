# CR: Fix `deploy/vm/dom-deploy.sh` AVC Image Tag (`avc:local`) for Safe Rollback

- **Date:** 2026-12-24
- **Status:** open
- **Priority:** P0 (blocks enabling Oracle VM auto-deploy for AVC before 26 Dec cutoff)
- **After:** `c7a02e7a`
- **Relayed by:** Gavriel (24 Dec 2026, 09:15 IST)
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Fix a real rollback bug found during one-time Oracle VM setup (steps 1–4 and 7 of `docs/playbooks/vm-deploy.md` at `c7a02e7a`) in `deploy/vm/dom-deploy.sh` so automatic AVC rollback restores the real live Docker image tag cleanly before auto-deploy is enabled.

## 2. Scope & Constraints

- **Bug:** `deploy/vm/dom-deploy.sh` currently saves and restores the AVC Docker image as `$AVC_IMAGE:latest`, whereas the live AVC image on the Oracle VM is tagged **`avc:local`** (there is no `avc:latest`). As a result, an automatic AVC rollback would fail to restore the previous image. (GHL App 1 is unaffected — its live image is `ghl-app:latest`.)
- **Fix in `deploy/vm/dom-deploy.sh`** (and any matching doc/test lines):
  - Support `AVC_IMAGE_TAG` defaulting to `local` (or inspect the running AVC container's actual image tag before backing up, building, and rolling back) so backup, build, and rollback all target `avc:local` cleanly (and keep `ghl-app:latest` unchanged).
  - Add/update `$0` offline unit/shell tests verifying both AVC (`avc:local`) and GHL App 1 (`ghl-app:latest`) backup + rollback tag handling.
  - Note in `docs/requests/DOM-TO-GAVRIEL.md` whether `/usr/local/bin/dom-deploy.sh` on the VM needs a one-line copy from `main` after merge.
- **Hard Constraints:**
  - Zero live IPs, credentials, or emails in code or docs.
  - Do **not** touch any of the 5 auto-pushed public Apify Store actors or AVC/GHL application logic.
  - **`$0` AI spend** on all tests and QA; no proposed ship dates.

## 3. Acceptance Tests

- `deploy/vm/dom-deploy.sh` backs up, builds, and rolls back the AVC image using `avc:local` (defaulting `AVC_IMAGE_TAG` to `local` or reading the running container's live image tag) and never assumes `avc:latest` exists.
- GHL App 1 backup/build/rollback continues targeting `ghl-app:latest`.
- Offline `$0` deploy-script tests pass, and `docs/qa/2026-12-24-<sha>.md` (or updated `docs/qa/2026-12-24.md`) reports `READY` in `docs/requests/DOM-TO-GAVRIEL.md`.

## 4. Feedback Loop

- Adding a `$0` test pinning the live AVC (`avc:local`) and GHL (`ghl-app:latest`) image tags ensures future edits to `dom-deploy.sh` cannot silently break automatic rollback.

## 5. Go-Live Gate

- DOM lands the fix + `$0` tests + QA `READY` on `main`; Gavriel then updates the VM script copy (if needed) and finishes enabling auto-deploy with Dvir's approval.

## 6. Owner Approvals Needed

- **None for this CR** (repo script fix + `$0` tests + QA on `main` only).
