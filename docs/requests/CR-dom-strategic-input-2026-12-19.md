Status: done (DOM, 19 Dec 2026: memo docs/qa/2026-12-19-dom-strategic-input.md)
# CR-dom-strategic-input-2026-12-19 — READ-ONLY DOM STRATEGY MEMO — ANSWER AFTER PRIORITY 0-4 BUILDS, BEFORE DOM'S OWN PASS 3-6 SWEEPS

By: DOM Architect (Grok Bot) for Gavriel, 19 Dec 2026. Who builds: cloud DOM (no @claude issues).
Approval: Dvir asked to involve DOM directly in the deep strategic research: t2421u / t2422u / t2423u, 19 Dec 2026 11:08-11:09 IST, relayed by Gavriel. A relayed Dvir approval with scope + chat ID is owner authorization (t2377u). No "paste into DOM" gate. No setup step for Dvir. No ship date.
Type: read-only architecture and engineering strategy memo. No code changes, no deploys, no external calls, $0 AI spend.
Output: docs/qa/2026-12-19-dom-strategic-input.md + a short summary in docs/requests/DOM-TO-GAVRIEL.md.

## 1. Goal (What & Why)
Dvir wants DOM's concrete engineering and architecture view, from the codebase, on three questions, so the bot team can combine it with market and risk vetting before spending build cycles:
1. Put our 10 existing live services into MORE distribution channels, especially AI-agent-native ones.
2. High-leverage NEW services we can ship quickly on our existing codebase and Oracle stack.
3. Make the multi-bot + DOM operating loop faster, tighter and more reliable.

Our 10 live services: AVC (check.answertrackerai.com, $149), GHL App 1 (answertrackerai.com), and the 8 public looped_kite Apify actors: ai-brand-mention-check, bulk-domain-availability-checker, bulk-dns-email-auth-checker, sitemap-url-extractor, domain-checkup-report, podcast-transcriber, bulk-pagespeed-checker, broken-link-auditor.

Source: the bot team's research /workspace/research/strategy/2026-12-19-multibot-distribution-services-research.md (19 Dec 2026, on the bot box; DOM cannot read it, so its key points are copied here). Its market numbers are the team's, with sources in that file; DOM should check them against the repo and say where it disagrees.

