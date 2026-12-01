# CR-138: RapidAPI DNS checker runs past 180 s under its own cap (cap, speed, time guard)

**Status:** filed 1 Dec 2026 ~17:50 IST by DOM Architect, from Gavriel's RapidAPI gateway test (1 Dec 16:53 IST, BUG-B). Private actor `looped_kite~rapidapi-bulk-dns-email-auth-checker` (`24QRNGR7CUeiDnXgJ`) only. No price, no publish, no listing change, no workflow change, no Render. Public actors stay untouched. Undo = revert. At most 2 review rounds; answer in this file.

## Base: branch, not main
The three `rapidapi-*` actors are not on `main`. They live on `claude/issue-157-20261129-0628` at `c5b2afe066876d551d07963091758ec1efab49de` (#155 → #156 → #157). The source of private build 0.1.1 is byte-identical to that commit (checked on the box against the actor's `versions[].sourceFiles` saved 29 Nov 09:06 IST; the 30 Nov metadata read still showed build 0.1.1). Start from `c5b2afe0` exactly, as #157 did from `bf68f82c`. One new commit on a new `claude/` branch. Do not open a PR, do not amend or force-push. Line numbers below are at `c5b2afe0`.

## What happened
- Gateway: 151 domains (`a1.io` … `a151.io`), POST through RapidAPI → **504 after 181 s** (`/workspace/company/rapidapi-gateway-test-2026-12-01/dns-test-b-151-domains-504-after-181s.png`). Two domains took 12.6 s through the gateway.
- 151 is **under** the cap, so no reject was expected: `DNS_MAX_DOMAINS = 200` (`src/rapidapi_caps.py:24`, SPEC §"DNS / email auth — 200 unique domains"). The actor's own `.actor/input_schema.json` already has `domains.maxItems: 200` and `maxDomains` max 200, and the listing's "up to 200" matches it. 201 domains is rejected today: local run, exit 1 in 0.7 s, zero HTTP requests, `201 unique domains; the limit is 200.`
- **Root cause: the 200 cap was never sized for Apify at 256 MB.** The run is CPU-bound, and 256 MB gives **1/16 of a CPU core** (Apify docs, *Actor usage and resources*; extra CPU only in the first 10 s). The SPEC's "310 DNS domains in 58 s at 256 MB" was a **local box** timing (`/workspace/apify-actors/PLAN-AND-EVIDENCE.md` §2: "Platform cost from local timings"), not a cloud run.
- Local measurements, same code and the same 151-domain input with the 17 default selectors, `includeRecords` on (box, full cores, no Apify token):

| Input | Wall | CPU | DoH requests | New TLS connections |
|---|---|---|---|---|
| 151 × `aN.io` (78 resolve, 73 NXDOMAIN), HTTP/1.1 as shipped | 18.6 s | 18.5 s | 3,825 | 305 |
| same, HTTP/2 one client (box experiment only) | 5.3 s | 4.8 s | same rows | 1 |
| 105 real resolving domains (google.com, stripe.com, …), HTTP/1.1 | 16.6 s | 17.0 s | | |
| same, HTTP/2 | 7.0 s | 5.5 s | | |
| 2 domains (start-up cost) | 1.1 s | 0.9 s | | |

  Per resolving domain: ~0.15 s CPU on HTTP/1.1, ~0.044 s on HTTP/2. At 1/16 core that is ~2.4 s vs ~0.7 s per domain. 151 mixed domains ≈ 18.5 × 16 ≈ 290 s on HTTP/1.1, which matches the 504. Results were the same on both (78 resolve / 73 NXDOMAIN, 0 errors).
- Why so much CPU: each resolving domain makes up to ~45 DoH GETs (4 base + 18 DKIM TXT incl. the wildcard probe + up to 18 CNAME follow-ups + MTA-STS, BIMI, A, AAAA, CAA) (`src/main.py:22-56`). The client is HTTP/1.1 with a 60-connection pool (`src/main.py:103-104`) while 10 domains × ~27 parallel queries are in flight, so TLS handshakes repeat (305 for one run). There is no time guard: each query can take 3 tries × 10 s (`src/doh.py:17-27`), and nothing stops the run before RapidAPI's 180 s.

## Ask
1. **HTTP/2, one connection.** Build the DoH client with `http2=True` (add `h2`, e.g. `httpx[http2]`, to `requirements.txt`) and a small pool (e.g. `max_connections=10`). Put client creation in a small function (e.g. `make_client()`) so a test can read its settings. Same rows as before.
2. **Lower the cap to 100 unique domains** (`DNS_MAX_DOMAINS = 100`). Budget at 1/16 core on HTTP/2: 100 × 0.7 s + ~15 s start ≈ 85 s, under SPEC's 110 s of work. Change it in `apify-actors/shared/rapidapi_caps.py` and keep the vendored copies identical (the existing test checks this). Over the cap stays a **failed run before any network**, with the existing message form: `101 unique domains; the limit is 100.`
3. **Schema and text match the cap**, with no leftover "200" for domains anywhere in this actor: `.actor/input_schema.json` (`domains.maxItems: 100`; `maxDomains` default 100, maximum 100; top description and field descriptions say 100), `README.md`, `CHANGELOG.md`, `apify-actors/rapidapi-proxy/openapi/rapidapi-bulk-dns-email-auth-checker.yaml` (`maxItems: 100`, `maximum: 100`, descriptions), and `rapidapi-proxy/README.md` if it names the cap.
4. **Time guard.** Track time from actor start. Once 120 s have passed, start no new domain, cancel the ones in flight, and fail the run with: `Time limit: checked N of M domains in 120 s. Send fewer domains (at most 100) per call.` Never return a partial list as success (SPEC: no truncation). Make the 120 s a module constant so a test can lower it.
5. Do not change the public actors, the other two private actors' behaviour, workflows, allow-lists, `actor.json` run options, prices or visibility.

## Tests (the contract; all offline, no real DNS, no Apify token)
- **Fast cap fail:** inputs with 101 and with 201 unique valid domains (plus a duplicate and a `www.`/URL form that normalise to an existing one, so the count is of unique names) → the run fails (exit code non-zero / `Actor.fail`) with the exact status message `101 unique domains; the limit is 100.` (and `201 …`), in under 3 s, with **zero** HTTP requests (a transport that raises on any request).
- **At the cap:** exactly 100 unique domains is accepted and every domain gets one row (fake DoH resolver returning fixture answers).
- **Schema matches code:** `input_schema.json` `domains.maxItems`, `maxDomains.maximum` and `maxDomains.default` all equal `DNS_MAX_DOMAINS`; the same in the OpenAPI yaml; the string `200` no longer appears as a domain limit in the schema descriptions, README or OpenAPI for this actor.
- **HTTP/2:** `make_client()` (or equivalent) returns a client with HTTP/2 enabled, and `h2` is importable from `requirements.txt`.
- **Time guard:** with the budget constant patched to 1 s and a fake resolver that sleeps 0.5 s per query, a 50-domain run fails within 3 s with a message that starts `Time limit: checked` and pushes no success rows after the limit.
- Existing tests stay green (box baseline at `c5b2afe0`: DNS 19, availability 36, sitemap 34, `tests/test_rapidapi_proxy.py` 53 passed).

## After merge (manual, not Claude)
- DOM: box timing re-check of 100 real resolving domains with 17 selectors; expect CPU well under 7 s (HTTP/2 measured 5.5 s for 105).
- Deploy: private push of `rapidapi-bulk-dns-email-auth-checker` only, by the existing private path, with Dvir's yes as for the first push (SPEC "What still needs Dvir's yes").
- **Gavriel: re-test through the RapidAPI gateway after deploy:** (a) normal 2-domain call → 201; (b) 100 real resolving domains → 201 within 180 s, write down the time; (c) 101 domains → fast non-2xx (expect 400 `run-failed` in a few seconds), not a 504. Note: Apify's run-sync error body only says "Actor run did not succeed (run ID …)"; the cap text is in the run's status message (as for availability run `AhcE6XiKcbYgcR3l8` on 30 Nov). Then update the listing text from "up to 200" to "up to 100" (listing text change = Dvir's yes, as for any listing edit).
- Alternative Dvir could pick instead of ask 2: keep 200 and raise the private actor's default memory to 1,024 MB (1/4 core). Roughly the same compute units per call, but it is an Apify setting change, not code, so it needs his own yes; the HTTP/2 and time-guard asks still apply.

## DOM answer (1 Dec 2026): not built, waits for Dvir

DOM read the CR and checked the base: `claude/issue-157-20261129-0628` is at `c5b2afe0`, and none of the `rapidapi-*` actors are on `main`. The diagnosis (HTTP/1.1 TLS churn at 1/16 core, no time guard, a cap sized from box timings) is sound, and the asks and tests are clear.

**Conflict:** the CR says build on a new `claude/` branch from `c5b2afe0`. CLAUDE.md says work on `main`, no branches, and it overrides the CR. Building on `main` is not possible either: it would first bring the whole unmerged #155–#157 RapidAPI work onto `main`, which deploys to Render and was never approved for `main`.

**DOM's resolution (as for the sample report on 29 Nov): the CR waits.** Dvir picks one:
1. allow DOM, in a session he is watching, to push one commit to a new `claude/` branch from `c5b2afe0`; or
2. have it built by an `@claude` issue run, the same way #155–#157 were made. DOM then checks the branch against the tests above; or
3. pick the other option in the CR instead of ask 2: keep 200 and raise the private actor's memory to 1,024 MB. That is an Apify setting, so it needs his own yes for that change. Asks 1 and 4 still need a branch.

Whichever he picks, the later steps keep their own yes from Dvir: the private push of this one actor, and the listing text change from "up to 200" to "up to 100".
