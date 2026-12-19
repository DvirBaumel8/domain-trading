# DOM strategic input (19 Dec 2026)

Answer to `docs/requests/CR-dom-strategic-input-2026-12-19.md`. Read-only memo. No code, no deploy, no fetch, $0.

How to read it:
- Every claim points to a repo path. Where the repo cannot answer, the memo says so.
- Market numbers (fees, usage medians, reuse shares) are **the bot team's estimates** from their research file, which DOM cannot read. DOM did not check them on the web. Where the repo disagrees, the memo says so.
- Each recommendation ends with a call: **build**, **defer** or **kill**. A "build" is a CR to file. It still needs its own QA, Risk and Dvir gates. Any account, publish, Store setting, listing or deploy is Dvir's yes.
- Effort: **S** = under a day of DOM work, **M** = 1 to 3 days, **L** = more.

## 0. Facts first (what the repo shows today)

These change several of the research's starting points.

1. **All 8 public actors already use Pay-Per-Event.** The daily usage file (`origin/apify-usage:usage/2026-12-19.json`) shows `PAY_PER_EVENT` on every one. Primary event prices on the FREE tier: dns `result` $0.002, sitemap $0.0005, availability $0.0025, domain-checkup `report` $0.025, broken-link $0.0006, pagespeed $0.0015, ai-brand-mention $0.06, podcast `audio-minute` $0.006 (plus `speaker-minute`, `summary`, `publisher-transcript`). Each has `apify-actor-start` $0.00005.
2. **All actors are already held at Limited Permissions.** `apify-actors/tools/apify_guard.py` (`LIMITED = "LIMITED_PERMISSIONS"`) fails any push whose permission level is anything else (since 13 Dec, CR-apify-limited-permissions). Tests: `apify-actors/tests/test_permissions_and_outside.py`.
3. **All actors except one already default to 256 MB.** Every `.actor/actor.json` has `defaultRunOptions.memoryMbytes: 256` and `minMemoryMbytes: 256`, except `podcast-transcriber` (512 min, 1024 default, 4096 max). `apify_guard.py` pins it: `TARGET_MEMORY_MB = 256`, `MEMORY_MB = {"podcast-transcriber": 1024}`. `apify-actors/tools/apify_memory.py` sets it on Apify.
4. **Proven outside use is zero.** In the same usage file every actor has `outside_unique_users: 0` and `outside_runs: 0`. Five show `active_30d_outside: "unproven"` with an upper bound of 1. So no channel has a measured result yet. Any channel we add must carry its own tag on day one.
5. **Two of the five "new" services are partly built already.** The DMARC monitor overlaps `ghl-health-app/` (App 3 "Email Domain Health", phase 1a). The AVC monthly retainer is `ai-visibility-check/site/monthly.py` (the $29 plan, behind `AVC_MONTHLY`, off).
6. **The repo's own demand data disagrees with "extractors win".** `apify-actors/PLAN-AND-EVIDENCE.md` (Store API pull, 25 Nov 2026) found SEC, FDA, grants and Companies House niches at 2 to 49 users in 30 days, and a base rate of about 70% of paid Store listings with 0 to 1 users.
7. **A stale line to fix (lead):** `CLAUDE.md` says "5 public priced actors". `apify_guard.LIVE` and the usage file show 8 public, priced actors.

## 1. Distribution channels for the 10 live services

### 1.1 The 10 services today

