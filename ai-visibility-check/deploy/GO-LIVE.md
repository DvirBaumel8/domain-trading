# AVC go-live runbook (CR-AVC-GOLIVE)

One checklist per switch group: what Dvir must say yes to, what to check first, the lines to add, how to see it work, the lines to remove, and what a customer sees if it is undone. Gavriel runs it. Code deploys are automatic after a green `avc-tests` on `main` (`.github/workflows/deploy-vm.yml`, Dvir 23 Dec 2026) and never change a switch; DOM never sets a switch.

Every "Roll back" below is tested without a paid run, in `tests/test_golive.py`: the public pages, `/health/full`, the script and `/api/stats` after "on, then off" equal the never-on run, except the data rows written while on (each test names them). The "What a customer in flight sees" text is what the tests pin, not a guess.

Placeholders in this file: `<site>` (the public site address), `<vm>` (the host), `<restart command>` (the one Gavriel uses), `<previous commit id>`, `<container>` (the AVC container name on `<vm>`), `<from Dvir>` (a secret or a stamp Dvir gives; never written in the repo, a chat or a log). No real address, host name, user name, mailbox, token or key is ever written here.

`/health` and `/healthz` are public and answer `{"ok": true}` only (HTTP 200), whatever the switches. The settings view (every key named below) is `GET /health/full`, answered only to a request made on the host itself: the socket peer is loopback and the request carries no proxy header (`X-Forwarded-For`, `Forwarded`, `X-Real-IP`, `X-Forwarded-Host`, `X-Forwarded-Proto`); anything else gets 404. Through `<site>` it is always 404, because Caddy adds `X-Forwarded-For`. `<operator health>` below means, run on `<vm>`:

```
docker exec <container> python3 -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8080/health/full').read().decode())"
```

`/health/full` also shows `git_sha`, the commit the image was built from: build with `docker compose build --build-arg GIT_SHA=$(git -C /opt/avc/repo rev-parse --short HEAD)` (see `deploy/vm/README.md`); without it the value is `"unknown"`. Weekly QA compares it with `origin/main`. Public `/health` never shows it.

The offline checker, run on a copy of the settings file before and after every change:

```
python3 ai-visibility-check/deploy/golive_check.py --env <path of a copy of the settings file>
```

It prints one line per group, for example:

```
G1 FREEMIUM A: off
G2 TRACK-INTERNAL: off
G3 COST-1/COST-2: off
G4 monthly: off
paid runner: off
```

A group is `on` when its first switch is set (G3: when any of `AIVIS_ROUNDS`, `AIVIS_PROMPTS`, `AIVIS_GEMINI_MODE`, `AIVIS_ANSWER_POOL_DIR` is set), `off` when nothing of it is set, and `broken: <reason>` when a value would make the site fail or quietly do something else (a switch set to anything but exactly `1`, a token too short, an invalid number, a name set twice, and more). It prints names only, never a value or a value's length, and exits 1 if any group is broken (2 if the file cannot be read). It reads the file as text: nothing is run or sourced, and it makes no network call.

## Never

- Never a paid smoke run (a real engine call, a real order, a real Polar payment) without Dvir's yes for that run. Every check below uses `/health/full` (on the VM), `curl`, the free lane that is already live, or the stub order path of `scripts/testmode_order.py`.
- Never print, paste or log a secret: no token, key, link id or password in a chat, a ticket, a commit or a log. The checker prints names only; keep it that way.
- Never edit any file under `/opt/avc` except the `mode.env` lines this runbook names, and only Gavriel does that. Never touch the Caddy files or the image file by hand.
- Never set `AIVIS_TEST_MODE` or `AIVIS_PREVIEW` on the production service. The stub order runs on a separate checkout, and the
  customer-like test walk on the separate test instance (`deploy/test-instance/README.md`, `test.check.answertrackerai.com`).
- Never turn on a switch, change a cap, a price, a Polar product or a host setting without Dvir's yes for that switch. Deploying with everything off needs none.
- Never delete data to "undo" a switch. Rows written while a switch was on (counts, leads, subscriptions, orders, pool files, marks) stay; the switch only stops reading and writing more.

## Deploy with everything off

The host runs an 8 Dec build from before #297 (FREEMIUM A), #300 (monthly B1) and #308 (TRACK-INTERNAL). Gavriel deploys the current `main` with every switch below unset. Since the AVC engine moved onto the shared AI client (`libs/py/aicore`), the deploy must first copy `deploy/vm/Dockerfile` to `/opt/avc/Dockerfile` (it adds `COPY repo/libs/py/aicore /app/aicore` and `COPY repo/libs/py/opslog /app/opslog`); the build command stays `docker compose build --build-arg GIT_SHA=...`, and `/opt/avc/repo` must be a full checkout of `main` (it holds `libs/py/aicore` and `libs/py/opslog`). With the old Dockerfile the container exits at start with `No module named 'aicore'` (or `'opslog'`). That spends no money and needs no yes from Dvir; every switch going on later still does.

### The switches

Every `AVC_*` and `AIVIS_*` name the site and the engine read: this table is the one switch registry (`tests/test_golive.py` fails when the code reads a name with no row, or a row names something the code no longer reads). "Default" is what the setting has when it is unset (or the lines are removed). "Status": `live`, `off-planned G<n>` (turned on by that group below) or `off-planned (no group)`, or `config` (a setting that stays as it is on the host). "Go-live": `config`, `live`, or when it can go on. Secrets are named only: they have no example value here. `config` rows: leave as they are on the host; a row that is not set there stays unset.

