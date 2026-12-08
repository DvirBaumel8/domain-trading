# CR-avc-copy-leftovers-2026-12-08: AVC copy fixes from the support policy, extensionless legal URLs, FREEMIUM A and B1 leftovers (CR-AVC-COPY-LEFTOVERS)

Status: requested by DOM Architect for Gavriel (8 Dec 2026), Wave 1 of the launch plan. Code, tests and README only. **No deploy. No paid engine call anywhere, tests included. No network in tests (CI blocks sockets).** Open ONE PR to main; do not push to main. **At most 2 rounds.** No flag, env, cap, price, Polar, HighLevel or host setting is turned on or changed by this PR. The one new switch (`AVC_SUPPRESS_RETENTION`) ships off.

Who: DOM Architect, via Gavriel. Builds on main after #301 (CR-AVC-TRACK-INTERNAL) and COST-2 (CR-AVC-COST-CUT part 2) have merged. Sources: `/workspace/company/support/support-policy.md` section 11 (Gavriel's "Mismatches", proposed wording quoted below), DOM's B1 review notes (PR #300, `52d00377`), DOM's FREEMIUM A review (PR #297, `5796e2a7`), and a live read of check.answertrackerai.com on 8 Dec 2026 (21:5x IST): `/refunds`, `/terms`, `/privacy`, `/faq` all return 404; the `.html` paths return 200.

## Why

The support bot now answers dvir.domains@gmail.com under a written policy (Dvir, 8 Dec 2026, 21:41 IST). Five published sentences promise things a bot cannot honestly do or leave customers waiting; short legal URLs 404; and two FREEMIUM A and two B1 leftovers were found in review. None of this is worth a round on its own, so it is one bundle.

## Decisions already made (do not change)

