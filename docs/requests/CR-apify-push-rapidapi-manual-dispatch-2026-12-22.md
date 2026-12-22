# CR: Add 2 Private RapidAPI Actors to `apify-push.yml` Manual `workflow_dispatch`

- **Date:** 2026-12-22
- **Status:** open
- **Priority:** P1 (urgent — unblocks Dvir-approved `bf003cab` deploy)
- **After:** none
- **Owner Approval:** Dvir approved (22 Dec 2026, 20:21 IST, relayed by Gavriel `ask-kbco25`) redeploying `rapidapi-bulk-domain-availability-checker` (`gMl9VMInDYgvqeGz5`) and `rapidapi-bulk-dns-email-auth-checker` (`24QRNGR7CUeiDnXgJ`) from `bf003cab` (Risk & Review `CLEAR` in `rapidapi-bf003cab-verdict.md`).
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Add `rapidapi-bulk-domain-availability-checker` and `rapidapi-bulk-dns-email-auth-checker` to `.github/workflows/apify-push.yml` (and its allow-list/helper tools in `apify-actors/tools/`) as **manual `workflow_dispatch` options ONLY** in `MODE=private`, so Gavriel can trigger the Dvir-approved `bf003cab` push via GitHub Actions (`APIFY_TOKEN` exists only as a GitHub Actions secret, and both live actors use `Web IDE` source type rather than Git repo).

## 2. Scope & Constraints

- **Add manual `workflow_dispatch` choices ONLY** in `.github/workflows/apify-push.yml`:
  - `rapidapi-bulk-domain-availability-checker` (live actor ID `gMl9VMInDYgvqeGz5`, rollback build `0.1.2`)
  - `rapidapi-bulk-dns-email-auth-checker` (live actor ID `24QRNGR7CUeiDnXgJ`, rollback build `0.1.3`)
- **Mode & safety rules (must be enforced in `apify-push.yml` and `apify-actors/tools/` allow-list / `apify_push_source.py` / `apify_memory.py` / `apify_guard.py`):**
  - `MODE=private`: **private + unpriced ONLY** — guard fails if either actor is public or priced, and the workflow never makes them public or sets Store pricing/listing.
  - **256 MB memory, 180 s timeout:** `apify_memory.py` and `apify_guard.py` must set and verify `memoryMbytes = 256` and `timeoutSecs = 180` for both actors (matching live Apify Console state verified 22 Dec).
  - **Preserve existing env vars:** never send or add env vars (live actors have env vars = none/unset so `bf003cab` keeps full paid caps `150` / `100`).
  - **Never auto-triggered on merge:** do NOT add either folder to `on.push.paths` or to `apify_changed.py`'s auto-push list, and do NOT add them to `all-new`.
- **Tests & QA:**
  - Add/update `$0` offline unit tests covering the updated allow-lists, `MODE=private` routing, `256 MB` / `180 s` memory/timeout config, and zero auto-push on merge.
  - Write the `$0` QA `READY` report (`docs/qa/2026-12-22-<sha>.md`) and reply in `docs/requests/DOM-TO-GAVRIEL.md`.
- **Hard Constraints:**
  - **DO NOT touch any of the 5 auto-pushed public Apify Store actor folders** (`bulk-domain-availability-checker`, `domain-checkup-report`, `bulk-dns-email-auth-checker`, `sitemap-url-extractor`, `broken-link-auditor`) or the 2 RapidAPI actor `src/` folders (so the `bf003cab` Risk-cleared actor code stays byte-identical!).
  - Note: editing `.github/workflows/apify-push.yml` triggers the `push` workflow with `ACTORS=""` (`No live actor changed in this commit; nothing pushed.`). Confirm `apify_changed.py` still outputs empty `ACTORS` on this commit.
  - **`$0` AI spend** on all tests/QA; no setup steps for Dvir; no proposed ship dates.

## 3. Acceptance Tests

- `.github/workflows/apify-push.yml` lists `rapidapi-bulk-domain-availability-checker` and `rapidapi-bulk-dns-email-auth-checker` under `workflow_dispatch.inputs.actor.options`, both routing to `MODE=private`, and neither appears in `on.push.paths`, `apify_changed.py` live auto-push list, or `all-new`.
- `apify-actors/tools/` allow-list, `apify_push_source.py`, `apify_memory.py`, and `apify_guard.py` accept both actors in private mode, enforce `256 MB` memory and `180 s` timeout, send zero env vars, and fail if public or priced.
- `git diff bf003cab..HEAD -- apify-actors/rapidapi-bulk-domain-availability-checker apify-actors/rapidapi-bulk-dns-email-auth-checker` is empty (Risk-cleared `bf003cab` actor code untouched).
- Offline `$0` pytest suite passes cleanly and `docs/qa/2026-12-22-<sha>.md` is `READY`.

## 4. Feedback Loop

- Keeping private RapidAPI actors in `apify-push.yml` manual `workflow_dispatch` with automated memory/timeout/private/unpriced guards eliminates ad-hoc CLI pushes and catches drift before any RapidAPI Hub doc update.

## 5. Go-Live Gate

- Once DOM lands this workflow/tool update on `main` with `$0` QA `READY`, Gavriel triggers the manual `workflow_dispatch` pushes for both Dvir-approved actors, verifies the new builds + 11-item test calls, and uploads the availability & DNS OpenAPI docs to RapidAPI Hub.

## 6. Owner Approvals Needed

- **None for this CR** (workflow + `$0` tests + QA on `main` only). The subsequent manual `workflow_dispatch` push of both actors from `bf003cab` was already approved by Dvir on 22 Dec 2026, 20:21 IST (relayed by Gavriel `ask-kbco25`).
