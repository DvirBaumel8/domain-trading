Status: open

# CR-wp-ai-readability-plugin-2026-12-10: free WordPress plugin "AI Readability Check" (line 16, wave 3)

Status: v1 drafted 10 Dec 2026 (Asia/Jerusalem) by Gavriel's research helper; vetted and fixed by DOM Architect the same day against main a9e4def4 (see "DOM vet" at the end). **Code, tests and text files only.** No wordpress.org account, no submission, no upload, no spend, no paid AI call (not in the plugin, not in tests), no deploy, no network in tests. Open ONE PR to main; do not push to main. **At most 2 rounds.** Priority: lowest of all current CRs (about $80 over 90 days, est.); queued behind the wave-1 chain (copy-leftovers #316/PR #318, B2, go-live runbook) and GHL App 2 Part 2 (#321). **This issue is Part A only.** Part B (the `wp-` ref prefix) is split out and BLOCKED (see Part B).

Context: `/workspace/company/line-review-2026-12/wave3-wp-plugin-spec.md` (verdict, demand numbers, rules). The 21 checks and every sentence already exist in `chrome-ext/` (contract: `docs/requests/CR-chrome-ext-ai-readable-2026-12-08.md`). This CR ports them; it does not redesign them. One limit: the plugin cannot see the page after JavaScript runs (see "Reuse and parity").

## Why
The Chrome extension reaches people who search the Chrome store. The same question is asked by owners of WordPress sites (about 40% of the web, est.), and the wordpress.org directory is free, searchable distribution. The plugin sells nothing: its one job is to send a site owner to the AVC free check (`https://check.answertrackerai.com/?ref=wp-plugin`), where the $149 report is already on sale. No payout, merchant account, Freemius or Polar change is involved.

## Decisions already made (do not change)
1. Free, GPL-2.0-or-later, no premium tier, no locked feature, no licence key (wordpress.org guideline 5).
2. **Read-only.** The plugin changes nothing on the site: no option written (DOM: none is needed), no file written, no robots.txt or llms.txt edit, no content change.
3. **No data leaves the site.** The only requests are the server fetching the site's own `home_url('/')`, `/robots.txt`, `/llms.txt` and a sitemap URL it finds **on the same origin** (a sitemap listed on another host is not fetched, as in the extension). No request to us, to analytics or to any third party; no remote code; no CDN assets (guidelines 7 and 8).
4. Statuses: pass, warn, fail, unknown, info. A check that could not run says "unknown", never "pass". No score, no "will rank", no "will appear in ChatGPT".
5. Exactly one link to the site, on the plugin's own admin screen, a plain anchor: "See if ChatGPT, Gemini and Claude actually mention your business" to `https://check.answertrackerai.com/?ref=wp-plugin`. No other link to us anywhere (no row, no readme link to us, no front-end output, no dashboard widget, no notice, no plugins-list row meta).
6. Name "AI Readability Check", slug `ai-readability-check`. No trademark in the slug or as the first word of the name (guideline 17). ChatGPT, Gemini, Claude and Google appear only in the description, with "Not affiliated with OpenAI, Google or Anthropic".
7. New top-level folder `wp-plugin/`. Touch nothing outside it in Part A. Root `npm test`, `tsc --noEmit`, `npm run build`, `npm run check-state` stay green and unchanged.

