# Bundle 2 manifest: Grok Bot to DOM handover (staged 23 Dec 2026)

Target in the repo (public): `docs/requests/handover-2026-12/`, one commit. **Not pushed.** Staged locally for review first.
Scope from DOM's handover plan (24 Dec): incidents, marketplace and listing notes, research worth keeping. Bundle 1 (brief, decisions, lessons, playbooks, access inventory) was imported by DOM in `bcca78b5` into `docs/company/` and `docs/playbooks/`; nothing from bundle 1 is repeated here.

Text-only Markdown. Sanitized for a public repo: no addresses, phone numbers, order numbers, purchase amounts, card details, device names, workplace, customer or prospect names, outreach details, per-name private price limits, approval texts or credential values.

| File | Source path | What it is | Where it goes |
|---|---|---|---|
| `MANIFEST.md` | this file | One line per file | required per bundle |
| `incidents-summary.md` | `/workspace/company/incidents-log.csv` (39 rows, 12–22 Dec 2026) | Every incident with date, line, what failed and the preventive check, grouped by theme, plus 5 patterns | `docs/company/incidents.md` |
| `marketplace-listings-status.md` | public Apify Store API (23 Dec 00:46 IST), `apify-usage` branch `usage/2026-12-22.json`, `ops/live-manifest.json`, public RapidAPI listing pages (23 Dec 00:48 IST), GHL portal screenshots 20 and 22 Dec, company brief 21–22 Dec, `chrome-ext/STORE-NOTES.md` | Dated status of the Apify Store actors and private back ends, the 3 RapidAPI listings, GHL Apps 1–3 and the Chrome extension, with verified, reported and unverified marked | `docs/company/` or next to the matching playbook in `docs/playbooks/` |
| `research-and-ideas-index.md` | `/workspace/company/INDEX.md`, `knowledge/kill-log.md`, `staged-crs-2026-12-16/`, `next-cr-drafts/`, `r1-accuracy-audit/`, review verdict 22 Dec, company brief | Index of specced products not yet live, rejected directions with reasons, research worth keeping, and open waits at handover | `docs/company/` |

## Intentionally excluded

- Outreach tracker, suppression and never-pitch lists, agency batches, buyer offers: private, stay with Dvir.
- Domain ledger with private prices; per-name private price limits; the podtutor pricing recommendation.
- The full company brief, support policy and bot memory: private, in the private handover folder off git.
- Screenshots, raw scrapes, HTML dumps, store assets: binaries or raw data, not text.
- Routines list and cutover checklist: already in DOM's handover plan in `docs/requests/DOM-TO-GAVRIEL.md`.
- Code, deploy reports and QA reports: already in the repo.
