# CR-GHL-APP2-PORTAL-READINESS-2026-12-10: five gaps in `ghl-audit-app` found while preparing the HighLevel portal draft and review

Status: written 10 Dec 2026 by the box agent that deployed app 2 on the Oracle VM (all switches off), after Dvir approved the price ($0.99 a scan, $20 a month AI cap), a second draft app, and the review submit. Base: main `f6025036` (#320 and #322 merged, 205 tests green, checked on the box).

Nothing here turns on live AI, live billing or any flag. App 1 (`ghl-app/`, in review) is not touched. Code and tests only, inside `ghl-audit-app/`, plus the committed legal page copies named below.

## Why (each gap was found by reading the code against HighLevel's own docs and by running the deployed app)

1. **The workflow action cannot work as built.** HighLevel's action execution POSTs `{"data": {<one key per field "Reference">}, "extras": {"locationId": ..., "contactId": ..., "workflowId": ...}, "meta": {"key": ..., "version": ...}}` (https://marketplace.gohighlevel.com/docs/marketplace-modules/CustomActions, "Action Execution", "Sample Payload"). `POST /action/run` in `app.py` reads flat top-level keys (`installer_id`, `contact_id`, `business`, `website`, `city`, `category`). With HighLevel's real payload `installer_id` is empty, so every action run answers `404 unknown_form`. A portal action field cannot flatten the envelope, so the app must read it.
2. **Review mode shows stored sample names as if they were AI answers.** With every switch off the scanner is `StoredScanner`, so every visitor, every reviewer and every lead gets the same fixture names ("Bright Smile Dental", "Example Pro Services") with no label. `texts.SOURCE_NOTE` ("These answers come from two AI assistants...") is shown only when `live` is true. A reviewer, or a real installer's lead, would read invented names as a real result. HighLevel rejects an app whose behaviour "differs materially from the marketplace description or demo" (App Review Guidelines 5.1), and the report must not state something untrue.
3. **No public pages and no container recipe in the repo.** `ghl-audit-app` has no `/privacy`, `/terms`, `/support` and no Dockerfile or requirements file. The portal wants support, privacy and terms URLs, and reviewers open them. They are served today from a VM-only static container (pages in this CR's assets), which is fragile and not in git.
4. **The trigger subscription call is refused.** HighLevel's subscription POST names the event inside the trigger data: `{"triggerData": {"id", "key", "filters", "eventType": "CREATED"|"UPDATED"|"DELETED", "targetUrl"}, "meta": {...}, "extras": {"locationId", "workflowId", "companyId"}}` (https://marketplace.gohighlevel.com/docs/marketplace-modules/CustomTriggers, "Set Up Subscription URL"). `subscribe()` in `app.py` reads the event only from the top level (`event`, `type` or `eventType`), so it is empty for HighLevel's real payload and the answer is `422 invalid`; the stored target never arrives and "report ready" can never fire. The existing test passes only because it puts `event` at the top level.
5. **A visible forbidden word.** `install.py` `_brand()` falls back to the label `"Your agency"` when the location name cannot be read. That label becomes the form header a visitor sees. `texts.py` forbids "agency" in anything a visitor reads.

## Assets (committed under `docs/requests/`, copy as bytes, do not edit)

| File | SHA-256 |
|---|---|
| `docs/requests/assets/ghl-app2-legal-2026-12-10/privacy.html` | `a1a6210f32849cd0796a3f9c64c27735a8d1ff8e5e39bf1d84cf84e79a897eb8` |
| `docs/requests/assets/ghl-app2-legal-2026-12-10/terms.html` | `7f1b31fff59fd93cfe3d1ddb65affce0de548ea4f848a534728f3405c027d7f5` |
| `docs/requests/assets/ghl-app2-legal-2026-12-10/support.html` | `88276de264b8deeac1d7b18ae6d5ae1f427170e54ee42e0b8a3ebf995c819422` |

## Change 1: accept HighLevel's action envelope (gap 1) (`app.py`, `service.py` only if needed)
1. In `POST /action/run`, when the JSON body has an `extras` object, read: `installer_id` = `extras.locationId`, `contact_id` = `extras.contactId`, and `business`, `website`, `city`, `category` from `data.<same name>` (a missing or non-string value is empty). The existing flat form stays supported when there is no `extras` key (the current tests use it).
2. When `extras` is present, a missing or malformed `locationId` or `contactId` answers `422 invalid` before any reservation, scan, charge or event. A body that is not an object, or a `data` or `extras` that is not an object, answers `400 invalid`.
3. Same secret header (`X-Audit-Action-Secret`), same limits, same one-charge-per-scan rule. Nothing else about the scan changes.
4. Tests (offline, stored scanner): the envelope scan writes the same note, tag and score as the flat scan and fires "report ready" once; `extras` without `locationId` is 422 and nothing is booked; `data` as a list is 400; the flat form still works; a wrong secret is still 401.

## Change 1b (gap 4): read the event name from `triggerData.eventType` (`app.py`, `subscribe()`)
1. Event name = `triggerData.eventType` first; if absent, fall back to the top-level `event`, `type` or `eventType` as today. Accept only CREATED, UPDATED, DELETED (case-insensitive). Everything else in `subscribe()` stays (secret header, `extras.locationId` and `workflowId`, https `services.leadconnectorhq.com` target check).
2. Tests: HighLevel's documented shape (event only inside `triggerData`) stores the target and a later scan fires "report ready" once; DELETED removes it; an unknown event is 422; the old top-level `event` shape still works; wrong secret is 401.

## Change 2: label stored-answer (sample) results everywhere a result is shown (gap 2)
1. New constant in `texts.py`: `SAMPLE_NOTE = "Sample mode: these results come from stored examples, not from a live check of your business. A live check is not switched on yet."` (no forbidden words, no promise).
2. When the scan was not live (`live` false): show `SAMPLE_NOTE` on the form page (above the form), on the result page, on the report page `/r/<scan>?k=` (it already reads `live` from the stored result), and as a line in the CRM note (`crm_note`). When live: unchanged (`SOURCE_NOTE` only), and `SAMPLE_NOTE` never appears.
3. The "report ready" event payload and the lead webhook payload carry `"sample": true` when the scan was not live, `false` when it was.
4. Tests: stored mode shows the note on form, result, report and in the note, and `sample` is true in both payloads; with the live scanner stub (existing fake opener) none of them shows it and `sample` is false; `tests/test_copy.py` still passes (forbidden words, no ranking promise).

## Change 3: public pages and container recipe (gap 3)
1. New `ghl-audit-app/legal.py` (stdlib): `GET /privacy`, `/terms`, `/support` return the three HTML assets above byte for byte (read them from a new folder `ghl-audit-app/static/`, copied from the assets; `Content-Type: text/html; charset=utf-8`, `Cache-Control: public, max-age=300`, `X-Content-Type-Options: nosniff`, a CSP with `default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'`, no `frame-ancestors`). `GET /` answers `302` to `/support`. No other route changes.
2. New `ghl-audit-app/Dockerfile` and `ghl-audit-app/requirements.txt` (`cryptography>=42,<46`): `python:3.12-slim`, non-root user, `/data` owned by that user, `CMD ["python3", "app.py", "--host", "0.0.0.0", "--port", "8090"]`. Same pattern as `ghl-app/Dockerfile`.
3. Tests: the three pages answer 200 with the right content type, `$0.99` is in terms, the support email is in all three, none of HighLevel, GHL, sub-account, agency, location, LeadConnector appears, and each page equals its asset file byte for byte; `GET /` is 302 to `/support`.

## Change 4: neutral brand fallback (gap 5)
`install.py` `_brand()`: the two fallbacks `"Your agency"` become `"Your business"`. Test: with the location read failing, the stored brand has none of the forbidden words.

## Files this PR may touch
- `ghl-audit-app/app.py`, `ghl-audit-app/texts.py`, `ghl-audit-app/crm.py` (only if the note text lives there), `ghl-audit-app/service.py` (only for the `sample` field), `ghl-audit-app/install.py` (one string, two places)
- new: `ghl-audit-app/legal.py`, `ghl-audit-app/static/{privacy,terms,support}.html`, `ghl-audit-app/Dockerfile`, `ghl-audit-app/requirements.txt`
- tests under `ghl-audit-app/tests/` (new files or edits; say in the PR why an existing test changed)
- `docs/internal/code-map.md`: the one `ghl-audit-app/` row only
- `ghl-audit-app/README.md`: the route table row for `/action/run` and one line each for the new pages and the sample note

Do not touch `ghl-app/`, `ai-visibility-check/`, `.github/`, `chrome-ext/`, `apify-actors/`, `docs/requests/` or `render.yaml`. Every switch stays off by default; no flag, env value, price, cap or host setting changes. No paid engine call and no network in tests. `python3 -m unittest discover -s tests -t .` inside `ghl-audit-app/` stays green (205 today) and `ruff check` stays clean.

## Not in this CR (known, for DOM's notes)
- There is no installer settings screen: brand, logo, colours, questions, tag and caps come from defaults or `Store.put_installer`. The default form works (brand = the business account name, three default questions); this is stated honestly in the listing.
- The "report ready" trigger payload and the exact field naming the event are still UNVERIFIED against a real draft app (README, "Not built yet").
- Deploy of the merged result: Gavriel on the Oracle VM with `/opt/audit/up.sh <sha>`, then the VM-only static pages container is removed in a separate step.

## DOM answer (10 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`2479ff37`) and checked its facts. They hold. `POST /action/run` reads the flat keys `installer_id`, `contact_id`, `business`, `website`, `city`, `category`. `SOURCE_NOTE` shows only when `live` is true. `install._brand()` falls back to `"Your agency"` in two places. `GET /` answers 404 today. The three asset hashes match.

**No conflict with the founder rules.** The change is code and tests in `ghl-audit-app/`, every switch stays off, no price or cap changes, there is no deploy and no paid call. Issue #329 already started an `@claude` run before this answer, so DOM does not build it. DOM checks the PR against the gaps below. If the PR misses one, a follow-up comment on the PR names it.

**One point DOM checked and accepts:** the pages carry the support address in plain text, while `ghl-app/` reads it from an env var. That address is the business support inbox, already public on `main` in the AVC pages, so it is not a personal detail. Byte-for-byte pages are accepted. `ghl-app/` keeps its env var.

**Gaps, and DOM's choice for each:**
1. **The result page after a scan never learns `live`.** `run_scan` returns an `Outcome` without `live`, and the form route calls `texts.result_page(...)` without it. So today a live form scan also loses `SOURCE_NOTE`. Add `live` to `Outcome`, and pass it from the form route. Test it in both modes.
2. **The form page shows the note before any scan.** It must not build a scanner, read a key or reach the network to decide. Add one helper in `scan.py` that gives the same yes or no as `make_scanner()` (flag and key presence, true or false only). Use it in both places, so the form and the scan cannot disagree.
3. **One field in one place.** `sample` goes into the `_deliver` payload. The event payload is built from that payload, so it carries `sample` with no second edit. A test pins both.
4. **Headers on the legal pages.** `H._go` sends the app's own CSP on every answer, and that CSP includes `frame-ancestors https:`. The three pages need their own CSP and `Cache-Control`, so `Html` gets an optional headers override, used only by `legal.py`. Every other route keeps its headers byte for byte. A test reads the real headers through a loopback socket, in a class without `NoNetwork`.
5. **The envelope is never mixed.** When `extras` is present, top-level flat keys are ignored. `locationId` and `contactId` must be non-empty strings of at most 128 characters, or the answer is 422. A known `locationId` with no install answers what the flat path answers today. Test one body with both a flat `installer_id` and `extras`: `extras` wins.
6. **Where the data lives in the container.** `AUDIT_DB` defaults to `audit-app.db` in the working folder, so in the image the store and the default kill file would sit in `/app` and be lost on every rebuild. The Dockerfile sets `ENV AUDIT_DB=/data/audit-app.db` and `EXPOSE 8090`, and adds a `.dockerignore` (`tests/`, `__pycache__/`, `*.db`). This is a recipe default, not a host setting. Before the first deploy, Gavriel checks that `/opt/audit/up.sh` mounts `/data` and does not set `AUDIT_DB` elsewhere.
7. **Code map.** The new `legal.py`, `static/`, `Dockerfile`, `requirements.txt` and new tests go into the one `ghl-audit-app/` row in the same commit, as the CR allows.

Nothing here needs Dvir. The review submit and the deploy are Gavriel's, as the CR says.

## DOM addendum: gap 4 and Change 1b (10 Dec 2026)

DOM checked gap 4 against `main` (`bfb3d7bb`). It holds. `subscribe()` reads the event only from the top-level `event`, `type` or `eventType`, and `tests/test_trigger.py` puts `event` at the top level. **No conflict with the founder rules:** code and tests in `ghl-audit-app/`, nothing switched on, no deploy, no paid call. Change 1b is accepted as written.

**The #329 run does not have it.** Its branch `claude/issue-329-20261210-1556` (no PR yet) does not touch `triggerData.eventType`. It also ran before the DOM answer above. So the PR must carry Change 1b and the seven DOM gaps. If the branch is opened as a PR as it is, a follow-up `@claude` comment on that PR names Change 1b and gaps 1 to 10.

**Gaps for Change 1b, and DOM's choice for each:**
8. **One source wins.** When `triggerData.eventType` is a non-empty string, it is the event, and the top-level keys are ignored, even when they disagree (same rule as gap 5). A non-string `triggerData.eventType` counts as absent. Test one body with `triggerData.eventType: "DELETED"` and top-level `event: "CREATED"`: the target is removed.
9. **README.** The "Still to verify" line in `ghl-audit-app/README.md` now says the event is read from `triggerData.eventType` (HighLevel's documented shape), with the top-level keys as a fallback, and that a draft app still has to confirm it. The other two open points stay.
10. **The old test stays.** `tests/test_trigger.py` keeps its top-level `event` case as the fallback test. The new documented-shape tests go beside it, and no existing assertion is weakened.

## DOM check of the #329 branch against gaps 1 to 10 (10 Dec 2026)

DOM read branch `claude/issue-329-20261210-1556` at `1d5e8367` (no PR yet). **Done:** gap 1 (`live` in `Outcome`, used by the form result page), gap 3 (`sample` set once in `_deliver`, pinned in the webhook and the event), gap 7 (code-map row). **Gap 2 is closed another way, and DOM accepts it:** the form uses `sample = not LIVE_AI`, and `make_scanner()` picks the stored scanner on exactly that test, so the two cannot disagree, and no new helper is needed. **Still missing:** gap 4 (no loopback-socket header test), gap 5 (the ids are allowed up to 200 characters, not 128, and there is no test with both flat keys and `extras`), gap 6 (no `ENV AUDIT_DB=/data/audit-app.db`, no `.dockerignore`), and gaps 8 to 10 with Change 1b. The follow-up `@claude` comment on the PR names exactly these: 4, 5, 6, 8, 9, 10 and Change 1b.
