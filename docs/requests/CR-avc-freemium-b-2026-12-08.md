# CR-avc-freemium-b-2026-12-08: AVC monthly plan, $29 a month with the light re-check (CR-AVC-FREEMIUM part B, two PRs)

Status: contract for Claude. Dvir decided (8 Dec 2026 14:43 IST, via Gavriel): the monthly plan is **$29 a month**, the same as the `/reserve` founding price, and each month runs the **light re-check** (the `lean` tier, 20 questions x 1 round x 3 engines). This file is **PART B1 (the money path, this issue)** and a short **PART B2 (later, its own issue)**. Code, tests and copy only. **No deploy. No paid engine call anywhere, tests included. No network in tests (CI blocks sockets).** Open ONE PR to main; do not push to main. **At most 2 rounds.** **No flag, env, cap, price, Polar or host setting is turned on or changed by this PR:** the new flag `AVC_MONTHLY` ships off, and no Polar product exists yet.

Who: DOM Architect, via Gavriel. Builds on main (`ai-visibility-check/`, engine in `engine/aivis`), which already has TRACK (#285), FINDING (#289), r3 (#291), GEMINI-MEMORY (#293, `AIVIS_GEMINI_MODE`) and COST-1 (#295: `AIVIS_ROUNDS`, `AIVIS_PROMPTS`, `AIVIS_CONFIRM_MAX`, the measured price table in `engine/aivis/config.py`).

## Order of work and the dependency on part A (read first)

1. Done and merged: TRACK, FINDING, r3, GEMINI-MEMORY, COST-1.
2. **FREEMIUM part A** (`docs/requests/CR-avc-freemium-a-2026-12-08.md`, the free teaser and email gate) is **not opened yet**; Gavriel holds it.
3. **B1 (this issue) does not need A's code to work.** It does not touch the gate, the teaser or `app.js`. It touches `_process_paid` in `site/server.py`, `README.md` and the `/health` pin, which A's "TRACK follow-up 3" (count a held agency bundle once) also edits. **Open B1 after A has merged**, so nobody rebases `_process_paid`. If Gavriel opens B1 first, A is rebased instead, inside its own 2 rounds. Neither part may change the other's behaviour; the flags are independent (`AVC_FREEMIUM_UI` and `AVC_MONTHLY`).
4. **B2** (the trend page, the public monthly card, the wording, the call to action after the email gate) **needs A and B1 merged**. It is a separate issue, opened last.
5. Nothing is public until A, B1 and B2 are merged **and** Dvir says yes to the go-live list at the end.

## Why

The $149 report is a one-time sale. A $29 monthly re-check gives a repeating payment and a trend, at a cost of about $3 a run, so each month's cost is tied to that month's payment. A payment buys exactly one run; no payment, no run. That is also how cancelling works: it needs no code on our side to stop spending.

## Cost and margin at $29 (the numbers this contract is built on)

Source: `engine/aivis/config.py` on main `af0f2a04` (`PAID_COST_PER_CALL`, `GEMINI_MEMORY_COST_PER_CALL`, `project_cost`), run on the box on 8 Dec 2026. Per call: OpenAI $0.0751, Claude $0.0511, Gemini grounded $0.1217, **Gemini memory $0.0183 (a ceiling, not yet measured)**. The light run is 20 answers per engine (`TIERS["lean"] = (20, 1)`; `tier()` never changes it, `AIVIS_ROUNDS` and `AIVIS_PROMPTS` do not apply to it).

| Light run, 20 x 1 x 3 engines | API cost | Source |
|---|---|---|
| **Gemini memory (`AIVIS_GEMINI_MODE=memory`), table prices** | **$2.89** | `project_cost`: 20 x (0.0751 + 0.0183 + 0.0511) |
| Same, with r3's larger Claude call (about $0.0579) and 2 Claude retries (10% of 20, about $0.07 each) | **$3.17** | `avc-cost-cut-plan.md`, "after r3" |
| Gemini grounded (today's default, no switch) | $4.96 | `project_cost`, the same formula |

Polar's fee (read from Polar's fees page, 8 Dec 2026; which rate our organisation is on is **not known**): **Starter 5% + 50 cents = $1.95** on $29; **Early Member 4% + 40 cents + 0.5% on subscription payments = $1.71** (1.705). Cards issued outside the US add 1.5% (+$0.44). Fees are not returned on a refund.

| Margin per month at $29 (API cost and Polar fee only; no hosting, no support time) | Starter ($1.95) | Early Member ($1.71) |
|---|---|---|
| **Memory Gemini, $2.89** | **$24.16 (83%)** | **$24.41 (84%)** |
| Memory Gemini with r3 and retries, $3.17 | $23.88 (82%) | $24.13 (83%) |
| Grounded Gemini, $4.96 (fallback) | $22.09 (76%) | $22.34 (77%) |

Same rows with a non-US card: $23.73 / $23.97 (memory), $23.45 / $23.69 (r3 and retries), $21.66 / $21.90 (grounded). A subscriber who is refunded after the run costs us the run and the fee: about **-$4.84 to -$5.12** at $2.89 to $3.17 (Starter), so the refund rule matters more than the run cost.

The light run is under the hold line at every cap in use: hold = cap x `AIVIS_HOLD_RATIO` (0.85): $5.10 at a $6 cap, $14.45 at $17, $15.30 at the code default $18. Even grounded ($4.96) it passes at $6. The hold logic still applies as for any order (section 3).

## Decisions already made (do not change)

1. Price **$29 a month**; the light re-check; **one run per paid payment**; refunded or unpaid month, no run (Dvir, 8 Dec 14:43).
2. **No account or product change by us.** We do not create, edit or call the Polar product, subscription or portal. The code only reads two settings (below) and answers the webhook. Dvir or Gavriel create the Polar product later, with Dvir's yes.
3. **Default off.** `AVC_MONTHLY` unset or anything but `1` = byte-identical to main (section 9).
4. The monthly run is **an ordinary paid order** for the cap and hold logic: it goes through `delivery.run_job`, `aivis.jobs.build_report`, `hold_message`, `order_cap_usd()` and `AIVIS_HOLD_RATIO` unchanged. Nothing bypasses them and nothing new calls an engine.
5. **The findings budget is untouched:** `AVC_FINDINGS_MONTHLY_USD` stays default **4.00** (`free_config.DEFAULT_FINDINGS_MONTHLY_USD`), `AVC_FINDINGS_DAILY_MAX` 25, the free caps ($10 Gemini, $5 OpenAI) and the $1 floor stay as they are. Monthly runs use the **paid** engines through the paid pipeline and never touch `free_caps`, `free_config` or `findings/lane/`.
6. No mailer, no new dependency, no Polar API call from AVC, no customer login.
7. AVC does not store a name, a phone, a card or the Polar customer id. It stores what the intake form already stores plus the Polar subscription id.

## What exists today (build on it; names are on main `af0f2a04`)

- **Payments:** `site/server.py` `handle_polar` -> `claim_event` -> `run_event` -> `process_paid` -> `_process_paid`. Idempotency today: a create-only `purchases/<Polar order id>.json`, a create-only `consumed/<ref>.json` (one payment, one order), the webhook-id claim in `events/`. `kind = "renewal" if billing_reason == "subscription_cycle" else "paid_order"` already feeds TRACK's counters.
- **Products:** `site/products.py`: static `PRODUCTS`, `AUTORUN_TYPES`, `TYPES`, `check_payment` (accepts `billing_reason == "purchase"` only, amount at least `price_usd x 100` using the lowest of `net_amount`, `total_amount`, `amount`). The agency bundles are the model for an env-driven product: `AIVIS_AGENCY_PRODUCT_<N>` (UUID, validated), `AIVIS_AGENCY_LINK_<N>` (a `https://buy.polar.sh/polar_cl_...` URL, validated), `agency_info()`, `agency_pay_links()`, and `/go/<key>` already reads `{**visible_pay_links(), **agency_pay_links()}`.
- **Runs:** `delivery.on_paid` -> `enqueue` -> `run_job`; held orders and `GATE` / `SETTLE` hooks (`delivery.GATE`, `delivery.SETTLE`, installed by `agency.install`: a daily spend ledger `agency_spend/<day>.json` that reserves the estimate at gate time and settles to the real spend). `resume_orders` re-queues queued orders every 10 minutes and calls `GATE`. **Agency bundle run orders are `order_type: "base"` plus a `bundle_id` field, `plan: "check"`, `paid: True`, `paid_ref: <ref>-<n>`** (`agency.py` around line 469); `delivery.refund_base_order` skips orders that have a `bundle_id`. The same shape is the recommended one here (below).
- **Refund:** `run_event` calls `delivery.refund_base_order` first, then `agency.handle_refund`.
- **Intake:** `new_order` and `find_intake` match a payment to the buyer's intake form (typed payment reference, metadata order id, or the only eligible intake for the same email) and `pay_report` marks it paid and starts delivery. `email_key(email)` is the first 32 hex characters of a SHA-256 of the lower-case email.
- **Polar's payloads** (docs read 8 Dec 2026, `polar.sh/docs/integrate/webhooks/events`): `order.paid` carries `billing_reason` (`purchase`, `subscription_create`, `subscription_cycle`, `subscription_update`, `subscription_meter_cycle`), `subscription_id`, `metadata.reference_id`. `subscription.canceled` only **schedules** the end (`cancel_at_period_end: true`; access continues); `subscription.revoked` is the real end; `subscription.uncanceled` undoes a scheduled cancel; `subscription.past_due` is a failed renewal payment; delivery order is not guaranteed. Read fields tolerantly: a missing field never raises.

## Build, PART B1 (flag `AVC_MONTHLY`, default off)

Exactly `1` turns it on; anything else or unset is off, read at request time. Off: section 9.

### 1. The product comes from the environment (no invented ids)

- `products.MONTHLY_PRICE_USD = 29` (one constant; the only place the number lives; the README and the page text read it).
- `AIVIS_MONTHLY_PRODUCT`: a Polar product UUID (same validation as the agency ids; a value equal to a `PRODUCTS` id or an agency id is ignored and only its count is logged). `AIVIS_MONTHLY_LINK`: a `https://buy.polar.sh/polar_cl_...` URL (same regex as the agency links). `monthly_info(product_id)` -> the product dict only when the flag is on and the id matches; `monthly_pay_links()` -> `{"payLinkMonthly": url}` only with the flag on and a valid link.
- `/go/payLinkMonthly` redirects to that link with `reference_id` like the other keys (add `monthly_pay_links()` to the map `_go` reads). No page shows it in B1 (B2 does). TRACK's `checkout_click` counts it as for any key.
- **Do not edit the constants `PRODUCTS`, `AUTORUN_TYPES` or `TYPES`.** Where code asks "is this an autorun type" or "a known type" for an order or a purchase record, add small functions (for example `products.autorun_types()` and `products.known_types()`) that return the constant plus `monthly` only while the flag is on, and use them at the call sites (`delivery.py` lines 305, 393, 415, 556, 596; `server.py` lines 832, 1093, 1098, 1104; `notify_event` ptype). A test pins the three constants as they are on main.
- `check_payment` for the monthly product: `billing_reason` must be `subscription_create` or `subscription_cycle` (never `purchase`, `subscription_update` or `subscription_meter_cycle`), the paid amount (same lowest-of-three rule) at least `MONTHLY_PRICE_USD x 100`, and `subscription_id` present and valid. Anything else is **held** with a plain reason, exactly like a bad base payment (alert, nothing run). A free trial, a 100% discount or a lower amount is therefore held. The other products still require `purchase`.

### 2. One payment, one run: subscription records and cycle orders

- **Subscription record** (private store, create-only first write): `subscriptions/<Polar subscription id>.json`: `sub_id`, `status` (`active` | `ended`), `cancel_at_period_end`, `ends_at`, `past_due`, `state_at` (the payload's `modified_at` or the event time), `profile` (`business`, `city`, `niche`, `website`, `email_key`; never the plain email), `token` (22 random URL-safe characters, for the subscriber page, section 6), `cycles` (a list of `{ref, order_id, n, billing_reason, paid_at, state}`), `contact_optout_at`, `created_at`. The plain email stays only where the intake order record already keeps it today.
- **Cycle 1 (`subscription_create`).** Match the buyer's intake exactly as today (`find_intake`, typed reference, metadata order id, the only eligible intake for the email; `consume` is create-only). The matched intake order **becomes cycle 1**: set `plan: "lean"`, `subscription_id`, `cycle: 1`, then `pay_report` -> `on_paid`. Copy the intake's business, city, niche, website and `email_key` into `profile`. No intake yet: the same "UNMATCHED payment, the report waits for the intake form" alert as today and the same late match when the intake arrives (`new_order`); a late match must also set `plan: "lean"` and the subscription fields.
- **Cycle 2 and later (`subscription_cycle`).** No intake is needed: create **one new order** from `profile` (a new order id and a new token, `plan: "lean"`, `order_type: "base"`, `paid: True`, `paid_ref: <Polar order id>`, `paid_at`, `subscription_id`, `cycle: n`, the buyer's email from the first cycle's order record so a future mailer can use it) and start delivery with `delivery.on_paid`. The order id is **derived from the Polar order id** (for example `ORD-<yymmdd>-<6 hex of a SHA-256 of the ref>`), written create-only, and `consumed/<ref>.json` holds it, so a retry after a crash between two steps finds the same order and never makes a second one. A cycle payment for a subscription **with no profile yet** (cycle 1 never matched): one alert, no run, left for an operator; automatic matching of that case is out of scope.
- **Idempotency:** a replayed or second-delivered `order.paid` for the same Polar order id never makes a second order or a second run (the existing create-only `purchases/<ref>.json` and `consumed/<ref>.json`, plus the order id above). Test it with a replay after each step.
- Each cycle order is **not** a base order for refunds: `delivery.refund_base_order` must skip orders that have a `subscription_id`, like it skips `bundle_id`.
- The run is `lean`: 20 x 1 x the three paid engines; the pilot, the blank-answer rules, the retry limits and the PARTIAL path are the ones every paid order has.

### 3. The cap and hold logic apply unchanged

- The cycle order goes through `run_job` with `build_report(..., cap - spent, ...)`: `order_cap_usd()`, the per-order spend stop, `MAX_ATTEMPTS`, `hold_message` (projection over `hold_ratio x cap` = held, no call, one alert) and `resume_orders` behave as for every paid order. No second cap, no skip of the pilot.
- Test with fakes: the light run projects exactly `config.project_cost(PAID_ENGINES, 20, 1)` (**$2.89 with `AIVIS_GEMINI_MODE=memory`, $4.96 grounded**; assert against the formula and the table, not a hard-coded sum); at `AIVIS_ORDER_CAP_USD=6` it is not held; at `AIVIS_ORDER_CAP_USD=3` (hold line $2.55) the memory projection is held with no provider call and the order stays `queued` with the hold note; `AIVIS_ROUNDS=adaptive` and `AIVIS_PROMPTS=24` do not change a monthly run (still 20 x 1, no confirmation round).

### 4. The monthly-plan ceiling (new, a dollar number for monthly runs only)

- `AIVIS_MONTHLY_PLAN_CAP_USD`: a positive number of dollars per UTC calendar month for the **measured spend of monthly-plan runs** (orders with a `subscription_id`). **Unset, not a number or at most 0: monthly runs wait** (never run) with the plain note "waiting: monthly limit not set". Reached: the next run waits with "waiting: monthly limit reached". Waiting is not failing: the order stays `queued`, nothing is called, and it starts by itself when the number is raised or the next month starts.
- Implement it as a **gate and settle pair** like `agency.gate` / `agency.settle`: a ledger `monthly_spend/<YYYY-MM>.json` (`orders: {order id: usd}`), reserve `estimate_cost(order)` (the `lean` projection) at gate time, one reservation per order (a retry or a resume of the same order passes), replace it with the real `spent_usd` at settle (ready, or failed for good). **Chain, do not replace:** `delivery.GATE` and `SETTLE` already belong to the agency; install the monthly pair in front of or behind them so that both work in either install order (a test installs them both ways). The monthly gate answers `""` for any order without a `subscription_id`, so agency and ordinary orders are untouched.
- The `$149` check and its cap are not limited by this ceiling.
- Alerts: one operator alert per order for each waiting note (the existing `set_status` queued-with-note alert; a note that does not change alerts once), and **one alert per month when the ledger reaches 80% of the ceiling** (a create-only marker). Numbers and order ids only.
- `/health` booleans (section 8) show whether a run could start.

### 5. Cancel and refund (what the webhook does, and what it never does)

- Cancel is **no code on our side to stop spending**: a cancelled or unpaid subscription produces no `order.paid`, so no run. The subscriber cancels in Polar's customer portal.
- Add the events `subscription.canceled`, `subscription.uncanceled`, `subscription.revoked`, `subscription.past_due` and `subscription.active` (only while the flag is on; with it off they stay `{"status": "ignored"}` as today). `claim_event` keeps their payload for retry like `order.paid`. Effects, on the subscription record only:
  - `canceled`: `cancel_at_period_end = true`, `ends_at` from the payload if present. `uncanceled`: clears both.
  - `revoked`: `status = "ended"`, `ended_at`. `past_due`: `past_due = true`. `active`: `past_due = false`.
  - **A subscription event never starts, stops or deletes a run, never refunds, and never calls Polar.** A paid `order.paid` that arrives after `revoked` (out-of-order delivery) is still a real payment and still runs; it is flagged in the alert text.
  - Any arrival order gives the same final state: an older event never overwrites a newer one (compare the payload's `modified_at` with `state_at` when both exist); a replay changes nothing; an event for a subscription with no record creates a minimal record (create-only) that the first payment later fills.
  - An unknown or malformed `subscription_id` is ignored with one log line (no value).
- **`order.refunded` for a monthly payment:** the cycle's order is marked `refunded` (the same words and result as a refunded base order: no re-run, report no longer shown, `set_status` never moves it), the cycle's `state` becomes `refunded`, one alert, `notify_event("refunded", ptype="monthly")`. A refund that arrives before the order exists marks `purchases/<ref>.json` `status: "refunded"` so a later intake never uses it (the matching code already skips records that are not `ok`). **A refund does not cancel the subscription** and AVC cannot: Dvir or Gavriel cancels in Polar. Spend already made stays in the monthly ledger. A replay changes nothing.

### 6. The subscriber page, cancel link and unsubscribe (flag on only)

- `GET /sub/<token>`: `noindex`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`; an unknown or malformed token is 404 (constant-time compare). It shows: the plan state in plain words (active; "ends on <date>, no further payment"; ended; "payment failed, update your payment method in Polar"); the cycles, newest first (date, state, and a link to that cycle's `/r/<cycle token>` when its state is `ready`; never a link for held, running, failed or refunded); the cancel link; the unsubscribe form. All values HTML-escaped. It shows no email, no names from AI answers and no spend numbers.
- **Cancel link:** `AIVIS_MONTHLY_PORTAL_URL`, optional, only if it is an `https://` URL on `polar.sh` or a `*.polar.sh` host (anything else: not shown, and the page says "Cancel from the link in your Polar receipt"). Nothing else about the portal is assumed.
- **Unsubscribe (stop emails about this plan):** `GET /sub/<token>/unsubscribe` shows a confirm button and changes nothing (mail scanners open links); `POST /sub/<token>/unsubscribe` sets `contact_optout_at` (also accepts the one-click body `List-Unsubscribe=One-Click`); effective at once. Effect: `delivery.send_buyer_email` skips any order that has a `subscription_id` whose subscription has `contact_optout_at` (a monthly "report ready" email is then not sent; the report stays on its page). The page says plainly: **this does not cancel the plan; cancelling stops the next payment.** AVC sends no email today (`MAILER` is a no-op); the stored flag is what any future sender must check, and the README says so. No new email address list is exposed by any route.
- The status page of the buyer's first order (`/status/<token>`) shows a link "Your monthly plan page" to `/sub/<token>` when the order has a `subscription_id`. Each cycle's own status page works as today.
- Proposed page wording (public text, behind the flag, goes live only with Dvir's yes): "Your monthly plan: one light AI visibility re-check each month, $29 a month. Cancel any time: cancelling stops the next payment and this month's report stays." Keep it in one place so B2 and Dvir can change it.

### 7. Privacy, retention and abuse

- Stored (all private store): the Polar subscription id, the profile fields above, `email_key` (hash), the page token, cycle refs and states, the opt-out time. No IP, no user agent, no cookie, no Polar customer id, no card data, no names from AI answers (those stay in the order's report as today).
- `/sub/<token>` is read-only except the unsubscribe POST; the token has 22 random characters; at most 30 requests a minute per client address for `/sub/` (in memory, the address is not stored; over it, 429).
- A subscription record is kept like orders are today; no new deletion rule in this PR (B2 words the retention line in the privacy page).

### 8. Health and README

- `/health` gains two booleans: `monthly` (flag on) and `monthly_ready` (flag on, a valid product id, a valid link and a valid ceiling). Booleans only. Update the pinned key set in `tests/test_round2_customer_path.py` and list it in the PR (TRACK and FINDING did the same).
- README: a "Monthly plan" section: the flag, the four settings (`AVC_MONTHLY`, `AIVIS_MONTHLY_PRODUCT`, `AIVIS_MONTHLY_LINK`, `AIVIS_MONTHLY_PLAN_CAP_USD`, plus optional `AIVIS_MONTHLY_PORTAL_URL`), one payment one run, the ceiling and what "waiting" means, cancel (no payment, no run), the Polar events to deliver, refunds, the opt-out flag, the cost and margin numbers above with their source, and "turning the flag off while subscribers exist makes their next payments **unknown-product held** (an alert each) until it is turned on again".

### 9. Flag off means byte-identical

With `AVC_MONTHLY` unset: every page, script, asset and API answer is byte-identical to main (except the two new `/health` booleans, `false`); `/sub/...` and `/go/payLinkMonthly` answer 404; a subscription payload for any product is handled exactly as on main (an unknown product is alerted and held); subscription events are `ignored`; `products.PRODUCTS`, `AUTORUN_TYPES` and `TYPES` are as on main; no gate is installed; nothing is written to the store. Test it by serving the same pages and replaying the same webhook bodies against the main behaviour.

## Acceptance (B1)

1. Flag off: section 9; a subscription `order.paid` for a made-up product is held as unknown, exactly as on main.
2. Flag on, product id and link set (test-only ids): `check_payment` accepts `subscription_create` and `subscription_cycle` at $29 or more with a subscription id; holds `purchase`, `subscription_update`, a lower amount, a missing amount and a missing subscription id; the other products still require `purchase`.
3. A `subscription_create` with a matching intake runs **one** `lean` order (20 x 1 x 3 engines, through the fake job); a replay of the same event, of the same body with a new webhook id, and a crash-resume at each step make no second order and no second run.
4. A `subscription_cycle` for a subscription with a profile makes one new order and one run with no intake; the subscription lists both cycles; a replay changes nothing; with no profile it alerts once and runs nothing.
5. Cap and hold: projection equals `config.project_cost(PAID_ENGINES, 20, 1)`; not held at a $6 cap; held at a $3 cap with no provider call; `AIVIS_ROUNDS` and `AIVIS_PROMPTS` change nothing for it.
6. Ceiling: unset, invalid or 0 -> the run waits (`queued`, note, no call, one alert); a number that fits runs it; a run that would pass the number waits; the next UTC month releases it; settle replaces the reservation with the real spend; a retry of one order reserves once; the 80% alert fires once a month; agency orders and the $149 check are unaffected; agency and monthly gates both work in either install order.
7. Events: `canceled` -> `cancel_at_period_end`; `uncanceled` clears it; `revoked` -> ended; `past_due` and `active` toggle; out-of-order and replayed events give the same final state; none of them starts or stops a run; a payment after `revoked` still runs and says so in the alert.
8. Refund: `order.refunded` marks that cycle's order refunded (not re-run, not shown), keeps the subscription, alerts once; a refund before the order exists blocks a later intake from using it; replay changes nothing; a base order refund still works as on main.
9. `/sub/<token>`: 404 for unknown and malformed tokens and with the flag off; escapes values; links only `ready` cycles; no email, spend or AI names on it; `noindex`, `no-store`, `no-referrer`; the cancel link renders only for a valid `polar.sh` URL; `GET .../unsubscribe` changes nothing; `POST` (and the one-click body) sets `contact_optout_at`; `send_buyer_email` then skips that subscription's orders (test with a fake `MAILER`); the 31st request in a minute is 429.
10. `/status/<token>` of a monthly first order links to `/sub/<token>`.
11. **Budgets untouched:** `free_config.DEFAULT_FINDINGS_MONTHLY_USD == 4.00`, `findings_monthly_usd()` is `4.0` with the env unset, `AVC_FINDINGS_DAILY_MAX` default 25, the free caps and `FINDINGS_FLOOR_USD` are unchanged; after a full monthly test run `free_caps.LEDGER` and `findings/lane/` are as before; the new module imports nothing from `free_caps`, `free_config` or `findings`.
12. **No engine call in any test:** every run uses a fake `build_report` or fake providers; `socket` is blocked (CI); a test fails if a real provider class is built.
13. TRACK: `paid_order` counts a `subscription_create` and `renewal` a `subscription_cycle` once each (the existing path), also when `/go/payLinkMonthly?ref=...` carried the tag into `metadata.reference_id`.
14. `/health` shows `monthly` and `monthly_ready` as booleans only.

## Tests (no network, injected clock, fakes only)

New: `ai-visibility-check/tests/test_monthly_payment.py`, `test_monthly_cycles.py`, `test_monthly_cap.py`, `test_monthly_events.py`, `test_monthly_page.py`, `test_monthly_off.py`, base `tests/monthly_base.py` (build it on `agency_base.py`: the `fake_engine` patch of `aivis.jobs.build_report`, `paid_body`, test-only product ids set through the environment); and `engine/tests/test_monthly_projection.py` (the lean projection against the table in memory and grounded mode, the hold lines at caps 3, 6, 17 and 18). Update and list in the PR any existing pin that changes (`test_round2_customer_path.py` health keys; any wording or price pin that reads `products`). Both test folders green (`ai-visibility-check/tests`, `ai-visibility-check/engine/tests`), ruff clean.

## Keep

No change to `AIVIS_ORDER_CAP_USD`, `AIVIS_HOLD_RATIO`, `AIVIS_AUTORUN`, `AIVIS_ALLOW_PAID`, `mode.env`, any cap, any price, `PAID_COST_PER_CALL`, the free-check path, FINDING or TRACK behaviour with their flags as they are. `refunds.html`, `terms.html`, the FAQ, `privacy.html`, `reserve.html`, `index.html`, `more.html` and `app.js` are **not** edited in B1. No mailer. No new dependency.

## Out of scope (B1)

The trend and confidence-interval view, the public monthly card and pricing block, the call to action after the email gate, refund/terms/FAQ/privacy/`/reserve` wording (all B2); creating or editing anything in Polar; calling Polar's API; sending any email; a customer login; annual plans, coupons, trials; matching a cycle payment that arrives before any intake; the answer pool (COST part 2); any change to FREEMIUM A.

## Before going live (not part of this PR; owner and operator steps, Dvir's yes first)

- **Polar** (Dvir or Gavriel, with Dvir's yes): create the monthly product at $29 a month, no trial, no discount code, cancel anytime; success URL to the thanks page; add `subscription.canceled`, `subscription.uncanceled`, `subscription.revoked`, `subscription.past_due` and `subscription.active` to the webhook endpoint (it delivers `order.paid` and `order.refunded` today). Fee tier: check which one the organisation is on.
- **Host settings** (Gavriel): `AVC_MONTHLY=1`, `AIVIS_MONTHLY_PRODUCT`, `AIVIS_MONTHLY_LINK`, `AIVIS_MONTHLY_PLAN_CAP_USD` (Dvir's number; see below), optional `AIVIS_MONTHLY_PORTAL_URL`; the paid runner already on; **`AIVIS_GEMINI_MODE=memory` recommended** (margin and Google's terms: a grounded Gemini run would be $4.96 and stores Google-grounded names).
- **Ceiling suggestion:** $30 a month is about 9 to 10 subscriber-months at $2.89 to $3.17 each; every added subscriber needs about $3.20 more headroom, or runs wait.
- **First real test:** one real $29 subscription by us, then a refund: costs about $5 net (the run, and the Polar fee that is not returned). Dvir's yes first.
- Public wording (B2 and the page text above): the monthly refund rule, terms, privacy and cancel wording. Dvir's text.

## PR description must include

Local test counts for both test folders, ruff result, the list of new and changed routes (`/sub/<token>`, `/sub/<token>/unsubscribe`, `/go/payLinkMonthly`, the five subscription events), the list of changed pins, a statement that with `AVC_MONTHLY` unset the served pages and webhook handling are byte-identical to main (name the test), the exact order in which agency and monthly gates are chained, and the lean projection numbers (memory and grounded) the tests assert.

---

# PART B2 (not this issue; opened after A and B1 have merged)

Scope only, to be written into its own contract then: (1) a trend and confidence-interval view on `/sub/<token>`: each month's score with its interval, the previous months, and the plain line "within normal variation" when two intervals overlap; only our own numbers are carried across months, never grounded text; with one repeat of 20 questions the interval is wide and the page must say so; (2) the public monthly card beside the $149 report (index, more, `app.js` `payHtml`, `config.js`), linked through `/go/payLinkMonthly` so TRACK counts it; (3) the call to action in A's unlocked result (needs `AVC_FREEMIUM_UI`); (4) wording: refunds (monthly rule), terms, FAQ, privacy (subscription id, opt-out, retention), the `/reserve` page aligned to the single $29 price, the intake form text for a monthly buyer; (5) the privacy and terms pins. Flag: still `AVC_MONTHLY`; the card appears only with the flag on **and** `monthly_ready`.

## DOM answer (8 Dec 2026)

Who builds: the `@claude` Action, from one issue that links this file (including this answer), as for TRACK, FINDING, r3, GEMINI-MEMORY and COST-1. DOM does not build it on `main`, so nobody builds it twice. **Open the B1 issue only after the FREEMIUM part A PR has merged** (the order this file asks for). B2 gets its own contract later.

No conflict with the founder rules: no domain money, no cap, price, flag, Polar or host setting changed, no Polar API call, no deploy, no mailer, no paid call in tests. AVC run spend and the new monthly ceiling are AVC running costs, not the $1,500 domain cap. Dvir set the $29 price (via Gavriel); turning the plan on later is his yes, listed under "Before going live". DOM re-ran the projection on main: `project_cost(PAID_ENGINES, 20, 1)` = **2.89** with `AIVIS_GEMINI_MODE=memory` and **4.958** grounded; hold lines $2.55 at a $3 cap and $5.10 at $6 hold and pass as section 3 says.

Four gaps, and DOM's resolution:
1. **Gate chaining needs a change in `agency.install`.** Today `agency.install` assigns `delivery.GATE = gate` and `delivery.SETTLE = settle`, so whichever installs last wins. "Both work in either install order" is only possible if both installers chain. Resolution: each installer wraps the hook it finds (`GATE` = mine, then the previous one; first non-empty note wins; `SETTLE` calls both) and marks its wrapper so a second install of the same module does not wrap twice. The agency's own behaviour is unchanged (its gate still answers `""` for non-bundle orders). Name the order in the PR.
2. **The cycle order id must not depend on the clock.** `ORD-<yymmdd>-...` from `now()` gives a different id when the retry after a crash lands on the next day. Take `yymmdd` from the Polar order's `created_at` in the payload (Asia/Jerusalem date, as other ids), else from the `purchases/<ref>.json` record's first write time; the 6 hex come from the ref only. The order id must keep the existing `ORD-\d{6}-[a-f0-9]{6}` shape (status and metadata lookups match it).
3. **Settle across the month end.** A run reserved on the last day of a month may settle on the 1st. Like `agency.settle` (today and yesterday), the monthly settle looks in the current and the previous month's ledger and settles where the reservation is; it never moves spend between months.
4. **An opted-out skip is not a failed send.** `send_buyer_email` alerts when a send cannot happen. A skip because of `contact_optout_at` is a choice, not a failure: no alert, `buyer_emailed` stays unset, and the order record gets `buyer_email_skipped: "optout"`.

Waiting for Dvir, each a separate yes, none now: the Polar product and webhook events, the host settings and the ceiling number, the first real $29 subscription and refund (about $5 net), and the public wording in B2.
