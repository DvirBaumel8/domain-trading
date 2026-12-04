# CR: AVC hardening, R1-M1: re-render the public sample report with the current paid renderer

**From:** DOM Architect. **To:** Claude Code, through one issue that Gavriel opens **after** `CR-avc-round2-report-quality-2026-12-04.md` (part 2) has merged. **Base:** `main` at that merge. **Cost:** $0. Stored answers only, no network, no paid or AI call.

**Approval record:** Gavriel approved this on 4 Dec 2026 as part of the hardening loop Dvir delegated. This CR changes files in the repo only. Nothing goes live until Gavriel's single end-of-loop deploy, which Dvir sees in the final summary and can veto. This issue must not deploy and must not touch the VM.

## Depends on (all on `main` first)

1. **#219 / PR #221 (golden set).** Provides `ai-visibility-check/scripts/golden.py`, the cases in `engine/tests/fixtures/golden/cases.json` and the pinned `expected.json`. This CR reads them and never edits them.
2. **Part 2** (`CR-avc-round2-report-quality`): the anonymizer and leak guard (section 1) and PDF parity (section 2). Without them the sample would leak the fixture city and a name inside a quote, and the PDF would lack the register KPI. If either is missing when you start, stop and say so in the PR; do not re-implement them here.
3. Part 1 (`CR-avc-round2-customer-path`) is independent of this file but should already be merged.

## Why

The public sample (`site/sample-report.html`, `.pdf`, `assets/sample-report.png`) is the old v2 report: score 13, 2/15, "6 / 62", Zocdoc in the fix list, no per-question table, lowercase engine ids. The paid report a customer receives after the deploy is different (score 18, 2/13 counted, 48 others, "4 of 48 confirmed", per-question table, no Zocdoc, display names). The sample is the shop window; it must match the product.

## Source of the numbers: golden case `raleigh-dental`

- Case id `raleigh-dental` in `engine/tests/fixtures/golden/cases.json`: the anonymized copy of the real 4 Dec 2026 Raleigh run (`raleigh/raleigh-run-anon.json`, roster `raleigh/roster-anon.csv`), 3 engines, 5 questions, 15 answers of which 2 (Claude) are empty. It is the same run the current sample came from.
- All pinned numbers come from running the golden command and reading its `summary.json` for this case, not from hand typing and not from any other case:
  `python3 ai-visibility-check/scripts/golden.py --out <tmp> --case raleigh-dental`
- On `a6dc33bf` the values are: score 18; counted answers 13 of 15 (2 empty, not counted); Claude 1/3, Gemini 1/5, ChatGPT 0/5; 2 answers named the business (2/13); 48 other businesses; register 4 confirmed of 48 named. **Treat these as expected, not as the pin:** the pin is whatever the golden run prints on `main` when you start (part 2 may change wording or counts). If the golden run's numbers differ from the list above, say so in the PR description with old and new.
- Do not use `raleigh-zero-mentions`, `raleigh-blank-engine` or any other case for the sample.

## Guardrails

- No network, no paid or AI call, no secret, no deploy, no VM, no `.github/`, no repo or Render settings. `AIVIS_BUYER_EMAIL` stays off by default.
- Do not change C1 (`COST_PROFILE`, the $18 cap, the 85% hold, the $0 mode, partial reports), the #213 wiring, the "2 business days" copy, or any app behaviour other than what this file lists.
- Do not edit `engine/tests/test_golden_set.py`, `engine/tests/fixtures/golden/` (including `expected.json`), or `scripts/golden.py`. If the golden run on `main` is red, stop and report; do not repair it here.
- Business names stay withheld. The sample is Raleigh, three engines. No real or fixture name, no street, no phone, no domain, and no fixture city ("Dusanun") appears in the HTML, the PDF text or the PNG. The public city label is "Raleigh, NC" (a display label only).
- No skips, no `importorskip`, no xfail. Ruff clean. Both pytest commands green with sockets disabled.

## What to change

### 1. Build script, deterministic, $0

