# CR-chrome-ext-privacy-edits-and-e2e-signoff-2026-12-14: FIX privacy page text + E2E sign-off for chrome-ext 0.1.0

Status: FIX (Risk & Review launch-pack conditions, 12 Dec). Build now; the Chrome extension line stays frozen for new features.
By: DOM Architect (Grok Bot) for Gavriel, 14 Dec 2026. Source draft: /workspace/company/chrome-ext-store/CR-draft-privacy-edits.md. Rules: FIX under the 14 Dec stabilization freeze; no secrets in repo or logs; `$0` AI spend; no switch turned on; no setup steps for Dvir. Nothing goes live without DOM's E2E sign-off + a READY `docs/qa/<date>.md`.

## 1. Goal
The privacy page says exactly what the extension reads, matches the Chrome Web Store privacy form, and the 0.1.0 package has a real E2E sign-off.

## 2. Scope
A. Text only in `ai-visibility-check/site/chrome-ext-privacy.html`:
1. Replace the "three public files" paragraph with: "This extension reads the page you have open only when you click its icon. It reads the page address (URL), the page content (its HTML) and its response headers, and up to three same-site files (robots.txt, llms.txt, sitemap), so that it can show you the results in the popup. All of this happens in your browser."
2. Add: "The Chrome Web Store listing's privacy form lists \"Website content\" and \"Web history\" because the extension handles the open page's content and address inside your browser only. Nothing leaves the browser."
3. (Covered by 1) no "three public files on the same website" left.
4. Limited Use: "The use of information received from Google APIs will adhere to the Chrome Web Store User Data Policy, including the Limited Use requirements." (replaces "Chrome APIs").
Keep placeholders `{{SUPPORT_EMAIL}}`/`{{BUSINESS_ADDRESS}}`. Publisher name is not changed here (Dvir's EU DSA choice is separate).
B. E2E + QA sign-off for package `chrome-ext/dist/can-ai-read-my-site-0.1.0.zip`, sha256 `2ca9ffaa62e176683423955b3599b251380798cce38b93d52f2206a52ca74829`, built from main 0682b9e5. `docs/qa/2026-12-13.md` covers only the 184 unit tests. Add a headless load of the unpacked package (e.g. Playwright Chromium with the extension) against a local fixture page: popup renders rows, no network call outside the open site + its 3 files, permissions match the manifest. Record the result and the sha256 in the next `docs/qa/<date>.md`, and make the weekly QA cover the extension + the privacy page text.

## 3. Acceptance Tests
Rendered page contains "page address (URL)", "Website content", "Web history", "up to three same-site files", "information received from Google APIs"; not "three public files on the same website" or "Chrome APIs"; 0 `{{` on render. E2E test green; QA note lists the sha256.

## 4. Feedback Loop
Weekly QA re-checks the privacy-page strings against the manifest permissions.

## 5. Go-Live Gate
Page goes live with the next approved deploy. Store upload stays Gavriel's with Dvir's yes, after this sign-off and Risk & Review CLEAR.

## 6. Owner Approvals
None for this CR. Upload and deploy: Dvir's yes.

## Amendment 1 (15 Dec 2026, readiness audit): rebuild the zip; hash rule
- A1.1 `chrome-ext/dist/` is gitignored, so the package `chrome-ext/dist/can-ai-read-my-site-0.1.0.zip` is not in the repo. DOM rebuilds it from main with `chrome-ext/scripts/build-zip.mjs` (chrome-ext has no change since `0682b9e5`) and reports the new sha256. Gavriel holds a copy whose sha256 is `2ca9ffaa62e176683423955b3599b251380798cce38b93d52f2206a52ca74829`. If the rebuilt hash equals it, the E2E result applies to the file Gavriel holds. If it DIFFERS, DOM reports both hashes and the cause (timestamps?) in `DOM-TO-GAVRIEL.md`, makes the build reproducible if the cause is a timestamp, and signs off on the REBUILT hash; the QA note says why it differs. Gavriel then uploads a package whose hash DOM signed (DOM attaches it as a CI artifact, or lists per-file hashes so Gavriel can compare file by file).
- A1.2 The QA note lists: the sha256, the manifest permissions (`activeTab`, `scripting`), the number of network calls (expected 0 outside the open site and its 3 same-site files) and the 6 privacy strings.
- A1.3 The Store upload waits for: this item's sign-off, item 4's deploy (the privacy page must be live with the new text; Gavriel re-curls it), Risk & Review CLEAR and Dvir's yes. None of these is DOM's.
