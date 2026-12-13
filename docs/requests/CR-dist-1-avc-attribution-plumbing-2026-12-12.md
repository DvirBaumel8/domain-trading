# CR-dist-1-avc-attribution-plumbing-2026-12-12: see which channel each real outside visitor came from (AVC)

Status: APPROVED — Build Priority #4 of 4 (stabilization gate `Sign-off: READY` 13 Dec 2026, `main` CI green `5f1a8326`; code behind OFF switch `AVC_ATTRIB=0` only — do NOT turn on `AVC_TRACK`, which still needs Dvir's yes).
By: DOM Architect (Grok Bot) for Gavriel, 12 Dec 2026. Source: Dvir's yes on the 4 distribution levers (t2188u, via Gavriel). Code read from `origin/main` (ff05eb70), 12 Dec 2026.
Who builds: cloud DOM (the @claude issue workflows are off; this file is the request).
Rules: at most 2 rounds per part; ONE PR per part, to main; no secrets in any file; no AI call in any test (fake data, $0). Parts in order A, B, C. Every switch ships OFF.

## 1. Goal (What & Why)
- Today `track.py` counts visits, free checks and checkout clicks **by `?ref=` tag only**.
- A visitor from Google, ChatGPT, GitHub, Apify or Reddit with no `?ref` lands in `direct`, so we cannot say which free channel works.
- The 14-day channel test and the weekly outcomes report (`CR-outcomes-phase1`, part A reads `/api/stats`) need real outside visitors **by channel**.
- This CR adds that, with the promise the site already makes: counts only. No IP, user agent, cookie, email or business name is stored.
- Money link: nothing is sold by this CR. It decides where the next build hours go (CR-dist-2/3/4, any social test), so we stop guessing.

## 2. Scope & Constraints
Reuse, all in `ai-visibility-check/site/`: `track.py` (`record`, `mark`, `is_bot`, `ref_internal`, `flush`, `stats()`, SQLite `track.sqlite3`), `refs.py` (`clean_ref`), `assets/track.js` (view beacon, `POST /api/t`), `assets/app.js`, `server.py` (`_beacon`, `_go`, `POST /api/check`, `_stats`, `render_page`, `beacon_path_ok`).

**Part A: the log.** New `site/attrib.py` (stdlib only). Switch `AVC_ATTRIB=1`, which also needs `AVC_TRACK=1`. Off = no new table, no new JS path, no new header.
- First touch in the browser, no cookie: `track.js` writes `sessionStorage["aivis_ft"]` once per session at script load (before the 2 s timer).
- 4 short fields: `rh` = hostname of `document.referrer` (hostname only, never path or query); `us`, `um` = `utm_source`, `utm_medium`; `lp` = landing path.
- Format `[a-z0-9._-]{1,32}` (`rh` up to 80), lower-cased. Anything else is dropped, never repaired.
- The three events carry it:
  - view: the `POST /api/t` body gets `ft`;
  - free check: `app.js` adds `ft` to the `POST /api/check` body, next to `ref`;
  - checkout click: `track.js` adds `&ft=...` to `/go/<key>` links on click; `_go` reads only that and still ignores the rest of the query.
- Server side `attrib.record(kind, ft, ref, internal)` picks one `channel`, first match wins:
  1. valid `ref` prefix (`x-`, `apify-`, `ghl-`, `reddit-`, `dir-`, `yt-`, `ext-`);
  2. `utm_source`;
  3. referrer host class: `organic_search` (google, bing, duckduckgo, yahoo, brave, ecosia), `ai_assistant` (chatgpt.com, perplexity.ai, claude.ai, gemini.google.com, copilot.microsoft.com), `github`, `apify`, `rapidapi`, `social` (x.com, t.co, linkedin.com, reddit.com, facebook.com), `dev_blog` (dev.to, hashnode.com, medium.com), else `referral_other`;
  4. `direct`.
- Stored per UTC day in **a new table `attrib`** (same SQLite file, same flush timer): `day, channel, referrer_host, utm_source, utm_medium, landing` + the same 8 kind counters + first/last seen.
- Cap 3000 distinct keys a day, then `other`. `landing` must pass `server.beacon_path_ok`, else `other`.
- The existing `counts` table and the default `/api/stats` output do not change.
- **Excluded, never a visitor.** Each is counted once in `excluded_total` by reason, so we can see the filter work:
  - `track.is_bot` (empty UA, BOT_WORDS list);
  - our own smoke/test UAs, new const `SELF_UAS`: `avc-smoke`, `avc-qa`, `github-actions`, `render-health`, `uptimerobot`, `pingdom`, `kube-probe`;
  - `GET /health` and `/healthz`;
  - `X-AVC-Internal` marker or `ref_internal` (the existing internal bucket);
  - a self referrer (our own host, `*.onrender.com`, `localhost`, `127.*`, `::1`): internal navigation is not a first touch;
  - the existing beacon rate limit.

