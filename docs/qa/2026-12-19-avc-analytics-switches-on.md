# QA: AVC analytics switches ON (`AVC_FUNNEL=1` + `AVC_ATTRIB=1`), 19 Dec 2026

Answers `docs/requests/CR-avc-analytics-switches-on-qa-2026-12-19.md` (Priority 0). $0: no AI call, no live request, no `/go/` or Polar URL, nothing on the VM touched, no switch flipped.

**SHA tested:** `778dd503` (main). `git diff --quiet 4fe768fd HEAD -- ai-visibility-check` is true, so this is the same AVC code as `4fe768fd`.

**How:** (1) the full AVC suites; (2) an end-to-end run of the real server (`site/server.py`) on loopback with `AVC_TRACK=1`, `AVC_TRACK_INTERNAL=1`, `AVC_FUNNEL=1`, `AVC_ATTRIB=1`, a throwaway internal token, a throwaway 40-character origin key, a throwaway stats bearer and a temp `AVC_RUN_DIR`. None of the live values was used or read.

## Results

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Full suites | PASS | `ai-visibility-check/tests` 1,621 passed, 2 skipped; `engine/tests` 722 passed; the 8 tracking/funnel/attrib/go files 144 passed |
| 2 | Funnel: page buckets, raw vs filtered checkout clicks, each exclusion reason, `suspected_bot` on a burst, internal clicks in `funnel_internal` | PASS | `tests/test_funnel.py` (in the 144); e2e: `pages`, `checkout_click_filtered`, `checkout_excluded_by_reason`, `suspected_bot`, `funnel_internal` present |
| 3 | Attribution: first touch kept for the session, rule order, bad fields dropped, private path -> `other`, exclusions by reason | PASS | `tests/test_attrib.py`; e2e: 5 views with one utm first touch -> channel `newsletter` 5; a view with bad fields -> `direct` (dropped, not repaired); bot 1, internal 2, health 2 under `excluded_by_reason`, never as visitors |
| 4 | Internal split kept | PASS | e2e `/api/stats` has `internal`, `all`, `origins`; the `x-test` ref view and the `X-AVC-Internal` view are in `internal`, not outside |
| 5 | `/api/stats` keys, `?by=channel|referrer|utm|landing` 200, no bearer 404, `/health/full` `attrib: true` | PASS | e2e |
| 6 | Privacy page: origin sentence kept + attrib sentence; `/assets/track.js` contains `aivis_ft` | PASS | e2e |
| 7 | No PII on disk | PASS | e2e: full SQL dump of `track.sqlite3` has no IP, user agent, token, origin key or `@`. Browser side: `assets/attrib.js` uses sessionStorage `aivis_ft` only, no cookie, no localStorage |
| 8 | Checkout guardrail INC-2026-12-13-01 | PASS | `tests/test_track_go.py`, `tests/test_predeploy_go.py` (local test server only, no live `/go/`); served home buy links are `/go/payLinkCheck` with `data-pay` first |
| 9 | Rollback: stop, restart with both unset | PASS | attrib sentence gone, origin sentence kept; funnel keys gone; `?by=channel` 404; `/`, `/privacy.html`, `/assets/track.js`, `/faq.html`, `/sample-report.html` byte-identical to the OFF build; rows stay on disk; switched on again, the earlier rows are read and counting resumes |
| 10 | OFF-state regression | PASS | OFF `/api/stats` keys identical before and after (`all, from, generated_at, internal, ok, origins, rows, to, totals`); page pins unchanged (`tests/test_page_pins.py`) |
| 11 | Persistence | PASS | counts reach `track.sqlite3` in `AVC_RUN_DIR` at a clean SIGTERM stop (atexit flush) and every 30 s; snapshot/restore tests pass |
| 12 | Optional wording | Not done | see R4 |

## Risk items
- **R1, R2:** covered above. Old open items: `docs/qa/2026-12-18-4a5936d8.md:76` item 3 ("`AVC_FUNNEL` is off") closes with this sign-off plus the flip; `:70` "and by page type" is answered under R4; `docs/qa/2026-12-18-a9a6f2be.md:34` item 3 is the same funnel item, closed the same way (the M18 alert gap there is not about these switches and stays open).
- **R3:** `AVC_TRACK_INTERNAL` unchanged; no token or origin-key line added or changed.
- **R4 (privacy wording):** DOM keeps the sentence as it is for this flip; Risk called it acceptable. Adding "and the page you landed on" is a one-line text change DOM can make in the next AVC deploy if Risk wants it; it is not needed for READY.
- **R5 (UTM hygiene):** links we publish use only `utm_source`, `utm_medium`, `utm_campaign`, with channel names only (no email, name or order id). `utm_campaign` is not counted today (Priority 1 adds it).
- **R6, R7:** covered by checks 2, 3 and 7.
- **R8 (known, non-blocking):** any `X-AVC-Internal` header, even a wrong value, drops a visit from channel counts (`site/server.py:2290`). Our own host as referrer is dropped in the browser (`attrib.js`) and on the server only when it matches the request `Host` or `AIVIS_PUBLIC_BASE_URL`; the fixed list is `localhost`, loopback and `*.onrender.com` (`attrib.py:72-82`). `/health` hits are counted as excluded.
- **R9:** prices, `/go/` destinations and Polar unchanged; no file changed.
- **R10 (Gavriel, before the flip, loopback only):** `/health/full` -> `git_sha`, `tracking: true`; container env names only: `AVC_TRACK`, `AVC_TRACK_INTERNAL`, `AVC_FUNNEL`, `AVC_ATTRIB`, `AVC_RUN_DIR` (set or unset). If `AVC_RUN_DIR` is unset, counts live in `site/data` inside the container and survive a restart only through the snapshot: decide on the `avc-data` volume or accept that. **Also check `AIVIS_TEST_MODE` is not `1`:** with it set, `AVC_FUNNEL` stays off by design (`site/funnel.py:41`). Save the `/api/stats` day totals first.
- **R11 (Gavriel, after the flip):** `/privacy.html` shows both sentences; `/assets/track.js` contains `aivis_ft`; loopback `/health/full` `attrib: true`; `/api/stats` keeps `internal`, `all`, `origins` and adds `pages`, `checkout_click_filtered`, `checkout_excluded_by_reason`, `suspected_bot`; `?by=channel` 200; `/health` 200, no 5xx; home buy links still `/go/...` (read the HTML, never open `/go/`); our own checks send `X-AVC-Internal` or use `x-test`/`x-deploy` refs. Rollback: wait 30 s for a flush, remove the two lines, restart the AVC container, leave everything else.

## Open findings
None for these switches.

Sign-off: READY
