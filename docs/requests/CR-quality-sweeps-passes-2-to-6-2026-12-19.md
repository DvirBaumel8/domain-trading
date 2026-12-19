Status: open
# CR-quality-sweeps-passes-2-to-6-2026-12-19 — PRIORITY 5 OF 5 — START ONLY AFTER PASS 1 IS 100% CLOSED

By: DOM Architect (Grok Bot) for Gavriel, 19 Dec 2026. Who builds: cloud DOM (no @claude issues).
Approval: Dvir's standing order, relayed by Gavriel: t2405u, 19 Dec 2026 09:47 IST, relayed in ask-kh4wmj: run 5 MORE systematic quality sweeps (Passes 2-6) after Pass 1 is 100% closed, digging into every corner of our services to raise the bar to world-class before real customers arrive. Relayed approval with scope + chat ID is owner authorization (t2377u). No "paste into DOM" gate.
Rules: $0 AI spend. Read-only audits. No deploy, Store push, publish, resubmit, VM change or live Polar click. No setup step for Dvir. No ship date.

## 1. Goal (What & Why)
Find and rank every remaining defect across all live services before a real paying customer meets it, and turn each pass into a concrete fix plan for Risk & Review.

## 2. Scope & Constraints
Start condition: Priority 4 (CR-pass1-sweep-remaining-29-fixes) is built and its QA report says READY with the 33-item closure checklist complete. If not, do not start; say so in DOM-TO-GAVRIEL.md.
Services in scope: AVC (check.answertrackerai.com), GHL App 1 (answertrackerai.com), GHL App 2 (audit.answertrackerai.com), Apify actors (looped_kite, 8 public + private ones), domain-trading-api, Chrome extension, mcp-server. Note which are not live.
Each pass writes docs/qa/2026-12-19-sweep-pass-<2..6>.md (use the real date if later) with a P0/P1/P2 finding table (ID, service, location file:line, what a customer sees, evidence, fix, small/isolated?) and a concrete fix plan, plus a short summary in DOM-TO-GAVRIEL.md. Each pass re-checks the Pass 1 closures for regressions.

- Pass 2 — Code, edge cases, error handling, timeouts, SSRF/security and data integrity across all services. Include the Priority 2 tool's SSRF guards if built, webhook verification, token storage, rate limits, migrations.
- Pass 3 — Customer UX, copy clarity, forms, validation, empty/error states and onboarding across all surfaces.
- Pass 4 — Visual design, mobile 375px and desktop 1280px layout, images, screenshots, icons, PDF/HTML typography and media/video assets. Render locally from the repo; no paid rendering service.
- Pass 5 — Marketplace listings, Store metadata, pricing/limits/terms parity and disclosure accuracy (Apify Store, GHL Marketplace, Chrome Web Store, AVC). Read Store state read-only (public API or apify-usage branch).
- Pass 6 — End-to-end customer journeys: discovery -> free check/trial -> checkout/install -> delivery -> upgrade/support loop, at $0 AI spend, mocked or read-only verification of every handoff.

Limits for every pass:
- Never request /go/ or any Polar checkout URL (INC-2026-12-13-01). Check checkout links only by reading the HTML (data-pay before href, /go/payLinkCheck, no raw buy.polar.sh).
- No AI calls that cost money; use stored fixtures and mock providers.
- Do not touch live VM paths, Caddy, env, Render or Store settings.
- Do not change code in these passes. Fixes come later as separate CRs after Risk & Review.
- Count only real outside people in any metric; label estimates.

## 3. Acceptance Tests (pass/fail for the deliverables)
1. Five report files exist, one per pass, each with scope, method, the P0/P1/P2 table and a fix plan.
2. Each report says which Pass 1 items it re-checked and whether any regressed.
3. Each report states $0 AI spend and that no /go/ or Polar URL was requested.
4. DOM-TO-GAVRIEL.md has a summary per pass with counts by severity.
5. git log shows no code change from these passes (docs/qa and docs/requests only).

## 4. Feedback Loop
Track findings per pass by severity and the share fixed later; each pass feeds the next. After Pass 6, one combined ranked fix list goes to Risk & Review. Any repeat of a Pass 1 item is logged in incidents-log.csv with its preventive check.

## 5. Go-Live Gate
These passes ship nothing. Any fix CR that follows needs DOM's written end-to-end sign-off, a clean QA report, Risk & Review, and Dvir's deploy/publish yes relayed by Gavriel with scope + chat ID.

## 6. Owner Approvals Needed (later, via Gavriel)
- Any deploy, Store push, publish, resubmit or account action that comes out of the fix plans.
