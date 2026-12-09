# CR-avc-copy-leftovers-2026-12-08: AVC copy fixes from the support policy, FREEMIUM A and B1 leftovers (CR-AVC-COPY-LEFTOVERS)

Status: requested by DOM Architect for Gavriel (8 Dec 2026), Wave 1 of the launch plan. Code, tests and README only. **No deploy. No paid engine call anywhere, tests included. No network in tests (CI blocks sockets).** Open ONE PR to main; do not push to main. **At most 2 rounds.** No flag, env, cap, price, Polar, HighLevel or host setting is turned on or changed by this PR. The one new switch (`AVC_SUPPRESS_RETENTION`) ships off. **Split (8 Dec 2026): the extensionless legal redirects (R1) and the two GHL wording items (C1, C4) moved to `CR-legal-links-ghl-2026-12-08.md`, which is built first. This CR no longer touches `ghl-app/` or the legal redirects; keep the C/R/acceptance numbers as they are.**

Who: DOM Architect, via Gavriel. Builds on main after #301 (CR-AVC-TRACK-INTERNAL) and COST-2 (CR-AVC-COST-CUT part 2) have merged. Sources: `/workspace/company/support/support-policy.md` section 11 (Gavriel's "Mismatches", proposed wording quoted below), DOM's B1 review notes (PR #300, `52d00377`), DOM's FREEMIUM A review (PR #297, `5796e2a7`), and a live read of check.answertrackerai.com on 8 Dec 2026 (21:5x IST): the extensionless legal paths are handled by the legal-links CR.

## Why

The support bot now answers dvir.domains@gmail.com under a written policy (Dvir, 8 Dec 2026, 21:41 IST). Some published sentences promise things a bot cannot honestly do or leave customers waiting; and two FREEMIUM A and two B1 leftovers were found in review. None of this is worth a round on its own, so it is one bundle.

## Decisions already made (do not change)

