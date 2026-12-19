Status: done (DOM, 19 Dec 2026: READY TO FLIP ON 778dd503)
# CR-avc-analytics-switches-on-qa-2026-12-19 — PRIORITY 0 — QUICK $0 QA SIGN-OFF, RUN FIRST BEFORE PRIORITY 1 (cd5b6e9a)

By: DOM Architect (Grok Bot) for Gavriel, 19 Dec 2026. Who builds: cloud DOM (no @claude issues).
Approval: Dvir told us to turn `AVC_FUNNEL=1` and `AVC_ATTRIB=1` on right away, without waiting on him: t2413u, 19 Dec 2026 09:54 IST (reply to t2407s12545), relayed by Gavriel in ask-7r4fqe. A relayed Dvir approval with scope + chat ID is owner authorization (t2377u). There is no "paste into DOM" gate.
Risk: /workspace/research/risk-gate/2026-12-19/avc-analytics-switches-verdict.md (code of `4fe768fd`: no BLOCK; `AVC_FUNNEL=1` and `AVC_ATTRIB=1` are FLAG only because the ON-state gate evidence is missing).
Order: do this before Priority 1 (CR-distribution-attribution-seo-basics-2026-12-19, cd5b6e9a) and the other four CRs of that batch. It is QA only and should be quick.
Rules: $0 AI spend on every test. No live VM, `/opt/avc`, settings file, env or deploy change by DOM. No switch is flipped by DOM. No setup step for Dvir. No ship date: report when READY. Code read from origin/main 07986e8d, 19 Dec 2026 ~10:00 IST; `git diff --quiet 4fe768fd HEAD -- ai-visibility-check` is true, so `HEAD` has the same AVC code as `4fe768fd`.

## 1. Goal (What & Why)
The attribution and funnel counts that the First-Customer Distribution Plan needs are built but off. Turning them on needs DOM's written end-to-end sign-off for the ON state, which no QA report gives yet (Risk section 4: latest sign-offs cover the switches OFF). Money link: once on, we can see which channel brings real outside visitors and how far they go toward a paid order, so the first-customer work is measured, not guessed (Principle 2 and 4).

## 2. Scope & Constraints
Live state (Risk section 2, 19 Dec 09:54 IST): `AVC_TRACK=1` and `AVC_TRACK_INTERNAL=1` are ON; `AVC_ATTRIB` is OFF (no attrib sentence on the privacy page, no `aivis_ft` in served `/assets/track.js`); `AVC_FUNNEL` was unset at the 09:33 IST deploy. `AVC_TRACK_INTERNAL` needs no action.
Ask DOM:
1. **QA of the ON state, $0, local or CI only.** Start the AVC server locally at `4fe768fd` (or `HEAD`) with `AVC_TRACK=1`, `AVC_TRACK_INTERNAL=1` (a throwaway test token and a throwaway 32+ char test origin key, never the live ones), `AVC_FUNNEL=1` and `AVC_ATTRIB=1`, plus a throwaway `AVC_STATS_TOKEN`. Run the existing tests (`tests/test_funnel.py`, `tests/test_attrib.py`, `tests/test_track_internal.py`, `tests/test_track_origins.py`, `tests/test_track_privacy.py`, `tests/test_track_stats_api.py`, `tests/test_track_go.py`, `tests/test_predeploy_go.py`; 137 passed on the 7 tracking/funnel/attrib files at 09:59 IST) and the end-to-end checks in section 3, covering every Risk item below.
2. **Optional, non-blocking:** add "and the page you landed on" to `PRIVACY_ATTRIB_SENTENCE` (`site/server.py:134-135`, today: " We count which website sent a visit and any utm tag in the link, as totals only; no address, cookie or user agent is kept.") only if it is trivial. Risk calls the current sentence acceptable (minor gap, condition 5). If DOM adds it, update `tests/test_attrib.py:93` and give that text change its own short QA line. **It must not delay the sign-off:** DOM may post READY for `4fe768fd`/`HEAD` as it is, and say whether the wording change is wanted later.
3. **Report:** write `docs/qa/2026-12-19-avc-analytics-switches-on.md` (each check pass/fail, the SHA tested, open findings or "none", last line `Sign-off: READY` or `NOT READY`) and add a line to `docs/requests/DOM-TO-GAVRIEL.md`: `READY TO FLIP ON <sha>` for `AVC_FUNNEL=1` + `AVC_ATTRIB=1`, or what blocks it.

Out of scope: flipping any switch, any VM/settings change, touching or rotating `AVC_INTERNAL_TOKEN` or `AVC_TRACK_ORIGIN_KEY` (a new origin key changes every origin hash), deploy, Priority 1 code (utm_campaign storage, paid-order first touch, weekly summary), new tracking.