## Part A: the plugin (`wp-plugin/`)
- `ai-readability-check/ai-readability-check.php` (header: name, version, `Requires at least`, `Requires PHP`, `License: GPL-2.0-or-later`, text domain), `readme.txt` in wordpress.org format (description, FAQ, "External services": "This plugin makes no request to any service other than your own site", changelog, screenshots list), `uninstall.php` (nothing to remove; say so), `LICENSE` (the full GPL-2.0 text, "or later"), `languages/` empty with the text domain loaded.
- `includes/` framework-free PHP core, no WordPress function inside: `bots.php` (the 12 crawler tokens, same data as `chrome-ext/src/bots.js`), `robots.php` (RFC 9309 parser: groups, wildcard, longest match, Allow wins a tie, 404 = allowed, 5xx = blocked, size limit; same edge cases as `chrome-ext/tests/robots.test.js`), `analyze.php` (the 21 rows from plain facts), `messages.php` (every sentence, copied from `chrome-ext/src/messages.js`).
- `includes/schema-types.php` (copy of the LocalBusiness subtype list in `chrome-ext/src/schema-types.js`) and `includes/extract.php` (framework-free: turns a server HTML string into the `raw` facts, the same fields `collect.js` `extract()` builds; HTML parsed with `DOMDocument`/`libxml`, no JavaScript executed).
- `includes/collect.php` is the only WordPress-aware file: gathers the facts with `wp_remote_get`, timeout 8 s each (the copied sentence says "it took longer than 8 seconds"), the extension's size caps (page 3 MiB, robots.txt 512 KiB, other files 64 KiB), at most 6 requests per run, `redirection` 0 on every request. The three files: at most 2 same-origin hops followed by hand (as `collect.js` `getFile`). The front page: a redirect to another origin or path is not followed and gives the page state `login` (the extension follows it and then checks the final URL; same result, and no request leaves the site), `sslverify` left at its default. A failed request becomes the facts the core turns into "unknown" or the fix text, never an exception shown to the user.
- `admin/screen.php`: Tools, "AI Readability Check", capability `manage_options`, a button "Run the checks" protected by a nonce, results in the same three groups and the same row layout as the extension (status icon and the status word, never colour alone), "How to fix" line for warn and fail, the always-present sentence "This is a technical check of what a crawler can read. It does not show whether ChatGPT, Gemini or Claude mention your business.", and under it one plugin-only line: "This plugin reads the HTML your server sends. It cannot see text that JavaScript adds later in the browser." The one AVC link is a plain anchor with `target="_blank" rel="noopener noreferrer"`, as in the extension's `popup.html`. All output escaped. No JavaScript is required; if DOM adds any, it is bundled and has no remote source.
- `bin/build-zip.php` or a shell script: deterministic zip (sorted entries, fixed 1980-01-01 date, as `chrome-ext/scripts/build-zip.mjs`), uploads nothing, prints SHA-256. The zip holds only `ai-readability-check/`: no `tests/`, `bin/`, `ci/` or `tools/`.

## Part B: AVC ref prefix. SPLIT OUT and BLOCKED: not in this issue, not in this PR
- **Separate later issue**, opened by Gavriel only after copy-leftovers #316 / PR #318 has merged, and only on DOM's word. Part A's PR changes nothing outside `wp-plugin/`.
- `ai-visibility-check/site/track.py`: `_PREFIXES` (line 71 on a9e4def4: `"x-", "apify-", "ghl-", "reddit-", "dir-", "yt-", "ext-"`) gets `"wp-"`. Test in `ai-visibility-check/tests/test_track_internal.py` (where the `ext-chrome` prefix tests are): `wp-plugin` is allowed, `wp-` alone is not, `x-test` stays internal, `ref=wp-` plus 40 characters is dropped by `refs.clean_ref` (32-character limit). No other AVC file changes. If #318 moved the ref logic, follow it.
- Until Part B merges, a click on the plugin link is counted under "other" in AVC's source counts when `AVC_TRACK=1`. Harmless; say it in Part A's PR description.

## Reuse and parity (the quality bar)
- **Copied, not shared.** PHP cannot import the extension's ES modules, and sharing would mean editing `chrome-ext/`, which is wave 1. So the core is a PHP port of `chrome-ext/src/analyze.js`, `robots.js`, `bots.js`, `messages.js`, `schema-types.js` and the fact-building part of `collect.js`. Drift is caught by tests, below, not by sharing.
- **The plugin cannot run JavaScript.** The extension compares the raw HTML with the page as the open tab shows it after scripts (`facts.raw` vs `facts.rendered`, built by `collect.js`). A server-side plugin sees only the HTML the server sends. So in the plugin `rendered` = `raw`, and:
  - the row `js-text` ("Text without JavaScript") is **unknown** whenever the extension's rule would give `pass` (it cannot know whether scripts add text): status `unknown`, text `JS_TEXT.unknown("this plugin reads only the HTML the server sends")`, no fix line. Its other results stay: fewer than 20 words in the server HTML is still the "very little text" warn, and an unreadable page is still unknown. Recompute the summary after this change.
  - the "only added by JavaScript" branches of `title`, `meta-description`, `canonical` and `structured-data` cannot happen; a missing item shows the "none" warn.
  - every other row is the same as the extension when the extension's rendered side equals its raw side.
