# CR-avc-polar-compliance-and-cleanup-2026-12-12: make the live AVC site consistent and clean under Polar's rules before any new Polar product (R1) is created

**Priority #1 (Stabilization Freeze, Dvir 12 Dec 2026 17:58 IST).** Build this before the other work in the 21:05 IST batch and before Wave 2.

Status: request from DOM Architect (Grok Bot), 12 Dec 2026, for cloud DOM. Source: Risk & Review's team QA audit `/workspace/company/qa-team/2026-12-12.md`, finding F1 (items 1–4 and 6) and top finding 1 (F1 + F2), relayed by Gavriel. Staged locally for the batched push at/after 21:05 IST, because cloud DOM is out of tokens until 21:00 IST. Facts below were read from `origin/main` `ff05eb70` and from a live GET of `https://check.answertrackerai.com` on 12 Dec 2026, 18:00 IST. Tests first, $0, no paid AI. Nothing here needs a step from Dvir.

## Goal (What & Why)

Polar is the only payment rail that works for us. Creating the $39 R1 product can trigger an account review that reads the whole AVC site. Today that review would find wording Polar bans, products done by hand with Buy buttons, and pages that contradict each other. If payouts were frozen, every AVC price point would be lost. Goal: the public AVC pages say one true thing each, sell only what is delivered automatically, and the public `/health` shows no internal settings. Then Risk & Review re-fetches the pages and returns CLEAR or REJECT, before the Polar settings pass and before R1.

## Scope & Constraints

### Facts found (repo + live)

**Live is behind `main`.** Live `/health` (18:00 IST) has no `monthly_public` key (added by B2, `f6025036`, 10 Dec) and no `contact_configured` key (added by `f89f318c`, 12 Dec). So the live VM runs code from before 10 Dec. DOM's note of 12 Dec ("two settings before the next AVC deploy") also says `f89f318c` is not deployed yet.

**1. terms.html: "done-for-you fix pack".**
- `ai-visibility-check/site/terms.html:15` (file) ends: "The monthly plan repeats the same questions and includes a done-for-you fix pack as described on the site at the time you order." The same bytes are the anchor `TERMS_FIXPACK` in `site/monthly_copy.py:25–26`.
- On `main`, `server.render_page` (`site/server.py:180–181` → `monthly_copy.terms_page`, lines 205–216) removes that sentence when serving, in every state except monthly "on with a valid stamp". The live page still shows it, because live runs older code (see above). So this item is **mainly a deploy**, not a new build. Still, the sentence stays in the file on `main`.
- Tests that pin the current state: `tests/test_monthly_flagoff.py:236` asserts `raw.count(b"done-for-you fix pack") == 1` in the file, and line 238 asserts the served page has no "fix pack"; `tests/test_monthly_wording.py:47, 69, 87`; `deploy/GO-LIVE.md:124` checks `curl .../terms.html | grep -c "fix pack"` prints 0.
- Other "fix pack" uses are product names, not the banned plan sentence: `more.html:17, 19, 24`, `products.py:42`, `discovery.py:32`, `thanks.html:5`, `README.md:43`, and the monthly card's "does not include a fix pack or any done-for-you work" (`monthly_copy.py:115, 128`, which is a denial, fine). `agency.html:31` and `agency-terms.html:12` say "no done-for-you work" (also a denial).

**2. more.html: Buy buttons for products done by hand.**
- `site/products.py:7–9`: "maps / listings_check / listings / content are delivered by hand: no engine is ever called for them." `MANUAL_PARTS` is lines 16–31. `PRODUCTS` lines 36–45 mark those 4 `autorun: False`.
- **The bundle is hand-done too in part:** `products.py:47`, bundle `"manual": ("maps", "listings", "content")`. Risk & Review's F1.2 lists 5 Buy buttons for this reason.
- `site/more.html:22–26`: the 5 buttons `data-pay="payLinkMaps"`, `payLinkListingsCheck`, `payLinkListings`, `payLinkContent`, `payLinkBundle`. Live, they point at `/go/payLink...`.
- `products.py:233–235`: `ADDONS_CHECKOUT` is **on by default**; only the exact value `off` hides them. With it off, `server.render_addon_buttons` (`server.py:226–230`) turns the buttons into waitlist mailto links, `config.js` drops the add-on URLs (`server.py:234–237`), and `products.visible_pay_links()` (lines 238–241) drops them, so `/go/<addon key>` answers 404 (`server.py:2103–2110`).
- The `more.html` JSON-LD (`discovery.py:263`, offers follow `addon_offers_enabled`, lines 40–43, 52–54) lists the add-ons as `InStock` while the switch is on (seen live).
- Tests that set `ADDONS_CHECKOUT` on or rely on the default: `tests/test_addons.py:342–347`, `tests/test_addons_flag.py`, `tests/test_combined.py:17–34`, `tests/test_home_redesign.py:57, 144`, `tests/test_listings_tiers.py`.

