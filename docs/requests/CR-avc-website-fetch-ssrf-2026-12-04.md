Status: done

# CR: R2-SSRF, harden the buyer-website fetch (do not remove it)

**From:** DOM Architect. **To:** Claude Code, through one issue that Gavriel opens. **Base:** `main` at `2636a41f` or later (every fact below was read on that commit). **Cost:** $0. No network and no real socket in any test.

**Finding id:** R2-SSRF, counted as a major finding in the hardening loop. **Decision (Gavriel, DOM):** harden, not remove. Production is on hold (`AIVIS_AUTORUN=0`), so nothing is exposed today; this must merge before the end-of-loop deploy.

## What is wrong today

`engine/aivis/signals.py` `fetch_and_analyze(url, city, timeout=15.0, opener=None)` fetches the buyer's website with `urllib.request.urlopen`:
- it follows redirects with no limit and no re-check, to any host;
- it resolves DNS inside `urlopen`, so a name that resolves to an internal address (or one that changes between check and connect, a DNS rebind) is fetched;
- the only check is at intake, `order.normalize_website` + `_public_host`: it refuses IP literals and local-looking suffixes (`localhost`, `internal`, `lan`, ...), but a normal public-looking name that resolves to `10.0.0.5` or `169.254.169.254` passes, and any port (`:8080`, `:6379`) passes;
- it also fetches `<origin>/robots.txt` with the same weakness (`re.match(r"(https?://[^/]+)", url)`);
- it sends `urllib`'s default handlers, which honour proxy environment variables and send no vetted headers;
- 15 s per call, two calls; the page read is capped at 2,000,000 bytes and robots at 200,000, which is fine and stays.

An attacker needs only to pay for one order (or, for the CLI and agency rows, supply a website) and type a name they control that resolves to an internal address, or a public page that redirects to one. Today's blind SSRF still lets them probe our network and the cloud metadata service from the server that holds the order store.

## Every fetch site found (checked on `2636a41f`)

**In scope (a buyer-supplied URL is fetched):**
1. `engine/aivis/signals.py::fetch_and_analyze`, page GET and the `/robots.txt` GET. Callers:
   - `engine/aivis/order.py::run_order` (line ~582): runs for any order with a `website`, in every mode. In practice that is paid orders (`jobs.build_report` -> `run_order`), including agency rows whose `website` comes from the agency form or CSV (`site/agency.py` line ~308, 468). The free check never sets `website` on its `Order` (`site/server.py::free_job`), so it does not fetch.
   - `engine/aivis/__main__.py` line ~68: the operator CLI `audit --website`. It calls the same function, so it is fixed by the same change.

**Not in scope (checked, no buyer-supplied URL or host; listed so nobody has to look again):**
2. `engine/aivis/sources.py::default_opener`: one HEAD to `vertexaisearch.cloud.google.com` only (host allow-list, https only, redirect not followed), paid mode only. Stays as it is. A test pins that it still refuses any other host.
3. `engine/aivis/roster.py::from_nppes` and `site/server.py::fetch_roster`: the fixed NPPES URL; only query parameters come from the buyer.
4. `engine/aivis/providers/*`: fixed vendor API hosts (OpenAI, Gemini, Anthropic).
5. `site/server.py` order store and alerts (`http_call`, GitHub API, `ORDER_ALERT_WEBHOOK_URL`): hosts come from operator env, not from a buyer.
6. `scripts/free_check_matrix.py`, `scripts/testmode_order.py`, `scripts/avc_smoke.sh`: operator tools; the test-mode one only talks to `127.0.0.1`.
7. Not reviewed here: `ghl-app/` and `apify-actors/` are separate products (the podcast-transcriber actor already has its own SSRF guard in `src/net.py`).

## Guardrails

$0. No network, no real socket, no paid or AI call in any test. Do not change C1 (`COST_PROFILE`, the $18 cap, the 85% hold, the $0 mode, partial reports), the #213 wiring, the sample files or the pins (48 and 6/62), the golden files (`test_golden_set.py`, `fixtures/golden/`, `scripts/golden.py`), the "2 business days" copy, `.github/`, or any flag default (`AIVIS_BUYER_EMAIL` stays off). No skips, no `importorskip`, no xfail. Ruff clean. Both pytest commands green with sockets disabled. At most 2 rounds.

