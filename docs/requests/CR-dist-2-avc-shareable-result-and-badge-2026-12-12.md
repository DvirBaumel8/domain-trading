# CR-dist-2-avc-shareable-result-and-badge-2026-12-12: opt-in public result link and embeddable badge on the free AVC check

Status: APPROVED — Build Priority #1 of 2 (stabilization gate `Sign-off: READY` 13 Dec 2026, `CR-dist-1` merged `fb68b1ee`; ships behind OFF switch `AVC_SHARE=0`, no deploy/publish, $0 AI spend).
By: DOM Architect (Grok Bot) for Gavriel, 12 Dec 2026. Source: Dvir's yes on the 4 distribution levers (t2188u). Code read from `origin/main` (ff05eb70), 12 Dec 2026.
Who builds: cloud DOM. Rules: at most 2 rounds per part; ONE PR per part, to main; no secrets in files; no AI call in any test (fake providers, $0). Parts A, B, C in order. Every switch ships OFF.

## 1. Goal (What & Why)
- A business owner who sees a good free result has no way to show it. A shareable page plus a small badge turns each happy free check into a link back to us from a real outside site.
- Today a free result is private by design: `/free/FREE-<id>` (`server.py`) is served `private=True`, noindex, no-store, behind `_token_gate`, and holds only "named in X of Y answers". The business name is never stored with it.
- We keep that default. Sharing is a **separate, opt-in record** the visitor creates on purpose. It is the only place a business name becomes public.
- Money link: no direct sale. It buys free backlinks and shares. Success is measured as attributed free-check starts (CR-dist-1), not likes.

## 2. Scope & Constraints
Reuse: `server.py` (`JOBS`, `JOB_META`, `finish_job`, `free_job`, `instant`, `Store`, `client_ip`, `_send`, `maintenance_tick`), `assets/app.js` (the `status === "done"` block), `freemium.py` (public/teaser fields), `cities.py` and `answer_index.py` (svg and page patterns), `track.py` and CR-dist-1 `attrib.py`.
Route names: **`/s/<id>` and `/s/<id>/badge.svg`**. Not `/r/` (that is the private paid-report route, `/r/<token>` and `.pdf`) and not `/free/`.

**Part A: opt-in share record. Switch `AVC_SHARE=1`, default off (off = routes return the same 404 as any unknown path, no button).**
- In memory only, when a free check ends `done` (not partial, not unavailable), keep `PUBLIC[job] = {business, city, niche_label, named_in, answers, method, data_date}` with the same lifetime as the job (`JOB_KEEP_SECONDS`). Never the answers, names of other businesses, citations, suggestions, or the ref.
- `app.js` shows, only for `done` and `named_in >= 1`, an unticked box and a button: "Create a public link to this result. It shows your business name, city and this result, nothing else." (A "not named" result is not shareable: a public negative statement about a business that may not be the sharer is not worth the risk.)
- `POST /api/share` body `{id, confirm: true}` (`MAX_BODY` form limit). Checks: switch on, job alive, status done, `named_in >= 1`, `confirm` literally true, per-address limit 5 a day (memory only), global cap `AVC_SHARE_MAX` (default 500 records), business text `[A-Za-z0-9 .,&'-]{2,80}` and not on `site/data/share-deny.txt` (Risk & Review writes the list).
- Stores `shares/<id>.json` in the private store (`Store().put`): `id` (`secrets.token_urlsafe(8)`, 11 chars), `business`, `city`, `niche_label`, `named_in`, `answers`, `method`, `data_date`, `created`, `delete_sha256`. **Never stored:** email, IP, headers, ref, lead path, order or Polar data, the raw token.
- Response: `{url, badge_html, badge_md, delete_token}`. The delete token is shown once, here only.
- Removal: `DELETE /api/share/<id>` with `Authorization: Bearer <delete_token>` (constant-time compare of the hash), or the stats bearer for the operator. Records also expire after `AVC_SHARE_TTL_DAYS` (default 90): the page returns 410, `maintenance_tick` purges.

