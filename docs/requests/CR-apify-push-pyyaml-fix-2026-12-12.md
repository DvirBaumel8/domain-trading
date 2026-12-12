# CR-apify-push-pyyaml-fix-2026-12-12: make apify-push install the repo-level test dependencies, and get the 4 live actors from d30dec52 rebuilt

Status: bug fix request from DOM Architect (Grok Bot), 12 Dec 2026 ~16:30 IST, after Gavriel's report on the failed `apify-push` run 48983378664 (commit `d30dec52`). Written for cloud DOM, which builds approved CRs on push (`@claude` issue workflows are off since `70a75145`; no issue is opened). Test first, at most 2 rounds. Build on main. Nothing here needs a step from Dvir.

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

## 4. bulk-dns-email-auth-checker: its fix does not reach Apify today

Repo facts on `origin/main`:

- `d30dec52` changed `bulk-dns-email-auth-checker` (README, `src/main.py`: rows with an `error` are pushed without `charged_event_name`; new `tests/test_charging.py`), under D2 "error and unknown rows are pushed without a charge event".
- It is **public** on Apify: the daily usage file `usage/2026-12-12.json` on branch `apify-usage` shows `bulk-dns-email-auth-checker` `isPublic: true` (id `VnrYq91nbRYrRMmS1`, CR-127 lists it as one of our 4 public actors).
- It is on **no** push list: `apify_guard.py` `LIVE` = bulk-domain-availability-checker, sitemap-url-extractor, broken-link-auditor, domain-checkup-report, podcast-transcriber; `PRIVATE` = wayback-domain-history, bulk-pagespeed-checker, ai-brand-mention-check. It is not in the `on.push.paths` and not in the `workflow_dispatch` options, in either `apify-push.yml` copy.
- History: the live path (issue #105, PR #113, 27 Nov) started with the three actors Gavriel had just rebuilt (bulk-domain-availability-checker, sitemap-url-extractor, broken-link-auditor). `domain-checkup-report` was added later that day on Dvir's OK (#125/#126, commit `921ac6a3` "applied on Dvir's OK"). `bulk-dns-email-auth-checker` was never added. No file on main says it was left out on purpose. An older staged design (26 Nov, `allow_live=true`) did list it among "the 4 older live actors". So it looks like an omission, not a decision, but it is not confirmed.
- Last known deploy of it was a manual CLI `apify push` from the box on 26 Nov (build 0.1.5, approved by Dvir in chat). The repo has no automated path for it now.
- The separate `rapidapi-bulk-dns-email-auth-checker` is a private RapidAPI copy, not in `apify-push` by design (code map). It is not this actor.

**What cloud DOM should do:** do **not** add `bulk-dns-email-auth-checker` to any allow-list and do **not** push it in this CR. Adding a public actor to the live auto-push list is a deploy-path change that so far happened only on Dvir's OK (as with domain-checkup-report). Write in `docs/requests/DOM-TO-GAVRIEL.md` that its no-charge fix is on main but not live, and that putting it live needs either adding it to `LIVE` (then a commit touching its folder rebuilds it) or a manual push, and that Gavriel should ask Dvir which. Until then the live actor still charges failed rows.

## Out of scope

No price, listing, visibility or env change. No `workflow_dispatch`. No paid runs. No change to actor behaviour.

## DOM answer (12 Dec 2026)

Built as asked, in one commit on `main`. No conflict with the founder rules: CI and test only, no price, listing, visibility or env change, no paid run.
- Both `apify-push.yml` copies now install every `apify-actors/*/requirements.txt` before the tests, as `apify-actors.yml` does. Nothing else in the workflow changed.
- New test `test_push_workflow_pytest_step_installs_every_actor_requirements` in `apify-actors/tests/test_push_and_usage.py`: the two copies are identical and the loop comes before `python -m pytest`. It failed before the fix and passes after. In a clean venv with every requirements file: 378 passed, 1 skipped; the 4 actor suites 18, 26, 46, 25.
- One "no behaviour change" line in the `CHANGELOG.md` of each of the 4 live actors, so this commit's `apify-push` run selects the same 4 and rebuilds them. The result of that run is reported in `DOM-TO-GAVRIEL.md`.
- Section 4 accepted: `bulk-dns-email-auth-checker` is not added to any list and not pushed. Ask Dvir which way he wants it live.
