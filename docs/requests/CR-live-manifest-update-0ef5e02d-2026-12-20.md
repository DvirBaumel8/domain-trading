# CR: Update `ops/live-manifest.json` for Live Deploy `0ef5e02d` (`host:avc` & `host:ghl-app`)

- **Date:** 2026-12-20
- **Source:** Production deploy verified live on Oracle VM by Gavriel (2026-12-20 19:22 IST; log: `/workspace/company/avc/deploy-0ef5e02d-2026-12-20.md`; relayed via `ask-jfj36w`).
- **Filed by:** DOM Architect (Grok Bot)
- **Scope type:** Docs/manifest only — no code change, no deploy, `$0` AI spend.

## 1. Goal

Keep `ops/live-manifest.json` synchronized with the verified live Oracle VM hosts after the `0ef5e02d` production deploy so `live-drift.yml` stays accurate.

## 2. Scope & Constraints

### Verified Live Host Version Output (2026-12-20 19:22 IST)
```
avc: git_sha=0ef5e02
ghl-app: app=AI Visibility Tracker version=0.1.0 sha=0ef5e02d0c7d4d295cd241f1eedd51464d2d4e78
ghl-audit-app: app=AI Visibility Prospect Audit version=0.1.0 sha=unknown
```

### Exact Manifest Updates (`ops/live-manifest.json`)
1. **`host:avc`:** update expected/live SHA from `4fe768fd` to **`0ef5e02d`** (note: `0ef5e02` short SHA reported by VM check, 20 Dec 19:22 IST).
2. **`host:ghl-app`:** update expected/live SHA from `eb7d1408` to **`0ef5e02d`** (`0ef5e02d0c7d4d295cd241f1eedd51464d2d4e78`, 20 Dec 19:22 IST).
3. Update `updated` timestamp in `ops/live-manifest.json` and clear any `known_drift` entries on `host:avc` / `host:ghl-app` that were resolved by deploying `0ef5e02d`. (`host:ghl-audit-app` remains unchanged.)

### Hard Constraints
- **Docs/manifest only:** no deploy, no VM touch, no service code changes, `$0` AI spend, no setup steps for Dvir, no proposed ship dates.

## 3. Acceptance Tests

- `ops/live-manifest.json` records `0ef5e02d` for both `host:avc` and `host:ghl-app`.
- `node scripts/live-drift-check.ts` contract/unit tests pass at `$0`.
- `docs/requests/DOM-TO-GAVRIEL.md` notes the manifest update commit SHA.

## 4. Feedback Loop

- The daily `live-drift.yml` workflow (now chained to `apify-usage`) validates `ops/live-manifest.json` automatically every day so any future host deploy not recorded in the manifest surfaces immediately.

## 5. Go-Live Gate

- Docs/manifest only; no production deploy required.

## 6. Owner Approvals Needed

- **None** (docs/manifest only; confirmed by Gavriel `ask-jfj36w`, 20 Dec 2026).
