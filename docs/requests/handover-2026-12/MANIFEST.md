# Bundle 1 manifest: Grok Bot to DOM handover (staged 23 Dec 2026)

Target in the repo (public): `docs/requests/handover-2026-12/bundle-1/`. **Not pushed yet.** Staged locally for review first.
Text-only Markdown. All files were sanitized: no addresses, phone numbers, private per-name prices, outreach details, customer or prospect names, approval texts or credential values.

| File | Source path | What it is | Why it is kept |
|---|---|---|---|
| `MANIFEST.md` | this file | One line per file | Required by DOM's handover plan |
| `company-brief-he.md` | `/workspace/company/brief/company-brief-he-latest.md` (22 Dec 22:05 IST) | Short Hebrew company brief, current state on 22 Dec | DOM's `docs/company/` company brief |
| `decisions.md` | `/workspace/company/knowledge/decisions.md` + brief + Dvir's answers 22–23 Dec | Dated one-liners of Dvir's strategic decisions | DOM's `docs/company/decisions.md` |
| `lessons.md` | `/workspace/company/incidents-log.csv`, `/workspace/company/lessons/dom-architect.md`, `/workspace/company/domain-data/a16/sochen-lessons-a16.md` | 25 operational lessons with the incident behind each | DOM's `docs/company/lessons.md` |
| `playbooks/vm-deploy.md` | repo `docs/DEPLOYMENT.md`, `deploy/domain-api/README.md`, `ai-visibility-check/deploy/GO-LIVE.md`, `ghl-app/deploy/oracle/MIGRATE-PG-TO-SQLITE.md`, `ops/live-manifest.json` | How deploys to the Oracle VM work, gates, checks, rollback | DOM's `docs/playbooks/vm-deploy.md` |
| `playbooks/apify-console.md` | repo `ops/live-manifest.json`, `apify-actors/tools/sync-store-meta.py`, brief 21–22 Dec | Apify Store state, who changes what, checks after a change | DOM's `docs/playbooks/apify-console.md` |
| `playbooks/rapidapi-studio.md` | `docs/requests/DOM-TO-GAVRIEL.md` (16 and 22 Dec), brief 22 Dec | RapidAPI Studio steps, including the 22 Dec warning that Studio has no documentation-only import and can overwrite the live Base URL | DOM's `docs/playbooks/rapidapi-studio.md` |
| `playbooks/chrome-web-store.md` | repo `chrome-ext/STORE-NOTES.md`, `ops/live-manifest.json`, brief 21 Dec | Chrome extension state, verification block, publish steps | DOM's `docs/playbooks/chrome-web-store.md` |
| `playbooks/domains-notes.md` | public RDAP/DNS 23 Dec, repo `data/state.json` and `docs/internal/pricing.md`, brief, Dvir's inbox (read-only) | 6 owned names with registrar, expiry, public buy-now price; podtutor.com public facts; outside-Afternic check | Input for DOM's `docs/playbooks/domains.md` |
| `access-inventory.md` | `/workspace/company/handover-to-dom-2026-12-22/inventory.md` section 5 | One row per account: login owner, 2FA device, bot API access, alert inbox status; names only | DOM's `docs/playbooks/accounts.md` |

Not in this bundle (private, stays with Dvir): outreach tracker, suppression list, domain ledger with private prices, full unredacted brief, incidents log. Those are in the private handover folder, off git.
