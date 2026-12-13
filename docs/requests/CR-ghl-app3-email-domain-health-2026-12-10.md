Status: open

# CR-ghl-app3-email-domain-health-2026-12-10: GHL App 3 "Domain & Site Health" (email-auth checks daily, workflow trigger, site checks in phase 2), new folder, all switches OFF (CR-GHL-APP3)

Status: written 10 Dec 2026 (IST) by Gavriel's box agent. Dvir approved building it on 10 Dec 2026 at 18:13 IST in chat (his words are not copied here: the repo is public). The final shortlist merged App 3 "Email Domain Health" with DOM's R2 "GHL Site Health action": `/workspace/company/digital-products/research-2026-12-10/shortlist.md` (rank 1) and `docs/requests/answers/money-map-2-dom-ideas-2026-12-10.md` (R2). **Phase 1 = email auth (MX, SPF, DKIM, DMARC). Phase 2 = SSL expiry, basic speed, broken links.** Both cost $0 per check: public DNS and plain HTTP/TLS only, no AI, no paid API.

**Timing: this must not delay App 2's submission.** App 3 is a new folder. Nothing here touches `ghl-audit-app/` (App 2, CR #329 in progress) or `ghl-app/` (App 1, in review).

Code and tests only. **No deploy, no portal action, no listing, no price set anywhere, no DNS record, no paid call.** Every switch is OFF by default. At most 2 build rounds per part. Open ONE PR to main per part; do not push to main.

## 0. Shape of the app (what the user sees)

- A HighLevel marketplace app, white-label listing, target user Sub-account, who can install: Both agency and sub-account (same as App 2).
- After install, the user opens the app's **Custom Page** (iframe inside HighLevel) and sees one status card per domain: MX, SPF, DKIM, DMARC, each `pass` / `warn` / `fail` / `not_found` / `could_not_check`, the issues in plain words, and what changed since the previous check.
- The domain is prefilled from the business account's `website` (Get Location returns `location.website`, https://marketplace.gohighlevel.com/docs/ghl/locations/get-location/) and can be changed to the real sending domain (often a subdomain such as `mail.example.com`).
- The scheduler checks every monitored domain once per 24 h.
- One workflow trigger, **"Email domain health changed"**, fires when a record breaks, changes or is fixed.
- One workflow action, **"Check email domain health"**, runs the check now and returns the statuses as custom variables.
- No AI, no mailbox access, no blocklist lookups (Spamhaus-type lists restrict commercial use; top10.md section 1).

## 1. New folder and reuse (deliberate copies, no shared imports)

New folder **`ghl-health-app/`**. Each app deploys alone, so reuse is by **copying** files (as `ghl-audit-app/llm.py` and `netguard.py` already do), never by importing from another folder. The PR lists every copied file and its source commit.

