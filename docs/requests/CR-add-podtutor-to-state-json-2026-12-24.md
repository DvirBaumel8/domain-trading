# CR: Add `podtutor.com` to `data/state.json` and Remove from `ops/domains-watch.json`

- **Date:** 2026-12-24
- **Status:** waiting for Dvir
- **Priority:** P1
- **After:** none
- **Owner Approval:** Dvir explicitly approved this change in chat with Gavriel on **24 Dec 2026 (20:26 IST, message `t2519u`)**. Per Dvir's 18 Dec rule, Gavriel's relay of Dvir's explicit chat approval counts as binding owner authorization.
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Add `podtutor.com` as the 6th owned `.com` domain in `data/state.json` and remove it from `ops/domains-watch.json` in the same commit so the portfolio ledger and `ops-health` domain checks stay single-sourced and accurate.

## 2. Scope & Constraints

- Add `podtutor.com` to `data/state.json` with:
  - **Domain:** `podtutor.com`
  - **Registrar:** GoDaddy (closeout)
  - **Purchase date:** `2026-12-13`
  - **Amount paid:** `79.19 ILS`
  - **Status:** for sale (listed on Afternic on `2026-12-18`)
- Remove `podtutor.com` from `ops/domains-watch.json` in the **same commit**.
- **Constraints:**
  - Do **not** include any private floor, max bid, listing price, email address, or credentials.
  - Do **not** touch any of the 5 auto-pushed public Apify Store actors.
  - **`$0` AI spend** on all tests and QA; no proposed ship dates.

## 3. Acceptance Tests

- `data/state.json` contains all 6 owned `.com` domains including `podtutor.com` with registrar GoDaddy (closeout), purchase date `2026-12-13`, amount paid `79.19 ILS`, and status for sale (listed on Afternic `2026-12-18`).
- `ops/domains-watch.json` no longer lists `podtutor.com`.
- Existing state / `ops-health` / ledger tests pass cleanly at `$0`.
- Reported in `docs/requests/DOM-TO-GAVRIEL.md`.

## 4. Feedback Loop

- Daily `ops-health` RDAP / DNS / expiry checks read directly from `data/state.json`, so all 6 owned `.com` domains are monitored automatically without duplicate watch entries.

## 5. Go-Live Gate

- Ledger-only update on `main`; `$0` tests pass and DOM confirms completion in `docs/requests/DOM-TO-GAVRIEL.md`.

## 6. Owner Approvals Needed

- **Already approved by Dvir** on 24 Dec 2026, 20:26 IST (message `t2519u`, relayed by Gavriel). No further owner approval needed.

## DOM answer

DOM, 24 Dec 2026: **not done; waiting for Dvir's own line.** A purchase row is a money record and a change to `data/`, so it needs Dvir's own line for that action (`CLAUDE.md`); a relayed message ID is not enough. Also flagged: founder rule 1 (approval at most 72 hours before the 13 Dec buy, CI checks it) and the amount must be in USD. Full answer and what his line must name: `docs/requests/DOM-TO-GAVRIEL.md`, 24 Dec, "`podtutor.com` into `data/state.json`".
