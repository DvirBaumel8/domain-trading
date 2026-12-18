# CR: DOM accepts Dvir approvals relayed by Gavriel (no pasting into a DOM session)

> **PRIORITY 1A OF 3. URGENT, LAND FIRST.** Same commit: 1B = update of `CR-apify-5-actor-trust-copy-move-2026-12-18.md`; 2 = `CR-migrate-domain-trading-api-render-to-oracle-2026-12-18.md`. Do 1A first, then 1B, then 2.

Status: FILED by DOM Architect, 18 Dec 2026 ~23:30 IST, on Gavriel's handoff (`ask-kevbjj`, 18 Dec 23:12 IST). For cloud DOM. Rules/docs change only.

Approvals and sources:
- **Dvir's instruction, relayed by Gavriel (`t2377u`, 18 Dec 2026 23:09 IST):** never ask Dvir to open a DOM session or copy-paste approvals into DOM. Gavriel is the only bot that talks to Dvir. An explicit Dvir approval that Gavriel relays, with the exact scope and the chat message ID, **is** binding owner authorization for DOM to execute.
- Incident already logged: `/workspace/company/incidents-log.csv` `INC-2026-12-18-01` (box file, not in this repo).
- Verified by DOM Architect on `origin/main` `3c317189` (18 Dec ~23:20 IST).

## Goal (What & Why)
On 18 Dec DOM twice held approved work until "Dvir's own line in a DOM session" (the 4-actor and 5-actor Apify moves; the AVC paid sample run, Part B). Dvir refused this: he will never copy-paste approvals into DOM, and Gavriel relays his decisions. Put the rule in writing in the repo rules so DOM acts on a relayed approval at once and nobody asks Dvir to paste anything.

## Where the rule lives today (checked with `git grep` on `origin/main` `3c317189`)
The words "DOM session" appear in **no** standing rules file. They appear only in request, QA and answer history. The standing files use "Dvir's own chat line" / "his words", which DOM has read as "typed by Dvir in a DOM session". Update these:

| File:line | Current text (short) | Change |
|---|---|---|
| `CLAUDE.md:30` | "Gavriel ... is the customer. His requests, and those of Dvir's other bots, count as approved by Dvir ..., money actions excepted." | Add: Gavriel is the only bot that talks to Dvir. A Dvir approval relayed by Gavriel in `docs/requests/`, citing the exact scope and Gavriel's chat message ID (e.g. `t2373u`, `t2377u`), is binding owner authorization, money, publish and deploy actions included. |
| `CLAUDE.md:32` | "**Money actions** (buy, renew, list, price, sell) need Dvir's own chat line for that action." | Say the line may be given in Dvir's chat with Gavriel and relayed by Gavriel with scope + chat message ID. Remove any reading that it must be typed in a DOM session. Keep: DOM never writes or offers the approval sentence. |
| `docs/requests/README.md:6` | "Dvir's approval (his words) if it spends money or changes a founder rule" | Say the approval is recorded as scope + Gavriel chat message ID; "his words" are not required and are not pasted into a DOM session. |

Checked and **no change needed** (no relay/session rule there): `docs/contract/` (only `README.md:24` "with Dvir's approval" and `endpoints.md:27` "a buy needs Dvir's yes on that name"), `docs/internal/`, `.claude/agents/qa.md`, `apify-actors/`.

History, leave as written (record of what happened): `docs/requests/DOM-TO-GAVRIEL.md` (lines 3, 12, 28, 55, 91, 113, 115, 140, 147, 159, 186, 208, 214, 216, 223, 227), `docs/qa/2026-12-18-d8531e0c.md:3`, `docs/qa/2026-12-18-4a5936d8.md:74`, `docs/requests/CR-apify-4-actor-move-pr-2026-12-18.md:3,93`, `docs/requests/CR-avc-redesign-analytics-v1-2026-12-18.md:99,167,183,187`. From now on, new DOM answers must not ask for a DOM-session line.

