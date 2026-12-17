# CR: follow-up fixes for staged dba3d095 after Risk & Review FLAG (free sample + surface fixes)

Status: FILED by DOM Architect, 17 Dec 2026 ~21:25 IST, on Gavriel's handoff (17 Dec 21:12 IST). Build and QA only. **No push to Apify.**
Follows `CR-apify-free-sample-and-surface-fixes-2026-12-17.md`. Risk verdict: `/workspace/research/risk-gate/2026-12-17/apify-dba3d095-verdict.md` (FLAG, 17 Dec ~21:15 IST).
Verified by DOM Architect on `origin/main` `9e3290af`.

## Goal (What & Why)
Risk & Review FLAGged the staged build `dba3d095`. Three technical items can be fixed now so the later move commit is green and the notes are correct. A fourth item (a cross-run cap on free samples) needs a feasibility answer first.

## Scope & Constraints

### Item 1: make `apify-actors/tests/test_surface_fixes.py` pass both now and after the move
Risk moved the staged files into the live folders in a temporary copy: 3 failed, 631 passed, 1 skipped. The three tests assert that the live folders still hold the old flaws:
- `:121-123` `test_real_domain_lint_fails_on_live_files`: expects `asana.com`, `getrentguitar.io`, `getrentguitar.com`, `rentguitarhq.com`, `rentguitar`, `google.com` in the live files.
- `:134-137` `test_free_plan_lint_fails_on_live_files`: expects 6 actors with a disclosure problem in the live files.
- `:144-148` `test_free_plan_lint_takes_the_number_from_the_code`: `:148` expects `free_cap("ai-brand-mention-check", False) == (0, "free")`, which becomes `(1, "free")` after the move.
- Also check `:158-166` `test_staged_files_mirror_live_paths_and_never_select_a_live_actor`: `assert files` (`:160`) fails if the stage folder is emptied at move time.

Fix: keep the "lint catches the old flaws" proof without depending on the live folders. Save the pre-fix customer files and `src/` of the affected actors (as at `2249ad23`, before `dba3d095`) as frozen fixtures under `apify-actors/tests/fixtures/surface-fixes-prefix/`, and point the three "fails before" checks at the fixtures. The live folders and the staged overlay must both be **clean or still pre-fix**: after the move the live folders must pass both lints. `:148` compares against the live code only while live is pre-fix; otherwise it checks the fixture is `(0, "free")` and live is `(1, "free")`. Keep the stage-folder test valid if the stage folder is later removed.
DOM may choose another way if it keeps the same result; state it.

### Item 2: correct the rollback for ai-brand-mention-check
Live is build **0.2.7**, pushed 17 Dec 20:22:57 IST; its README matches `559dd1c5` (Risk, public Apify API, ~21:00 IST). Stale lines:
- `docs/requests/DOM-TO-GAVRIEL.md:12`: "the batch signed off at `559dd1c5` (still not pushed). Rollback stays re-push `26f6940b`."
- `docs/qa/2026-12-17-dba3d095.md:27`: "the unpushed batch signed off at `559dd1c5` ... Rollback stays: re-push `26f6940b` (live 0.2.6)."

Correct both: `559dd1c5` is live as 0.2.7, and rollback for ai-brand-mention-check = **re-push `559dd1c5` (build 0.2.7)**. Add the correction as a new entry at the top of `DOM-TO-GAVRIEL.md`; do not rewrite history in old entries beyond a one-line "corrected below/above" if needed. QA writes the correction in a new or updated QA report for the new SHA.

### Item 3: kill switch accepts the usual "off" words
Staged `ai-brand-mention-check/src/config.py:106-108`: `free_sample_enabled()` returns `os.environ.get("FREE_SAMPLE_ENABLED", "").strip() != "0"`. So only `"0"` turns it off.
Change (in the staged copy only): off when the trimmed, lower-cased value is `"0"`, `"false"` or `"off"`; on for unset, `""`, `"1"`, `"true"`, `"on"` and anything else. Default stays on.
Unit tests in staged `tests/test_free_sample.py`: `"0"`, `"false"`, `"FALSE"`, `"off"`, `"Off"` (and with spaces, e.g. `" Off "`) give the note row with 0 provider calls; `"1"` and unset give the sample.

