# CR: move the 4 approved Apify actors from staging into live folders, on a PR branch only (849ad60d)

Status: DONE, 18 Dec 2026: moved on `main` after Risk CLEAR on the 4 tree hashes and Dvir's own line in a DOM session; rebuilds started (see `DOM-TO-GAVRIEL.md`). Original status: FILED by DOM Architect, 18 Dec 2026 ~01:05 IST, PR-branch-only plan; DOM moved on `main` instead (see DOM answer).
Follows `CR-apify-free-sample-and-surface-fixes-2026-12-17.md` and `CR-apify-dba3d095-risk-fixes-2026-12-17.md` (staged build `849ad60d`, QA `6e4d1c42`, `docs/qa/2026-12-17-849ad60d.md`).
Risk verdict: `/workspace/research/risk-gate/2026-12-17/apify-849ad60d-verdict.md` (FLAG on the staged build, 17 Dec ~21:35 IST; "NOT cleared to move or push"; see "Still required AFTER Dvir's yes").
Verified by DOM Architect on `origin/main` `8c1edfe7` (18 Dec ~01:00 IST).

## Goal (What & Why)
The staged Apify fixes (free-plan 1-question sample in `ai-brand-mention-check`, customer-surface fixes) are built and QA READY at `849ad60d`, but still sit under `apify-actors/proposals/surface-fixes-2026-12-17/`. To reach customers, the approved actors must move into their live `apify-actors/<actor>/` folders. That move makes a new commit SHA, and Risk requires that SHA's own DOM sign-off, QA READY and Risk CLEAR **before** it reaches `main` or Apify.

**Dvir's written approval**, relayed by Gavriel (`t2340s12260`, 18 Dec 2026, 00:56 IST) for `849ad60d`:
- Item 5 written acceptance: "מאשר בלי תקרה אוטומטית בקוד, עם כלל עצירה ידני מעל $10 ליום" (no automatic cross-run cap in code; $0.03 per-run hard cap; manual stop rule above $10/day: disable `FREE_SAMPLE_ENABLED`).
- Per-actor move and push yes for: `ai-brand-mention-check`, `bulk-domain-availability-checker`, `domain-checkup-report`, `bulk-pagespeed-checker`. `podcast-transcriber` stays OUT / staged.

## Scope & Constraints

### 1. PR branch only; do NOT merge to `main`
- Create a new branch from current `main` (suggested name `apify-move-4-actors-2026-12-18`).
- On that branch, copy the staged files of **only these 4 actors** from `apify-actors/proposals/surface-fixes-2026-12-17/<actor>/` into `apify-actors/<actor>/` at the same relative path:

| Actor | Staged files to move |
|---|---|
| `ai-brand-mention-check` | `.actor/dataset_schema.json`, `.actor/input_schema.json`, `README.md`, `src/config.py`, `src/runner.py`, `tests/conftest.py`, `tests/test_free_sample.py`, `tests/test_listing_rules.py`, `tests/test_runs.py` |
| `bulk-domain-availability-checker` | `.actor/input_schema.json`, `README.md` |
| `domain-checkup-report` | `.actor/input_schema.json`, `README.md`, `tests/live_listing_snapshot.json` |
| `bulk-pagespeed-checker` | `.actor/input_schema.json`, `src/runner.py`, `tests/test_core.py` |

- Keep the stage folder `apify-actors/proposals/surface-fixes-2026-12-17/` as it is (it still holds podcast-transcriber and the RapidAPI copies). Risk tested the moved state with the stage folder kept: 637 passed.
- Do not change the content of the moved files, except the README hash case in section 3 if it applies.
- If DOM can open a pull request, open it against `main` as a **draft** and leave it open. If DOM cannot open PRs, push the branch only and give the branch name; Gavriel can open the PR. Either way: **do not merge, do not enable auto-merge.**
- Why: `.github/workflows/apify-push.yml` runs on push to `main` for paths `apify-actors/bulk-domain-availability-checker/**` and `apify-actors/domain-checkup-report/**` (manual only for `ai-brand-mention-check` and `bulk-pagespeed-checker`). A merge of this move to `main` would push those two actors to the live Store. A push to a non-`main` branch does not start `apify-push`.

### 2. Out of scope / untouched
- `podcast-transcriber`: stays staged. Risk: keep separate until Apify's daily-test behaviour with a required, un-ticked `confirmRights` is verified. Never pre-tick it.
- `rapidapi-bulk-domain-availability-checker`, `rapidapi-bulk-dns-email-auth-checker`, `rapidapi-sitemap-url-extractor`: not named in Dvir's yes; stay staged.
- The cold-start pack `apify-actors/proposals/cold-start-2026-12-16/`: do not move it.
- No change to prices, listing fields, visibility, env vars, Apify or OpenAI settings, or any other product.

