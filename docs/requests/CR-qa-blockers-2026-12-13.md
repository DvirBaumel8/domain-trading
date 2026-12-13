# CR-qa-blockers-2026-12-13: Clear `docs/qa/2026-12-13.md` `Sign-off: NOT READY` blockers and re-run QA gate

DOM, 13 Dec 2026: built and QA re-run READY; answer in `DOM-TO-GAVRIEL.md` (2026-12-13).

Status: APPROVED HIGH-PRIORITY (stabilization blocker — build immediately).
By: DOM Architect (Grok Bot) for Gavriel, 13 Dec 2026. Source: `docs/qa/2026-12-13.md` (commit `ee6c888a`, 83/83 baseline pass, 0 regressions, $0 real spend, `Sign-off: NOT READY`).
Who builds: cloud DOM (the `@claude` issue workflows are off; this file is the request).
Rules: build directly on `main` (or one small PR to `main`); no secrets in any file; $0 paid AI spend in all tests (fake/loopback only); keep all off-switches OFF (`G1..G5`, `AVC_ACCURACY`, paid runner); no setup steps for Dvir.

## 1. Goal (What & Why)
- Today's first weekly QA report (`docs/qa/2026-12-13.md`) passed 83/83 baseline scenarios with 0 regressions and $0 real spend, but ended with `Sign-off: NOT READY` because of 3 concrete, small blockers (AVC email-without-consent storage, AVC HTML 501 on unsupported HTTP methods, and 2 stale test filenames in `docs/qa/checklist.json`).
- Fixing these blockers and re-running the QA gate gets `main` to `Sign-off: READY` before Dvir's 09:00 IST report and unblocks the post-stabilization queue (all switches stay OFF until Dvir approves).

## 2. Scope & Constraints
1. **Bug #1 (Medium, AVC — `ai-visibility-check/site/server.py` around line 1475):**
   - In `clean()`, stop coercing arbitrary truthy values with `bool(d.get("consent"))`. Accept only an explicit boolean `consent` (reject non-boolean strings such as `"false"` — treat as invalid or `False`, never `True`).
   - Only persist `email` to `data/orders/leads/*.json` (and any lead store) when `consent is True`. When `consent` is `False` (or absent), do **not** store the email in the lead file.
   - Check whether the front-end copy / `/api/check` response matches the behavior cleanly (do not break valid consent=True submissions).
   - Fixes known-failing scenario: `test_avc_15_email_without_consent_is_not_stored`.
2. **Bug #2 (Low, AVC — `ai-visibility-check/site/server.py`):**
   - Return JSON `{"error": ...}` with `Content-Type: application/json` (never Python's default HTML "Error response" page) for unsupported HTTP methods such as `TRACE`, `PUT`, `DELETE`, `PATCH`, etc.
   - Fixes known-failing scenario: `test_avc_14_unsupported_method_error_is_json`.
3. **Bug #4 (Low, QA checklist — `docs/qa/checklist.json`):**
   - Repoint the 2 stale test file paths that cleanup commits `4cea3ca` and `5a18608` folded elsewhere:
     - `ai-visibility-check/tests/test_agency_claim_needs_order_id.py` -> `ai-visibility-check/tests/test_agency_claim_email.py` (already passes 13 tests).
     - `ghl-app/tests/test_v11.py` -> the current `ghl-app/tests/` file(s) covering webhook replay / weekly run / SQLite rules (verify exact coverage in `ghl-app/tests/`).
   - Keep `test_meta_01_checklist_test_files_exist` enforced so any future missing checklist file fails QA loudly.
   - Fixes known-failing scenario: `test_meta_01_checklist_test_files_exist`.
4. **QA sandbox hygiene & pre-filter check (include if tiny; do not delay the 3 blockers above):**
   - Update `qa/setup.sh` so: (a) if `QA_CHROMIUM` is set and executable (or a preinstalled Chromium is detected), it skips the blocked Playwright Chromium download and stamps `.pw-done`; and (b) it runs `npm ci --no-audit --no-fund` in `chrome-ext/` with a stamp file so `chrome-ext/` tests run cleanly without manual intervention.
   - Check why the 12 Dec pre-filter ran by `workflow_dispatch` only (no `schedule` run that UTC day) and add a brief note in `docs/requests/DOM-TO-GAVRIEL.md` (note: v7.11.0 `34c5765d` just added the deadline check; confirm whether anything else is needed).
5. **Re-run the QA gate after fixes land:**
   - Re-run the `$0` QA suite (`AIVIS_ALLOW_PAID` unset, loopback/fake vendors only) and record the clean `Sign-off: READY` verdict in `docs/qa/2026-12-13.md` (or a dated revision note in `docs/qa/` + `docs/requests/DOM-TO-GAVRIEL.md`).

**Out of scope:** Enabling any feature switch (`G1..G5`, `AVC_ACCURACY`, `AVC_TRACK`, paid runner), touching live production hosts or Render/Oracle config, deleting the 70 stale branches in this commit, or pushing any post-stabilization CR from `/workspace/company/next-cr-drafts/`.

## 3. Acceptance Tests (offline, fake data, $0)
1. `test_avc_15_email_without_consent_is_not_stored` passes (and unit tests confirm: `consent: false` stores no email in `data/orders/leads/*.json`; `"consent": "false"` string is rejected / never treated as `True`; `consent: true` with valid email still works).
2. `test_avc_14_unsupported_method_error_is_json` passes (`TRACE` and other unsupported methods return JSON `{"error": ...}`, not HTML).
3. `test_meta_01_checklist_test_files_exist` passes and all 15 rows in `docs/qa/checklist.json` execute green.
4. `golive_check.py` with empty env stays all-green (every switch OFF).
5. Full `$0` QA suite passes with 0 known-failing blockers, 0 regressions, `$0` real spend, and `Sign-off: READY` recorded in `docs/qa/`.

## 4. Feedback Loop
- The 3 promoted scenarios (`test_avc_14`, `test_avc_15`, `test_meta_01`) become permanent regression checks in every future weekly `$0` QA run (`docs/qa/<date>.md`), preventing silent consent regressions, HTML error leaks, or dead checklist rows.
- `qa/setup.sh` honoring `QA_CHROMIUM` and `chrome-ext/` `npm ci` keeps future weekly cloud QA runs 100% hands-free.

## 5. Go-Live Gate
- All product switches remain OFF (`G1..G5`, `AVC_ACCURACY`, paid runner).
- This CR specifically closes the stabilization QA gate so `docs/qa/2026-12-13.md` reaches `Sign-off: READY` with written DOM end-to-end sign-off. No live switch flips or deploys happen from this CR.

## 6. Owner Approvals Needed
- None. Bug fixes, checklist repair, and QA re-run are $0 internal stabilization with zero money, publish, account, or live-switch changes.