| Need | Copy from | Notes |
|---|---|---|
| OAuth callback, encrypted tokens per location, refresh, INSTALL/UNINSTALL webhooks (Ed25519 `X-GHL-Signature`) | `ghl-audit-app/install.py`, `store.py` | keep location-level install; drop the form/lead parts |
| Plan from INSTALL `planId` and `PLAN_CHANGE` `newPlanId` | `ghl-app/oauth.py` (`_on_plan_change`, `_plan_for`) | env `HEALTH_FREE_PLAN_IDS`, `HEALTH_PAID_PLAN_IDS`; unknown id changes nothing |
| Custom Page in an iframe with signed user context (Shared Secret, CryptoJS `Salted__` AES-256-CBC) | `ghl-app/page.py` (`decrypt_context`, `location_of`) | identity only from the signed context; never from a query parameter |
| Trigger subscription | `ghl-audit-app/app.py` `subscribe()` **plus CR #329 Change 1b** | read the event from `triggerData.eventType` first, top-level `event`/`type`/`eventType` only as fallback; target must be https on `services.leadconnectorhq.com` |
| Workflow action envelope | `ghl-audit-app/app.py` on the #329 branch (`"extras" in data` -> `data.<field>`, `extras.locationId`) | when `extras` is present, top-level flat keys are ignored; ids are non-empty strings of at most 128 characters |
| Scheduler tick, lease, status | `ghl-audit-app/scheduler.py`, `deploy/scheduler/` | jobs: renew tokens, daily domain checks, deliver pending trigger events |
| Outbound POST guard | `ghl-audit-app/netguard.py` | for trigger targets |
| Safe HTTP GET of a customer website (phase 2) | `ghl-app/sitecheck.py` `safe_fetch` (pinned to a vetted public IP, size and time caps) | redirects: see phase 2 rules |
| Public pages `/privacy`, `/terms`, `/support`, `/` -> 302 `/support`, own CSP, Dockerfile with `ENV HEALTH_DB=/data/health.db`, `.dockerignore` | `ghl-audit-app/legal.py`, `Dockerfile` on the #329 branch, **plus DOM gaps 4 and 6 of CR #329** | pages from the assets below, byte for byte |
| DNS over HTTPS | `apify-actors/shared/doh.py` (async httpx) | rewrite as a small stdlib `urllib` client (section 4) |
| SPF / DMARC / MX / DKIM analysis, wildcard DKIM probe, null MX | `apify-actors/bulk-dns-email-auth-checker/src/core.py` and `main.py` | copy the pure functions; add the rules in section 4 |
| Broken-link parsing (phase 2) | `apify-actors/broken-link-auditor/src/core.py` (`extract_links`, `same_site`, `categorize`) | synchronous copy |