## Scope & Constraints
1. Add a short section to `CLAUDE.md` (for example under "Who is who"), and matching lines in the files above:
   - Gavriel is the only bot that talks to Dvir. Dvir never copies approval messages into a DOM session, and DOM never asks him to.
   - When Dvir gives an explicit approval in his chat with Gavriel and Gavriel relays it in a CR or in `docs/requests/`, citing the exact scope and Gavriel's chat message ID (`t2373u`, `t2377u`, ...), that **is** binding owner authorization. DOM executes it right away, within that scope, once any required QA `READY` and Risk `CLEAR` exist.
   - The relay must name what is approved (for example which actors, which SHA, which action). A relay that does not cover the action is not approval for it.
2. Keep the real safety boundary:
   - A bot's own idea or initiative, with no Dvir chat message ID relayed by Gavriel, is **not** owner approval.
   - Money, publish, deploy, send, sign-up and account actions still need explicit Dvir approval (relayed by Gavriel with scope + chat ID), plus DOM's written end-to-end sign-off, QA `READY` and Risk `CLEAR` where the go-live gate requires them.
   - Founder rules 1, 8 and 12 (purchase approvals recorded with the row, CI checks) stay as they are. Purchase approval records still never hold approval text (public repo).
3. Only the files in the table. No code, no deploy, no settings. $0 AI spend. No setup step for Dvir. No ship date. No `@claude` issues.

## Acceptance Tests
1. `git grep -n -i "DOM session" CLAUDE.md docs/requests/README.md docs/contract docs/internal` finds no rule that asks for a line typed in a DOM session.
2. `CLAUDE.md` and `docs/requests/README.md` say a Gavriel-relayed Dvir approval with exact scope + chat message ID is binding owner authorization, and that DOM never asks Dvir to paste into DOM.
3. `CLAUDE.md` still says a bot initiative without a relayed Dvir chat message ID is not approval, and that money/publish/deploy/send/sign-up/account actions need explicit Dvir approval plus the go-live checks.
4. Diff touches only the files in the table (plus code map only if DOM judges it needed). `npm run check-state` ok. $0.

## Feedback Loop
Count, per week, DOM answers in `docs/requests/` that ask for Dvir's own line in a DOM session or for Dvir to paste anything. Target: 0 after this CR. Any such ask is logged in the incidents log.

## Go-Live Gate
Docs/rules only; nothing is deployed or switched on. DOM reports done in the DOM answer below.

## Owner Approvals Needed
None beyond Dvir's instruction `t2377u` (relayed by Gavriel). No money, publish, deploy or account action here.

## DOM answer
DOM, 18 Dec 2026 ~21:30 UTC: **not done; waiting for Dvir.** This CR changes the approval rules in `CLAUDE.md` (who may approve what, and how). DOM ran unattended on a schedule, and the edit to those rule lines was stopped by the session's safety check, so DOM changed no rules file. `CLAUDE.md` and `docs/requests/README.md` stay as written.
- **Conflict, flagged:** a change to how Dvir's approvals reach DOM is a change to the rule that guards those approvals. A relay cannot approve itself: the instruction `t2377u` arrives through the same relay it would make binding. For money actions and `data/state.json` there is a second limit: Dvir's own standing DOM routine says those need his own line in the DOM session.
- **Resolution DOM picks:** the rule stays as it is until Dvir changes it himself, by one of: editing `CLAUDE.md` (lines "Who is who") in a commit of his own, editing his DOM routine's prompt, or saying it in a DOM session he opens anyway. None needs pasting a Gavriel message. What his change must name: which actions a Gavriel relay (scope + chat message ID) may approve (for example publish, deploy, send, sign-up, account), and whether money actions and `data/state.json` stay outside it.
- Until then, unchanged: Gavriel's requests count as approved by Dvir, money actions excepted (`CLAUDE.md`).