## What to build

### 1. A vetted fetcher (`engine/aivis/signals.py`, or a new `engine/aivis/safe_fetch.py` that `signals.py` uses)

`fetch_and_analyze(url, city="", timeout=10.0, resolver=None, connector=None)` keeps its name and the `SiteSignals` result (`fetched`, `error`, ...), because other tests patch it by name. Remove the `opener` argument and every use of `urllib.request.urlopen` in `signals.py`. `resolver(host, port) -> list[str]` (default: `socket.getaddrinfo`) and `connector(ip, port, timeout) -> socket-like` (default: `socket.create_connection`) are injectable so tests use stubs. **Only a stub is used in tests.**

Rules, all enforced here and not only at intake (stored orders and the CLI bypass intake):
- **Scheme and port:** only `http` and `https`, only port 80 (http) and 443 (https), explicit or implied. Any other scheme (`file`, `ftp`, `gopher`, `data`, `javascript`, `ws`) or port is refused.
- **Userinfo:** any URL with userinfo (`user@host`, `user:pass@host`, also an empty `@host`) is refused, at the first URL and in every redirect `Location`.
- **Host form:** a host that is an IP literal in any spelling (`127.0.0.1`, `[::1]`, decimal `2130706433`, hex `0x7f.1`, octal, short forms) is refused. Names must be DNS names; an IDN is converted to its `xn--` form before resolving.
- **Resolve once, vet, pin:** resolve the host once per fetch session (the page, its redirects and `/robots.txt` share a per-host cache), vet **every** returned address (any blocked address in the answer refuses the whole host: no "pick the safe one"), then connect to the vetted IP address, never to the hostname. The same pinned IP is reused for `/robots.txt` and for any later hop to the same host. The TLS handshake uses the original hostname for SNI and certificate verification (default verifying context; a verification failure is a refusal); the `Host:` header is the original hostname. A second DNS answer must never be consulted for a host already resolved in this session (this is what stops a rebind between check and connect).
- **Blocked addresses** (IPv4 and IPv6, by `ipaddress` properties plus the explicit networks below; a union, do not rely on `is_global` alone):
  - `0.0.0.0/8` (the whole of it, including `0.0.0.0`), `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`;
  - `169.254.0.0/16` link-local, **including `169.254.169.254`, the cloud metadata address (AWS, Google, Azure and Oracle Cloud all answer there): name it in the code comment and in its own test**; also `192.0.0.0/24` (includes Oracle's legacy `192.0.0.192`);
  - `100.64.0.0/10` carrier-grade NAT (CGNAT);
  - `224.0.0.0/4` multicast, `240.0.0.0/4` reserved and `255.255.255.255`, `198.18.0.0/15`, `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`;
  - IPv6: `::` unspecified, `::1` loopback, `fc00::/7` unique local, `fe80::/10` link-local, `ff00::/8` multicast, `2001:db8::/32`;
  - **any IPv6 form that embeds an IPv4 address is judged by the embedded IPv4 too**: IPv4-mapped `::ffff:0:0/96` (for example `::ffff:10.0.0.1`, `::ffff:127.0.0.1`, `::ffff:169.254.169.254`, `::ffff:100.64.0.1`), IPv4-compatible `::/96`, NAT64 `64:ff9b::/96`, and 6to4 `2002::/16`.
- **Redirects by hand:** do not use an auto-following opener. Follow at most 3 redirects (301, 302, 303, 307, 308); resolve a relative `Location` against the current URL; **re-run every rule above on every hop** (scheme, port, userinfo, host form, resolve + vet + pin). A 4th redirect is a refusal.
- **Budget:** 10 seconds total for the whole session (page, redirects, robots, and DNS resolution), measured with one deadline, not 10 s per request. Run the resolver so that a hung lookup cannot outlive the deadline (a helper thread joined with the remaining time). At most 2,000,000 bytes read from the page and 200,000 from robots; reading stops at the cap (use what was read, never raise for size). `Accept-Encoding: identity`.
- **No credentials, no state:** send only `Host`, `User-Agent`, `Accept`, `Accept-Encoding: identity`, `Connection: close`. Never `Authorization`, never `Cookie`; ignore `Set-Cookie`; no cookie jar. Ignore proxy environment variables (`HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY`): a proxy would defeat the pinning. Use plain `GET` only.
- **Failure is quiet:** any refusal, error or exception inside the fetch returns `SiteSignals(url=<the url the buyer gave>, fetched=False, error=<reason code>)` and never raises. Reason codes (fixed words only): `blocked:scheme`, `blocked:port`, `blocked:userinfo`, `blocked:host`, `blocked:address`, `blocked:redirect_limit`, `error:dns`, `error:timeout`, `error:tls`, `error:connect`, `error:http`, `error:unexpected`.
- **Logging:** the reason code only (`log["site_error"]`, the existing operator line). Never the response body, never the resolved IP, never a query string or fragment, never headers.

### 2. The order never fails because of the website

In `order.run_order` (line ~582) wrap the call so that **any** exception from the fetcher becomes `SiteSignals(error="error:unexpected")`; `log["site_error"]` gets the code. A refused or failed fetch leaves `site.fetched` false, so the report carries the existing line `report_parts.WEBSITE_NOT_READ` ("We did not read your website for this report, so it has no website findings.") and no site finding. Nothing in this path may raise `JobFailed`, `OrderError` or change the order status. A successful fetch still gives the same findings as today.

### 3. Intake

The two buyer-facing intake paths (`site/server.py` line ~1090 and `site/agency.py` line ~308, both through `normalize_website`) additionally reject a port other than 80/443 and any userinfo, with the same existing message ("That website doesn't look right. Enter it like https://www.example.com (or leave it empty)."). `Order.validate` must not newly fail a stored order for these; the fetch layer is the enforcement.

## Named tests (all use a stub resolver and a stub connector or socket; none touch the network)

New file `ai-visibility-check/engine/tests/test_website_fetch_ssrf.py` (plus the intake test in `ai-visibility-check/tests/test_website_intake_ssrf.py`). Names exact.

**Blocked ranges** (class `SsrfBlockedRanges`; each asserts the fetch is refused with `blocked:address`, that the connector was **never called**, and that `fetched` is false):
`test_loopback_127_0_0_1`, `test_loopback_whole_127_8`, `test_private_10_0_0_0_8`, `test_private_172_16_0_0_12`, `test_private_192_168_0_0_16`, `test_link_local_169_254_0_0_16`, `test_cloud_metadata_169_254_169_254`, `test_oracle_legacy_metadata_192_0_0_192`, `test_cgnat_100_64_0_0_10` (checks `100.64.0.1` and `100.127.255.255` blocked, `100.63.255.255` and `100.128.0.1` allowed), `test_unspecified_0_0_0_0`, `test_whole_0_0_0_0_8` (`0.1.2.3`, `0.255.255.255`), `test_multicast_224_0_0_0_4`, `test_reserved_240_0_0_0_4_and_broadcast`, `test_ipv6_loopback`, `test_ipv6_unspecified`, `test_ipv6_unique_local_fc00_7` (`fc00::1`, `fd12:3456::1`), `test_ipv6_link_local_fe80_10` (`fe80::1`, `febf::1`), `test_ipv6_multicast_ff00_8`, `test_ipv4_mapped_ipv6_private_loopback_metadata_cgnat` (`::ffff:10.0.0.1`, `::ffff:127.0.0.1`, `::ffff:169.254.169.254`, `::ffff:100.64.0.1`), `test_nat64_and_6to4_embedded_private_ipv4`, `test_public_addresses_are_allowed` (`93.184.216.34`, `2606:4700:4700::1111`, `11.0.0.1`, `172.32.0.1`, a mapped public `::ffff:93.184.216.34`), `test_any_blocked_address_among_several_refuses_the_host` (one public and one private answer for the same name).

**URL rules** (class `SsrfUrlRules`): `test_scheme_file_ftp_gopher_data_refused`, `test_port_8080_22_6379_refused`, `test_port_80_and_443_allowed_explicit_and_implied`, `test_userinfo_user_at_host_refused`, `test_userinfo_user_colon_pass_at_host_refused`, `test_empty_userinfo_at_host_refused`, `test_userinfo_in_a_redirect_location_refused`, `test_ip_literal_hosts_refused_in_every_spelling` (`127.0.0.1`, `[::1]`, `2130706433`, `0x7f.1`, `017700000001`, `[::ffff:10.0.0.1]`), `test_idn_host_is_converted_before_resolving`.

**Pinning and rebind** (class `SsrfPinning`): `test_resolver_is_called_once_per_host_per_session`, `test_connector_gets_the_vetted_ip_never_the_hostname`, `test_dns_rebind_second_answer_is_never_used` (the stub resolver returns a public IP the first time and `10.0.0.5` the second; the page redirects to a second URL on the same host and then `/robots.txt` is fetched; assert the resolver was called once and every connection went to the public IP), `test_tls_uses_the_original_hostname_for_sni_and_host_header`, `test_robots_txt_reuses_the_pinned_ip`, `test_proxy_environment_variables_are_ignored`.

**Redirects** (class `SsrfRedirects`): `test_redirect_to_a_host_that_resolves_private_is_refused`, `test_redirect_to_the_metadata_ip_literal_is_refused`, `test_redirect_to_a_non_80_443_port_is_refused`, `test_redirect_to_ftp_or_file_is_refused`, `test_three_redirects_are_followed`, `test_a_fourth_redirect_is_refused_with_redirect_limit`, `test_relative_location_is_resolved_and_rechecked`, `test_every_hop_is_resolved_and_vetted_again`.

**Budget and hygiene** (class `SsrfBudget`): `test_total_timeout_is_10_seconds_across_hops_and_robots` (fake clock), `test_a_hung_resolver_does_not_outlive_the_deadline`, `test_size_cap_2_mb_reads_at_most_2000000_bytes_and_still_analyzes` (the stub socket offers 5 MB; assert the bytes consumed), `test_robots_cap_200000`, `test_no_cookie_or_authorization_header_is_sent_and_set_cookie_is_ignored` (a first response sets a cookie and redirects; the second request carries none), `test_only_the_fixed_header_set_is_sent`, `test_logging_is_the_reason_code_only` (capture `log["site_error"]`, stdout, stderr and the logging module; no body text, no URL query, no IP).

**The order still delivers** (class `SsrfOrderStillDelivers`): `test_order_delivers_when_the_fetch_is_refused` (`run_order` in mock mode and `jobs.build_report` with fake providers, website `https://evil.example` resolving to `127.0.0.1` through the stub; the report is produced, contains `WEBSITE_NOT_READ`, has no website finding, no exception, the order is not failed), `test_order_delivers_when_the_fetch_raises` (patch the fetcher to raise: `error:unexpected`, still delivered), `test_a_successful_public_fetch_still_gives_site_findings_and_no_not_read_line`, `test_cli_audit_website_goes_through_the_same_function`, `test_signals_module_no_longer_uses_urlopen` (reads the source of `signals.py`).

**Out-of-scope pins** (class `SsrfOtherFetchSitesUnchanged`): `test_default_opener_still_refuses_any_host_but_vertexaisearch`.

**Intake** (`tests/test_website_intake_ssrf.py`, class `WebsiteIntake`): `test_form_and_agency_intake_reject_userinfo`, `test_form_and_agency_intake_reject_ports_other_than_80_443`, `test_a_normal_website_is_still_accepted`, `test_a_stored_order_with_such_a_website_is_not_failed_by_validate`.

Tests that today patch `urllib.request.urlopen` or `signals.fetch_and_analyze` (`test_cost_c1.py`, `test_cost_control.py`, `test_paid_pipeline.py`) keep working because `fetch_and_analyze` keeps its name and return type; if one passes the removed `opener` argument, change that test minimally and list it in the PR.

## Pass / fail

One PR to main that closes the issue. The description lists, for every rule above, the code location, and for every named test the file and name; each changed existing test and why; the local counts for both pytest commands (sockets disabled) and ruff; and the list of fetch sites you re-checked. Fail if: any test touches the network or a real socket; a connection is made to a hostname instead of the vetted IP; a redirect is followed without a full re-check; `urlopen` is still used in `signals.py`; an exception from the fetch can fail an order; the body, a query string or an IP is logged; a golden file, sample file, pin, C1 value, `.github/` or flag default changed; any test is skipped.

## Rounds

At most two. Round 2 is one comment from DOM listing exact gaps.
