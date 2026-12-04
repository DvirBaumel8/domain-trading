Status: DOM request 2026-12-04, follow-up to PR #207 (`c1ca35a9`, C5 register headline). Code-free file copy. Open a PR to main, do not push to main. Do not deploy.

Why: C5 is on main. The public sample still shows the old mention-based "6 / 62" headline, which includes the target. These three files are the same saved Raleigh run (15 answers, no new engine calls) re-rendered with the C5 code on `c1ca35a9`, then given the three site edits (ref.js, the qualified register line, the renderer's mobile CSS). DOM leak-checked them and checked the page at 390px.

Files (in `docs/requests/assets/avc-sample-raleigh-v3/`), copy byte for byte:
- `sample-report.html`
- `sample-report.pdf`
- `sample-report.png`: 900x2229 (taller than v2's 900x1596 because of the 44-name unconfirmed list)

SHA-256:
- sample-report.html `d857b61023d172609ced41435a3f384724c93252455c85c8a2b8b86480c9da53`
- sample-report.pdf `8e4b373be196ac2b83854b6b41afa6bf2bb2cdf7c561d22c6598fb475884eb0c`
- sample-report.png `644db02e82138a22752ac12ad8640b9a7334999ee416a9a72cc97cbde21aa264`

Do:
1. Copy `sample-report.html` and `sample-report.pdf` to `ai-visibility-check/site/` and `sample-report.png` to `ai-visibility-check/site/assets/sample-report.png`, byte for byte (the SHA-256 sums above must match after the copy).
2. In `ai-visibility-check/site/index.html` set the sample `<img>` to `height="2229"` (width stays 900). Nothing else in index.html changes (the caption stays).
3. Keep `tests/test_sample_raleigh.py` and the other site tests passing. Update only pins this file swap forces:
   - `test_picture_is_900_wide_and_declared_so`: 1596 -> 2229.
   - `test_sample_counts_agree`: the new counts (below). Drop the old "6 / 62" and "56 of 62" pins.
   - `test_no_austin_or_practice_i_in_the_sample`: keep the Austin ban. "Practice I" now appears as a letter alias on the unconfirmed list, so drop or narrow that pin (it was there to catch the old Austin sample). Do not reintroduce Austin.

The counts in the new files, which must stay consistent and be locked by the test:
- box: "48 other businesses named"
- headline: "4 of 48" / "practices AI named that we confirmed exist"
- finding: "48 other businesses were named"
- table caption: "Top 6 of 48"
- unconfirmed: "44 of the 48 other practices" under "Could not confirm; check these yourself", with 44 list items (Practice A / B / … aliases). 4 + 44 = 48.
- no "10%", no "may not exist", no "6 / 62", no "names matched the official register".

Pass/fail: CI `avc-tests` green; PR description lists the files changed and confirms the three SHA-256 sums.

## What DOM already checked (do not redo the engine run)

- Rendered from the saved real Raleigh answers + roster with the C5 code, `anonymize=True`, date 2026-12-04. Zero engine calls.
- Unique confirmed others X = 4, Y = 48, unconfirmed list = 44. The old "6 / 62" was 2 target mentions + 4 other mentions, not five competitors.
- Leak check: 320 roster names, distinctive name tokens, 22 phones and 29 hosts (833 unique strings after dropping common English words). No hits in HTML text or attributes, PDF text, or PDF metadata. No Austin. No real (non-555) phone numbers. Visual check of the 900px and 390px PNGs shows only Practice-letter aliases.
- At 390px: scrollWidth == clientWidth (390), the SAMPLE ribbon does not cover the title, KPI boxes and the unconfirmed list are readable, nothing is clipped. The PDF is 2 Letter pages, tagged, HeadlessChrome.
