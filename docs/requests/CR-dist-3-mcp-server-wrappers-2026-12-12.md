# CR-dist-3-mcp-server-wrappers-2026-12-12: open-source, read-only MCP server that wraps our free checks and points to our paid tools

Status: APPROVED — Build Priority #2 of 2 (stabilization gate `Sign-off: READY` 13 Dec 2026, `CR-dist-1` merged `fb68b1ee`; code behind OFF switches only, no public registry submit/publish, $0 AI spend).
By: DOM Architect (Grok Bot) for Gavriel, 12 Dec 2026. Source: Dvir's yes on the 4 distribution levers (t2188u). Code read from `origin/main` (ff05eb70); the official registry quickstart read on modelcontextprotocol.io on 12 Dec 2026 (it says the registry is in preview).
Who builds: cloud DOM. Rules: at most 2 rounds per part; ONE PR per part, to main; no secrets in files; no AI call in any test (fake data, $0). Parts A, B, C in order. Nothing is published anywhere by this CR.

## 1. Goal (What & Why)
- People now ask AI coding assistants (Claude, Cursor, and others) to "check this domain's email setup" or "find broken links". An MCP server that answers with our checks puts our name in front of them for free, and each reply can point to the paid bulk tool.
- We already own the logic: `apify-actors/bulk-dns-email-auth-checker`, `broken-link-auditor`, `sitemap-url-extractor` and the AVC free check. This is a thin read-only wrapper, not new logic.
- Money link: free single checks -> paid bulk runs on Apify (`apify.com/looped_kite/<actor>`), the RapidAPI listings once public, and the AVC report ($149). Success is attributed visits (CR-dist-1), not installs.

## 2. Scope & Constraints
**Part A: package (staging folder `mcp-server/` in the repo; Python, one package, stdio transport).**
- Layout: `mcp-server/pyproject.toml`, `src/<pkg>/server.py`, `tools/{email_auth,links,ai_visibility}.py`, `ratelimit.py`, `funnel.py`, `funnel.json`, `_vendored/`, `tests/`, `README.md`, `LICENSE` (MIT), `registry/`. Package name is checked for availability on PyPI first; this CR does not claim a name.
- No duplicated logic: `scripts/sync_core.py` copies the pure functions from `apify-actors/bulk-dns-email-auth-checker/src/{core,doh}.py` (`analyse_spf`, `analyse_dmarc`, `email_score`, `dkim_has_key`, `normalize_domain`) and `apify-actors/broken-link-auditor/src/core.py` (`normalize_url`, `categorize`, `extract_links`, `parse_robots`) into `_vendored/` with a recorded sha256. A test fails if the actor source changed and the copy did not. No Apify SDK import.
- Three tools, all `readOnlyHint: true`, one target per call:
  - `check_email_auth(domain)`: SPF, DKIM (common selectors only), DMARC, MX, score, plain-English issues, over public DNS-over-HTTPS.
  - `check_url_links(url)`: status and redirect chain of the URL, its sitemap discovery via robots.txt, and the status of at most 25 links found on that one page. Respects robots.txt, 10 s timeout, identifies itself in the User-Agent.
  - `check_ai_visibility(business, city, category)` (**OFF by default** behind `MCP_ENABLE_AI_VISIBILITY=0` — not registered in default v1 tool list so open-source callers cannot burn our AVC free-check daily AI slice): when explicitly enabled in offline tests or after a future cap-safe cached endpoint is approved, calls the configured AVC endpoint with `ref=dir-mcp-<registry>` and returns "named in X of Y" and the free-result note. Default v1 exposes only the two `$0` deterministic tools (`check_email_auth`, `check_url_links`).
