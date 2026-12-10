# CR-GHL-APP2-PORTAL-READINESS-2026-12-10: four gaps in `ghl-audit-app` found while preparing the HighLevel portal draft and review

Status: written 10 Dec 2026 by the box agent that deployed app 2 on the Oracle VM (all switches off), after Dvir approved the price ($0.99 a scan, $20 a month AI cap), a second draft app, and the review submit. Base: main `f6025036` (#320 and #322 merged, 205 tests green, checked on the box).

Nothing here turns on live AI, live billing or any flag. App 1 (`ghl-app/`, in review) is not touched. Code and tests only, inside `ghl-audit-app/`, plus the committed legal page copies named below.

## Why (each gap was found by reading the code against HighLevel's own docs and by running the deployed app)

1. **The workflow action cannot work as built.** HighLevel's action execution POSTs `{"data": {<one key per field "Reference">}, "extras": {"locationId": ..., "contactId": ..., "workflowId": ...}, "meta": {"key": ..., "version": ...}}` (https://marketplace.gohighlevel.com/docs/marketplace-modules/CustomActions, "Action Execution", "Sample Payload"). `POST /action/run` in `app.py` reads flat top-level keys (`installer_id`, `contact_id`, `business`, `website`, `city`, `category`). With HighLevel's real payload `installer_id` is empty, so every action run answers `404 unknown_form`. A portal action field cannot flatten the envelope, so the app must read it.
2. **Review mode shows stored sample names as if they were AI answers.** With every switch off the scanner is `StoredScanner`, so every visitor, every reviewer and every lead gets the same fixture names ("Bright Smile Dental", "Example Pro Services") with no label. `texts.SOURCE_NOTE` ("These answers come from two AI assistants...") is shown only when `live` is true. A reviewer, or a real installer's lead, would read invented names as a real result. HighLevel rejects an app whose behaviour "differs materially from the marketplace description or demo" (App Review Guidelines 5.1), and the report must not state something untrue.
3. **No public pages and no container recipe in the repo.** `ghl-audit-app` has no `/privacy`, `/terms`, `/support` and no Dockerfile or requirements file. The portal wants support, privacy and terms URLs, and reviewers open them. They are served today from a VM-only static container (pages in this CR's assets), which is fragile and not in git.
4. **A visible forbidden word.** `install.py` `_brand()` falls back to the label `"Your agency"` when the location name cannot be read. That label becomes the form header a visitor sees. `texts.py` forbids "agency" in anything a visitor reads.

## Assets (committed under `docs/requests/`, copy as bytes, do not edit)

| File | SHA-256 |
|---|---|
| `docs/requests/assets/ghl-app2-legal-2026-12-10/privacy.html` | `a1a6210f32849cd0796a3f9c64c27735a8d1ff8e5e39bf1d84cf84e79a897eb8` |
| `docs/requests/assets/ghl-app2-legal-2026-12-10/terms.html` | `7f1b31fff59fd93cfe3d1ddb65affce0de548ea4f848a534728f3405c027d7f5` |
| `docs/requests/assets/ghl-app2-legal-2026-12-10/support.html` | `88276de264b8deeac1d7b18ae6d5ae1f427170e54ee42e0b8a3ebf995c819422` |

## Change 1: accept HighLevel's action envelope (`app.py`, `service.py` only if needed)
1. In `POST /action/run`, when the JSON body has an `extras` object, read: `installer_id` = `extras.locationId`, `contact_id` = `extras.contactId`, and `business`, `website`, `city`, `category` from `data.<same name>` (a missing or non-string value is empty). The existing flat form stays supported when there is no `extras` key (the current tests use it).
2. When `extras` is present, a missing or malformed `locationId` or `contactId` answers `422 invalid` before any reservation, scan, charge or event. A body that is not an object, or a `data` or `extras` that is not an object, answers `400 invalid`.
3. Same secret header (`X-Audit-Action-Secret`), same limits, same one-charge-per-scan rule. Nothing else about the scan changes.
4. Tests (offline, stored scanner): the envelope scan writes the same note, tag and score as the flat scan and fires "report ready" once; `extras` without `locationId` is 422 and nothing is booked; `data` as a list is 400; the flat form still works; a wrong secret is still 401.

## Change 2: label stored-answer (sample) results everywhere a result is shown
1. New constant in `texts.py`: `SAMPLE_NOTE = "Sample mode: these results come from stored examples, not from a live check of your business. A live check is not switched on yet."` (no forbidden words, no promise).
2. When the scan was not live (`live` false): show `SAMPLE_NOTE` on the form page (above the form), on the result page, on the report page `/r/<scan>?k=` (it already reads `live` from the stored result), and as a line in the CRM note (`crm_note`). When live: unchanged (`SOURCE_NOTE` only), and `SAMPLE_NOTE` never appears.
3. The "report ready" event payload and the lead webhook payload carry `"sample": true` when the scan was not live, `false` when it was.
4. Tests: stored mode shows the note on form, result, report and in the note, and `sample` is true in both payloads; with the live scanner stub (existing fake opener) none of them shows it and `sample` is false; `tests/test_copy.py` still passes (forbidden words, no ranking promise).

## Change 3: public pages and container recipe
1. New `ghl-audit-app/legal.py` (stdlib): `GET /privacy`, `/terms`, `/support` return the three HTML assets above byte for byte (read them from a new folder `ghl-audit-app/static/`, copied from the assets; `Content-Type: text/html; charset=utf-8`, `Cache-Control: public, max-age=300`, `X-Content-Type-Options: nosniff`, a CSP with `default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'`, no `frame-ancestors`). `GET /` answers `302` to `/support`. No other route changes.
2. New `ghl-audit-app/Dockerfile` and `ghl-audit-app/requirements.txt` (`cryptography>=42,<46`): `python:3.12-slim`, non-root user, `/data` owned by that user, `CMD ["python3", "app.py", "--host", "0.0.0.0", "--port", "8090"]`. Same pattern as `ghl-app/Dockerfile`.
3. Tests: the three pages answer 200 with the right content type, `$0.99` is in terms, the support email is in all three, none of HighLevel, GHL, sub-account, agency, location, LeadConnector appears, and each page equals its asset file byte for byte; `GET /` is 302 to `/support`.

## Change 4: neutral brand fallback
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