| Service | Where it is sold now | Billing hook | Attribution today | Agent-native next step | Call |
|---|---|---|---|---|---|
| AVC ($149), `ai-visibility-check/` | check.answertrackerai.com, `llms.txt`, `/ai-answers/*`, Chrome extension `chrome-ext/` | Polar checkout through `/go/` (INC-2026-12-13-01 guardrail) | `site/refs.py`, `site/track.py`, `site/attrib.py` (`AVC_ATTRIB`, `AVC_FUNNEL`; Priority 0 QA) | `/tools/*` pages (Priority 2 first), MCP `check_ai_visibility` stays off | build tools after Priority 2 data |
| GHL App 1, `ghl-app/` | HighLevel Marketplace only | marketplace plans, `ghl-app/tiers.py` | none outside the marketplace | none useful: buyers are agencies inside HighLevel | defer new channels |
| bulk-dns-email-auth-checker | Apify Store, RapidAPI listing (private actor behind it) | PPE `result` | utm links TO the Store in `apify-actors/proposals/cold-start-2026-12-16/links.md` | Apify MCP (automatic), our MCP `check_email_auth`, AVC `/tools/email-auth-check` | build (MCP stdio, tool page) |
| bulk-domain-availability-checker | Apify Store, RapidAPI listing | PPE `result` | same | Apify MCP (automatic) | keep, nothing to build |
| sitemap-url-extractor | Apify Store (RapidAPI copy staged) | PPE `result` | same | Apify MCP, our MCP `check_url_links` next_steps | keep |
| domain-checkup-report | Apify Store | PPE `report` | same | Apify MCP | keep |
| podcast-transcriber | Apify Store (old build, stays public per Dvir 19 Dec 09:48 IST) | PPE `audio-minute` etc., `src/billing.py` | same | Apify MCP | keep, no memory cut |
| bulk-pagespeed-checker | Apify Store (manual push only) | PPE `result` | same | Apify MCP | keep |
| broken-link-auditor | Apify Store | PPE `result` | same | Apify MCP, our MCP `check_url_links` | keep |
| ai-brand-mention-check | Apify Store (manual push only) | PPE `result` $0.06, AI spend guard in `src/runner.py` | same | Apify MCP; watch AI spend from agent runs | keep, watch cost |