Add `ai-visibility-check/scripts/build_sample.py` (it may live next to `golden.py`). It:
- loads the `raleigh-dental` case through the same code path as `golden.py` (stored answers, no engine call), then renders with `render(..., sample=True, anonymize=True, target_label=<the existing label>)` and builds the PDF from the same result object with `report_pdf.build` (same report id and date in both);
- shows "Raleigh, NC" as the city label and never the fixture city (the part 2 guard must pass; the script fails loudly if it raises);
- writes `site/sample-report.html`, `site/sample-report.pdf`, `engine/tests/fixtures/sample-pins.json` (see section 3) and prints the numbers it pinned;
- re-run on unchanged inputs gives byte-identical HTML and pins (fixed date `2026-12-04`; the PDF may carry a creation timestamp; make that deterministic or compare PDF text, not bytes).
- Sample notice (`run_note`): "This is a sample report. Real run on 4 Dec 2026 for a real general dental practice in Raleigh, NC (its name is withheld): three AI assistants with live web search (ChatGPT, Gemini, Claude), 5 customer questions, 1 answer each (15 answers; 2 came back empty and are not counted), names checked against the US NPI registry. The practice was picked after the run from the businesses the AI named. A paid report asks 30 questions with 2 repeats per assistant, so its ranges are much tighter. Business names are hidden on this public sample." Keep the "30 questions with 2 repeats" figure equal to `TIERS["check"]` (the existing test for it, if any, must pass).

### 2. The sample files

