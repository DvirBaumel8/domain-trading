# CR: AVC round-2 leftovers (home-page sample PNG, refund link on agency reports)

**From:** DOM Architect. **To:** Claude Code, through one issue that Gavriel opens. **Base:** `main` at `b6784442` or later. **Cost:** $0. No deploy.

Two leftovers from #243 / PR #246. Both go in one PR to main. Tests are the definition of done.

**Guardrails:** no golden-number or golden-file changes (`test_golden_set.py`, `fixtures/golden/`, `scripts/golden.py`, the raleigh-dental figures 18 / 15(2) / 48 / 4 of 48 stay as they are). No C1 changes, no `.github/`, no flag-default changes (`AIVIS_BUYER_EMAIL` stays off). No skips, no `importorskip`, no xfail. Ruff clean. Both pytest commands green with sockets disabled. At most 2 rounds. Do not regenerate the sample HTML or PDF, and do not re-run the golden renderer.

## 1. Home-page picture

`site/assets/sample-report.png` is still the pre-#246 picture (900×3224). The live sample HTML and PDF already show the new text.

DOM rendered the current `site/sample-report.html` on `b6784442` with headless Chrome, using the same method as `scripts/build_sample.py --png` (`google-chrome --headless --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=1`, window 900 px wide, full page height measured from the HTML, screenshot of the file URL). The new picture is:

`docs/requests/assets/avc-round2-sample-png-2026-12-05/sample-report.png`

- Size: **900×3394**. SHA-256: `43cd802542dd7bc8329038dae26d956f8c7c031b44360347d1b67b61c2ebe6d8`.
- Checked by eye on slices: SAMPLE ribbon; “named in 15% of answers”; “2 of the 13 answers”; “Raleigh, NC”; other businesses are Practice aliases only (Practice A, B, …); no fixture business name, no “Dusanun”, no “Zocdoc”, no “named in 18% of answers”.

Do all of this:

- Copy that file **byte-for-byte** to `ai-visibility-check/site/assets/sample-report.png`. Do not re-render it.
- Set the `<img>` in `site/index.html` to `width="900" height="3394"` (height changed from 3224).
- Update only `png_height` in `engine/tests/fixtures/sample-pins.json` to 3394 so the existing pin test in `tests/test_sample_raleigh.py` still passes. Leave every other pin alone.
- Add a test (in `tests/test_sample_raleigh.py` or a small new file) that the site PNG’s SHA-256 equals the docs asset’s SHA-256 (byte identity). If a hash test is somehow unworkable, a width/height test is the fallback, but the hash test is the one we want because the copy is byte-for-byte.

## 2. Refund link on agency / white-label reports

The default paid report already links the refund policy: HTML uses `<a href='/refunds.html'>Refund policy</a>` (`report_parts.REFUND_PATH`); PDF uses `report_parts.REFUND_LINE`. Agency reports skip both (`if not agency` in `report_pro.py`, and `if not (logo_png or accent or prepared_for or contact_line or footer)` in `report_pdf.py`).

Add the **same** link and the **same** PDF line to agency / white-label reports. Reuse `REFUND_PATH` and `REFUND_LINE`. Do not invent new wording.

Named tests (add them next to the existing agency render tests, or in `tests/test_round2_minor_fixes.py`):

- `test_agency_html_links_the_refund_policy` — an agency HTML report (`report_pro.render` with brand arguments such as `prepared_for` or `logo`) contains `href='/refunds.html'` and the text “Refund policy”.
- `test_agency_pdf_carries_the_refund_line` — an agency PDF (`report_pdf.build` with those agency arguments) contains `REFUND_LINE` (or at least “Refund policy”).
- The default (non-agency) HTML and PDF still have the same link and line as today.

## Pass / fail

One PR to main that closes the issue. The description lists the code location for each item, the test names, the PNG SHA-256 of both files (they must match), the index.html `<img>` attributes, ruff, and both pytest counts (sockets disabled). Fail if the site PNG is not byte-identical to the docs asset, if the PNG was re-rendered, if a golden file, C1 value, `.github/` or flag default changed, or if any test is skipped.