**Part B: public page and badge.**
- `GET /s/<id>`: fixed template, every value HTML-escaped. Text: "{business}, {city}: named in {n} of {m} AI answers to local {niche_label} questions on {data_date}. {method note}. AI output, not verified, and not an endorsement. Check your own business free." CTA link `/?utm_source=shared_result&utm_medium=page`. Footer: a remove-request line with `{{SUPPORT_EMAIL}}`.
- Headers: `X-Robots-Tag: noindex, nofollow` (switch `AVC_SHARE_INDEX=1` would lift it, not built now), `Cache-Control: public, max-age=300`, `Referrer-Policy: strict-origin-when-cross-origin`. Never in `sitemap.xml`; `robots.txt` unchanged.
- The method note reuses `FREE_NOTES`: Gemini is memory only, no live search. No claim of a "score out of 100": today's free result is "named in X of Y", so the badge says that. Label stays "AI Visibility Score — AnswerTrackerAI".
- `GET /s/<id>/badge.svg`: self-hosted SVG, fixed size (about 260x28), built from fixed text and two integers. **No business name in the badge.** Headers: `Content-Type: image/svg+xml`, `Cache-Control: public, max-age=3600`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'`. Unknown or expired id: 404/410, never a generic badge with fake numbers.
- Copy-paste HTML: `<a href="https://check.answertrackerai.com/?utm_source=badge&utm_medium=embed"><img src="https://check.answertrackerai.com/s/<id>/badge.svg" alt="AI Visibility Score — AnswerTrackerAI: named in 3 of 5 AI answers" width="260" height="28"></a>`. Markdown: the same as `[![alt](img)](link)`. Anchor text is the brand only (no keyword-stuffed link text).
- Update the privacy page (`PRIVACY_ITEM` pattern) and `terms.html`: a public link shows the business name and result until removed or 90 days; how to remove.

**Part C: counting (needs CR-dist-1 `attrib.py`).** New kinds, non-bot only (`track.is_bot`): `share_create`, `share_view`, `badge_load`. Badge click-through = a landing with `utm_medium=embed` (CR-dist-1 channel `badge`). From the badge request `Referer` keep the **host only**, as a daily count of distinct embedding hosts (cap 500, then `other`).
**Out of scope:** indexable shared pages, images with business names, an account system, email or social posting, any "score" the engine does not compute, a dofollow/nofollow policy for backlinks (we only supply the link), a public gallery.

## 3. Acceptance Tests (offline, fake providers, $0)
New `ai-visibility-check/tests/test_share.py`.
1. Flag off: `/api/share`, `/s/x`, `/s/x/badge.svg` are the same 404 as an unknown path; `app.js` served has no share button code; `health()` shows `share:false`.
2. Gate: partial, failed, unavailable, expired job, `named_in == 0`, missing/false `confirm`, 6th request from one address, cap reached, deny-listed or bad-charset business all return the right 4xx and write nothing.
3. Privacy contract: the stored JSON has exactly the 10 fields above. A scan of the record, the page, the SVG and every response header finds no email, IP, `ref`, lead path, token, other business name, citation URL or order id. The raw delete token is nowhere on disk.
4. Escaping: business `<script>`, `"onload=` and `</svg>` cannot reach the page (rejected by charset, and escaped if it ever passes). SVG output is well-formed XML for the maximum-length input.
5. Headers on page and badge match section 2 exactly (noindex, cache, nosniff, CSP); page is absent from `sitemap.xml`.
6. Delete: right token removes, wrong token 404 (compare is constant-time); operator bearer removes; TTL expiry gives 410 and the purge removes the file.
7. Counting: a bot UA loading the badge adds 0; a normal UA adds 1 `badge_load` and 1 embedding host; a landing with `utm_medium=embed` shows channel `badge` in CR-dist-1 rows.
8. Snippets: the generated HTML and Markdown parse, contain the exact UTM link, the alt text, and no business name.

