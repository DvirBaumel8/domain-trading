# CR: Update `ops/live-manifest.json` for Live Oracle VM Deploys (`2b95162a` AVC & `8c9f623b` GHL App 1)

- **Date:** 2026-12-22
- **Status:** open
- **Priority:** P2
- **After:** none
- **Evidence:** `/workspace/company/avc/deploy-2b95162a-2026-12-22.md` (relayed by Gavriel `ask-tpyyym`)
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Update `ops/live-manifest.json` on `main` to match the two Dvir-approved Oracle VM production deploys verified live on 22 Dec 2026 so the daily `live-drift.yml` check stays green.

## 2. Scope & Constraints

- Update the `host:avc` (`check.answertrackerai.com`) entry in `ops/live-manifest.json` to commit `2b95162a72d74a304830303dc6fb3bafafe71dfe`, recording `AVC_TOOLS_CRAWLER_CHECK=1` ON (sitemap 25 URLs including `/tools/ai-crawler-check` and `/agency.html`, zero noindex pages) and rollback image `0ef5e02d`.
- Update the `host:ghl-app` (`answertrackerai.com`) entry in `ops/live-manifest.json` to commit `8c9f623bd01bf0d78b8627f72499fbd86ba717bb`, recording `GHL_APP_ENABLED=1` and rollback image `0ef5e02d`.
- Update the manifest `updated` timestamp.
- **Constraints:** Manifest-only change on `main`; do not touch application code, `/opt/avc`, `mode.env`, or any Apify actor folders; `$0` AI spend on tests.

## 3. Acceptance Tests

- `ops/live-manifest.json` parses cleanly and validates against `scripts/live-drift-check.ts` / existing manifest tests at `$0`.
- `host:avc` records `2b95162a72d74a304830303dc6fb3bafafe71dfe` (`AVC_TOOLS_CRAWLER_CHECK=1`, rollback `0ef5e02d`) and `host:ghl-app` records `8c9f623bd01bf0d78b8627f72499fbd86ba717bb` (`GHL_APP_ENABLED=1`, rollback `0ef5e02d`).

## 4. Feedback Loop

- Daily `.github/workflows/live-drift.yml` compares live `/health` commits against `ops/live-manifest.json` and alerts only on genuine drift.

## 5. Go-Live Gate

- Both Oracle VM deploys were already approved by Dvir and verified live (`deploy-2b95162a-2026-12-22.md`). Manifest sync only; no live host action.

## 6. Owner Approvals Needed

- None — bookkeeping sync for already-approved, already-live deploys.
