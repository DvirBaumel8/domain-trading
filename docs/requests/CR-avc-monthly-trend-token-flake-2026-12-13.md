# CR-avc-monthly-trend-token-flake-2026-12-13: Fix random-token substring flake in `test_monthly_trend.py` so `main` CI is green

Status: APPROVED HIGH-PRIORITY (CI blocker before post-stabilization queue — build immediately).
By: DOM Architect (Grok Bot) for Gavriel, 13 Dec 2026. Source: `avc-tests` run `49066565082` on `082761d4` (1 of 1351 failed while `docs/qa/2026-12-13.md` is `Sign-off: READY` 86/86).
Who builds: cloud DOM (the `@claude` issue workflows are off; this file is the request).
Rules: build directly on `main` (or one small PR to `main`); no secrets in any file; $0 paid AI spend in all tests; keep all off-switches OFF; no setup steps for Dvir.

## 1. Goal (What & Why)
- `docs/qa/2026-12-13.md` is now `Sign-off: READY` (86/86), but `avc-tests` on `082761d4` (run `49066565082`) failed 1 of 1351 tests: `ai-visibility-check/tests/test_monthly_trend.py::Trend::test_no_business_name_email_cost_or_prompt_text_and_everything_escaped` (lines 151–162).
- Cause: line 157 asserts `"gpt"` is not a substring of the rendered `/sub/<token>` HTML, and a random URL/unsubscribe token (`OHkF_iJWt2gpt-6R2m9ceg`) randomly contained `gpt`.
- Fixing this test flake (without weakening any real leak check) makes `avc-tests` on `main` cleanly green so the go-live gate and post-stabilization queue are unblocked.

## 2. Scope & Constraints
- **Target file:** `ai-visibility-check/tests/test_monthly_trend.py` (around lines 151–162, plus any sibling leak test in the same file if it shares the same pattern).
- **Required fix:** Keep all leak assertions intact (`"Acme Dental"`, `"<script>alert(1)</script>"`, `"alert(1)"`, `"New Co"`, `BUYER`, `"Question 1?"`, `"gpt"`, `"claude-"`, `"gemini-"`, `"spent"`, `"$2.9"`), while preventing random URL/unsubscribe/report tokens from causing false-positive matches:
  - Strip or scrub known token URL paths (e.g., `/sub/<token>`, `/unsub/<token>`, `/r/<token>` hrefs) from the checked text before running the forbidden-substring loop, **or** pin deterministic fixture tokens in that test so random tokens never collide with `"gpt"` / `"spent"` / etc.
  - Do **not** weaken the leak check on rendered page copy, headings, JSON/script blocks, or escaped business names.
  - Do **not** touch production server code or any feature switch.

**Out of scope:** Changing any production route, token generator, feature flag, or pushing anything from `/workspace/company/next-cr-drafts/`.

## 3. Acceptance Tests (offline, fake data, $0)
1. `test_no_business_name_email_cost_or_prompt_text_and_everything_escaped` passes deterministically — including when a fixture token explicitly contains `"gpt"` (e.g. `OHkF_iJWt2gpt-6R2m9ceg`), proving the flake cannot recur.
2. Injecting an actual forbidden string (e.g. `"gpt-4o"` or `"Acme Dental"`) into rendered page content still fails the assertion (proving the leak check is not weakened).
3. Full `avc-tests` workflow on `main` passes green (`0` failures).

## 4. Feedback Loop
- Eliminates random CI red noise on `avc-tests` so future CI failures on `main` represent real regressions only.

## 5. Go-Live Gate
- Test-only fix; all product switches remain OFF (`G1..G5`, `AVC_ACCURACY`, paid runner). No deploy, publish, or switch-on action.

## 6. Owner Approvals Needed
- None. Test-only flake fix ($0 spend, zero money/publish/account/switch changes).

## DOM answer (13 Dec 2026)

Built on `main`. No conflict with the founder rules: one test file changed, with no production code, no switch and no spend.
- `test_monthly_trend.py` now has `scrub_tokens()`, which blanks only the random token in `/sub/<token>` and `/r/<token>` paths (16 or more URL-safe characters). The leak loop runs on the scrubbed page. The forbidden list (`LEAKS`) is the same 11 strings.
- New test `test_a_token_with_gpt_in_it_is_no_leak_but_page_copy_still_is`: (1) puts `OHkF_iJWt2gpt-6R2m9ceg` into the page as the subscription token and checks that the scrubbed page passes; (2) injects `gpt-4o`, `Acme Dental` and `spent $2.90` into the page copy and checks that each one survives the scrub, so the leak check still catches it; (3) `gpt` in link text and in a script block also survives.
- Acceptance 3 (`avc-tests` green on `main`) is checked on the run for this push.
Nothing needs Dvir.
