# CR-legal-links-ghl-2026-12-08: short legal URLs on the AVC site, and the GHL support and terms wording (CR-LEGAL-LINKS-GHL)

Status: requested by Gavriel (8 Dec 2026, ~22:10 IST), split out of `CR-avc-copy-leftovers-2026-12-08.md`. HighLevel reviewers may click `/terms`, `/privacy`, `/refunds` or `/faq` on check.answertrackerai.com while GHL App 1 is in review, and those return 404 today, so this goes first. Code and tests only. **No deploy. No paid engine call. No network in tests (CI blocks sockets).** Open ONE PR to main; do not push to main. **At most 2 rounds.** No flag, env, cap, price, Polar, HighLevel or host setting is turned on or changed. **No VM, `/opt/avc`, `mode.env` or Caddy change of any kind: the redirects are application code in the AVC server.**

Who: DOM Architect, via Gavriel. Builds on main (`ai-visibility-check/`, `ghl-app/`).

## Why

Live read of check.answertrackerai.com on 8 Dec 2026 (~21:55 IST): `/refunds`, `/terms`, `/privacy`, `/faq` return 404; `/refunds.html` returns 200. Support policy mismatch M2 (GHL support page says the publisher "answers every message itself", but a bot now answers) and M9 (GHL terms have no refund statement) are in the same review window, and both are in `ghl-app/legal.py`.

## Collision check (read before building; DOM did this on 8 Dec 2026)

- **#301** (CR-AVC-TRACK-INTERNAL, `736ef543` + answer `93dd3014` + addendum `56f4eece`): issue open, no branch or PR yet. Per its CR it changes in `site/server.py`: `_pv`, `_beacon`, `_go`, the `POST /api/check` handler, `track_done`, `free_job`, the FREEMIUM A unlock, `_process_paid`, the `/api/stats` handler (`_stats`), and `render_page` (privacy item); plus `site/track.py`, `site/freemium.py`, tests, README. It does **not** change `do_GET`'s route order or any module this CR adds.
- **#299** (Chrome extension): `chrome-ext/` only.
- **COST-2 and CR-AVC-COPY-LEFTOVERS** (later): they touch `render_page`, `_process_paid`, the `/for` `/city` routes, `assets/app.js`, HTML files, `monthly.py`, `findings.py`. This CR touches none of those.

**Result: collision-free if the redirect lives in a new module plus one 3-line hook in `do_GET`, and nothing else in `server.py` changes.** The hook position is fixed below so it is not next to any line #301 edits.

## Files this PR may touch (the complete list)

- new `ai-visibility-check/site/legal_links.py` (the whole redirect logic)
- `ai-visibility-check/site/server.py`: **exactly two edits**, nothing else in the file:
  1. one line `import legal_links                          # noqa: E402`, added as the last line of the import block, after `import freemium`;
  2. in `do_GET`, immediately **before** the line `if path == "/robots.txt":`, these lines (and no change to any neighbour):
     ```
     loc = legal_links.location(self.path)
     if loc:
         return legal_links.send(self, loc)
     ```
  (After the `/go/` route and before the static pages, so no earlier route can answer these four paths; before any `_send`, so `_pv` and TRACK never see them. `do_HEAD` already calls `do_GET`.)
- new `ai-visibility-check/tests/test_legal_links.py`
- `ghl-app/legal.py`, `ghl-app/tests/test_legal.py`
- `ai-visibility-check/README.md` (two lines) and `docs/internal/code-map.md` (one row for `legal_links.py`)
- Nothing else. Not `track.py`, `freemium.py`, `monthly.py`, `findings.py`, any `.html` file, `engine/`, `deploy/`, `render.yaml`, workflows, `chrome-ext/`.

If the two `server.py` edits cannot be made as written (for example the anchor line moved), put the hook as the first statement after the `redirect_base()` block instead, and say so in the PR description. Do not edit anything else in `server.py`.

## Part R: extensionless legal paths (`legal_links.py`)

`location(raw_target)` takes `self.path` (the raw request target) and returns the Location string or `None`. `send(handler, loc)` answers.

