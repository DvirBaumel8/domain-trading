Status: Gavriel contract C5, 2026-12-04 (AVC register check the owner can trust), plus the earlier ask to exclude the target from the match count. Code only in this round, no deploy, no paid engine call, no network in tests (CI blocks sockets). Open a PR to main, do not push to main. At most 2 rounds.

Who: DOM Architect, via Gavriel.

Why: the public Raleigh sample (main `509ec236`) shows "6 / 62 names matched the official register / names checked". A customer reads that 6 as six competitors. It is not: those 6 are verified *mentions*, and 2 of them are the target practice itself. Unique other practices confirmed today are 4 of 48. None of the top 6 in the table carries a ✓ (the 4 confirmed names sit lower in the list). The unverified box only shows "56 of 62 … were not found", with no list, so the owner cannot judge it. A local dentist recognises most of those names as real neighbours, so a 90% "not found" rate makes our tool look broken. C5 (quality review, section 4.1, 4 Dec 2026) is the contract; its acceptance tests are the definition of done. This CR restates them so the work is self-contained in the repo.

## How the counts work today (DOM read of main `909a263b`)

- A mention is verified when `parse.find_mentions` sets `roster_name` (see `Mention.verified`). Matching already uses the register legal name, organisation `other_names` (alias), and a street-address key on the same list item (`parse.py`, `roster.py`). `from_nppes` still requests **NPI-2 organisations only**; it does not load individual (NPI-1) practitioner records, and `RosterEntry` has no practitioner field. The Raleigh fixture roster (`engine/tests/fixtures/raleigh/roster-anon.csv`) is a name column only.
- The KPI in `report_pro.render` is mention-based: `total_named - len(unv) / total_named`, i.e. verified mentions over every mention, **including the target**. The warning box uses the same two numbers (`len(unv) of {total_named} business-name mentions … were not found`). There is no list of unmatched names.
- `score.other_businesses` is already the one unique-other-business list (target excluded, verified flag included) used by the KPI "other businesses named", the findings text, and the "Top 6 of N" table. A row gets a ✓ when that flag is true. On the saved Raleigh run, the top 6 flags are all false.
- Measured on main, no code change, zero engine calls:
  - **Saved real Raleigh run** (the public sample's input): 48 other businesses, 6 / 62 verified mentions, 56 unverified mentions, **4 unique other practices confirmed**, 2 target mentions in 2 answers. 4 + 44 = 48. Score 13 / 15 answers.
  - **Anonymised fixture** (`engine/tests/fixtures/raleigh`, city `Dusanun, NC`): 49 other businesses, 6 / 65 verified mentions, **4 unique other practices confirmed**. Token substitution changes a few parse boundaries, so fixture counts are not the public-sample counts. Do not pin the public sample to the fixture numbers.

The earlier "headline should show 5, not 6" guess treated the 6 as unique names. It is mention-based (2 target + 4 others). Do not pin X to 5.

## What to change (C5 output)

Keep to register and count code and the report's register section. C2–C4 and C6–C10 are a separate job.

1. **Headline KPI** becomes a unique-practice count the owner can trust, target excluded:

   Visible text, exact sense of C5: **“practices AI named that we confirmed exist: X of Y”** (X and Y may be in the `<b>` and the phrase in the `<span>`, or the other way around, as long as a reader sees that wording and the two numbers).

   Definitions, locked by a test:
   - **Y** = unique other businesses named: `len(other_businesses(records, target))`. Same list, and the same Y, as the "other businesses named" KPI, the findings text ("while Y other businesses were named"), and the table caption ("Top 6 of Y").
   - **X** = how many of those Y we confirmed exist, by **name, alias (organisation other-names), practitioner name, or address**.
   - **Unconfirmed** = the Y − X names. X + (number of unconfirmed names) = Y.
   - The target is in none of X, Y, or the unconfirmed list.

2. **Raw mention counts leave the KPI row.** Do not show "6 / 62", "56 of 62", or a "not found" percentage in the KPI. The old "names matched the official register / names checked" headline goes away.

3. **Unconfirmed names are listed** under a heading whose sense is **“could not confirm; check these yourself”**. Every unmatched name appears (real names on a paid, non-anonymised report; Practice A / B / … aliases when `anonymize=True`). The existing anonymize leak guard must cover this list (a leftover real name still raises `ValueError`). The public sample stays anonymised.

4. **Matching** also uses practitioner name, and the NPI roster used in production includes organisation **and individual** records with addresses. Keep today's legal-name, alias, and address matching, and the existing unit tests for those. Add tests with a mocked NPPES opener (no network):
   - an NPI-1 individual is stored (name, credential, address);
   - a mention such as "Dr. Jane Smith" or "Jane Smith, DDS" confirms that practitioner (or their practice, if that is how you model it);
   - alias and address matches still work;
   - a CSV can carry practitioner / other-names / address columns.
   How you store the practitioner on `RosterEntry` and how you shape the NPI-1 display name is your call, as long as the tests above pass and existing alias/address tests stay green.

5. **The table ✓** still marks a confirmed name in "Who AI recommends instead". If a confirmed other-practice is in the top 6, it must show the ✓ (today none do, because the 4 confirmed names are not in the top 6 — that is allowed if it remains true; do not invent a match to force a ✓).

## Acceptance (exact C5 tests, plus count consistency)

- On the Raleigh fixture, **measure the matched share before and after and report both in the PR description**. There is no fixed target for X. Baseline, if matching on the name-only fixture does not improve: X = 4, Y = 49, unconfirmed = 45.
- Every unmatched name appears in the unconfirmed list. A unit test builds a small records set with a mix of confirmed and unconfirmed others, plus the target, and asserts: the headline shows X of Y, the list has exactly the unconfirmed names, the target is absent, and X + len(list) = Y.
- The sample path stays anonymised: `render(..., anonymize=True)` never contains a real fixture competitor name, including in the unconfirmed list, and the leak guard still raises when a finding (or any other field) carries one.
- Add or extend tests in `engine/tests/test_sample_fixes.py` (or a new `engine/tests/test_register_c5.py`) for: the new headline wording, target exclusion, X + unconfirmed = Y on the fixture, every unconfirmed name listed, practitioner match, and "not found" / "6 / 62"-style mention fractions absent from the KPI row.
- Update `test_headline_is_matched_over_checked` (it currently pins "names matched the official register / names checked" and "not found in the official register"). Keep "may not exist" off the register-trade report (already tested).
- **Do not change** `ai-visibility-check/site/sample-report.html`, `sample-report.pdf`, or `site/assets/sample-report.png` in this PR, and do not change the pins in `tests/test_sample_counts_agree` (those stay at 48 / 6 / 62 / 56 until DOM re-renders the public sample from the saved run with this code and opens a follow-up). If a golden (`report_default.html` or similar) must change because the headline or the new list appeared, say so and why.

## Keep

Existing tests (update only pins this wording or the new list force, and list them in the PR). No paid engine call, no network in tests. Do not edit `from_nppes` so that tests hit the live NPPES API. Ruff clean. Agency `render` keywords and white-label behaviour unchanged. Leave branch `rev197` alone. Do not deploy. Do not touch Render, `.github/`, the VM, or anything outside `ai-visibility-check/` except this CR if your branch already contains it.

## Out of scope

C2 (blank answers), C3 (per-question rows), C4 (why they win / fix plan), C6 (presentation: display names, summary, Mode column, score definition, not-medical line), C7–C10, a public-sample file swap, a new NPPES fetch in CI, and any dollar or cap change.

## Pass/fail

CI `avc-tests` green (ruff, `ai-visibility-check/tests`, `ai-visibility-check/engine/tests` with `PYTHONPATH=ai-visibility-check/engine`). The PR description lists: X and Y before and after on the Raleigh fixture; whether practitioner matching changed X; files and test names for each acceptance bullet; goldens changed and why; local pytest counts plus ruff. Open a PR to main.

## DOM answer (2026-12-04)

Built by Dvir's `@claude` run (issue #204) in `8613ee94`, and Dvir merged PR #207 (`c1ca35a9`). CI `avc-tests` on `c1ca35a9`: green.

DOM checked it against this CR:
- **Headline:** "practices AI named that we confirmed exist: X of Y", target excluded. On the fixture it was 6 / 65 mentions (target included), and is now **4 of 49**, with 45 names under "Could not confirm; check these yourself". 4 + 45 = 49. The saved real run gives 4 of 48.
- **Mention fractions** ("6 / 62", "not found") are gone from the KPI row. `test_headline_is_matched_over_checked` became `test_headline_is_x_of_y_unique_others`.
- **Anonymize and leak guard** also cover the unconfirmed list (`engine/tests/test_register_c5.py`).
- **Practitioner matching:** NPI-1 records load with a mocked opener, and "Dr. Jane Smith" / "Jane Smith, DDS" matches are tested. On the name-only fixture X is still 4, pinned by `test_fixture_x_is_unchanged_without_practitioners`.
- **Goldens:** only `report_default.html` changed. Site sample files and `test_sample_counts_agree` are unchanged, as you asked. The v3 sample swap is issue #209.

**Gap (flagged, and DOM's choice):** item 4 asked that the production NPI roster include individual records. It does not yet. `from_nppes(individuals=False)` is the default, and `cmd_sample`, `cmd_order` and `_roster` still pass `[e.name for e in entries]`. That drops alias, address and practitioner data, so paid reports get the new headline and list but match on names only. **Resolution:** this becomes round 2 of C5 (one round is left). Scope: those callers (plus `site/server.py` and `jobs.py` if they build rosters) pass full `RosterEntry` objects and call `from_nppes(..., individuals=True)`. It needs tests with a mocked opener and no network. Keep the diff away from PR #206 (`delivery.py`) and PR #208. Write it as `CR-avc-c5-register-r2` and Dvir opens the `@claude` issue. DOM checks it after the merge.