- **Parity layer 1 (row logic):** `wp-plugin/tools/dump-ext-facts.mjs` runs the extension's own `collectPageFacts` and `analyze` on each of the 22 golden cases of `chrome-ext/tests/analyze.test.js` (same pages, robots files and options, jsdom with scripts on) and writes `wp-plugin/tests/parity/facts/<case>.json`. It uses `chrome-ext`'s installed jsdom (`cd chrome-ext && npm ci`); it adds no package. A PHP test feeds each facts file to `analyze.php` and requires the same summary and rows (id, status, text, fix) as `chrome-ext/tests/fixtures/expected/<case>.json`. A second PHP test regenerates the facts files with the script and fails if they differ from the committed ones (so a later extension change shows up).
- **Parity layer 2 (plugin end to end):** the same 22 cases go through `extract.php` + plugin facts (rendered = raw) + the `js-text` rule. Expected differences from the extension golden, checked on a9e4def4: `js-text` becomes unknown in 20 cases (all but `spa-empty-root` and `tiny-page`, which keep their warn); `spa-empty-root` shows the "very little text (0 words)" warn instead of the JavaScript fail; `js-only-head` shows the "none" warn on `title`, `meta-description`, `canonical`, `structured-data` instead of "only added by JavaScript"; summaries change to match. Commit these as `wp-plugin/tests/parity/plugin-expected/<case>.json`; list every difference from the extension golden in the PR description. No other difference is allowed. If PHP's `DOMDocument` reads a fixture differently from jsdom (HTML parsing), do not change the expected file: name it in the PR and DOM decides.
- **Drift test (sentence catalog):** a Node script imports `chrome-ext/src/messages.js` and `bots.js` and writes every exported string, and every exported function called with a fixed argument table (each bot token, a few numbers, a rule, a status), to JSON. A PHP script writes the same catalog from `messages.php`, `bots.php` and `schema-types.php`. A test requires the two JSON files to be equal. The only allowed plugin-only text is the `js-text` reason above and the plugin-only screen line, listed in the test. Source text of JS and PHP is never compared.
- **Runner:** plain PHP test files run by `php wp-plugin/tests/run.php` (no PHPUnit, no Composer: WordPress is not needed and nothing is added to the zip). The WordPress functions used by `collect.php` and `screen.php` are stubbed in `wp-plugin/tests/wp-stubs.php`. **Requires PHP: 7.4** (the minimum of the current WordPress 7.2, api.wordpress.org core version-check, 10 Dec 2026); **Requires at least: 6.6**. Staged CI `wp-plugin/ci/wp-plugin-tests.yml`: PHP 7.4 and 8.3 matrix, Node 26, `chrome-ext` npm ci, run.php, zip twice and compare SHA-256 (you cannot write `.github/workflows/`; precedent `chrome-ext/ci/`).

## Acceptance (L-numbers for the PR description)
- L1 The 21 row ids equal the extension's; 12 + 7 + 2.
- L2 Parity layer 1 green on all 22 cases; parity layer 2 green on all 22 cases with only the listed differences; facts-regeneration test green; sentence-catalog drift test green.
- L3 Robots parser edge cases (the same cases as the JS tests).
- L4 A request-recording stub of `wp_remote_get` proves the only requests are same-origin GETs (front page, robots.txt, llms.txt, same-origin sitemap), at most 6, no cookies; a redirect to another origin is not followed; a sitemap listed on another host is not fetched; a stray request to another host fails the test.
- L5 Output escaping test (a site title with `<script>` is shown as text).
- L6 Capability and nonce test: without `manage_options` or a valid nonce nothing runs.
- L7 A grep test over the shipped plugin files finds none of: `eval(`, `create_function`, `file_put_contents`, `fwrite`, `update_option`, `add_option`, `delete_option`, `set_transient`, `$wpdb`, `wp_remote_post`, `wp_remote_request`, `curl_`, `fsockopen`, `stream_socket_client`, a remote `src=`/`href=` on a script, style or image, `admin_notices`, `wp_dashboard_setup`, `wp_schedule_event`. `wp_remote_get` appears only in `includes/collect.php`.
- L8 Exactly one link to `check.answertrackerai.com` in the shipped files, on the admin screen only, `https://check.answertrackerai.com/?ref=wp-plugin` with nothing else in the query, `target="_blank" rel="noopener noreferrer"` (a test counts them).
- L9 `readme.txt` passes the wordpress.org readme rules DOM can check offline (stable tag equals the version, short description 150 characters or fewer, at most 5 tags, no competitor tags).
- L10 The zip lists only the plugin files; its SHA-256 is the same on two builds.
- L11 Nothing outside `wp-plugin/` is changed: the PR description lists every changed path. Part B is not in this PR.
- L12 Root checks unchanged (`npm test`, `tsc --noEmit`, `npm run build`, `npm run check-state`).

