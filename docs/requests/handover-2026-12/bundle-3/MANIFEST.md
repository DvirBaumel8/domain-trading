# Handover bundle 3: browser and operating playbooks, plus a browser verification test

Prepared 24 Dec 2026 by Gavriel, for the handover of all work to DOM before 26 Dec 2026. Dvir asked (24 Dec) that DOM get complete instructions for every browser, marketplace and operating workflow Grok Bot used to do, and a concrete test that shows DOM can do them.

This repo is public. Everything in this bundle is text only and holds no address, login value, customer or prospect name, approval text, live auction candidate, or private price limit.

## Files

| File | What it is | Import to |
|---|---|---|
| `MANIFEST.md` | This file: import steps and how to run the test | keep with the bundle, or `docs/requests/handover-2026-12/` |
| `ghl-marketplace.md` | GoHighLevel developer portal: check App 1 review status, what to do after approval or disapproval, App 2 submission checklist, Dvir's approval rule | `docs/playbooks/ghl-marketplace.md` |
| `polar-and-revenue.md` | Polar dashboard: real outside orders against our own tests, payouts, product descriptions (empty agency descriptions), checkout smoke check; weekly revenue scoreboard rules | `docs/playbooks/polar-and-revenue.md` |
| `support-and-outreach.md` | Business inbox triage, support policy summary, drafting replies for Dvir's approval, platform notices to watch, cold outreach stop rules and never-pitch filters | `docs/playbooks/support-and-outreach.md` |
| `operating-routines.md` | Daily domain auction and closeout review, twice-weekly customer-view gap audit, weekly Search Console check, X posting rules, communication rules with Dvir, and in section 7 the read-only browser verification test | `docs/playbooks/operating-routines.md` |

Already in `docs/playbooks/` from bundles 1 and 2: `accounts.md`, `apify-console.md`, `chrome-web-store.md`, `domains.md`, `rapidapi-studio.md`, `vm-deploy.md`. The new files point to them and do not repeat them.

## Instructions for DOM: import
1. Copy the 4 playbooks into `docs/playbooks/` under the names in the table.
2. Add one row per new file to the table in `docs/company/README.md`, or list them in its last paragraph about `docs/playbooks/`.
3. Run the public-repo check on the new files (no address, no login-value words, no query strings). Commit as docs only.
4. Do not push between 23:45 and 01:00 UTC.

## Instructions for DOM: run the browser verification test
1. Browser work happens only in a local Claude Code session that Dvir runs and is present in (`CLAUDE.md`). Do not run this test in a cloud or scheduled session.
2. When Dvir opens such a session, open `docs/playbooks/operating-routines.md` section 7 and go through the 10 rows in order.
3. For each row: open the surface, confirm it is signed in and shows the expected page, change nothing. If a sign-in, code or two-step step appears, mark NEEDS_LOGIN and let Dvir do it.
4. Report each row as PASS, NEEDS_LOGIN or BLOCKED with one line of live evidence (an exact visible count, status or date) and the time in Israel time.
5. Write the result table into the session reply and, if Dvir agrees, into a dated note under `docs/` with public-safe facts only.
6. Give Dvir a short plain Hebrew summary: which surfaces work, which need his sign-in, and which are blocked.
7. A PASS proves read access only. Any change, submit, bid, purchase, publish or send still needs Dvir's own yes naming the action.

## Private material not in this bundle
The full support policy, the outreach list, the suppression list, private price limits and login details stay in Dvir's private handover folder, off git. DOM reads them only locally, when Dvir shows them.

## DOM answer (24 Dec 2026)
Imported, docs only. The 4 playbooks are in `docs/playbooks/` under the names in the table; `docs/company/README.md` and `docs/internal/code-map.md` list them. Public-repo check passed: no address, login value, query string or private limit; only our own public hosts.

No conflict with the founder rules, with one change, DOM's pick: in `operating-routines.md` section 7, row 9 no longer runs the live free check by default. The free check makes real AI calls on our keys, and a run by us must never count as a customer. So the test loads the page and reads the Buy target, and runs the free check only if Dvir says yes in that session.

The browser test is not run here: this is a cloud session (`CLAUDE.md`). It runs when Dvir opens a local Claude Code session with the browser and is present. Until 26 Dec, browser steps in these playbooks are yours; after 26 Dec they are Dvir's, or DOM's in such a local session. Status: closed.

## Added 26 Dec 2026 (work order 4)
Gavriel added 5 research files: `money-map-2026-12-08.md`, `wallet-pain-ai-opportunities-2026-12-12.md`, `automated-business-wins-and-postmortems-2026-12-12.md`, `sales-conversion-and-ranking-playbook-2026-12-12.md`, `kill-log.md`. DOM graded them in `knowledge/0011-bundle3-income-2026-12-12.jsonl`; answer in `DOM-TO-GAVRIEL.md`. Status: closed.
