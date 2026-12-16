Status: open

# CR-avc-cost-cap-vs-live-settings-2026-12-16: can a real $149 AVC order be held by the $6 cap and never delivered? (queue item 4a, HIGH, first-sale blocker)

Priority: HIGH, first-sale blocker.
By: DOM Architect (Grok Bot) for Gavriel, 16 Dec 2026. Who builds: cloud DOM (no @claude issues; this file is the request).
Trigger: Gavriel, 16 Dec 17:52 IST: live /health/full (read 16 Dec 15:27 IST) shows cap_usd 6.0 and hold_at 5.1; the 8 Dec r3 paid run (30 x 2 x 3, gpt-6.2-sol, gemini-4-hydrogen, claude-sonnet-5-5) measured $14.87; about $8.7 estimated with Gemini in memory mode. Question: does a real $149 order hit the hold or the cap and never get delivered?
Rules: $0 AI spend (offline dry runs, fake providers, stored answers; no live OpenAI/Gemini/Anthropic call). Production switches unchanged by DOM. No deploy, restart or VM env change without Dvir's yes through Gavriel. DOM never touches /opt/avc. No secrets (env var names and non-secret switch values only). No setup steps for Dvir (his part is a one-tap yes/no). No ship dates. Never open a /go/ or Polar checkout URL.

## 1. Answer so far (Architect, 16 Dec 2026, from code on main fa64a786 and offline dry runs)

**Unknown until AIVIS_ROUNDS on the VM is read. It is YES (held) if AIVIS_ROUNDS is unset or full; NO if it is single or adaptive.**

What is known about production:
- cap_usd 6.0, hold_at 5.1 (Gavriel, loopback /health/full, 16 Dec 15:27 IST; same on 12 Dec, docs/requests/answers/r1-accuracy-audit-dom-vet-2026-12-12.md section 2.3). So AIVIS_ORDER_CAP_USD=6 and AIVIS_HOLD_RATIO unset (0.85).
- AIVIS_GEMINI_MODE=memory (Gavriel, VM read, 16 Dec ~10:40 IST).
- At least one COST-1 switch is on: live /agency.html (public GET, 16 Dec 17:54 IST) shows "Fixed questions, 95% ranges, and a re-ask when your client is named", which render_page swaps in only when AIVIS_ROUNDS is not full or AIVIS_PROMPTS is not 30 (site/server.py:215-216, site/discovery.py:220-227). This does NOT tell single from adaptive, nor whether prompts is 24.
- /health/full does not show the COST-1 switches (site/server.py:1811-1839: git_sha, autorun, allow_paid, alerts, test_mode, orders_store, cap_usd, hold_at, tracking, contact_configured, freemium_ui, monthly*, agency*, share, attrib, accuracy).

## 2. How the cap and hold work (main fa64a786)
- Cap: config.order_cap_usd() reads AIVIS_ORDER_CAP_USD, else 18.00 (engine/aivis/config.py:81, 185-187). Hold ratio: AIVIS_HOLD_RATIO, else 0.85 (config.py:82, 190-196). Hold line = cap x ratio (config.py:198-199).
- Start gate: projection = measured per-call cost x calls still to make, plus the adaptive allowance (AIVIS_CONFIRM_MAX calls at the dearest engine) (order.py:753-754; jobs.hold_message, jobs.py:96-114). Over the hold line: OrderHeld before any call, $0 spent (order.py:762-769).
- After the pilot (one real call per engine) the run is projected again with measured prices; over the hold line: OrderHeld after_pilot, pilot spend kept (order.py:837).
- Switches and defaults: AIVIS_GEMINI_MODE grounded (config.py:8-9, 44); AIVIS_ROUNDS full (config.py:10-12, 94-107); AIVIS_PROMPTS 30, 20-30 (config.py:13, 117-125); AIVIS_CONFIRM_MAX 8 (config.py:13, 128-129); answer pool off unless AIVIS_ANSWER_POOL_DIR is set (config.py:133-134). tier(): check tier uses AIVIS_PROMPTS, and 1 round when rounds is single or adaptive (order.py:231-242).

