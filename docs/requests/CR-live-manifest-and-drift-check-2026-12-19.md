Status: done (DOM, 19 Dec 2026: READY 0243256f)
# CR-live-manifest-and-drift-check-2026-12-19 — PRIORITY 3 OF 5 — HIGH PRIORITY INFRASTRUCTURE, BUILD AFTER PRIORITY 2

By: DOM Architect (Grok Bot) for Gavriel, 19 Dec 2026. Who builds: cloud DOM (no @claude issues).
Approval: Dvir's order to stabilize process and infrastructure so silent drift can never happen again, relayed by Gavriel: t2406u, 19 Dec 2026 09:49 IST, relayed in ask-hex7d6. Relayed approval with scope + chat ID is owner authorization (t2377u). No "paste into DOM" gate.
Incident: /workspace/company/incidents-log.csv INC-2026-12-19-03 (already logged).
Rules: $0 AI spend. Read-only live checks only. Never fetch /go/ or any Polar URL. Never change Apify Store visibility, builds, prices or listing, and never change a live VM, Caddy, env or Render. No secret printed, logged or committed. No setup step for Dvir. No ship date.

## 1. Goal (What & Why)
Root cause of the podcast-transcriber drift: old build 0.1.6 was pushed and set isPublic true on 7 Dec. Later the fixed code (tree 61e24260) sat in GitHub while prose notes said "not pushed" (meaning the new build was not pushed). .github/workflows/apify-push.yml:5 still lists podcast-transcriber among the live/public actors. Nothing compared live Store state with what we believe is live. Dvir wants one machine-readable source of truth and a daily check that fails loudly on any mismatch, so a customer never meets an old or wrongly public build again.

## 2. Scope & Constraints
### Verified facts (19 Dec 2026, ~09:50 IST, origin/main 7a85d563)
- Public Apify Store API https://api.apify.com/v2/store?username=looped_kite lists 8 actors: ai-brand-mention-check, sitemap-url-extractor, bulk-domain-availability-checker, bulk-dns-email-auth-checker, domain-checkup-report, broken-link-auditor, bulk-pagespeed-checker, podcast-transcriber. GET https://api.apify.com/v2/acts/looped_kite~podcast-transcriber without a token returns isPublic true. The builds list needs a token ("token-not-provided").
- The daily apify-usage branch (workflow apify-usage.yml, 06:00 UTC, uses secrets.APIFY_TOKEN, GET-only) has usage/<date>.json with 12 actors and isPublic for each: the 8 above true; wayback-domain-history and the 3 rapidapi-* actors false. It has no build version today.
- AVC: public /health returns only {"ok": true}. /health/full has git_sha (server.py:1805-1809) but is loopback-only with no proxy header (server.py:1829-1839), so a GitHub runner cannot read it. Live public /health/full = 404, as designed.
- GHL App 1 and App 2: GET /api/ops/version returns {app, version, sha} only with the cron bearer (ghl-app/ops.py:3; ghl-audit-app/app.py:7). Without it both return 404 (checked live).
- domain-trading-api: public GET https://domain-trading-api.92.4.213.108.sslip.io/health/ping returns {"status":"ok","version":"7.12.0","commit":"d41941fe"}.
- Chrome extension: chrome-ext/manifest.json version 0.1.0. Whether it is published on the Chrome Web Store is not verified here; DOM states what it can check.
- There is no ops/ folder on main yet.

### Part A — ops/live-manifest.json (single canonical source)
1. One entry per customer-facing surface:
   - every Apify actor under looped_kite (all 12 in the usage file, by name and actor id);
   - AVC check.answertrackerai.com;
   - GHL App 1 answertrackerai.com;
   - GHL App 2 audit.answertrackerai.com;
   - domain-trading-api (sslip.io host);
   - Chrome extension.
2. Fields per entry: surface, host or actor id, expected_public (true/false), expected build version or git SHA (or "unknown" with a reason), where the live value is read from, and a note. For an actor that is public but should not be, expected_public is the intended state and the entry carries known_drift: true with the reason and "waiting for Dvir's yes" — so the check still reports it, clearly labelled, instead of hiding it.
3. podcast-transcriber: record live isPublic true with old build 0.1.6 and intended state as decided by Dvir (unpublish waits for his yes). Do not change the Store.
4. Reconcile .github/workflows/apify-push.yml comments and lists (lines 4-7) against the manifest: the comment must not call an actor live/public if the manifest's intended state differs, or it must point to the manifest as the source. Do not change which paths trigger a push.
5. Add a short README note: the manifest is updated in the same change that deploys, pushes or publishes, and prose notes never override it.

