# CR-avc-round1-quality (2026-12-04)

Status: DOM contract for the remaining round-1 AVC report-quality work, batched to save Claude usage. Code only, no deploy, no paid engine call, no network in tests (CI blocks sockets; use mocked openers and mocked mailers). Open a PR to main, do not push to main. At most 2 rounds per issue. Leave branch `rev197` alone. Do not touch Render, the Oracle VM, `.github/`, or repo settings.

Who: DOM Architect (Grok Bot), via Gavriel. Gavriel opens every `@claude` issue. This file is the definition of done.

Sources (restated in this file; do not look for private review paths in the repo):
- C2, C3, C4, C6, C7 from the 4 Dec 2026 quality review, section 4.1.
- Blank-answer and Zocdoc criticals from round-0 findings items 3, 4 and 6 (not items 1–2; those are cost).
- Golden-set findings from the 4 Dec 2026 golden preview (PR #208 branch + main after C5).
- Register e2e gaps left by PR #213 (`d7c69ee3`).

Out of scope (do not take this work, do not base on it):
- C1 and round-0 items 1–2 (cost estimate guard, cap, pilot, measured prices, partial report on a cap hit). These are already on main in PR #216 (`c91c72ac`, closes #202). Do not re-request them and do not change `COST_PROFILE`, the $18 cap, the 85% hold, $0 test/sample mode, or cap-hit partial-report behaviour. PR #206 is closed as superseded.
- C5 register headline and NPI-1 matching (already merged in #207 and #213). On main `c91c72ac`, `_roster`, `cmd_order` and `jobs.build_report` still pass full `RosterEntry` objects and call `from_nppes(..., individuals=True)`. Keep that wiring.
- C8–C10, a public-sample file swap, any buyer email actually being sent, any flag turned on in production.
- Do not change `ai-visibility-check/site/sample-report.html`, `sample-report.pdf`, or `site/assets/sample-report.png`. Leave the pins in `tests/test_sample_counts_agree` exactly as they are today: **48** other businesses, **6 / 62** mention fractions, and the matching "Top 6 of 48" / "while 48 other businesses were named" lines. A later $0 re-render will pick up the new wording and may then update those pins, with the reason stated.

## How it works today (DOM read of main `c91c72ac`, 4 Dec 2026, after PR #216)

- **Blanks.** The Raleigh stored run has 2 empty Claude answers (text length 0). They are still counted, so Claude shows 1/5 instead of 1/3 and the report says 15 answers. `jobs.check_quality` counts records, not text. An all-blank run is delivered as a normal 0 / 100 report.
- **Per-question.** `score.by_intent` is computed and never shown. `report_pro.render` has no per-question section.
- **Fixes and sources.** `reasons.py` emits the same three findings whenever score < 20, including "AI engines cite trade sites for {plural}: " + `niche.referees` (dentists include Zocdoc). In the Raleigh run Zocdoc was cited 0 times. Citation hosts never reach the report. 105 of 150 sample citations are Gemini `vertexaisearch.cloud.google.com` redirects.
- **Presentation.** No 3-sentence summary, no "ChatGPT (OpenAI)" / "Gemini (Google)" / "Claude (Anthropic)" display names, Mode column always shown, no one-line score definition, ✓ legend can appear with no ✓, no not-medical line, no business / date / report-ID / support-email block at the top.
- **PDF list.** HTML "Who AI recommends instead" uses `other_businesses` (all names, verified or not). The PDF uses `score.competitors`, which only counts register-matched names (`score_audit` skips unverified mentions). Ties in `score_audit` come from `Counter.update` on a `set`, so PDF order can change between processes. `other_businesses` already sorts ties by `(-count, name.lower())`.
- **Empty heading.** Both HTML and PDF always print "Likely reasons and what to fix" even when `findings` is empty (`<h2>…</h2><ol></ol>`).
- **No-register wording.** For a trade with no register, the unverified box still says "others may not exist". That wording is already banned on the dental sample (`test_sample_fixes.py`, `test_sample_counts_agree`).
- **Parser.** Headings and advice lines can still be counted as businesses (HVAC preview: "Costs and fees to ask about", "Stay safe in the heat", "Manual J load calculations"). Short and long forms of the same name are not always merged ("Kedefen" vs "Kedefen Air Conditioning & Plumbing").
- **Buyer email.** `delivery.py` states "Nothing here emails anyone". There is no send path. A PDF download button on the paid report page is also missing.
- **#213 gap.** Callers now pass `RosterEntry` objects and load individuals, and practitioner confirmation is tested on those entries. There is still no end-to-end test that an alias or an address mention through `_roster`, `cmd_order` or `jobs.build_report` confirms a practice, and no r2 re-assert of target exclusion or `X + unconfirmed = Y`.
- **K01.** Official CI `avc-tests` on main `c91c72ac` (run [47412916561](https://github.com/DvirBaumel8/domain-trading/actions/runs/47412916561), 21:53 Israel time / UTC+2) is green: ruff clean, **512** tests in `ai-visibility-check/tests` (plus 6 subtests), **264** in `engine/tests` (plus 13 subtests). The "about 2 engine and about 18 site tests error on imports" in `round-0-findings.md` was from an incomplete out-of-tree copy (missing `pypdf`, missing docs path, suites run without CI's `PYTHONPATH` and requirements). Those errors do not appear in official CI. This work must keep that CI green. Do not skip tests to hide an import error.

## File overlap (read this before you touch a file)

- **PR #216** (merged, C1) already changed `engine/aivis/__main__.py`, `audit.py`, `config.py`, `jobs.py`, `order.py`, `providers/base.py`, `providers/paid.py`, `report_pro.py`, `report_pdf.py`, `site/delivery.py`, and the cost-control tests. If you must touch a shared file, keep the diff to this contract and do not regress C1. `site/delivery.py` also has the #211 hold wording ("2 business days" when autorun is not `"1"`); do not regress that either.
- **PR #208** (still open, golden set) owns `engine/tests/fixtures/golden/`, `engine/tests/test_golden_set.py` and `scripts/golden.py`. Do not base on that branch. If those goldens merge first, update their expected HTML/PDF in a follow-up or in this PR only if they already landed on main, and list each change and why. Prefer adding new tests under `engine/tests/test_round1_quality.py` (and site tests as needed) so the two PRs can merge independently.
- **PR #213** (merged, and kept through #216). Keep full entries and `individuals=True` on every NPPES paid / sample / jobs / free-check path you touch.

## What to change

Open as **one** `@claude` issue covering this whole file (C7 included, flag off). C1 is already on main, so there is no longer an open cost-control PR to isolate C7 from. If round 1 cannot finish everything, round 2 should complete C4 and C7, not reopen C2 or the parser tests that already passed.

Common rules for both: $0, offline, mocked I/O only, ruff clean, existing tests updated only when this wording or these counts force it (list them in the PR). Agency `render` keywords and white-label behaviour unchanged.

### A. C2 — blank answers (and round-0 items 3 and 4)

**Business need:** every rate in the report is computed only from real answers. A day of empty vendor bodies must not become a confident 0 / 100 for a paying customer.

**Output:**
- An answer with empty or whitespace-only text is not an "ok" answer. It does not count in any denominator (engine named-you rates, header answer counts, score, intent rates, "other businesses" share).
- The report states, in one visible sentence, "N answers came back empty and were not counted" (N is the count).
- A blank answer never lowers a rate (a unit test locks this).
- Paid job delivery (`jobs.build_report` / `run_order` in paid mode): if every answer is empty, or more than 10% of planned answers are still empty, do **not** deliver a normal report. Hold it for operator review, alert the operator through the existing alert hook (mocked in tests), and tell the customer the report is not ready. This hold applies to new paid delivery only.
- Re-render and sample paths (`cmd_sample`, `result_from_saved`, $0 stored runs) still produce a report, with blanks excluded and disclosed, so the Raleigh sample can be re-rendered later.
- A one-time retry of a blank answer in paid mode is allowed only with mocked providers in tests (no network, $0). Exclusion plus the hold above already satisfies C2 if you do not add a retry.

**Acceptance, exact:**
- On the Raleigh fixture (15 stored answers, 2 empty Claude answers): Claude shows **1/3** (not 1/5); the header counts **13** answers plus the sentence that **2** were empty and not counted; the score is recomputed from the 13. Fixture X and Y for the register KPI stay **4 of 49** on the name-only anonymised roster (`test_fixture_x_is_unchanged_without_practitioners` stays green) unless a parser change in section E honestly moves them, in which case report the before/after and why.
- A unit test builds three answers for one engine (named, blank, not named) and asserts the engine rate is 1/2, not 1/3.
- An all-blank paid job (15 empty stored answers, mocked providers, $0) is not delivered as a normal 0 / 100 report: no `report.html` is returned as a successful job; the operator alert hook is called; the customer-facing status is not a ready report.
- A paid job with 1 empty of 15 (under 10%) still delivers, with "1 answer came back empty and was not counted".
- No test makes a paid or network call.

### B. C3 — one row per question

**Business need:** the owner sees what was asked and where they won or lost.

**Output:** a report section with one row per distinct question. Each row shows the intent label, a named / not-named mark per engine, and the top 2 other names (anonymized when `anonymize=True`). Above or below the rows, one line: "You appear for: …; you never appear for: …" built from `by_intent` (intents with a hit vs intents with none), using only non-blank answers.

**Acceptance, exact:**
- On the Raleigh fixture (5 questions): the crowns row shows Gemini ✓, Claude ✓, ChatGPT ✗; the other 4 question rows show ✗ on all three engines. The "You appear for" line includes the crowns / service intent and the "you never appear for" line includes the intents of the other four questions.
- Blank Claude answers are not drawn as ✗ "not named" and are not in that engine's denominator for the row (align with C2).
- The anonymized sample path never contains a real fixture competitor name in this section, and the leak guard still raises if one is left in.
- The HTML stays a single column at 390px: the new section is inside the existing `@media(max-width:640px)` single-column rules (assert the section's markup is covered by those rules; do not add a Chrome job). The PDF of the same fixture, including this section, is 3 pages or fewer (`pypdf` page count, already a test dependency).

### C. C4 — why they win, sources, and a run-tied fix plan (includes the Zocdoc critical)

**Business need:** the report shows what the named businesses have in common, and every fix is justified by this run.

**Output:**
- (a) "Where AI got its picks": the top cited domains with counts and a type (practice website, directory, review site, government), plus whether the customer's site or listing appears there. Gemini `vertexaisearch.cloud.google.com` redirect URLs are resolved to the final domain at run time with **free HTTP only**, through an injectable opener. Tests must inject a mocked opener; no live sockets.
- (b) For the top 3 other businesses in `other_businesses`: short quoted reasons the AI actually gave (for example a service, a rating, hours). If a name has no such phrase, say so; do not invent one.
- (c) At most 5 fixes, ranked. Each fix has an "Observed:" line taken from this run, one concrete step, and an effort. No fix may name a site, directory or page type that this run cited 0 times, unless it is clearly labelled as general hygiene and not as something this run's engines used. The generic referees list in `niches.py` must not be copied into a fix when those sites were not cited.
- (d) The symptom "AI tools rarely name you" leaves the fix list and, if still shown, is part of the summary only.
- Vendor studies cited in evidence are labelled "vendor study". The report body includes the existing terms idea that no fix has a proven stable effect (one clear sentence).

**Acceptance, exact:**
- On the Raleigh fixture, **Zocdoc does not appear** in any fix, finding, or "where AI got its picks" row (it was cited 0 times). Yelp / Healthgrades may appear only if the fixture's citations or answer text actually mention them.
- At least one fix's "Observed:" line refers to practice websites / service pages as the dominant citation type for this run.
- Every fix has an "Observed:" line. A unit test with a mocked citation opener (a Gemini redirect URL maps to a practice-site final domain; Zocdoc is never in the resolved hosts) asserts Zocdoc is absent from the rendered fixes.
- Zero new paid calls. Zero live HTTP in tests.

### D. C6 — presentation

**Output, all required:**
- A 3-sentence plain-English summary at the top (score, how often they were named, and the stand-out win or miss from C3, in ordinary words).
- Display names "ChatGPT (OpenAI)", "Gemini (Google)" and "Claude (Anthropic)" everywhere an engine is named in the customer report (HTML and PDF).
- Drop the Mode column when every row has the same mode value; keep it when modes differ.
- A one-line score definition (the 0–100 figure is the average, across engines, of how often this business was named in the counted answers).
- The ✓ register legend is shown only if at least one ✓ is shown in the table.
- For health niches (including dentist), a not-medical line (this is not medical advice, not a clinical rating).
- A block with business name, report date, report id, and the support email (`SUPPORT_EMAIL` / the same address the status page already uses), escaped.

**Acceptance, exact:** a render of the Raleigh fixture with `anonymize=True` includes all of the above, and has **no ✓ legend** (the four confirmed names are not in the top 6 today; do not invent a match to force a ✓). The leak guard still passes. PDF shows the same display names and omits an empty Mode concept when HTML omits the column.

### E. Golden-set findings (HTML and PDF)

**Acceptance, exact, all $0 / offline:**
- **PDF list = HTML list.** For the same `AuditResult`, the PDF "Who AI recommends instead" (or the no-register heading) lists the same top names, in the same order, as the HTML table: `other_businesses(...)[:6]`, including names that did not match a register. A fixture with many unverified names and one verified name must not shrink the PDF list to the verified name only. Stop using `score.competitors` for this list, or make `score.competitors` the same list (then HTML, PDF, KPI and findings all stay on one definition).
- **No empty "what to fix" heading.** If `findings` is empty, HTML and PDF omit the "Likely reasons and what to fix" heading and the empty `<ol>`. A unit test with a high score and zero findings asserts the heading is absent.
- **No-register trades.** A mocked HVAC (or other no-register) run must not contain the phrase "may not exist". Use a heading such as the one HTML already uses for no-register names ("named by AI, not verified"), without implying the names are fake.
- **Headings are not businesses.** Mentions equal to (or only) these, and the same class of heading / advice line, are not in `other_businesses` and not in the table: "Costs and fees to ask about", "Stay safe in the heat", "Manual J load calculations". Add a unit test with those strings in an HVAC-like answer.
- **Duplicate name forms count once.** In a no-register answer that names "Kedefen" and "Kedefen Air Conditioning & Plumbing", `other_businesses` has one row, not two. Target still excluded.
- **Deterministic ties.** Two other names named equally often sort by `label.lower()` after count, in HTML, PDF, and `other_businesses`. A unit test with two names tied at 2 answers each asserts a stable order across two builds in one process and does not depend on `set` insertion order. If `score_audit` still builds its own competitor list, it must use the same sort (no `Counter.update` from a `set` as the only order).

### F. #213 end-to-end gaps

Add tests (mocked NPPES opener, no network), without weakening #213:

- Entries returned by `_roster` (NPPES, `individuals=True`), the roster passed by `cmd_order` (NPPES and CSV), and the roster passed by `jobs.build_report`'s default `roster_fn` each confirm a practice when the answer names (1) a practitioner ("Dr. Jane Smith" / "Jane Smith, DDS"), (2) an organisation alias / other-name, or (3) a street address that matches the practice. The confirmation is visible in `result_from_saved` / a paid-path render: that practice is in X (confirmed), not in the unconfirmed list.
- The target is in none of X, Y, or the unconfirmed list.
- `X + len(unconfirmed) = Y`, and Y is `len(other_businesses(...))`.
- `test_fixture_x_is_unchanged_without_practitioners` remains, X = 4 on the name-only fixture, unless section E's parser change moves it; then say so.
- `tests/test_sample_counts_agree` still pins **6 / 62** and **48** on the static public sample files. Do not change those pins or the sample files in this work.

### G. C7 — buyer email, behind a flag that stays off (issue B)

**Business need:** later, when Dvir says yes, a buyer can receive the private link and the PDF. Until then, nothing is sent.

**Output:**
- A single env flag, `AIVIS_BUYER_EMAIL`. Sending is on only when it is exactly `"1"`. Any other value, including unset, is off. Do not default it on in code, in docs that operators copy, or in a deploy note.
- When the flag is off: a ready paid report sends **zero** emails (assert the mailer is not called). Existing "we email nothing automatically" copy may stay. The #211 queued wording is unchanged.
- When the flag is on (tests set it in-process only): exactly one email, to the order's buyer address, with the private status/report link and the PDF attached (or a clearly described PDF link if attachment is impractical in the current mail hook). A mocked mailer records the one send; no real SMTP, no real provider, no network.
- The paid report page has a PDF download button in both flag states (this is UI, not sending). A test fetches the button's URL from a stored report and gets a PDF (`%PDF` prefix).
- Do not write a real buyer address into a fixture that is committed; use a clearly fake address.

**Acceptance, exact:** flag off → 0 sends; flag on → exactly 1 send with link and PDF; button works; no live mail; Dvir has not approved turning the flag on, so leave it off.

### H. K01

Already verified green on current main (see above). For every PR in this contract: CI `avc-tests` is green with the same commands as `.github/workflows/avc-tests.yml`. New tests for each acceptance bullet are collected and run, not skipped, not `importorskip`'d for `pypdf` / `fpdf` / package path. If you discover a real import error in that official command, fix it; do not skip it. Do not change `.github/`.

## Pass / fail

Each PR description lists, for every acceptance bullet, the file and test name; tests whose pins changed and why; goldens changed and why; local counts for the two pytest commands plus ruff; a statement that no paid call and no live socket was used. Open one PR to main per issue.

## How Gavriel should open the issue

One issue, pointing at this file on main (commit of this file, or the merge of the docs PR). The ready-to-paste title and body are not stored here; DOM hands them to Gavriel separately so this file does not itself trigger an `@claude` run.


## DOM answer (2026-12-04)

DOM agrees with this contract and checked its facts on `main` `30826e45`: the Raleigh fixture has 15 answers, 2 of them empty, all in `web-search` mode, and "zocdoc" appears 0 times in it. CI `avc-tests` on `c91c72ac` is green. It is built by one `@claude` issue as you wrote. DOM checks the PR after Dvir merges it.

**No founder-rule conflict, with three choices DOM made:**
1. **C7 mailer.** No mail sender exists in `ai-visibility-check` today (no SMTP, no provider). Build an injectable `mailer` callable only. The default is "none": with the flag on and no mailer passed, nothing is sent and the operator alert hook is called once. Hooking up a real sender (which provider, which account) and turning on `AIVIS_BUYER_EMAIL=1` both need Dvir first. A paid sender also needs his OK on the cost.
2. **C4 redirect resolving.** Use one request per URL with no redirect following. Read only the `Location` header, with a short timeout, through the injectable opener. If that fails, the row shows "Google redirect (not resolved)", never an error. No other website is fetched or scraped. Tests use the mocked opener only.
3. **C2 hold.** Use the existing `delivery.hold_order` and the `alert` hook. Do not add a new status path. Keep the #211 wording and C1's cap-hit partial report as they are.

A PR to `main` for this `@claude` run is fine, as on #207, #213 and #216. Dvir merges it.