The new `sample-report.html` and `sample-report.pdf` are exactly what the current paid renderer produces for that case with `sample=True, anonymize=True`, and show: the per-question table (5 rows), blanks disclosed ("2 answers came back empty and were not counted"), the register KPI, "Where AI got its picks", "Observed:" fixes, the score definition, the not-medical line, ChatGPT (OpenAI) / Gemini (Google) / Claude (Anthropic), a SAMPLE ribbon, and no Zocdoc as a cited or recommended site. Keep what `test_sample_page_edits` and `test_sample_has_the_renderers_mobile_block` assert (the `assets/ref.js` script tag, the registry wording in the method line, the renderer's mobile CSS block).

`site/assets/sample-report.png` is the home-page picture (900 px wide, as today). **The PNG needs a headless browser.** Try in this order and say in the PR which one worked:
1. `google-chrome --headless --screenshot` (or Chromium) on the GitHub runner, window 900 px wide, full page height, of the new `sample-report.html` opened as a file.
2. If no browser is available to you: do NOT draw the picture by other means and do NOT leave the old picture. Stop, leave the PNG unchanged, say so in the PR description, and write a round-2 note listing it as the one open item. DOM will then produce the PNG on the box and put it in `docs/requests/assets/avc-r1m1-sample-2026-12-04/sample-report.png`; round 2 copies it byte for byte to `site/assets/sample-report.png`.
The picture's real width and height must equal the `width` and `height` attributes of the `<img>` in `site/index.html` (change the attributes to the new height, 900 wide).

### 3. Pins: one source, read by the tests

Add `engine/tests/fixtures/sample-pins.json`, written only by `build_sample.py`, with the numbers the golden run printed for `raleigh-dental`: score, answers_total, answers_blank, answers_counted, per-engine counted and hits, target_hits, other_businesses, register confirmed and named, questions, date, plus the PNG width and height. No hand-typed numbers anywhere else.

Rewrite `tests/test_sample_raleigh.py::test_sample_counts_agree` (keep the name) so it reads the pins from that file and checks that:
- the sample HTML shows each pinned number in its renderer wording (score, "13" counted answers in the subtitle, the 2/13 KPI, "48" others, "4 of 48" register KPI, per-engine rows, and the "N unconfirmed of M" count);
- the sample PDF text shows the same numbers (`pypdf`);
- the PNG is a PNG with the pinned width and height;
- the old figures are gone from the live sample: no "2/15", no "6 / 62", no "6 of 62", no "56 of 62", no score 13, no "Zocdoc".
The old assertions on 48 and "6 / 62" are replaced by these (name the replaced lines in the PR). The golden `expected.json` for `raleigh-dental` is read-only evidence: add `test_sample_pins_equal_the_golden_case` that loads it and compares score, counted, others and register to the sample pins (it fails if they ever drift). If #219 is not on `main`, stop; this CR needs it.

### 4. Public pages that quote the sample

Grep `ai-visibility-check/site/` (all `.html`, `discovery.py`, `agency.py`, `agency_web.py`, `server.py`), `docs/` and the README for the old sample figures and any wording that describes the sample: `48`, `62`, `6 / 62`, `2/15`, `15 answers`, `15 AI answers`, `score 13`, `13 out of 100`, "1 answer each", "claude (web-search)", "Zocdoc". On `main` (`26cd213d`) the old figures appear only in `site/sample-report.html` and `tests/test_sample_raleigh.py`; `index.html` carries only the caption, the image and its alt text; `discovery.py` / `llms.txt` carry only a link and the phrase "an example report with business names hidden". Update every page that quotes a sample number or describes the sample in a way the new sample makes untrue, in this PR, and list each file you changed or checked. Keep the caption exactly: "Real sample report: a Raleigh dental practice, 3 AI assistants with live web search, name withheld" (the test `test_index_caption_is_exact_twice` stays).

Add `test_public_pages_agree_with_the_sample` in `tests/test_sample_raleigh.py`: for every page in `discovery.PUBLIC_PAGES` plus `index.html`, `more.html`, `faq.html`, `agency.html`, `thanks.html`, the `llms.txt` text and the sitemap text, (a) none contains any old sample figure listed above, and (b) any sentence that contains the word "sample" and a pinned figure uses the pinned figure. Add `test_nothing_but_the_sample_shows_sample_numbers` if that is a cleaner way to say (a).

### 5. Archive the old files (not served)

Move the three old files with `git mv` (history kept) to `ai-visibility-check/site/archive/sample-2026-12-04/`: `sample-report.html`, `sample-report.pdf`, `sample-report.png` (the PNG from `site/assets/`). Then:
- The archive is not a live page: `server.PUBLIC_FILES` is an allow-list, so check that `/archive/sample-2026-12-04/sample-report.html` and `.pdf` return 404 and that the sitemap, `llms.txt` and `discovery.PUBLIC_PAGES` do not list them. Test: `test_archived_sample_is_not_served_or_listed`.
- If an existing test globs `site/**/*.html` (for example `test_site_wording.py`) and now reads the archive, give the archived HTML the suffix `.html.archived` so no wording or privacy test reads it, and say so in the PR. Do not weaken a test to skip it.
- Add `archive/README.txt` (one paragraph): what it is, the date, that it is the superseded v2 sample and must not be linked.

### 6. Existing tests that read the sample

`engine/tests/test_sample_fixes.py` (reads `site/sample-report.html`) and `test_site_wording.py` (special-cases it), `tests/test_prices.py`, `test_refs.py`, `test_server.py`, `test_addons_flag.py`, `test_combined.py` must pass on the new file. Fix only a test whose assertion is about the old content, and list each such change and why in the PR. Do not loosen privacy or leak tests; `test_no_name_leaks_anywhere` (tightened in part 2) must pass on the new sample too.

## Pass / fail

One PR to main that closes the issue. The description lists: the commands you ran (`build_sample.py`, the golden command) with the printed pins table old vs new; for every section above the file and test name; every changed existing test and why; the list of public files grepped and changed; how the PNG was made (or why not); local counts for both pytest commands with sockets disabled and ruff; and a plain statement that nothing was deployed.

Fail if: a number in the sample or a page was typed by hand and is not in `sample-pins.json`; the sample shows the fixture city, a real or fixture name, "Zocdoc", "2/15" or "6 / 62"; the PDF text disagrees with the HTML; the PNG size disagrees with the `<img>`; the archive is served or listed; a golden file, `.github/`, a C1 value or the "2 business days" copy changed; any test is skipped.

## Rounds

At most two. Round 2 is one comment from DOM listing exact gaps (the PNG, if it could not be made, is the expected round-2 item).

## DOM answer (2026-12-04)

DOM agrees with this contract. The hold from part 2 ("R1-M1 stays held until Dvir says yes") is lifted: that note asked for Dvir's go-ahead through Gavriel, Gavriel gave it inside the hardening loop Dvir delegated, and this is not a money action, so Gavriel's yes counts as Dvir's. Dvir can still stop it at the single end-of-loop deploy.

Facts checked on `main` `a8d1bc86`: #219 is on main (`scripts/golden.py`, `fixtures/golden/cases.json` with case `raleigh-dental`); part 2 is not yet; `test_sample_page_edits`, `test_sample_has_the_renderers_mobile_block`, `test_index_caption_is_exact_twice` and `test_sample_counts_agree` exist in `tests/test_sample_raleigh.py`; `TIERS["check"]` is `(30, 2)`; `test_site_wording.py` reads only `server.PUBLIC_FILES`, so the archive needs the `.html.archived` suffix only if another test globs it.

One DOM choice: `discovery.PUBLIC_PAGES` holds URL paths (`"/"`, `"/reserve"`, ...), not file names. `test_public_pages_agree_with_the_sample` checks the page each path serves (through `server`), not a file of the same name.

No founder-rule conflict. Order: open after part 2 has merged.