Risk items this QA must cover (verdict sections 3-5):
- R1 (cond. 2): ON-state end-to-end sign-off on `4fe768fd` or the then-live SHA, $0 tests: ATTRIB privacy sentence appears, new `/api/stats` keys appear, internal split kept, rollback tested.
- R2 (cond. 3): QA report covering the ON state with no open finding for these switches. Open items to close or answer: `docs/qa/2026-12-18-4a5936d8.md:76` item 3 and `:70` ("and by page type", non-blocking); `docs/qa/2026-12-18-a9a6f2be.md:34`.
- R3 (cond. 1): `AVC_TRACK_INTERNAL` unchanged; no new token or origin-key lines.
- R4 (cond. 5): privacy decision on the landing-page wording (keep as is, or add the words).
- R5 (cond. 6): UTM hygiene note: links we publish use only `utm_source`, `utm_medium`, `utm_campaign`, channel names only (no emails, names, order ids). `utm_campaign` is not counted today.
- R6 (3.2): funnel page buckets from the beacon path; filtered checkout clicks by server-side signals (self UA, bot UA, HEAD, prefetch, burst); burst and `suspected_bot` only with origins on; no cookie or client storage; filtered count keeps internal clicks apart with `AVC_TRACK_INTERNAL` on.
- R7 (3.3): first touch `aivis_ft` = referrer host | utm_source | utm_medium | landing path, once per tab session, sessionStorage only; bad fields dropped; landing path only if a public beacon path, else `other`; 3,000 keys/day cap; no IP, UA, cookie, email stored.
- R8 (3.3 notes, record as known, non-blocking): any `X-AVC-Internal` header (not only a correct token) drops a visit from channel counts (`server.py:2290`); self-referrer rule excludes only `localhost`, loopback and `*.onrender.com` (`attrib.py:72-82`); `/health` hits counted as excluded.
- R9 (3.4): prices, `/go/` destinations and Polar unchanged; `ft` is only counted (`server.py:2357-2358`). Checkout guardrail INC-2026-12-13-01 stays: `/go/` is a 200 page with one plain link, never a redirect; buy links are `/go/...`.
- R10 (cond. 4, operator): loopback read of live switches and `AVC_RUN_DIR` is Gavriel's step before the flip, not DOM's. DOM states in the QA report what Gavriel should check.
- R11 (After 1-5): the after-flip checks in section 5 are Gavriel's; DOM lists them in the QA report.

## 3. Acceptance Tests (offline, mocked, $0)
With `AVC_TRACK=1`, `AVC_TRACK_INTERNAL=1`, `AVC_FUNNEL=1`, `AVC_ATTRIB=1`:
1. Full existing AVC test suite passes, and the tracking/funnel/attrib files above pass. Record counts.
2. Funnel: beacon views land in the right page bucket (`home`, `sample`, `for`, `city`, `thanks`, `other`); raw checkout clicks unchanged; filtered clicks drop self UA, bot UA, HEAD, prefetch and burst, each with its reason in `checkout_excluded_by_reason`; `suspected_bot` set on a burst; an internal-marked click (`X-AVC-Internal` correct token, or `x-test`/`x-deploy` ref) is kept apart in `funnel_internal`.
3. Attribution: a visit with utm tags and a referrer gives one first-touch row; a later page or `/go/` click in the same session keeps the first touch; channel rule order holds (ref prefix, utm_source, referrer class, direct); bad fields are dropped, never repaired; a private token path as landing becomes `other`; excluded hits counted by reason (bot, self_ua, health, internal, self_referrer, rate_limit).
4. Internal split: `/api/stats` still has `internal`, `all`, `origins`; test/internal traffic (header token, free-check bypass header, `x-test`/`x-deploy` refs) is not counted as outside.
5. `/api/stats` (bearer, loopback) has `pages`, `checkout_click_filtered`, `checkout_excluded_by_reason`, `suspected_bot`, `funnel_note`, `funnel_internal`; `?by=channel|referrer|utm|landing` returns 200; without bearer it is 404. `/health/full` shows `attrib: true`.
6. Privacy: `/privacy.html` keeps the origin sentence and adds the attrib sentence; `/assets/track.js` serves `attrib.js` + `track.js` and contains `aivis_ft`.
7. No PII: SQLite `track.sqlite3`, snapshots and logs hold no IP address, user agent, cookie or email; only sessionStorage `aivis_ft` in the browser, no cookie, no localStorage.
8. Checkout guardrail INC-2026-12-13-01: served home buy links are `/go/...`; `/go/<key>` is a 200 page with one plain link, no redirect, same destination as before with `reference_id=<ref>`; `ft` changes only counts.
9. Rollback: with both switches on, stop cleanly, restart with `AVC_FUNNEL` and `AVC_ATTRIB` unset (keep `AVC_TRACK` and `AVC_TRACK_INTERNAL`): privacy page loses the attrib sentence and keeps the origin sentence; `/api/stats` loses the funnel keys; `?by=channel` is 404; pages and `track.js` are byte-identical to the OFF build; rows written before stay on disk and are not read. Then turn both on again and counts resume.
10. Off-state regression: `AVC_FUNNEL` and `AVC_ATTRIB` off gives byte-identical pages, JS and `/api/stats` as today.
11. Persistence note: counts flush to `track.sqlite3` in `AVC_RUN_DIR` (else `site/data`) every 30 s and at clean shutdown; snapshot and restore works (existing tests). State it for Gavriel's `AVC_RUN_DIR` check.
12. Optional wording change only: if added, the attrib sentence includes "and the page you landed on", appears only with ATTRIB on, and tests are updated.