What drives **paid** calls: only channels that carry their own billing. That is the Apify Store and Apify MCP (Pay-Per-Event on the caller's Apify account), the AVC checkout, the HighLevel marketplace plan, and RapidAPI paid tiers. Everything else (our MCP package, registries, `/tools` pages, the Chrome extension, Postman, directories) is **discovery only**. It is worth something only if its tagged links later show checks and payments.

### 1.2 Apify MCP server (mcp.apify.com) and x402

- **Repo state.** The research's three settings are already done in the repo: Pay-Per-Event (fact 1), Limited Permissions (fact 2), 256 MB (fact 3). If the research is right that search-actors hides full-permission actors, ours are already visible. DOM cannot check how mcp.apify.com ranks actors.
- **Which can run at 256 MB.** Seven of eight already do: dns, availability, sitemap (streamed parse of a 60 MB sitemap in bounded memory, `apify-actors/shared/ssrf_guard.py` and `sitemap-url-extractor/src/core.py`), domain-checkup, broken-link, ai-brand-mention (REST calls only) and pagespeed (Lighthouse runs at Google, `bulk-pagespeed-checker/src/core.py` `API_URL`; we only parse JSON, 3 at a time, `runner.py` `CONCURRENCY = 3`).
- **podcast-transcriber should stay at 1024 MB.** It downloads audio, runs `ffmpeg`/`ffprobe` re-encodes and 20-minute chunk cuts (`src/media.py`, `src/download.py`). Nothing in the repo shows it was tested at 256 MB. The "16x cheaper start" figure (research estimate) does not apply to an ffmpeg job. Lowering it needs a measured run first. **Defer.**
- **What Limited Permissions would break.** Nothing. No live actor calls another actor, metamorphs, or opens a named dataset, store or queue (searched every `*/src/*.py` for `Actor.call`, `Actor.start`, `metamorph`, `open_dataset(`, `open_key_value_store(`, `open_request_queue(`). Each reads its input and writes its default storages.
- **Verified developer identity.** An account action. Nothing in the repo. Dvir's yes, Gavriel's browser work. **Build (account step, $0 if free).**
- **x402.** No code or doc in the repo mentions it. If it is an Apify-side payment option, there is nothing for DOM to build. If it needs our own endpoint, it is a paid-crypto rail and needs Dvir first. **Defer** until Gavriel reads Apify's own page on it.
- **One small DOM build that helps agents:** agents choose tools by reading input schema descriptions and the README's first lines. Our schemas are already detailed (for example `bulk-pagespeed-checker/.actor/input_schema.json`). A short "Call from an AI agent" block (one sample input, what one result costs in events) in each README is **S**, staged under `apify-actors/proposals/`, Store push by the usual gate. **Build.**
- **Risk.** `ai-brand-mention-check` spends real AI money per run. Agent traffic could raise volume fast. Its spend guard and free-plan sample cap ($0.03, `FREE_SAMPLE_ENABLED`) already hold. Keep it manual-push only (`MANUAL_ONLY`).
- **Attribution.** Apify gives no referrer. `apify-actors/tools/apify_usage.py` already records `meta.origin` for our own runs (`ours_by_origin`, `origin_field_seen`). Extending the same count to outside runs would show if agent (API/MCP) runs appear. **S, build** as part of the next usage-report CR.

### 1.3 Official MCP Registry and the directories

- **Repo state.** `mcp-server/` is a finished, staged stdio server (Python stdlib): tools `check_email_auth` and `check_url_links`, both `readOnlyHint`; `check_ai_visibility` off unless `MCP_ENABLE_AI_VISIBILITY=1`. SSRF check per hop (`net.py`), byte caps, 20 calls an hour per install (`ratelimit.py`), no telemetry. Every reply ends with `next_steps` links tagged `utm_source=mcp&utm_medium=tool&utm_campaign=<tool>` (`funnel.json`). Manifests in `mcp-server/registry/` (`server.json` validated against the vendored schema, `glama.json`, `smithery.yaml`, `PULSEMCP.md`). Release steps in `docs/mcp-release-checklist.md`. CI: `.github/workflows/mcp-server-tests.yml`.
- **Open item M1.** `registry/server.json` points `repository.url` to `github.com/DvirBaumel8/looped-kite-mcp`, which does not exist yet. That is correct for now: it is set at submit time (deferred in CR-pass1-sweep). Creating that repo, the PyPI account and the registry login are all **[Dvir]** steps in the checklist.
- **Stdio vs remote.** Publish **stdio first**. It is built, costs $0 to host, and runs on the user's machine, so a link check never comes from our IP. The registry entry syndicates to the directories (research claim; DOM did not verify).
- **Remote later, and smaller.** `Server.handle(msg)` in `server.py` does not depend on the transport, so a Streamable HTTP adapter is small (**M**: adapter, per-IP limiter like `ai-visibility-check/site/ratelimit.py`, container with `mem_limit` like `deploy/domain-api/compose.yml`, one Caddy route). Expose **only `check_email_auth`** remotely: it asks public DNS-over-HTTPS and never fetches a user URL. A remote `check_url_links` would make our VM fetch any URL for anyone: abuse and IP-reputation risk. Do not put it under `answertrackerai.com/mcp`: that host serves GHL App 1. Use a subdomain. No auth (read-only, free), rate limit only.
- **Smithery.** Our `smithery.yaml` is a local stdio config, so the 31 Oct 2026 hosting shutdown (research) does not hurt us; it becomes a directory entry. Re-read `registry/SOURCES.md` rows at submit time, as the checklist says.
- **Calls.** Stdio publish: **build** (S for DOM, the rest is Dvir's yes and Gavriel's clicks). Remote server: **defer** until the stdio entry shows tagged visits. AI tool in MCP: **kill for now** (AI money per call, abuse risk).

### 1.4 API.market vs RapidAPI

- **Repo state.** Three private, unpriced RapidAPI copies (`apify-actors/rapidapi-bulk-dns-email-auth-checker/`, `rapidapi-bulk-domain-availability-checker/`, `rapidapi-sitemap-url-extractor/`) with tier caps (`shared/rapidapi_caps.py`: free 10 domains or names, 1 start URL and 10 URLs; paid 100 / 150 / 400), a per-plan compute breaker (`shared/rapidapi_cu_breaker.py`, off) and a relay that is code only, not deployed (`shared/rapidapi_relay.py`: proxy-secret check, tier from header, 170 s cut, masked errors). Two Hub listings exist (hosts in `openapi.public.json`) and call the private actors through Apify run-sync. Customer specs are generated by `apify-actors/tools/rapidapi_public_openapi.py`. The free plan is Basic, 50 requests a month (`rapidapi-proxy/README.md`). Waiting for Dvir: where the relay runs (our host, or Apify after its AUP §9 written approval), and the doc upload (`docs/requests/DOM-TO-GAVRIEL.md`, 13 and 16 Dec).
- **Free tier vs paid only.** Keep the capped free tier. It is the only way a RapidAPI user tries us, and the caps already bound the cost.
- **OpenAPI reuse.** Our specs are OpenAPI **3.0.3**, not 3.1. Converting the two public files is **S** (a generator flag plus the existing structural test `apify-actors/tests/test_rapidapi_openapi.py`).
- **API.market.** Nothing in the repo. Better split per the research ($80 vs $73.50 per $100), but a second gateway with zero users on the first doubles upkeep. **Defer** until RapidAPI shows one outside paid call. RapidAPI: finish what is waiting (Dvir's two decisions). The MCP `funnel.json` RapidAPI rows stay off until a listing URL is public.
- **Hosting fit.** If the relay runs on our VM, it calls tool code directly: no Apify compute, no AUP question. That is DOM's recommendation from 13 Dec and still stands. It adds one small container. **M.**

### 1.5 n8n verified node, Make app, Postman

- **Repo state.** Nothing built. Our own listing lint bans claiming "n8n" or "zapier" in Store text (`apify-actors/tests/test_listing.py`, `tests/test_cold_start_pack.py`) until a real integration exists.
- **n8n.** A community node is a TypeScript npm package; the verified path needs a public repo and npm provenance (the research's requirement; DOM did not check the current rules). One node could wrap three tools: email-auth, domain availability, sitemap URLs, calling the Apify run-sync API with the user's own Apify token, so billing stays Apify PPE. Upkeep: a new language and package to keep in step with three input schemas, with no drift test today. **Defer** (M). Check first whether Apify's own n8n and Make integrations already let users run our actors. If they do, our node adds little.
- **Make.** Same logic, same call: **defer**.
- **Postman API Network.** A public collection built from `openapi.public.json` is **S**. It only makes sense once the RapidAPI listing (or API.market) is live and documented, because the collection must point at a callable, keyed endpoint. **Defer**, then build.

### 1.6 Free $0 lead-magnet tools on check.answertrackerai.com/tools/*

- **First, Priority 2** (`CR-avc-free-tool-ai-crawler-check-2026-12-19.md`): one page, behind a switch, with a day-30 stop rule. Add no second tool before that page has 30 days of outside counts.
- **Next candidate: email-auth instant check** (`/tools/email-auth-check`). Reuse: `analyse_spf`, `analyse_dmarc` and the scoring in `apify-actors/bulk-dns-email-auth-checker/src/core.py`, DoH from `apify-actors/shared/doh.py` and `shared/dns.py`. It only asks public DNS, so it never fetches a user URL from our VM. Shared code once: move the email-auth core to `libs/py/` and vendor it into the actor through `apify-actors/actors.toml` with the existing drift check (as `aicore` is done), instead of a third copy (the MCP server already holds one through `mcp-server/scripts/sync_core.py`). CTA tags `utm_source=email-auth-check&utm_medium=tool`. **M. Build after the Priority 2 stop rule passes.** Note the link to the DMARC monitor (2.1): the same page is its free door.
- **Sitemap / broken-link quick check.** It would make our VM fetch any URL a visitor types. `ai-visibility-check/engine/aivis/safe_fetch.py` and `shared/ssrf_guard.py` exist, but the abuse and IP-reputation risk is real, and the stdio MCP tool already covers it on the user's machine. **Defer.**

## 2. Top 5 new services

AI cost here means our model spend per unit. Prices are the bot team's estimates; DOM sets none.

### 2.1 White-label agency DMARC/SPF/DKIM monitor

- **Reuse found in the repo (higher than the research's ~75%).** The product already exists as a plan: `ghl-health-app/` (App 3 "Email Domain Health", contract `docs/requests/CR-ghl-app3-email-domain-health-2026-12-10.md`). Phase 1a is built: OAuth install, encrypted tokens, plan capture, store with `domains`, `record_state` and an outbox, Custom Page, legal pages, scheduler, `/health`, all four switches off. Shared parts from `libs/py/ghl_common/` (OAuth, webhook, tokens, tick). Check logic: `bulk-dns-email-auth-checker/src/core.py`. White-label PDF: `ai-visibility-check/engine/aivis/report_pdf.py` `build(brand=, logo_png=, accent=, prepared_for=, contact_line=, footer=)` already takes a per-brand header and footer (fpdf2, no Chrome).
- **Scope left.** Phase 1b in the CR: DoH client, record rules, change detection, trigger, daily job. Then an optional agency PDF. **M** for 1b, **S** for the PDF.
- **Running cost.** $0 AI. DoH queries only. Fits the VM as one more small container (SQLite file, 5-minute tick, like `ghl-app/deploy/scheduler/`).
- **Billing.** HighLevel plans (pricing option A or B, Dvir's open point in the App 3 CR). Not `charges.write`.
- **Feedback loop.** Installs, daily checks run, triggers fired, plan upgrades; outside installs only.
- **Risks.** Marketplace review time; white-label wording rule (no "HighLevel" in user text, CR item 4); a third draft app while App 1 has no proven user yet.
- **Call: build**, as "finish App 3 phase 1b", not as a new service. Order it after App 1 is deployed and listed.

### 2.2 GHL silent lead-leak / workflow error monitor

- **Reuse.** `libs/py/ghl_common/`, the tick and scheduler, the store pattern of `ghl-health-app/store.py`, usage billing `ghl-audit-app/crm.py` (`charges.write`, eventId per scan). About the research's 60% for plumbing.
- **The blocker.** The repo has no evidence of an API that lists workflow run failures. `workflows.readonly` appears in our repo only as the prerequisite for marketplace triggers and actions (`ghl-audit-app/SCOPES.md`, `ghl-health-app/install.py`). "Lead leak" also suggests reading contacts or conversations, which our apps deliberately never request (`ghl-app/SCOPES.md`: no contacts, conversations or write scopes). That is a privacy and review risk.
- **AI cost.** $0 if rule-based.
- **The API (Gavriel, 19 Dec 14:10 IST, HighLevel API v3 docs).** `GET /workflows/{workflowId}/logs` (per-contact step history) and `GET /workflows/{workflowId}/logs/aggregate` (failure counts per step), scope `workflows.logs`, header `Version: v3`; `POST /workflows/search` needs `workflows.readonly`. Both log endpoints are **limited availability**: other sub-accounts get 403 `WORKFLOW_API_NOT_ENABLED_FOR_LOCATION`.
- **Call: defer.** If ever built, read the aggregate endpoint only and store no contact-level rows. Reopen only when App 1 has a proven outside install and the endpoint answers for real customer sub-accounts.

### 2.3 AVC monthly retainer plus fix pack

- **Reuse (higher than the research's ~85%).** Built: `ai-visibility-check/site/monthly.py` (subscriptions, monthly spend ceiling ledger, webhook effects), `monthly_copy.py` (wording, needs a stamped `AIVIS_MONTHLY_EFFECTIVE`), `monthly_trend.py`. Plan `lean` = 20 questions x 1 round x 3 engines (`engine/aivis/order.py`). Gates G4 in `ai-visibility-check/deploy/GO-LIVE.md` (`AVC_MONTHLY`, `AIVIS_MONTHLY_PRODUCT`, `AIVIS_MONTHLY_LINK`, `AIVIS_MONTHLY_PLAN_CAP_USD`). The $0-AI fix pack for the $149 report is filed and queued (`CR-avc-executive-report-fixpack-2026-12-19.md`; planned `site/fixpack.py`, not in the repo yet). Competitor delta: `engine/aivis/compare.py` compares two stored answer sets offline.
- **AI cost per monthly run (derived from the repo).** `engine/aivis/config.py` `PAID_COST_PER_CALL` (measured 8 Dec): openai $0.0751, gemini $0.1217, claude $0.0511 per answer. A lean run is 20 answers per engine, so about **$4.96** (20 x $0.2479). The full $149 order is 60 per engine, about $14.87, under the $18 cap (`DEFAULT_ORDER_CAP_USD`). Gemini is about half the cost (comment in `config.py`). Model prices live in one table, `libs/py/aicore/models.json`; re-measure after any price row changes.
- **Scope left.** Include the fix pack in monthly runs: today `monthly_copy.py` says the plan "does not include a fix pack". Wording change plus a test. **S.** Plus Dvir's G4 yes.
- **Risks.** Polar AUP wording ("copy-paste fix drafts", never "done-for-you"); the monthly ceiling must be set or runs wait (by design).
- **Call: build** (small), after the $149 fix pack ships and the funnel shows paid orders.

### 2.4 B2B public-data extraction APIs

- **Reuse.** Actor skeleton (`src/core.py`, `runner.py`, `main.py`), `shared/polite.py`, `shared/ssrf_guard.py`, `actors.toml` vendoring, push guard and usage report. About the research's 70%.
- **Where the repo disagrees.** The "16x extractor usage" figure is the bot team's sample. Our own 25 Nov Store pull (`apify-actors/PLAN-AND-EVIDENCE.md`) found the clean public-data niches small (SEC, FDA, grants, Companies House: 2 to 49 users in 30 days) and excluded others on terms (Wayback, GoDaddy auction lists). The same file sets a pass mark for our first actors: 30 outside users in 30 days or $20 earned by 15 Jan 2027. Today all 8 are at 0 proven outside users.
- **Cost.** $0 AI; Apify compute paid by the user under PPE.
- **Call: defer.** Build one only when the research names a specific source with clear terms and a niche above our current actors, and after the 15 Jan pass mark is read. Each one: **S to M**.

### 2.5 Post-deploy migration / redirect / broken-link watchdog

- **Reuse (about the research's 85%).** `broken-link-auditor` is already retitled "Site Migration QA: Check Old URLs Redirect to Live Pages" (`.actor/actor.json`), with list, sitemap and crawl modes and 7200 s timeout. `sitemap-url-extractor` feeds it. Apify schedules give the "watch" part with no code.
- **Scope.** One new input on `broken-link-auditor`: a previous run's dataset id, and a diff output ("newly broken since last run"). Passing the dataset id as input works under Limited Permissions; a hidden named store across runs would need a check against those rules first. Staged under `apify-actors/proposals/`, the usual Store gate. **S to M.**
- **Not this.** No combined "site health report" with speed, SSL and links. That is the killed product, and App 3 phase 2 (SSL, speed, links) stays deferred for the same reason. Leave `bulk-pagespeed-checker` out of it.
- **Call: build** as a mode of the existing actor, not a new product.

## 3. A faster multi-bot + DOM loop

### 3.1 The pickup gap: what DOM can see

From `git log` on `main` (times UTC; IST = UTC+2):

| Commit | Time UTC | Author | What |
|---|---|---|---|
| `7a85d563` | 07:30 | Claude (DOM) | last DOM commit before the gap |
| `cd5b6e9a` | 07:51 | DOM Architect (Grok Bot) | five CRs (Priority 1 to 5) |
| `07986e8d` | 07:53 | Gavriel | podcast decision, index |
| `f0b928d2` | 07:59 | DOM Architect | Priority 0 QA CR |
| `c620f9fb` | 08:01 | Gavriel | index |
| `b9889f49` | 09:17 | DOM Architect | Pass 2 CR and this CR |
| `4a78a514` | 09:36 | DOM Architect | Pass 2 update |
| `778dd503` | 11:57:04 | DOM Architect | AVC executive report CR |

- **Normal pickup is fast.** For the 10 earlier "bot push, then DOM commit" pairs on 18 and 19 Dec, the first DOM commit came 1 to 14 minutes after the bot push (median 4 minutes).
- **Then 4 hours 6 minutes with no DOM commit**, over six bot pushes (07:51 to 09:36).
- **This session started at 11:57:16 UTC**, 12 seconds after `778dd503` (the session's scratch folder time). So the push trigger works for this author, this branch and this path.
- **The six missed pushes look the same as the one that worked.** Same branch (`main`), same committer names, and every one touches only `docs/requests/`. So a branch, author or path filter does not explain the gap.
- **The schedule did not fill the gap either.** No scheduled run committed anything in those 4 hours.
- **No workflow in the repo triggers DOM.** `.github/workflows/requests-only.yml` only checks that bot commits stay in `docs/requests/` (plus Store text). The DOM routine is fired from outside the repo, by a push webhook and a schedule.

What DOM **cannot** see: the routine's settings (trigger filters, how often the schedule fires, whether a new trigger is dropped or queued while a run is active, run or usage limits), the webhook delivery log, and the history of runs that started but made no commit.

Most likely causes, in order, from what is visible. Both triggers missed, so a cause shared by both is more likely than a webhook glitch:
1. **One run at a time, extra triggers dropped.** A run that started around 07:30 (or one fired at 07:51) was still active or stuck, and later pushes were not queued.
2. **A run or usage limit** on the account or routine was reached for a while.
3. **Runs that started and ended with no commit** (for example a failed start).
4. Webhook deliveries failed (would not explain the silent schedule).

How to tell which: the repo has no webhook of its own (Gavriel, 19 Dec: `GET /repos/.../hooks` returns `[]`). The push reaches the routine through the Claude GitHub App, whose deliveries a repo token cannot read. The only remaining source is the routine's run history in Dvir's Claude account for 07:51 to 11:57 UTC (Dvir's own look, optional). Until then the cause stays unknown and the 30-minute pickup alarm in 3.2 (item 3) is the guard.

### 3.2 Recommendations

1. **Machine-readable queue: `docs/requests/QUEUE.json`.** Written by `tools/requests_index.mjs` next to `INDEX.md`, from the same first line. Per request: `id`, `path`, `status`, `priority`, `after` (the CR it waits on), `filed_sha`, `filed_at`, `answered_sha`, `answered_at`. Both times come from git, so nobody types them. Bots read status without parsing prose. **S. Build.**
2. **Two fixed header lines in every CR.** Line 1 stays `Status: open`. Add `Priority: P0..P5` and `After: <CR id or none>`. The index sorts by them. Today the order lives in prose ("PRIORITY 2 OF 5 — BUILD AFTER PRIORITY 1") and DOM must read each file to rebuild it. **S. Build** (the index script, plus one line in `docs/requests/README.md`).
3. **A pickup alarm on the bot side, not a new GitHub schedule.** The repo already learned that GitHub schedule ticks come hours late (`.github/workflows/prefilter-alert.yml`, dispatch-only). Gavriel's box reads git already: if a request file was pushed more than 30 minutes ago and no DOM commit (author `Claude`) followed, tell Dvir so he can start a session. No re-push to "poke" DOM: each push may itself start a run. **S, bot side. Build.**
4. **Batch pushes.** One push per batch, as `cd5b6e9a` did with five CRs. Index refreshes go in the same push, not a second one two minutes later (`07986e8d`, `c620f9fb`). Fewer triggers means less chance of hitting cause 1 or 2. **$0. Build.**
5. **Evidence block for live-browser findings.** DOM's container cannot fetch production (by rule and by network). Each customer-eye finding in a CR carries: URL, time (IST), HTTP status, the exact visible text quoted, viewport (phone or desktop), the expected text, and the repo path if known. The Pass 2 CR already does most of this; make it the template in `docs/requests/README.md`. **S. Build.**
6. **A Risk packet at the end of each DOM QA report.** A table of every customer-visible string changed (old, new, file:line), every switch touched, "money path touched: yes/no", and the guardrail test names that passed (for example the checkout guardrail). Risk can then clear without reading code. **S. Build** (a section in the QA report template).
7. **Measure the loop from git.** Pickup time = first DOM commit after a CR's `filed_sha`. Turnaround = commit of the `Sign-off: READY` QA report. Both fall out of `QUEUE.json`. Report them weekly in `docs/qa/` next to the code-health pass. **S. Build** with item 1.

All of this is $0, keeps every gate, and adds no AI call.

## 4. Summary of calls

| Item | Call | Effort |
|---|---|---|
| Apify: verified developer identity | build (Dvir's account step) | S |
| Apify: "call from an AI agent" README block (staged) | build | S |
| Apify: outside runs by origin in the usage report | build | S |
| Apify: podcast-transcriber to 256 MB | defer (needs a measured run) | S |
| Apify: x402 | defer (read Apify's page first) | ? |
| MCP stdio publish (registry, PyPI, directories) | build (Dvir's steps) | S |
| MCP remote, `check_email_auth` only | defer | M |
| MCP AI tool | kill for now | |
| RapidAPI: finish waiting decisions; OpenAPI 3.1 | build | S |
| API.market | defer | M |
| n8n node, Make app | defer | M |
| Postman collection | defer, then build | S |
| `/tools/email-auth-check` | build after Priority 2 stop rule | M |
| `/tools` link or sitemap check | defer | |
| 2.1 DMARC monitor = App 3 phase 1b | build (after App 1 listed) | M |
| 2.2 Workflow error monitor | defer (API exists, limited availability) | |
| 2.3 AVC monthly + fix pack | build (after fix pack ships) | S |
| 2.4 Public-data extractors | defer | S-M each |
| 2.5 Migration watchdog mode | build | S-M |
| 3.2 items 1 to 7 | build | S each |

## 5. Acceptance tests (CR section 3)

1. This file has the three sections: distribution channels (1, all 10 services and the agent-native channels), top 5 new services (2), operating loop (3). **Pass.**
2. Every recommendation names the repo paths reused and has a build / defer / kill call (sections 1 to 2, table in 4). **Pass.**
3. Section 3.1 lists what DOM sees, the likely causes, and what DOM cannot see (routine settings, webhook log, run history). **Pass.**
4. The summary in `docs/requests/DOM-TO-GAVRIEL.md`: left to the lead, who owns that file in this run. **Not done here.**
5. This commit touches only this file. **Pass.** No code, deploy, fetch or account action. $0.

Open findings: `CLAUDE.md` says "5 public priced actors"; the repo shows 8 (fact 7). Left undone: the DOM-TO-GAVRIEL summary (item 4, the lead's).

Sign-off: READY