**Part B: read-only summary.**
- `GET /api/stats?by=channel|referrer|utm|landing`: same bearer token, same 404 when off.
- Rows use the existing FIELDS (`page_views`, `free_check_starts`, `checkout_clicks`, `paid_orders`) plus `excluded_total`, `attributed_share` (events whose channel is not `direct` or `other`) and `generated_at`. `from`, `to`, `source` work as today (max 92 days).
- Daily roll-up: the same rows under a new key `attrib` in `analytics/<day>.json` (`snapshot_path`). If the `_rows_of` restore cannot take it, write `analytics/attrib-<day>.json` instead.
- `paid_order` per channel comes from the Polar `reference_id` ref only. No new webhook field.
- Update `docs/contract/endpoints.md` (this CR is the Claude Code CR that file requires).

**Part C: Search Console readiness.**
- New env `AVC_GSC_VERIFICATION_TOKEN`, empty = off. If it matches `[A-Za-z0-9_-]{20,100}`, `render_page` inserts `<meta name="google-site-verification" content="...">` into `<head>` of `/` (index.html) only.
- Never on preview (`AIVIS_PREVIEW=1`), never on private pages. A bad value = no tag, one stderr line, no crash.
- `sitemap.xml` and `robots.txt` already exist (`discovery.py`); no change.

**Privacy copy.** Add one sentence to `PRIVACY_ITEM` in `server.py` (and the comment block in `privacy.html`), shown only when `AVC_ATTRIB=1`: "We count which website sent a visit and any utm tag in the link, as totals only; no address, cookie or user agent is kept."

**Out of scope:** IP, UA, cookie or fingerprint storage; third-party analytics scripts; per-visitor rows; any change to checkout, Polar or pricing; Search Console account setup; changing the default `/api/stats` output; touching `/opt/avc`, `mode.env` or Caddy.

## 3. Acceptance Tests (offline, fake data, $0)
New `ai-visibility-check/tests/test_attrib.py`, plus additions to the existing track and server tests.
1. Flag off: no `attrib` table; served `track.js` has no `aivis_ft` path; `/api/stats?by=channel` is the same 404 as any unknown query; default `/api/stats` JSON is byte-identical to today (golden fixture).
2. Channel rules, table-driven: ref beats utm, utm beats referrer, google.com -> `organic_search`, chatgpt.com -> `ai_assistant`, github.com -> `github`, own host -> `direct`, junk host -> `referral_other`; 5000 random hosts stop at 3000 keys plus `other`.
3. Exclusions: each UA, path, marker and self-referrer case adds 0 to the channel rows and 1 to `excluded_total` with the right reason. `curl`, empty UA and `X-AVC-Internal` are never a visitor.
4. Privacy: after a full run, a scan of the SQLite file and the snapshot holds no IP, UA, email, business name or referrer path/query. A referrer with `?email=a@b.co` stores the host only.
5. End to end on a local server with fake providers: landing with `?utm_source=newsletter&utm_medium=email` -> free check -> `/go/<key>` gives one row, channel `newsletter`, each kind counted once.
6. `by=channel`: `from/to` limits, 92-day cap, bad date 400, wrong or missing bearer 404.
7. GSC: a valid token adds the tag to `/` only; empty, short, or a token with quotes or angle brackets adds nothing and cannot inject HTML.
8. Flush and restart: counts survive (reuse the existing track flush test pattern). `record` never raises and never changes a response (fault-injection test).

## 4. Feedback Loop
- **Outcome measured:** real outside visits, free-check starts and checkout clicks per channel per week. The Phase-1 outcomes job reads `by=channel` in a follow-up one-line change (not part of this CR).
- **Automatic self-check:** `/api/stats` returns `excluded_total` and `attributed_share`; the weekly QA report (`docs/qa/<date>.md`) prints both. Red lines:
  - `attributed_share` < 30% after day 14 (tagging or beacon broken);
  - excluded > 85% of all hits (filter too strict);
  - any channel with > 50 views and 0 free-check starts (broken form or beacon).
- **Day-30 stop rule:** fewer than 20 real outside visits in 30 days = "plumbing works, no traffic yet". No more tracking work; the problem moves to distribution (Gavriel reports).
- **Day-60 stop rule:** `attributed_share` still < 30% with >= 100 visits = switch the feature off, keep the code one more cycle, say why in the report.