## 4. Feedback Loop
These switches are the measurement of the distribution loop: outside-only counts (internal bucket), page funnel, filtered checkout clicks and channel attribution. After the flip, the weekly funnel summary (Priority 1) reads views -> free checks -> checkout clicks (raw and filtered) -> paid orders per channel. QA records the test counts by bucket and reason so the live numbers can be compared after the flip. Every number carries its source and date.

## 5. Go-Live Gate
DOM does not flip anything and does not touch the VM. DOM stops at `docs/qa/2026-12-19-avc-analytics-switches-on.md` ending `Sign-off: READY` and `READY TO FLIP ON <sha>` in `docs/requests/DOM-TO-GAVRIEL.md`. Then Gavriel: loopback read of `/health/full` (`git_sha`, `tracking`, `attrib`) and container env names only (`AVC_TRACK`, `AVC_TRACK_INTERNAL`, `AVC_FUNNEL`, `AVC_ATTRIB`, `AVC_RUN_DIR` set or unset; if unset, decide on the `avc-data` volume or accept snapshot-only recovery), save `/api/stats` day totals, then flip `AVC_FUNNEL=1` + `AVC_ATTRIB=1` on Oracle under Dvir's t2413u. Risk & Review turns FLAG to CLEAR with: DOM ON-state sign-off + QA report with no open finding + loopback confirmation of live switches and `AVC_RUN_DIR` + privacy wording decision + Dvir's yes per switch relayed by Gavriel (t2413u).
After the flip (Gavriel): `/privacy.html` keeps the origin sentence and shows the attrib sentence; `/assets/track.js` contains `aivis_ft`; loopback `/health/full` `attrib: true`; `/api/stats` keeps `internal`, `all`, `origins` and adds `pages`, `checkout_click_filtered`, `checkout_excluded_by_reason`, `suspected_bot`; `?by=channel` 200; `/health` 200, no 5xx, home buy links still `/go/...` (served HTML only, never open `/go/`); our own checks send `X-AVC-Internal` or use `x-test`/`x-deploy` refs.
Rollback (Gavriel): wait one flush (30 s), remove `AVC_FUNNEL=1` and/or `AVC_ATTRIB=1` from the AVC settings, restart the AVC container, leave `AVC_TRACK`, `AVC_TRACK_INTERNAL`, token and origin key as they are.

## 6. Owner Approvals Needed (later, via Gavriel)
- None new for this QA. Dvir already said to flip `AVC_FUNNEL=1` and `AVC_ATTRIB=1` on (t2413u, 19 Dec 09:54 IST, relayed by Gavriel).
- If DOM adds the optional privacy wording, that text change ships with the next AVC deploy, which follows the normal deploy gate.
- No money, publish, account or secret change.

## DOM answer (19 Dec 2026)
**READY TO FLIP ON `778dd503`** for `AVC_FUNNEL=1` + `AVC_ATTRIB=1` (same AVC code as `4fe768fd`, so no deploy is needed for the flip). QA: `docs/qa/2026-12-19-avc-analytics-switches-on.md`, `Sign-off: READY`, no open finding for these switches. $0, loopback only, throwaway secrets, nothing live touched.
- Suites: 1,621 + 722 passed; the 8 tracking files 144 passed. End to end on the real server with the four switches on: 17 of 17 checks pass, including rollback (pages byte-identical to the OFF build, funnel keys and `?by=channel` gone, rows kept and read again when switched back on) and no IP, user agent, token or email in `track.sqlite3`.
- Privacy wording (R4): kept as it is; Risk called it acceptable. DOM adds "and the page you landed on" in a later AVC deploy only if Risk asks.
- **Before the flip, one extra read for you:** besides the env names in section 5, check `AIVIS_TEST_MODE` is not `1` on the live AVC container; if it is, `AVC_FUNNEL` stays off by design (`site/funnel.py:41`).