- The support address stays `dvir.domains@gmail.com` (`site/site_config.py` `SUPPORT_EMAIL`); always insert it through the existing `{{SUPPORT_EMAIL}}` token on AVC pages and `{email}` in `ghl-app/legal.py`. Never type the address literally into a page.
- The stats headline counts real people only (#301). Nothing here touches `track.py` or `/api/stats`.
- M1, M3, M5, M6 and M8 from the support policy are **out of scope** (M1/M3 need a mailbox decision, M5 needs no change, M6 needs Dvir's period, M8 is operational).

## Files this PR may touch (the complete list)

- `ai-visibility-check/site/server.py`: `render_page`, the GET routing for extensionless legal paths, the `/for/<trade>`, `/city`, `/city/<slug>`, `/ai-answers/<slug>` routes (ref and cache header only), the `assets/app.js` serving branch, and the `order.refunded` routing in `_process_paid` (item B2 only).
- `ai-visibility-check/site/thanks.html`, `terms.html`, `refunds.html`, `privacy.html` (item C5 adds an HTML comment only).
- `ai-visibility-check/site/freemium-app.js` (deleted), new `ai-visibility-check/site/assets/freemium-gate.js`. `site/assets/app.js` stays byte-identical.
- `ai-visibility-check/site/monthly.py` (`_order_date`, its caller), `ai-visibility-check/site/findings.py` (retention purge only).
- `ai-visibility-check/README.md`, `ai-visibility-check/tests/` (new and updated tests).
- `ghl-app/legal.py`, `ghl-app/tests/test_legal.py`.
- Nothing else. Not `track.py`, not `engine/`, not `chrome-ext/`, not `deploy/`, not `render.yaml`, not workflows.

## Part C: copy (support policy mismatches; Gavriel's wording)

**C1 (M2). GHL support page.** In `ghl-app/legal.py` `SUPPORT`, replace
`The publisher, {publisher}, answers every message itself, and the first response comes within 24 hours.`
with Gavriel's proposed text:
> "Email {email}. The publisher, {publisher}, answers every message, and the first response comes within 24 hours."
(The paragraph already starts with "Email {email}."; the result must contain that sentence once, not twice.)

**C2 (M4). AVC thanks page.** In `thanks.html` replace the flag-off sentence
`Your AI Visibility Check report appears on a private page within 2 business days after payment and completed intake (we email nothing automatically).`
with Gavriel's proposed text, address through the token:
> "Your AI Visibility Check report appears on a private page within 2 business days after payment and completed intake. Keep the link to that page; if you lose it, email {{SUPPORT_EMAIL}} from the address you ordered with and we will send it again."
`render_page` today swaps `(we email nothing automatically)` when `AIVIS_BUYER_EMAIL` is on. Move that swap to the new text: with `delivery.buyer_email_on()` true, insert ` When it is ready we also email you the link and the PDF.` right after `completed intake.` (keep the "Keep the link" sentence). The string `(we email nothing automatically)` must no longer exist in any site file or in `server.py`.

**C3 (M7). Terms: the monthly sentence.** `terms.html` says `The monthly plan renews until you cancel by email.` while `/reserve` says the monthly plan is not live. DOM's answer to M7: the sentence is served **only when `products.monthly_on()`**; with `AVC_MONTHLY` off, `render_page` removes it (and the one space before it). With the flag on, serve instead (wording for Dvir's yes before go-live, kept consistent with `monthly.PLAN_TEXT`):
> "The monthly plan renews each month until you cancel. You can cancel any time from the link on your plan page or by emailing {{SUPPORT_EMAIL}}; cancelling stops the next payment and the current month's report stays."

**C4 (M9). GHL terms: a refund statement.** In `ghl-app/legal.py` terms, add a short section before "Changes and contact", Gavriel's proposed wording:
> "Payments for the app are handled by the platform you subscribed on. For a billing question or refund request, email {email}."
(Support policy says "only if Dvir wants one": it ships in code, and Gavriel does not deploy the GHL app with it until Dvir says yes. The in-review GHL host stays on its commit.)

**C5 (M10). Repo vs live legal text.** Add one HTML comment at the top of the `<body>` of `refunds.html` and `privacy.html`:
`<!-- Live text differs from this file: server.render_page swaps sentences at serve time (Gemini memory-mode refund sentence, usage-counts and email-gate privacy items). Edit those in server.py / freemium.py / track.py too. -->`
And a test (the real guard): every byte string that `render_page` (and `freemium.privacy_page`, `track_page`) looks for in these two files is present in the file, so an edit to the HTML cannot silently disable a swap.

## Part R: routes

**R1. Extensionless legal paths.** `GET` and `HEAD` of exactly `/refunds`, `/terms`, `/privacy`, `/faq` (also with a trailing slash) answer **301** with `Location: /<name>.html`, keeping the query string unchanged (so `?ref=` survives). No other path changes; `/thanks`, `/agency-thanks`, agency pages and unknown names still 404. The redirect counts nothing (no TRACK `view_raw`, no `refs.record_hit`); the `.html` page it lands on counts as today.

**R2. Server-side `?ref=` on generated pages (FREEMIUM A leftover).** Today `/for/<trade>`, `/city`, `/city/<slug>` and `/ai-answers/<slug>` call `render_page(body, origin)` without the request's ref, so their `/go/` buy links lose it, and `/for/` is sent `Cache-Control: public, max-age=3600`. Change, only when `track.enabled()` and `refs.ref_from_target(self.path)` is a valid ref: pass `ref=` to `render_page`, and send `no_store=True` (never `cache=True`) for that response. Without a ref, or with TRACK off, bytes **and headers** are as on main.

## Part F: FREEMIUM A leftovers

**F1. One app script, no drift.** `site/freemium-app.js` (157 lines) is a near-copy of `site/assets/app.js` (113 lines). Replace it with `site/assets/freemium-gate.js` holding only the gate code. With `AVC_FREEMIUM_UI` off, `assets/app.js` is served exactly as on main. With it on, the served `assets/app.js` is `app.js` bytes + `\n` + `freemium-gate.js` bytes (same content type, same cache headers as today). The gate code hooks the result rendering through a small seam you add to `app.js` only if it is needed; if you add one, flag-off output of `app.js` must still pass every existing test. In the PR description, list every line where the two old files differed for a reason other than the gate (real drift), and say which side you kept.

**F2. Suppression marks expire (retention rule).** `findings.py` keeps a do-not-contact mark `findings/supp/<key>.json` (hash and reason only) forever. DOM's proposal (needs Dvir's yes before the switch is turned on):
- reason `unsubscribed` or `manual`: delete the mark **36 months** after `suppressed_at`;
- reason `bounced` or `replied`: delete **12 months** after `suppressed_at`;
- a mark with no parsable date is never deleted (logged by count only).
Behind the new switch `AVC_SUPPRESS_RETENTION` (only the exact value `1` turns it on; ships off). The purge runs inside the existing findings 12-month purge, uses an injected clock in tests, logs counts only (never a key), and is idempotent. With the switch off nothing is deleted and no new file is written. Add the two periods to the README "Outreach findings" section.

