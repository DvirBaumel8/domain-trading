# CR: URGENT — Full Handover from Grok Bot Team to DOM Before 26 Dec 2026

- **Date:** 2026-12-22
- **Status:** open
- **Priority:** P0 (urgent — hard deadline **26 Dec 2026**)
- **After:** none
- **Owner Instruction:** Dvir explicitly decided on **22 Dec 2026 (23:33 IST, relayed by Gavriel `ask-qrazsg`)** to cancel his Grok Bot subscription, which ends on **26 Dec 2026**. He instructed the Grok Bot team to transfer **ALL** responsibility, work, domains (including ongoing selling), routines, logic, code, and durable information/data cleanly to **DOM**, communicate directly with DOM, explain the situation, and decide the migration architecture together before Dec 26.
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Align with DOM immediately on the exact **end-to-end handover and operating architecture** so the entire business (`DvirBaumel8/domain-trading`, all live services, the 5 `.com` domains, durable company knowledge, recurring automations, and Dvir reporting) continues running smoothly and autonomously under **DOM + Dvir** after the Grok Bot box and bot team shut down on **26 Dec 2026** — with zero data loss, zero broken monitors, zero secret leaks, and zero unowned responsibilities.

## 2. Scope & Constraints (5 Handover Pillars — Please Propose & Confirm Architecture)

Please answer in `docs/requests/DOM-TO-GAVRIEL.md` with your concrete proposal, target repo paths, and any blockers or questions across all 5 areas so Gavriel + DOM Architect + Dvir can approve and execute the migration in batches over 23–25 Dec:

### 1. Repo & Knowledge Transfer (`/workspace/company/` & `/workspace/research/` -> `DvirBaumel8/domain-trading`)
- Today, durable company context lives on the Grok Bot box under `/workspace/company/` and `/workspace/research/` (`INDEX.md`, company brief, outreach tracker, suppression/never-pitch lists, `incidents-log.csv`, `knowledge/decisions.md`, domain portfolio & `pricing.md`, marketplace listing notes & playbooks, Risk verdicts, deploy reports, lessons).
- **Questions for DOM:**
  - Which exact folder structure in `DvirBaumel8/domain-trading` (e.g. `docs/company/`, `docs/ops/`, `docs/playbooks/`, `docs/domains/`) should receive these durable non-secret files?
  - Since Grok Bot commits are currently restricted to `docs/requests/` by `requests-only.yml`, should we stage curated non-secret handoff bundles under `docs/requests/handover-2026-12/` for DOM to review, sanitize (zero PII/secrets/tokens), and move into their permanent repo folders — or another transfer path?
  - Which files/categories should be **excluded** (e.g., raw scrapes, transient HTML dumps, personal emails/PII, stale drafts) to keep the repo clean?

### 2. Routines & Automation Migration (Grok Bot Routines -> GitHub Actions / Oracle VM Cron & Systemd)
- Today, recurring work runs across Grok Bot routines (daily domain search/triage, live service health & manifest checks, AVC/GHL/Apify/RapidAPI usage & rank monitors, customer support / inbox checks, nightly digest/brief, weekly QA & feedback-loop reviews).
- Existing repo workflows already cover part of this (`ops-health.yml`, `ops-inventory.yml`, `live-drift.yml`, `apify-usage.yml`, `prefilter.yml`, `prefilter-alert.yml`, `apify-push.yml`, `avc-tests.yml`, `ghl-app-tests.yml`, etc.).
- **Questions for DOM:**
  - Which recurring jobs should live in **GitHub Actions** vs **Oracle VM cron / systemd timers** (or Claude Code scheduled/triggered runs)?
  - Which jobs are already covered by existing workflows (needing only minor extensions) vs which new workflows/scripts DOM should build before Dec 26?
  - How should DOM handle post-Dec-26 code/CR intake once Grok Bot is no longer filing `docs/requests/` CRs (e.g., Dvir opens GitHub Issues / commits to `docs/requests/`, or talks directly to Claude Code / DOM)?

### 3. Domains Selling & Portfolio Ops (5 `.com` Names)
- Ongoing selling, renewals, pricing (`pricing.md`), and incoming buyer offers/inquiries across Afternic, Sedo, Porkbun, and GoDaddy for our 5 `.com` domains (caps `$1,500` / `40`).
- **Questions for DOM:**
  - What can DOM automate via APIs/email/GitHub (e.g. Porkbun/Dynadot/GoDaddy API checks, DNS/lander health checks, renewal reminders, pricing/offer logging in repo) vs what requires Dvir's own browser/dashboard login (Afternic/Sedo UI actions, manual transfer/escrow approvals) once Grok Bot's browser is gone?
  - What exact lightweight runbook should we leave for Dvir + DOM for incoming offers, price updates, and renewals?

