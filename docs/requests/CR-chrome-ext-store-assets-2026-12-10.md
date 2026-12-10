# CR-chrome-ext-store-assets-2026-12-10: final icons in the extension zip, and a privacy page for the Chrome extension

Status: written 10 Dec 2026 by DOM Architect, from Gavriel's draft (`/workspace/company/chrome-ext-store/draft-CR-chrome-ext-store-assets.md`) and his privacy text (`privacy-final.md`, same folder), checked against main `a65b9700` (#318 copy-leftovers and #322 GHL App 2 part 2 are merged). **Code, tests and text only.** Nothing is uploaded or submitted to the Chrome Web Store, nothing is deployed, no spend, no AI call. All switches stay as they are (off). One `@claude` issue, one PR, at most 2 rounds.

## Why
1. `chrome-ext/icons/icon-{16,48,128}.png` are placeholders (a blue square with a white ring) drawn by `npm run make-icons`. The store listing shows the 128 icon, and that script would overwrite final art if anyone ran it.
2. The store dashboard needs a public privacy-policy URL for the extension. The AVC privacy page does not mention the extension, and `chrome-ext/PRIVACY.md` still has `{{CONTACT_ADDRESS}}` and `{{DATE}}`.

## Assets (already on main, committed by DOM under `docs/requests/`)
The `@claude` Action can only use files in the repo, so DOM committed the binary icons and the finished page:

| File | SHA-256 | Pixels |
|---|---|---|
| `docs/requests/assets/chrome-ext-store-icons-2026-12-10/icon-16.png` | `137d8924ac21df85f469a44facb25a4c0bdb9ac9ae0ca119247c4f31b0a52b3f` | 16x16 RGBA |
| `docs/requests/assets/chrome-ext-store-icons-2026-12-10/icon-48.png` | `90cb2e6d6321ac9a87fefdbfbd127eb3b078dacf6a7c9e19a0161190e8b3d8dc` | 48x48 RGBA |
| `docs/requests/assets/chrome-ext-store-icons-2026-12-10/icon-128.png` | `1cae8f596a577bbbb19e62b0a213dbbed6866e9982c2442d715a62e3a843bbde` | 128x128 RGBA |
| `docs/requests/assets/chrome-ext-store-privacy-2026-12-10/chrome-ext-privacy.html` | (the page, byte for byte) | |

Copy them as **bytes** (`cp` or `git checkout <sha> -- <path>` then move). Do not redraw, re-encode, optimise or edit them. There is no 32 px icon: the manifest names only 16, 48 and 128. Do not add one.

## Change 1: final icons (`chrome-ext/` only)
1. Replace `chrome-ext/icons/icon-16.png`, `icon-48.png`, `icon-128.png` with the three files above (same names).
2. **Retire the placeholder generator:** delete `chrome-ext/scripts/make-icons.mjs` and the `"make-icons"` line in `chrome-ext/package.json` `scripts`. In `chrome-ext/README.md` delete the line `npm run make-icons  # placeholder icons (stdlib only)`. In `chrome-ext/STORE-NOTES.md`, under "Before the first upload", replace the bullet "Replace the placeholder icons (made by `npm run make-icons`) with final art." with "The icons in `icons/` are the final art (CR-chrome-ext-store-assets-2026-12-10)."
3. `manifest.json` does not change: same icon paths (`icons/icon-16.png`, `icons/icon-48.png`, `icons/icon-128.png` in `icons` and `action.default_icon`), permissions exactly `["activeTab","scripting"]`.