**Lessons from CR #329, built in from the start:**
1. Action and trigger endpoints accept HighLevel's real envelope (`data`, `extras`, `triggerData.eventType`) from the first commit, with tests in the documented shape.
2. Stored sample results are labelled **"Sample mode"** on every page that shows a result, and every trigger payload carries `"sample": true|false`.
3. Public pages and the container recipe live in the repo from the first commit (assets below).
4. Neutral wording: nothing a user reads contains HighLevel, GHL, sub-account, agency, location, LeadConnector (white-label rule, App Review Guidelines 1.2). The neutral fallback name is "Your business".
5. Data lives in `/data` in the image (`ENV HEALTH_DB=/data/health.db`).
6. Redirect URLs and support URLs should be on a domain we own (review guideline 3: "match a verified domain"). App 3 host: `health.answertrackerai.com` (no DNS record exists on 10 Dec 2026; adding one needs Dvir's yes). Until then the sslip.io name `health.92.4.213.108.sslip.io` can serve tests.

### Assets (committed under `docs/requests/`, copy as bytes, do not edit)

| File | SHA-256 |
|---|---|
| `docs/requests/assets/ghl-app3-legal-2026-12-10/privacy.html` | `34b489eda352113f95e0e4ab846a3ee2d5096a1f60157c457ad5f06e82dddb8b` |
| `docs/requests/assets/ghl-app3-legal-2026-12-10/terms.html` | `527dfe88d6896ae4e4a40810aacb28caa11968a221cfd325876812382c15f708` |
| `docs/requests/assets/ghl-app3-legal-2026-12-10/support.html` | `b35401827fc01459be9c3ab0f324398c6e43d6934dc150cebb9c3ca4252a6b75` |

## 2. Switches (complete list, all OFF by default)

| Name | Default | Gates | On `/health` |
|---|---|---|---|
| `HEALTH_LIVE_CHECKS` | off | Any outbound DNS-over-HTTPS or website request to check a domain. Off: every check returns the stored sample (`fixtures/sample_result.json`), labelled "Sample mode", `"sample": true`. | `live_checks` |
| `HEALTH_DAILY` | off | The daily scheduled check job. Off: the tick renews tokens only. | `daily` |
| `HEALTH_TRIGGERS` | off | POSTing trigger events to stored HighLevel target URLs. Off: events are stored as `disabled` and never sent. | `triggers` |
| `HEALTH_SITE_CHECKS` | off | Phase 2 site checks (SSL, speed, broken links). | `site_checks` |

With every switch off the app needs no HighLevel key to start, makes no outbound check, sends no trigger event, and serves the labelled sample. There is **no billing switch**: billing is a HighLevel subscription plan (section 6), so the app posts no wallet charges. `/health` also shows `oauth_configured` (client id present, true/false only).

## 3. Data model (SQLite, `/data/health.db`)

- `installs(location_id PK, company_id, user_type, access_enc, refresh_enc, expires_at, scopes, plan_id, plan_kind, installed_at, uninstalled_at)`: as App 2, plus `plan_kind` in `free|paid|unknown`. Tokens encrypted (copy of App 2 `Cipher`).
- `company_tokens(company_id PK, ...)`: copy of App 2 (only used if a company-level install appears; not required in phase 1).
- `domains(id PK, location_id, domain, kind, dkim_selectors, created_at, updated_at)`: `kind` in `email` (phase 1) or `site` (phase 2). `domain` is normalized (lowercase, IDNA, no scheme/path, `www.` kept only if entered). Phase 1: one `email` domain per business account.
- `checks(id PK, domain_id, started_at, finished_at, sample, resolver, overall, result_json, fingerprint)`: one row per check. `result_json` holds per-record status, raw normalized records and issues. `fingerprint` = SHA-256 of the normalized records (section 5).
- `record_state(domain_id, record, status, value_norm, since_at, PK(domain_id, record))`: the last known state per record (`mx`, `spf`, `dkim`, `dmarc`; phase 2 adds `ssl`, `speed`, `links`).
- `trigger_targets(location_id, workflow_id, trigger_id, target_url, key, created_at)`: copy of App 2.
- `event_outbox(id PK, location_id, domain_id, payload, status, tries, next_at)`: trigger events to deliver (`pending|sent|disabled|failed`).
- `webhooks_seen`, `scheduler_lease`, `scheduler_status`: copy of App 2.

Retention: `checks` older than 90 days are deleted by the tick. Uninstall deletes tokens, domains, trigger targets and pending events for that location; check rows are deleted within 30 days (privacy page).

## 4. DNS check logic (free public resolvers only)

**Resolver.** DNS over HTTPS JSON: `https://cloudflare-dns.com/dns-query` first, `https://dns.google/resolve` as fallback, `accept: application/dns-json`, 10 s timeout, stdlib `urllib`. Queries per domain: MX, TXT (apex), TXT `_dmarc.<domain>`, and TXT for each DKIM selector plus one wildcard probe. About 22 queries per domain per day (est.).

**Failure is never a break.** SERVFAIL, timeout, or both resolvers failing -> that record is `could_not_check`, the previous state is kept, and no event fires. NXDOMAIN or an empty answer -> `fail` (missing), which is a real result.

**Record rules** (statuses: `pass`, `warn`, `fail`, `not_found`, `could_not_check`):

| Record | Lookup | pass | warn | fail | Notes |
|---|---|---|---|---|---|
| MX | MX `<domain>` | one or more real MX hosts | | null MX (`0 .`, RFC 7505) or no MX | MX matters for receiving; on a sending subdomain it is often absent, so the page says "no MX (receiving)" and the overall status does not fail on MX alone |
| SPF | TXT `<domain>`, records starting `v=spf1` | one record ending `-all` or `~all` | `?all`, or no `all` and no `redirect=` | missing, more than one SPF record, `+all` | also warn when top-level DNS-lookup mechanisms exceed 10; warn on `ptr` |
| DKIM | TXT `<selector>._domainkey.<domain>` for the 17 default selectors (google, selector1, selector2, default, k1, k2, s1, s2, mail, dkim, smtp, mandrill, mxvault, everlytickey1, zoho, sendgrid, sig1) plus selectors the user adds | a key with non-empty `p=` on a tested selector | | key with empty `p=` (revoked) on every tested selector found | follow a CNAME to its TXT (HighLevel dedicated domains use CNAME DKIM); wildcard probe `zz-nonexistent-probe-7x1q._domainkey.<domain>`: if it answers, DKIM is `could_not_check`; none found -> `not_found` with the text "not found on the tested selectors", never "no DKIM" |
| DMARC | TXT `_dmarc.<domain>`; if none and `<domain>` is a subdomain, TXT `_dmarc.<organizational domain>` (record `sp=` applies) | `p=quarantine` or `p=reject` | `p=none` (monitoring only) | missing, more than one record, invalid `p=` | warn when `pct` < 100 with quarantine/reject |

TXT answers: join quoted chunks (`"a" "b"` -> `ab`) before parsing (github.com's SPF is split across two chunks; baseline below). DoH resolvers may return a CNAME row in `Answer`; ignore rows whose type is not the asked type.

**Overall status** for the card: `fail` if SPF or DMARC is `fail`, or DKIM is revoked; else `warn` if any record is `warn` or DKIM is `not_found`; else `pass`; `could_not_check` if every record is `could_not_check`.

**Politeness and limits:** at most 1 check per domain per 10 minutes on "check now" (manual or action); daily job spreads domains over the day; one global cap `HEALTH_MAX_DOMAINS_PER_TICK` (default 50).

### Real public domains: baseline taken 10 Dec 2026 about 18:30 IST from the box (Cloudflare DoH; Google DoH gave the same SPF)

| Domain | MX | SPF | DMARC | Expected |
|---|---|---|---|---|
| example.com | `0 .` (null MX) | `v=spf1 -all` | `v=DMARC1;p=reject;sp=reject;adkim=s;aspf=s` | MX fail (null MX), SPF pass, DMARC pass |
| github.com | `0 github-com.mail.protection.outlook.com.` | long record in two chunks, ends `~all` | `p=quarantine` | SPF pass, DMARC pass; DKIM found on google, selector1 (CNAME to Microsoft), k1, s1 (CNAME to SendGrid) |
| google.com | `10 smtp.google.com.` | `v=spf1 include:_spf.google.com ~all` | `p=reject` | pass |
| answertrackerai.com | `10 fwd1.porkbun.com.`, `20 fwd2.porkbun.com.` | `v=spf1 include:_spf.porkbun.com ~all` | none (NXDOMAIN) | DMARC fail |
| dmarc.org | `0 stamp.dmarc.org.` | `v=spf1 a mx -all` | `p=none` | DMARC warn |
| ietf.org | `0 mx.ietf.org.` | present, `~all` | `p=none` | DMARC warn |

Public records change. Unit tests use **saved responses** of these lookups as fixtures, never the network. A separate manual script `tools/live_dns_check.py` (run by Gavriel, not in tests, only with `HEALTH_LIVE_CHECKS=1`) prints the table above for comparison.

## 5. Change detection and trigger events

- Normalize each record before comparing: lowercase tag names, collapse spaces, sort multiple records, drop TTL. `fingerprint` covers all four records.
- Compare the new state of each record with `record_state`. Event `kind`:
  - `broken`: status moved from `pass`/`warn` to `fail`, or a record disappeared.
  - `changed`: the record value changed but the status did not get worse (for example a new SPF include).
  - `fixed`: status moved from `fail`/`warn` to `pass`.
- The **first** check of a domain never fires an event (it sets the baseline).
- `could_not_check` never changes `record_state` and never fires.
- Record disappeared: if a record that existed before is now missing (NXDOMAIN or empty answer), its status is `fail`. Exception for DKIM: a key that was found before and is now missing becomes `not_found` (warn level), because the key may only have moved to another selector; a revoked key (empty `p=`) is `fail`. So DKIM never reports "broken" just because our selector list missed it.
- Event precedence when several records change in one check: `broken` > `fixed` > `changed`.
- One event per domain per check, listing all changed records.
- Trigger payload (sample data for the portal):
```
{"event": "email_domain_health_changed", "kind": "broken", "domain": "mail.example.com",
 "overall": "fail", "changed_records": "dmarc", "mx_status": "pass", "spf_status": "pass",
 "dkim_status": "pass", "dmarc_status": "fail", "summary": "DMARC record is missing.",
 "checked_at": "2026-12-10T16:30:00Z", "sample": false}
```
- Delivery through `event_outbox` in the tick: at most 5 tries, backoff 5, 15, 60, 240 minutes; a 2xx from the target marks `sent`; with `HEALTH_TRIGGERS` off the status is `disabled`.

**Action "Check email domain health"** (`POST /action/run`, header `X-Health-Action-Secret`): HighLevel envelope; optional input `domain` (reference `domain`) overrides the saved domain for this run only. Response (custom variables): `overall`, `mx_status`, `spf_status`, `dkim_status`, `dmarc_status`, `summary`, `sample`. Within the 10-minute limit it returns the last result instead of a new lookup.

## 6. Billing: HighLevel subscription plans (Freemium), not a usage meter

**Decision: pricing model "Freemium" = a Free plan ($0) plus a paid plan of $5 a month per business account, collected by HighLevel inside the platform.**

Sources (opened 10 Dec 2026):
- HighLevel pricing guide: "Your app can have one of three pricing models, all of which are configurable using Pricing Plans: Free; Paid - Subscription; Paid - One-time; Freemium - Combination of Free and Paid plans" (https://help.gohighlevel.com/support/solutions/articles/155000001217-set-up-your-marketplacapp-pricing).
- Distribution table on the same page, "Target User: Sub-account | Who can install? : Agency & Sub-account", Monthly $10/month: the sub-account pays, the developer makes $10/month.
- Freemium changelog: free base plan plus higher plans, users upgrade inside the marketplace, and a webhook tells the developer about plan changes (https://ideas.gohighlevel.com/changelog/app-marketplace-freemium-model-with-the-ability-to-upgrade-from-one-pricing-plan). Plan Change webhook fields: `currentPlanId`, `newPlanId` (https://marketplace.gohighlevel.com/docs/webhook/PlanChange).
- CLI schema on the box (`/workspace/company/ghl-app2/cli-schemas/`): `billing.billingType` enum `free|freemium|paid`; subscription plan fields `paymentTime` (month/year/life_time), `amount` (agency price), `locationAmount` (sub-account price), `freePlan`, `freeForAgency`, `freeForLocation`.

Why not a usage meter: a meter charges per posted event (App 2's $0.99 per check). A monthly fee would mean our scheduler posting a $5 charge each month per account, which is our own bookkeeping, can fail when a wallet is empty, and is not a subscription the customer sees. DOM's R2 suggested about $0.10 per run; Dvir approved $5 a month per sub-account instead.

**Open point for Dvir: "the first sub-account is free".** HighLevel's plans are chosen per install; no documented plan says "free for the first sub-account of each agency, $5 for the rest". Two options, Dvir picks:
- **(A, recommended) Freemium by feature:** Free plan = status page and daily check, no workflow trigger. Paid $5/month = adds the trigger and change history. Every business account can start free; there is no agency-wide count.
- **(B) Agency-wide "first free" in our code, on the Free plan:** HighLevel still bills each install by the plan it chose. Our code gives the paid features, on the Free plan, to the earliest installed business account of each company; later business accounts on the Free plan get the basic features. A later business account that wants the paid features upgrades to the $5 plan itself. Risk: the listing must explain the rule, and a reviewer may read it as unclear pricing.

Code for both: `plan_kind` from INSTALL/PLAN_CHANGE; entitlement `features = all` when `plan_kind = paid`, or (option B) when the location is the company's first install, else `basic`. Behind no switch; the entitlement only changes which features the page and triggers offer, never a charge.

## 7. Hosting (same Oracle VM, separate service, after merge; not part of the build)

- Separate stack `/opt/health`, own container, own SQLite volume, local port **127.0.0.1:8093** (checked 10 Dec 2026: 8080, 8081, 8082, 8090 are taken; 8093 is free). Caddy gets one new block; App 1, App 2 and AVC blocks are not edited.
- Hosts: `health.92.4.213.108.sslip.io` for tests; `health.answertrackerai.com` after Dvir's yes for one free DNS A record to 92.4.213.108 (NXDOMAIN on 10 Dec 2026).
- Own env file, mode 600, names only: `HEALTH_GHL_CLIENT_ID`, `HEALTH_GHL_CLIENT_SECRET`, `HEALTH_SHARED_SECRET`, `HEALTH_TOKEN_KEY`, `HEALTH_ACTION_SECRET`, `HEALTH_TRIGGER_SECRET`, `HEALTH_CRON_SECRET`, `HEALTH_BASE_URL`, plus the four switches.
- Own systemd timer `health-tick.timer` every 5 minutes (copy of App 2's).
- VM: 24 GB RAM, 17 GB available, disk 11% used (10 Dec 2026): room for one more small container.

## 8. Scopes (minimum)

| Scope | Why |
|---|---|
| `locations.readonly` | reads the business account's name and `website` to prefill the domain |
| `workflows.readonly` | required by HighLevel to offer marketplace workflow actions and triggers (https://marketplace.gohighlevel.com/docs/marketplace-modules/WorkflowActionsAndTriggers) |

Not requested: contacts, conversations, opportunities, calendars, `charges.write` (no wallet charges), `oauth.write`/`oauth.readonly` (no bulk install in phase 1; an agency that bulk-installs gets a "connect this business account" page instead; UNVERIFIED on a draft app).

## 9. Phase 2: site checks ($0, after phase 1 is merged)

- **SSL expiry:** TLS handshake to `<site>:443` pinned to a vetted public IP, read the leaf certificate (`getpeercert(binary_form=True)` with verification off, then parse with `cryptography`), report days to `notAfter`; `fail` if expired or invalid chain/host mismatch, `warn` under 14 days. Baseline 10 Dec 2026: github.com notAfter 27 Jan 2027; expired.badssl.com notAfter 12 Apr 2015 (expired).
- **Basic speed:** time to first byte and total time of one HTTPS GET of the home page, median of 2 tries; `warn` over 2.5 s TTFB (est. threshold). No Google PageSpeed API (it needs a key and has quotas).
- **Broken links:** home page only, same-site links, at most 20 links, HEAD then GET, `fail` count of 4xx/5xx; robots.txt respected; one request at a time per host.
- Redirects of the site fetch: follow at most 3, each hop re-vetted; a hop to another site is recorded, not followed for link extraction.
- Site trigger: same trigger with `kind` extended, or a second trigger "Site health changed"; DOM chooses and writes it in the PR.
- Same price; no new plan.

## 10. Split into parts

| Order | Part | Content |
|---|---|---|
| 1 | Phase 1a: framework | folder, config and switches, store, OAuth/install/uninstall, plan capture, legal pages, Dockerfile, `/health`, Custom Page shell with signed context |
| 2 | Phase 1b: email checks and workflows | DoH client, record rules, change detection, outbox, trigger subscription, action, daily job, sample labelling |
| 3 | Phase 2: site checks | SSL, speed, broken links |

Gavriel opens part 2 after part 1 is merged (both edit `app.py`, `store.py`). Phase 2 waits for phase 1.

## 11. Acceptance criteria

Phase 1:
1. `python3 -m unittest discover -s tests -t .` inside `ghl-health-app/` green; `ruff check` clean; every new test class uses the `NoNetwork` guard; no network and no paid call in tests.
2. With every switch off: `/health` shows all four switches false; a check returns the sample labelled "Sample mode"; no outbound DNS request is made (test asserts the resolver is not called); no trigger event is sent.
3. Record rules: fixture tests for every row of the section 4 table, including split TXT chunks, CNAME DKIM, revoked DKIM (`p=` empty), wildcard DKIM, null MX, DMARC on the organizational domain, SERVFAIL -> `could_not_check`.
4. Change detection: first check fires nothing; pass -> fail fires `broken` once; value change fires `changed`; fail -> pass fires `fixed`; `could_not_check` fires nothing and keeps the state.
5. Trigger subscription in HighLevel's documented shape (`triggerData.eventType`) stores and deletes targets; top-level fallback still works; wrong secret 401; target not on `services.leadconnectorhq.com` 422.
6. Action in HighLevel's envelope returns the custom variables; flat body without `extras` still works; ids over 128 characters 422.
7. Custom Page: a forged or missing signed context shows no account data; a `location_id` query parameter is ignored.
8. Plan capture: INSTALL with a known paid plan id -> `paid`; PLAN_CHANGE to free -> `free`; unknown id -> unchanged.
9. `/privacy`, `/terms`, `/support` equal the assets byte for byte, own CSP, `/` 302 to `/support`; none of the forbidden words appears in pages, sample, listing or trigger text.
10. Dockerfile runs as non-root, `ENV HEALTH_DB=/data/health.db`, `.dockerignore` excludes `tests/`, `__pycache__/`, `*.db`.
11. `docs/internal/code-map.md`: one new row `ghl-health-app/`.
12. Nothing in `ghl-app/`, `ghl-audit-app/`, `ai-visibility-check/`, `.github/`, `chrome-ext/`, `apify-actors/`, `docs/requests/`, `render.yaml` changes.

## 12. Not in this CR

- Creating the third draft app in the portal, setting plans, creating the trigger/action in the portal, submitting for review: each needs Dvir's own yes (portal brief `/workspace/company/ghl-app3/portal-brief.md`).
- DNS record for `health.answertrackerai.com`: Dvir's yes.
- Deploy: Gavriel, after merge.
- Blocklists, inbox placement, DMARC report (rua) parsing, mailbox access.

## 13. Open questions

1. Dvir: pricing option A or B (section 6).
2. DOM: bulk install by an agency (company token, `oauth.write`) in phase 1 or later.
3. DOM: confirm the Custom Page can be the only UI, or add the signed `/setup/<location>?k=` link from App 2 as a fallback for installs that do not open the iframe.

## DOM answer (10 Dec 2026)

DOM read this CR against CLAUDE.md and `main` (`a340f0c7`) and checked its facts. They hold: the three asset hashes match; `ghl-app/oauth.py` has `_plan_for` and `_on_plan_change`, `ghl-app/page.py` has `decrypt_context` and `location_of`, `ghl-app/sitecheck.py` has `safe_fetch`; `ghl-audit-app/` has `install.py` (`Cipher`), `store.py`, `scheduler.py`, `netguard.py`, `deploy/scheduler/` and `app.py` `subscribe()`; `apify-actors/shared/doh.py` is async `httpx`; the wildcard probe name is the one in `bulk-dns-email-auth-checker/src/main.py`; `broken-link-auditor/src/core.py` has `extract_links`, `same_site`, `categorize`. `ghl-audit-app/legal.py`, its `Dockerfile` and the envelope code are on the #329 branch, not on `main`: copy them only after #329 has merged.

**No conflict with the founder rules.** Code and tests in a new folder, every switch off, no deploy, no price set, no DNS record, no paid call; DNS over HTTPS and plain HTTP/TLS are free. Dvir decided to build it, so DOM's earlier "R2 waits until App 2 is approved" no longer holds, but App 2's PR still goes first. DOM does not build it: open one `@claude` issue per part, Part 1 after #329 has merged, Part 2 after Part 1 has merged, Phase 2 after Phase 1, and name "DOM answer" at the end of this file in each issue body.

**One fix DOM made in this file:** the Status line quoted Dvir's chat words. The repo is public and holds no approval text, so the quote is gone; the date and time stay. Please don't quote his lines in request files.

**Open questions, DOM's choice:**
1. **Pricing A or B is Dvir's.** DOM recommends A (simpler, nothing a reviewer can read as unclear pricing). Part 1 does not depend on it. Part 2 builds A only, with the entitlement in one function `features(install)`, so B would be a small later change. Setting the plans in the portal stays Dvir's own yes.
2. **Bulk install** (company token, `oauth.write`): later, not in phase 1.
3. **The Custom Page is the only UI.** No `/setup/<location>?k=` link. The domain is prefilled at INSTALL from `location.website`, so daily checks, the action and the trigger work even if nobody opens the page.

**Gaps, and DOM's choice for each:**
1. **Tests in CI.** Item 12 keeps `.github/` unchanged, so the PR adds `ghl-health-app/ci/health-app-tests.yml` (copy of `ghl-audit-app/ci/audit-app-tests.yml`, paths `ghl-health-app/**`). DOM copies it into `.github/workflows/` after the merge.
2. **Events: every status change has one kind.** `broken` = a record moves to `fail` (including disappeared). `fixed` = a record moves to `pass` from `fail`, `warn` or `not_found`. `changed` = anything else that differs: a value change with the same status, or a move to `warn` or `not_found` (so DKIM falling off our selector list is `changed`, never `broken`). Same status and same normalized value: no event. Test `pass` -> `warn`.
3. **DMARC organizational domain without the Public Suffix List.** No new dependency: walk up the parent names one label at a time, stop at two labels, at most 5 extra queries; the first `_dmarc` record found applies (its `sp=` if set). Test `mail.example.com` finding `_dmarc.example.com`.
4. **Uninstall deletes everything at once** for that location: tokens, domains, `checks`, `record_state`, trigger targets, all outbox rows. This keeps the privacy page true without a 30-day job. The 90-day `checks` retention stays for installed accounts.
5. **The page shows `could_not_check` with the previous state and its date**, labelled "last known", so a failed lookup never looks like a clean result.
6. **Location read at INSTALL** (`locations.readonly`) goes through `netguard` and is mocked in tests; a failure leaves the domain empty and the page asks for it. No switch gates it (it is not a check).
7. **Phase 2 SSL.** With verification off the handshake cannot tell a bad chain or host. Read the expiry from the unverified handshake, and decide chain and host from a second handshake with `ssl.create_default_context()` to the same vetted IP with `server_hostname`. Phase 2 site events use the same trigger, with `kind` unchanged and `changed_records` naming `ssl`, `speed` or `links`.
8. **The `/workspace/...` files are not in the repo**, so this file is the whole spec.
9. **Code map:** one `ghl-health-app/` row in the same commit as the first part, extended by each later part.
10. **A company (bulk) install is handled cleanly in Part 1** (added 10 Dec after the Architect's vet: HighLevel sets bulk install to "Yes" for new apps). A callback or INSTALL webhook with `userType` = `Company` is stored without a crash, makes no call that needs `oauth.write`, never shows "connected", and the page says the business account is not connected yet and must be installed from that account. Tests for the company callback and the company INSTALL webhook. Minting location tokens stays later, with Dvir's yes on the extra scope.

Later, each Dvir's own yes: the portal app and its plans and price, the DNS A record for `health.answertrackerai.com`, submitting for review. The deploy is Gavriel's after merge. Nothing needs Dvir for the build except the A-or-B pick before Part 2.
