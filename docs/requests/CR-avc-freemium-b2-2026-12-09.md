Status: done

# CR-avc-freemium-b2-2026-12-09: AVC monthly plan part B2, the contract the $29 plan needs before it can go live (CR-AVC-FREEMIUM-B2)

Status: contract for Claude. Part B2 of `docs/requests/CR-avc-freemium-b-2026-12-08.md` (B1 is merged: PR #300, squash `52d00377`, flag `AVC_MONTHLY`). Code, tests and copy only. **No deploy. No paid engine call anywhere, tests included. No live Polar call. No network in tests (CI blocks sockets). No new secret. No Polar product is created. No spend.** Open ONE PR to main; do not push to main. **At most 2 rounds.** **No flag, env, cap, price, Polar or host setting is turned on or changed by this PR.** Everything new is behind `AVC_MONTHLY` (off by default, exactly `1`), and with it off the site is byte-identical to main except the one intended change named in "Flag off" below. The one new setting, `AIVIS_MONTHLY_EFFECTIVE`, ships unset.

Who: DOM Architect, via Gavriel. Builds on main `03ec4916` (`ai-visibility-check/`, engine in `engine/aivis`). Written 9 Dec 2026.

## Order of work (read first)

1. Merged already: TRACK-INTERNAL (#308), COST-2 (#315), FREEMIUM A (#297), B1 (#300).
2. **CR-LEGAL-LINKS-GHL (#304)** is being built. It adds `legal_links.py` and a 3-line hook in `do_GET`, and edits `ghl-app/legal.py`. It shares no code with this CR. B2 may be built in parallel with it. B2's pages link to `/terms.html`, `/refunds.html`, `/privacy.html` (the `.html` form), so nothing here waits for the short URLs.
3. **CR-AVC-COPY-LEFTOVERS (`docs/requests/CR-avc-copy-leftovers-2026-12-08.md`) must be merged before this issue is opened.** It is not opened yet and another worker may still edit it; do not edit that file, only read it. B2 builds on four of its items and both CRs edit `server.py` `render_page`, `monthly.py`, `terms.html`, `refunds.html`, `privacy.html` and `README.md`:
   - **its B1** (`monthly._order_date` never reads the clock). **Not re-built here.** B2 adds only the pin test in acceptance L8.
   - **its B2** (refunds of monthly cycles while the flag is off). **Not re-built here.** B2 keeps its test green and **extends** the idea to payments and events (Part L). The sentence in copy-leftovers B2 "Nothing else of the monthly plan runs while the flag is off" is superseded by Part L of this CR.
   - **its C3** (the terms monthly sentence). B2 replaces C3's on-text with the final wording (Part W).
   - **its C5** (the guard test that every `render_page` swap anchor still exists in `refunds.html` / `privacy.html`). B2 adds its own anchors to that same guard. If C5's test is not on main when you start, stop and say so in the PR; do not invent a second guard.
4. **CR-AVC-GOLIVE (the go-live runbook, `CR-avc-golive-runbook-2026-12-08.md`) should open after B2 merges.** It pins today's behaviour "flag off: a subscription payment is alerted and held" (its U3.1) and writes G4's rollback text on that basis. Part L changes that behaviour for existing subscribers. If the runbook merged first, this PR must update its G4 pin test, its "Roll back" text and its settings table (the new `AIVIS_MONTHLY_EFFECTIVE`), and list that in the PR.
5. Nothing is public until Dvir says yes to the go-live list at the end. Dvir has no setup steps: Gavriel does every step.

## Why

B1 built the money path: a $29 payment buys one light re-check, the subscriber has a private page, cancelling stops the next payment. What is still missing before a stranger can be sold the plan: (1) the subscriber cannot see whether anything moved from month to month, which is the reason to pay again; (2) nothing on the site sells it; (3) the refund and cancel rules for a monthly payment are not written anywhere, and the support policy says "any refund for a monthly plan (no monthly refund rule is published)" goes to Dvir; (4) the terms still say the monthly plan "includes a done-for-you fix pack", which the product does not do; (5) switching the flag off after subscribers exist leaves paying customers with no report (B1 leftovers). Dvir's rule (9 Dec 21:29 IST): a revenue line counts only if bots build and run it with zero ongoing work from him, so every rule below must be carried out by code or by Gavriel's runbook, never by Dvir.

## Decisions already made (do not change)

1. $29 a month, one light re-check (`lean`: 20 questions x 1 round x 3 engines) per paid payment; refunded or unpaid month, no run (Dvir, 8 Dec 14:43). One constant: `products.MONTHLY_PRICE_USD`.
2. The B1 design stays: subscription record `subscriptions/<Polar subscription id>.json`, subscriber page `GET /sub/<token>`, cycle orders are ordinary paid base orders with `plan: "lean"` and a `subscription_id`, the ceiling `AIVIS_MONTHLY_PLAN_CAP_USD`, no Polar API call from AVC, no mailer, no customer login. B2 creates **no new stored file type** (the trend is computed from what B1 and the engine already store; Part T).
3. `AVC_FINDINGS_MONTHLY_USD` (4.00), the free caps and `FINDINGS_FLOOR_USD` are untouched. B2 code imports nothing from `free_caps`, `free_config` or `findings`.
4. A public sentence is written only if code backs it. Where a number appears in the wording it is read from the constant that the code uses (Part W). A wording or price change is Dvir's yes at go-live.
5. **Cancel and refund policy (DOM's proposal; each line is in Dvir's go-live yes):** (a) cancelling stops the next payment and the paid month stays; no part of a month is refunded after cancelling; (b) a month's payment is refunded in full if that month's re-check is not delivered within 5 business days after the payment, the same rule as the $149 report (`refunds.html` R1, R2), and not otherwise; (c) a refund covers that one payment and does not cancel the plan (AVC cannot cancel in Polar); (d) a cancel request by email is carried out by us, and a payment taken after a request we had not yet carried out is refunded. No cooling-off refund and no discretionary refund is drafted.

## What exists today (checked on main `03ec4916`; names are the contract)

- `site/monthly.py` (502 lines): `paid`, `_next_cycle` (builds the cycle order with `competitors: []`), `run` (only called while the flag is on), `subscription_event`, `refund`, the ceiling `gate` / `settle`, `status_link`, `sub_page`, `route`, `PLAN_TEXT`, `portal_url`, `ready()` (flag, product id, link, ceiling).
- `site/server.py`: `_process_paid` (`products.monthly_info` returns `None` while the flag is off, so a monthly payment is "UNKNOWN product", held); `run_event` line ~1044 calls `monthly.run` only `if products.monthly_on()`; `claim_event` keeps a subscription event's payload only while the flag is on; the `/sub/` route is 404 while the flag is off (~1764); `render_page` swaps text by byte anchors (`REFUND_SUBSTITUTE_*`, `freemium.privacy_page`, `track_page`); `maintenance_tick` runs the 10-minute steps; `_go` reads `{**visible_pay_links(), **agency_pay_links(), **monthly_pay_links()}`.
- `site/products.py`: `monthly_on`, `monthly_product_id`, `monthly_info` (None while off), `monthly_pay_links` (empty while off), `autorun_types()` and `known_types()` (add `monthly` only while on).
- The engine already writes `reports/<order id>/result.json` for every paid run (`jobs.build_report` -> `stored.to_dict`): `date`, `prompts` (`[text, intent]`), `score` (`score` 0-100, `total_answers`, `blank_answers`, `competitors`, `providers`: `provider`, `mode`, `answers`, `target_hits`, `rate`, `ci` = Wilson 95% range). The questions are deterministic (`prompts.generate_prompts`, seed 0, keyed on trade and city), so the same business gets the same 20 questions every month while the templates do not change. The report headline is "<name> scores N out of 100 for AI visibility in <city>".
- `delivery.open_refund_task(store, oid, reason)` (idempotent, sends nothing, never refunds, due date = 5 business days after the later of payment and intake) is opened today only when an order fails for good or is held for review. A cycle order that waits on the monthly ceiling never gets one.
- The answer pool (COST-2, `AIVIS_ANSWER_POOL_DIR`, off by default) reuses a stored answer to the same question for up to `AIVIS_POOL_DAYS` (default 7, up to 365). The key has no customer in it.
- `terms.html` says "The monthly plan repeats the same questions and includes a done-for-you fix pack as described on the site at the time you order." (not true of this product) and "The monthly plan renews until you cancel by email." `refunds.html` is written for the $149 report and the add-ons only. `more.html` says "Monthly plans: coming soon". `discovery.py` (`llms.txt`) says "monthly plans are coming soon". README says "Monthly plans never get an offer in the schema" (JSON-LD).
- `thanks.html` is the Polar success page and holds the intake form. Cycle 1 is the matched intake order; cycle 2 and later copy `profile` (business, city, niche, website, email_key) and use `competitors: []`.
- Support policy (`/workspace/company/support/support-policy.md`) section 5.7: a cancellation of the monthly plan is passed on "to be carried out"; section 7: "any refund for a monthly plan" goes to Dvir because no rule is published.

## Part L: the flag only gates new sign-ups and display (B1 leftover, extended)

Principle: **a customer who has paid is always served.** `AVC_MONTHLY` decides what is **sold and shown**. It never decides whether an existing subscription is processed. One helper in `monthly.py`: `known(store, sid)` is true when `subscriptions/<sid>.json` exists with a non-empty `profile.business` (cycle 1 was matched). Replace each B1 `monthly_on()` test that guards handling of an existing subscription with the rule in this table; every other `monthly_on()` stays.

| Thing | `AVC_MONTHLY=1` | flag off, `known(sid)` true | flag off, no subscription record |
|---|---|---|---|
| `subscription_create` payment (a new sign-up) | handled as B1 | **not served** (it is a new sign-up): held, no order, no run, one `MONTHLY PLAN OFF` alert (below) and `notify_event("held", ptype="monthly")`, when `AIVIS_MONTHLY_PRODUCT` is set and equals the payment's product; otherwise as main | same as the middle column |
| `subscription_cycle` payment of that subscription | handled as B1 (ceiling applies) | **handled as B1** (profile, one new order, one run through `run_job`, ceiling applies, cycle listed) | held as unknown, exactly as main |
| the five subscription events | applied | **applied to the existing record only**; no minimal record is created; payload kept for retry | `{"status": "ignored"}` as main |
| `order.refunded` of a monthly payment | handled (B1) | **handled** (copy-leftovers B2 does the cycle order; this CR keeps its test green and covers the "refund before the order exists" and replay cases too) | main path (`refund_base_order`, then agency) |
| `/sub/<token>`, `/sub/<token>/unsubscribe`, the status-page link to the plan page | served | **served** (a valid token only; any other token is 404) | 404 / no link |
| `/go/payLinkMonthly`, the public card, the wording, the `llms.txt` line, the thanks-page note | per Parts C and W | **hidden / 404** (display and sign-up) | hidden / 404 |
| ceiling gate, spend hold, `resume_orders`, the overdue refund task (Part R) | on | **on** | n/a |

- The alert for a held new sign-up while the flag is off: `MONTHLY PLAN OFF: Polar order <ref> is a $29 plan sign-up (subscription_create) but AVC_MONTHLY is off; nothing was run and no order was made. Refund it in Polar, or turn the plan on and match it by hand.` (the ref only, never an email.) It is sent once (the purchase record is create-only and marked `done`). A replay sends nothing more.
- `monthly_info(product_id)` stays `None` while the flag is off. Add `monthly.existing_info(store, d, product_id)`: the same product dict when the flag is off, `AIVIS_MONTHLY_PRODUCT` is set and equals `product_id`, `billing_reason` is `subscription_cycle` and `known(store, subscription_id)`. `_process_paid` uses `info = products.PRODUCTS.get(..) or products.monthly_info(..) or monthly.existing_info(..)`. If `AIVIS_MONTHLY_PRODUCT` is unset the payment is held as unknown (the setting is the only link between a Polar product and ours); the README says "turn off `AVC_MONTHLY` only; leave the other monthly settings in place".
- `autorun_types()` and `known_types()` are consulted for purchase records that already exist, and a `monthly` record exists only if the flag was on once. They return the monthly type **whatever the flag**, so a first payment whose intake arrives after the flag was turned off still matches (`new_order` / `attach_late`). A test pins that the three constants `PRODUCTS`, `AUTORUN_TYPES`, `TYPES` are still as on main.
- `run_event`: call `monthly.run` when the flag is on, **or** when the event is an `order.refunded`, **or** when it is a subscription event whose subscription is `known`. `claim_event` keeps the payload of such an event. A subscription event for an unknown subscription with the flag off writes nothing beyond the claim main already writes.
- **The clock fallback (`_order_date`)** is copy-leftovers B1. This CR does not touch it (acceptance L8 pins it).
- **Competitors are carried to every cycle (new, found in review).** The intake form lets the buyer list up to 5 competitors; the matched order becomes cycle 1 and tracks them by name, but `_next_cycle` makes later cycles with `competitors: []`, so month 2 would not track what month 1 did and the trend would compare different reports. Add `competitors` (up to 5 strings, each stripped, at most 120 characters, the intake form's own cleaning) to `profile` when cycle 1 is matched (`attach` / `add_cycle`), and copy them into each cycle order. A record without the key means `[]`. The privacy text names them (Part W).

## Part T: the trend on the subscriber page

Same private link as B1: the trend is a section of `GET /sub/<token>` (one link, one token, same headers: `noindex`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, 404 for an unknown token, 30 requests a minute per address). No new route, no new token, no new stored object. New module `site/monthly_trend.py` (pure functions, no network, no engine import except the constant `TIERS["lean"]`).

**Data.** For each cycle of the subscription whose order is `ready` (not `refunded`, not `failed`, not queued, running or held) read `reports/<order id>/result.json` with `store.get_text` and keep only numbers: `date`, `score.score`, per provider `provider`, `mode`, `answers`, `target_hits`, `ci`; a hash of the prompt texts (SHA-256 of the sorted texts, first 12 hex); `score.blank_answers`; the order's `partial` flag; for "other businesses" only a set of short hashes (first 8 hex of SHA-256 of the lower-cased name) of the names in `score.competitors`. **The page never prints, and nothing ever stores, a business name taken from an AI answer** (the names stay in each month's own report, which the page links to). Memoise the parsed numbers in memory per order id (a ready order's result does not change; at most 500 entries, then clear) so a second view makes no store read. A missing, empty or invalid `result.json`, or a missing key, makes that month a row "numbers not available" and never an error: the page answers 200.

**Shown, in this order, under the plan state and above the cycle list** (heading "How your score moved"):
1. **No finished re-check yet:** "Your first re-check is not finished yet. The first numbers will appear here when it is."
2. **One finished month:** "This is your starting point. The next re-check will show what changed." and that month's numbers.
3. **Two or more:** one table, newest first (at most 12 rows, then "and N earlier months"): date, "Score N out of 100" (the number in that month's report), and per assistant "named in X of Y answers (range A% to B%)" (the stored `ci`, rounded to whole percent), plus the link to that month's report (the same `ready`-only link B1 shows). A small bar per month from the score (plain HTML, no script).
4. **What changed since last month** (only against the previous finished month, only when the two are comparable, per assistant): with `lo` and `hi` the stored range, **higher** when `lo_now > hi_prev`, **lower** when `hi_now < lo_prev`, otherwise **within normal variation**. Words: "ChatGPT: named more often than last month (the ranges do not overlap)." / "...less often..." / "ChatGPT: within normal variation." Then one summary line: if no assistant moved beyond normal variation: "Nothing changed beyond normal variation this month." Add the count line: "Other businesses named: N this month, M last month; K are new and J no longer appear." (counts from the hash sets; "the names are in each report").
5. **Two plain caveats, always shown with a comparison:** "Each re-check asks 20 questions once per assistant, so the ranges are wide. A change inside the range is not proof that anything changed." and "AI answers change from one ask to the next; this is a measurement, not a ranking and not a prediction."
6. **Not comparable** (no verdict, one reason line, in this priority): the previous month is partial or this one is ("one of these months stopped early because of the spending limit"); the set of assistants differs; an assistant's `mode` differs ("<assistant> was answered with web search one month and from the model's memory the other"); the questions differ ("the 20 questions changed, so the two months are not directly comparable"). Numbers of both months are still listed.

**What the page never shows:** an email, a business name from an AI answer, a spend number, a cost, the engine model ids, the prompts' text. All values are HTML-escaped; a test feeds a `result.json` whose competitor names are `Acme Dental` and `<script>alert(1)</script>` and asserts neither appears in the page.

**Pool guard (new, found in review).** With `AIVIS_ANSWER_POOL_DIR` set and `AIVIS_POOL_DAYS` large (up to 365), a monthly re-check could be served last month's own stored answer to the same question: a trend of zero change that is not a measurement. In `engine/aivis/order.py`, where the pool is built (`Pool.from_env`, ~line 719), an order whose `plan` is `lean` uses `min(config.pool_days(), 14)` days (a named constant `LEAN_POOL_MAX_DAYS = 14`). Every other plan is unchanged. Test in `engine/tests/test_monthly_pool.py`: with `AIVIS_POOL_DAYS=365` and a pool entry 30 days old, a `lean` order asks the fake provider again and a `check` order still reuses it; a 10-day-old entry is reused by both.

## Part C: the public monthly card

A new function `monthly.public_on()`: `ready()` (B1: flag, product id, link, ceiling) **and** a valid `AIVIS_MONTHLY_EFFECTIVE` **and** `delivery.autorun_state() == "on"` (a customer who pays must get a run). `/health` gains the boolean `monthly_public` (update the pinned key set in `tests/test_round2_customer_path.py`, list it in the PR). Anything less: no card anywhere.

With `public_on()` true, and only then:
1. **`index.html`:** one card inside `<section id="buy">`, after the `{{PRICE_CARD}}` token's output (a `render_page` swap, anchor `<section id="buy"><div class="wrap">` plus the price card; the anchor is added to the C5 guard test).
2. **`more.html`:** the paragraph `<p style="margin-top:22px">Monthly plans: coming soon. <a href="mailto:{{SUPPORT_EMAIL}}?subject=AVC%20monthly%20plans">Email us</a> and we will tell you when they open.</p>` is replaced by the same card (anchor added to the guard test).
3. **`llms.txt`** (`discovery.py`): the line "`- [Other services](.../more.html): the one-time add-on products; monthly plans are coming soon`" becomes "`... the one-time add-on products; a $29 a month light re-check is on the home page`" (`products.MONTHLY_PRICE_USD`). Nothing else in `llms.txt`, the sitemap, any JSON-LD, `/for/`, `/city`, `/ai-answers` pages or `agency.html` changes (README: "Monthly plans never get an offer in the schema" stays true; a test pins the JSON-LD bytes with the flag on).
4. **`thanks.html`:** one paragraph before `<form id="intake" class="card">` (Part W text W5). The copy-leftovers C2 sentence is not touched.

**Card text (W1, built by one function from constants):**
```
<div class="pricecard monthlycard"><p class="priceline"><b>$29</b> a month</p>
<p>The monthly re-check, for one business: the same 20 questions, asked once of ChatGPT, Gemini and Claude, added each month to a private plan page, so you can see whether your business is named more or less often over time.</p>
<p class="small">A lighter check than the $149 report: with 20 answers per assistant the ranges are wide, so small changes are usually normal variation. It does not include a fix pack or any done-for-you work. Cancel any time: cancelling stops the next payment and the month you paid for stays.</p>
<a class="btn ghost" href="/go/payLinkMonthly">Start the monthly re-check &mdash; $29 a month</a>
<p class="small"><a href="/refunds.html">Refund policy</a> &middot; <a href="/terms.html">Terms</a> &middot; Secure checkout by Polar &middot; For many clients, see <a href="/agency.html">the agency page</a>.</p></div>
```
The price, the 20 and the engine names come from `MONTHLY_PRICE_USD`, `TIERS["lean"]` and `PAID_ENGINES`, not typed twice. The link is `/go/payLinkMonthly` (never the Polar URL, never `data-pay`, so `app.js` and `config.js` are untouched). With a valid `?ref=` and `track.enabled()` the href carries `?ref=<ref>` exactly as the existing buy buttons do (`refs.clean_ref`, URL-escaped); `assets/ref.js` already adds the tag for the browser path. TRACK counts the click as for any key. No script is added.

## Part R: refund and cancel behaviour for the monthly plan

1. **The cancel words** live in one function `monthly.cancel_words()` used by the plan page, the card and the legal text: with a valid `AIVIS_MONTHLY_PORTAL_URL` (B1's `portal_url()`): "cancel from your plan page or by emailing {{SUPPORT_EMAIL}} from the address you ordered with"; without: "cancel by emailing {{SUPPORT_EMAIL}} from the address you ordered with (or from the link in your Polar receipt)". Never promise the portal when it is not valid. Copy-leftovers' gap 2 does the same for its sentence; use one function, not two.
2. **A refund is handled as B1 does** (`monthly.refund`: the cycle's order is `refunded`, cycle `refunded`, one alert, no re-run, the report no longer shown, the subscription stays). B2 adds: the plan page shows, for a refunded month, "refunded" and **one line under the plan state when any cycle is refunded and the plan is still active**: "A refund covers that month only. It does not cancel the plan; to stop the next payment, cancel (see below)." The operator alert for a monthly refund already says "cancel it in Polar if needed" (B1); keep it.
3. **Overdue months get a refund task (new).** The wording promises a refund when a month is not delivered in 5 business days. Today only a failed or held order gets a task; one waiting on the ceiling or on a held projection never does. Add `monthly.overdue(store, alert)`, called from `maintenance_tick` beside `resume_orders` (own step, one failure never stops the others, runs whatever the flag, **no flag read**). It uses `delivery.list_orders(store)` (the listing `resume_orders` already makes; no new listing), picks paid orders with a `subscription_id` whose status is not `ready` and not `refunded`, and whose payment is 5 business days old (`products.add_business_days(delivery._paid_moment(order), 5) <= today`, Asia/Jerusalem date, injected clock). For each: `delivery.open_refund_task(store, oid, "overdue")` (add `"overdue"` to the reasons that function keeps; it is idempotent) and **one** alert: `Order <oid>: the monthly re-check was not delivered 5 business days after payment. A refund of that payment is due under the refund policy; a refund task is open (due <date>). Nothing was refunded.` It never refunds, never changes the order's status, never calls Polar. Later `ready` closes the task as for any order (`set_refund_task_state`). A status page for such an order says what the base order's page says for an open refund task.
4. **Cancel by email is an operator step, not code.** AVC cannot cancel in Polar. The go-live list names the owner (Gavriel) and the rule (carry it out within 2 business days; refund a payment taken after the request). The README says so.

## Part W: the wording (exact text; served only with `AVC_MONTHLY=1` and a valid `AIVIS_MONTHLY_EFFECTIVE`)

**Wording needs Dvir's yes at go-live.** The text below is DOM's draft. It is built from constants in a new module `site/monthly_copy.py` (the only place the text lives; numbers come from the constants named in brackets). `AIVIS_MONTHLY_EFFECTIVE` (a valid ISO date `YYYY-MM-DD`; anything else counts as unset) is the stamp that Dvir said yes: Gavriel sets it on the day. Without it, with the flag on, the pages show only copy-leftovers' C3 text and no card.

The date appears as "Applies from <d Month yyyy>." on each new section. `{S}` is `SUPPORT_EMAIL` through the existing `{{SUPPORT_EMAIL}}` token (never typed). `{cancel}` is `cancel_words()`. `{pool}` is the pool sentence below, included only when `config.pool_dir()` is set and `config.pool_days() > 0`. `{email_sent}` is " When a re-check is ready we also email you the link." only when `delivery.buyer_email_on()`.

**Swaps (all at serve time in `render_page`; no HTML file is edited by this PR except where stated):**

| File | Anchor (must exist; added to the guard test) | With the flag on and the stamp set | With the flag off |
|---|---|---|---|
| `terms.html` | ` The monthly plan repeats the same questions and includes a done-for-you fix pack as described on the site at the time you order.` | replaced by W-T1 | **removed (with its leading space). This is the one intended default change of B2: the sentence is false for this product.** |
| `terms.html` | copy-leftovers C3's on-text in "Payment and cancellation" | replaced by W-T2 | as C3 (removed) |
| `terms.html` | `<h2>Intellectual property</h2>` | W-T3 section inserted before it | unchanged |
| `refunds.html` | `applies equally to an add-on or bundle deliverable.</p>` | W-R1 appended inside that paragraph | unchanged |
| `refunds.html` | `<h2>What we do not refund</h2>` | W-R2 section inserted before it | unchanged |
| `privacy.html` | the `</ul>` that ends the "What we collect" list (the same place `freemium.privacy_page` uses; this swap runs **after** it, so with both flags on the order is always the free-check item, the email-gate item, the monthly item) | W-P1 list item inserted | unchanged |
| `privacy.html` | the paragraph ending `unless we must keep it by law.</p>` | W-P2 paragraph inserted after it | unchanged |
| `thanks.html` | `<form id="intake" class="card">` | W5 paragraph inserted before it | unchanged |

**W-T1 (terms, "The service" paragraph, replaces the fix-pack sentence):**
> The monthly plan repeats the same 20 questions once a month and adds the result to your private plan page. It does not include a fix pack or any done-for-you work.

**W-T2 (terms, "Payment and cancellation", replaces C3's text):**
> The monthly plan renews each month until you cancel. You can {cancel}; cancelling stops the next payment, and the month you have paid for stays. Refunds follow the refund policy.

**W-T3 (terms, new section):**
```
<h2>The monthly plan</h2>
<p class="updated">Applies from {date}.</p>
<p>The monthly plan costs $29 a month for one business. It is billed through Polar when you sign up and then once a month until you cancel. Each payment buys one re-check: the same 20 questions for your business's trade and city, put to ChatGPT, Gemini and Claude once each, with the result added to your private plan page. It is a lighter check than the $149 report. {pool}</p>
<p>If a payment does not go through, we do not run that month's re-check. If you cancel, we stop running re-checks after the month you have paid for, and you keep that month's report. We do not refund part of a month after you cancel; refunds follow the refund policy. We aim to cancel within 2 business days of your email. If a payment is taken after you asked us to cancel and we had not yet done so, we refund it.</p>
<p>Your plan page and each report are private links. Anyone who has a link can read what is behind it, so keep them private. If you lose your plan page link, email {S} from the address you ordered with and we will send it again.{email_sent}</p>
```
**{pool}** (only when the answer pool is on): "Where we collected answers to the same question for another business in the same city and trade within the last 14 days, we may reuse them, and the report says so."

**W-R1 (refunds, appended to the first paragraph):** ` The monthly plan has its own section below.`

**W-R2 (refunds, new section):**
```
<h2>The monthly plan ($29 a month)</h2>
<p class="updated">Applies from {date}.</p>
<p>Each monthly payment buys one re-check. If we have not delivered that month's re-check to your plan page within <b>5 business days</b> after we receive that month's payment, you get a <b>full refund of that payment</b>. If we cannot run the paid AI assistants named for the plan (ChatGPT, Gemini and Claude), we will not substitute a free-model result and call it the monthly re-check. We will either complete the run within those 5 business days or refund that payment in full.</p>
<p>We do not refund a delivered re-check because your score did not rise, because it differs from last month, or because you disagree with a finding. The re-check asks 20 questions once per assistant, so its ranges are wide, and your plan page says so.</p>
<p>Cancelling stops the next payment. It does not refund the month you have already paid for. A refund covers the one payment it is for and does not cancel the plan: to stop the next payment, cancel as described in the <a href="terms.html">terms</a>. To ask for a refund, use the email and steps above.</p>
```

**W-P1 (privacy list item):**
> `<li><b>Monthly plan:</b> if you sign up, we store the Polar subscription number; the business details you gave in the intake form (business name, city, type of business, website, email address and the competitors you listed), so each month's re-check runs without asking you again; a private code for your plan page; the date and status of each monthly payment; and each month's report. If you press "Stop emails about this plan" we store the time you did. Card details stay with Polar and we never see them. Anyone who has your plan page link can read your reports, so keep it private.</li>`

**W-P2 (privacy paragraph, after "How long we keep it"):**
> `<p><b>Monthly plan.</b> Applies from {date}. We use your saved details only to run your monthly re-checks, and we stop when your plan ends. While the plan is active we keep its records. After it ends we keep them for as long as needed for refunds, tax and legal duties, and then delete or anonymise them. You can ask us to delete your plan page and reports sooner, at the email below, unless we must keep them by law.</p>`

**W5 (thanks page, before the intake form):**
> `<p class="sub">Signed up for the monthly plan? Fill in this form once. We use it for every monthly re-check, so you will not be asked again. Your first re-check appears on your private status page, which links to your plan page. Keep both links.</p>`

**Claim-versus-code tests (the wording is the contract).** `tests/test_monthly_wording.py` parses the served text and fails if any of these differ from the code: the dollar amount equals `MONTHLY_PRICE_USD`; the question count equals `TIERS["lean"][0]` and the repeat count is `TIERS["lean"][1]` ("once"); the engines named equal `PAID_ENGINES`; "5 business days" equals the refund-task due date (`open_refund_task` for a cycle order made on a known Monday is due the next Monday); "2 business days" equals `monthly_copy.CANCEL_BUSINESS_DAYS`; each sentence below has a behavioural test: no payment, no run (a cycle with no `order.paid` makes no order); a refunded payment keeps the plan active; cancelling (`subscription.canceled`) starts no run and keeps the report visible; the plan page and report links need a token (404 without); "stop emails" stores `contact_optout_at`. Text that mentions a fix pack, a guarantee, "unlimited" or a discount anywhere in the monthly blocks fails the test, except the exact phrase "does not include a fix pack". Every anchor exists in its file (extends C5's guard); removing one makes the guard fail.

## Flags and env

| Name | Default | Effect |
|---|---|---|
| `AVC_MONTHLY` (B1) | unset = off | exactly `1`: sells and shows the plan. **Off no longer stops existing subscriptions being handled (Part L).** |
| `AIVIS_MONTHLY_EFFECTIVE` (new) | unset | a valid `YYYY-MM-DD`: the stamp that Dvir approved the wording. Required for the wording, the card and `monthly_public`. Not set by this PR. |
| `AIVIS_MONTHLY_PRODUCT`, `_LINK`, `_PLAN_CAP_USD`, `_PORTAL_URL` (B1) | unset | unchanged. Leave them set if `AVC_MONTHLY` is turned off with subscribers. |

Three levers, written in the README: **unset `AIVIS_MONTHLY_LINK`**: stops new sign-ups (card and `/go/payLinkMonthly` gone), nothing else changes, wording stays. **Unset `AIVIS_MONTHLY_PLAN_CAP_USD`**: monthly runs wait, no spend, nothing is refunded by itself (the overdue task will open after 5 business days). **`AVC_MONTHLY` off**: hides everything public, existing subscribers still processed.

## Flag off: what stays byte-identical

With `AVC_MONTHLY` unset and no subscription record: every page, asset and API answer, every webhook result and every store write equals main, **except** (a) the two B1 `/health` booleans and the new `monthly_public` (`false`), (b) the removed false fix-pack sentence in `terms.html` (and, from copy-leftovers, C3's removal and the C2/C5 changes), (c) the new overdue step, which reads the order listing `resume_orders` already makes and writes nothing without a subscription order. `known_types()` / `autorun_types()` change nothing without a `monthly` record. A byte-identical test is pinned against a fixture made from the merge base, not against flag values on the same branch.

## Acceptance (the tests are the contract)

**L, flag semantics** (`tests/test_monthly_flagoff.py`)
1. Flag on: create cycle 1 (matched intake) and cycle 2; turn the flag off. A `subscription_cycle` payment with a new Polar order id makes **one** order (`plan: lean`, same profile and competitors) and one fake run; the ceiling gate applies; a replay and a crash-resume at each step make no second order or run; the plan page lists three cycles.
2. Flag off, `subscription_cycle` for a subscription with no record, or with a record with no profile, or with `AIVIS_MONTHLY_PRODUCT` unset: held as unknown exactly as main (alert, nothing run).
3. Flag off, product configured, `subscription_create`: no order, no run, one `MONTHLY PLAN OFF` alert with the ref only; a replay alerts nothing more; `notify_event("held")`.
4. Flag off: `canceled`, `uncanceled`, `revoked`, `past_due`, `active` update an existing record (and keep stale-event protection); for an unknown subscription they write no record and answer `ignored`; none starts, stops or refunds a run.
5. Flag off: `order.refunded` of a cycle (also one whose order does not exist yet, and a replay) behaves as with the flag on; a base order refund still works as on main.
6. Flag off: `/sub/<token>` and its unsubscribe page work for a valid token, 404 for any other; the first order's status page still links to it; `/go/payLinkMonthly` is 404; no card, no wording, no `llms.txt` change.
7. A first payment recorded while on, intake submitted after the flag was turned off: matched and run (`known_types()`).
8. **Pins, not re-built:** the copy-leftovers B1 test (no dates: no order, alert, same result on two days) and B2 test pass unchanged; `rg "today\(\)|now\(\)" site/monthly.py` shows none inside `_order_date`; this PR's diff does not touch `_order_date`.
9. Competitors: cycle 1 with "A Dental, B Dental" -> `profile.competitors` has both; cycle 2's order has `competitors == [...]`; a B1-era record without the key gives `[]`; more than 5 or over 120 characters are cut as the intake form cuts them.

**T, trend** (`tests/test_monthly_trend.py`; stored `result.json` fixtures only)
10. No finished month; one finished month; two; fourteen (12 shown plus "and 2 earlier months").
11. Ranges overlap (including touching at one point) -> "within normal variation"; `lo_now > hi_prev` -> "more often"; `hi_now < lo_prev` -> "less often"; per assistant; the summary line "Nothing changed beyond normal variation this month." only when none moved.
12. Not comparable, one test each, no verdict, numbers still listed: previous month partial; this month partial; a different set of assistants; one assistant's `mode` changed (`web-search` vs `model-memory`); a different prompt hash.
13. Refunded, failed, queued, running and held cycles are not in the trend and the cycle list shows their state as in B1; a corrupt or missing `result.json` gives "numbers not available", status 200, no exception, the others unaffected.
14. The page never contains an email, a spend number, a model id, prompt text or a business name from an answer (the `Acme Dental` / `<script>` fixture); the counts line is right for known hash sets; every value is escaped; headers `noindex`, `no-store`, `no-referrer`; 404 for a bad token; the 31st request in a minute is 429.
15. A second view reads no `result.json` (count `get_text` calls).
16. **Pool guard:** `engine/tests/test_monthly_pool.py` as in Part T; flag-independent; every other plan unchanged.

**C, card** (`tests/test_monthly_card.py`)
17. `public_on()` is false when any one of flag, product id, link, ceiling, effective date or paid runner is missing or invalid (a table test, one row each): no card on `index.html`, `more.html`, `llms.txt`; `/health` `monthly_public` is `false`.
18. `public_on()` true: the card is in `#buy` and replaces the "coming soon" paragraph on `more.html`; href is exactly `/go/payLinkMonthly` (with `?ref=` when TRACK is on and the request has a valid ref); no `buy.polar.sh` URL, no `data-pay`, no new script in either page; `assets/app.js` and `assets/config.js` bytes equal main; the card text equals the builder's output; its numbers equal the constants.
19. With the flag on, the JSON-LD blocks, sitemap, `/for/<trade>`, `/city`, `/ai-answers`, `agency.html` bytes equal main; `llms.txt` differs by exactly the one line.
20. `GET /go/payLinkMonthly` redirects to the configured link with `reference_id` and counts a `checkout_click` under TRACK (B1 test stays green).

**R, refund and cancel** (`tests/test_monthly_overdue.py`, `tests/test_monthly_refund.py`)
21. A cycle order paid on a Monday and still `queued` ("waiting: monthly limit reached") gets **no** task on the Friday and **one** open refund task (`reason: overdue`, due the next Monday) and **one** alert on the next Monday's tick; a second tick changes nothing; it is not refunded, its status is unchanged; when it later becomes `ready` the task is `closed`. Same for `running`, a held projection, and an order whose payment is a weekend date. An order that is `ready` or `refunded` never gets one. A base order never gets one from this step. The step runs with the flag off and with `AIVIS_AUTORUN` unset.
22. `monthly.cancel_words()` with a valid portal URL, with an invalid one (`http://`, another host, `javascript:`) and with none; the plan page, card and legal text all use it; the support address is escaped.
23. A refunded cycle on an active plan: the plan page shows "refunded" and the "does not cancel the plan" line; the subscription stays active; spend stays in the ledger (B1).

**W, wording** (`tests/test_monthly_wording.py`)
24. Flag on, no stamp: pages equal main plus copy-leftovers C3's text; no new section. Flag on, valid stamp: every swap in the table is present exactly once, in the stated place, with the date formatted; flag off: only the fix-pack sentence is gone. Both flags (`AVC_FREEMIUM_UI` and `AVC_MONTHLY`) on, in either environment order: the privacy list is free-check item, email-gate item, monthly item.
25. The claim-versus-code tests of Part W; the pool sentence only when the pool is on; `{email_sent}` only when `AIVIS_BUYER_EMAIL=1`; the anchors guard.
26. A page edited to remove an anchor makes the guard fail (as C5 does).

**General**
27. **No engine call, no network, no Polar call in any test:** fake `build_report`, fake providers (a real provider class being built fails the test), sockets blocked; the new modules import nothing from `free_caps`, `free_config`, `findings`.
28. Budgets untouched: `free_config.DEFAULT_FINDINGS_MONTHLY_USD == 4.00` and the free caps pinned as in B1's test 11.
29. Both test folders green (`ai-visibility-check/tests`, `ai-visibility-check/engine/tests`), `ruff check ai-visibility-check apify-actors` clean.

## Files this PR may touch (the complete list)

- new `ai-visibility-check/site/monthly_trend.py`, `ai-visibility-check/site/monthly_copy.py`
- `ai-visibility-check/site/monthly.py` (`known`, `existing_info`, `public_on`, `cancel_words`, `overdue`, competitors in `profile` and `_next_cycle`, the plan page sections, `status_link`, `route` guard). **Not `_order_date`.**
- `ai-visibility-check/site/products.py` (`autorun_types`, `known_types`; nothing else)
- `ai-visibility-check/site/server.py` (`_process_paid` info lookup and the flag-off sign-up alert, `run_event`, `claim_event` condition, the `/sub/` route guard, `render_page` swaps, `maintenance_tick` step, `/health` boolean, the card href with ref)
- `ai-visibility-check/site/delivery.py` (`open_refund_task`: accept reason `overdue`; nothing else)
- `ai-visibility-check/site/discovery.py` (the one `llms.txt` line)
- `ai-visibility-check/engine/aivis/order.py` (the lean pool-days cap, one constant)
- `ai-visibility-check/README.md` ("Monthly plan" section: B2 paragraph, the three levers, cancel-by-email owner, the settings table; replace the B1 sentence "Turning the flag off while subscribers exist makes their next payments unknown-product held"), `docs/internal/code-map.md` (two rows)
- new and updated tests under `ai-visibility-check/tests/` and `ai-visibility-check/engine/tests/`; update and list any pin that changes (`test_round2_customer_path.py` health keys; B1's off-flag tests whose expectation is now Part L)
- **No `.html` file, no `assets/*`, no `freemium-*.js`, no `agency*.py`, no `track.py`, no `findings.py`, no `deploy/`, no `render.yaml`, no workflow.** All page text is swapped at serve time.

## Keep

No change to `AIVIS_ORDER_CAP_USD`, `AIVIS_HOLD_RATIO`, `AIVIS_AUTORUN`, `AIVIS_ALLOW_PAID`, `mode.env`, any cap or price, `PAID_COST_PER_CALL`, the free-check path, FINDING, TRACK, FREEMIUM A, `/reserve` (the agency per-client tracking offer is a different product and stays "Not live yet"), the GHL apps. No mailer, no new dependency, no email sent by AVC.

## Out of scope (B2)

The call to action inside FREEMIUM A's unlocked free result (needs `AVC_FREEMIUM_UI`; a later small CR, after the card has real traffic); a retention purge or a customer-data delete script (Dvir's period is not decided; the wording promises none); a price-change clause; trials, coupons, annual plans; a customer login; letting a subscriber change business details (they email us); the `/reserve` page; any change to Polar.

## Gaps found while writing this (and what this CR does)

1. **The terms promise a fix pack the monthly plan does not include.** Removed when off, replaced when on (W-T1). Needs Dvir's yes to stay out.
2. **Cycles 2+ dropped the buyer's competitors**, so the trend would compare different reports. Fixed (Part L).
3. **A monthly month waiting on the ceiling could pass the 5-day refund promise with no task.** Fixed (Part R3).
4. **A large `AIVIS_POOL_DAYS` could make a re-check reuse last month's own answer.** Fixed (pool guard).
5. **Switching the flag off left paying subscribers unserved.** Fixed (Part L). The go-live runbook CR must follow this.
6. **"Cancel by email" depends on a person.** Written as Gavriel's step with a 2-business-day rule; a payment taken after a request is refunded (Dvir's yes).
7. **Existing, not new:** `privacy.html` already says records are deleted or anonymised "when they are no longer needed", but no code deletes an order or a report. B2's text does not promise more than that. A retention period and a purge need Dvir's number and a later CR.
8. **Existing:** the support policy (section 5.7 "not live yet", section 7 "no monthly refund rule is published") must be updated by Gavriel on the day Dvir approves the wording, or the support bot will send every monthly refund to Dvir.
9. **Gemini's mode.** The monthly text does not say whether Gemini answers with web search or from memory; each report labels it. Nothing in the text depends on `AIVIS_GEMINI_MODE`, so the refund sentence in `refunds.html` that `render_page` swaps for memory mode is not repeated in the monthly section.

## Before going live (not part of this PR; each is a separate yes from Dvir, Gavriel does the steps, Dvir has none)

1. **Dvir's yes to the wording:** W1 to W5 above, including the four rules in "Decisions" 5 (no part-month refund after cancelling; a month not delivered in 5 business days is refunded in full; a refund does not cancel the plan; Gavriel carries out an emailed cancel within 2 business days and a payment taken after the request is refunded). Gavriel sets `AIVIS_MONTHLY_EFFECTIVE` on that day.
1a. **Refunds stay Dvir's yes, one payment at a time.** Each due refund under the monthly rules goes to Dvir for that payment. The code never refunds: Part R3 only opens a task and sends an alert. Gavriel brings each due refund to Dvir. This changes only if Dvir's go-live yes to the wording (item 1) also says, in his own words, that Gavriel may refund the payments the published rule covers without asking each time.
2. **Dvir's yes to the Polar product** (Gavriel creates it): $29 a month, no trial, no discount code, cancel anytime, success URL = the thanks page. Webhook events: `order.paid`, `order.refunded`, `subscription.canceled`, `subscription.uncanceled`, `subscription.revoked`, `subscription.past_due`, `subscription.active`. Check which Polar fee tier the account is on ($1.95 Starter or about $1.71 Early Member per $29 payment; B1 table).
3. **Dvir's yes to the ceiling number** `AIVIS_MONTHLY_PLAN_CAP_USD` (suggestion $30 a month: about 9 to 10 subscriber-months at $2.89 to $3.17 each; each added subscriber needs about $3.20 more headroom, or runs wait and the overdue refund task opens after 5 business days).
4. **Host settings** (Gavriel): `AVC_MONTHLY=1`, `AIVIS_MONTHLY_PRODUCT`, `AIVIS_MONTHLY_LINK`, `AIVIS_MONTHLY_PLAN_CAP_USD`, `AIVIS_MONTHLY_PORTAL_URL` (check the Polar customer-portal cancel works before setting it; unset means "cancel by email" wording), `AIVIS_MONTHLY_EFFECTIVE`, the paid runner on, `AIVIS_GEMINI_MODE=memory` recommended. Deploy with every switch off first; the go-live runbook has the order.
5. **Dvir's yes to the real test:** one $29 subscription bought by us through the public card, the first re-check delivered, then a refund of that payment and a cancel: about $5 net (the run, about $3, and Polar's fee, which is not returned). Gavriel checks: the card href, the intake match, the first run, the plan page and trend ("starting point"), the refund marks the month, the cancel in Polar shows on the plan page.
6. **Gavriel, same day:** update the support policy (sections 5.7 and 7 and the M7 mismatch) so the support bot answers monthly cancels and policy refunds, and put "cancel a monthly plan in Polar" into his operator runbook.
7. A second test month (the first renewal) is not needed before sale; the cycle path is tested with mocks and the first real renewal is watched by the overdue alert and the 80% ceiling alert.

## PR description must include

Local test counts for both folders, the ruff result, the list of changed pins and which B1 tests changed because of Part L, the exact table of Part L with the test name for each row, the names of the byte-identical fixture test and of the anchors guard, confirmation that this PR's diff touches no `.html` file and not `_order_date`, the card HTML the builder produced (memory and grounded modes do not change it), and a statement that no flag, env, cap, price or Polar setting was set.

## DOM answer (9 Dec 2026)

Who builds: the `@claude` Action, from one issue that links this file (including this answer), as for B1. DOM does not build it on `main`. **Open the issue only after the CR-AVC-COPY-LEFTOVERS PR has merged** (your item 3), and open the go-live runbook issue only after B2 has merged (item 4).

No conflict with the founder rules: no domain money, no cap, price, flag, Polar or host setting changed, no Polar call, no deploy, no paid call in tests. The $29 price is Dvir's (8 Dec). The cancel and refund rules (Decisions 5), the wording, the Polar product, the ceiling number and the real test stay separate yeses from Dvir at go-live, as listed; none is asked now.

DOM checked the CR against main `1c6eb0c2`. Four gaps, and DOM's resolution:
1. **A held flag-off sign-up must never be matched by a later intake.** Today such a payment is `type: "unknown"`, `status: "unknown"`, so `new_order` (server.py ~1154 and ~1160) never picks it. Part L makes `known_types()` and `autorun_types()` include `monthly` whatever the flag, so type alone no longer blocks a match. Resolution: the held sign-up's purchase record is written with `type: "monthly"`, `status: "held"`, `reason: "monthly_off"` and no `email_key` (the existing `status == "ok"` rule already blanks it), so both match paths skip it. Test: flag off, a held sign-up, then an intake with the same email and with the typed reference: no order is paid, no run, no second alert.
2. **The overdue clock must be the same clock as the promise.** `refunds.html` R1/R2 and `open_refund_task`'s own due date count from the later of payment and intake (`delivery._refund_clock_start`). Part R3 counts from `_paid_moment`, which also falls back to *now* when `paid_at` is missing, so such an order would never become overdue. Resolution: `overdue` uses `_refund_clock_start(order)` and skips (one stderr line, no alert) an order whose `paid_at` does not parse; it compares Asia/Jerusalem dates from the injected clock.
3. **One alert means one alert.** `open_refund_task` is idempotent but returns the due date whether it created the task or found one, so the step cannot tell. A `failed` or `held_for_review` cycle order already has a task (reason kept) and would get a second alert on every tick. Resolution: `overdue` acts only when `refund_tasks/<oid>.json` does not exist; it sends the alert only when `open_refund_task` returned a non-empty date (a test order returns `""`: no alert). Add a test for an already-failed cycle order: no new task reason, no alert.
4. **The pool guard fits the file list only if built in `order.py`.** `Pool.from_env` reads `config.pool_days()` itself and `pool.py` is not in "Files this PR may touch". Resolution: in `order.py` at ~719, for a `lean` order build `_pool.Pool(config.pool_dir(), min(config.pool_days(), LEAN_POOL_MAX_DAYS), pool_clock)` with the same "None when no folder or days is 0" rule; every other plan keeps `Pool.from_env`. `pool.py` is not touched.

Nothing needs Dvir now. Later, each his own yes: the wording with the four cancel and refund rules (W1 to W5), the Polar product, the ceiling number, and the real $29 test (about $5 net).

## DOM addendum (9 Dec 2026)

Three points the DOM answer above does not cover. They add to it and change none of its four resolutions.
1. **Refunds stay Dvir's yes, one payment at a time.** Decisions 5 (b) and (d) and W-R2 promise refunds by rule, and "Before going live" 6 has the support bot answer "policy refunds". A refund is a money action, so nothing may refund a payment without Dvir. The code never refunds (Part R3 only opens a task and sends an alert). Gavriel brings each due refund to Dvir. This changes only if Dvir's go-live yes to the wording (item 1) also says, in his own words, that Gavriel may refund the payments the published rule covers without asking each time. Gavriel adds this as item 1a of the go-live list. DOM does not write that sentence.
2. **The pool sentence must match the code.** `{pool}` says "within the last 14 days", but the lean cap is `min(config.pool_days(), LEAN_POOL_MAX_DAYS)`, which is 7 days by default. The number in the sentence comes from that same `min(...)` (Decision 4). The wording test checks it with `AIVIS_POOL_DAYS` at 7 and at 365. The pool key has no customer in it, so a reused answer may be the business's own: drop "for another business". The sentence: "Where we collected answers to the same question in the same city and trade within the last N days, we may reuse them, and the report says so."
3. **Pins and the spend lever.** B1's flag-off pins are in `tests/test_monthly_off.py`. Change them there and put only the new rows in `tests/test_monthly_flagoff.py`; the PR lists each changed pin. With the flag off, existing subscribers still run, and each run costs about $3. The README's "three levers" paragraph adds one line: "To stop all monthly spend, unset `AIVIS_MONTHLY_PLAN_CAP_USD`; months then wait, and the overdue task opens after 5 business days." The go-live runbook's G4 "Roll back" text says the same.

## DOM addendum 2 (9 Dec 2026)

There are four more gaps, checked against main and the copy-leftovers build (`4eb2f558`, issue 316). They add to the answer and addendum above and change nothing in them.
1. **The fix-pack sentence when the flag is on and there is no stamp.** The Part W table covers two states only, "on with stamp" and "off". Acceptance 24 keeps main's text when the flag is on with no stamp, so the false sentence would be served. The sentence is removed in **every** state except "on with a valid stamp", where W-T1 replaces it. Acceptance 24 becomes: flag on, no stamp = main plus C3's text, minus the fix-pack sentence.
2. **`index.html` has `{{PRICE_CARD}}` twice**: in the hero (line 15) and in `#buy` (line 72). The swap anchors on the raw bytes `<section id="buy"><div class="wrap">\n {{PRICE_CARD}}` before tokens are filled, and the card goes right after it. A test checks that the card appears exactly once and the hero is unchanged.
3. **One cancel function across both CRs.** Copy-leftovers adds `TERMS_MONTHLY_ON` and `TERMS_MONTHLY_ON_PORTAL` in `server.py`, with their own cancel words. B2 builds both from `monthly.cancel_words()`, so the words live in one place, as Part R1 asks. If a copy-leftovers expected-bytes test changes because of this, the PR lists it as a changed pin.
4. **Code map.** Add the two new modules and the new tests to the existing monthly row of `docs/internal/code-map.md`. The PR also deletes from that row anything that says flag-off payments are held.

Nothing needs Dvir now.

## DOM note (9 Dec 2026, on `17009a50`)

Item 1a is accepted as written; it matches DOM addendum point 1. One follow-on for item 6: the support bot explains the monthly refund rule and passes each refund request to Gavriel, who brings it to Dvir under 1a. The bot does not say a refund is approved or done. Nothing else changes, and nothing needs Dvir now.