- Matches only when the path part (text before the first `?`, no percent-decoding, no normalisation) is exactly `/terms`, `/privacy`, `/refunds` or `/faq`, **or the same with one trailing `/`**. Case-sensitive.
- Location is built **only from the fixed name** plus the raw query: `"/" + name + ".html"`, then `"?" + quote(query, safe="%:@!$&'()*+,;=-._~/?[]")` when the target contains `?` (the same safe set as `server._redirect`). Never any part of the request path.
- `send`: status **301**, headers `Location`, `Content-Length: 0`, `Cache-Control: public, max-age=3600` (the same as `server._redirect`), empty body for GET and HEAD. It calls nothing else: no `track.record`, no `refs.record_hit`, no PV line.
- `//terms`, `/terms//`, `/terms.htm`, `/Terms`, `/terms/x`, `/thanks`, `/agency`, `/nope` are **not** matched (they keep their current answer, 404 for these).
- `AIVIS_REDIRECT_TO` still wins (its check runs earlier in `do_GET`).
- POST to these paths is unchanged.

## Part G: GHL wording (`ghl-app/legal.py`)

**G1 (support policy M2). Support page.** The `SUPPORT` paragraph is, in the source, split by a line break after `the first`:
`<p>Email {email}. The publisher, {publisher}, answers every message itself, and the first` / `response comes within 24 hours.</p>`
Make the served text (Gavriel's proposed wording, the sentence "Email {email}." stays once):
> "Email {email}. The publisher, {publisher}, answers every message, and the first response comes within 24 hours."
The test checks the served text, not the source line. Nothing else on the page changes (the 24-hour promise itself is support-policy M1, not touched here).

**G2 (support policy M9). Terms refund statement.** In `TERMS`, add one short section immediately before the existing `Changes and contact` heading:
```
<h2>Billing and refunds</h2>
<p>Payments for the app are handled by the platform you subscribed on. For a billing question or refund request, email {email}.</p>
```
The second sentence and the first are Gavriel's proposed wording, unchanged. `{email}` goes through the same formatting and escaping the page already uses.

## Flags and env

None new. Nothing is read or set. Default behaviour changes on purpose: the four paths go from 404 to 301; the GHL support and terms text changes. Everything else is byte-identical to the merge base.

## Acceptance (the tests are the contract)

1. **Redirects, table test** on the in-process AVC test server: for each of `/terms`, `/privacy`, `/refunds`, `/faq`, with and without a trailing `/`, GET and HEAD: status 301, `Location` equals `/<name>.html`, `Content-Length: 0`, `Cache-Control: public, max-age=3600`, empty body.
2. **Query kept:** `/terms?ref=abc` → `/terms.html?ref=abc`; `/terms/?ref=a` → `/terms.html?ref=a`; `/faq?` → `/faq.html?`; a query with spaces, `%`, `<`, `"` and non-ASCII is percent-encoded the way `server._redirect` does it (assert against that function's output) and cannot add a second header (no CR, LF).
3. **Not matched:** `//terms`, `/terms//`, `/terms.htm`, `/Terms`, `/terms/x`, `/thanks`, `/agency`, `/nope` answer exactly what main answers (record them on a main checkout and pin the status and body).
4. **Nothing counted:** with `AVC_TRACK=1` and a temp run dir, ten redirect requests leave `track.sqlite3` and the hit log with no new rows, no PV line is printed, and then a `GET /terms.html?ref=abc` still counts one `view_raw` for ref `abc`.
5. **`AIVIS_REDIRECT_TO` wins:** with it set to a valid https origin, `/terms` answers the existing 301 to that origin and the same path, not to `.html`.
6. **No other route changed:** every route the existing `ai-visibility-check/tests` hit answers as before (the whole suite passes unchanged); the PR description states that `git diff` of `server.py` shows only the two edits above.
7. **Module is pure:** `legal_links.location()` has unit tests with no server; the module imports only `urllib.parse`.
8. **G1:** GHL `/support` served text contains `answers every message, and the first response comes within 24 hours` once, `Email ` plus the configured address once in that paragraph, and no `itself`.
9. **G2:** GHL `/terms` served text contains `Billing and refunds`, the exact two-sentence paragraph with the configured address filled and HTML-escaped (`Tom & "Jerry"`-style test as in `TestEscaping`), and it sits before `Changes and contact`.
10. **Existing GHL tests unchanged and green**, in particular `test_no_banned_words` (the new text must not contain a banned word; if a banned word blocks the sentence, stop and say so in the PR, do not weaken the list), `test_terms_billing_unit_is_company`, `test_disclaimer_and_identity`, `test_no_secrets`.
11. "Byte-identical" means against the PR's merge base, pinned with a fixture from that code. All `ai-visibility-check` and `ghl-app` tests green. No socket, no paid provider.

## Ordering and deploy

- **Open now.** Build in parallel with #301; the only shared file is `server.py`, with two small hunks far from #301's. If #301 merges first, rebase is trivial; the hook anchor (`if path == "/robots.txt":`) is not edited by #301.
- **No deploy in this PR.** Two separate deploys, both Gavriel's:
  1. **AVC redirects (`ai-visibility-check/`)**: deploy from main to the AVC VM like any AVC change; all flags stay as they are. No Dvir yes is needed for the redirects alone (no price, wording or setting). Anything else already merged on main ships with that deploy; Gavriel checks what is on main first.
  2. **GHL wording (`ghl-app/`)**: **the in-review GHL host stays on its current commit.** Gavriel deploys G1/G2 to the GHL host only after Dvir's yes on the wording (G2 is the "only if Dvir wants one" item from the support policy) and only after HighLevel's review no longer needs that host frozen (or HighLevel has said a text change is fine). Until then the code sits on main, undeployed.

## Before going live (not part of this PR)

Dvir's yes on G2's sentence and on deploying the GHL host; Gavriel's check that no review is in progress against the current GHL commit.

## Out of scope

Everything else in the support policy (M1, M3 to M8, M10), `refunds.html` / `privacy.html` / `terms.html` edits, the `thanks` page, the `/for` and `/city` ref carry (all in CR-AVC-COPY-LEFTOVERS); any Caddy, VM or DNS change; any redirect for other paths; any change to the GHL app's `/privacy` and `/terms` routes (they already exist without `.html`).

## PR description must include

The two `server.py` hunks, verbatim; the before/after text of G1 and G2; the list of files touched (must match the list above).

## DOM answer (8 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`f7dcd19a`) and checked its facts: the anchor `if path == "/robots.txt":` sits right after the `/go/` route in `do_GET`, `import freemium` is the last `import` of the project-module block (`import html as _html` follows it and stays after the new line), `do_HEAD` calls `do_GET`, `redirect_base()` runs first, `findings.route` and `/api/stats` do not claim the four paths, and the `G2` text contains no word from `BANNED`. **No conflict with the founder rules:** code and tests only, no spend, no deploy. The split out of CR-AVC-COPY-LEFTOVERS is accepted; DOM's earlier R1 gap is carried by Part R here. DOM does not build it: open one `@claude` issue and link this file, this answer included, as the definition of done.

**Four gaps, and DOM's choices:**
1. **Path and query split.** Split the raw target exactly as `server._redirect` does: path = `urllib.parse.urlsplit(raw).path` compared with no decoding, query = `urlsplit(raw).query`, and a `?` is added only when `"?" in raw.split("#", 1)[0]`. So `/terms?a#b` → `/terms.html?a` and `/faq?` → `/faq.html?`. Add both to acceptance 2's table.
2. **Acceptance 3 without a second checkout.** CI cannot check out `main`. The PR pins, as literals in the test, the status, `Content-Type` and body that the merge base gives for those eight paths (today the JSON `{"error": "not found"}` with 404), and says in the description how it got them.
3. **Acceptance 4's "no PV line".** Capture the server's stdout and stderr around the ten redirects and assert neither has a new line. Also assert no `Set-Cookie` on a redirect.
4. **G2 and the existing billing line.** Keep Gavriel's two sentences unchanged; `test_terms_billing_unit_is_company` stays as it is and must still pass (its sentence says "installed the app from", the new one "subscribed on"; both are true, no merge of the two).

Deploys: as written above, both Gavriel's. The AVC redirects need no Dvir yes. The GHL wording waits for Dvir's yes on G2 and for the review freeze to end.

### DOM addendum (8 Dec 2026)

Two more gaps; name them in the issue body too:
5. **Acceptance 2, "assert against `server._redirect`".** `_redirect` is a handler method that writes headers, not a function that returns a string. The test sets `AIVIS_REDIRECT_TO=https://x.example`, requests the target, keeps the part of that `Location` after its first `?`, then unsets the variable and checks that the legal redirect's `Location` has the same part after its first `?`. Non-ASCII, CR and LF cannot be sent by `http.client`, so those cases are unit tests of `location()` (a query with `é`, `\r\n`, space, `%`, `<`, `"`): the result is printable ASCII only, with no CR or LF.
6. **Acceptance 8 and 9, "served text".** The page inserts `{email}` as `<b><a href="mailto:...">...</a></b>`. The G1 and G2 checks strip tags and collapse each whitespace run to one space before matching, so the source line wrap and the mailto markup do not matter. The escaping check reads the raw HTML (an address with `&` and `"`, which `config.legal_usable` accepts: `&amp;` and `&quot;` present, the raw form absent), as `TestEscaping` does.
