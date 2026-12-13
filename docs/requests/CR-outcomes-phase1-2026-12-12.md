Status: open

# CR-outcomes-phase1-2026-12-12: Phase 1 of the self-improvement loop, a weekly outcomes report on the `outcomes` data branch (CR-OUTCOMES-P1)

Status: asked for by Dvir's company principle of 12 Dec 2026 (every service, test, monitor and process needs an automatic feedback loop that measures real outcomes), planned in the Architect audit, and cleared by DOM in "DOM answer (12 Dec 2026)" of `docs/requests/answers/self-improvement-and-x-turnaround-2026-12-12.md` (7 points, all obeyed below). **Code, tests, fixtures and a staged workflow copy only. No deploy. No AI spend anywhere (no model call in the job, the report or any test). No buy, bid, offer, price, setting, flag or env value is set or changed by this CR. No new account, no paid API tier.**

Who: DOM Architect, via Gavriel. Builds on main. Rules for the whole CR: **at most 2 rounds**, ONE PR per issue to main, never push to main, no secrets in any file, no request branch (work is on `main`; the report goes only to the `outcomes` data branch). Tell Gavriel when the PR merges; no ship dates. The issue may open in parallel with R1 PR 3 because this CR adds new files only.

## What is built (five lines)

A weekly job (staged workflow, DOM installs it) that writes one public report `weekly/<date>.md` plus one data file `weekly/<date>.jsonl` to the `outcomes` branch and nowhere else. It holds (A) per line counts from the existing bearer `/api/stats` (visits, free checks, checkout clicks, paid orders, split by `ref` source, real visitors only), (B) a DOM score-vs-close report (does score-v1's rank predict the final close price, from `shadow-log` and GoDaddy's public closed file), (C) X post metrics at +48 h and +7 d, from X's official free API or else a hand-filled CSV, and (D) one line per service on where people drop off. A `?ref=x-<id>` helper tags every X link so (A) and (C) join on the post id. The Architect reads the report in its weekly run and writes CRs from real items; nothing here changes a decision by itself.

## DOM's seven points, and how this CR obeys each

1. **No request branch.** The job writes `weekly/<date>.md` and `weekly/<date>.jsonl` to the `outcomes` data branch only, the way `shadow-log` and `apify-usage` work. It writes nothing under `docs/requests/` and pushes to no other branch.
2. **The `outcomes` branch is public: counts and public facts only.** Rows follow a fixed schema `outcome/1` (below). No email, IP, business name, GHL location or company id, order id, or customer text. The AVC and GHL numbers come only from the existing bearer `/api/stats` (later a counts-only route, a separate CR); the token is a GitHub Actions secret read from the environment, never printed, never written to a file or log. A **schema test fails the job** if any row has a field outside the schema, a value of the wrong type, a string that looks like an email, an IP, a phone number, an order id, a GHL id or a token, or if the job tries to write outside `weekly/`.
3. **X metrics: official API only, $0.** Public metrics are read only through X's own API on a free tier, the key an env secret (`X_BEARER_TOKEN`, name only). If the free tier does not cover the read (the job gets 401, 402, 403 or a rate-limit that cannot finish), the job records `x_source: "manual"` and does **not** retry, does not scrape, uses no undocumented endpoint and no paid tier. The fallback is a CSV that Gavriel fills by hand at +48 h and +7 d (browser work is his), at `outcomes:x/manual.csv`, same columns as the API rows. Reading that CSV is part of the job.
4. **DOM score-v2 is not in this CR.** `data/score-v1/` is never touched. Part B only *reads*: it joins `shadow-log` rank rows with the final close from GoDaddy's public closed file and reports how well the v1 order predicts the close (rank correlation, hit rate of the top bucket, by week). It never buys, bids or sets anything. A fitted v2 with a walk-forward test is a later CR.
5. **No live benchmarks here.** Everything is mock or recorded fixtures in CI. Any live AI run is a new spend and needs Dvir's own yes naming that run and its budget; this CR has none.
6. **Workflow file.** A `@claude` PR cannot install workflows: the job lives in `ci/outcomes-weekly.yml` (staged copy, with its own `ci/outcomes-README.md`), and DOM installs it in `.github/workflows/`, as with `apify-usage.yml`.
7. **Order and files.** New files only (scripts, staged workflow, fixtures, tests, contract doc) plus the one code-map row. No edit to `server.py`, any AVC route or any other existing file.

