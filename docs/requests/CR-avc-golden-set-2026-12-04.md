# CR-avc-golden-set-2026-12-04: AVC golden test set replayed from stored answers ($0)

Status: DOM request 2026-12-04. Part of the AVC hardening loop (8 rounds before the first customer). Open ONE PR to main; do not push to main; do not deploy. No network and no paid engine calls in code or tests.

## Why
Each hardening round needs the same reports rendered from the same stored answers, with machine-readable numbers, so a reviewer can assert that every number the report shows agrees with the data and see exactly what a fix changed.

## Inputs
- Existing anonymized fixture (keep unchanged): `ai-visibility-check/engine/tests/fixtures/raleigh/raleigh-run-anon.json` + `roster-anon.csv`.
- New anonymized fixture (copy byte for byte): `docs/requests/assets/avc-golden-2026-12-04/phoenix-hvac-run-anon.json` -> `ai-visibility-check/engine/tests/fixtures/golden/phoenix-hvac-run-anon.json`. Real 27 Nov 2026 web-search answers (HVAC, 8 questions x OpenAI + Claude = 16 answers), anonymized by DOM the same way as Raleigh (invented names, 555 phones, *.example sites; review counts and founding years perturbed). Niche `hvac`, no official register (empty roster). Fields: `note`, `city`, `target`, `niche`, `answers`.

Never add a real business name, domain or phone to the repo.

## Build
1. `ai-visibility-check/engine/tests/fixtures/golden/cases.json`: the case list (one entry per case: `id`, `kind` = `real` | `derived` | `synthetic`, `provenance` (one plain sentence), `niche`, `fixture`, `roster` (path or null), `target`, optional `blank` (which answers to blank, see below)). Exactly these cases:

| id | kind | fixture / roster | target | what it covers |
|---|---|---|---|---|
| `raleigh-dental` | real | raleigh fixture + roster | `Kizeban Dental` (the fixture's target) | the public sample run; it already holds 2 real blank Claude answers (indexes 5 and 11) |
| `raleigh-zero-mentions` | real | raleigh fixture + roster | `Gomopin Dental Implant Center PLLC` (in the register, never named) | business mentioned zero times |
| `raleigh-blank-engine` | derived | raleigh fixture + roster, with all 5 `gemini` answers' `text` set to `""` at load time (fixture file unchanged) | `Kizeban Dental` | blank engine answers (7 of 15 blank); provenance says the blanking is a synthetic change to real answers |
| `phoenix-hvac-often` | real | `golden/phoenix-hvac-run-anon.json`, no roster | `Taniren & Senuson` | non-dental vertical; target named in 7 of 16 answers |
| `synthetic-dental-often` | synthetic | new `golden/synthetic-dental-often.json` + raleigh roster | `Pemodan Dental` | business mentioned often |

2. `synthetic-dental-often.json` (you write it): top-level `"synthetic": true` and a `note` starting `SYNTHETIC:`; city `Dusanun, NC`; 5 questions x 3 engines (`openai`, `gemini`, `claude`), mode `web-search`; each answer names 3-5 businesses taken only from `roster-anon.csv` plus the target; the target is named in exactly 12 of the 15 answers and named first in 9 of them; invented text only, phones `(919) 555-xxxx`, sites `*.example`.

3. One command: `python3 ai-visibility-check/scripts/golden.py --out DIR [--case ID ...] [--update-expected]` (sets its own import path; standard `python3` from the repo root must work). For each case it loads the fixture, applies `blank`, rebuilds the result with the same code path a stored-answer re-render uses (`aivis.audit.result_from_saved` or its successor on main; if main has a stored-answer replay from the cost-control work, use that rather than adding a second one), renders the customer report (`report_pro.render(..., sample=False, date="2026-12-04")`) and the PDF (`report_pdf.build`, fixed date; make the PDF bytes deterministic, e.g. a fixed creation date), and writes:
   - `DIR/<case>/report.html`, `DIR/<case>/report.pdf`, `DIR/<case>/summary.json`
   - `DIR/golden-summary.json`: `schema`, the git commit if available, and one row per case (`case`, `kind`, `score`, `answers_total`, `answers_blank`, `target_hits`, `other_businesses`, `status`).
   It prints the overall summary path and exits non-zero if any case fails to render.
   `--update-expected` rewrites `fixtures/golden/expected.json` (see test 3) from this run.

4. `summary.json` per case (schema `avc-golden/1`), computed from the same result object the renderers get:
   `case, kind, provenance, niche, city, target, has_register, questions, answers_total, answers_blank, answers_counted` (what the report counts as answers), `engines` ({provider: {answers, blank, target_hits, rate}}), `target_hits, score, other_businesses` (count from the one `other_businesses` definition), `register` ({matched, checked} as the report states it, or null without a register), `findings` (count), `status` (`rendered`, or `held` + `held_reason` if main's pipeline holds the report, e.g. after the blank-answer rule lands), `engine_calls` (always 0), `spent_usd` (always 0), `files` and `sha256` of report.html and report.pdf.

## Tests (new file `ai-visibility-check/engine/tests/test_golden_set.py`)
1. For every case: run the generator into a temp dir; `engine_calls == 0`; no socket is opened (CI already blocks sockets) and no paid provider class is constructed (patch them to raise).
2. Consistency, for every case: each number in `summary.json` that the report shows (score, target hits of total answers, answers total, other businesses, register matched/checked when present, per-engine hits) appears in `report.html` in its labelled place, and the same score and "hits of answers" appear in the PDF text (read with pypdf). Prefer reading visible text; where a number has no stable label you may add a `data-k="..."` attribute in `report_pro.py` (attribute only, no visible change).
3. Pins: `fixtures/golden/expected.json` holds per case the summary numbers above (not the hashes); the test fails on any difference and its message names the case and field. This is the diff reviewers read each round.
4. Provenance: `synthetic-dental-often.json` has `synthetic: true`; `cases.json` kinds are exactly as in the table; every committed fixture passes a leak guard (no token from `site/data`, no non-`.example` business domain, every phone is a 555 number).
5. Determinism: two runs give identical `report.html` and `report.pdf` bytes.

## Parallel work
Two other PRs are changing AVC right now (cost control + C1 cap, issue #202; C5 register headline, issue #204). Keep your change to new files plus at most the `data-k` attributes. Rebase on main right before opening the PR; if a landed change moves numbers, run `--update-expected` and list the changed fields in the PR description.

## PR description
Files added, the command, the per-case table from `golden-summary.json`, local test counts for both test folders, and ruff.