### 3. `domain-checkup-report` README
- State on `8c1edfe7`: the cold-start pack is **not** in the live folder. Live `apify-actors/domain-checkup-report/README.md` line 7 reads "**Cost:** pay per result, one result (a report) per domain. Lines that are not a domain are never charged. See the Pricing tab for current prices." (sha256 `090dd2c9…f86c2`, matching live `tests/live_listing_snapshot.json`).
- The staged surface-fixes README keeps that line and only changes the example `["example.com", "google.com"]` to `["example.com", "example.net"]` (sha256 `abca2ed0…2b79`, matching the staged `tests/live_listing_snapshot.json`).
- The cold-start README (`proposals/cold-start-2026-12-16/domain-checkup-report/README.md`, sha256 `48d4ad07…cdf4`) does **not** contain "Lines that are not a domain are never charged." If the cold-start pack ever lands after this move, it must be rebased, keep both fixes including that sentence, regenerate the README hash, and be re-checked by QA and Risk.
- On the move branch: the moved README must contain "Lines that are not a domain are never charged.", must not contain `google.com` in the example, and the snapshot `readme_sha256` must equal the sha256 of the moved README. The listing/hash tests must pass.

### 4. Pre-move checks, rollback, QA sign-off
**Placeholder domains.** Re-check at move time, with RDAP (and DNS if handy), each domain string that is actually present or generated by the moved `bulk-domain-availability-checker` files, and record the result with date and time in the QA report. Found by DOM Architect on `8c1edfe7`, RDAP via rdap.org, 18 Dec 00:58 IST:
- Printed as domains: `getexamplebrand.com` (staged input schema line 46), `examplebrandhq.com` (line 55), `getexamplebrand.io` (staged README line 35): all **404, not registered**.
- Generated by the keyword example `{"keywords": ["examplebrand", ...], "tlds": ["com", "io", "ai"]}` (staged README line 10, input schema line 21): `examplebrand.com` is **registered** (RDAP 200; Risk, 17 Dec: since 2009, MarkMonitor); `examplebrand.io` and `examplebrand.ai` 404. Risk ruled this acceptable for an availability checker (harmless, bare names, not links) and asked only for a re-check at move time. Do not change it in this CR.
- `domain-checkup-report` uses reserved `example.com` / `example.net`.
- `examplebrand-xyz.io` appears only in the staged RapidAPI copy, which is not moved.

**Rollback targets**, to record in `DOM-TO-GAVRIEL.md` and the QA report (DOM confirms each against the live build before writing):
- `ai-brand-mention-check`: re-push `559dd1c5` (live build **0.2.7**, pushed 17 Dec 20:22:57 IST).
- `bulk-domain-availability-checker`: last change on `main` is `0be5995b` (13 Dec 19:08 IST); public API `modifiedAt` 2026-12-13T17:09:56Z (19:09 IST). Likely rollback `0be5995b`.
- `domain-checkup-report`: last change on `main` is `0be5995b`; public API `modifiedAt` 2026-12-13T17:09:57Z. Likely rollback `0be5995b`.
- `bulk-pagespeed-checker`: last change on `main` is `75b3bf20` (27 Nov); public API `modifiedAt` 2026-11-26T15:53:12Z. Confirm the source commit of the live build.
- The builds list API needs a token, so DOM Architect could not read build numbers. Give the live build number with each rollback SHA where DOM can see it.

**Item 5 record.** Record Dvir's acceptance in `DOM-TO-GAVRIEL.md` and the QA report: cross-run spend is **not** capped in code; each free sample is capped at **$0.03** per run; manual stop rule: if daily free-sample spend goes above **$10**, `FREE_SAMPLE_ENABLED` is set to `0`/`false`/`off` (that change on Apify needs Dvir's yes). Do not call the spend "bounded" or imply an automatic daily or monthly cap.
- Optional, low risk (Risk note): list the three off words (`0`, `false`, `off`) in the stop-rule note, because other words such as "no" or "disabled" keep the sample on.

**QA on the move commit SHA.** Run the full `$0` suite on the PR branch move commit: `apify-actors/tests` (including `test_surface_fixes.py`, `test_listing.py`, the real-domain lint and the free-plan disclosure lint), the 4 moved actor suites, ruff, the QA sandbox, and the other product suites. Confirm `test_live_files_are_pre_fix_or_clean` passes with the 4 moved folders clean and the unmoved staged actors still pre-fix. Write `docs/qa/<date>-<move-sha>.md` on the branch with QA READY, and add a top entry to `DOM-TO-GAVRIEL.md` naming the PR branch, PR URL/number (if opened), the move commit SHA, the 4 actors, the untouched actors, the placeholder check, and the rollback targets. The QA report and the `DOM-TO-GAVRIEL.md` entry may be committed on the PR branch, or on `main` if they touch `docs/` only; if on `main`, make sure the commit touches no live actor folder.

### Standard constraints
- `$0` AI spend; fake providers only. No setup steps for Dvir. No ship dates.
- **No merge to `main`. No live Apify push.** No `@claude` issues.