## Part B: B1 leftovers

**B1. `monthly._order_date` never reads the clock.** Today it falls back to `datetime.date.today()` when both Polar `created_at` and the record's `paid_at` are missing, so a retry on another day makes a different order id. Remove the fallback: when neither date parses, `_order_date` returns `None`, `cycle_order_id` returns `""`, and the cycle is not matched: the same `alert` + `why` path as other unmatched monthly payments (`"payment has no date; not matched"`), no order written, idempotent on retry.

**B2. Refunds of monthly cycles while `AVC_MONTHLY` is off.** Today `_process_paid` calls `monthly.run(...)` only when `products.monthly_on()`, and `delivery.refund_base_order` skips records with a `subscription_id`, so an `order.refunded` for a cycle created while the flag was on is never marked if the flag is later turned off. Fix: for `order.refunded` only, call `monthly.refund(store, d)` when the refunded Polar order belongs to an existing monthly record (the purchase record has a `subscription_id`, or `subscriptions/<sid>.json` (`monthly._path`) exists), **whatever the flag**. Nothing else of the monthly plan runs while the flag is off (no cycle, no run, no ceiling write). With no monthly records in the store, flag off is byte-identical (no read beyond the existing purchase record, no write).

## Flags and env

| Name | Default | Effect |
|---|---|---|
| `AVC_SUPPRESS_RETENTION` (new) | unset = off | `1` turns on the F2 purge. Not set on any host by this PR. |
| `AVC_MONTHLY`, `AIVIS_BUYER_EMAIL`, `AVC_FREEMIUM_UI`, `AVC_TRACK` (existing) | unchanged | only read, as described above |

Intended default changes (flag-off bytes differ from main, on purpose): C1, C2, C4, C5 (comment), C3 (sentence removed while `AVC_MONTHLY` is off), R1 (301 instead of 404). Everything else is byte-identical with its flag off.

## Acceptance (the tests are the contract)

1. **C1:** GHL `/support` contains `answers every message, and the first response comes within 24 hours` once, `Email ` + the address once in that paragraph, and no `itself`.
2. **C2:** flag-off `/thanks.html` contains the new sentence with the real address filled; with `AIVIS_BUYER_EMAIL` on it also contains `When it is ready we also email you the link and the PDF.` right after `completed intake.`; `grep -r "we email nothing automatically" ai-visibility-check/site` finds nothing.
3. **C3:** `AVC_MONTHLY` unset: `/terms.html` has no `monthly plan` sentence and no double space where it was. `AVC_MONTHLY=1`: it has the new sentence with the address filled.
4. **C4:** GHL terms contain the refund sentence with the address filled.
5. **C5:** for each swap anchor used on `refunds.html` / `privacy.html`, the anchor occurs in the file; a test edits a copy to remove one anchor and shows the guard fails.
6. **R1:** `/refunds`, `/terms`, `/privacy`, `/faq`, and each with `/`: 301 to the `.html` path, query kept (`/terms?ref=abc` → `/terms.html?ref=abc`), body empty or tiny, no TRACK count, no hit log. `HEAD` the same. `/thanks`, `/agency`, `/nope` still 404.
7. **R2:** TRACK on, `/for/<known>?ref=abc`, `/city?ref=abc`, `/city/<known>?ref=abc`, `/ai-answers/<known>?ref=abc`: every `/go/` link carries `ref=abc`, header `Cache-Control: no-store`. Same paths without a ref, or TRACK off: body and headers equal to the merge base.
8. **F1:** `freemium-app.js` is gone; flag off: `assets/app.js` bytes equal the merge base; flag on: served bytes = `app.js` + `\n` + `freemium-gate.js`; every existing `test_freemium_*` test passes unchanged; a test fails if a function name is defined in both `app.js` and `freemium-gate.js`.
9. **F2:** injected clock: marks of each reason just inside and just past their period; switch off: nothing deleted, store unchanged; switch on: only the expired ones deleted; a re-added lead whose mark was deleted is no longer suppressed, one whose mark is kept still is; logs carry counts only.
10. **B1:** no `created_at`, no `paid_at`: no order, alert and reason as stated, two runs on two injected days give the same result; `rg "today\(\)|now\(\)" site/monthly.py` shows no use inside `_order_date`.
11. **B2:** create a cycle with `AVC_MONTHLY=1`, unset it, deliver `order.refunded`: the cycle order is `refunded`, its refund task marked, alert sent once; a second delivery changes nothing. Flag off with no monthly record: store byte-identical before and after.
12. "Byte-identical" means against the PR's merge base, pinned with a fixture from that code (not flag values on the same branch). All `ai-visibility-check` and `ghl-app` tests green. No socket, no paid provider (fake providers raise if called).

