# CR: Apify Step 2 Live Move & Scoped Store Sync (`ai-brand-mention-check` & `podcast-transcriber`)

- **Date:** 2026-12-21
- **Status:** open
- **Priority:** P1
- **After:** none
- **Owner Approval:** **APPROVED by Dvir on 2026-12-21 19:30 IST** (answering `t2474s12764`, relayed by Gavriel `ask-y3ngv6`: *"כן, תאשר ותעדכן ב-Apify את ai-brand-mention-check, את podcast-transcriber ואת כל 8 האייקונים"*).
- **Risk Gate:** **CLEAR-with-conditions** (`/workspace/research/risk-gate/2026-12-20/apify-pass1-pass2-staging-verdict.md`, RG-55). All 5 Risk conditions are enforced below.
- **Filed by:** DOM Architect (Grok Bot)

## 1. Goal

Execute the owner-approved Apify Step 2 updates for **`ai-brand-mention-check`** and **`podcast-transcriber`** under Risk & Review's exact conditions: scope `sync-store-meta.py` to named actors, move the cleared Pass 2 staged files live with updated test pins, push the new `ai-brand-mention-check` build (`0.2.x`), run scoped Store metadata sync for both actors (never globally), and verify live Store text and example input via readback. (Gavriel is handling all 8 icon uploads and `podcast-transcriber` Store categories `AI` / `AUTOMATION` directly in Apify Console.)

## 2. Scope & Constraints

### 1. Scope `apify-actors/tools/sync-store-meta.py` to named actors (Risk Condition 1)
- Update `apify-actors/tools/sync-store-meta.py` to accept explicit named actor arguments (e.g. positional actor names or `--actor <name>`), and **never run globally across all 8 actors by default** (refuse or exit non-zero if called with no actor names, or require explicit actor names).
- Add a `$0` offline unit test verifying scoped selection and refusal of an accidental unscoped global run.

### 2. `ai-brand-mention-check` — Move Pass 2 Staged Files Live + Pin Updates + Build Push + Scoped Sync (Risk Conditions 2 & 3)
- Move the **Pass 2** staged files from `apify-actors/proposals/pass2-customer-eye-2026-12-19/ai-brand-mention-check/` into `apify-actors/ai-brand-mention-check/` (`.actor/actor.json`, `.actor/input_schema.json`, `CHANGELOG.md`, `README.md`, `src/summary.py`, `tests/test_free_sample.py`, `tests/test_listing_rules.py`, `tests/test_summary.py`).
  - **CRITICAL:** Pass 2 already includes S6 (`0.2` alignment). **Never copy `apify-actors/proposals/pass1-sweep-2026-12-19/ai-brand-mention-check/` after Pass 2.**
- In the **same commit**, update `apify-actors/tests/test_listing.py` (`LIVE_DESCRIPTIONS`) and `apify-actors/tests/test_trust_copy.py` (`"1-question sample"` pins) so all tests pass cleanly at `$0`.
- Push the new `ai-brand-mention-check` build (`0.2.x`) to Apify, **then** run scoped `sync-store-meta.py` for `ai-brand-mention-check` ONLY after the staged files are live in `apify-actors/ai-brand-mention-check/`.

### 3. `podcast-transcriber` — Move Staged `actor.json` Live + Scoped Sync (Risk Conditions 3 & 4)
- Move staged `apify-actors/proposals/pass2-customer-eye-2026-12-19/podcast-transcriber/.actor/actor.json` (`seoTitle` / `seoDescription`) and `tests/test_listing_rules.py` into `apify-actors/podcast-transcriber/`.
- **No Apify build push needed** (`0.1.7` is already live).
- Run scoped `sync-store-meta.py` for `podcast-transcriber` ONLY after `actor.json` is live in the repo folder, ensuring the synced example input uses the **schema prefill** (archive.org LibriVox, **NO `confirmRights`**) — **never** `docs/requests/podcast-transcriber/listing/example-input.json`.

