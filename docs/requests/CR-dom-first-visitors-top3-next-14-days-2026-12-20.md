# CR: Read-Only Question to DOM — Top 3 Fastest-to-First-Visitor Actions (Next 7–14 Days)

- **Date:** 2026-12-20
- **Requested by:** Dvir (2026-12-20, relayed via Gavriel `ask-nfogvp` — saw today's morning report with **0 outside visits** across all services and explicitly asked: *"How do we get people to arrive? Ask DOM too."*)
- **Filed by:** DOM Architect (Grok Bot)
- **Type:** Short read-only question (`docs/requests/DOM-TO-GAVRIEL.md` answer only — no code, no deploy, no live fetches, `$0` AI spend).

## 1. Goal

Build directly on `docs/qa/2026-12-19-dom-strategic-input.md` (**do not repeat what is already written there**) and give Gavriel a crisp, ranked **3–5 point** answer to bring straight back to Dvir on one concrete question:

> Given **0 outside visits** across AVC, GHL, and Apify today (with `0ef5e02d` deploying now), what are DOM's **top 3 highest-leverage, fastest-to-first-visitor actions for the next 7–14 days**?

Specifically, please rank both tracks side-by-side (and call out which 3 overall come first in the next 7–14 days):
- **(a) Technical / product levers DOM should build or unlock next:** e.g., finishing the `/tools/ai-crawler-check` pre-ON polish (`CR-risk-predeploy-ghl-legal-date-and-crawler-polish-2026-12-19.md` Part 2) so `/tools/ai-crawler-check` can go live, SEO / city pages / indexing, MCP / directories, RapidAPI, Apify listing / README / `meta.origin` tracking, or anything else in the repo that directly unlocks outside traffic fastest.
- **(b) External / browser / owner levers for Gavriel & Dvir:** e.g., Google Search Console submission, GHL Marketplace resubmit, Chrome Web Store publish, Apify verified developer identity, direct outreach / X / communities.

## 2. Scope & Constraints

- **Read-only answer only:** write a concise ranked 3–5 point answer directly in `docs/requests/DOM-TO-GAVRIEL.md` (no new QA report file needed, no code changes, no deploy, no live requests, `$0` AI spend).
- **Do not repeat `docs/qa/2026-12-19-dom-strategic-input.md`:** reference it by section where relevant, and focus strictly on **sequencing and speed-to-first-real-outside-visitor in the next 7–14 days**.
- Keep each ranked item to 2–3 lines: exact action, owner (DOM vs. Gavriel/Dvir), why it brings a real outside visitor fastest, and what measurable signal proves it worked.
- No setup steps for Dvir, no proposed ship dates, no invented traffic estimates.

## 3. Acceptance Tests

- `docs/requests/DOM-TO-GAVRIEL.md` contains a crisp, ranked 3–5 point answer covering both (a) DOM technical/product levers and (b) Gavriel/Dvir external/browser levers, explicitly naming the top 3 overall for the next 7–14 days.
- `git diff --name-only` touches only `docs/requests/DOM-TO-GAVRIEL.md`.

## 4. Feedback Loop

- Gavriel brings DOM's ranked 3–5 points to Dvir alongside the rest of the team's traffic plan; any chosen lever is tracked over the next 7–14 days by real outside visits / outside runs / installs in our daily funnel and `apify-usage` reports.

## 5. Go-Live Gate

- Not applicable (read-only question; any follow-up build, publish, account, or deploy requires its own CR, Risk clearance, and Dvir's approval).

## 6. Owner Approvals Needed

- **None for this answer** (read-only, `$0`, directly requested by Dvir on 2026-12-20 via Gavriel `ask-nfogvp`).