| Name | Default (unset) | What it does | Status | Owner module | Go-live |
|---|---|---|---|---|---|
| `AVC_TRUSTED_PROXY_HOPS` | unset (1) | how many proxies sit in front of the server: the client address is that many places from the right of `X-Forwarded-For` (1 = the entry the nearest proxy added, 0 = the socket address). Behind Render's edge and a second proxy, set 2 | config | `server.py` | config |
| `AVC_TRUST_CF` | unset | exactly `1`: trust `CF-Connecting-IP` (only when the server is reachable through Cloudflare alone) | config | `server.py` | config |
| `AVC_GIT_SHA` | unset | the deployed commit shown as `git_sha` on `/health/full` only, when the image's `GIT_SHA` build arg is not set; hex only, else `"unknown"`; never on public `/health` | config | `server.py` | config |
| `AVC_SUPPORT_EMAIL` | unset | the support address shown on the site pages and in emails and reports (never kept in the repo); unset: pages say "via the support form" and `/health/full` shows `contact_configured: false` | config | `site_config.py` | config |
| `AVC_BUSINESS_ADDRESS` | unset | the postal address shown in the page footers (never kept in the repo); unset: the footer line is left out | config | `site_config.py` | config |
| `AVC_FREE_CHECK` | unset (paid only) | exactly `1` brings back the free quick check, the free crawler tool and the agencies' free sample. Unset: none is shown, `POST /api/check` answers 410 and calls no AI, and `AVC_TOOLS_CRAWLER_CHECK` has no effect | config | `paid_only.py` | config |
| `AVC_FREEMIUM_UI` | unset | exactly `1`: the free check shows the top 3 names and asks for an email for the rest | off-planned G1 FREEMIUM A | `freemium.py` | with G1, after Dvir's yes (no date yet) |
| `AVC_TRACK` | unset | exactly `1`: usage counts per day and source; needed by G2 | off-planned G2 TRACK-INTERNAL | `track.py` | with G2, after Dvir's yes (no date yet) |
| `AVC_TRACK_INTERNAL` | unset | exactly `1` (with `AVC_TRACK=1`): our own traffic is counted in a separate bucket | off-planned G2 TRACK-INTERNAL | `track.py` | with G2, after Dvir's yes (no date yet) |
| `AVC_INTERNAL_TOKEN` | unset | secret, from Dvir: the marker header value, 24+ chars | off-planned G2 TRACK-INTERNAL | `track.py` | with G2, after Dvir's yes (no date yet) |
| `AVC_TRACK_ORIGIN_KEY` | unset | secret, from Dvir, optional: salts the origin hash, 32+ chars (shorter counts as unset) | off-planned G2 TRACK-INTERNAL | `track.py` | with G2, after Dvir's yes (no date yet) |
| `AVC_INTERNAL_REFS` | unset | comma list of referral ids that count as internal | off-planned G2 TRACK-INTERNAL | `track.py` | with G2, after Dvir's yes (no date yet) |
| `AVC_STATS_TOKEN` | unset | secret: bearer token of `GET /api/stats`, 24+ chars; without it the route answers 404 | config | `track.py` | config |
| `AVC_ATTRIB` | unset | exactly `1` (with `AVC_TRACK=1`): first-touch channel counts (referrer host, utm tags, landing path; totals only) and `GET /api/stats?by=`; adds one privacy sentence. Needs Dvir's yes (CR-dist-1) | off-planned (no group) | `attrib.py` | no date; needs Dvir's yes |
| `AVC_FUNNEL` | unset | exactly `1` (with `AVC_TRACK=1`): page-bucket counts from the beacon path (`home`, `sample`, `for`, `city`, `thanks`, `tool`, `tool_check`, `other`) and a filtered checkout-click count beside the raw one (server-side signals only: self and bot user agents, HEAD, prefetch, bursts from one daily origin when origins are on); new `/api/stats` keys `pages`, `checkout_click_filtered`, `checkout_excluded_by_reason`, `suspected_bot`, `funnel_note` (and `funnel_internal` with `AVC_TRACK_INTERNAL=1`); tables `funnel_counts`, `funnel_excluded`; no privacy text change, no cookie. Needs Risk & Review and Dvir's yes (CR-avc-redesign-analytics-v1 A5) | off-planned (no group) | `funnel.py` | no date; needs Dvir's yes |
| `AVC_GSC_VERIFICATION_TOKEN` | unset | the Google Search Console verification token (20 to 100 of `A-Za-z0-9_-`); set: one `google-site-verification` meta on `/` only. Needs Dvir's yes (CR-dist-1) | config | `attrib.py` | config |
| `AVC_SHARE` | unset | exactly `1`: the opt-in public result link `/s/<id>`, its badge `/s/<id>/badge.svg`, `POST`/`DELETE /api/share`, the share box in `app.js`, one privacy item and one terms paragraph; counts (with `AVC_TRACK=1`) under `GET /api/stats?by=share`. A visitor-chosen business name becomes public: needs Risk & Review's OK on the page and deny list, and Dvir's yes (CR-dist-2) | off-planned (no group) | `share.py` | no date; needs Dvir's yes |
| `AVC_SHARE_MAX` | unset (= 500) | whole number: most share records kept at once; past it new shares get 429 | config | `share.py` | config |
| `AVC_SHARE_TTL_DAYS` | unset (= 90) | whole number 1 or more: days a share lives; then 410 and the maintenance purge removes it | config | `share.py` | config |
| `AVC_TOOLS_CRAWLER_CHECK` | unset | exactly `1`: the free tool page `/tools/ai-crawler-check` (reads one site's robots.txt through `safe_fetch.fetch_robots`, per AI crawler allowed or blocked at `/`), its noindex result page `/tools/ai-crawler-check/check` (POST), and the page in `sitemap.xml` and `llms.txt`; 10 checks per address per 10 minutes, 30 fetches a minute in all, 10-minute memory cache; no AI call, nothing stored. Off: the normal 404. Needs Risk & Review's check of the copy and SSRF tests, and Dvir's yes (CR-avc-free-tool-ai-crawler-check-2026-12-19) | off-planned (no group) | `crawler_check.py` | no date; needs Dvir's yes |
| `AVC_AGENT_CONNECT` | unset | exactly `1`: AI assistants can read our order flow: `/.well-known/poppy.json`, `/agent/tasks`, `POST /mcp` (two read-only tools, no AI call, nothing stored; 60 calls a minute per address, 600 in all), `/order` (the filled-in order page a person checks, sends and pays from), `assets/agent.js` on every page and three lines in `llms.txt`. Off: each path is a 404. A paid order made on `/order` is matched by its order id in either state | off-planned (no group) | `agent_connect.py` | no date; after a deploy, with Dvir's yes |
| `AIVIS_ROUNDS` | unset (= `full`) | `full`, `single` or `adaptive`: how many rounds a paid run asks; any other value is an error | off-planned G3 COST-1/COST-2 | `config.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_PROMPTS` | unset (= 30) | whole number 20 to 30: questions per paid run; any other value is silently 30 | off-planned G3 COST-1/COST-2 | `config.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_CONFIRM_MAX` | unset (= 8) | whole number 0 to 30: most re-asks in the adaptive confirmation round; else 8 | off-planned G3 COST-1/COST-2 | `config.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_GEMINI_MODE` | unset (= `grounded`) | `grounded` or `memory`: Gemini with or without Google Search; any other value is an error | off-planned G3 COST-1/COST-2 | `config.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_MUSE` | unset | exactly `1`: a full report also asks Muse (Meta) and the pages name it; needs `META_MODEL_API_KEY` on the host. The monthly re-check and the accuracy audit stay with 3 assistants. Its cost per answer is an assumed ceiling until one run is measured | off-planned (no group) | `config.py` | no date; after one measured run and a deploy, with Dvir's yes |
| `AIVIS_GEMINI_THINKING` | unset (= `medium`) | `low`, `medium` or `high`; any other value is an error | off-planned G3 COST-1/COST-2 | `config.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_CLAUDE_MAX_TOKENS` | unset (= 2048) | whole number 1024 to 4096; else 2048 | off-planned G3 COST-1/COST-2 | `config.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_ORDER_CAP_USD` | unset (= the default cap) | dollars one paid order may spend; the checker never changes it, it only checks it is a positive number | off-planned G3 COST-1/COST-2 | `config.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_HOLD_RATIO` | unset (= the default ratio) | share of the cap above which an order is held; above 0 and at most 1 | off-planned G3 COST-1/COST-2 | `config.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_ANSWER_POOL_DIR` | unset (= pool off) | absolute folder of the shared answer pool | off-planned G3 COST-1/COST-2 | `pool.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_POOL_DAYS` | unset (= 7) | days a pooled answer may be reused, 0 to 365; 0 turns the pool off | off-planned G3 COST-1/COST-2 | `pool.py` | with G3, after Dvir's yes (no date yet) |
| `AIVIS_COST_<ENGINE>` | unset (= measured price) | estimated dollars per call for one engine; leave unset | config | `config.py` | config |
| `AIVIS_RATE_<ENGINE>_<PART>` | unset (= measured rates) | dollars per million tokens in or out, or per 1,000 searches, for one engine; leave unset | config | `config.py` | config |
| `AIVIS_MODEL_<ENGINE>` | unset (= default model) | model id for one engine; leave unset | config | `config.py` | config |
| `AVC_ACCURACY` | unset or `0` | the R1 accuracy audit switch; off (unset or `0`) the intake route answers 404, a payment for the R1 product is an unknown product and `/health/full` has no `accuracy` key; only the exact value `1` turns it on | off-planned (no group) | `products.py` | no date; needs Dvir's yes |
| `AIVIS_ACCURACY_PRODUCT` | unset | the Polar product id of R1, ignored unless a valid id | config | `products.py` | config |
| `AIVIS_ACCURACY_LINK` | unset | the R1 checkout link (`https://buy.polar.sh/polar_cl_...`); read for the `/health` readiness flag and served as `/go/payLinkAccuracy` only when `AVC_ACCURACY=1`; leave unset | config | `products.py` | config |
| `AIVIS_ACCURACY_CAP_USD` | unset | dollars one R1 order may spend; no default, so R1 fails closed (calls nothing) until Dvir names a value; leave unset | config | `config.py` | config |
| `AIVIS_ACCURACY_MAX_SECONDS` | unset (= 600) | whole number 60 to 1200: wall-clock stop of one R1 run; else 600 | config | `config.py` | config |
| `AIVIS_COST_GEMINI` | unset (= memory price 0.0183) | estimated dollars per Gemini call in R1; leave unset | config | `providers/paid.py` | config |
| `AIVIS_AGENCY` | unset (= off) | exactly `1`: the Agency Report Packs ($59 / $245 / $475 / $1,075, on sale in Polar): `agency.html`, `agency-terms.html`, `/agency-thanks`, the pack portal `/agency/...`, the "For agencies" links and the pack sentences in the terms and privacy pages, the `/go/payLinkAgency<N>` keys and the `order.paid` pack delivery; off: those pages and keys answer 404 and a pack payment is an unknown product. The host's value stays as it is (CR-avc-agency-page-only-on-sale A3.2); turning it on is Dvir's yes | config | `products.py` | config |
| `AIVIS_AGENCY_PRODUCT_<N>` | unset | the Polar product id of the pack of N reports (N = 1, 5, 10, 25); ignored unless a valid id, not a repeat and not another product's id | config | `products.py` | config |
| `AIVIS_AGENCY_LINK_<N>` | unset | the checkout link of the pack of N reports (`https://buy.polar.sh/polar_cl_...`); with the switch and the product id, the pack is in the on-sale registry and gets its Buy button (`/go/payLinkAgency<N>`) | config | `products.py` | config |
| `AIVIS_PACK_DAILY_CAP_USD` | unset (= 60) | dollars of estimated spend all pack runs may reserve per day; a run over it waits ("daily pack cap reached"); not a number = 0 | config | `agency.py` | config |
| `AVC_STORE` | unset (= `github`: the GitHub contents store, or the local folder without `ORDERS_REPO`) | `sqlite`: the order store is one SQLite file on the VM volume (`AVC_DB_PATH`); `github` or unset: as before; any other value is an error | off-planned (no group) | `server.py` | no date; cutover window with Gavriel on the VM (runbook "Storage cutover" below) |
| `AVC_DB_PATH` | unset (= `/data/avc.sqlite`) | the SQLite store file; its folder also holds `backup/` (local copies and `last-backup.json`) | off-planned (no group) | `store_sqlite.py` | no date; cutover window with Gavriel on the VM |
| `AVC_BACKUP_KEY` | unset | secret, kept by Gavriel in his secure store next to the VM settings file (never in git, never with Dvir): the passphrase of the encrypted offsite backup; unset = local backup copies only | off-planned (no group) | `store_sqlite.py` | no date; cutover window with Gavriel on the VM |
| `AVC_FREEZE` | unset | exactly `1`: maintenance window of the cutover; intake, the Polar webhook and the test order answer 503 with `Retry-After: 60`, and the maintenance loop (resume, retry, sweep, backup) does nothing; pages, token reports and `/health` stay up | off-planned (no group) | `server.py` | no date; cutover window with Gavriel on the VM |
| `AVC_MONTHLY` | unset | exactly `1`: sells and shows the monthly plan; off still serves existing subscribers | off-planned G4 monthly | `monthly.py` | with G4, after Dvir's yes (no date yet) |
| `AIVIS_MONTHLY_PRODUCT` | unset | the Polar product id of the plan (a UUID) | off-planned G4 monthly | `monthly.py` | with G4, after Dvir's yes (no date yet) |
| `AIVIS_MONTHLY_LINK` | unset | the Polar checkout link of the plan (`https://buy.polar.sh/polar_cl_...`) | off-planned G4 monthly | `products.py` | with G4, after Dvir's yes (no date yet) |
| `AIVIS_MONTHLY_PLAN_CAP_USD` | unset | dollars of engine spend per UTC month for all monthly runs; unset = monthly runs wait | off-planned G4 monthly | `monthly.py` | with G4, after Dvir's yes (no date yet) |
| `AIVIS_MONTHLY_PORTAL_URL` | unset | optional, an https address on polar.sh: the customer portal for cancelling | off-planned G4 monthly | `monthly.py` | with G4, after Dvir's yes (no date yet) |
| `AIVIS_MONTHLY_EFFECTIVE` | unset | a real date `YYYY-MM-DD`: the day Dvir approved the plan wording; no card or wording without it | off-planned G4 monthly | `monthly.py` | with G4, after Dvir's yes (no date yet) |
| `AIVIS_ALLOW_PAID` | unset | exactly `1`: the paid runner may start; every paid run needs it | config | `delivery.py` | config |
| `AIVIS_AUTORUN` | unset | exactly `1`: a paid order starts its run by itself | config | `delivery.py` | config |
| `AIVIS_BUYER_EMAIL` | unset | exactly `1`: the ready email to the buyer; off means the thanks page promises none | config | `delivery.py` | config |
| `AIVIS_FREE_RUN` | unset | exactly `1`: the free check runs for real (the same as the server's `--free-run` option) | live | `server.py` | live |
| `AIVIS_PUBLIC_BASE_URL` | unset | the public address used in links in emails and alerts | config | `discovery.py` | config |
| `AIVIS_REDIRECT_TO` | unset | an https origin: every page redirects there | config | `server.py` | config |
| `AIVIS_PREVIEW` | unset | exactly `1`: preview mode; never set on the live site | config | `server.py` | config |
| `AIVIS_TEST_MODE` | unset | exactly `1`: the $0 test order walk; never set on the live site | config | `testmode.py` | config |
| `AVC_TEST_INSTANCE` | unset | test instance only: exactly `1` with `AIVIS_TEST_MODE=1`: stored-answer free check and the startup refusals of production settings; set without test mode = refuses to start | config | `testmode.py` | config |
| `AVC_TEST_TOKEN` | unset | secret: bearer token of the test order route (test mode only) | config | `testmode.py` | config |
| `AVC_TEST_INBOX` | unset | the default recipient the test order may email (test mode only) | config | `testmode.py` | config |
| `AVC_TEST_EMAIL_ALLOWLIST` | unset | test instance only: comma-separated exact addresses test mode may email (default `AVC_TEST_INBOX`); set without test mode = refuses to start | config | `testmode.py` | config |
| `AVC_TEST_SEED` | unset | test instance only: a whole number that fixes the scenario mix of every test report | config | `testmode.py` | config |
| `AVC_POLAR_SANDBOX_LINKS` | unset | test instance only: JSON of Polar sandbox checkout links per pay key (`deploy/test-instance/README.md`); set without test mode = refuses to start | config | `products.py` | config |
| `AVC_POLAR_SANDBOX_PRODUCT_CHECK` | unset | test instance only: the sandbox product id of the $149 check; set without test mode = refuses to start | config | `products.py` | config |
| `POLAR_SANDBOX_TOKEN` | unset | test instance only, secret: the Polar sandbox token (the site makes no Polar API call); set without test mode = refuses to start | config | `testmode.py` | config |
| `AVC_TEST_BYPASS_TOKEN` | unset | secret: header value that lets our own checks skip the free limits | config | `server.py` | config |
| `AVC_OUTBOX_DIR` | unset | folder for test emails (test mode only) | config | `testmode.py` | config |
| `AVC_SMTP_HOST` | unset | test mail server (test mode only) | config | `testmode.py` | config |
| `AVC_SMTP_PORT` | unset | test mail server port (test mode only) | config | `testmode.py` | config |
| `AVC_SMTP_USER` | unset | secret: test mail login (test mode only) | config | `testmode.py` | config |
| `AVC_SMTP_PASSWORD` | unset | secret: test mail password (test mode only) | config | `testmode.py` | config |
| `AVC_MAIL_FROM` | unset | sender of test emails (test mode only) | config | `testmode.py` | config |
| `AVC_RUN_DIR` | unset (= the site data folder) | folder the server writes at run time | config | `server.py` | config |
| `AVC_FREE_DAILY_CAP_USD` | unset | dollars per day of the free check lane | config | `free_config.py` | config |
| `AVC_FREE_DAILY_MAX_CHECKS` | unset | free checks per day | config | `free_config.py` | config |
| `AVC_FREE_PACING_S` | unset | seconds between free provider calls | config | `providers/free.py` | config |
| `AVC_GEMINI_MODEL` | unset | model of the free lane (Gemini) | config | `free_config.py` | config |
| `AVC_OPENAI_MODEL` | unset | model of the free lane (OpenAI) | config | `free_config.py` | config |

The engine keys (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `META_MODEL_API_KEY`) and the alert channel are not `AVC_` or `AIVIS_` names; they stay as they are.

### What changes with everything off

The new build is not byte-identical to the 8 Dec build, by design. Each change, with the check that shows it (`<site>` is the public address; run the "before" half on the old build and save it):

1. `/health/full` has new boolean keys, all `false` with everything off: `freemium_ui`, `monthly`, `monthly_ready`, `monthly_public`. Check: `<operator health>` shows each of them as `false`. The key set is pinned in `tests/test_round2_customer_path.py`.
2. The thanks page promises the report "on a private page within 2 business days after payment and completed intake" and tells the buyer to keep the link. Check: `curl -s <site>/thanks.html | grep -c "private page within 2 business days"` prints `1`. The old sentence "we email nothing automatically" is gone.
3. The terms page no longer carries the monthly fix pack sentence while `AVC_MONTHLY` is off. Check: `curl -s <site>/terms.html | grep -c "fix pack"` prints `0`.
4. `refunds.html` and `privacy.html` carry an HTML comment after `<body>` that says the live text differs from the file. Check: `curl -s <site>/refunds.html | grep -c "Live text differs"` prints `1`.
5. Short legal addresses answer 301 to the page: `/terms`, `/privacy`, `/refunds`, `/faq` (one optional trailing slash, the query kept). Check: `curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' <site>/terms` prints `301` and the `.html` address.
6. `?ref=` now carries over on `/for/`, `/city` and `/ai-answers/` pages (such a page is sent `no-store`). Check: `curl -s -D - -o /dev/null "<site>/city?ref=x-test-deploy" | grep -i cache-control` shows `no-store`.
7. `/api/stats` (only with `AVC_TRACK=1` and `AVC_STATS_TOKEN` set) has the same keys as before while `AVC_TRACK_INTERNAL` is off: the new keys `internal`, `all`, `origins` appear only when G2 is on. The keys `pages`, `checkout_click_filtered`, `checkout_excluded_by_reason`, `suspected_bot`, `funnel_note` and `funnel_internal` appear only with `AVC_FUNNEL=1`. Check: the key list of `curl -s -H "Authorization: Bearer <stats token>" <site>/api/stats` equals the saved one.

8. Public `/health` and `/healthz` answer `{"ok": true}` and nothing else; the settings moved to `/health/full` (on the VM only, see the top of this file). Check: `curl -s <site>/health` prints `{"ok": true}`, and `curl -s -o /dev/null -w '%{http_code}\n' <site>/health/full` prints `404`.
9. The terms file no longer has the monthly fix pack sentence in any state. The add-ons (Maps, both Listings products, Content Pack, Bundle) are not sold: `more.html` shows waitlist links in place of their buy buttons, `assets/config.js` and the `more.html` structured data carry no add-on checkout, and `/go/<add-on key>` answers 404, whatever `ADDONS_CHECKOUT` says (the code no longer reads it). Check: `curl -s <site>/more.html | grep -c 'data-pay="payLinkMaps"'` prints `0`.
10. The sample report header and the two home captions date the sample (the run of 4 Dec 2026, all three assistants with web search) and say today's paid reports ask Gemini without web search; the sample and paid reports carry one line under the "confirmed exist" figure on what a register match means.

Everything else equals the old build. This section was written from the code on `main`, not from a diff against the 8 Dec build (the working copy used to write it holds no history); if one of the checks above shows something else, stop and tell DOM.

### After the deploy

1. `<operator health>`: the four new keys above are `false`; the old keys (`ok`, `autorun`, `allow_paid`, `alerts`, `cap_usd`, `hold_at`, `tracking`) are what they were.
2. `python3 ai-visibility-check/deploy/golive_check.py --env <copy of the settings file>` shows `off` for every group, `agency packs:` as the host has it (not `broken`), both `on-sale guard` lines `ok`, and exit code 0.
3. The short legal addresses answer 301 (check 5 above).
4. `assets/app.js` equals the pre-deploy bytes: `curl -s <site>/assets/app.js | sha256sum` against the value saved before the deploy.
5. The pages of check 2 to 4 above show the expected text.

### Roll back the deploy

Check out `<previous commit id>`, rebuild, `<restart command>`. Nothing in the settings changes, because every switch is off. Confirm with `<operator health>` that the old key set is back.

### Storage cutover (SQLite), M1 to M4

For Gavriel, on `<vm>`. Needs no yes from Dvir (CR-avc-sqlite-store); the switches stay off until the announced window. Everything below runs inside the container (`docker exec <container> ...`, working folder `/app`). The scripts never print a key or a token.

Before: the image is built from a `main` that has this change, with the new `deploy/vm/Dockerfile` copied to `/opt/avc/Dockerfile` (it makes sure the `openssl` program is in the image); the `avc-data` volume has at least 2 GB free and is owned by uid 10001; `ORDERS_REPO` and `ORDERS_GITHUB_TOKEN` are already in the settings file (the migration reads the old store with them).

**M0, deploy with the switches unset.** Nothing changes. Check: `<operator health>` shows the same `orders_store` as before (`remote`) and no `last_backup_at` or `db_bytes`.

**M1, dry run (repeatable, reads GitHub only).**
1. `docker exec <container> python3 scripts/store_migrate.py --from github --to /data/avc.sqlite --dry-run --sleep 0.2` reads the old store and checks it (counts per folder, every order parses, every token resolves, every `ready` order has its report) without writing. Exit 0 and `RESULT: OK, no diff`. Paste the report into `docs/requests/`.
2. A full rehearsal copy into a scratch file, in slices if the 5,000-requests-an-hour quota is close (run again until it says `OK`): `docker exec <container> python3 scripts/store_migrate.py --from github --to /data/avc-rehearsal.sqlite --skip-existing --sleep 0.2`. Delete `/data/avc-rehearsal.sqlite` when the report is clean (it is a scratch copy, not live data).

**M2, rehearsal.** QA runs the same copy in the sandbox with seeded data and times it (`qa/`, scenarios a to h of the CR).

**M3, cutover (announced window, not 23:45-01:00 UTC; the freeze stays under 5 minutes).**
1. Add `AVC_FREEZE=1` to the settings file, `<restart command>`. Intake and webhooks now answer 503 (Polar retries a 503). `<operator health>` still answers.
2. Wait until no order is `running`: run the M1 dry-run command again and read its `orders by status` line. An order that is still `running` finishes (nothing new starts while frozen; a lost one is re-queued after the restart and keeps its attempts and spend in its record).
3. `docker exec <container> python3 scripts/store_migrate.py --from github --to /data/avc.sqlite --final`, then the same command again. The second run must print `copied 0, unchanged N` and `RESULT: OK, no diff`. Any problem line: stop, do not go on, tell DOM.
4. In the settings file add `AVC_STORE=sqlite`, `AVC_DB_PATH=/data/avc.sqlite` and `AVC_BACKUP_KEY=<from Gavriel's secure store>`, remove `AVC_FREEZE`, `<restart command>`. Smoke: `<operator health>` shows `orders_store: "sqlite"`, the new `git_sha`, `last_backup_at` and `db_bytes`; one stub order (`scripts/testmode_order.py`); one existing report token opens; one replay of a `done` webhook answers `duplicate`.
5. First backup at once: `docker exec <container> python3 scripts/backup_db.py --push`. Check the file `backups/avc-<stamp>.sqlite.gz.enc` on the branch `db-backup` of the private orders repo (the script refuses and alerts if that repo is not private). After this the server backs itself up every 6 hours (03:10, 09:10, 15:10, 21:10 Asia/Jerusalem) and alerts when the last good one is older than 13 hours.
6. Gap check, now and after the first day: `docker exec <container> python3 scripts/store_reconcile.py --polar-file <Polar order list as JSON> --alert` (or `--polar-live` with `POLAR_API_TOKEN` set, read-only). Every Polar order of the last 30 days must be in `purchases/`, `events/` or `orders/`. A line `MISSING` or `PARTIAL` goes to DOM at once (rebuild from Polar's list, never by editing rows).

**M4, rollback (any time in the first 7 days).**
1. Freeze as in M3 step 1, then export what SQLite has that the old store lacks: `docker exec <container> python3 scripts/store_migrate.py --from /data/avc.sqlite --to github --reverse --since <cutover time, ISO>`. It writes create-only and never replaces a row; a line with `exists in the old store with other content` is a conflict for DOM, not an error to force.
2. Set `AVC_STORE=github` (remove `AVC_FREEZE`), `<restart command>`. Never delete the old GitHub data for 30 days, and never delete `/data/avc.sqlite`.

**Restore drill (monthly, in a scratch container).** Download the parts of the newest backup from the branch `db-backup`, then `python3 scripts/backup_db.py --decrypt <part files> --out avc.sqlite.gz` (needs `AVC_BACKUP_KEY`), `gunzip avc.sqlite.gz`, `sqlite3 avc.sqlite 'PRAGMA integrity_check'` must print `ok`, then open one known report token against a scratch container started with `AVC_STORE=sqlite AVC_DB_PATH=<that file>`. To restore the live store: stop the container, move `/data/avc.sqlite` to `/data/avc.sqlite.bad`, copy the restored file in, start, run the gap check (M3 step 6).

## G1 FREEMIUM A

Switch: `AVC_FREEMIUM_UI` (exactly `1`; `true`, `yes` and `0` are not on).

### Dvir's yes needed

- The free check shows the top 3 names and asks for an email (and consent) for the rest: on, and its wording.
- Nothing else. No cost: the gate adds no provider call.

### Before

1. `python3 ai-visibility-check/deploy/golive_check.py --env <copy of the settings file>`: G1 is `off`, nothing is `broken`.
2. `<operator health>`: `freemium_ui` is `false`.
3. Save `curl -s <site>/assets/app.js | sha256sum` (the script that is served while off).
4. If counts are on (`AVC_TRACK=1`), save the day totals: `curl -s -H "Authorization: Bearer <stats token>" <site>/api/stats`.

### Turn on

Add to the settings file, then `<restart command>`:

```
AVC_FREEMIUM_UI=1
```

### Verify

1. `<operator health>`: `freemium_ui` is `true`.
2. `curl -s <site>/assets/app.js | sha256sum` differs from the saved value (the gate code is appended while on).
3. `curl -s -o /dev/null -w '%{http_code}\n' -X POST -H 'Content-Type: application/json' -d '{}' <site>/api/check/does-not-exist/unlock` prints `404` (an unknown check; a known one is unlocked by a visitor in the browser).
4. Gavriel runs one free check in the browser (the free lane that is already live, no paid engine): the result shows 3 names and the email box; after the email and consent the rest appears.
5. No paid run, no stub order is needed.

### Roll back

1. Remove the line `AVC_FREEMIUM_UI=1` (do not set it to `0`), `<restart command>`.
2. `<operator health>`: `freemium_ui` is `false`.
3. `curl -s <site>/assets/app.js | sha256sum` equals the saved value; `curl -s -o /dev/null -w '%{http_code}\n' -X POST <site>/api/check/anything/unlock` prints `404`.
4. The public pages, `/health/full` and `/api/stats` equal the never-on run (tested). Leads taken while on stay in the private store.

### What a customer in flight sees

(Tested in `G1Freemium`.) A restart ends nothing the customer can see except the held part below: the held part of a result lives in memory only.

- Check finished with the gate on, first poll after the switch went off: the answer is 200 with the same teaser (3 names, `gate` true, no sources). The unlock route answers 404 `{"error": "not found"}`, so the rest of the names cannot be fetched: that visitor has to run the check again. A second poll is the short "done" answer without names. Never a 500.
- A visitor who already has the teaser and clicks unlock after the switch went off: 404 with the plain not-found error; no lead is taken and nothing of the gated part is shown. If the switch is turned on again before a restart, the same visitor can unlock.
- A visitor who starts a check after the switch went off sees the old full result once, as before.

Because of the first two lines, turn G1 off when few checks are running, and expect a few visitors to run a check again.

## G2 TRACK-INTERNAL

Switches: `AVC_TRACK_INTERNAL` (exactly `1`), `AVC_INTERNAL_TOKEN` (24+ chars), `AVC_TRACK_ORIGIN_KEY` (optional, 32+ chars), `AVC_INTERNAL_REFS` (optional). Needs `AVC_TRACK=1` and `AVC_STATS_TOKEN` (24+ chars).

### Dvir's yes needed

- Our own traffic (marker header, our test bypass, `x-test` and `x-deploy` referrals, listed referrals, test orders) is counted apart from real visitors: on.
- Whether origins (a hashed network name per count) are kept: yes or no. Without `AVC_TRACK_ORIGIN_KEY` they are not.

### Before

1. `python3 ai-visibility-check/deploy/golive_check.py --env <copy of the settings file>`: G2 is `off`.
2. `<operator health>`: `tracking` is `true` (counts on).
3. Save the day totals: `curl -s -H "Authorization: Bearer <stats token>" <site>/api/stats`.
4. Secrets come from Dvir: `AVC_INTERNAL_TOKEN` and, if origins are wanted, `AVC_TRACK_ORIGIN_KEY`. They go into the settings file only.

### Turn on

In this order, then `<restart command>`:

```
AVC_TRACK=1
AVC_STATS_TOKEN=<from Dvir>
AVC_INTERNAL_TOKEN=<from Dvir>
AVC_TRACK_ORIGIN_KEY=<from Dvir>
AVC_INTERNAL_REFS=<comma list>
AVC_TRACK_INTERNAL=1
```

Leave out `AVC_TRACK_ORIGIN_KEY` and `AVC_INTERNAL_REFS` if not wanted. Lines that are already set on the host stay as they are.

### Verify

1. `python3 ai-visibility-check/deploy/golive_check.py --env <copy of the settings file>`: G2 is `on`.
2. `curl -s -o /dev/null -H "X-AVC-Internal: <internal token>" <site>/` then `curl -s -H "Authorization: Bearer <stats token>" <site>/api/stats`: the answer has the keys `internal` and `all` (and `origins` with a key), and the internal views went up by one while the real visitors' did not.
3. A request with a wrong marker changes no answer and is counted as a real visitor.
4. No paid run.

### Roll back

1. Wait for the next flush (30 seconds; or until `curl` shows the internal numbers in `/api/stats`), then remove the line `AVC_TRACK_INTERNAL=1`, `<restart command>`. Leave `AVC_TRACK`, `AVC_STATS_TOKEN` and the other G2 lines alone unless Dvir says otherwise; with the switch removed they do nothing.
2. `curl -s -H "Authorization: Bearer <stats token>" <site>/api/stats` has main's keys again (no `internal`, `all`, `origins`).
3. The public pages and `/health/full` equal the never-on run (tested).

### What a customer in flight sees

(Tested in `G2TrackInternal`.) Customers see nothing: this group only changes counting.

- A check queued with the marker and finished after the switch is off is counted as main would: the finish is a real-visitor count (`check_done`, `check_done_email`); the start that was counted while on stays in the internal rows.
- Internal counts still in memory when the switch goes off (the flush runs every 30 seconds) are not written; they are lost at a restart. That is why the roll back waits for a flush. Rows already on disk stay in their tables (`internal_counts`, `origins`) and are not read.
- A marked request after the switch is off is counted as a real visitor.

## G3 COST-1/COST-2

Switches: `AIVIS_ROUNDS`, `AIVIS_PROMPTS`, `AIVIS_GEMINI_MODE`, `AIVIS_ORDER_CAP_USD`, `AIVIS_HOLD_RATIO`, `AIVIS_ANSWER_POOL_DIR`, `AIVIS_POOL_DAYS` (and `AIVIS_CONFIRM_MAX`, `AIVIS_GEMINI_THINKING`, `AIVIS_CLAUDE_MAX_TOKENS`). Depends on the paid runner: `AIVIS_ALLOW_PAID=1`.

### Dvir's yes needed

- Which cheaper run mode: `AIVIS_ROUNDS` (`single` or `adaptive`), `AIVIS_PROMPTS` (20 to 30), `AIVIS_GEMINI_MODE=memory`. These change what the customer's report says about how it was made.
- The shared answer pool: on or off, and for how many days. A pooled answer is reused for other customers in the same city and trade, and the report says so.
- Any change of `AIVIS_ORDER_CAP_USD` or `AIVIS_HOLD_RATIO`. The checker never changes a cap; it only checks the number.
- Any paid smoke run (a real engine call): a separate yes, never part of this list.

### Before

1. `python3 ai-visibility-check/deploy/golive_check.py --env <copy of the settings file>`: G3 is `off` (or `on` for what is already set), nothing is `broken`; `paid runner` shows what you expect.
2. `<operator health>`: save `cap_usd`, `hold_at` and `allow_paid`.
3. No order is `running` (change these lines only when none is).
4. If the pool is wanted: the folder exists, is writable by the service and is an absolute path.

### Turn on

In this order, then `<restart command>`. Engine keys (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`) must be present on the host: with adaptive rounds and the pool on, the real engines are built even when round 1 is fully pooled (the COST-2 build's choice), so a missing engine key stops the run instead of being skipped.

```
AIVIS_ROUNDS=adaptive
AIVIS_PROMPTS=<20 to 30>
AIVIS_GEMINI_MODE=memory
AIVIS_ANSWER_POOL_DIR=/<pool folder>
AIVIS_POOL_DAYS=<days>
```

Only the lines Dvir said yes to. Do not touch `AIVIS_ORDER_CAP_USD` or `AIVIS_HOLD_RATIO` without his yes.

### Verify

1. `python3 ai-visibility-check/deploy/golive_check.py --env <copy of the settings file>`: G3 is `on`.
2. `<operator health>`: `cap_usd` and `hold_at` are what Dvir approved (they move with a changed cap).
3. `curl -s <site>/ | sha256sum` differs from the saved never-on page: the method sentence changes with the mode (`AIVIS_ROUNDS`, `AIVIS_PROMPTS`, `AIVIS_GEMINI_MODE`).
4. The stub order, on a separate checkout and never on the host service: `AIVIS_TEST_MODE=1 AVC_TEST_INBOX=<test inbox> python3 ai-visibility-check/scripts/testmode_order.py --out <empty folder>`, with the same G3 lines exported in that shell. It exits 0 when the order is `ready`. It makes no network call and no paid engine call.
5. No real order, no paid smoke run.

### Roll back

1. Remove the G3 lines you added (`AIVIS_ROUNDS`, `AIVIS_PROMPTS`, `AIVIS_GEMINI_MODE`, `AIVIS_ANSWER_POOL_DIR`, `AIVIS_POOL_DAYS`, and any other you set) when no order is `running`, `<restart command>`. Put `AIVIS_ORDER_CAP_USD` and `AIVIS_HOLD_RATIO` back to what the "Before" step saved.
2. `<operator health>` equals the saved one; `python3 ai-visibility-check/deploy/golive_check.py --env <copy of the settings file>` shows G3 `off`.
3. The public pages equal the never-on run (tested).
4. The pool folder stays on disk; nothing deletes it.

### What a customer in flight sees

(Tested in `G3Cost`.) The settings are read when a run starts. Change them only when no order is `running`; a run that is already going is not covered by a test.

- Pool on, then off: the files stay on disk, none is read, none is written or changed. The next order is asked and priced in full, and its order log and report are identical to those of a run that never had the pool: no `pool_` fields, no "Answers collected on" line.
- A report made while the pool was on keeps its "Answers collected on ..." line; it is not rewritten.
- The home page, the pages and `/health/full` are the never-on ones again.

## G4 monthly

Switches: `AVC_MONTHLY`, `AIVIS_MONTHLY_PRODUCT`, `AIVIS_MONTHLY_LINK`, `AIVIS_MONTHLY_PLAN_CAP_USD`, `AIVIS_MONTHLY_PORTAL_URL`, `AIVIS_MONTHLY_EFFECTIVE`. Depends on a Polar product and the paid runner (`AIVIS_ALLOW_PAID=1` and `AIVIS_AUTORUN=1`). `AIVIS_GEMINI_MODE=memory` is recommended (G3).

### Dvir's yes needed

- The $29 monthly plan on sale, and its wording (W1 to W5 and the four rules of `docs/requests/CR-avc-freemium-b2-2026-12-09.md`: no part-month refund after cancelling, a month not delivered in 5 business days is refunded in full, a refund does not cancel the plan, an emailed cancel is carried out within 2 business days and a payment taken after it is refunded). Gavriel sets `AIVIS_MONTHLY_EFFECTIVE` to the day of the yes.
- The Polar product and its checkout link (a Polar action, by hand).
- The monthly dollar ceiling `AIVIS_MONTHLY_PLAN_CAP_USD`.
- A refund or a cancel in Polar is Dvir's yes for each one, done by hand in Polar.

### Before

1. `python3 ai-visibility-check/deploy/golive_check.py --env <copy of the settings file>`: G4 is `off`.
2. `<operator health>`: `monthly`, `monthly_ready`, `monthly_public` are `false`; the paid runner is on (`autorun` is `on`).
3. Check in Polar that the customer portal cancel works before setting `AIVIS_MONTHLY_PORTAL_URL`; unset means the "cancel by email" wording.
4. Save the home, `terms.html`, `privacy.html`, `refunds.html` and `thanks.html` pages (`curl -s <site>/<page> | sha256sum`).

### Turn on

In this order, then `<restart command>`:

```
AIVIS_GEMINI_MODE=memory
AIVIS_MONTHLY_PRODUCT=<from Dvir>
AIVIS_MONTHLY_LINK=<from Dvir>
AIVIS_MONTHLY_PLAN_CAP_USD=<from Dvir>
AIVIS_MONTHLY_PORTAL_URL=<from Dvir>
AVC_MONTHLY=1
AIVIS_MONTHLY_EFFECTIVE=YYYY-MM-DD
```

`AIVIS_MONTHLY_PORTAL_URL` is optional. `AIVIS_MONTHLY_EFFECTIVE` goes last, on the day of Dvir's yes to the wording; without it no card or wording is shown.

### Verify

1. `python3 ai-visibility-check/deploy/golive_check.py --env <copy of the settings file>`: G4 is `on` and nothing is `broken`.
2. `<operator health>`: `monthly` is `true`, `monthly_ready` is `true`, `monthly_public` is `true`.
3. `curl -s -o /dev/null -w '%{http_code}\n' <site>/go/payLinkMonthly` prints a redirect (`302`) to the Polar link, and the home page shows the plan card.
4. The stub order, on a separate checkout and never on the host service: `AIVIS_TEST_MODE=1 AVC_TEST_INBOX=<test inbox> python3 ai-visibility-check/scripts/testmode_order.py --out <empty folder>` with the same G4 lines exported there. No real Polar payment and no paid engine run.

### Roll back

Three levers (Part L of the B2 contract), use the one that fits:

1. Stop new sign-ups: remove `AIVIS_MONTHLY_LINK`, `<restart command>`. The plan card and `/go/payLinkMonthly` disappear; subscribers are unaffected.
2. Make monthly runs wait with no spend: remove `AIVIS_MONTHLY_PLAN_CAP_USD`, `<restart command>`. A renewal is recorded, its order waits "monthly limit not set", no engine is called. Put the line back and the waiting orders run.
3. Hide the plan but keep serving subscribers: remove the line `AVC_MONTHLY=1` (and `AIVIS_MONTHLY_EFFECTIVE`), `<restart command>`.

If the flag is turned off while subscribers exist, leave `AIVIS_MONTHLY_PRODUCT`, `AIVIS_MONTHLY_LINK`, `AIVIS_MONTHLY_PLAN_CAP_USD` and `AIVIS_MONTHLY_PORTAL_URL` set (except the link when you use lever 1): without the product an existing subscriber's renewal is held as an unknown product. Remove all of them only when no subscription exists.

With the flag off, a new sign-up is not run: it is held with one alert `MONTHLY PLAN OFF` and Dvir refunds it by hand in Polar.

After the roll back: `<operator health>` shows `monthly` and `monthly_public` as `false`; the home, `terms.html`, `privacy.html`, `refunds.html`, `thanks.html` and `/llms.txt` equal the saved never-on pages (tested). Subscription records, their orders and their reports stay. A refund of a payment stays Dvir's yes and is done by hand in Polar.

### What a customer in flight sees

(Tested in `G4Monthly`; B2 Part L.)

- A subscriber who paid before the flag went off: their next renewal is served: one order and one run, a replay changes nothing, the plan page `/sub/<token>` still answers, a cancel event still updates their plan.
- A refund of a cycle made while the plan was on, applied after the flag went off: the order and the cycle are marked refunded, a replay is a duplicate and sends nothing again.
- A cancel event for an unknown subscription writes nothing.
- A new sign-up after the flag went off (a payment on the plan product with no matched subscriber): nothing is run and no order is made; one alert `MONTHLY PLAN OFF` is sent, a replay sends no second one, and a later intake with the same email does not pick it up. Dvir refunds it by hand in Polar, or turns the plan on and matches it by hand.
- With the plan cap unset a renewal waits: the order is `queued` with the note "monthly limit not set" and no engine is called.
- With the link unset `/go/payLinkMonthly` answers 404 and no card is shown; a subscriber still has their plan page.