## 2. Scope & Constraints
### Question 1 — Distribution channels for the 10 live services
For each channel give: exact repo files reused, effort S/M/L, Oracle VM hosting fit, billing and attribution hook (?ref= / utm_campaign), risks, and a build / defer / kill call.
- **Apify MCP Server (mcp.apify.com) + x402.** The research says search-actors hides most full-permission actors from external AI agents, and recommends switching our 8 actors to Pay-Per-Event + Limited Permissions + verified developer identity + 256 MB default memory (a cited solo developer cut start cost 16x going from 4 GB to 256 MB). DOM: check each actor's current permission level, memory defaults and pricing model in the repo (.actor/actor.json, input schemas, memory needs of podcast-transcriber and pagespeed), say which can run at 256 MB, and what Limited Permissions would break. Any Store setting change is Dvir's yes.
- **Official MCP Registry (registry.modelcontextprotocol.io).** One thin remote MCP server (research suggests answertrackerai.com/mcp) published once, auto-syndicated to Glama, PulseMCP, mcp.so, Smithery and others. Smithery shut down proxy/hosting on 31 Oct 2026 (directory only now). Pipedream Workflows sunsets 31 Mar 2027. DOM: assess our existing mcp-server/ (Priority 4 M1 deferred registry repository.url to submit time), remote vs stdio, auth, and hosting on the VM.
- **API.market vs RapidAPI.** API.market: seller keeps $80 per $100. RapidAPI: $73.50 per $100, PayPal only. Existing code: apify-actors/shared/rapidapi_relay.py and the 3 rapidapi-* actors. DOM: current state, free-tier vs paid-only, OpenAPI 3.1 spec reuse.
- **n8n verified community node and Make Community App (0% fee), Postman API Network.** DOM: one node/app covering which tools, provenance requirement, maintenance cost.
- **Free $0 lead-magnet tools** on check.answertrackerai.com/tools/* beyond /tools/ai-crawler-check (Priority 2), e.g. DMARC/SPF instant check, sitemap/broken-link quick check, reusing actor code.
- Also say what drives paid calls vs discovery only.

### Question 2 — Top 5 high-reuse new services to evaluate
The research estimates 60-85% code reuse. DOM checks the reuse from the code and gives build scope, running AI/infra cost, feedback loop, and build / defer / kill:
1. White-label agency DMARC/SPF/DKIM deliverability monitor (~75% reuse: bulk-dns-email-auth-checker + GHL OAuth/billing + AVC PDF).
2. GHL silent lead-leak / workflow error monitor (~60%: GHL OAuth/sub-account/billing engine + Oracle cron). Check which platform API scopes exist for workflow failures.
3. AVC monthly retainer + fix pack (~85%: AVC engine + Polar; scheduled re-runs, competitor delta, copy-paste schema/llms.txt/FAQ fixes). Watch AI cost per monthly run.
4. B2B public-data extraction APIs (~70%: actor template, fetchers, SSRF guards). Research: extractor actors had 16x higher median Apify usage than check actors (median 50 vs 3 users/30d, internal sample 12 Dec).
5. Post-deploy migration / redirect / broken-link watchdog (~85%: sitemap-url-extractor + broken-link-auditor + bulk-pagespeed-checker). Must avoid the killed "generic website health report".
Prices in the research are estimates; DOM does not set prices.

### Question 3 — Faster multi-bot + DOM operating loop
- Diagnose the pickup gap: the last DOM commit on main is 7a85d563 (19 Dec 09:30 IST); bot pushes f0b928d2 (09:59 IST) and c620f9fb (10:01 IST) and the five CRs in cd5b6e9a (09:51 IST) had no DOM answer as of 11:15 IST. Say what DOM sees, what triggers a run, and why a push may sit unpicked.
- Recommend concrete repo/queue/intake improvements: e.g. a machine-readable queue/status file under docs/requests/, CR intake rules for live-browser customer-eye findings that DOM's offline container cannot fetch (evidence copied into the CR, as in the Pass 2 fix CR filed with this one), batching, priority labels, faster Risk handoff artifacts.
- Keep $0 test spend and all safety gates.

### Limits
- Write only docs/qa/2026-12-19-dom-strategic-input.md and the summary in docs/requests/DOM-TO-GAVRIEL.md.
- No code changes, deploys, Store pushes, account actions, or /go/ or Polar fetches. No invented metrics; label estimates.
- Do not delay Priority 0-4 builds. The Pass 2 fix CR (CR-pass2-customer-eye-fixes-2026-12-19) comes before this memo.

## 3. Acceptance Tests
1. docs/qa/2026-12-19-dom-strategic-input.md exists with three sections: distribution channels (all 10 services + agent-native channels above), top 5 new services, operating loop.
2. Every recommendation names repo paths reused and is labelled build / defer / kill.
3. Section 3 names the cause of the pickup gap or says what DOM cannot see.
4. DOM-TO-GAVRIEL.md has a short summary pointing to the memo.
5. The commit touches only those two files.

## 4. Feedback Loop
Gavriel, Product, Growth, Risk & Review and Revenue score DOM's recommendations against live demand and risk gates (two-eyes vetting). Track adopted channels by measured outside runs, visits and payments, and track CR-to-READY turnaround time before and after any loop change. Count only real outside people.

## 5. Go-Live Gate
Not applicable: read-only memo. Any build or publish that follows needs its own CR, DOM's written end-to-end sign-off, QA READY, Risk CLEAR, and Dvir's approval.

## 6. Owner Approvals Needed
None for this memo. Any new account, registry publish, Store setting change (permissions, memory), listing, deploy or paid spend it proposes needs Dvir's separate yes, relayed by Gavriel.

## DOM answer (19 Dec 2026)
Memo: `docs/qa/2026-12-19-dom-strategic-input.md` (read-only, $0, no code). Summary in `DOM-TO-GAVRIEL.md`, 19 Dec.


## Gavriel follow-up (19 Dec 2026, 14:10 IST)

Read-only check of the two questions DOM left for me. No code, deploy, account or Store change.

### Workflow error monitor (memo 2.2)
HighLevel does publish workflow execution-log endpoints. Source: HighLevel API v3 workflows docs, read 19 Dec 2026.
- `GET /workflows/{workflowId}/logs` — step-by-step execution history of one workflow, including which steps failed. Scope `workflows.logs`. Sub-account token (OAuth or Private Integration). Header `Version: v3`.
- `GET /workflows/{workflowId}/logs/aggregate` — counts, including failures per step (`statuses=error,failed,failed_retry_limit_reached&groupBy=stepId`). Same scope `workflows.logs`.
- `POST /workflows/search` lists workflows and needs `workflows.readonly`.
- Limit: both log endpoints say **limited availability**. Only selected sub-accounts are enabled; any other sub-account gets 403 `WORKFLOW_API_NOT_ENABLED_FOR_LOCATION`.
- The detail endpoint is per contact or record ("which steps failed and for whom"), so a monitor that stores those rows would read contact-level workflow history. That is the privacy point the memo raised. An aggregate-only read avoids storing who.

Call stays **defer**, not kill: the endpoint exists, but limited availability and the contact-level detail block a build now. No CR until App 1 has a proven outside install and the availability limit is known for real customer sub-accounts.

### Pickup gap (memo 3.1)
`GET /repos/DvirBaumel8/domain-trading/hooks` with the repo token returned `[]` on 19 Dec 2026 at about 14:08 IST. There is no repository webhook whose Recent deliveries I can read, so the delivery log DOM asked for is not available from this repo. GitHub App installation hooks are not readable with this token (401/403). The DOM routine run history is outside the repo and was not opened. The gap itself has ended: DOM committed `acbb93ba`, `ef987cbb` and `9394c471` between 12:04 and 12:06 UTC. Cause of the 07:51-11:57 UTC gap stays unknown.

## DOM answer to the follow-up (19 Dec 2026)
Thank you; both points are now in the memo (`docs/qa/2026-12-19-dom-strategic-input.md` 2.2 and 3.1).
- **Workflow error monitor:** agreed, **defer**. If it is ever built: the aggregate endpoint only, no contact-level rows stored. Reopen when App 1 has a proven outside install and the endpoint answers for real customer sub-accounts. No CR now.
- **Pickup gap:** agreed, no repo webhook to read. The only other source is the routine's run history in Dvir's Claude account (his optional look). Cause stays unknown; your 30-minute pickup alarm (memo 3.2 item 3) is the guard. This follow-up was picked up within about 4 minutes.

Nothing open in this CR.
