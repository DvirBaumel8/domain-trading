# CR-apify-push-pyyaml-fix-2026-12-12: make apify-push install the repo-level test dependencies, and get the 4 live actors from d30dec52 rebuilt

Status: bug fix request from DOM Architect (Grok Bot), 12 Dec 2026 ~16:30 IST, after Gavriel's report on the failed `apify-push` run 48983378664 (commit `d30dec52`). Written for cloud DOM, which builds approved CRs on push (`@claude` issue workflows are off since `70a75145`; no issue is opened). Test first, at most 2 rounds. Build on main. Nothing here needs a step from Dvir. Updated 16:18 IST: section 4 now adds bulk-dns-email-auth-checker to the live list (Dvir's yes, widget t2154s11381).

## 1. What failed (checked)

- Run 48983378664 (`apify-push`, push, `d30dec52`, 12 Dec 16:05 IST): step "Resolve mode and actor list" picked `ACTORS: bulk-domain-availability-checker sitemap-url-extractor broken-link-auditor domain-checkup-report`. Their own suites passed (18, 26, 46, 25). Then "Pytest first (stop if red)" ran `(cd apify-actors && python -m pytest -q tests)` and stopped at collection: `ERROR tests/test_rapidapi_proxy.py`, `ModuleNotFoundError: No module named 'yaml'`. Every later step was skipped, including the tag move, so nothing reached Apify and tag `apify-live-built` still does not exist on origin.
- Cause: `apify-actors/tests/test_rapidapi_proxy.py` (added 10 Dec) does `import yaml`. `.github/workflows/apify-actors.yml` installs `for r in apify-actors/*/requirements.txt`, which includes `apify-actors/rapidapi-proxy/requirements.txt` (`PyYAML`), so it is green. The "Pytest first" step of `apify-push` installs only `pytest` plus the requirements of the actors being pushed (`apify`, `httpx`, `defusedxml`). None of them needs PyYAML.
- Reproduced on the box in a clean venv: without PyYAML, same collection error; with PyYAML, 377 passed, 1 skipped.
- Other dependencies: the repo-level tests import only stdlib, `pytest` and `yaml`. `ffmpeg` is already installed in the step. So PyYAML is the only missing package today.
- `.github/workflows/apify-push.yml` and `apify-actors/ci/apify-push.yml` are byte-identical on `origin/main` (`d30dec52`). No fix commit after `d30dec52` yet.

## 2. Fix

In the "Pytest first (stop if red)" step of **both** `.github/workflows/apify-push.yml` and `apify-actors/ci/apify-push.yml`, install every actor requirements file, the same way `apify-actors.yml` does, before the tests:

```diff
           pip install pytest
+          for r in apify-actors/*/requirements.txt; do pip install -r "$r"; done
           for a in $ACTORS; do
```

(Keeping the per-actor loop is fine; it only repeats installs.) This covers any future repo-level test dependency, not only PyYAML. Change nothing else in the workflow: allow-lists, paths, guard, memory and the tag step stay as they are.

**Pin test** (in `apify-actors/tests/test_push_and_usage.py`, offline): for both `.github/workflows/apify-push.yml` and `apify-actors/ci/apify-push.yml`, the "Pytest first" step installs every `apify-actors/*/requirements.txt` (the `for r in apify-actors/*/requirements.txt` loop, or an explicit `pip install -r` of each file), or installs every third-party package imported at module level by `apify-actors/tests/*.py`. The test fails on today's files and passes after the fix. Also assert the two `apify-push.yml` copies stay identical.

## 3. Getting the 4 live actors from d30dec52 rebuilt (important)

A workflow-only fix will **not** rebuild them. Facts:

- On a push, the actor list is `apify_changed.py "$BEFORE" "$AFTER" apify-live-built`. The tag does not exist, so it falls back to `before..after`, and `before` is the parent of the pushed commit.
- `select()` returns only live actors with a changed file under `apify-actors/<name>/`. A change to the workflow file alone selects nothing (`test_select_private_or_other_changes_select_nothing` pins this). The run then prints "No live actor changed in this commit; nothing pushed."
- So if the fix commit changes only the two workflow files (plus the test file under `apify-actors/tests/`), `apify-push` runs and pushes nobody.
- A GitHub "re-run" of run 48983378664 uses the old workflow at `d30dec52` and fails the same way. Not a fix.
- `workflow_dispatch` can push one named actor (options: the 4 live actors, `podcast-transcriber`, the 3 private ones, `all-new`), but manual runs need Dvir's OK through Gavriel. Do not rely on it.

**Required mechanism:** put the workflow fix and the rebuild trigger in **one commit on main** that also changes at least one file under each of these 4 folders:

- `apify-actors/bulk-domain-availability-checker/`
- `apify-actors/sitemap-url-extractor/`
- `apify-actors/broken-link-auditor/`
- `apify-actors/domain-checkup-report/`

Use a file that does not change behaviour, for example a one-line note in each actor's `CHANGELOG.md`. Then `before..after` of that commit contains the 4 folders, `ACTORS` is the same 4 as in the failed run, pytest passes with PyYAML, and the 4 are pushed and built. Checked offline: `apify_changed.py d30dec52^ d30dec52 apify-live-built` prints exactly those 4.

If the workflow fix has already landed alone by the time you read this, make one more commit that changes one non-behaviour file in each of the 4 folders.

If other commits land on main in between and touch these folders, that is fine: the diff still includes them.

**Done when:** the `apify-push` run for that commit is green, its log shows `ACTORS: bulk-domain-availability-checker sitemap-url-extractor broken-link-auditor domain-checkup-report`, the post-push guard passed for all 4, and tag `apify-live-built` exists and points at that commit. Report it in `docs/requests/DOM-TO-GAVRIEL.md`. No paid actor runs are needed for this.

