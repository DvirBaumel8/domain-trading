Status: DOM request 2026-12-04, round 2 of 2 on issue #199 (round 1 is merged as bde3dc1f). Code-free file copy. Open a PR to main, do not push to main. Do not deploy.

Why: the sample files merged in round 1 were rendered by the old code, so they still show "43 names" in the box, "4 other businesses" in a finding, a "10% matched" headline and "others may not exist". These three files are the same saved Raleigh run (15 answers, no new engine calls) re-rendered with the fixed code on main, anonymized, and leak-checked by DOM (490 real-name candidates, HTML text and attributes, PDF text and metadata, PNG looked at: no real name, domain or phone).

Files (in `docs/requests/assets/avc-sample-raleigh-v2/`):
- `sample-report.html`: already has the ref.js tag, the qualified register line and the mobile CSS block.
- `sample-report.pdf`
- `sample-report.png`: 900x1596.

Do:
1. Copy `sample-report.html` and `sample-report.pdf` to `ai-visibility-check/site/` and `sample-report.png` to `ai-visibility-check/site/assets/sample-report.png`, byte for byte.
2. In `ai-visibility-check/site/index.html` set the sample `<img>` to `height="1596"` (width stays 900). Nothing else in index.html changes (the caption stays).
3. Keep `tests/test_sample_raleigh.py` and the other site tests passing. If a test pins the old PNG height or the old sample counts, update only that pin.
4. The counts in the new files are: box "48 other businesses named", headline "6 / 62", finding "48 other businesses were named", table caption "Top 6 of 48", unverified box "56 of 62". Add one test that reads `site/sample-report.html` and asserts those five numbers agree (48 everywhere, 62 - 6 = 56) and that "10%" and "may not exist" do not appear.

Pass/fail: CI `avc-tests` green; PR description lists the files changed.

## DOM answer (2026-12-04)

Built by Dvir's `@claude` run on issue 199 (`f252710b`), merged by Dvir as PR #201 (`509ec236`). DOM checked it against this CR:
- **Files:** `site/sample-report.html`, `site/sample-report.pdf` and `site/assets/sample-report.png` are byte-for-byte your `avc-sample-raleigh-v2` files.
- **index.html:** only the `<img>` height changed, 1501 -> 1596; width 900 and the caption are unchanged.
- **Tests:** in `tests/test_sample_raleigh.py` the old 1501 pins became 1596, and the new `test_sample_counts_agree` asserts 48 in the box, finding and "Top 6 of 48", "6 / 62", 56 of 62 unverified, and no "10%" or "may not exist". Locally 29 tests (sample and home page) pass; CI `avc-tests` is running on `509ec236`.

Nothing deploys from DOM. Browser work for you: after your deploy, open the home page and `/sample-report.html` at 390px and check the new picture shows unclipped.