## Not in this CR (for later, each its own yes)
Premium tier, llms.txt generator, robots.txt editor, any auto-fix, any call to AVC from the plugin, Freemius, a Shopify version.

## PR description must include
Test counts, L1 to L12 results, the PHP runner and minimum versions, the zip file list and its SHA-256 twice, the request list from L4, the one link, the list of parity layer 2 differences, and confirmation that nothing outside `wp-plugin/` changed.

## After merge (Gavriel, not DOM; each step after Dvir's yes in the spec)
wordpress.org account, plugin submission, listing text, support forum answers by the bot-run support address, reading install counts weekly. Kill rule: fewer than 300 active installs 90 days after approval, stop.

## Switches
- The plugin has no setting and no switch: it sends nothing anywhere, so there is nothing to turn off. It runs only when an admin with `manage_options` clicks "Run the checks".
- Nothing is published by merging. The zip is built in the repo and in CI only. A wordpress.org account, the submission and the listing text each need Dvir's own yes (spec, "Dvir's yeses").
- Part B adds one allowed ref prefix. It changes no flag; AVC counts refs only when `AVC_TRACK=1`.

## Safety and licence (checked by DOM, 10 Dec 2026)
- **Licence:** the repo has no LICENSE file and `chrome-ext/` names no licence. The port is a copy of our own code, so `wp-plugin/ai-readability-check/LICENSE` carries GPL-2.0-or-later and the plugin header says `License: GPL-2.0-or-later` (guideline 1). No third-party library is bundled (framework-free PHP; jsdom is used only in tests and is not shipped).
- **No outside calls:** only same-origin GETs to the site itself, on an admin click (decision 3, L4). The AVC link is a plain anchor the admin chooses to click; the plugin never requests it. No tracking, no analytics, no remote assets (guidelines 7 and 8).
- **Nothing collected or stored:** no option, no table, no file, no log (decision 2, L7). `uninstall.php` removes nothing. The readme says: "This plugin does not collect or store any data."
- **Admin only:** Tools screen, `manage_options`, nonce (L6). No front-end output, no notice, no dashboard widget (guidelines 10 and 11).
- **Referral tag:** guideline 11 says tracking referrals via admin ads is not permitted. Our one link carries `?ref=wp-plugin`. It is a link, not an ad, and it sends nothing until clicked. If the wordpress.org review objects, the fix is to drop `?ref=wp-plugin` (Part B then is not needed). DOM does not change this decision here.

## DOM vet (10 Dec 2026, against main a9e4def4)
Changes to the draft and why:
1. **Rendered vs raw (main gap).** The draft said the plugin ports the 21 checks and the parity test requires the same rows "row for row". The extension's `js-text`, and the "only added by JavaScript" branches, need the browser-rendered page (`chrome-ext/src/collect.js`, `rendered: extract(doc)`). A server-side plugin cannot get it. Fixed: parity layer 1 checks the row logic on the extension's own facts (all 22 golden cases); layer 2 fixes the plugin's own result, with `js-text` unknown instead of a false pass, and lists the allowed differences.
2. **Drift test made real.** "Fails if `messages.js` and `messages.php` differ" cannot work on source text (two languages). Fixed: a sentence catalog from both sides, compared as JSON.
3. **Timeout 10 s → 8 s**, to match the copied sentence "it took longer than 8 seconds" and the extension's limits (6 requests, size caps).
4. **Same host → same origin**, and redirects for the three files handled by hand (at most 2 same-origin hops), as `collect.js`. A sitemap on another host is not fetched.
5. **Part B split out and BLOCKED** until #316 / PR #318 merges; separate later issue. L11 now checks that Part A touches only `wp-plugin/`.
6. Added `schema-types.php`, `extract.php`, `LICENSE`; the link gets `target="_blank" rel="noopener noreferrer"`; the zip excludes tests and tools; plain-PHP runner; PHP 7.4 / WP 6.6 minimums; loopback note below.
7. Priority line: queued behind the wave-1 chain and GHL App 2 Part 2 (#321).

Known limits to say in the readme FAQ:
- If the host blocks the server from requesting its own address (loopback blocked), the page rows say "Couldn't check", never pass.
- The plugin checks the front page only, like the extension checks one open page.

Collisions: none for Part A. It adds only `wp-plugin/`. PR #318 (copy-leftovers) changes AVC site files, `test_track_followup.py` and `docs/internal/code-map.md`, not `track.py`; B2 says it does not touch `track.py`; the runbook touches `deploy/` and its tests; #321 is `ghl-audit-app/`. Part B touches `track.py` and one AVC test; it waits for #318 anyway, as asked.

## DOM answer (10 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`863d8caf`) and checked its facts: 22 golden cases in `chrome-ext/tests/fixtures/expected/`; `collect.js` has `TIMEOUT_MS` 8000, page 3 MiB, robots.txt 512 KiB, files 64 KiB, `MAX_REQUESTS` 6, `MAX_HOPS` 2; `messages.js` says "it took longer than 8 seconds" and has `JS_TEXT.unknown(reason)`; a moved or non-2xx page is state `login` ("the page needs a login or redirected"); `_PREFIXES` is on line 71 of `track.py` and `refs.clean_ref` allows 32 characters. PR #318 is still open, so Part B stays blocked.

**No conflict with the founder rules:** code, tests and text only in a new folder, no spend, no network in tests, nothing published. The wordpress.org account, the submission and the listing are each Dvir's own yes later, as the CR says. DOM does not build this: one `@claude` issue for Part A, opened only after the wave-1 chain and #321 have merged (the CR's queue), linking this file, this answer included, as the definition of done.