## 3. What happens to a held order
- delivery._hold_note checks the hold before each attempt (delivery.py:503, 668-684). Held: status stays **queued** with a note "held: projected $X is over 85% of the $6.00 cap (raise AIVIS_ORDER_CAP_USD or AIVIS_HOLD_RATIO to release)"; **one alert** when the note first appears; the same note again sends nothing (delivery.py:532-537, 687-693, 368-375).
- resume_orders (boot and every 10 minutes) re-checks a held order; it runs only after the cap or ratio changes (delivery.py:763-767).
- sweep_orders: a paid autorun order not ready 2 hours after payment gets a "stuck" alert, repeated every 6 hours (delivery.py:785-819, 32-33). So we are alerted, but **no refund task is opened**: refund tasks open only for a final failure or held_for_review (delivery.py:257-268, 318-321).
- Customer: the status page for a queued order says "Your report is being prepared. Refresh this page in a few minutes." (delivery.py:860-861), with no time limit. So the order is not deleted, but it waits forever until someone changes a setting, and the buyer is told it is minutes away.
- Cap during the run: if real spend reaches the cap after the start, a partial report is delivered as ready (jobs.py:3-5; delivery.py:556-562), if at least 20% of planned answers exist (order.py:904-916). Otherwise it fails and opens a refund task.

## 4. $0 estimate (ESTIMATE)
Source: code estimator on main fa64a786 (order --mode paid --dry-run --cap 6, the same projection the gate uses), per-call prices from the 8 Dec r3 order (config.py:52-56: OpenAI 0.0751, Claude 0.0511, Gemini memory 0.0183 ceiling). Intake: the r3 order ORD-261208-70d1ab from engine/tests/fixtures/golden/r3/raleigh-r3-order-log.json. No keys, no network, no call. Cross-check from the stored log: Gemini repriced without searches = $1.1127 for 60 answers; OpenAI $4.5069 + Claude $3.0664 + $1.1127 = **$8.69 measured-basis** for memory, 30 x 2.

| Switch set (Gemini memory unless noted) | Hold projection | Over 5.1? | Over 6.0? | Gate at cap 6 |
|---|---:|---|---|---|
| (a) memory, rounds full, 30 prompts | $8.67 | yes | yes | HOLD |
| memory, full, 24 prompts | $6.94 | yes | yes | HOLD |
| memory, full, any 20-30 prompts | $5.78-$8.67 | yes | 21-30 yes | HOLD |
| memory, single, 24 / 30 | $3.47 / $4.33 | no | no | GO |
| memory, adaptive, 30 | $4.94 | no | no | GO |
| (b) COST-1: memory, adaptive, 24 | $4.07 | no | no | GO |
| grounded, full, 30 (defaults) | $14.87 | yes | yes | HOLD |

Reading: with memory on, the order is held **if and only if AIVIS_ROUNDS is full/unset**, whatever AIVIS_PROMPTS is. With single or adaptive it passes for every prompt count.

## 5. Goal (What & Why)
Make sure the first real $149 order is delivered in full, and that no paid order can be held by the cost gate without us knowing and without a delivery or refund path.

## 6. Scope: what DOM does
1. **Confirm with a $0 dry run on the real prod switch set.** Ask Gavriel (in DOM-TO-GAVRIEL.md) for the VM values, names and values only: AIVIS_ROUNDS, AIVIS_PROMPTS, AIVIS_CONFIRM_MAX, AIVIS_GEMINI_MODE, AIVIS_ORDER_CAP_USD, AIVIS_HOLD_RATIO, AIVIS_ANSWER_POOL_DIR. Until then run the dry run for every candidate set in the table above. Report projected, hold_at, cap and HOLD/GO for each, and the answer yes/no for the real set once known.
2. **Propose the fix, with numbers.** Options:
   - A (recommended if rounds is full): turn on the COST-1 rounds switch with the cap as it is: AIVIS_ROUNDS=adaptive (projection $4.07 with 24 prompts, $4.94 with 30), or single. Keeps the $6 cap and the ~$5 target.
   - B (temporary, if the method must stay 2 rounds): raise the cap so the hold line covers the projection with margin. For memory + full + 30 ($8.67) the hold line needs >= $8.67, so cap >= $10.20 at ratio 0.85; propose AIVIS_ORDER_CAP_USD=12 (hold $10.20, 18% margin over $8.67). Code default 18 (hold 15.30) also works.
   - Either way the paid order must get its full planned report: no partial report caused by the cap, no silent wait. Any cap or switch change is a VM env change by Gavriel after Dvir's yes.