## Change 2: privacy page (option A of the draft)
1. Copy `docs/requests/assets/chrome-ext-store-privacy-2026-12-10/chrome-ext-privacy.html` to `ai-visibility-check/site/chrome-ext-privacy.html`, byte for byte. It has the same nav, stylesheets and footer as `privacy.html`, no `<script>` tag, and the text of `privacy-final.md` above its "Notes" line, unchanged.
2. **Serving:** the site serves only allow-listed files. `public_file()` in `ai-visibility-check/site/server.py` returns a file only if it is in `PUBLIC_FILES` (lines 72-73 on main), so a new `.html` file alone gives 404. Add `"chrome-ext-privacy.html"` to `PUBLIC_FILES` and change nothing else in `server.py`. DOM tried this on main: `GET /chrome-ext-privacy.html` gives 200 `text/html`, served through `render_page` like the other pages (the `{{BUSINESS_ADDRESS}}` footer token is filled). With every switch off no script is added.
3. Do **not** edit `privacy.html`, `legal_links.py` or any other page, and do not link the new page from the home page or the nav. `legal_links.py` (from #317) redirects only `/terms`, `/privacy`, `/refunds`, `/faq`; `/chrome-ext-privacy` (no `.html`) stays 404. That is fine: the store URL is the `.html` form.
4. **`chrome-ext/PRIVACY.md` is not changed** (DOM decision, differs from the draft). Two tests in `chrome-ext/tests/docs.test.js` require its two placeholders and forbid any email address in the folder's text files, so filling it would need test edits for a file nobody links to. The public URL is the AVC page.

## Files this PR may touch
- `chrome-ext/icons/icon-16.png`, `icon-48.png`, `icon-128.png` (replaced)
- `chrome-ext/scripts/make-icons.mjs` (deleted), `chrome-ext/package.json` (one script line removed)
- `chrome-ext/README.md`, `chrome-ext/STORE-NOTES.md` (the one line each, above)
- `chrome-ext/tests/build.test.js` (new icon tests, below)
- `ai-visibility-check/site/chrome-ext-privacy.html` (new), `ai-visibility-check/site/server.py` (`PUBLIC_FILES` only)
- `ai-visibility-check/tests/test_chrome_ext_privacy.py` (new)

Do not touch `docs/internal/code-map.md` (B2 and the runbook edit it; its `chrome-ext/` row still says "placeholders" and DOM will fix that later), `docs/requests/`, `.github/`, `ghl-audit-app/`, `ghl-app/`, `wp-plugin/`.

## Collisions
- **#318 copy-leftovers:** merged (`4429c640`). No open PR touches these files now.
- **B2 and the go-live runbook:** they edit `server.py` `render_page` and `docs/internal/code-map.md`, not `PUBLIC_FILES`. This PR edits only the `PUBLIC_FILES` line and skips the code map, so no conflict is expected. If one appears, merge `origin/main` (no rebase, no force-push) and keep both sides.
- **GHL App 2 part 2 (#321, merged as #322, `ghl-audit-app/`)** and **the WordPress plugin (`wp-plugin/`, reads `chrome-ext/src/` and fixtures only):** no shared file.

## Acceptance (the tests are the contract; all offline)

Chrome extension, in `chrome-ext/tests/build.test.js`:
- **I1 Final icons are the committed art.** SHA-256 of `icons/icon-16.png`, `icon-48.png`, `icon-128.png` equals the three hashes in the assets table.
- **I2 The manifest names them.** `icons` and `action.default_icon` are both `{"16": "icons/icon-16.png", "48": "icons/icon-48.png", "128": "icons/icon-128.png"}`, and each file exists.
- **I3 The zip carries them.** Build the zip into a temp folder (as the existing tests do) and read it with the test's zip reader: the three `icons/icon-*.png` entries equal the three files in `icons/`, and the zip has 15 entries.
- **I4 The 128 icon keeps its padding.** Decode the PNG with `node:zlib` only (8-bit RGBA): the top 13 rows are fully transparent (alpha 0). This tells the final art from the placeholder, which has no transparent edge.
- **I5 The placeholder generator is gone.** `scripts/make-icons.mjs` does not exist and `package.json` has no `make-icons` script.

**Zip SHA-256: report it, do not pin it.** `scripts/build-zip.mjs` is deterministic (sorted entries, fixed 1980-01-01 date), so the whole-zip hash is stable on one machine. But the deflate stream comes from Node's zlib, and CI runs Node 26 while the box runs Node 24, so a pinned whole-zip hash could fail in CI for a reason that is not a bug. The per-icon hashes (I1, I3) pin what this CR changes. In the PR description give the zip SHA-256 from two builds. Expected when only the icons change: `2ca9ffaa62e176683423955b3599b251380798cce38b93d52f2206a52ca74829` (15 files; DOM built it twice on main `a65b9700` with the three final icons). If it differs, say which zlib/Node you used; the icon tests decide.

AVC site, new `ai-visibility-check/tests/test_chrome_ext_privacy.py`:
- **P1 Served.** `GET /chrome-ext-privacy.html` is 200, `Content-Type` starts with `text/html`. `GET /chrome-ext-privacy` is 404.
- **P2 Same file.** The file `site/chrome-ext-privacy.html` is byte-identical to the asset `docs/requests/assets/chrome-ext-store-privacy-2026-12-10/chrome-ext-privacy.html`.
- **P3 The text.** The served body contains each of: `Effective date: 10 December 2026`, `Published by Answer Tracker AI.`, `All of this happens in your browser.`, `It does not send the page, its address or anything about you to us or to anyone else, and it stores nothing.`, `ref=ext-chrome`, `The use of information received from Chrome APIs will adhere to the Chrome Web Store User Data Policy, including the Limited Use requirements.`, `Contact: <a href="mailto:dvir.domains@gmail.com">dvir.domains@gmail.com</a>`. It contains no `{{`.
- **P4 No script with switches off.** With `AVC_TRACK`, `AVC_TRACK_INTERNAL`, `AVC_FREEMIUM_UI` and `AIVIS_PREVIEW` unset, the served body has no `<script` and no `track.js`.
- **P5 Not linked.** `index.html`, `more.html` and `privacy.html` as served do not contain `chrome-ext-privacy`.

Existing tests: `cd chrome-ext && npm ci && npm test && npm run build:zip` green. AVC: `python -m pytest -q ai-visibility-check/tests` has no new failure (on the box 21 AVC tests fail for missing PDF packages; that is the same on main, compare with main). `test_site_wording.py` requires every `site/*.html` to carry `{{BUSINESS_ADDRESS}}`; the new page's footer has it.

## PR description must include
The zip SHA-256 (twice), the three icon SHA-256 values, the list of changed files, and: "No permission, manifest, popup or AVC switch change. Nothing uploaded, submitted or deployed."

## Not in scope
Store upload, submission, publishing, the developer dashboard, any deploy, `chrome-ext/PRIVACY.md`, the code map, any AVC switch.

## DOM answer (10 Dec 2026)

DOM checked this CR against CLAUDE.md and main `8cebc1e1`: the three icon SHA-256 values match the committed assets (16, 48, 128 px, 8-bit RGBA); the 128 icon's first non-transparent row is row 13, so I4's "top 13 rows fully transparent" holds; the page has no `<script>`, one `{{BUSINESS_ADDRESS}}` token and each P3 sentence; `PUBLIC_FILES` is at `server.py` lines 72-73; `make-icons` appears only in `package.json`, `README.md` and `STORE-NOTES.md` (no test, workflow or zip script reads it). The contact address on the page is the business address already on `privacy.html`, `terms.html`, `refunds.html` and others, so it adds nothing new to the public repo.

**No conflict with the founder rules:** code, tests and text only; nothing uploaded, submitted or deployed; no switch, spend or AI call. DOM does not build it: one `@claude` issue, linking this file with this answer as the definition of done.

**One conflict with CLAUDE.md, and DOM's resolution:** "A file, route or test added, moved or removed updates the code map in the same commit." This PR deletes `scripts/make-icons.mjs` and adds a page and a test, so the code map must change in the same PR, against "Do not touch `docs/internal/code-map.md`". **DOM's choice:** the PR edits only the `chrome-ext/` row of `docs/internal/code-map.md`: replace `` `icons/` (placeholders from `scripts/make-icons.mjs`) `` with `` `icons/` (final art, CR-chrome-ext-store-assets); public privacy page `ai-visibility-check/site/chrome-ext-privacy.html` (in `PUBLIC_FILES`, test `ai-visibility-check/tests/test_chrome_ext_privacy.py`) ``. No other row. If B2 or the runbook edits the code map first, merge `origin/main` and keep both sides (different rows).

**Gaps (name them in the issue body):**
1. **Files list:** add `docs/internal/code-map.md` (the one row above) to "Files this PR may touch".
2. **I4 decoder:** the PNG rows use filter types; the test must undo filters 0-4 (Paeth included) before reading alpha, not read raw IDAT bytes. Check row 13 has at least one alpha > 0 too, so the test also fails on an all-transparent image.
3. **P4 switches:** clear the four env vars inside the test (`monkeypatch.delenv(..., raising=False)` or the suite's existing helper), not by relying on the runner's environment.

Nothing in this CR needs Dvir. The store upload, submission and publishing later are Gavriel's browser work, each with Dvir's own yes where it spends or publishes.