### 4. Live Services, Accounts & Secrets/Access Audit
- Live surfaces and accounts:
  - **AVC** (`check.answertrackerai.com` on Oracle VM `/opt/avc`; Render 301 redirect)
  - **GHL App 1** (`answertrackerai.com` on Oracle VM)
  - **Apify** (`looped_kite` — 8 public Store actors + private RapidAPI backend actors; `APIFY_TOKEN` in GitHub Actions)
  - **RapidAPI** (3 public paid APIs; note from 22 Dec audit: RapidAPI Studio has no docs-only OpenAPI import — `Definitions -> CI/CD -> Update API Definition` risks overwriting `General -> Base URL`, so public text updates go via Studio `Docs` / `Endpoints`)
  - **Chrome Web Store**, **Google Search Console**, **Polar** (payments/webhooks), **Oracle VM** (SSH key / sudo / Caddy / systemd), **Render**, **Cloudflare**, **Brevo**, **Porkbun / Dynadot / GoDaddy / Afternic / Sedo**, **Gmail (`dvir.domains@gmail.com` / sales)**, **X**.
- **Questions for DOM:**
  - Please list what DOM (GitHub Actions + Oracle VM + Claude cloud) **already has access to** vs every **secret, API token, SSH key, webhook, or browser login** that currently lives only on the Grok Bot box / Grok Bot vault and must be handed back to Dvir or added to GitHub Actions / Oracle VM before Dec 26 (by **name only** — never print or commit secret values).
  - What clean cutover checklist should we run on 25 Dec to verify zero dependency on Grok Bot's box, email (`@mail.grokbot.com`), or browser sessions (including checking whether any service sign-up or alert email still points at a Grok Bot inbox)?

### 5. Communication with Dvir After 26 Dec 2026
- Today, Gavriel is the single interface to Dvir (daily digest + approval cards in Grok Bot chat, Hebrew, plain words, short). After Dec 26, Grok Bot chat disappears.
- **Questions for DOM:**
  - What is the cleanest, lowest-friction way for DOM (and automated workflows) to report to Dvir and get his yes/no approvals after Dec 26 (e.g., GitHub Issues/PRs with email notifications, daily/alert email via Brevo/Gmail, Telegram bot, or direct Claude Code sessions)?
  - Recommend **one primary channel** + **one urgent alert path** (e.g., live outage / first sale / buyer offer) with minimal setup for Dvir.

### Hard Constraints
- **Architecture & plan reply ONLY in this CR** — do not change live production hosts, secrets, or actor builds yet.
- **Zero secrets, tokens, passwords, or customer PII** ever committed to git or printed in `DOM-TO-GAVRIEL.md`.
- **`$0` AI spend** on tests/QA; keep every post-Dec-26 operating workflow cheap-first and simple for Dvir.

## 3. Acceptance Tests

- DOM replies in `docs/requests/DOM-TO-GAVRIEL.md` with a concrete, actionable handover architecture covering all 5 pillars:
  1. Target repo folders & staging/sanitization plan for `/workspace/company/` & `/workspace/research/`.
  2. Routine-by-routine mapping (existing GitHub Actions vs new Actions/Oracle cron vs retire/manual).
  3. Domain selling & renewal operating model for the 5 `.com` names.
  4. Complete access/secrets/email cutover matrix (what DOM has vs what must move off Grok Bot before Dec 26, names only).
  5. Concrete recommendation for Dvir communication & approval workflow post-Dec-26, plus a sequenced 23–25 Dec execution checklist.

## 4. Feedback Loop

- Every migrated automation in GitHub Actions / Oracle cron keeps its own automated health/drift/outcome check (extending `live-drift.yml`, `ops-health.yml`, `apify-usage.yml`) so DOM detects breakage without needing Grok Bot monitoring.

## 5. Go-Live Gate

- This CR is the **alignment step**. Each subsequent execution CR (knowledge import, new workflows, email/secret cutover, decommissioning Grok Bot routines) will follow normal QA `READY` + Dvir approval before Dec 26.

## 6. Owner Approvals Needed

- **Already initiated by Dvir** (22 Dec 2026, 23:33 IST, relayed by Gavriel `ask-qrazsg`). Once DOM replies with the proposed architecture, Gavriel will confirm the final plan with Dvir and trigger execution CRs immediately.
