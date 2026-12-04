# CR: AVC hardening round 2, part 2: report and intake quality

**From:** DOM Architect. **To:** Claude Code, through one issue that Gavriel opens after part 1 (`CR-avc-round2-customer-path-2026-12-04.md`) has merged. **Base:** `main` at that merge. **Cost:** $0. Mocked I/O only.

Input: round-1 re-score of `a6dc33bf`, items R1-M2 to R1-M13 (contracts in the scorer's `round-1-contracts.md`). Each section below says what is wrong on `main`, what to change, and the named tests.

## Order of work and #219

Open this issue after part 1 merges. Issue #219 (golden set, files `engine/tests/test_golden_set.py`, `engine/tests/fixtures/golden/`, `scripts/golden.py`) may land before or after this one.
- Do not edit those files, ever, in this issue.
- If #219 is on `main` when you start: its tests must pass unchanged. Keep the strings it pins stable: the per-engine HTML row `<td>Claude (Anthropic)</td><td>1/3 (33%)</td>` (no Mode column when all modes are equal) and the PDF line `Claude (Anthropic): named you 1/3 (33%)`. Run `python3 ai-visibility-check/scripts/golden.py --out <tmp tmpdir>` and compare to `expected.json`; if one of your changes would move a golden number or string, do NOT edit the pin. Change your approach so it does not move; if that is impossible, stop and write the exact old and new values in the PR description, and leave the test red for DOM to decide.
- If #219 is not on `main`: do not create any file under `fixtures/golden/`.

## Guardrails (all of them stay as they are)

No network, no paid or AI call, no secret, no deploy. C1 (#216) values untouched: `COST_PROFILE`, the $18 cap, the 85% hold, the $0 mode, cap-hit partial reports. #213 wiring untouched (`RosterEntry`, `from_nppes(..., individuals=True)`). The public sample files (`site/sample-report.html`, `.pdf`, `assets/sample-report.png`) and the pins in `test_sample_counts_agree` (48 and 6/62) stay byte-for-byte as they are: **R1-M1 (re-render the sample) is NOT part of this issue** (see "Held"). The "2 business days" copy, `AIVIS_BUYER_EMAIL` default off, no `.github/` change. No skips, no `importorskip`, no xfail; ruff clean; both pytest commands green with sockets disabled. Never an automatic refund.

Any new test about the report (names, wording) is run on the stored Raleigh fixture (`engine/tests/fixtures/raleigh`) through the current renderer, not on the pinned sample.

## Section 1: anonymizer and leak guard (R1-M11, G03)

**Wrong today:** `render(..., sample=True, anonymize=True, target_label=LABEL)` on the Raleigh fixture prints the fixture city ("Dusanun" 16 times) and a real name inside a quote ("North/Bifoten Dusanun area)*"); `report_pro._guard` does not raise, because it only checks the names in `secret`, not the city and not names inside quotes.
**Change:** after anonymizing, HTML and PDF text contain no fixture city, no original business name, and no original name as a substring inside quotes, source lines or street text (documented generic words such as "gentle" are allowed). The guard raises `ValueError` if any known name or the source city survives anywhere, including inside a quote, before the report is returned. Aliases are stable across sections.
**Tests** (`engine/tests/test_round2_quality.py`, class `Anonymizer`): `test_raleigh_render_has_no_city_and_no_original_name` (includes "Dusanun" and "Bifoten", case-insensitive, in HTML and PDF text), `test_name_inside_a_quote_is_replaced_and_alias_is_stable`, `test_guard_raises_on_city_and_on_in_quote_name` (feed a page with each left in), and tighten `test_no_name_leaks_anywhere` to include the city and in-quote substrings (edit that existing test in place; note the change in the PR).

## Section 2: PDF completeness and type (R1-M3, C07, F03, F04)

**Wrong today:** the paid PDF is 2 pages in 9 to 10 pt Helvetica; it lacks the register KPI ("4 of 48"), the unconfirmed names list, the example answer; it has no page numbers; the report ID is only on page 1; a quote is cut mid-word ("billin").
**Change** (`engine/aivis/report_pdf.py`): the PDF contains every headline number the HTML shows (score, per-engine x/y, KPI 2/13, others 48, "4 of 48", the unconfirmed list or "and M more" with M recomputed if capped, the example answer if the HTML has one); body text 11 pt or larger (headings larger); Letter, selectable text; page number "Page n of N" and the report ID in the footer of every page; no mid-word cut of any quote (cut at a word boundary with an ellipsis); a cap-hit partial note, when the HTML has it, is in the PDF. The page limit in the existing C3 test (`test_pdf_of_the_fixture_is_three_pages_or_fewer`) moves to 4 pages; say so in the PR.
**Tests** (class `PdfParity`): `test_html_and_pdf_headline_numbers_match_on_raleigh` (extract numbers from both and compare), `test_body_font_size_is_at_least_11` (read it from the PDF fonts or the builder constant), `test_every_page_has_report_id_and_page_number`, `test_no_quote_is_cut_mid_word`, `test_partial_note_is_in_the_pdf`, `test_example_answer_and_unconfirmed_list_are_in_the_pdf`.

## Section 3: clean and traceable quotes (R1-M4, B04, I06)

**Wrong today:** "Why AI picked the top names" prints markdown leftovers (`Pefegan Puluvon Rd):`, `area)* –`) and truncated words.
**Change** (`engine/aivis/sources.py` `_clean_quote` and its callers): one documented light clean (remove `**`, `__`, backticks, list markers, bracket and parenthesis fragments that are not balanced inside the quote, surrounding punctuation, source labels). After the clean, each published quote is a contiguous substring of at least one stored answer that names that business (compare after the same clean applied to the answer). The clean never adds words and never changes a number ("750+" stays "750+"). A quote that cannot be made whole is dropped (the line then says no reason was given), never cut mid-sentence.
**Tests** (class `Quotes`): `test_every_published_quote_is_a_substring_of_a_stored_answer` (HTML and PDF, Raleigh), `test_markdown_bold_star_rating_is_cleaned`, `test_mid_sentence_cut_is_not_published`, `test_numbers_are_not_changed`, `test_no_orphan_bracket_fragments`.

## Section 4: plain names and no unexplained labels (R1-M13, I04, I02)

**Wrong today:** the paid HTML example line reads "openai named: Practice A."; question rows are prefixed "Quality:" or "Service:" (`report_parts.QUESTION_LABEL` and the row builder); the engines line says "(all web-search)"; the PDF method footer lists lowercase "claude, gemini, openai". (The HTML engine table already uses the display names; keep it.)
**Change:** every customer-facing mention of an engine uses ChatGPT (OpenAI), Gemini (Google) or Claude (Anthropic) via the existing `report_parts.engine_name`: HTML, PDF, status pages. Exact model ids in the method footer may stay as ids, but the vendor word before them is the display name. Drop the "Quality:" and "Service:" prefix from question rows. Omit "(all web-search)" when every row has the same mode (as the HTML table already drops its Mode column); keep a one-phrase explanation only when modes differ.
**Tests** (class `PlainNames`): `test_example_line_says_chatgpt_not_openai`, `test_no_bare_vendor_id_in_html_or_pdf_body_or_footer` (regex `\b(openai|gemini|claude)\b` as a standalone lowercase vendor id outside model-id strings such as `gpt-...`), `test_no_quality_or_service_prefix`, `test_no_all_web_search_phrase_when_modes_are_equal`, `test_mode_explained_when_modes_differ`. The pinned sample is not tested here.

## Section 5: score 100 (R1-M8, D05)

**Wrong today:** an all-named run has no empty fix heading (good) but also no positive close.
**Change:** when the score is 100 (every counted answer names the business), add a short block "What is working, and how to keep it" written from this run: which questions and which engines named the business. The gauge is not drawn red at 100 (use the existing positive colour logic; no red fill). A mid-score report keeps its real fixes and gets no such block.
**Tests** (class `ScoreHundred`): `test_all_named_report_has_keep_it_up_block_and_no_empty_fix_heading`, `test_all_named_gauge_is_not_red`, `test_mid_score_report_has_fixes_not_the_block`.

## Section 6: website line and review counts (R1-M9, A12, D14)

**Wrong today:** the FAQ promises website findings when a website is given, or a plain statement that it could not be read; and honest review requests when review counts are known. The report does neither.
**Decision (DOM):** this product does not fetch buyers' websites (a server fetching a buyer-supplied URL is an SSRF risk and a new outbound path). Build no fetcher. Add an optional injectable `site_probe(url) -> bool` parameter (default `None`, meaning not read) so a later change can supply one.
**Change:** if the order has a `website` and no probe result of "read", the report carries one plain line: "We did not read your website for this report, so it has no website findings." No on-page finding is ever invented. No website: no line. If `target_reviews` and `competitor_reviews` are both supplied and the target has clearly fewer, a review-request fix may appear, and only when this run's evidence supports it (review sites cited at least once in this run); with no counts, no review count is claimed anywhere.
**Tests** (class `WebsiteAndReviews`): `test_website_given_adds_the_not_read_line`, `test_no_website_no_line`, `test_probe_returning_false_adds_the_line`, `test_review_fix_only_with_counts_and_run_evidence`, `test_no_review_claim_without_counts`. No network.

## Section 7: registry outage still delivers (R1-M6, D13)

**Wrong today:** `jobs.build_report` turns any `roster_fn` exception into `JobFailed("roster lookup failed: ...", retryable=True)`, so the buyer's paid order fails because a free public registry was down.
**Change:** a `roster_fn` failure is not a `JobFailed`. The report is built from the answers (score, questions, sources, fixes all compute), with no register data: `has_register` is false for this report, no "confirmed exist" KPI and no confirmed or unconfirmed split are shown as if the lookup ran. One plain line: "The official register could not be checked today, so business names were not confirmed. Email {support email} and we will re-check them for you." (A promise only to act when asked.) Record `register_unavailable: true` in the order log so an operator sees it. The report still passes the existing quality checks, and the C1 cap logic is unchanged.
**Tests** (class `RegistryOutage`, mock `roster_fn` that raises): `test_outage_delivers_a_report_not_a_failure`, `test_outage_report_has_the_unavailable_line_and_no_confirmed_claim`, `test_order_log_records_register_unavailable`, `test_normal_lookup_is_unchanged`. No network.

## Section 8: business name length (R1-M7, D10)

`Order.validate` rejects: an empty name (message unchanged), a 1-character name, and a name over 120 characters, each with a one-line message the intake form can show (for example "business_name must be 2 to 120 characters"). The bad-city and bad-website messages stay. **Tests** (class `NameLength`): empty, 1 character, 120 accepted, 121 rejected, a valid 2-character name, a valid 40-character name, bad city, bad website. Check the intake path in `site/server.py` returns the message to the form (one test through the handler).

## Section 9: the re-measure promise (R1-M2, A09)

**Wrong today:** `site/discovery.py` line 68 (and so `/`, `/faq.html`, `/for/dentists`) says "Then we re-measure with the same questions." No re-measure product exists.
**Change (option a, required):** remove that sentence from every public page, keeping the surrounding text grammatical. Do not invent an add-on. Advice inside a report ("re-check monthly with the same prompts") is advice to the buyer, not a promise, and stays.
**Test** (class `NoRemeasurePromise`): `test_no_public_page_promises_a_re_measure` (scan the generated discovery pages and every `site/*.html` for `we re-measure` and `re-measure with the same questions`; fails if it returns).

## Section 10: round-robin after the pilot (R1-M5, E04)

**Wrong today:** after the pilot, `audit.run_audit` loops `for prov in providers`, then prompts, then repeats, so a cap hit mid-run can leave the later engines with only their pilot answer. `tests/test_cost_control.py` pins the first stopped engine as `"openai"`.
**Change:** order the remaining calls round-robin by question (for each repeat, for each prompt, for each engine), not engine by engine. **This touches the order of calls only.** Do not change `COST_PROFILE`, the $18 cap, the 85% hold, `PILOT_MAX_RATIO`, the pilot itself, the $0 mode or partial-report behaviour. The single existing assertion that the first stopped engine is "openai" is updated to the new order (name the test in the PR and say why); no other C1 test changes.
**Tests** (class `RoundRobin`, fake providers with measured or scaled costs): `test_cap_hit_partial_has_answers_from_all_three_engines`, `test_budget_for_two_extra_answers_gives_no_engine_both_while_another_gets_none`, `test_order_of_calls_interleaves_engines`, `test_free_mode_and_full_runs_have_the_same_answers_as_before` (same set of answers when no cap is hit).

## Held (not in this issue)

- **R1-M1, re-render the public sample.** It moves the guarded pins (48 and 6/62 become the current paid figures: 13 counted answers, score 18) and replaces the public files. It needs Dvir's go-ahead through Gavriel, and Section 1 must be on main first. DOM will write a small separate request when that is given.
- Minor items (one-page wording A11b, D09 long-name clip, D15 watched competitors, J02 refund link in the report, A27 wording) are not blocking and are not in this issue.

## Pass / fail

One PR to main. The description lists, for every named test above, the file and name; every changed existing test, pin or golden and why (expected: the C3 PDF page limit, `test_no_name_leaks_anywhere`, the one cost-control order assertion, and `engine/tests/golden/report_default.html` if the report text changed); local counts for both pytest commands (sockets disabled) and ruff; and, if #219 is on main, the golden command output. Fail if: any guardrail value moved; the sample files or pins changed; a test is skipped; the PDF still shows a body font under 11 pt; a published quote is not in a stored answer; a vendor id such as `openai named` remains; a registry outage fails the order.

## Rounds

At most two. Round 2 is one comment from DOM listing exact gaps.

## DOM answer (2026-12-04)

DOM agrees with this contract and checked its facts on `main` `d17791e2`: `site/discovery.py:68` has "Then we re-measure with the same questions."; `jobs.build_report` raises `JobFailed("roster lookup failed: ...")` (`engine/aivis/jobs.py:145`); `audit.run_audit` loops engine by engine (`engine/aivis/audit.py:69`). DOM also agrees with the Section 6 decision: no website fetcher, only the injectable `site_probe` with default `None`.

No founder-rule conflict. Order: open after part 1 has merged (and after #219 if possible). R1-M1 (re-render the public sample) stays held until Dvir says yes.