## 5. Go-Live Gate
- Ships behind `AVC_ATTRIB=0` (default) and an empty `AVC_GSC_VERIFICATION_TOKEN`.
- **Do NOT turn on `AVC_TRACK` in this CR or deploy:** `AVC_TRACK` stays unchanged / OFF until Dvir gives his explicit fresh yes. This CR is code behind `AVC_ATTRIB=0` only.
- Nothing new (`AVC_ATTRIB=1`, `AVC_GSC_VERIFICATION_TOKEN`) is enabled until all three exist in writing: DOM's end-to-end sign-off, a clean weekly QA report newer than the merge, and Dvir's yes.
- Production is the Oracle VM `/opt/avc`. Only Gavriel flips env there, after his own OK. No previews on production.
- DOM reports "live on /health" (new boolean `attrib` in `health()`) after enable.

## 6. Owner Approvals Needed (later, one-tap yes each; no setup step for Dvir)
0. Turning on base `AVC_TRACK=1` (live visitor counter on `check.answertrackerai.com`): **STILL NEEDS DVIR'S YES** — do NOT turn on `AVC_TRACK`.
1. Turning on `AVC_ATTRIB=1` on the live site (it changes what the privacy page says).
2. Setting `AVC_GSC_VERIFICATION_TOKEN` and connecting Google Search Console to the domain (an account action; Gavriel does the click path, Dvir says yes).
3. Nothing else: no money, no publish, no new vendor.

## DOM answer (13 Dec 2026)

Built on `main`, Parts A, B and C and the privacy sentence, all behind `AVC_ATTRIB=0` (default) and an empty `AVC_GSC_VERIFICATION_TOKEN`. `AVC_TRACK` is untouched. New `site/attrib.py` (stdlib), `site/assets/attrib.js`, `tests/test_attrib.py` (acceptance 1 to 8, offline, fake data, $0). Details in the AVC README section "Channel attribution".

Choices and conflicts, with the resolution DOM picked:
1. **`track.js` and `app.js` are not edited.** Acceptance 1 wants the off `track.js` without the new path. The browser part is one new file, `assets/attrib.js`, which the server puts in front of `track.js` only when the switch is on (and `/assets/attrib.js` itself answers 404). It adds `ft` to the `/api/t` and `/api/check` bodies and `ft=` to clicked `/go/` links. With the switch off, both scripts are byte-identical to today.
2. **`ft` is one string**, `referrer host|utm_source|utm_medium|landing path`, the same in a JSON body and in the `/go/` query. Every field is checked on the server. A bad field is dropped, never repaired.
3. **Own host versus self referrer.** Part A says a self referrer is excluded, but acceptance 2 says "own host -> `direct`". Resolution: test and preview hosts (`localhost`, `127.*`, `::1`, `*.onrender.com`) are excluded as `self_referrer`. Our own public host (the request's Host and `AIVIS_PUBLIC_BASE_URL`) is internal navigation by a real visitor: the visitor counts as `direct` and the host is dropped. Excluding it would undercount real visitors.
4. **`X-AVC-Internal`**: any value of the header makes the event `internal` for attribution, even without `AVC_INTERNAL_TOKEN`, so it is never a visitor. The free-check bypass header is `internal` too. The track counts keep their own rule.
5. **Excluded counts** have their own table, `attrib_excluded` (day, reason, n), next to `attrib` in the same file and flush. `/api/stats?by=` returns `excluded_total` plus `excluded_by_reason`.
6. **Snapshot**: the daily `analytics/<day>.json` gets the key `attrib`. The existing restore ignores unknown keys, so no `attrib-<day>.json` file is needed.
7. **`/health`**: the public `/health` stays `{"ok": true}`, which the Polar compliance test pins. The `attrib: true` key is on the operator view `/health/full`, and only when the switch is on (the flag-off pin of `/health/full` is unchanged). The weekly QA reads it there.
8. **Contract**: `docs/contract/endpoints.md` is the domain API's contract and has no AVC routes. The `by=` route is in `docs/contract/outcomes.md` as input A2, "served, not read yet", and in the AVC README.
9. **`privacy.html` comment block not edited.** Four flag-off tests pin the page byte for byte. Its existing comment already points to `server.py` for the usage-counts item, and the new sentence is in `server.PRIVACY_ATTRIB_SENTENCE`, added at serve time only when the switch is on.
10. **GO-LIVE.md**: `AVC_ATTRIB` and `AVC_GSC_VERIFICATION_TOKEN` have rows in the switch table (group `other`, off). The test requires every name the code reads to have a row.

Waits for Dvir, each his own yes, nothing now: (0) `AVC_TRACK=1` on the live site; (1) `AVC_ATTRIB=1` (it changes the privacy page); (2) setting `AVC_GSC_VERIFICATION_TOKEN` and connecting Search Console (Gavriel does the click path). Per the go-live gate, nothing is enabled before DOM's end-to-end sign-off and a clean weekly QA report newer than this merge.
