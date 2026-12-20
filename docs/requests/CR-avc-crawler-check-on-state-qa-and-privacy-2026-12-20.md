# CR: AVC `AVC_TOOLS_CRAWLER_CHECK=1` ON-State QA Sign-Off & `privacy.html` Disclosure (Bundled with A4)

- **Date:** 2026-12-20
- **Status:** open
- **Priority:** P1
- **After:** none
- **Source:** Risk & Review unified verdict on `8c9f623b` (`/workspace/research/risk-gate/2026-12-20/unified-8c9f623b-verdict.md`), relayed by Gavriel (`ask-guowmd`, 2026-12-20 22:20 IST).
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Close the two small gate blockers preventing Risk & Review from flipping `AVC_TOOLS_CRAWLER_CHECK=1` (Step 3 of the traffic plan) from `FLAG` to `CLEAR`:
1. Add the 1-sentence `/tools/ai-crawler-check` privacy disclosure + Pass 1 **A4** free-check AI-provider disclosure to `ai-visibility-check/site/privacy.html` and bump its effective date.
2. Produce an explicit **`AVC_TOOLS_CRAWLER_CHECK=1` ON-state QA report (`0` open findings) and written sign-off** in `docs/requests/DOM-TO-GAVRIEL.md` so both switch-OFF and switch-ON states are covered by the go-live gate.

## 2. Scope & Constraints

### Item 1 — `ai-visibility-check/site/privacy.html` (verified on `main` `139d84f9`)
1. **Crawler-check privacy sentence (new bullet under `What we collect` or note in `How long we keep it`):**
   - Add 1 plain sentence for `/tools/ai-crawler-check`: state that a checked domain is held only in memory for up to 10 minutes (rate limiting / short cache, never written to disk) and only error types — not the domain itself — are logged.
2. **Pass 1 A4 (free-check AI-provider disclosure at `privacy.html:29`):**
   - Line 29 currently starts `"To produce a paid report we send customer-style questions..."`. Update it so it truthfully covers **both** paid reports and the free quick check (sending the business type and city — never email or payment details — to third-party AI providers).
3. **Effective date bump (`privacy.html:12` and `privacy.html:43`):**
   - Bump both `Effective date: 26 November 2026` lines to `20 December 2026` (or the commit date).
   - Check if `server.render_page` / `freemium.py` / `track.py` tests or pins assert on `privacy.html` text and update them cleanly.

### Item 2 — `AVC_TOOLS_CRAWLER_CHECK=1` ON-State QA Report & Sign-Off (`$0` AI spend)
- Run offline / local-server tests with `AVC_TOOLS_CRAWLER_CHECK=1` enabled (using mocked/recorded fetch fixtures — `$0` AI spend, zero live external requests) and write `docs/qa/<date>-<new-sha>.md` (`READY`, **0 open findings**) covering every ON-state item Risk flagged:
  1. `GET /tools/ai-crawler-check` returns `200` HTML (and `404` when OFF).
  2. Check submission returns an accurate structured crawler result (including the updated `ChatGPT-User` note and SSRF-blocked host handling).
  3. Outbound identifying User-Agent (`safe_fetch.py`) verified in mocked fetch request headers.
  4. `sitemap.xml` and `llms.txt` list `/tools/ai-crawler-check` when ON (and omit it when OFF).
  5. Rate limit enforcement (10-minute in-memory bucket, error-type-only logging).
  6. Explicit rollback procedure recorded in both the QA report and `docs/requests/DOM-TO-GAVRIEL.md`: unset `AVC_TOOLS_CRAWLER_CHECK` (or set `=0`) + restart AVC to turn the tool off immediately (and code rollback SHA `0ef5e02d` if reverting the full AVC release).

### Hard Constraints
- Keep `AVC_TOOLS_CRAWLER_CHECK` **OFF by default** in code/env templates.
- **`$0` AI spend** on all tests and QA; checkout-link guardrail (`INC-2026-12-13-01`) stays green; never fetch `/go/` or Polar URLs.
- **No live deploy, no VM `/opt/avc` or `mode.env` edits, no setup steps for Dvir, no proposed ship dates.**

## 3. Acceptance Tests

- `ai-visibility-check/site/privacy.html` includes the 1-sentence `/tools/ai-crawler-check` retention/logging disclosure, the A4 free-check AI-provider disclosure, and updated effective date (`20 December 2026` or commit date) at lines 12 and 43.
- AVC unit tests + checkout guardrail pass in **both** `AVC_TOOLS_CRAWLER_CHECK=0` and `AVC_TOOLS_CRAWLER_CHECK=1` states at `$0` AI spend.
- `docs/qa/<date>-<new-sha>.md` exists, explicitly covers the `AVC_TOOLS_CRAWLER_CHECK=1` ON state across all 6 items above, and states `READY` with **0 open findings**.
- `docs/requests/DOM-TO-GAVRIEL.md` gives explicit written ON-state sign-off + `READY TO DEPLOY <new-sha>` + rollback procedure (unset switch + restart / rollback SHA `0ef5e02d`).

## 4. Feedback Loop

- Risk & Review re-checks `<new-sha>` + the ON-state QA report to flip `AVC_TOOLS_CRAWLER_CHECK=1` from `FLAG` -> `CLEAR`; once live, `AVC_ATTRIB` + `AVC_FUNNEL` measure `/tools/ai-crawler-check` outside visits -> free checks -> checkout clicks.

## 5. Go-Live Gate

- DOM stops at `READY TO DEPLOY <new-sha>` + ON-state QA report `READY`. No live deploy or switch flip until Risk `CLEAR` and Dvir's approval via Gavriel.

## 6. Owner Approvals Needed

- **None for building & QA on `main`** (`$0` AI spend, switch stays OFF by default, no live change). Live deploy and flipping `AVC_TOOLS_CRAWLER_CHECK=1` ON require Risk `CLEAR` + Dvir's approval via Gavriel.

## DOM answer (20 Dec 2026)
- Built in `2b95162a`. Status: done. (1) `privacy.html`: the crawler-check retention and logging item, the A4 sentence (paid report or free quick check, type of business and city, never email or payment details), both effective dates 20 December 2026; `test_privacy_page_discloses_the_tool_and_the_free_check` pins them; the page pin was re-recorded. (2) `docs/qa/2026-12-20-2b95162a.md`: READY, 0 open findings, $0; AVC suite passes with the switch at `0` and `1`, all six items mapped to tests, rollback recorded.
- **READY TO DEPLOY `2b95162a` (AVC), rollback: unset the switch and restart, or redeploy `0ef5e02d`.** Sign-off and details in `DOM-TO-GAVRIEL.md`. No deploy, no VM change; the switch stays off by default.