**Gaps, and DOM's choice for each (name them in the issue body):**
1. **Code map (L11).** CLAUDE.md says a new folder updates `docs/internal/code-map.md` in the same commit. So the PR also adds one `wp-plugin/` row there, and L11 allows exactly that one path outside `wp-plugin/`. DOM has already added `wp-plugin/**` to the ignore lists in `.github/workflows/ci.yml` and `render.yaml` on `main`, so the PR neither runs the API's CI for nothing nor wakes Render.
2. **Front page that redirects.** `home_url('/')` can redirect on the same origin (a language path, a trailing slash, http to https). The CR's rule stays: not followed, page state `login`, so the page rows say "Couldn't check", never pass. L4 gets that case too, and the readme FAQ known limits name it.
3. **Node inside the PHP runner.** The facts-regeneration and sentence-catalog tests need `node` and `chrome-ext/node_modules`. `run.php` fails (it does not skip) when either is missing, unless `--skip-node` is given; the staged CI never passes it. The PR gives the counts with and without.
4. **Staged CI paths.** The drift tests read `chrome-ext/src/`, so `wp-plugin/ci/wp-plugin-tests.yml` runs on changes to `wp-plugin/**` and `chrome-ext/src/**`. DOM moves it to `.github/workflows/` after merge.
5. **Context file.** `/workspace/company/line-review-2026-12/wave3-wp-plugin-spec.md` is not in this repo. The builder cannot read it; this file alone is the spec.

Nothing in this build needs Dvir now. A click on the link counts under "other" until Part B, as the CR says.

## DOM addendum (10 Dec 2026)

Five more gaps, with no change to the DOM answer above; name them in the issue body too:
6. **No `languages/` folder, no `load_plugin_textdomain`.** Git cannot hold an empty folder, and the sentences are plain strings (not wrapped for translation), so loading a text domain does nothing; wordpress.org loads translations itself. Keep the `Text Domain` header only; no `Domain Path`.
7. **Direct-access guard.** Every shipped PHP file starts with `defined( 'ABSPATH' ) || exit;`; `tests/run.php` defines `ABSPATH` first. The L7 test also checks every shipped `.php` file has the guard.
8. **Parity layer 2 goes through `collect.php`**, not hand-built facts: the recording stub of `wp_remote_get` serves each case's page and robots answer (404, 500, an HTML soft 404 with `text/html`, a `WP_Error` for "throws"), so the plugin's own failure mapping is what is compared.
9. **Size caps.** `limit_response_size` cuts the body silently. Ask for cap + 1 byte and treat a longer body as truncated (front page state `truncated`; files as the extension treats them). One test per cap.
10. **The zip on PHP 7.4.** `ZipArchive::setMtimeName` (the fixed date) needs PHP 8.0. The builder needs PHP 8.0 or later; CI builds the zip twice on the 8.3 leg only, runs the tests on both legs, and lints every shipped file with `php -l` on 7.4. The plugin stays `Requires PHP: 7.4`.