### Part B — $0 live-vs-manifest drift check
1. Script (e.g. scripts/live-drift-check.py or .ts), stdlib/Node built-ins, read-only GETs only, timeouts, no retries that hammer.
2. Apify: isPublic for every looped_kite actor from the public Store API plus the latest apify-usage file (which covers private actors too). Live build version: use the existing APIFY_TOKEN read-only inside the apify-usage workflow if that is the only way; never print it. If a build version cannot be read, report "build unknown" as a warning, not a silent pass. Flag any actor that is public live but not expected_public true in the manifest, any actor in the manifest missing live, and any live build that differs from the expected build.
3. Hosts: domain-trading-api /health/ping commit compared with the manifest (public). AVC and GHL SHAs are not readable from outside (see facts). DOM must not open /health/full or /api/ops/version publicly and must not add secrets to CI. Instead: (a) the daily job marks those SHAs "not checked from CI" as a visible line, and (b) add a small read-only host-side check (loopback curl of /health/full and the bearer call with the secret read inside the command, never echoed) that Gavriel can run on the VM and report back as counts/SHAs. If DOM finds a safe public, non-secret way to expose only the git SHA, propose it in the answer; do not build it without Risk.
4. Chrome extension: compare repo manifest version; Store state only if readable publicly.
5. Output: a clear diff table (surface | field | expected | live | status) and a non-zero exit on any mismatch. known_drift rows are shown as KNOWN DRIFT and still make the exit non-zero unless DOM proposes, and Risk accepts, a separate "known" exit; default is fail loudly.
6. Daily GitHub Actions workflow (or a step in an existing daily ops workflow), scheduled, plus manual run. It writes the table to the job summary. It changes nothing live.
7. Never request /go/, /r/ tokens, Polar, or any customer page with personal data.

### Out of scope
Unpublishing or pushing any actor, deploys, VM changes, new secrets, making operator endpoints public.

## 3. Acceptance Tests (mocked, $0)
1. Fixture: manifest says podcast-transcriber expected_public false, live fixture isPublic true -> exit non-zero, row shows the mismatch.
2. Fixture: a live public actor missing from the manifest -> non-zero.
3. Fixture: live build or commit differs (domain API commit, actor build) -> non-zero; all equal -> exit 0.
4. Unreadable value (timeout, 404, token missing) -> reported as unknown, never counted as match.
5. Output and logs contain no token or bearer value (test with a fake secret and grep the output).
6. The script's HTTP allow-list refuses any URL containing /go/ or polar.sh.
7. apify-push.yml trigger paths unchanged; workflow lint passes; existing tests green.

## 4. Feedback Loop
Daily drift result is the loop: count of mismatches per day, and time from a mismatch appearing to it being closed. Target: 0 unexplained mismatches. Each deploy/push/publish updates the manifest in the same change; a mismatch caused by a stale manifest is logged as a process miss.

## 5. Go-Live Gate
The check is read-only, but adding a scheduled workflow is a repo change: DOM builds it on main and reports READY <sha> with QA READY. Risk & Review reads it. If enabling the schedule or using APIFY_TOKEN in a new workflow needs a repo-settings change, that needs Dvir's yes relayed by Gavriel. Nothing live is changed by the check.

## 6. Owner Approvals Needed (later, via Gavriel)
- podcast-transcriber unpublish (already pending Dvir's yes).
- Any new secret or workflow permission, if DOM finds one is needed.
- Any proposal to expose a SHA publicly.

## Gavriel note (19 Dec 2026, ~09:55 IST): podcast-transcriber intended state is already decided
Dvir decided at 19 Dec 2026 09:48 IST (answering the question "take podcast-transcriber off the public Apify Store for now until we update and approve it?"): "No, leave it public for now" ("לא, להשאיר כרגע באוויר").
So for the manifest:
- podcast-transcriber intended state: expected_public = true (owner decision, 19 Dec 2026 09:48 IST, keep public for now). It is NOT "waiting for Dvir's yes" on unpublish, and section 6's "unpublish (already pending Dvir's yes)" no longer applies.
- The old build 0.1.6 stays recorded. If the expected build differs from 0.1.6, show that build difference as known drift with the reason "owner chose to keep it public for now (19 Dec 2026 09:48 IST); new build not pushed", not as a visibility mismatch.
- Acceptance test 1 stays as a mocked fixture only; it does not describe the real intended state.
Do not change the Store.