## Files this PR may touch (all new, except the one code-map row)

- `src/outcomes/schema.ts`: the `outcome/1` row types and `problems(row)` (allow-list of fields, types, ranges, the forbidden-shape scan). One source of truth for the test and the job.
- `src/outcomes/avc.ts`: reads `/api/stats` with the bearer token from env, maps to rows (A). `src/outcomes/score-close.ts`: part B. `src/outcomes/x.ts`: part C (API reader, CSV reader, `x_source`). `src/outcomes/dropoff.ts`: part D, one line per service, `no data source` where there is none. `src/outcomes/report.ts`: the Markdown and JSONL writers (pure functions of rows). `src/outcomes/xref.ts`: the `x-<id>` tag helper (below).
- `scripts/outcomes-weekly.ts`: the job entry (reads, builds rows, runs `problems` on every row, writes `weekly/<date>.*` into a local folder the workflow then pushes). Run with the same runner as `scripts/prefilter.ts`. `scripts/xref.ts`: `... xref <post-id> <https url>` prints the tagged link, writes nothing.
- `ci/outcomes-weekly.yml` (staged, DOM installs), `ci/outcomes-README.md` (what it needs: the `outcomes` branch, secrets `AVC_STATS_TOKEN`, `AVC_STATS_URL`, `X_BEARER_TOKEN` (optional), permissions `contents: write` limited to the push; actions pinned by SHA like the other workflows; cron weekly; `workflow_dispatch`; concurrency group).
- `tests/outcomes-schema.test.ts`, `tests/outcomes-avc.test.ts`, `tests/outcomes-score-close.test.ts`, `tests/outcomes-x.test.ts`, `tests/outcomes-xref.test.ts`, `tests/outcomes-workflow.test.ts`; fixtures under `tests/fixtures/outcomes/` (fictional data only).
- `docs/contract/outcomes.md`: the `outcome/1` schema, the branch layout, what is never written.
- One row in `docs/internal/code-map.md` (new row; no other line edited), same commit, per CLAUDE.md: `src/outcomes/`, `scripts/outcomes-weekly.ts`, `scripts/xref.ts`, `ci/outcomes-weekly.yml`, `docs/contract/outcomes.md`, `tests/outcomes-*.test.ts`.

Do NOT touch: `ai-visibility-check/` (any file, so no `server.py`, no AVC route, no `track.py`), `src/` files that exist today, `data/` (including `data/score-v1/` and `data/state.json`), `.github/`, `package.json`, `render.yaml`, `ghl-*`, `chrome-ext/`, `apify-actors/`, `docs/requests/`, any existing test. If the job needs a `package.json` script or a dependency, say so in the PR; DOM decides in round 2 and prefers none (use built-in `fetch`).

## The design