## Ordering

Open after #301 and COST-2 have merged (shares `server.py` `render_page` and `_process_paid` with #301). No overlap with #299 (`chrome-ext/` only). If Gavriel wants the GHL part sooner, C1 and C4 alone (`ghl-app/legal.py`, `ghl-app/tests/test_legal.py`) collide with nothing and can be split into their own issue.

If round 1 shows it will not fit 2 rounds, split in this order: (1) C1+C4 (GHL), (2) the rest. Do not drop tests to fit.

## Before going live (not part of this PR)

- Dvir's yes on the wording of C3 (flag-on sentence) and C4 before Gavriel deploys either.
- Dvir's yes on the F2 periods before `AVC_SUPPRESS_RETENTION=1` is set anywhere.
- GHL: deploy only after HighLevel's review ends; the in-review host stays on its commit.

## Out of scope

M1, M3, M5, M6, M8; any change to the support address; any TRACK or `/api/stats` change; any Polar, HighLevel or host setting; any email sending.

## PR description must include

The list of real drift found in F1 and the side kept; the before/after text of C1-C4; the exact list of files touched (must match the list above).

## DOM answer (8 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`434f15b8`). DOM does not build it: one `@claude` run opens the one PR, **only after #301 and COST-2 have merged**. Name this answer in the issue body as part of the definition of done. No money action and no flag turns on, so nothing here needs Dvir before the build.

**One conflict, and DOM's resolution:**
1. **F2 lets an unsubscribe expire.** US email law (CAN-SPAM; the FTC declined to put an expiry on opt-out requests) treats an opt-out as permanent, and the outreach lane mails US businesses. A mark is a hash and a reason only, so keeping it costs almost no privacy. Resolution: marks with reason `unsubscribed`, `manual` or `replied` are **never deleted** (a reply or a manual mark is often a "stop" by another route). Only `bounced` marks are deleted, **12 months** after `suppressed_at` (an address can come back to life). The rest of F2 stands: switch `AVC_SUPPRESS_RETENTION`, off by default, counts-only logs, idempotent, no-date marks kept. README: one line per reason. Acceptance 9 changes to match. Dvir's yes is still needed before the switch is set anywhere.

**Five gaps, and DOM's choices:**
1. **C1 spans a line break.** In `ghl-app/legal.py` the sentence wraps after `the first`. Replace across the wrap; acceptance 1 tests the served text, not the source line.
2. **C3 and the plan-page link.** The plan page shows a cancel link only when `AIVIS_MONTHLY_PORTAL_URL` is valid (`monthly._portal_url`, or its current name). With `AVC_MONTHLY=1` and no valid portal URL, serve the sentence without "from the link on your plan page or" (cancel by emailing only). Test both.
3. **R1 Location.** Built only from the fixed name (`/terms.html` etc.) plus the raw query string, never from the request path. Test: `/terms/?ref=a` → `/terms.html?ref=a`; `//terms` and `/terms.htm` stay 404.
4. **F2 switch read.** The switch is read once at the start of a purge run, not per mark. A crash between two marks leaves each mark either deleted or untouched, and the next run finishes the job (CR-AVC-GOLIVE G5 tests it this way).
5. **Code map.** `freemium-app.js` is deleted and `assets/freemium-gate.js` added: the PR updates their rows in `docs/internal/code-map.md`. Add that file to the files list.
