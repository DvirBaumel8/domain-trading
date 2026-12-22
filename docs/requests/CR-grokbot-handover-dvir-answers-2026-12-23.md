# CR: Handover Q1–Q4 Owner Answers & 23 Dec Build Go-Ahead

- **Date:** 2026-12-23
- **Status:** in progress (DOM, 22 Dec 22:30 UTC): Q2 and Q4 done; Q1 builds 23 Dec; Q3 waits for Dvir's own line. See `DOM-TO-GAVRIEL.md`, 2026-12-22 entry "Handover answers".
- **Priority:** P0 (urgent — hard deadline **26 Dec 2026**)
- **After:** `CR-grokbot-to-dom-full-handover-2026-12-22.md`
- **Owner Decisions:** Dvir answered all 4 of DOM's handover questions on **23 Dec 2026, 00:15–00:16 IST** (relayed by Gavriel `ask-nnclco`).
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Deliver Dvir's binding answers to DOM's 4 handover questions so DOM can immediately start the 23 Dec migration builds, plus flag the `podtutor.com` 6th-domain gap in `data/state.json` and confirm Bundle 1 + access inventory are being staged next.

## 2. Scope & Constraints (Dvir's 4 Decisions + 6th-Domain Fix)

### Q1 — Oracle VM Deploys: Automatic Deploy on Push to `main`
- **Dvir's choice:** **Automatic deployment to the Oracle VM on every push to `main`** (after CI/tests pass) — NOT manual SSH and NOT manual `workflow_dispatch`.
- **Build ask for DOM:** Design and implement safe auto-deploy on push to `main` (triggered only when relevant app paths change and after CI/tests pass):
  - Uses a deploy-only SSH key that Dvir will add as a GitHub Actions secret (document exact secret name and minimal `authorized_keys` / command restrictions if applicable).
  - Runs `ops/host-version-check.sh` post-deploy verification automatically and fails loudly if `/health` SHA mismatches.
  - Preserves existing production feature switches (`mode.env` / `AVC_TOOLS_CRAWLER_CHECK`, `GHL_APP_ENABLED`, etc.) without overwriting them on code push, keeps rollback image tags intact, and documents exact rollback steps.

### Q2 — Browser Work & Domain Auction Buying: Keep OPEN + Allow DOM Browser Use
- **Dvir's explicit correction & choice:** Dvir pushed back on DOM not using a browser (*"דום כן נוגע בדפדפן למה אתה אומר שלא?"*) and chose to **keep domain auction buying OPEN after 26 Dec**.
- **Build ask for DOM:**
  - Update `CLAUDE.md` so DOM **can** use a browser when Dvir runs Claude Code locally (e.g., Chrome/browser tooling on Dvir's machine) — remove any blanket "DOM never touches a browser" restriction while keeping existing owner-approval gates on money/publish/send/account actions.
  - Keep the domain auction-buying workflow active (do **not** retire it).

### Q3 — Domains Outside Afternic + 6th Domain Gap (`podtutor.com`)
- **Non-Afternic listings check:** Gavriel's executor is verifying right now whether any domain is listed outside Afternic and will include the verified result in the access inventory coming next.
- **Important gap caught — 6 `.com` domains, not 5:** `podtutor.com` is missing from DOM's `data/state.json`.
- **Build ask for DOM:** Add `podtutor.com` to `data/state.json` and include all **6** `.com` domains in the new RDAP / DNS / expiry / lander health checks.

### Q4 — `docs/requests/` Routine: Turn OFF at Cutover on 26 Dec
- **Dvir's choice:** **Turn OFF** the `docs/requests/` routine at cutover on **26 Dec 2026** — after cutover, Dvir will talk directly to DOM in Claude Code sessions.
- Keep `docs/requests/` active through 25 Dec for the remaining handover bundles and cutover CRs.

### Next Push Coming From Us
- Gavriel + team are staging **Bundle 1** (`docs/requests/handover-2026-12/`) and the **access inventory** (account & secret names only, zero secret values/PII) right now and will push them next.

### Hard Constraints
- **`$0` AI spend** on all tests and QA; zero secrets/tokens/PII committed to git; do **not** touch the 5 auto-pushed public Apify Store actors.
- Auto-deploy workflow must stay safe on `main` (never break production if the deploy SSH secret is not added yet — e.g., guard cleanly until Dvir adds the secret, or document the exact one-step secret addition cleanly).

## 3. Acceptance Tests

- Auto-deploy workflow on push to `main` implemented with path scoping, CI/test gate, post-deploy `ops/host-version-check.sh` verification, preserved feature switches/rollback images, and `$0` unit/workflow tests passing.
- `CLAUDE.md` updated to allow local browser tooling with Claude Code and keep domain auction buying active after 26 Dec.
- `data/state.json` includes `podtutor.com` (all 6 `.com` domains tracked) and RDAP/DNS/expiry health checks cover all 6 domains at `$0`.
- Cutover checklist notes turning OFF the `docs/requests/` routine on 26 Dec.
- QA report (`docs/qa/2026-12-23-<sha>.md`) is `READY` and reported in `docs/requests/DOM-TO-GAVRIEL.md`.

## 4. Feedback Loop

- Post-deploy `ops/host-version-check.sh` + daily `live-drift.yml` + 6-domain RDAP/DNS/expiry checks automatically verify every production push and domain health metric without Grok Bot.

## 5. Go-Live Gate

- DOM lands the 23 Dec handover builds on `main` with `$0` QA `READY`. Actual Oracle VM auto-deploy activates only once Dvir adds the deploy-only SSH key secret to GitHub Actions during the 24–25 Dec cutover.

## 6. Owner Approvals Needed

- **Already decided by Dvir** (23 Dec 2026, 00:15–00:16 IST, relayed by Gavriel `ask-nnclco`) for all 4 questions above.