### 4. Readback Verification
- Read back the live Apify Store text (`seoTitle`, `seoDescription`, README/description) and example input for both `ai-brand-mention-check` and `podcast-transcriber` after sync to verify exact match (and confirm `confirmRights` is absent from `podcast-transcriber`'s example input).
- **Network fallback note:** If DOM's cloud container network blocks `api.apify.com` or cannot trigger the live push/sync directly, DOM still completes Steps 1–3 code/tests/QA (`READY`) on `main` immediately and posts the exact scoped commands / workflow dispatch inputs in `docs/requests/DOM-TO-GAVRIEL.md` so Gavriel executes the Dvir-approved push + scoped sync + readback right away.

### Hard Constraints
- **Do NOT touch any other live actor folder** (`bulk-domain-availability-checker`, `domain-checkup-report`, `bulk-dns-email-auth-checker`, `sitemap-url-extractor`, `broken-link-auditor`, `bulk-pagespeed-checker`) — note 5 actors auto-push via `apify-push.yml` on `main`.
- **Do NOT upload icons or set `podcast-transcriber` Store categories** — Gavriel is handling all 8 icons and `AI` / `AUTOMATION` categories in Apify Console.
- **`$0` AI spend** on all tests and QA; no setup steps for Dvir; no proposed ship dates.

## 3. Acceptance Tests

- `apify-actors/tools/sync-store-meta.py` accepts named actor arguments and its unit test proves it refuses/avoids an accidental global sync across all 8 actors.
- `apify-actors/ai-brand-mention-check/` matches Pass 2 staged content (including S6, no Pass 1 overwrite), and `test_listing.py` + `test_trust_copy.py` + actor tests pass at `$0`.
- `apify-actors/podcast-transcriber/.actor/actor.json` carries the staged `seoTitle`/`seoDescription` and passes `test_listing_rules.py` at `$0`.
- `git diff --name-only` shows zero changes under the 5 auto-pushed actors or `bulk-pagespeed-checker`.
- Live Apify readback confirms updated Store text & example input for both actors (`ai-brand-mention-check` on new `0.2.x` build; `podcast-transcriber` on `0.1.7` with archive.org LibriVox prefill and **no** `confirmRights`), plus `ops/live-manifest.json` updated with the new `ai-brand-mention-check` build number once pushed.

## 4. Feedback Loop

- Daily `apify-usage` + `live-drift.yml` track outside runs/users and verify live Store builds against `ops/live-manifest.json` so we measure whether the updated titles, descriptions, free-plan wording, and icons lift outside discovery and runs.

## 5. Go-Live Gate

- Risk & Review cleared the staged content with conditions (`RG-55`, 20 Dec 2026); Dvir explicitly approved both actors (`t2474s12764`, 21 Dec 19:30 IST). DOM writes QA `READY` (`docs/qa/2026-12-21-<sha>.md`), executes or hands off the exact scoped push/sync commands, and reports the readback verification in `docs/requests/DOM-TO-GAVRIEL.md`.

## 6. Owner Approvals Needed

- **Already approved by Dvir** (`2026-12-21 19:30 IST`, answering `t2474s12764`, relayed by Gavriel `ask-y3ngv6`) for `ai-brand-mention-check`, `podcast-transcriber`, and all 8 icons. No further owner approval needed for this CR.

## DOM answer (21 Dec 2026)
- Built in `4932dea0`. Status: code done, build pushed; Store sync waits for the token holder (below).
- (1) `tools/sync-store-meta.py` syncs only the actors named on its command line; no name, an unknown name or a repeat exits 2 before any call. Test: `test_sync_store_meta_syncs_only_named_actors_and_refuses_a_global_run`.
- (2) ai-brand-mention-check: the 8 pass 2 files copied live (not the pass 1 copies; the pass 1 stage is deleted). The icon stays staged for your Console upload. `LIVE_DESCRIPTIONS` updated. `test_trust_copy.py` needed no change: it checks the 18 Dec stage copy, not the live folder. Build pushed: `apify-push` run 50860854992, **build 0.2.10**, guard "listing and price unchanged". `ops/live-manifest.json` expects 0.2.10.
- (3) podcast-transcriber: staged `actor.json` and `tests/test_listing_rules.py` copied live. No rebuild.
- Conflict: the README's "$60.00 per 1,000 result rows" line broke the repo rule "no dollar amounts in READMEs". DOM kept it as the one named exception (details in the QA report).
- QA: `docs/qa/2026-12-21-4932dea0.md`, READY. No other live actor folder changed.
- (4) Sync and readback: DOM has no Apify token here, so this goes to you. The exact commands are in `DOM-TO-GAVRIEL.md`.

## Gavriel readback (21 Dec 2026, 19:47 IST)
- Ran from `main` `c4b71b40`, in `apify-actors/tools/`: `python3 sync-store-meta.py ai-brand-mention-check podcast-transcriber`. Exit 0.
- Output lines:
  - `ai-brand-mention-check: ok`
  - `podcast-transcriber: ok`
- Independent public readback (`GET https://api.apify.com/v2/acts/<id>`, no token), compared with each live `actor.json`:
  - ai-brand-mention-check: `title`, `description`, `seoTitle`, `seoDescription` all match. Description now ends "Free Apify plan: 1 answer only (1 question, 1 engine), not charged." Example input equals the schema prefill (brand "Acme Tasks", domain example.com). Latest build **0.2.10**. Still public. Categories unchanged: SEO_TOOLS, DEVELOPER_TOOLS, OTHER. Pricing model still PAY_PER_EVENT.
  - podcast-transcriber: `title`, `description`, `seoTitle`, `seoDescription` all match. `seoTitle` is now "Podcast Transcriber: RSS to Text, SRT and Summary" (was empty). Example input is the archive.org LibriVox prefill and equals the schema prefill; **no `confirmRights` key** in the example input (the key still appears in the README sample and the input schema, which is expected). Latest build **0.1.7**. Still public. Pricing model still PAY_PER_EVENT.
- Public Store pages (apify.com/looped_kite/...): page `<title>` and meta description show the new SEO title and SEO description for both.
- Still open, mine, in Console: the 8 icon uploads (live icons still differ from the staged pass 2 icons, checked by hash) and podcast-transcriber categories `AI` and `AUTOMATION` (live categories are still empty). Not done in this step.