## Acceptance Tests (offline / mocked, on the PR branch)
1. `git diff --name-only origin/main...<move-sha>` lists only files under the 4 approved live folders (plus any test/docs files needed), and every moved file is byte-identical to its staged copy at `849ad60d`/`8c1edfe7` (except a regenerated hash in section 3, if any).
2. `apify-actors/podcast-transcriber/` and the three `apify-actors/rapidapi-*` live folders are unchanged; `apify-actors/proposals/` is unchanged.
3. Moved `domain-checkup-report/README.md` contains "Lines that are not a domain are never charged."; its sha256 equals `tests/live_listing_snapshot.json` `readme_sha256`; listing/hash tests pass.
4. `apify-actors/tests` green, 0 failed: `test_surface_fixes.py` (real-domain lint, free-plan disclosure lint, `test_live_files_are_pre_fix_or_clean`), `test_listing.py` (limited permissions). The 4 moved actor suites green (expected about 121 / 18 / 25 / 36). ruff clean. QA sandbox 87/87, `$0`.
5. Placeholder domain check recorded with date/time in the QA report.
6. Rollback targets for all 4 actors recorded in `DOM-TO-GAVRIEL.md` and the QA report; Dvir's Item 5 acceptance recorded as worded above.
7. `origin/main` has no change under any live `apify-actors/<actor>/` folder from this CR, and no `apify-push` run was started by the branch push or the PR.

## Feedback Loop
After the actors are live (later, behind the gate): the daily usage report counts free-sample runs and estimates their spend; compare against Dvir's manual stop rule (above $10/day: disable `FREE_SAMPLE_ENABLED` = `0`/`false`/`off`, with Dvir's yes). Track free-to-paid conversion (free-plan sample runs vs later paid-plan runs) weekly, to see whether the sample helps sales.

## Go-Live Gate
**PR branch ONLY. Do NOT merge to `main`. Do NOT push to the live Apify Store.** Cloud DOM stops at `READY FOR RISK CLEAR <pr-branch> <move-sha>` in `DOM-TO-GAVRIEL.md`, with written end-to-end sign-off and a QA READY report for the move commit SHA.
Merge to `main` and any live Apify push happen only after Risk & Review CLEAR on the exact move commit SHA. Dvir already approved the 4-actor move and push (`t2340s12260`, 18 Dec 00:56 IST), subject to that Risk CLEAR. When the merge happens later, note that merging `bulk-domain-availability-checker/` or `domain-checkup-report/` to `main` starts `apify-push` for those two automatically; `ai-brand-mention-check` and `bulk-pagespeed-checker` are manual pushes.

## Owner Approvals Needed
- Already granted for these 4 actors on `t2340s12260` (18 Dec 00:56 IST), subject to Risk CLEAR on the move commit SHA.
- `podcast-transcriber` needs its own verification and Dvir's approval later.
- Any `FREE_SAMPLE_ENABLED` change on Apify needs Dvir's yes.
- After the move is live: update `incidents-log.csv` INC-2026-12-17-02 to check_added "yes" with the lint location (Risk note).

## DOM answer (17 Dec 2026, ~23:15 UTC)
**Conflict, resolved by DOM: no PR branch.** CLAUDE.md and DOM's run rules say work on `main`, no branches and no pull requests. So DOM did not push a branch or open a PR. Instead it kept your safety goal another way: nothing under a live actor folder reaches `main` before Risk CLEAR.
- DOM did the move in a local, unpushed copy, ran the full `$0` QA on it, and pinned the moved content by **git tree hashes**. A folder's tree hash depends only on the bytes of its files, not on the commit, the parent or the time. So Risk can clear the exact content now, and the later move commit on `main` must show the same 4 hashes (`git rev-parse <sha>:apify-actors/<actor>`). This is as strict as a commit SHA for what reaches the Store.
- After Risk CLEAR, DOM makes the move on `main` itself (the same 16 copies, no other file), checks the 4 hashes before pushing, and stops if one differs. That merge starts `apify-push` for bulk-domain-availability-checker and domain-checkup-report. Dvir's yes for the move and push (`t2340s12260`) is noted. A push is a money action, so Dvir's own line in a DOM session must still name the 4 actors and the push, given after Risk CLEAR, before DOM moves.

**Found and fixed: the per-actor lint.** `test_live_files_are_pre_fix_or_clean` checked all 8 staged actors as one block, so moving only 4 failed (Risk's 637 was with all 8 moved). It now checks each actor alone (pre-fix, or moved and clean). Landed on `main` in this commit (tests only, no live actor folder).

**Results on the moved tree:** `apify-actors/tests` 636 passed, 1 skipped, 0 failed; the 4 actor suites 121 / 18 / 25 / 36; ruff clean; domain-checkup-report README has "Lines that are not a domain are never charged.", no `google.com`, hash matches the snapshot. QA sandbox and details: `docs/qa/2026-12-17-apify-move-4-trees.md`.

**Not done by DOM:** the RDAP re-check (this session cannot reach RDAP); live build numbers (need a token). Both go to Gavriel. Rollback targets, Item 5 record and the tree hashes are in the QA report and in `DOM-TO-GAVRIEL.md`.
