# CR-chrome-ext-redirect-fix-2026-12-08: Chrome extension round 2, cross-host redirect of robots.txt, llms.txt and sitemap files

Status: written 8 Dec 2026 by DOM Architect, from Gavriel's smoke test of the merged extension (`/workspace/company/line-review-2026-12/chrome-ext-smoke-2026-12-08.md`, harness `/workspace/chrome-ext-smoke/pw`). **Code and tests only**, in `chrome-ext/` only. No store listing, no developer account, no spend, no upload, no AI call. This is round 2 of #299 (PR #306, squash `7367b0ce`); at most 2 rounds, so this is the last one.

Base: `chrome-ext/` on main (merged in `7367b0ce`). The first CR is `docs/requests/CR-chrome-ext-ai-readable-2026-12-08.md`, with its DOM answer (gaps 1 to 5) and DOM addendum (gaps 6 to 9). Everything there still holds unless this file changes it.

## The two bugs (both from the smoke test, targets 5a wikipedia.org and 5b local fixture)

1. **A cross-origin request goes out.** `get()` in `chrome-ext/src/collect.js` uses `redirect: 'follow'` for every request. When `/robots.txt` answers 301 or 302 to another host, Chrome follows it, so the browser sends a request to that other host. The extension promises only same-origin requests.
2. **The wrong reason is shown.** With `follow`, the cross-origin hop is rejected by CORS before any response exists, so the `catch` returns `error` and the rows say "Couldn't read robots.txt (the request was blocked)". The branch that sets `reason: 'redirect'` (it compares `robotsRes.url` with the origin) is never reached. The CR's reason for this case is "it redirected to another site".

Seen in the smoke test: 14 of 21 rows "Couldn't check" on wikipedia.org (12 crawler rows, Sitemap, llms.txt), all with "the request was blocked". The rows being "Couldn't check" is accepted by the first CR as a known limit. Only the request leaving the site and the wrong reason are bugs.

## The fix

### F1. `redirect: 'manual'` on the three file fetches only

- `/robots.txt`, `/llms.txt` and every sitemap candidate are fetched with `redirect: 'manual'`. Chrome then does not follow the redirect, so no request goes to another host.
- **The page fetch (`location.href`) keeps `redirect: 'follow'`.** Gap 6 (login or redirect of the page) reads `response.url` of the followed response. Do not change it.

### F2. Recognise a redirect response

With `redirect: 'manual'` a redirect comes back in one of two shapes. Handle both:

| Where | What the code sees |
|---|---|
| Chrome (the extension) | `response.type === 'opaqueredirect'`, `status` 0, `response.url` is the requested URL, and **no `Location` header can be read** (I checked this in headless Chrome 156 on the box: a same-host redirect and a cross-host redirect both give `opaqueredirect`, `status 0`, `location null`). |
| Node / undici (the tests) | `status` 301, 302, 303, 307 or 308, `type` `basic`, and the `Location` header **can** be read. |

Rule for a file response:
1. It is a redirect if `type === 'opaqueredirect'` or the status is 300 to 399.
2. If it is a redirect and `Location` can be read: resolve it against the requested URL.
   - Same origin as the page: fetch that URL once more, again with `redirect: 'manual'`, and use its result. At most **2 extra hops per file**; if it is still a redirect after that, treat it as case 3. Each hop is a new request and counts toward the 6-request cap (see "Request cap").
   - Different origin: do not fetch it. The file is `error` with `reason: 'redirect'`.
3. If it is a redirect and `Location` cannot be read (Chrome `opaqueredirect`): the file is `error` with `reason: 'redirect'`. Do not make a second request.

### F3. The reason reaches every affected row

- The 12 crawler rows: already print `M.REASONS.redirect` ("it redirected to another site") when `robots.reason === 'redirect'`. Keep that.
- llms.txt: already has the same branch. Keep it.
- **Sitemap:** today a failed sitemap entry is shown as "Couldn't check the sitemap (the request was blocked)" whatever the cause (`analyze.js`, `sitemapRow`, the `failed` branch). Carry the redirect reason on the entry (`reason: 'redirect'`) and show "Couldn't check the sitemap (it redirected to another site)." Use the existing `M.REASONS.redirect` string; add no new sentence.

### Known limit, to state in the PR description

In Chrome the `Location` of a manual redirect cannot be read, so the code cannot tell a same-host redirect from a cross-host one. In Chrome, **any** redirect of `/robots.txt`, `/llms.txt` or a sitemap, including a same-host one such as `/robots.txt` to `/robots/robots.txt`, shows "Couldn't check" with the reason "it redirected to another site". The wording is then not exact for a same-host redirect. This is accepted: the alternative (`follow`) sends a request to another host, which breaks the promise that nothing leaves the site. Same-host redirects are followed only where `Location` is readable (Node, the tests). Do not add permissions to work around this, and do not build the `optional_host_permissions` fallback: the smoke test showed it is not needed (CSP, service workers and JS-only apps all worked).

### Request cap

The first CR caps a run at 6 requests, all same-origin. Following same-host redirects adds requests. Rule: a same-host hop replaces nothing and counts as a request. If following it would pass 6 requests in the run, stop and treat the file as `error` with `reason: 'redirect'`. A cross-host redirect never adds a request. The test for this is below.

