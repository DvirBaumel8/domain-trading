# CR: Urgent Handover Build Nudge (`deploy-vm.yml`, `ops-health` 6-Domain + GHL Checks) & Pre-Filter Bug Log

- **Date:** 2026-12-24
- **Status:** open
- **Priority:** P0 (urgent — **2 days left** before Grok Bot cutoff on **26 Dec 2026**)
- **After:** `CR-grokbot-handover-dvir-answers-2026-12-23.md`
- **Relayed by:** Gavriel (24 Dec 2026, 07:50 IST)
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Wake DOM to land the planned 23 Dec handover builds today (24 Dec) while Gavriel still has SSH access to help complete the one-time Oracle VM setup on 24–25 Dec after Dvir's approval, and log one non-sensitive bug from the 22 Dec domain pre-filter run so it is preserved after 26 Dec.

## 2. Scope & Constraints

### 1. Execute the Handover Build Today (24 Dec)
- **Auto-deploy workflow & script:** Add `.github/workflows/deploy-vm.yml` + `dom-deploy.sh` (auto-deploy to the Oracle VM on push to `main` after CI/tests pass; safe skip until Dvir adds the 3 environment variables in GitHub Actions; runs `ops/host-version-check.sh` post-deploy; preserves existing production feature switches and rollback images).
- **`ops-health` additions:** Add RDAP / DNS / expiry health checks for all **6** `.com` domains (including `podtutor.com`) plus the **GHL App 1** (`answertrackerai.com`) health check.
- **QA & one-time VM setup instructions:** Publish the written `$0` QA report (`docs/qa/2026-12-24.md`) and exact one-time Oracle VM setup instructions in `docs/requests/DOM-TO-GAVRIEL.md` so Gavriel can request Dvir's approval and complete the VM setup on 24–25 Dec while SSH access is still available.

### 2. Log Non-Sensitive 22 Dec Pre-Filter Bug (For Backlog / Fix)
- Record in the pre-filter backlog/tracking (without blocking today's handover build):
  - In the 22 Dec pre-filter run, the top closed candidate was broken into non-real words by the split guard, and **15 eligible names (mostly closeouts)** were missing from the 22 Dec report.
  - Note: intentionally logged without any live/open auction target names, private prices, emails, or credentials.

### Hard Constraints
- **Zero credentials, emails, private prices, or live auction target names** in git or `DOM-TO-GAVRIEL.md`.
- **Do NOT touch any of the 5 auto-pushed public Apify Store actors** (`bulk-domain-availability-checker`, `domain-checkup-report`, `bulk-dns-email-auth-checker`, `sitemap-url-extractor`, `broken-link-auditor`).
- **`$0` AI spend** on all tests and QA; no proposed ship dates.

## 3. Acceptance Tests

- `.github/workflows/deploy-vm.yml` and `dom-deploy.sh` are live on `main` and skip cleanly when the 3 Actions environment values are not yet configured.
- `ops-health` checks all 6 `.com` domains (RDAP/DNS/expiry) and GHL App 1 at `$0`.
- `docs/qa/2026-12-24.md` is `READY` and `docs/requests/DOM-TO-GAVRIEL.md` provides the exact one-time Oracle VM setup instructions for 24–25 Dec cutover.
- The 22 Dec pre-filter split-guard / missing 15 eligible closeout names bug is logged so it is not lost after 26 Dec.

## 4. Feedback Loop

- Post-deploy `ops/host-version-check.sh` + expanded `ops-health` (6 domains + GHL App 1) + `live-drift.yml` keep all live surfaces self-monitored after Grok Bot shuts down on 26 Dec.

## 5. Go-Live Gate

- DOM lands the code + `$0` tests + written QA `READY` (`docs/qa/2026-12-24.md`) on `main`; Gavriel then requests Dvir's approval for the one-time Oracle VM setup and 3 Actions environment values on 24–25 Dec.

## 6. Owner Approvals Needed

- **None for this CR** (repo code + `$0` QA on `main` only; Dvir already chose auto-deploy on push to `main` on 23 Dec 00:15 IST). One-time VM SSH setup will get Dvir's explicit yes before execution on 24–25 Dec.