3. **Never silently drop a held order.** Build (code only, no prod change): a held paid order opens a refund task (due 5 business days, like a failure) if it is still held after a set time, or at least marks it for the operator; the operator alert repeats while it stays held; the customer status page stops promising "a few minutes" and states the 2 business days and the refund rule. Tests with fake providers.
4. **Guard test:** a test that fails when the cap's hold line is below the estimated cost of a named switch set (for example the COST-1 set and the default set), so a cap without its matching switches cannot pass CI unnoticed. Also expose the COST-1 switch values (rounds, prompts, confirm_max, gemini_mode; fixed words/numbers only) on the loopback /health/full, so the live set can be read without the VM env.
5. Report in DOM-TO-GAVRIEL.md: item 4a, SHA, dry-run table, recommended fix, what Gavriel must read or ask Dvir.

## 7. Out of scope
Changing any production switch, cap or env. Deploy. Paid runs. Price changes. The answer pool (COST-2).

## 8. Acceptance tests
- Dry-run table reproduced offline for all sets in section 4 ($0).
- Fake-provider paid order at cap 6 with memory + full + 30 ends queued with the hold note, one alert; with the proposed fix it reaches ready with the full planned answers and no partial flag.
- A held order older than the limit opens exactly one refund task and repeats the alert; the status page text no longer says "a few minutes".
- Guard test fails when cap x ratio < projection of the listed switch set; passes for COST-1 set at cap 6.
- /health/full shows the COST-1 switch values on loopback only; public /health unchanged.
- Full AVC suite and engine tests green; no network.

## 9. Feedback loop
Weekly QA reads loopback /health/full (cap, hold, COST-1 switches) and checks the guard; count of held paid orders and time-to-delivery per paid order go in the weekly QA report. Real outside orders only.

## 10. Go-live gate
Code ships in the next build only after DOM's written E2E sign-off on the exact SHA and a READY docs/qa/<date>.md. Any switch or cap change on the VM and any deploy need Dvir's yes through Gavriel.

## 11. Owner approvals needed (later, through Gavriel)
- Dvir's yes for the chosen fix (option A switch change, or option B cap change), and for the deploy of the code fix.

## Amendment 1 (16 Dec 2026, 18:00 IST): live switch set is known; no urgent fix

Gavriel read the `avc-app-1` container env on the VM, read-only, at 17:59 IST on 16 Dec:
- `AIVIS_ROUNDS=adaptive`
- `AIVIS_PROMPTS=24`
- `AIVIS_GEMINI_MODE=memory`
- `AIVIS_ORDER_CAP_USD=6`
- `AIVIS_CONFIRM_MAX`, `AIVIS_HOLD_RATIO` and `AIVIS_ANSWER_POOL_DIR` are unset, so they take the code defaults.

The estimator projects about $4.07 (an estimate) against the $5.10 hold, so a real order passes. This overrides the parts of this CR above that say otherwise:
1. Options A and B are dropped. No cap, hold or rounds change is proposed, and production values stay as they are.
2. Item 4a is no longer urgent. It stays at the same queue position with this scope:
   - a $0 dry run on exactly this live set, reporting the projected cost and the margin to 5.10 and 6.0;
   - the no-silent-hold path: a refund task after the time limit, and no "few minutes" promise to the buyer;
   - the test that fails if the hold line is below the estimated cost of the live set;
   - the cost-cut switches (names and values, no secrets) added to the loopback `/health/full`.
3. New: give the $0 cost estimate of the sample-report run on this same live set, and say whether the public sample is produced with the same settings customers get. If it isn't, list the differences.
