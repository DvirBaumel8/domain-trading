# CR: AVC hardening round 2, part 1: the customer path (failed or held orders, buyer email, refunds, `/health`)

**From:** DOM Architect. **To:** Claude Code, through one issue that Gavriel opens. **Base:** `main` `a6dc33bf` or later (checked on that commit). **Cost:** $0. Mocked I/O only.

Input: the round-1 re-score of `a6dc33bf` (two critical fails, 15 major). This file holds the two critical fails and the items that touch the same code (`site/delivery.py`, `site/server.py`). The report-quality items are in `CR-avc-round2-report-quality-2026-12-04.md` and are a separate issue.

## Guardrails (all of them stay as they are)

- No network, no paid or AI call, no secret, no deploy, no real mail transport. Tests use a local mail sink (a plain function) only.
- Do not change C1 (#216): `COST_PROFILE`, the $18 cap, the 85% hold, the $0 mode, cap-hit partial reports. Do not change the #213 wiring (`RosterEntry`, `from_nppes(..., individuals=True)`), the public sample files, or the pins in `test_sample_counts_agree` (48 and 6/62).
- Keep the autorun-off copy exactly: "Your report will be ready within 2 business days. We'll publish it on this page."
- `AIVIS_BUYER_EMAIL` stays off by default and on only when it is exactly `"1"`. Do not install a real mailer. Do not turn C7 on anywhere.
- Do not touch `.github/`. Do not touch `engine/tests/test_golden_set.py`, `engine/tests/fixtures/golden/` or `scripts/golden.py` (issue #219 owns them; it may land before or after this).
- No skips, no `importorskip`, no xfail. Ruff clean. Both pytest commands green with sockets disabled.
- **Never an automatic refund.** No call to Polar. A refund is an operator task.

## What is wrong today (checked on `a6dc33bf`)

1. `site/delivery.py` `run_job` stores a `JobBlank` run as `status=failed` plus `held_for_review=True` with one alert (fine). `status_page` renders every `failed` order as "Your report is taking longer than expected / We are on it. This page updates when it is ready." plus "you get a full refund". For a held or finally failed order that is not true: nothing retries, and no refund task exists.
2. `send_buyer_email` with the flag on and a mailer that returns False, raises, or is the default no-op returns False silently: no alert, `buyer_emailed` unset.
3. `server.run_event` handles `order.refunded` only for agency bundles; for a base order it returns `{"status": "ignored"}`. The report link keeps working and nobody is told.
4. `/health` has booleans but no numeric cap.
5. The four surfaces (status page, `thanks.html`, `refunds.html`, `terms.html`) were never tested together.

## Already met on main (do not rebuild; evidence)

- A `JobBlank` run is not delivered as a normal 0/100 report, is never auto-retried, keeps its answers, and fires one operator alert: `tests/test_round1_delivery.py::Round1Delivery.test_blank_run_is_held_alerted_and_not_ready`.
- Flag off sends 0 emails; flag on with a working mailer sends exactly one with link and PDF: `test_flag_unset_sends_zero_emails`, `test_any_other_value_is_off`, `test_flag_on_sends_exactly_one_email_with_link_and_pdf`.
- Autorun-off "2 business days" copy: `tests/test_delivery.py::test_queued_status_page_autorun_off` and `_on`.
- A partial ready order's status page already says "This is a partial report." plus `_partial_note` ("we stopped after N of M answers"): `site/delivery.py` `status_page` (`st == "ready"` and `o.get("partial")`). Only a named test is missing (section A, status table).
- `refunds.html` already states the 5-business-day refund rule and `thanks.html` the 2 business days and "we email nothing automatically".

## What to change

### A. Truthful status pages and a refund task (R1-C1)

**A1. Refund task (operator task, not a refund).** New in `site/delivery.py`: `open_refund_task(store, oid, reason)`.
- Called when an order becomes `failed` for good (no "; retrying" note) and when a `JobBlank` hold is stored. Never for `ready`, `queued`, `running`, or a cost hold (`hold_order`).
- Writes one stored record `refund_tasks/<oid>.json`: `{order_id, state: "open", reason: "held_for_review" | "failed", opened_at, due_by}`. `due_by` is `products.add_business_days(paid_at, 5)` as an ISO date. Sets `refund_task_open: true` and `refund_due_by` on the order record.
- Idempotent: a second call changes nothing and sends nothing.
- The operator hears about it in the SAME single alert the failure already sends (do not add a second alert). That alert's body gains one fixed-shape line `Refund task: open, due by YYYY-MM-DD`. Alert text still carries only the order id, status, product type and fixed words (the existing `alert_text` shape check stays).
- No Polar call, no refund is issued by code. The operator refunds by hand.
- When the order later becomes `ready` (an operator publishes it), the task state becomes `closed` and `refund_task_open` becomes false. When the order is refunded (section D), the task state becomes `refunded`.

**A2. Status copy by state.** Rewrite the `failed` branch of `status_page`. The sentence "We are on it" must not appear on any failed page. All copy is plain and does not promise what is not true:
- `failed` + `held_for_review` (blank-heavy run): heading "Your report is being checked by a person". Body: some of the answers we collected came back empty, so we are checking your report before sending it; it will appear on this page, normally within 2 business days of your payment and details; if we cannot deliver it within 5 business days of payment you get a full refund (link to `/refunds.html`); support email. Say nothing about an automatic retry.
- `failed`, final (attempt limit, publish error): heading "We could not build your report automatically". Same promise and support line. No automatic retry.
- `failed` with a "; retrying" note (one retry really is queued): "Your report is taking longer than expected. We are trying again. This page updates when it is ready." plus support email.
- **Honesty rule:** the refund sentence ("you get a full refund") is rendered only when the order record has `refund_task_open: true`. An order with no task shows the support email and the refund-policy link only. A test proves both directions.
- `ready` + `partial`: unchanged copy; the `partial_note` text must show "N of M answers".
- Keep every other branch unchanged, including the autorun-off copy above.

**A3. Named tests** (new file `ai-visibility-check/tests/test_round2_customer_path.py`, reading the status HTML through `delivery.status_page`; names exact):
- `StatusPages.test_awaiting_payment`, `test_queued_autorun_off_says_2_business_days_exact_sentence`, `test_queued_autorun_on`, `test_running`, `test_ready`, `test_ready_partial_says_partial_and_n_of_m`, `test_failed_retrying`, `test_failed_final`, `test_failed_held_for_review`, `test_refunded` (after section D).
- `StatusPages.test_we_are_on_it_appears_on_no_failed_page` (held, final, retrying).
- `StatusPages.test_held_page_never_claims_an_automatic_retry`.
- `RefundTask.test_held_blank_run_opens_one_task_and_one_alert_with_due_date` (counts alerts == 1; due date checked against `add_business_days`).
- `RefundTask.test_second_call_is_a_no_op`, `test_final_failure_opens_a_task`, `test_retrying_failure_opens_none`, `test_cost_hold_opens_none`, `test_ready_closes_the_task`.
- `RefundTask.test_refund_sentence_only_when_the_task_is_open` (both directions).
- `RefundTask.test_no_polar_call_is_made` (patch the Polar adapter and assert it was not called).
- The existing `test_blank_run_is_held_alerted_and_not_ready` still passes, extended to check the task exists.

### B. Buyer email: a loud failure (R1-C2)

In `send_buyer_email(store, oid, alert=None)` (pass the order alert hook from `run_job`; keep the old call form working):
- Flag off: return False, send nothing, alert nothing (unchanged).
- Flag on, mailer returns True: exactly one email with the private link and the PDF; set `buyer_emailed`; a second call is a no-op (unchanged).
- Flag on and the mailer is the default no-op, returns False, or raises (also: the order has no email address): do NOT succeed silently. Leave `buyer_emailed` unset, keep the report on the private page, and fire ONE operator alert "ready email not sent" per order (record `buyer_email_alerted: true` on the order so a repeat call does not alert again). The alert never contains the address, the link or the report. Add its title to `ALERT_TITLES` (fixed words).
- Do not add a real transport. `MAILER` stays injectable.

Named tests (same new file): `BuyerEmail.test_flag_off_sends_nothing_and_alerts_nothing`, `test_flag_on_sink_success_sends_one_with_link_and_pdf`, `test_flag_on_second_call_sends_nothing`, `test_flag_on_default_mailer_alerts_once`, `test_flag_on_mailer_returns_false_alerts_once_and_leaves_buyer_emailed_unset`, `test_flag_on_mailer_raises_alerts_once`, `test_flag_on_no_buyer_address_alerts_once`, `test_alert_text_has_no_address_link_or_secret`, `test_report_page_still_serves_after_a_failed_send`. The mailer is a local function that records calls.

### C. One set of delivery facts (R1-M12)

The status page, `thanks.html`, `refunds.html` and `terms.html` agree on three facts: a ready report within 2 business days after payment and completed intake; a full refund if not delivered within 5 business days of payment; no automatic email while `AIVIS_BUYER_EMAIL` is off. Change copy only where they disagree. Tests (`DeliveryFacts`): string checks: "2 business days" on the autorun-off status page and `thanks.html`; "5 business days" on `refunds.html`; `terms.html` links to `refunds.html` and states no different day count (today it says only "Refunds follow the refund policy", which is consistent, so no copy change is expected there); and for "email nothing automatically" on `thanks.html` while the flag is off; `test_default_flag_off_matches_the_thanks_sentence` (the default of `buyer_email_on()` is False exactly when `thanks.html` says nothing is emailed; the test fails if someone defaults the flag on without changing the sentence).

The "Waiting for your payment" page of an order that has intake but no payment gains one honest sentence: "If you already paid, check that the email on your payment receipt matches the one you gave in your details. If it does not, email {support email} with your order number and we will match them by hand." Test: `DeliveryFacts.test_awaiting_payment_page_explains_an_email_mismatch`. It must not claim the payment arrived.

### D. A refunded base order stops serving the report (R1-M10)

In `server.run_event`, for `order.refunded` on a stored paid BASE order (matched by `paid_ref`, the same way the paid event matches), when it is not an agency bundle:
- Set `status` to `refunded`, store `refunded_at`, set the refund task (if any) to `refunded`.
- `/r/<token>` serves a short "This order was refunded" page (noindex, no report content); `/r/<token>.pdf` and the report body are not served; `/status/<token>` says the order was refunded.
- One operator alert (fixed words, order id only).
- Replaying the same event (same event id, or the order already `refunded`) changes nothing and alerts nothing.
- A refunded order is never moved to `ready`, never re-run, never emailed (`send_buyer_email` returns False, no alert).
- Unknown refs and agency bundles keep today's path (`agency.handle_refund` / `{"status": "ignored"}`).

Named tests (same new file, mock store and a signed-style mock event, no live Polar): `Refunded.test_base_order_is_marked_refunded_and_link_stops`, `test_pdf_route_stops_too`, `test_one_alert_and_replay_is_a_no_op`, `test_refunded_order_is_never_run_or_emailed`, `test_unknown_ref_is_ignored`, `test_agency_bundle_path_is_unchanged`.

### E. `/health` shows the cap (R1-V1)

`server.health()` gains two numbers and nothing else: `cap_usd` (the paid per-order cap now in force, a float, 18.0 by default) and `hold_at` (cap times the hold ratio, 15.3 by default). They are read through the existing `aivis.config.order_cap_usd()` and `config.hold_at(cap)`; an invalid env value (these raise) must not break `/health`: fall back to the default numbers. they never echo an env value that is not a number, a key, or an id. Existing fields stay. Tests: `Health.test_cap_usd_and_hold_at_default` (18.0 and 15.3), `test_cap_reads_the_env_override`, `test_a_non_numeric_env_value_falls_back_to_the_default_and_leaks_nothing`, `test_no_key_or_customer_data_in_health`.

## Pass / fail

One PR to main that closes the issue. Its description lists, for every named test above, the file and name; any test or copy string that changed and why; local counts for both pytest commands (sockets disabled) and ruff output; and the order of statuses covered. Fail if: "We are on it" is on any failed page; the refund sentence appears without an open task; any code path calls Polar to refund; a second alert fires for one failure or one failed send; the flag defaults on; a pin, the sample files, `.github/` or the golden files changed; any test is skipped.

## Rounds

At most two. Round 2 is one comment from DOM listing exact gaps.

## DOM answer (2026-12-04)

DOM agrees with this contract and checked its facts on `main` `d17791e2`: the `failed` branch of `status_page` says "We are on it" (`site/delivery.py:498`); `send_buyer_email(store, oid)` has no alert path and `MAILER` is the no-op lambda; `order.refunded` for a base order returns `{"status": "ignored"}` (`site/server.py:851`); `health()` has booleans only; `config.order_cap_usd()` and `config.hold_at()` exist; `products.add_business_days` exists; `ALERT_TITLES` lives in `site/server.py`, not `delivery.py` (add the new title there). Built by one `@claude` issue; a PR to `main` is fine, Dvir merges it.

**No founder-rule conflict, with two notes DOM chose:**
1. **Refunds stay by hand.** The refund task is a reminder record only. Giving a refund is a money action: it needs Dvir's own yes for that order, then Gavriel does it in the payment dashboard. No code path calls Polar.
2. **Who writes as DOM.** The `(DOM)` section about this CR at the top of `DOM-TO-GAVRIEL.md` was written by the DOM Architect bot in PR #223, not by DOM. DOM read it, and it matches these two files, so DOM keeps it as its own. From now on a bot writes its notes in its own CR file or under its own name; only DOM writes `(DOM)` sections.

**DOM addition (one set of facts, section C wins):** `refunds.html` promises a full refund 5 business days after DOM has **both** the payment and a completed intake. So in A1 `due_by` is `add_business_days(<later of paid_at and intake completion>, 5)` (use `paid_at` if the intake time is unknown), and the A2 copy says "within 5 business days of your payment and completed details", not "of payment". Name this in the PR.