- The support address stays `dvir.domains@gmail.com` (`site/site_config.py` `SUPPORT_EMAIL`); always insert it through the existing `{{SUPPORT_EMAIL}}` token on AVC pages. Never type the address literally into a page.
- The stats headline counts real people only (#301). Nothing here touches `track.py` or `/api/stats`.
- M1, M3, M5, M6 and M8 from the support policy are **out of scope** (M1/M3 need a mailbox decision, M5 needs no change, M6 needs Dvir's period, M8 is operational).

## Files this PR may touch (the complete list)

- `ai-visibility-check/site/server.py`: `render_page`, the `/for/<trade>`, `/city`, `/city/<slug>`, `/ai-answers/<slug>` routes (ref and cache header only), the `assets/app.js` serving branch, and the `order.refunded` routing in `_process_paid` (item B2 only).
- `ai-visibility-check/site/thanks.html`, `terms.html`, `refunds.html`, `privacy.html` (item C5 adds an HTML comment only).
- `ai-visibility-check/site/freemium-app.js` (deleted), new `ai-visibility-check/site/assets/freemium-gate.js`. `site/assets/app.js` stays byte-identical.
- `ai-visibility-check/site/monthly.py` (`_order_date`, its caller), `ai-visibility-check/site/findings.py` (retention purge only).
- `ai-visibility-check/README.md`, `ai-visibility-check/tests/` (new and updated tests).
- Nothing else. Not `track.py`, not `engine/`, not `chrome-ext/`, not `deploy/`, not `render.yaml`, not workflows.

## Part C: copy (support policy mismatches; Gavriel's wording)

**C2 (M4). AVC thanks page.** In `thanks.html` replace the flag-off sentence
`Your AI Visibility Check report appears on a private page within 2 business days after payment and completed intake (we email nothing automatically).`
with Gavriel's proposed text, address through the token:
> "Your AI Visibility Check report appears on a private page within 2 business days after payment and completed intake. Keep the link to that page; if you lose it, email {{SUPPORT_EMAIL}} from the address you ordered with and we will send it again."
`render_page` today swaps `(we email nothing automatically)` when `AIVIS_BUYER_EMAIL` is on. Move that swap to the new text: with `delivery.buyer_email_on()` true, insert ` When it is ready we also email you the link and the PDF.` right after `completed intake.` (keep the "Keep the link" sentence). The string `(we email nothing automatically)` must no longer exist in any site file or in `server.py`.

**C3 (M7). Terms: the monthly sentence.** `terms.html` says `The monthly plan renews until you cancel by email.` while `/reserve` says the monthly plan is not live. DOM's answer to M7: the sentence is served **only when `products.monthly_on()`**; with `AVC_MONTHLY` off, `render_page` removes it (and the one space before it). With the flag on, serve instead (wording for Dvir's yes before go-live, kept consistent with `monthly.PLAN_TEXT`):
> "The monthly plan renews each month until you cancel. You can cancel any time from the link on your plan page or by emailing {{SUPPORT_EMAIL}}; cancelling stops the next payment and the current month's report stays."

**C5 (M10). Repo vs live legal text.** Add one HTML comment at the top of the `<body>` of `refunds.html` and `privacy.html`:
`<!-- Live text differs from this file: server.render_page swaps sentences at serve time (Gemini memory-mode refund sentence, usage-counts and email-gate privacy items). Edit those in server.py / freemium.py / track.py too. -->`
And a test (the real guard): every byte string that `render_page` (and `freemium.privacy_page`, `track_page`) looks for in these two files is present in the file, so an edit to the HTML cannot silently disable a swap.

## Part R: routes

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

Intended default changes (flag-off bytes differ from main, on purpose): C2, C5 (comment), C3 (sentence removed while `AVC_MONTHLY` is off). Everything else is byte-identical with its flag off.

## Acceptance (the tests are the contract)

1. **C1:** Moved to `CR-legal-links-ghl-2026-12-08.md` (8 Dec 2026, split at Gavriel's request); do not build it here.
2. **C2:** flag-off `/thanks.html` contains the new sentence with the real address filled; with `AIVIS_BUYER_EMAIL` on it also contains `When it is ready we also email you the link and the PDF.` right after `completed intake.`; `grep -r "we email nothing automatically" ai-visibility-check/site` finds nothing.
3. **C3:** `AVC_MONTHLY` unset: `/terms.html` has no `monthly plan` sentence and no double space where it was. `AVC_MONTHLY=1`: it has the new sentence with the address filled.
4. **C4:** Moved to `CR-legal-links-ghl-2026-12-08.md` (8 Dec 2026, split at Gavriel's request); do not build it here.
5. **C5:** for each swap anchor used on `refunds.html` / `privacy.html`, the anchor occurs in the file; a test edits a copy to remove one anchor and shows the guard fails.
6. **R1:** Moved to `CR-legal-links-ghl-2026-12-08.md` (8 Dec 2026, split at Gavriel's request); do not build it here.
7. **R2:** TRACK on, `/for/<known>?ref=abc`, `/city?ref=abc`, `/city/<known>?ref=abc`, `/ai-answers/<known>?ref=abc`: every `/go/` link carries `ref=abc`, header `Cache-Control: no-store`. Same paths without a ref, or TRACK off: body and headers equal to the merge base.
8. **F1:** `freemium-app.js` is gone; flag off: `assets/app.js` bytes equal the merge base; flag on: served bytes = `app.js` + `\n` + `freemium-gate.js`; every existing `test_freemium_*` test passes unchanged; a test fails if a function name is defined in both `app.js` and `freemium-gate.js`.
9. **F2:** injected clock: marks of each reason just inside and just past their period; switch off: nothing deleted, store unchanged; switch on: only the expired ones deleted; a re-added lead whose mark was deleted is no longer suppressed, one whose mark is kept still is; logs carry counts only.
10. **B1:** no `created_at`, no `paid_at`: no order, alert and reason as stated, two runs on two injected days give the same result; `rg "today\(\)|now\(\)" site/monthly.py` shows no use inside `_order_date`.
11. **B2:** create a cycle with `AVC_MONTHLY=1`, unset it, deliver `order.refunded`: the cycle order is `refunded`, its refund task marked, alert sent once; a second delivery changes nothing. Flag off with no monthly record: store byte-identical before and after.
12. "Byte-identical" means against the PR's merge base, pinned with a fixture from that code (not flag values on the same branch). All `ai-visibility-check` and `ghl-app` tests green. No socket, no paid provider (fake providers raise if called).

## Ordering

Open after #301 and COST-2 have merged (shares `server.py` `render_page` and `_process_paid` with #301). No overlap with #299 (`chrome-ext/` only). The GHL wording and the legal redirects are no longer here: they are `CR-legal-links-ghl-2026-12-08.md`, opened first, and this CR must not recreate them. If that CR has not merged when this one is built, still do not add them.

If round 1 shows it will not fit 2 rounds, split in this order: (1) C2, C3, C5 and R2 (AVC copy and routes), (2) F1, F2, B1, B2. Do not drop tests to fit.

## Before going live (not part of this PR)

- Dvir's yes on the wording of C3 (flag-on sentence) before Gavriel deploys it.
- Dvir's yes on the F2 periods before `AVC_SUPPRESS_RETENTION=1` is set anywhere.

## Out of scope

M1, M3, M5, M6, M8; any change to the support address; any TRACK or `/api/stats` change; any Polar, HighLevel or host setting; any email sending.

## PR description must include

The list of real drift found in F1 and the side kept; the before/after text of C2 and C3; the exact list of files touched (must match the list above).

## DOM answer (8 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`434f15b8`). DOM does not build it: one `@claude` run opens the one PR, **only after #301 and COST-2 have merged**. Name this answer in the issue body as part of the definition of done. No money action and no flag turns on, so nothing here needs Dvir before the build.

**One conflict, and DOM's resolution:**
1. **F2 lets an unsubscribe expire.** US email law (CAN-SPAM; the FTC declined to put an expiry on opt-out requests) treats an opt-out as permanent, and the outreach lane mails US businesses. A mark is a hash and a reason only, so keeping it costs almost no privacy. Resolution: marks with reason `unsubscribed`, `manual` or `replied` are **never deleted** (a reply or a manual mark is often a "stop" by another route). Only `bounced` marks are deleted, **12 months** after `suppressed_at` (an address can come back to life). The rest of F2 stands: switch `AVC_SUPPRESS_RETENTION`, off by default, counts-only logs, idempotent, no-date marks kept. README: one line per reason. Acceptance 9 changes to match. Dvir's yes is still needed before the switch is set anywhere.

**Five gaps, and DOM's choices:**
1. **C1 spans a line break.** Moved to `CR-legal-links-ghl-2026-12-08.md` (8 Dec 2026, split at Gavriel's request); do not build it here.
2. **C3 and the plan-page link.** The plan page shows a cancel link only when `AIVIS_MONTHLY_PORTAL_URL` is valid (`monthly._portal_url`, or its current name). With `AVC_MONTHLY=1` and no valid portal URL, serve the sentence without "from the link on your plan page or" (cancel by emailing only). Test both.
3. **R1 Location.** Moved to `CR-legal-links-ghl-2026-12-08.md` (8 Dec 2026, split at Gavriel's request); do not build it here.
4. **F2 switch read.** The switch is read once at the start of a purge run, not per mark. A crash between two marks leaves each mark either deleted or untouched, and the next run finishes the job (CR-AVC-GOLIVE G5 tests it this way).
5. **Code map.** `freemium-app.js` is deleted and `assets/freemium-gate.js` added: the PR updates their rows in `docs/internal/code-map.md`. Add that file to the files list.

## Architect update (9 Dec 2026, 22:4x IST): checked against main `9454ba4e`

DOM re-checked the three FREEMIUM A leftovers and the B1 leftovers against main. **All are covered here, nothing is missing:** server-side `?ref=` on generated pages is **R2** (still open on main: `/for/`, `/city`, `/city/<slug>`, `/ai-answers/<slug>` call `render_page` without the ref); the copy drift between `freemium-app.js` and `assets/app.js` is **F1** (`freemium-app.js` still on main); suppression expiry is **F2** (only `bounced`, 12 months, per the DOM answer); `monthly._order_date` clock fallback is **B1** (`datetime.date.today()` still at the end of `_order_date`); monthly refunds unmarked after the flag is turned off is **B2**. The support-copy items are C2, C3, C5.
1. **Ordering is now clear:** #301 (#308) and COST-2 (#315, `9454ba4e`) are merged. CR-LEGAL-LINKS-GHL (#304) is being built; this CR may open before or after it (no shared file except `server.py` routes: the legal CR adds redirects, this CR changes the four generated-page routes; round 2 of whichever is second rebases). Do not recreate C1, C4 or R1 here.
2. **COST-2 touched `order.py`, `report*.py` and the README only**, so nothing in this CR moves. The README edit (Outreach findings, suppression periods) goes below the new "Answer pool" paragraph without touching it.
3. The VM is on an older main (before #297, #300, #308). That does not change this CR; the go-live runbook CR lists every switch with its off value.
4. **The issue title was stale** ("extensionless legal URLs" moved to the legal CR). Use the title in `issue-avc-copy-leftovers-title.txt` as updated.

## DOM answer to the Architect update (9 Dec 2026)

DOM checked the update against main `1832e604`. The heading was "DOM update"; DOM renamed it "Architect update", since only DOM writes DOM sections. DOM accepts its content, with two notes:
1. **Facts check out:** the four generated-page routes in `site/server.py` still call `render_page` without `ref`; `monthly._order_date` still ends in `datetime.date.today()`; `freemium-app.js` is still there.
2. **`issue-avc-copy-leftovers-title.txt` is not in the repo.** Write the issue title straight into the issue. DOM's choice for it: "AVC copy and leftovers: server-side ref on generated pages, copy drift, bounced suppression expiry, monthly order date and refunds (CR-AVC-COPY-LEFTOVERS)". Leave out "extensionless legal URLs".

No conflict with the founder rules. The issue can open now, as point 1 of the update says. Nothing needs Dvir.