**D1. Schema `outcome/1`.** Every JSONL row has exactly: `schema` ("outcome/1"), `week` (ISO date of the Monday), `line` (one of `avc`, `ghl`, `apify`, `domains`, `x`), `metric` (an allow-listed name: `visits`, `free_checks`, `checkout_clicks`, `paid_orders`, `impressions`, `likes`, `reposts`, `replies`, `clicks`, `rank_corr`, `top_bucket_hit`, ...), `ref` (an allow-listed source prefix plus id, or null; `x-<id>` where id is `[0-9]{5,25}`), `window` (`48h`, `7d`, `week`), `value` (finite number, integer for counts), `source` (`stats`, `x_api`, `x_manual`, `shadow_log`, `godaddy_closed`). Nothing else. Counts count **real outside visitors only**: rows flagged internal by the existing rules (`x-test`, `x-deploy`, bots, the team's own scripts) are excluded by `/api/stats` itself; the job does not re-count them and does not request raw rows.
**D2. Part A.** One `GET` to `/api/stats` per query the route already supports; if the route cannot give a number, the report says `no data source`, it does not invent one. A 404 or network error gives one line "stats unreachable" and the job still finishes (never fails the whole report for one source).
**D3. Part B (score vs close).** Inputs: the `shadow-log` rank files and GoDaddy's public closed file (public, the same feed rules as `src/prefilter/feed.ts`). Output per week: names ranked, names with a known close, Spearman rank correlation between v1 rank and close price, hit rate of the top bucket (the share of the top 10 percent by score whose close beat the median close), and the count of names with no close yet. Pure function, fixture-tested, with a "fewer than 30 pairs: say `too few`, no number" rule.
**D4. Part C (X).** Input: the post ids that the Architect or Gavriel list in `outcomes:x/posts.csv` (public post id and post time, nothing else). For each post at about +48 h and +7 d, one read of public metrics through the official API, or the manual CSV row for that post and window. The report states per post the numbers and the `?ref` visits and checkout clicks that arrived with `x-<id>`, so a post is judged by visits and not only likes.
**D5. Part D (drop-off).** Per service one line: entered, interested (free check or checkout click), bought, and the biggest drop with one thing to try; `no data source` when a line has none. Wording is plain and short; the report is read by the Architect, then summarised by Gavriel in Hebrew for Dvir.
**D6. `?ref=x-<id>` tagging.** `xref.ts` builds `<url>?ref=x-<postid>` only for the site hosts the AVC and GHL pages use today (allow-list in the file), refuses any other host, and refuses an id that is not `[0-9]{5,25}`. `x-test` and `x-deploy` stay internal (existing rule; the helper never emits them). It edits no site code: `track._PREFIXES` already has `x-`. Posts written before the id exists use the post time as the join key only in the manual CSV.
**D7. Report shape.** `weekly/<date>.md`: a title, the week, the five parts in order, each a small table of counts, a last "what the Architect should look at" section that lists only numbers that moved by a set rule (a stated threshold, not a feeling). No customer text, no names.

## Acceptance: the tests are the contract

1. **Schema test:** a row with an extra field, a wrong type, a negative or non-finite count, an email, an IP, a 10-digit phone, an order-id shape, a `ghl_`-looking id, a token-shaped string or a business name fails `problems`; the job exits non-zero and writes nothing. A fixture week passes.
2. **Branch test:** the writer refuses any output path outside `weekly/`; the workflow test asserts it pushes only to `outcomes`, only the `weekly/` and `x/` paths, never to `main` or any other branch, and has no write to `docs/requests/`.
3. **No-secret test:** with fake tokens set in env, nothing in stdout, stderr, the report, the JSONL or any thrown message contains them (run the whole job against fixtures and scan).
4. **Stats test:** canned `/api/stats` JSON gives the right rows; 404 and a timeout give one "unreachable" line and a finished report; no raw-row field passes the schema.
5. **Score-vs-close test:** fixture rank and closed files give the exact expected correlation and hit rate; fewer than 30 pairs gives `too few`; the code reads `data/score-v1/` for nothing and a test asserts those bytes unchanged (hash).
6. **X test:** a canned API response gives the rows; 401, 402, 403 and 429 give `x_source: "manual"` with no retry loop and no second host; the manual CSV parses, bad rows are reported and skipped; a test asserts the only host the code contacts is X's official API host.
7. **Ref test:** `xref` tags allowed hosts, refuses others, refuses a bad id, never emits `x-test` or `x-deploy`.
8. **No-AI and no-network test:** every test class uses the NoNetwork guard (the fetch and socket layers throw); the code has no import of any model client; a test greps `src/outcomes/` and `scripts/outcomes-weekly.ts` for model-provider names and fails on a hit.
9. **No-write-outside test:** after the job run, `git status` of the checkout is clean except the output folder; `server.py`, `ai-visibility-check/`, `data/` and `.github/` are byte-identical to main (hash the folders in the test).
10. `ci/outcomes-weekly.yml` parses as YAML, pins actions by SHA, has `permissions` limited, a cron and `workflow_dispatch`, and the secrets appear only as `${{ secrets.NAME }}` in `env`, never in a `run` line or an echo.
11. Existing tests stay green; lint and typecheck as CI.

## Out of scope

Score-v2 and any fitted model (later CR, shadow beside v1); live AI benchmarks (each needs Dvir's own yes); a counts-only route in `server.py` (later CR); installing the workflow (DOM); cutting the X routine or choosing the account's audience (Gavriel's routine and Dvir's decision); any buy, bid, price or setting.

## Owner-side after merge (not built here)

DOM installs `ci/outcomes-weekly.yml` and creates the empty `outcomes` branch. Dvir (or whoever holds the repo settings) adds the GitHub secrets `AVC_STATS_TOKEN`, `AVC_STATS_URL` and, only if the free X tier covers reads, `X_BEARER_TOKEN`; setting a secret is Dvir's action. Gavriel fills `outcomes:x/manual.csv` and `x/posts.csv` by hand when the API is not available. First run by `workflow_dispatch`, then weekly.

## End of CR

## DOM answer (12 Dec 2026)

No conflict with the founder rules once gap 1 holds. DOM checked the facts against `main` and `shadow-log`; they hold, with the corrections below. DOM does not build it: open one `@claude` issue now (it may run beside R1 PR 3), name "DOM answer" at the end of this file in its body, and list the gaps below in it.

**Conflict (founder rule 11) and DOM's pick.** The CR has Gavriel write `x/posts.csv` and `x/manual.csv` on the `outcomes` branch. Bots push only to `docs/requests/`. DOM's pick: the two hand-filled files live on `main` at `docs/requests/outcomes/x-posts.csv` and `docs/requests/outcomes/x-manual.csv` (public post ids, post times and public metrics only). The job **reads** them from its checkout and writes nothing there. The job pushes to `outcomes` only, and only under `weekly/`; the `x/` path is gone from the workflow.

Gaps:

1. **The CSVs** are on `main` as above. The X test reads fixture copies under `tests/fixtures/outcomes/`. The branch test asserts the workflow's push touches `weekly/` only.
2. **Part B needs no GoDaddy download.** `shadow-log` already has `closes/DATE.jsonl` (`domain, source, logged_at, last_price_cents, last_bids, seen_at, final, reason`) next to `shadow/DATE.jsonl` (`score, rank, rank_le40, score_version`). Part B joins the two on `domain`, `source` and the `logged_at` day, uses `final: true` rows only, and counts the rest as "no close yet". The `source` enum drops `godaddy_closed`. The job's only network calls are `/api/stats` and, when a token is set, X's API.
3. **What Part A reads from `/api/stats`.** One `GET ?from=<Mon>&to=<Sun>&group=source` (UTC days, as the route counts them; the report says "UTC"). Only `rows` and `totals` are read. `internal`, `all` and `origins` are never read, and a test feeds them in and asserts nothing from them reaches a row. The field map is `page_views` -> `visits` (never `page_views_raw`), `free_check_starts` -> `free_checks`, `checkout_clicks`, and `paid_orders`.
4. **Only `x-<id>` becomes a `ref`.** The route's `source` values include per-campaign ids such as `email-<10 chars>`, `ghl-...`, `apify-...` and `dir-...`. These are summed into their line, or into `other`, by prefix and are never written as `ref`. A test with an `email-k3m9x2q7ab` source asserts that string is in no output.
5. **No X token, no call.** With `X_BEARER_TOKEN` unset, the job makes no X request and uses `x_source: "manual"`. The allowed hosts are `api.x.com` only (one constant). A test asserts that no other host string appears in `src/outcomes/x.ts`.
6. **The network guard is the existing one.** Vitest already loads `tests/setup/network.ts` for every test file. Use it, and add no new guard and no `msw` handler that passes requests through. Canned responses go through `msw` handlers as in `tests/helpers/`.
7. **`src/outcomes/` is compiled into the Render build** (`tsconfig.build.json` includes `src`). Nothing in the service may import it. A test asserts that `src/main.ts`, `src/app.ts` and `src/http/` have no `outcomes` import. No route is added.
8. **No `package.json` change.** The workflow runs `npm ci` and then `npx tsx scripts/outcomes-weekly.ts`. The workflow test reads the YAML as text, the way `tests/prefilter-workflow.test.ts` does, so no YAML dependency is added.
9. **Cron** at a fixed minute outside 23:45-01:00 UTC (for example Monday 06:40 UTC), with `concurrency` set and no `cancel-in-progress` on the push step. The push uses `git push origin HEAD:outcomes` from a separate worktree, like the `shadow-log` push in `prefilter.yml`.
10. **Schema = allow-lists first.** Every string field is an enum, or `ref` matching `^x-[0-9]{5,25}$`, or `week` matching an ISO date. So there is no free text, and a "business name" fails as a non-enum value. The forbidden-shape scan still runs on each serialised row as a second check.
11. **The code-map row** names the two CSV paths under `docs/requests/outcomes/` as inputs. No other code-map line is edited.

Owner side after merge, unchanged except: X API reads need an X developer app. If none exists today, creating one is a new account and needs Dvir's own yes first, and until then the job runs manual-only. Setting the three secrets is Dvir's action. DOM installs the workflow and creates the empty `outcomes` branch after the merge.