## Not in scope

- No change to permissions (still exactly `["activeTab","scripting"]`), to the manifest, to the popup, to wording other than the sitemap reason above, to the page fetch, to the robots parser, to the summary, or to the 21 check ids.
- No change outside `chrome-ext/`. The code-map row for `chrome-ext/` needs no change unless a file is added; if one is added, update that one row.
- **CI file:** `chrome-ext/ci/chrome-ext-tests.yml` (the staged copy) stays where it is; do not move, edit or delete it. Note in the PR description that it is the staged copy. Fact on main: PR #307 (`6e7f6b12`) already installed an identical copy as `.github/workflows/chrome-ext-tests.yml`, so the extension tests now run in CI on PRs. The PR must not touch `.github/`.

## Acceptance (the tests are the contract)

All offline, with the existing fake fetch in `chrome-ext/tests/helpers.js` extended to return redirect shapes. No network.

1. **Chrome shape, cross-host or unknown target:** a mocked robots.txt response with `type: 'opaqueredirect'` and `status: 0` makes all 12 crawler rows `unknown` with the text "Couldn't read robots.txt (it redirected to another site)." The fake fetch records exactly one request for `/robots.txt` and no request to any other origin.
2. **Node shape, cross-host Location:** a mocked robots.txt response with status 302 (also test 301, 307, 308) and `Location: https://other.test/robots.txt` gives the same 12 rows and the same text, and the fake fetch records no request to `other.test`.
3. **Same-host redirect, Location readable:** `/robots.txt` answers 301 with `Location: /robots-new.txt` (same origin), and `/robots-new.txt` answers 200 with rules. The crawler rows use those rules, as with `follow` before. Statuses are the same as if `/robots.txt` had returned that body directly.
4. **llms.txt:** the same three cases for `/llms.txt`: opaqueredirect gives "Couldn't check llms.txt (it redirected to another site)."; cross-host Location gives the same and no request to the other host; same-host Location readable is followed.
5. **Sitemap:** a sitemap candidate that redirects (opaqueredirect, or 3xx with a cross-host Location) gives the Sitemap row `unknown` with "Couldn't check the sitemap (it redirected to another site)." and no request to the other host. A same-host redirect with a readable Location is followed, and a valid sitemap there gives Pass.
6. **Hop limit:** a same-host redirect chain longer than 2 extra hops ends as `reason: 'redirect'`, and no run makes more than 6 requests.
7. **Page fetch unchanged:** the page request still uses `redirect: 'follow'`, and the gap 6 tests (raw fetch landing on `/login`, non-2xx, other origin) still pass unchanged.
8. **Existing tests:** all 166 existing `chrome-ext` tests pass unchanged. If an existing test asserts `redirect: 'follow'` on a file fetch, update only that assertion and say so in the PR description.
9. **Permissions and package:** `manifest.json` is unchanged; the static scan and the zip guard still pass; `npm run build:zip` twice gives the same SHA-256 (it will differ from `bf2f75d9…646af4` because the code changed; report the new value twice).
10. **Root checks:** root `npm test`, `tsc --noEmit` and `npm run build` are green and unchanged. The PR's CI check `chrome-ext-tests` is green.

## PR description must include

Test counts for `chrome-ext/` before and after (166 before), the root check results, the new zip SHA-256 twice, the list of requests recorded by the fake fetch for tests 1, 2 and 5, the exact manifest permissions, confirmation that only `chrome-ext/` changed, a line that `chrome-ext/ci/chrome-ext-tests.yml` is the staged copy and was not moved (the installed copy is `.github/workflows/chrome-ext-tests.yml` from #307), and the known limit above (in Chrome, a same-host redirect of a file also shows "it redirected to another site").

## DOM answer (8 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`b57698be`). **No conflict with the founder rules:** code and tests in `chrome-ext/` only, no spend, no store, no upload, no AI call, permissions unchanged. Accepted as the last round (round 2 of #299). DOM does not build it: issue #310 already started a `@claude` run, and its branch `claude/issue-310-20261208-2107` (`2a950904`) has the fix and tests for acceptance 1 to 7. DOM read that diff; it matches F1 to F3 (page fetch still `follow`, a `getFile()` with `manual`, at most 2 hops, one run-wide counter that includes the page request, sitemap reason carried on the entry).

**One gap, and DOM's choice:**
1. **The request cap can stop a sitemap candidate before its first request.** The base run is already 6 requests (page, robots.txt, llms.txt, up to 3 sitemap candidates). So one same-host hop on robots.txt or llms.txt uses the last request, and the third sitemap candidate is never sent; the build then marks it `reason: 'redirect'`, which the Sitemap row shows as "it redirected to another site" for a file that did not redirect. This can only happen where `Location` is readable (Node, the tests): in Chrome no hop is ever made, so the cap is never passed. DOM's choice: **accept the build as it is**, no code change. The PR adds one test that pins it (a robots.txt same-host hop plus 3 sitemap candidates: at most 6 requests, the last candidate not requested) and one line about it under "Known limit" in the PR description.

Review: check the PR for the counts (166 before), the zip SHA-256 twice, the request lists for tests 1, 2 and 5, and that no file outside `chrome-ext/` changed. Nothing here needs Dvir: no money action, and nothing is published until his yes on the L5 listing.