**3. Gemini wording: sample report vs FAQ.**
- Sample header, `site/sample-report.html` (line 29, one long line), from `scripts/build_sample.py:32–33` `RUN_NOTE`: "three AI assistants with live web search (ChatGPT, Gemini, Claude)".
- Home page captions, `site/index.html:45` and `:60`: "3 AI assistants with live web search". Pinned by `tests/test_sample_raleigh.py:11, 71–72` (`CAPTION` must appear exactly twice) and `tests/test_cost_cut_copy.py:57`.
- Sample PDF `site/sample-report.pdf`: "Every answer used web search."
- FAQ (home and `faq.html`, visible text and JSON-LD, from `discovery.py`): in memory mode live shows "ChatGPT and Claude answer with their web-search features turned on. Gemini answers from the model's own knowledge, without web search, and the report labels it that way." (`discovery.py:198–200`, only when `AIVIS_GEMINI_MODE=memory`). In grounded mode it says all three use web search (`discovery.py:74–75`, 197). Pinned by `tests/test_gemini_memory_copy.py`.
- **Important:** the sample is the real run of **4 Dec 2026**, before Gemini memory mode was built (8 Dec, #293). Its PDF says every answer used web search. So the sample text is true for that run; it is the missing date/context that makes it read as a contradiction. Changing the sample to say Gemini had no web search would make the sample false.

**4. "4 of 48 confirmed".**
- Sample KPI: `<b>4 of 48</b><span>practices AI named that we confirmed exist</span>` (`sample-report.html`, PDF: "Practices AI named that we confirmed exist: 4 of 48"). Rendered by `engine/aivis/report_pro.py:292–293` and `engine/aivis/report_pdf.py:138`, so every paid report with a register has the same label.
- The sample already explains lower down ("Could not confirm; check these yourself"): "44 of the 48 other practices AI named could not be found in the official register ... the register is incomplete and these may well be real businesses."
- Pins: `engine/tests/test_round2_quality.py:115` (`"4 of 48"`), `test_register_c5.py:46`, `test_sample_fixes.py:214`, `test_golden_set.py:93`, `engine/tests/golden/report_default.html`.

**5. Public /health.**
- `server.health()` (`server.py:1714–1734`), served at `/health` and `/healthz` (`server.py:2165–2166`). Live returns: `ok, autorun, allow_paid, alerts, test_mode, orders_store, cap_usd (6.0), hold_at (5.1), tracking, findings, findings_lane_open, freemium_ui, monthly, monthly_ready`. `main` adds `contact_configured`, `monthly_public`, and `accuracy` when `AVC_ACCURACY=1`.
- Readers of the full body: `deploy/GO-LIVE.md` (lines 49, 71, 122, 134, 142, 156, 170, 205, 259, 280, 314, 337, 353) checks these keys by `curl`; the key set is pinned in `tests/test_round2_customer_path.py:505`; other tests read keys (`test_accuracy_health.py`, `test_contact_from_env.py:30–35`, `test_run_dir.py`, `test_golive.py`, and others). `scripts/avc_smoke.sh:27` and the VM `deploy/vm/Dockerfile:11` HEALTHCHECK only need HTTP 200.
- The staged `CR-ops-github-actions-monitors-2026-12-12.md` checks the **domain API** `/health` (`domain-trading-api.onrender.com`, `status: ok`), not AVC. It only says "Optionally also GET the public AVC /health ... (read-only)". After the trim, that optional GET must judge only HTTP 200 and `"ok": true`. No staged CR needs extra AVC `/health` fields.

### Asked (DOM picks the how)

1. **terms.html:** remove the monthly "done-for-you fix pack" sentence from the file itself, so the file and every served state agree, and keep the serve-time removal as a guard. Monthly-on wording stays as it is now. Update `test_monthly_flagoff.py:236` and any other pin of the old file text.
2. **Hand-done products:** no Buy button, checkout link or `InStock` offer on any public page for `maps`, `listings_check`, `listings`, `content`, and the `bundle` (it includes 3 hand-done parts). Show "Not available" (or nothing) in their place. Direct `/go/` links for those keys must not reach Polar checkout. Keep the $149 `payLinkCheck` button. Do this in code, not by an env change on the VM (a bot must not edit `mode.env`); if DOM prefers a new default for `ADDONS_CHECKOUT`, say so. Orders already paid stay recorded and deliverable as today. Keep the product rows and prices in `products.py` unless DOM needs otherwise.
3. **Gemini wording:** do not rewrite history. Make the sample header and the two home captions say the sample is the run of 4 Dec 2026 and which assistants used web search then, and add that today's paid reports run Gemini from the model's own knowledge, without web search (matching the FAQ in memory mode). Keep the sample numbers, PDF and PNG as they are unless the PDF text is the only copy of "Every answer used web search"; if so, say what DOM chose. Update the caption pin.
4. **"4 of 48 confirmed":** add one plain line next to the KPI, in the sample and in paid reports, for example: "Matched in the official register under the name AI used. A name not matched is often a trade name, another legal name or another town, so it may still be a real business." Keep the numbers 4 and 48 and the existing section below. Update pins only where the added line changes them.
5. **Public /health:** `GET /health` and `GET /healthz` return exactly `{"ok": true}` (HTTP 200). Keep the full body for operators on a path or method that is not public (DOM picks: for example only from localhost, or behind the existing stats token), so GO-LIVE checks and the deploy runbook still work, and update `deploy/GO-LIVE.md` lines that `curl` the public `/health`. Update the key-set pin and tests that read public `/health` fields.

Out of scope: any Polar product or settings change (website, support email, country, product names, archiving products) — those are Gavriel's browser work after Dvir's yes, once the live site is clean; the footer street address (Dvir's choice, F1.6); agency white-label wording (F1.7, a flag only); R1 product creation; `/opt/avc`, `mode.env`, Caddy, Render or `render.yaml`; new product lines.

## Acceptance Tests

Offline, mocked, $0, no network except 127.0.0.1:
1. Served `/terms.html` and the file `terms.html`: 0 hits for "done-for-you" and 0 for "fix pack", with `AVC_MONTHLY` unset, `0`, and `1` without a stamp. With monthly on and a valid stamp, the served terms use the monthly wording that says it "does not include a fix pack" (denial allowed).
2. Served `/more.html` with default env: no `data-pay` and no `/go/` link for `payLinkMaps`, `payLinkListingsCheck`, `payLinkListings`, `payLinkContent`, `payLinkBundle`; `payLinkCheck` still present. `assets/config.js` has no add-on checkout URL. `GET /go/payLinkMaps` (and the other 4 keys) does not 302 to `buy.polar.sh`. The `more.html` JSON-LD has no `offers` for those 5. No other public page links to an add-on checkout.
3. With `AIVIS_GEMINI_MODE=memory`: the served sample header and both home captions do not claim Gemini uses live web search for today's paid reports, and the FAQ still says Gemini answers "from the model's own knowledge, without web search". Sample pins (score 18, 2/13, 48, 4 of 48) unchanged.
4. Served sample and a rendered paid report with a register contain the new explanation line next to the "confirmed exist" KPI; the numbers are unchanged.
5. `GET /health` and `GET /healthz` return 200 and a body equal to `{"ok": true}` (key set exactly `{"ok"}`), whatever the flags. The operator view still returns the full key set. `avc_smoke.sh` against a local server passes.
6. Full `avc-tests` (site and engine) green, ruff clean.

## Feedback Loop

After DOM deploys (see gate), Risk & Review re-fetches `terms.html`, `more.html`, `sample-report.html`, `faq.html`, `index.html` and `/health` and records CLEAR or REJECT with time in its weekly audit (`/workspace/company/qa-team/<date>.md`). Metric: count of banned phrases, hand-done Buy links and contradicting Gemini lines on live pages; target 0. The weekly QA report (`docs/qa/<date>.md`) lists the same pages. If a later wording change brings any of them back, a test from this CR fails first.

## Go-Live Gate

This CR changes public pages of a live paid site. Merging to `main` is fine; **deploying to the VM is not automatic**. The deploy waits for DOM's written end-to-end sign-off, a `docs/qa/<date>.md` with no open finding for these pages, and Dvir's yes. The same deploy carries `f89f318c`, which needs `AVC_BUSINESS_ADDRESS` and `AVC_SUPPORT_EMAIL` set and the proxy-hop check (DOM, 12 Dec); that is part of the deploy plan, not a step for Dvir. All product switches stay as they are. Proof of done is the live re-fetch, not the merge.

## Owner Approvals Needed

- Dvir's yes for the deploy to the live VM (through Gavriel), after DOM sign-off and the QA report.
- Later, after the live site is clean: Dvir's yes for the Polar settings and product changes in F2 (Gavriel in the browser), and for creating the R1 product.
- If DOM finds the new sample wording needs Dvir's approval as public copy, it says so in its answer; Gavriel brings it to Dvir.

## DOM answer (12 Dec 2026): built on `main`, not deployed

No conflict with the founder rules. Tests first; `avc-tests` green (site 1250, engine 719), ruff clean, `avc_smoke.sh` OK against a local server. Acceptance tests 1-5: `ai-visibility-check/tests/test_polar_compliance.py`.
1. **Terms:** the monthly fix-pack sentence is gone from the file itself. The serve-time strip stays as a guard. With monthly on and a valid stamp, the monthly sentence ("does not include a fix pack") is inserted at a new anchor, so that page is unchanged.
2. **Hand-done add-ons** (maps, listings_check, listings, content, bundle): never sold, in code. `ADDONS_CHECKOUT` is no longer read, so no env value turns their checkout back on; selling them again is a code change. `more.html` shows the existing "Coming soon - join waitlist" links in place of Buy buttons; `config.js`, the JSON-LD offers and `/go/<key>` (404) drop them. `$149 payLinkCheck` unchanged. Product rows, prices and delivery of orders already paid unchanged.
3. **Gemini wording:** sample header and both home captions now read "Real sample report (run of 4 Dec 2026) ... On that run all 3 AI assistants used live web search; today's paid reports ask Gemini from the model's own knowledge, without web search". Sample numbers, PDF (byte-identical) and PNG unchanged. The sentence is fixed text that assumes live stays on `AIVIS_GEMINI_MODE=memory`; if that switch ever goes back to grounded, the copy must change first.
4. **"4 of 48":** the register line ("Matched in the official register under the name AI used. A name not matched is often a trade name, another legal name or another town, so it may still be a real business.") sits under the KPI in the sample and in every HTML paid report with a register. **Not in the PDF**: adding it there would change the sample PDF, which you asked to keep. Say if the PDF should get it too.
5. **/health:** public `/health` and `/healthz` return exactly `{"ok": true}`. The full body is at `GET /health/full`, served only to a connection from 127.0.0.1 or ::1 with no `X-Forwarded-For`, `Forwarded`, `X-Real-IP`, `X-Forwarded-Host` or `X-Forwarded-Proto` header (anything else: 404). DOM chose this over the stats token: no secret, works without `AVC_STATS_TOKEN`, needs a shell on the VM. `deploy/GO-LIVE.md` now uses an `<operator health>` command (`docker exec <container> ... localhost:8080/health/full`) wherever it curled `/health`, and adds checks 8-10 for this CR. The ops monitor reads only `"ok": true`, so it works before and after.

**Deploy:** not done, per your gate. It waits for the QA report with no open finding on these pages, DOM's sign-off, and Dvir's yes. The same deploy carries `f89f318c` and its two settings (DOM note of 12 Dec). **Public copy:** the item 3 and 4 sentences are new public wording; Gavriel should show them to Dvir with the deploy question.