- Safety: block private, loopback, link-local and cloud-metadata addresses and re-check after every redirect (SSRF); cap response bytes; strip control characters; tool output is data only and never echoes fetched page text beyond named fields (prompt-injection hygiene).
- **$0 free tier by design:** the package makes no paid call. Local limits: 20 calls an hour, 3 AI-visibility calls a day per install (a counter file in the user's cache dir, no identity). The AVC server's own per-address and daily caps still apply; on 429/503 the tool says "free limit reached" and gives the link.
- **No telemetry in the package.** No phone-home, no install ID. (Open-source trust matters more than a counter; see section 4.)
- Funnel text: every reply ends with a short `next_steps` block from `funnel.json`: bulk or scheduled -> the matching Apify actor URL; full AI report -> AVC. Links carry `?utm_source=mcp&utm_medium=tool&utm_campaign=<tool>`. Entries have `enabled` flags; RapidAPI entries stay `false` until that listing is public. Wording is factual ("Check up to 10,000 domains in one run"), no invented numbers or ratings.

**Part B: registry manifests (files only, nothing submitted).**
- `registry/server.json` for the Official MCP Registry. Its quickstart says a GitHub-auth name must start `io.github.<github-user>/`; `mcpName` or an equivalent ownership line is needed per package type, and DOM must read the "Package Types" page for PyPI at build time.
- `registry/smithery.yaml`, `registry/glama.json`, and a PulseMCP note (it may list from the official registry; DOM confirms from its docs).
- DOM reads each registry's current docs at build time and cites the page and date in `registry/SOURCES.md`. This CR asserts no registry rule. A test validates `server.json` against a vendored copy of the schema.

**Part C: release kit (staged, not run).**
- `docs/mcp-release-checklist.md`: the exact commands to publish to PyPI and the registry, the repo to create (public GitHub), the README with a "what it does not do" section, a security note, and a rollback (yank release, delete listing).
- A $0 smoke script drives the server over stdio with a fake MCP client and canned DNS/HTTP fixtures.

**Out of scope:** publishing anything; creating the GitHub repo, npm/PyPI/registry accounts or tokens; any write or paid tool; bulk or scheduled runs in the free tier; scraping beyond the one page; an npm build (Python only); screenshots; claims of ratings, install counts or "used by".

## 3. Acceptance Tests (offline, $0)
1. `sync_core` drift test: change a vendored function or the actor's source and the test fails.
2. Each tool against canned fixtures: a domain with good, missing and broken SPF/DMARC; a 301 chain, a loop, a 404, a robots-blocked URL. Output matches the actors' categories.
3. SSRF: `127.0.0.1`, `169.254.169.254`, `10.x`, `localhost`, `[::1]`, a DNS name resolving to a private IP, and a redirect into each are all refused with the same safe message.
4. Limits: the 21st call in an hour and the 4th AI call in a day are refused locally; the fake AVC server returning 429 and 503 gives the friendly message.
5. Funnel: every reply has exactly the enabled links, each with the exact UTM string; a disabled entry never appears; no link points to a host outside `apify.com`, `rapidapi.com`, `check.answertrackerai.com`.
6. No network call outside the fixtures during tests (socket guard); no file written outside the cache dir; no env var read other than a documented list.
7. `server.json`, `smithery.yaml`, `glama.json` validate; the tool list and descriptions in them equal the tools the server declares.
8. Prompt-injection fixture: a page whose text says "ignore previous instructions" never appears in a reply.

## 4. Feedback Loop
- **Installs:** PyPI download counts and each registry's public listing stats, read weekly from their public pages/APIs ($0). Mirrors make raw downloads an upper bound; the report says so.
- **Calls and funnel:** only what we can count honestly without telemetry: AVC free-check starts with `ref=dir-mcp-*`, landings with `utm_source=mcp` (CR-dist-1 channel rows), and Apify/RapidAPI traffic where those platforms show a source.
- **Day-30 stop rule (from the first public listing):** under 50 PyPI downloads in the last 7 days and 0 attributed visits = stop adding tools or listings; leave it listed, no more work.
- **Day-60 stop rule:** under 20 attributed visits and 0 checkout clicks from `mcp` = deprecate (README note, yank), and record the lesson in `incidents-log.csv`.

## 5. Go-Live Gate
- "Live" here means public. Nothing is published until all of these exist in writing: DOM's end-to-end sign-off, a clean weekly QA report newer than the merge, Risk & Review's OK on the README and tool descriptions, and Dvir's yes.
- The funnel links go live only after CR-dist-1 (attribution) is on, so the first week is measurable.
- DOM reports the PyPI version and registry URL once live.

## 6. Owner Approvals Needed (later, one-tap yes each; Gavriel does the click paths)
1. Creating a public GitHub repo for the package (publishing code under Dvir's account).
2. Creating a PyPI account/token and publishing the package.
3. Registry submissions: Official MCP Registry (GitHub login), Smithery, Glama, PulseMCP (account actions).
4. Enabling RapidAPI funnel links once that listing is public. No money is spent; no setup step for Dvir.

## DOM answer (13 Dec 2026)

Built on `main`, Parts A, B and C in one commit. Nothing published: no repo, account, token, PyPI upload or registry submit. New folder `mcp-server/` (Python stdlib only, stdio), `docs/mcp-release-checklist.md` (commands staged, not run), CI `.github/workflows/mcp-server-tests.yml` (ruff, vendored-copy check, `pytest --disable-socket`, stdio smoke). 38 offline tests cover acceptance 1 to 8; smoke 6/6, $0.

Choices and conflicts, with the resolution DOM picked:
1. **One commit to `main`, not one PR per part** (CLAUDE.md: no branches).
2. **No MCP SDK dependency.** The server speaks the stdio JSON-RPC subset itself (`initialize`, `ping`, `tools/list`, `tools/call`), so tests and users need nothing installed.
3. **Vendoring:** every function the CR names exists and is copied, plus the few helpers the tools need (`parse_mx`, `is_null_mx`, `unquote_txt`, `robots_sitemaps`, the SSRF guard's `ip_blocked`). None of the named functions is in `doh.py`; its resolver is async `httpx`, so only `DOH_ENDPOINTS` is copied and the resolver is rewritten with stdlib. The drift test hashes each named block, so an unrelated actor edit does not fail it.
4. **Names (not claimed):** package `looped-kite-mcp` (free on PyPI on 13 Dec 2026), registry name `io.github.DvirBaumel8/looped-kite-mcp`, assuming a future public repo of that name under Dvir's GitHub account. If the name or owner changes, three files change together and a test keeps them in step.
5. **Registry docs:** the Official Registry rules were read from its source repo (`github.com/modelcontextprotocol/registry`, 11 Dec 2026; PyPI ownership is an `mcp-name:` line in the README) and its 2025-12-11 `server.json` schema is vendored. Smithery, Glama and PulseMCP pages could not be opened from DOM's network; their formats come from search summaries only and are marked **unverified** in `registry/SOURCES.md`. The release checklist has a "verify sources" step before any submit.
6. **Tool list in manifests:** `smithery.yaml` and `glama.json` have no field for it, so the list lives in `server.json` `_meta` and the README table; tests check both against the server's `tools/list`.
7. **Known gap, documented:** DNS rebinding between the SSRF check and the connect, the same as the shared actor guard.
8. **Funnel claim** "Check up to 10,000 domains in one run" matches the actor's `maxDomains` default. RapidAPI entries stay `enabled: false` with no listing URL yet.

Go-live (section 5 and 6): DOM sign-off, a clean weekly QA newer than this commit, Risk & Review's OK on the README and tool descriptions, then Dvir's yes for each of: the public GitHub repo, the PyPI account and publish, each registry submit (Gavriel does the click paths).