## 4. Feedback Loop
- **Measured, weekly, in `docs/qa/<date>.md` and the outcomes report:** shares created / free checks done (share rate), `share_view`, `badge_load`, distinct embedding hosts, badge clicks, and free-check starts attributed to channels `badge` and `shared_result`.
- Badge loads are an upper bound (no visitor identity); clicks and attributed starts are the real signal. The report says so.
- Red line: any record found with a field outside the 10, or a deny-list hit on a live record, fails the QA check.
- **Day-30 stop rule:** fewer than 3 shares created from 50 or more real free-check completions = the idea does not pull; hide the button (switch off) and stop work.
- **Day-60 stop rule:** 0 attributed free-check starts from `badge` and `shared_result` combined = remove badge and share routes, keep the code archived, report why.

## 5. Go-Live Gate
- Ships behind `AVC_SHARE=0` (default). Not enabled until written end-to-end sign-off from DOM, a clean weekly QA report newer than the merge, **Risk & Review's written OK on the public-name page and deny list**, and Dvir's yes.
- Production is the Oracle VM `/opt/avc`; only Gavriel changes env there, after his OK.
- DOM reports "live on /health" with `share:true` after enable.

## 6. Owner Approvals Needed (later; no setup step for Dvir)
1. Dvir's one-tap yes to turn `AVC_SHARE=1` on the live site (a visitor-chosen business name becomes public).
2. Dvir's yes on the new privacy and terms sentences.
3. Any outreach that asks people to embed the badge is a separate send and needs its own yes. No money, no new account.

## DOM answer (13 Dec 2026)

Built on `main`, Parts A, B and C in one commit, all behind `AVC_SHARE=0` (default). Nothing deployed, $0, no AI call in any test. New `site/share.py` (stdlib), `site/assets/share.js`, `site/data/share-deny.txt` (empty, for Risk & Review), `tests/test_share.py` (acceptance 1 to 8 plus the `free_job` hand-off, 20 tests, offline). Details in the AVC README section "Shareable result and badge"; switch rows in `deploy/GO-LIVE.md`; counts route in `docs/contract/outcomes.md` (A3).

Choices and conflicts, with the resolution DOM picked:
1. **One commit to `main`, not one PR per part.** CLAUDE.md: DOM works on `main` with no branches. Same as CR-dist-1.
2. **`/health/full` has no `share` key when off** (acceptance 1 says `share:false`). The flag-off pin of the operator view (`test_accuracy_flagoff`) must stay byte-equal to `main`, so DOM follows the CR-dist-1 pattern: the key `share: true` appears only when on. The public `/health` stays `{"ok": true}`.
3. **`app.js` is not edited.** The box lives in `assets/share.js`, appended to `app.js` by the server only when on (after the freemium gate when that is on too); `/assets/share.js` alone is always 404. It reads the check through `/api/check/<id>` and shows the box only for `done` with `named_in >= 1`.
4. **Refusal codes:** 400 confirm missing or not JSON `true`; 404 job gone, partial, failed or unavailable (no public fields are ever kept for those); 409 a done job with `named_in == 0`; 422 business or city outside the charset, or a deny-list hit; 429 the 6th share a day from one address, or the global cap.
5. **City also has to match the charset**, because it is shown publicly too. **Deny list match** is case-insensitive "the business contains the line", so Risk & Review can block a word as well as a full name.
6. **Badge text:** the full label "AI Visibility Score — AnswerTrackerAI" on the left and "named in X of Y" on the right, squeezed into 260x28 with SVG `textLength`. No business name, no score out of 100.
7. **Counts need `AVC_TRACK=1`** (they are usage counts) and are kept in table `share_counts` of `track.sqlite3`, written per event (low volume). Read with `GET /api/stats?by=share`. A badge click is a landing with `utm_source=badge` (CR-dist-1 channel `badge`); the shared page's CTA gives channel `shared_result`.
8. **Snippet host:** fixed `https://check.answertrackerai.com`, as the CR says.

Go-live (unchanged from section 5): Risk & Review's written OK on the page text and deny list, a clean weekly QA newer than this commit, Dvir's yes on `AVC_SHARE=1` and on the new privacy and terms sentences; then Gavriel sets the env on the VM.