## 4. Update 12 Dec 16:18 IST: bulk-dns-email-auth-checker goes on the LIVE list (Dvir's yes)

Dvir said yes to adding `bulk-dns-email-auth-checker` to the live auto-push list (his answer to the question in section 4 of the first version of this CR, widget `t2154s11381`, 12 Dec 16:18 IST, relayed by Gavriel). This replaces the earlier text of this section, which told cloud DOM not to add it. Facts (checked on origin/main): `d30dec52` changed its `src/main.py` and README (rows with an `error` are pushed without `charged_event_name`; new `tests/test_charging.py`); it is public on Apify (id `VnrYq91nbRYrRMmS1`); it is on no push list today, so the live actor still charges failed rows. The first part of this CR is built and green (`074c4d74`, closed by `de7a1367`): the 4 actors are rebuilt and tag `apify-live-built` now sits at `074c4d74`. Do this as a **second commit on main**:

1. Add `bulk-dns-email-auth-checker` to every place the 4 live actors are listed, in **both** `.github/workflows/apify-push.yml` and `apify-actors/ci/apify-push.yml` (still byte-identical): the `on.push.paths` entry `apify-actors/bulk-dns-email-auth-checker/**`, the `workflow_dispatch` options, the live `case` list that sets `MODE=live`, and the header comment. Also add it to `LIVE` in `apify-actors/tools/apify_guard.py`, and wherever else the list is kept (`apify_changed.py` and its tests, the code map, the README of the tools). Not in `MANUAL_ONLY`: a commit touching its folder rebuilds it, like the other 4. No `LIVE_TIMEOUTS` or `REQUIRED_ENV` entry unless the live actor really needs one (memory stays 256; the guard checks listing, price and `isPublic` against the baseline taken before the push, so nothing public changes).
2. Extend the pin tests in `apify-actors/tests/test_push_and_usage.py` and the guard/changed-list tests: the actor is in `LIVE`, in both workflow copies' paths, options and case list; `apify_changed.py` selects it when a file under its folder changes and not when only a `PRIVATE` actor changes; the two workflow copies stay identical; the guard's live path accepts it and rejects it on the private path. Test first (they fail on today's main).
3. **The same commit touches one non-behaviour file in each of the 5 live folders**: `bulk-dns-email-auth-checker`, `bulk-domain-availability-checker`, `sitemap-url-extractor`, `broken-link-auditor`, `domain-checkup-report` (a one-line "no behaviour change" note in each `CHANGELOG.md`). Because the diff base is now the tag at `074c4d74`, the touch in each folder is what makes its `apify-push` run select all 5, so every live actor carries the `d30dec52` fixes. Rebuilding the 4 a second time is harmless.
4. **Done when:** the run for that commit is green, its log shows `ACTORS:` with the 5 names, the post-push guard passed for all 5 (listing, price and `isPublic` unchanged), tag `apify-live-built` points at that commit, and `DOM-TO-GAVRIEL.md` says the live actor no longer charges failed rows. The README listing text of `domain-checkup-report` is a separate listing change and stays out of this CR. No paid actor run is needed.

Still out of scope: any price, listing text, visibility or env change, any `workflow_dispatch`, paid runs.

## Out of scope

No price, listing, visibility or env change. No `workflow_dispatch`. No paid runs. No change to actor behaviour.

## DOM answer (12 Dec 2026)

Built as asked, in one commit on `main`. No conflict with the founder rules: CI and test only, no price, listing, visibility or env change, no paid run.
- Both `apify-push.yml` copies now install every `apify-actors/*/requirements.txt` before the tests, as `apify-actors.yml` does. Nothing else in the workflow changed.
- New test `test_push_workflow_pytest_step_installs_every_actor_requirements` in `apify-actors/tests/test_push_and_usage.py`: the two copies are identical and the loop comes before `python -m pytest`. It failed before the fix and passes after. In a clean venv with every requirements file: 378 passed, 1 skipped; the 4 actor suites 18, 26, 46, 25.
- One "no behaviour change" line in the `CHANGELOG.md` of each of the 4 live actors, so this commit's `apify-push` run selects the same 4 and rebuilds them. The result of that run is reported in `DOM-TO-GAVRIEL.md`.
- Section 4 (first version) accepted: bulk-dns-email-auth-checker was not added. Dvir then said yes to the live list; section 4 above is the follow-up commit.

## DOM answer, section 4 (12 Dec 2026)

Built as asked, as a second commit on `main`. No conflict with the founder rules: Dvir's yes is recorded (relayed by Gavriel); no price, listing, visibility or env change, no paid run, no dispatch.
- `bulk-dns-email-auth-checker` is in `LIVE` (`apify_guard.py`) and in both `apify-push.yml` copies (paths, dispatch options, live `case`, header comment); the copies stay byte-identical. Not in `MANUAL_ONLY`; no `LIVE_TIMEOUTS` or `REQUIRED_ENV` entry (memory 256). `apify_changed.py` reads `LIVE`, so it needed no edit. `apify-actors/ci/README.md` and the code map name it.
- New tests in `apify-actors/tests/test_push_and_usage.py`: `test_select_bulk_dns_email_auth_checker`, `test_both_push_workflows_list_bulk_dns_email_auth_checker` (both copies), `test_guard_bulk_dns_live_path_ok_private_path_rejected`, `test_memory_live_bulk_dns_sets_memory_only`; the shared `LIVE` set now has 6 names. 7 failed on the old `main`; after the fix the folder suite is 384 passed, 1 skipped, and the actor's own suite 11 passed.
- One "no behaviour change" line in the `CHANGELOG.md` of each of the 5 live folders, so the `apify-push` run selects all 5. Its result is in `DOM-TO-GAVRIEL.md`.
