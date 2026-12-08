# CR-avc-track-internal-2026-12-08: AVC usage counts, keep our own traffic apart from real visitors (CR-AVC-TRACK-INTERNAL)

Status: requested by Gavriel (8 Dec 2026, 21:24 IST) for Dvir's daily report. Code, tests and README only. **No deploy. No paid engine call anywhere, tests included. No network in tests (CI blocks sockets).** Open ONE PR to main; do not push to main. **At most 2 rounds.** **No flag, env, cap, price, Polar or host setting is turned on or changed by this PR:** the new switch `AVC_TRACK_INTERNAL` ships off, and the two new secrets are not set anywhere by this PR.

Who: DOM Architect, via Gavriel. Builds on main (`ai-visibility-check/`), which has TRACK (#285, `3f99a35f`, CR `docs/requests/CR-avc-track-2026-12-08.md`), FINDING (#289), r3 (#291), GEMINI-MEMORY (#293), COST-1 (#295, `af0f2a04`) and FREEMIUM A with its TRACK follow-ups (#297, `5796e2a7`).

## Why

Dvir's daily report shows our own traffic as real people. Gavriel read `/data/run/track.sqlite3` on the VM (8 Dec, UTC day): source `direct` has `view_raw` 37, `view` 1, `check_start` 7, `check_done` 7. The 7 free checks are almost certainly ours: the outreach pre-checks and the QA runs both POST `/api/check`. Today TRACK stores counts only, keyed by (UTC day, source), with no way to tell who sent a request. So we need (1) a separate `internal` bucket for our traffic, (2) a coarse, privacy-safe origin for each counted event, so repeat visits from our own box stand out, and (3) the existing numbers left exactly as they are.

## What exists today (build on it; names are on main `5796e2a7`)

- `site/track.py`: `KINDS` = `view_raw`, `view`, `check_start`, `check_done`, `check_done_email`, `checkout_click`, `paid_order`, `renewal`. `record(kind, ref="")` adds to in-memory counters `_MEM[(day, source)]`; `source_for` maps the ref to `direct` (no ref), `other` (not allowed, or past 2,000 sources a day) or the ref. SQLite `DATA/track.sqlite3` (`DATA` = `server.run_dir()`), one table `counts` with primary key (day, source), created with `CREATE TABLE IF NOT EXISTS`. The flush is every 30 s and at clean shutdown (`atexit`). The daily snapshot `analytics/<day>.json` in the private orders store holds `{"day", "rows": [...]}` (create-only); `restore` reads snapshots back when a day has no rows on this machine.
- Call sites of `track.record` in `site/server.py`: `_pv` (`view_raw`, ref from the query via `refs.ref_from_target`); `_beacon` (`view`, ref from the `POST /api/t` JSON body); `_go` (`checkout_click`, ref from `ref` or `reference_id` in the query); `POST /api/check` (`check_start` on all three outcomes `instant`, `queued`, `saved`); `track_done` (`check_done`, `check_done_email`), called inline for `instant` and from the background `free_job` through `req["_track"] = (ref, has_email)`; the FREEMIUM A email gate (`check_done_email`, ref from the in-memory hold `freemium.HELD[job]["ref"]`); `_process_paid` (`paid_order` / `renewal`, source `attr_ref` = Polar `metadata.reference_id`). `site/findings.py` counts a `view` for a lead page `/f/<token>?ref=email-<lead_id>`.
- `GET /api/stats` (`track.stats`): `Authorization: Bearer <AVC_STATS_TOKEN>` (24+ chars, constant time); flag off, token unset, short or wrong: 404. Query `from`, `to`, `source`, `group`. Response keys `ok`, `from`, `to`, `generated_at`, `rows`, `totals`; each row has `page_views`, `page_views_raw`, `free_check_starts`, `free_check_completions`, `free_check_completions_with_email`, `checkout_clicks`, `paid_orders`, `renewals`, `first_seen`, `last_seen` (`FIELDS`).
- Existing internal markers:
  - **Free-check bypass:** `bypass_ok(headers)` in `site/server.py`. Header `X-AVC-Test-Token` equal to env `AVC_TEST_BYPASS_TOKEN` (24+ chars, constant time, header only). It skips the per-hour and concurrent limits on `/api/check`. Each use logs `bypass_used` and the lead file gets `bypass: true`. The QA script `scripts/free_check_matrix.py` sends it. **The queued `free_job` does not receive the bypass result today**, so a later `check_done` cannot see it without carrying it.
  - **Test orders:** `POST /api/test/order` and `scripts/testmode_order.py` (`site/testmode.py`) mark the order `orders/<oid>.json` with `"test": true`, then post a signed `order.paid` webhook whose `metadata` is `{"order_id": oid}` (no `reference_id`). In `_process_paid` the count happens when the create-only `purchases/<polar order id>.json` write succeeds, **before** the intake order is looked up (`meta_oid` is known there).
  - There is **no stored flag for operator orders** in the site code.
- Client address: `client_ip(headers, peer)` = `CF-Connecting-IP` if valid, else the first valid `X-Forwarded-For` entry, else the socket address. No code reads a country header today. Cloudflare adds `CF-IPCountry` (ISO 3166-1 alpha-2; `XX` unknown, `T1` Tor) when the zone's "IP Geolocation" setting is on.
- Lead files (`save_lead` -> `leads/...json` in the private orders store) already hold the client address `ip`, as the privacy page says ("the IP address and time of a form submission"). That is existing behaviour and is not part of this CR.

## Decisions already made (do not change)

1. **Add only.** Existing `counts` rows are never rewritten, moved or deleted. Existing `/api/stats` keys and their order stay. New data goes in new tables and new top-level keys.
2. **The existing keys `rows` and `totals` become the human-only numbers once the switch is on.** Gavriel: internal events are "never added to the per-source numbers". So, with the switch on, an internal event goes to `internal_counts` and **not** to `counts`. Past rows are never rewritten, so days before the switch keep their mixed numbers. The old "everything" sum is still available in the new key `all` (= `rows` + `internal`), so no number is lost. Price of this choice: after the switch, `totals` is no longer comparable with earlier days; compare with `all` for that.
3. **Switch off means today, byte for byte.** With `AVC_TRACK_INTERNAL` not exactly `1`: no new table is created, no header or ref is read for this purpose, `/api/stats` is byte-identical to main, and no origin is computed.
4. **Never store a raw IP address, user agent, cookie, email, business name or request header in the tracking DB or the snapshot.** The origin is a keyed, truncated hash only.
5. **No cookie and no change to any browser script** (`track.js`, `ref.js`, `app.js`). The secret token is never put in a page, a script or a URL.

## Build (switch `AVC_TRACK_INTERNAL`, default off)

### 1. Switch and env

| Name | Meaning | Default |
|---|---|---|
| `AVC_TRACK_INTERNAL` | exactly `1` turns this CR on; anything else or unset is off. Works only when `AVC_TRACK=1` too (with tracking off nothing is counted). Read at request time. | off |
| `AVC_INTERNAL_TOKEN` | secret for the marker header `X-AVC-Internal`. At least 24 characters; unset or shorter: no request is marked internal by this header. | unset |
| `AVC_INTERNAL_REFS` | optional comma-separated list of extra internal refs (each normalised with `refs.clean_ref`; invalid entries ignored). | empty |
| `AVC_TRACK_ORIGIN_KEY` | secret key for the origin hash. At least 32 characters; unset or shorter: origins are not recorded (the `origins` key is still present, with `enabled: false`). | unset |

Document all four in README and add commented lines to `.env.example`. Never put a real token or key in the repo, in tests (use made-up values) or in logs. None of the four is ever printed.

### 2. What is internal

An event is **internal** when the switch is on and at least one of these is true:

a. **Marker header:** the request carries `X-AVC-Internal` equal to `AVC_INTERNAL_TOKEN` (24+ chars), compared in constant time (`hmac.compare_digest`), header only. A missing or wrong value is normal traffic and never changes the response or status. Read it only in the routes that record a count (`_pv`, `_beacon`, `_go`, `POST /api/check`, the FREEMIUM A unlock route, `findings.py` lead page).
b. **Existing bypass header:** on `POST /api/check`, `bypass_ok(self.headers)` is true (header `X-AVC-Test-Token` = `AVC_TEST_BYPASS_TOKEN`). This is how the QA matrix already marks itself, so QA needs no change for checks.
c. **Internal ref:** the event's normalised ref (the same ref TRACK uses for the source) matches an internal-ref rule:
   - it starts with `x-test` (matches `x-test`, `x-test2`, `x-testing`, ...), or
   - it starts with `x-deploy` (matches `x-deploy-test`, ...), or
   - it is listed in `AVC_INTERNAL_REFS` (exact match after `clean_ref`).
   Sanity rule: only a valid ref counts (`clean_ref`, 1 to 32 chars of `a-z 0-9 . _ -`, lower-cased); refs are never read from a header, and no secret is ever accepted in the query string. Anyone can type `?ref=x-test`, so a stranger's visit with that ref lands in `internal` too. Accepted: those refs are ours and are never sent to prospects.
d. **Test orders:** for `paid_order` / `renewal` in `_process_paid`, the order named by `metadata.order_id` (`meta_oid`) has `"test": true` in `orders/<oid>.json` (read it before counting; a missing or unreadable order is not internal), or the Polar payload has `"test": true`.
e. **Operator orders:** no stored flag exists. An operator or test purchase is caught only by (c) an internal ref in `reference_id` or (d). See open questions.

**Carrying the mark to later events.** The scripts mostly call `POST /api/check` directly, so one request carries its own header. Two counts happen later, without the original request:
- the queued free check's `check_done` / `check_done_email` in `free_job`: extend `req["_track"]` to carry `(ref, has_email, internal, origin)` computed at `POST /api/check` time (in memory only);
- the FREEMIUM A unlock `check_done_email`: keep the same values in the in-memory hold (`freemium.HELD`), beside `ref`.
In a browser, the ref passes on by itself: `ref.js` keeps the first `?ref=` in `sessionStorage` and adds it to links, the free-check form and (server-side, TRACK follow-up 2) the `/go/` buy links; `track.js` sends it in the beacon. So a page opened with an internal ref makes its later events internal too. A header sent by a script on a page load does not pass to the beacon (the beacon is sent by the browser without custom headers); our scripts rarely load pages.

### 3. Storage (new tables only, stdlib `sqlite3`)

- `internal_counts`: same columns as `counts` (day, source, the eight kinds, first_seen, last_seen), primary key (day, source). `source` is the same source TRACK would have used (`direct`, `other` or the ref), so the internal bucket can be read by source. It has its own 2,000-sources-a-day cap, separate from `counts`.
- `origins`: day, bucket (`human` or `internal`), origin (16 hex chars, or `none`), country (2 letters or empty), the eight kinds, first_seen, last_seen; primary key (day, bucket, origin).
- Create both with `CREATE TABLE IF NOT EXISTS` only when the switch is on, on first use. No `ALTER` on `counts`. No per-request disk write: same in-memory plus 30 s flush and shutdown flush as today.
- Recording never changes a response and never raises (same rule as `record`).
- **Invariant:** for every (day, source, kind), `all` = `counts` (human, plus old mixed rows) + `internal_counts`. Old rows have no `internal_counts` row, so they are reported as they are (see section 6).

### 4. Origin (privacy-safe)

- For each counted event on a route that has the visitor's request (`view_raw`, `view`, `check_start`, `check_done`, `check_done_email`, `checkout_click`), compute
  `origin = hex(HMAC-SHA256(key = AVC_TRACK_ORIGIN_KEY, msg = "avc-origin|" + <UTC day YYYY-MM-DD> + "|" + ip))[:16]`,
  where `ip` is `client_ip(headers, peer)`. The UTC day in the message makes the salt rotate daily: the same address gets the same origin within one UTC day and a different one the next day. Repeat visits from our box are visible within a day, which is what the daily report needs.
- `paid_order` and `renewal` come from Polar's webhook, whose address is Polar's server, not the buyer's. They get origin `none`.
- For the later events in section 2, carry the origin computed at the original request (in memory).
- Country: only from the `CF-IPCountry` header, and only when the same request has a valid `CF-Connecting-IP` (so the value came through Cloudflare). Two upper-case letters; `XX` and `T1` are stored as empty. No lookup service, no database, no network.
- The raw address is used only to compute the hash and is not kept in memory beyond that call, and never written.
- At most 1,000 distinct origins per (day, bucket). Beyond that, new origins count under origin `other`.

### 5. `GET /api/stats` (switch on: new keys only)

Auth, query and errors are unchanged. With the switch on, the response gets three new top-level keys after `totals`:

```json
{"ok": true, "from": "2026-12-09", "to": "2026-12-09", "generated_at": "2026-12-09T19:00:00Z",
 "rows":   [{"day": "2026-12-09", "source": "direct", "page_views": 1, "page_views_raw": 30, "free_check_starts": 1, "...": 0}],
 "totals": {"page_views": 1, "page_views_raw": 30, "free_check_starts": 1, "...": 0},
 "internal": {"rows": [{"day": "2026-12-09", "source": "direct", "page_views": 0, "page_views_raw": 4, "free_check_starts": 6, "...": 0}],
              "totals": {"page_views": 0, "page_views_raw": 4, "free_check_starts": 6, "...": 0}},
 "all":      {"rows": [{"day": "2026-12-09", "source": "direct", "page_views": 1, "page_views_raw": 34, "free_check_starts": 7, "...": 0}],
              "totals": {"page_views": 1, "page_views_raw": 34, "free_check_starts": 7, "...": 0}},
 "origins":  {"enabled": true, "rows": [{"day": "2026-12-09", "bucket": "human", "origin": "3f9a0c12d4e5b6a7", "country": "US",
                                         "page_views": 1, "page_views_raw": 20, "free_check_starts": 1, "...": 0}]}}
```

- With the switch on, `rows` and `totals` are **human only** for events recorded after the switch (old rows are as stored, see section 6). They keep their names, order and row shape.
- `internal.rows` and `all.rows` use the same row shape, ordering and `group` / `source` filters as `rows`.
- `all` = `rows` + `internal`, per field: the number that `rows` would have shown without this CR.
- The example assumes the switch was turned on before 9 Dec; the internal share shown (6 of 7 checks) is an illustration, not a measurement.
- `origins.rows`: ordered by day, bucket, origin; only rows with a non-zero count; the `source` filter does not apply to it; `group` does not change it. `enabled` is false (and `rows` empty) when `AVC_TRACK_ORIGIN_KEY` is unset or short.
- With the switch off, none of the three keys is present and the body is byte-identical to main.

### 6. Old rows (before the switch was turned on)

Rows already in `counts`, including all of 8 Dec, have no internal split. They are **not** reclassified and not rewritten. For those days `internal` is empty and `all` equals `rows`. The report should label days before the switch as "not split". Splitting 8 Dec by hand (for example from the lead files' `bypass: true`) is an operator reading task, not this PR.

### 7. Daily snapshot and restore

With the switch on, the snapshot `analytics/<day>.json` keeps its `rows` unchanged and adds `internal_rows` and `origin_rows` (counts and hashes only). `restore` reads them back the same way it reads `rows`; an old snapshot without them restores as today. With the switch off the snapshot is byte-identical to main.

### 8. README

Add a short "Internal traffic (CR-AVC-TRACK-INTERNAL)" part: the four env names, the marker header, the internal-ref rules, the carried mark, the new keys with the example above, old-row handling, and the origin hash with its daily rotation. Say plainly that, with the switch on, `rows` and `totals` are human-only for new events and `all` is the old everything-sum.

## Input / output contract (summary)

| Input | Switch off | Switch on |
|---|---|---|
| Any counted request, no marker | counted in `counts` as today | `counts` as today (human); `origins` bucket `human` gets its origin |
| Request with `X-AVC-Internal: <AVC_INTERNAL_TOKEN>` | normal traffic | `internal_counts` only, **not** `counts`; `origins` bucket `internal` |
| `POST /api/check` with the bypass header `X-AVC-Test-Token` | normal traffic | internal |
| Any counted request whose ref starts `x-test` or `x-deploy`, or is in `AVC_INTERNAL_REFS` | counted under its source as today | internal |
| Polar `order.paid` for an order with `"test": true` | counted as today | internal |
| `GET /api/stats` | byte-identical to main | same keys, `rows`/`totals` human-only, plus `internal`, `all`, `origins` |

## Acceptance (tests are the contract)

1. **Switch off:** with `AVC_TRACK=1` and `AVC_TRACK_INTERNAL` unset or `0`, a full sequence (page loads, beacon, `/go/`, `/api/check` with and without both marker headers, refs `x-test` and `x-deploy-test`, a test-mode paid webhook) leaves `track.sqlite3` with only the `counts` table, and `GET /api/stats` returns bytes identical to main for the same data. With `AVC_TRACK` off too, nothing is written.
2. **Marker header:** switch on, `AVC_INTERNAL_TOKEN` set (24+). `POST /api/check` with `X-AVC-Internal` = the token: `internal_counts` gets `check_start` with source `direct`, and `counts` does not change. A wrong token, an empty header, or `AVC_INTERNAL_TOKEN` unset or 23 chars: nothing in `internal_counts`; the response status and body are the same as without the header.
3. **Bypass header:** `POST /api/check` with `X-AVC-Test-Token` = `AVC_TEST_BYPASS_TOKEN` is internal, for `instant`, `queued` and `saved`. For `queued`, the later `check_done` from `free_job` is internal too. The bypass behaviour itself (limits skipped, `bypass_used` log, lead `bypass: true`) is unchanged.
4. **Internal refs:** refs `x-test`, `x-test2`, `x-deploy-test` are internal on `view_raw`, beacon `view`, `/go/` `checkout_click` and `POST /api/check`. `x-agency`, `x-pin` and `email-k3m9x2q7ab` are not. `AVC_INTERNAL_REFS=qa-run, Bad Ref!` makes `qa-run` internal and ignores `Bad Ref!`. The ref passed on by `sessionStorage` (beacon body) and by the server-side `/go/` carry is matched the same way.
5. **Test orders:** a test-mode `order.paid` (metadata `order_id` of an order with `"test": true`) counts one `paid_order` in `internal_counts` and none in `counts`. A normal paid order counts in `counts` only. A replayed webhook counts nothing more in either. A renewal of a test order is an internal `renewal`.
6. **FREEMIUM A unlock:** with `AVC_FREEMIUM_UI=1`, an internal check (marker or bypass) whose email is given later at unlock counts that `check_done_email` as internal.
7. **Stats shape:** switch on: the six existing top-level keys are unchanged in name and order, followed by `internal`, `all`, `origins`. For every row and field, `all` = `rows` + `internal`. `group=day`, `group=source` and `source=email-*` apply to `internal.rows` and `all.rows` as to `rows`.
8. **Old rows:** a `counts` table filled before the switch (fixture DB from main) gives `internal` empty and `all` = `rows`, and the file's `counts` rows are byte-for-byte unchanged after the new code runs and flushes.
9. **Origin:** two events from the same address on the same UTC day get the same 16-hex origin; the same address on the next UTC day gets a different origin; two addresses get different origins. `paid_order` / `renewal` get `none`. `AVC_TRACK_ORIGIN_KEY` unset or short: `origins.enabled` is false and the `origins` table gets no rows.
10. **Country:** `CF-IPCountry: US` with a valid `CF-Connecting-IP` gives `US`; `XX`, `T1`, `usa` or a missing `CF-Connecting-IP` give empty.
11. **Privacy:** after a sequence that uses a marker IP and a marker user agent, with the switch on, a byte search of `track.sqlite3` and of the snapshot finds neither marker, no token or key value, no email and no business name. The lead files are not changed by this CR.
12. **Caps and writes:** 1,001 distinct origins in one day and bucket give at most 1,000 origins plus `other`. 1,000 counted requests cause no per-request disk write.
13. **Snapshot:** switch on, the snapshot has `rows` as today plus `internal_rows` and `origin_rows`; restore of an old snapshot (no new keys) works as today.

## Tests (no network, injected clock, fakes only)

New: `ai-visibility-check/tests/test_track_internal.py`, `test_track_origins.py`. They cover acceptance 1 to 13. Existing TRACK tests (`test_track_*.py`, `track_base.py`) and the privacy byte-search test must stay green; list any changed pin in the PR.

## Keep

- Stored `counts` rows, the snapshot `rows`, `ref-hits.jsonl`, `PV` lines, `ref.js`, `track.js`, `app.js`, the bypass limits, the free-check caps, prices, Polar, the paid runner: unchanged.
- No new dependency (stdlib `hmac`, `hashlib`, `sqlite3`). Ruff clean. Both test folders green (`ai-visibility-check/tests`, `ai-visibility-check/engine/tests`).

## Out of scope

Rewriting or backfilling past counts; a stored flag for operator orders; changing the daily report itself (Gavriel reads the new keys); unique-visitor counts across days; any cookie; any privacy-page change; turning on `AVC_TRACK_INTERNAL` or setting any secret on a host.

## Before going live (not part of this PR; Gavriel, with Dvir's yes)

- Set on the VM: `AVC_TRACK_INTERNAL=1`, `AVC_INTERNAL_TOKEN` (new random value, 24+ chars), `AVC_TRACK_ORIGIN_KEY` (new random value, 32+ chars), optional `AVC_INTERNAL_REFS`. Never in git.
- Outreach routine and QA scripts: send the header `X-AVC-Internal: <AVC_INTERNAL_TOKEN>` on every request to the site (page loads and `POST /api/check`). QA checks that already send `X-AVC-Test-Token` are internal for checks without a change.
- Country needs Cloudflare "IP Geolocation" on for the zone (a Cloudflare setting; Dvir's yes).

## Open questions (for Gavriel / Dvir, not blocking the build)

1. **Operator orders:** the site stores no operator flag. Should operator purchases be tagged by an internal ref in the checkout link, or should a later CR add a flag?
2. **Cloudflare:** is the VM reached through Cloudflare, and is "IP Geolocation" on? If not, `country` stays empty and origins still work from `X-Forwarded-For` or the socket address.
3. **Privacy wording:** the privacy page says the campaign tag is recorded "without your IP address". A daily-rotating keyed hash is not the address, but Dvir may want one line added. Not in this PR.

## PR description must include

Local test counts for both test folders, ruff result, the list of changed pins, a sample `/api/stats` body with the switch on from a local run, confirmation that with `AVC_TRACK_INTERNAL` unset the `/api/stats` body and the snapshot are byte-identical to main (name the test), and confirmation that no token or key value appears in the repo.

## DOM answer (8 Dec 2026)

DOM read this CR against CLAUDE.md and `main`. DOM does not build it: like TRACK, it goes to one `@claude` run, which opens the one PR. Name this answer in the issue body as part of the definition of done. No money action and no flag turns on, so nothing here needs Dvir before the build.

**Open the issue only after the B1 PR from issue #298 has merged.** Both change `_process_paid` and `server.py`; two runs at once would collide.

**One conflict, and DOM's resolution:**
1. **The privacy page.** With `AVC_TRACK=1`, `privacy.html` already gets the item "...store no IP address and no browser information in these counts" (`PRIVACY_ITEM` in `site/server.py`). A daily keyed hash of the address is not the address, but it is still an identifier made from it, so the page would no longer tell the whole story. Resolution: the PR adds one more sentence to that same item, served **only when origins are enabled** (switch on and a valid `AVC_TRACK_ORIGIN_KEY`), for example that a one-way code made from the address, changing every day, is kept to tell repeat visits apart. With origins off the page is byte-identical to today. This overrides "any privacy-page change" in "Out of scope" for that one sentence only. Setting `AVC_TRACK_ORIGIN_KEY` on the VM still needs Dvir's yes.

**Three gaps, and DOM's choices:**
1. **Agency bundles.** Rule (d) reads `orders/<oid>.json`, but a bundle never has one. DOM's choice: on the bundle path only rules (c) and the Polar payload's `test` apply.
2. **"Byte-identical to main"** means the PR's merge base, pinned with a fixture made from that code, not a moving `main`.
3. **Country is a hint, not proof.** If the VM can be reached without Cloudflare, anyone can send `CF-Connecting-IP` and `CF-IPCountry`. That only affects a counting label, so it is accepted; the README says so in one line.

**Before going live (Gavriel, with Dvir's yes):** as in the CR, plus the new privacy sentence goes live only with the origin key.

## DOM addendum (8 Dec 2026): four more gaps from the code

Same build, same order (after B1 from #298). These add to the answer above and change none of it.
1. **The carried tuple has two readers that unpack two values.** `freemium.gate_job` does `track_ref, has_email = req.get("_track") or ("", False)` (`site/freemium.py`) and `free_job` calls `track_done(*(req.get("_track") or ("", False)))`. A four-value tuple breaks both. Resolution: `track_done(ref, has_email, internal=False, origin=None)`; `gate_job` and `gate_instant` pass the two new values to `hold`, which keeps them in `HELD` beside `ref`; the unlock route reads them there. A missing value means human, no origin.
2. **Restore would double count.** `restore` skips a day only when `counts` has rows. A day with no human rows but some internal ones would get its `internal_rows` and `origin_rows` added again on every maintenance run. Resolution: restore a day only when none of `counts`, `internal_counts`, `origins` has a row for it, and write all three in one transaction. Acceptance 13 adds: restore twice, nothing changes.
3. **Separate source caps.** `_SOURCES` and `_read_sources` read `counts` only. Decide internal first, then run the source step for that bucket with its own set, read from its own table, so an internal ref never takes a slot in the human 2,000 cap or the other way round.
4. **Switch turned off after new snapshots exist.** `restore` then ignores `internal_rows` and `origin_rows` and creates no new table, so "off means today" holds.
5. **Accept the Chrome extension ref.** Add `"ext-"` to `track._PREFIXES` in `site/track.py`, so `ext-chrome` (the ref the extension in `CR-chrome-ext-ai-readable-2026-12-08.md` uses) gets its own source row instead of `other`. Test: `allowed("ext-chrome")` is True, `allowed("ext-")` is False. It is always on, not behind `AVC_TRACK_INTERNAL`, and it is human traffic.

DOM note (8 Dec 2026): item 5 above was added by DOM Architect after the addendum. DOM accepts it as part of the addendum: `"ext-"` in `_PREFIXES`, the two `allowed` tests, and one README line. The `@claude` issue names all five items.