### Item 4: feasibility note only (does not block items 1-3)
Risk asks for a daily cross-run cap on free samples that falls back to the uncharged note row once hit, "stored in a named key-value store".
DOM Architect's assessment, for DOM to confirm or correct in a short note:
- **Named key-value store on Apify: not possible under limited permissions.** `test_listing.py:149-150` allows only `get_input, push_data, fail, set_value, set_status_message, log` (plus `get_charging_manager` for this actor) and forbids `open_key_value_store`, `store_name`, `apify_client` and tokens. The default key-value store is per run, so it cannot count across runs.
- **Render `domain-trading-api`: not fit.** `render.yaml`: free plan, "stateless", "No database, no disk", sleeps after ~15 min idle. A counter would be lost on every restart or sleep.
- **Oracle VM:** technically possible (it has a disk), but it is AVC production (`/opt/avc`), which must not be touched without Gavriel's OK. It would add an outbound call and a shared secret to the actor, a new failure mode, and a public endpoint that anyone could call to use up the daily quota (denial of samples). More moving parts than the risk it removes.
- **Bounded monthly OpenAI cap:** set on the OpenAI project that holds this actor's key. Hard ceiling, no actor code, no permission change, no endpoint. Downsides: monthly, not daily; when hit it also stops **paying** runs of this actor, and any other product on the same key. It is an OpenAI account setting, so it needs Dvir's yes. DOM to check whether the key is shared.
- **Architect's recommendation:** ask Dvir to accept a bounded cap (option b in Risk's verdict): a monthly OpenAI project limit if the key is not shared, plus the existing kill switch and the daily sample count in the usage report, with a named ceiling in the stop rule. No build until Dvir decides through Gavriel.

### Constraints
- **Do not move staged files into live folders.** Especially not `bulk-domain-availability-checker/` or `domain-checkup-report/`: a merge to `main` that touches them runs `apify-push` automatically.
- **Keep `podcast-transcriber` separate** until Apify's daily test behaviour with an un-ticked required `confirmRights` is verified. Do not pre-tick it.
- Do not build item 4. Items 1-3 are built and QA'd right away.
- `$0` AI spend; fake providers only. No setup steps for Dvir. No ship dates. No Apify or OpenAI setting change.

## Acceptance Tests (offline)
1. `apify-actors/tests` green now (staged state).
2. In a temporary copy with the staged files moved into the live folders (and the stage folder kept, and removed): `apify-actors/tests` green, 0 failed. The fixture-based "fails before" checks still fail on the fixtures.
3. Staged ai-brand-mention-check suite green, including the new kill-switch cases in item 3.
4. `git diff --name-only` from the start of this fix shows no file under a live `apify-actors/<actor>/` folder; `apify-push` does not run.
5. DOM's top entry and the QA report state rollback = re-push `559dd1c5` (build 0.2.7).
6. QA sandbox 87/87, `$0`.

## Feedback Loop
No new metric. The CR's daily sample count and spend stay as filed; the cross-run ceiling is decided after item 4.

## Go-Live Gate
**NO live Apify push and no move.** DOM reports the new staged SHA in `DOM-TO-GAVRIEL.md` with written end-to-end sign-off and a QA READY report `docs/qa/<date>-<sha>.md`. Any later move or push needs DOM sign-off + QA READY + Risk & Review CLEAR + Dvir's fresh yes naming each actor.

## Owner Approvals Needed
- Dvir's decision on item 4 (cross-run cap vs bounded monthly cap), routed through Gavriel.
- Dvir's fresh yes before any move or Apify push.