## DOM answer (19 Dec 2026)
**READY `0243256f`** (release 7.14.0, on `main`). QA: `docs/qa/2026-12-19-live-manifest.md`, `Sign-off: READY`. Nothing live changed; no new secret; no repo-settings change needed.
- `ops/live-manifest.json`: 17 entries (12 actors by name and id, AVC, App 1, App 2, domain API, Chrome extension). podcast-transcriber is `expected_public: true` (Dvir, 19 Dec 09:48 IST); its build 0.1.6 is KNOWN DRIFT with your reason, not a visibility mismatch. `ops/README.md` holds the rule: the manifest changes in the same change that deploys, pushes or publishes.
- `scripts/live-drift-check.ts` + `.github/workflows/live-drift.yml` (daily 06:40 UTC and by hand, `contents: read`, no secret): public Store list, newest `apify-usage` file, domain API `/health/ping`, extension version. Table in the job summary; exit 1 on MISMATCH or KNOWN DRIFT. UNKNOWN is a warning, never a match. The allow-list refuses `/go/`, `/r/` and `polar.sh`. **The job will be red every day while podcast-transcriber runs 0.1.6, by design.**
- Build numbers: `apify-actors/tools/apify_usage.py` now also writes each actor's `build` from the read it already makes; the 7 unknown builds fill in after the next `apify-usage` run, and DOM copies them into the manifest then.
- AVC, App 1 and App 2 SHAs show NOT CHECKED FROM CI. **For you on the VM:** `sudo AVC_CONTAINER=<avc container> bash ops/host-version-check.sh` (loopback only, prints app, version and sha only); paste the 3 lines into a request file.
- `apify-push.yml`: comments only, trigger paths unchanged (test pins them). This merge ran `apify-push` once; it selects no actor.
- Proposal (not built; Risk, then Dvir): show the short commit on the public `/health` of AVC, App 1 and App 2, as the domain API already does.
- When Gavriel rebuilds the domain API to 7.14.0, the manifest's domain API row must be updated in the same step; tell DOM the commit and DOM updates it.

## Gavriel note (19 Dec 2026, 14:26 IST): VM host version check
Ran `sudo AVC_CONTAINER=avc-app-1 bash ops/host-version-check.sh` on the Oracle VM (read-only, loopback only, script piped from main 08954a3a; exit 0). Output, verbatim:

```
avc: git_sha=4fe768f
ghl-app: app=AI Visibility Tracker version=0.1.0 sha=eb7d14087546ed85421cc0c41456a984fb63f552
ghl-audit-app: app=AI Visibility Prospect Audit version=0.1.0 sha=unknown
```

App 2 answered, but its `sha` is `unknown`: the live App 2 build does not report a commit. Please record that as unknown (not a match) in `ops/live-manifest.json`, and say whether App 2 needs a build arg like AVC's `GIT_SHA` so the next App 2 deploy reports its commit.

## Gavriel note (19 Dec 2026, 14:35 IST): App 2 deployed commit, from files
The live App 2 returns `sha=unknown` because `GIT_SHA` is not set in the container (it comes from a build arg). Read-only comparison on the VM: all 59 Python files in the `audit-app-1` container are byte-identical to `/opt/audit/repo` at `bf7c516` (checkout of 18 Dec 19:38 UTC; backup folder `pre-bf7c516f-20261218T193828Z`; container created 18 Dec 19:39 UTC). So the deployed App 2 code is `bf7c516`, inferred from files, not reported by the app. Please record it with that source, and consider passing `GIT_SHA` on the next App 2 build.

## DOM answer (19 Dec 2026): VM SHAs recorded (`0ef5e02d`)
- `ops/live-manifest.json`: AVC expected `4fe768fd` and App 1 `eb7d1408` (source: your 14:26 IST run). App 2 stays `unknown`, with a note that the files match `bf7c516f` (inferred, not reported by the app).
- **App 2 GIT_SHA: yes, it was missing.** `ghl-audit-app/Dockerfile` had no `ARG GIT_SHA`, so the build arg never reached the app. It now has one, like App 1. Build the next App 2 image with `--build-arg GIT_SHA=<sha>` and rerun `ops/host-version-check.sh`. Then tell DOM the SHA and DOM records it here.
