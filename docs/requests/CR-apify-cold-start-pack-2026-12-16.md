# CR-apify-cold-start-pack-2026-12-16: attribution + Apify Store cold-start pack for our 8 Store actors (queue item 9)

Status: APPROVED for the queue by Gavriel, 16 Dec 2026 (with the edits applied here). Queue item 9. Build only AFTER queue items 1-8 are reported in DOM-TO-GAVRIEL.md. Staged DNS-stack CR (CR-apify-dns-stack-intel) stays separate and is not part of this.
By: DOM Architect (Grok Bot) for Gavriel, 16 Dec 2026. Who builds: cloud DOM (the @claude issue workflows are off; this file is the request).
Rules: $0 AI spend (tests offline, fake providers, stored answers; no live LLM/search call, no Apify run); no secrets (env var names only); no setup steps for Dvir (his only part is a one-tap yes/no); no ship dates; production switches unchanged. Stabilization freeze (14 Dec): this is listing and reporting work, no new product.

## 0. Why now, and the numbers
- Basis: the 8 Apify actors have 0-1 outside users in 30 days (Gavriel, 16 Dec 2026 message). There is no separate finding file. Sources (box files, pasted here because cloud DOM cannot read them):
  - SHORTLIST.md (staged-crs-2026-12-16, 15 Dec 2026): "Our own cold-start record: all 8 looped_kite actors have 0-1 users30 and 1-2 users ever (Store API, 15 Dec). A 9th actor starts at the same 0."
  - REPLACEMENT-SCREEN-2026-12-15.md (15 Dec 2026, ~22:20-22:40 IST): "Our own cold-start record: all 8 looped_kite actors show 0-1 users30 and 1-2 users ever (public Store API, 15 Dec: 23, 16, 24, 16, 14, 8, 15, 24 lifetime runs, mostly ours). A 9th and 10th actor from us would start at the same 0. The binding constraint is discovery, not the number of products." And: "Spend the slot on the cold-start problem for the 8 actors and 3 live shops we already have (the 0-1 users finding above): the queued CR-dist-1 attribution and the Apify cold-start pack are the levers. A new product gives a new 0."

**Current stats, public Apify API (no auth), fetched 16 Dec 2026 09:33 IST** (https://api.apify.com/v2/acts/looped_kite~<name>; the 8 are exactly what https://api.apify.com/v2/store?username=looped_kite lists):

| Actor | Push list today (main 26f6940b) | Public | totalUsers (incl. owner) | Users 7d / 30d / 90d | Last run started (IST) | Limited permissions |
|---|---|---|---:|---|---|---|
| bulk-dns-email-auth-checker | live | yes | 2 | 1 / 1 / 1 | 6 Dec 10:23 | yes |
| bulk-domain-availability-checker | live | yes | 2 | 1 / 1 / 1 | 6 Dec 10:23 | yes |
| domain-checkup-report | live | yes | 2 | 1 / 1 / 1 | 6 Dec 10:23 | yes |
| sitemap-url-extractor | live | yes | 2 | 1 / 1 / 1 | 6 Dec 10:23 | yes |
| broken-link-auditor | live | yes | 1 | 0 / 0 / 0 | 6 Dec 15:53 | yes |
| bulk-pagespeed-checker | private (repo; wrong, see Part C) | yes, priced pay-per-event since 26 Nov | 1 | 0 / 0 / 0 | 6 Dec 10:24 | yes |
| ai-brand-mention-check | live, manual only (moved in 26f6940b, item 1) | yes | 1 | 0 / 0 / 0 | 29 Nov 00:16 | yes |
| podcast-transcriber | live, manual only | yes | 1 | 0 / 0 / 0 | 6 Dec 15:49 | yes |
| wayback-domain-history (not one of the 8) | private | no (API 404 without auth) | - | - | - | - |

- Outside users: our own daily file (branch apify-usage, usage/2026-12-16.json, 04:09 IST) reports for the 4 actors with users30d = 1: active_30d_outside = 1, but outside_runs = 0 and outside_unique_users = 0. That field only subtracts the owner when the owner ran the actor in those 30 days (apify_usage.py outside_view), so the "1" may be us. The 12 Dec exposure plan says the 6 Dec runs were mostly one batch at 08:23 UTC across all actors (apify-exposure-upgrade-2026-12-12.md section 1). Honest reading: **0 proven outside users in 30 days; at most 1 per actor on 4 actors, unproven.** Counts in this CR use only proven outside users.
- All 8 are LIMITED_PERMISSIONS (same API call, 16 Dec 09:33 IST).

## 1. Goal (What & Why)
- Know where each outside user or run came from, and see every week which listing change moved real outside users.
- Give each of the 8 Store actors a ready cold-start pack (listing text, input examples, README, demo output) so a visitor can see what it does and try it cheaply, with honest claims only.
- Today we cannot tell a Store search visitor from a link from our sites, and we have no single weekly view per actor.

## 2. Scope & Constraints

### Part A: Attribution plumbing (tools only, no actor folder changes)
1. **Source tags on links TO Apify.** Make a link list apify-actors/proposals/cold-start-2026-12-16/links.md: for each actor, one Apify Store URL per channel we control (our sites, our READMEs off-platform, X, guides), each with utm_source=<channel>, utm_medium=<type>, utm_campaign=coldstart-<actor>. Links go TO apify.com only. Apify README/listing text must NOT gain outside links (Apify Store Publishing Terms 2.2.4.2(i), see /workspace/company/apify-cold-start-pack-2026-12-12.md section 2). Publishing or posting any link is Growth/Gavriel work after Dvir's yes, not this CR.
2. **Run origin, our runs only.** Add to the daily apify_usage.py output, per actor, a count of OUR listed runs by APIFY run origin if the run list gives it (meta.origin). Apify does not show an owner other users' runs (DOM answer, CR-apify-limited-permissions-and-outside-runs-2026-12-12, Part C), so this cannot attribute outside runs. DOM states in DOM-TO-GAVRIEL.md whether the field exists.
3. **Optional source input: NOT by default.** An optional referral/source input would change input schemas in live actor folders and be rarely filled by real users. Default: skip. If DOM thinks it is cheap and safe, it writes a proposal in DOM-TO-GAVRIEL.md and does not build it.
4. **Weekly attribution report (the feedback loop).** New script apify-actors/tools/apify_attribution.py that reads the daily files on the apify-usage branch (no new Apify calls, GET-only if any) and writes one weekly row per actor: proven outside users and runs, active_30d_outside, runs by others (all time), reviews, Store rank for up to 3 target queries (from the public Store search API, $0), and the change vs the week before. It also keeps a change log (listing change, date, actor) that Gavriel fills after each approved push, and prints "after change X: outside users went from A to B". Add it to the existing apify-usage workflow as a weekly step (Mondays) writing to the apify-usage branch. Count rule: an outside user counts only when proven (userId != owner, or owner ruled out); unproven "1"s are shown as "unproven", never as outside users.
5. **Fix the outside count** in apify_usage.py so active_30d_outside is marked "unproven" when the owner did not run the actor in the window and the count is > 0, unless another signal proves it. Keep the existing "unverified" behaviour.

### Part B: Cold-start pack per actor (staged, NOT in live actor folders)
6. Put the whole pack under apify-actors/proposals/cold-start-2026-12-16/<actor>/ (README.md, listing.json with title, description, seoTitle, seoDescription, categories, keywords; examples.json with 2-3 input examples; sample-output.json or .md). Reason: a merge to main that changes apify-actors/<live actor>/ makes apify-push rebuild that live actor automatically (apify-push.yml on.push paths). Staged files keep live actors untouched until Dvir's yes.
7. **Listing SEO: DOM writes new text** for all 8 actors (Gavriel, 16 Dec). Input: Appendix A (the 12 Dec playbook, pasted) and Appendix B (Apify terms and our listing rules). Current live text is in each apify-actors/<actor>/.actor/actor.json and README.md. Earlier v2 drafts for 5 actors are box files and are not needed. Keywords come from real Store search terms with a source and date (rank baseline: /workspace/company/apify-exposure-2026-12-12/rank-check.md, 12 Dec 2026: e.g. "domain due diligence" domain-checkup-report #30, "dmarc" #77, 14 of 17 head queries not in top 100). Any keyword without a source is marked "estimate". Length limits from repo tests: title < 60, SEO title <= 60, SEO description <= 160, description <= 300. Slugs never change. podcast-transcriber has no categories live: propose up to 3.
8. **Input examples:** 2-3 per actor, small and cheap (1-3 domains/URLs, reserved example domains), each valid against that actor's .actor/input_schema.json and using only real input keys.
9. **README rewrite:** what it does, who it is for, one working input example, sample output (labelled "illustrative" unless from a real dated run), limits, API and MCP sections as in the v2 drafts, ends with the Permissions section. No dollar amounts in READMEs (repo test). domain-checkup-report README is sha256-pinned (domain-checkup-report/tests/test_listing_pinned.py + live_listing_snapshot.json): the snapshot update is prepared in the pack and applied only with the push.
10. **Free-tier demo runs at $0 to us:** the demo is the prefilled input a visitor runs on their own account and free credits, kept tiny; plus stored sample output in the README. We never run demos from our own account to create activity. ai-brand-mention-check and podcast-transcriber call paid AI providers on our keys: their demo input must stay inside the existing free-plan caps (item 1 / 704bfbf6 zero-free-burn), and DOM states the cap per actor. Limited permissions stay as they are (all 8 LIMITED_PERMISSIONS); nothing in the pack needs more.
11. **Honest and legal:** no fake reviews, no runs or installs by our accounts, Dvir or bots to raise stats; no "#1/best/fastest/guaranteed"; no new "not charged" claims (INC-2026-12-12-05); no vendor or provider names leaked beyond what the listing already says; Apify terms respected.

### Part C: repo push lists match the live Store (repo metadata only)
12. The live Store (public Apify API) is the truth (Gavriel, 16 Dec). On 16 Dec 09:33-09:40 IST the API shows bulk-pagespeed-checker public and priced (pay-per-event since 26 Nov 2026), and ai-brand-mention-check public (rebuilt live as build 0.2.6 by apify-push run 49745231784, 09:37 IST). The repo still says otherwise:
   - `.github/workflows/apify-push.yml`: bulk-pagespeed-checker is on the PRIVATE path (and in `all-new`).
   - `apify-actors/tools/apify_guard.py`: `PRIVATE` includes bulk-pagespeed-checker.
   - `apify-actors/actors.toml`: `lane = "private"` for bulk-pagespeed-checker and for ai-brand-mention-check.
   DOM moves bulk-pagespeed-checker to the LIVE list as manual-only (like podcast-transcriber and ai-brand-mention-check, so no merge rebuilds it by itself), removes it from `all-new`, and sets both lanes to "live" in actors.toml. Update the tests that pin these lists. DOM changes nothing about the live listing, visibility or price, and does not push either actor. Note: the private guard would fail today for bulk-pagespeed-checker because it is public and priced; after this fix it is checked by the live guard.

**Out of scope:** price changes, publishing, new actors, the staged DNS-stack actor, wayback-domain-history (on hold), off-platform posts, any push to Apify.

## 3. Acceptance Tests ($0, offline)
1. Schema validation: every staged listing.json and input_schema change passes the existing limits (test_listing.py rules) and JSON schema checks.
2. Example guard: every example in examples.json validates against the actor's current .actor/input_schema.json (types, enums, ranges, required keys); a deliberately broken example fails.
3. README lint: fails on banned claims (#1, best, fastest, guaranteed, user counts), dollar amounts, vendor leaks, and any link to a host other than docs.apify.com / api.apify.com / reserved example domains; fails if README does not end with the Permissions section or H1 != "# " + title.
4. Attribution report: runs on fixture daily files and gives the expected weekly rows, week-over-week deltas and "unproven" marks; an unproven "1" is never counted as an outside user.
5. No live actor folder changed: git diff --name-only from the item start shows nothing under apify-actors/<live actor>/, and apify-push logs "nothing pushed" for this item's merges.
6. Existing suites stay green: apify-actors tests, each actor's tests.
7. Part C: tests show bulk-pagespeed-checker on the LIVE manual-only list, not in PRIVATE or `all-new`; actors.toml lanes for bulk-pagespeed-checker and ai-brand-mention-check are "live"; a diff of apify-actors/bulk-pagespeed-checker/ and apify-actors/ai-brand-mention-check/ shows no change.

## 4. Feedback Loop
- Weekly attribution report (Part A.4) per actor: proven outside users and runs, rank for target queries, change vs last week, and which listing change came before a move.
- Day 30 after an actor's approved listing change: fewer than 5 outside runs = no second rewrite (exposure plan section 8). Day-30 cold-start stop: fewer than 5 outside users = stop SEO/README work on that actor; unpublishing is Dvir's decision (cold-start pack 12 Dec, section 4).
- If rank improves but outside users do not, the next lever is the page (examples, sample output), not the title.

## 5. Go-Live Gate
- DOM does NOT push to Apify and does NOT copy pack files into live actor folders. When the pack and report pass, DOM writes in DOM-TO-GAVRIEL.md: "READY TO PUSH <sha>", the list of actors, and the exact files to copy.
- Pushing needs DOM's written E2E sign-off on that SHA, a READY docs/qa/<date>.md for it, Risk & Review check, and Dvir's yes (Gavriel asks). Rollout stays one actor per week (exposure plan section 7) so the weekly report can tell changes apart.

## 6. Owner Approvals Needed
- Each listing change / push to the Store: Dvir's yes, through Gavriel. Any price change: Dvir's yes (none proposed). Code and report: none.

## Open questions
None open. Gavriel answered the three draft questions on 16 Dec: no GCOS-141 file (cite SHORTLIST.md, REPLACEMENT-SCREEN-2026-12-15.md and his message); the live Store is the truth for bulk-pagespeed-checker (Part C); DOM writes new listing text (Appendix A and B).

## Appendix A: input for listing text (pasted from /workspace/company/sales-conversion-and-ranking-playbook-2026-12-12.md, Gavriel, 12 Dec 2026, Two-Eyes revised by DOM Architect + Risk & Review; box file)
Evidence tags: [P] primary official doc, [S] builder post/blog, [D] our own live data, [E] estimate, [U] unverified.

**Honest limits (section 0):** no marketplace publishes exact ranking weights. Our dataset shows correlation, not cause. "We have no proven outside user on any channel yet (Apify: 0 proven outside users, 0 paying, Console screenshot 12 Dec)." Every conversion lever is a hypothesis to test with the loop in section 5.

**Moves that apply to Apify listings (section 1):**
- Move 1: make every run succeed. Do NOT say "failed rows free" on any actor page until the fix is actually live on that actor (FTC substantiation; INC-2026-12-12-05).
- Move 2: break the cold start with off-platform examples and guides that point TO the Apify listing; never linked from the Apify README. Apify blog (19 Nov 2026): low-usage actors lose search discovery; "bring in your own users" [P].
- Move 3: rewrite titles / SEO fields / first README screen to the real search words. Title "is the most important field for SEO", match "the most likely search query"; name 40-50 chars; SEO description 145-155 [P docs.apify.com/academy]. We were absent from the top 100 for 14 of 17 head queries [D, rank check 12 Dec].
- Move 4: README first screen = what it does, what it returns, what it costs; add API snippet, MCP section, dated "What's new" [P Apify blog].
- Move 5: LIMITED_PERMISSIONS ("Trustworthiness"; full-permission actors are excluded from Apify MCP search and run [P]). All 8 are LIMITED_PERMISSIONS today (16 Dec).

**Section 2 (our dataset, 4,341 actors, search-hit sample, correlation only):** actors with 1+ review reach 10+ users/30d 66% vs 15% without; price shown in the first 160 chars of description 42% vs 23%; title says scraper/extractor/crawler 30% vs 17%. A first review typically needs 20-100 lifetime users. Job-niche sample: README mentions pricing/cost 54% vs 43% reach 10+; README mentions MCP/AI agent 52% vs 41%; description 200+ chars 48% vs 30%. "Cheap does not equal found" [S fade97, 23 Nov]. Base rate: first 30 days = a handful of users at best.

**Section 3 (cold-start trap):** Apify (19 Nov 2026): without usage an actor "won't show up at the top of Apify Store search, even if someone searches for its exact name" [P]. "Listing SEO only decides who sees us once someone searches; it cannot create the first users." Starter kit pieces: A runnable example repo (points TO Apify); B one short guide per product, off-platform only; C 30-60 s demo clip; D "Use with AI agents" README block with the MCP connection line; E free-to-try: "first N rows free" dropped, Apify already gives free-plan users $5/month credit; F review asks uniform and unincentivized. Effort cap (DOM Architect): one fast hygiene pass plus one starter repo, not weeks of polishing low-demand checkers. Outside user = a real person who is not the owner, Dvir or his alt accounts, any bot, or a QA/test/rank-check run; a one-off run is tentative until a repeat. No self-installs, self-runs or self-reviews, ever. Day-30 stop: under 5 outside users after A-D shipped = demand problem; stop optimizing that listing but keep Apify's daily default-input test green.

**Section 4.1 (Apify Store mechanics [P, 12 Dec]):**
- Quality score 0-100 correlates strongly with Store and MCP search rank. Categories: Reliability, Popularity, Feedback and community, Ease of use (title, description, input field descriptions, README), Pricing transparency, Trustworthiness (limited permissions), History of success, Congruency (title, description, README and schemas use the same words).
- Daily automatic test: default input must succeed within 5 minutes or the actor is flagged "under maintenance".
- Naming: title 40-50 characters; SEO name and SEO description (145-155 characters) show on Google; description 300 characters; do not rename the URL slug.
- README: 300+ words, intro in 2-3 sentences, tutorial as ordered list, input/output examples, FAQ; only H2/H3; main keyword in the first paragraph.
- Leaders put price per 1,000 in the subtitle and have Who-is-it-for, use cases, dated What's new, API code in Python/Node/cURL, "Use with AI agents", troubleshooting FAQ [D competitor read]. Our READMEs are 692-971 words with none of those. Note: our repo test forbids dollar amounts in READMEs, so the price stays on the Pricing tab and in the subtitle only.
- Real voices: failed runs hurt rank; discovery is a question people type; judge a niche after 8 weeks.

**Section 5 (feedback loop):** one change per actor per 14 days; log the date in a changes table. Outside users counted from authenticated runs with userId != ownerId. Milestone metrics: first outside run; 10 outside users; first outside repeat user; first review; first paid. With under ~20 outside users a weekly percentage change is noise, so use milestones and the day-30 stop rule. All counts exclude our tests, bots and scripts.

## Appendix B: Apify terms and our listing rules (binding for the pack)
1. **No outside links in Apify text.** Apify Store Publishing Terms section 2.2.4.2(i) (updated 15 Sep 2026; Risk & Review, 12 Dec): READMEs must not directly or indirectly offer, link to or promote any product or service outside Apify, "including in the Actor's readme, description, issues, or reviews", without Apify's written agreement. Allowed: Apify pages (docs.apify.com, api.apify.com), the libraries used, the target site, reserved example domains. Off-platform guides and examples link TO Apify, never the reverse (playbook section 3.1 hard rule). Source: playbook section 3.1 and 9.1; cold-start pack 12 Dec section 2 (0 off-platform links found in the v2 drafts).
2. **No fake or incentivized reviews or usage.** Apify Store Publishing Terms section 2.2.4.2(ii): no incentives, fake, multi-account or own-actor reviews. FTC 16 CFR Part 465 (sections 465.4, 465.5, 465.7(b)). No self-runs by Dvir, bots or team accounts to raise stats. Source: playbook section 3.1 F.
3. **Claims must be true today.** No new "not charged" / "failed rows free" wording until a dated live check proves it (INC-2026-12-12-05). No "#1", "best", "fastest", "guaranteed" or user-count claims (repo test_listing.py test_no_dollar_amounts_or_unsupported_claims).
4. **Repo listing tests** (apify-actors/tests/test_listing.py): title < 60, SEO title <= 60, SEO description <= 160, description 1-300; README first line = "# " + title and a short first screen with Returns, Cost and a JSON input example; Returns names real dataset fields; README ends with the Permissions section; no dollar amounts in README, CHANGELOG or .actor JSON; every input has a title and a real description; required inputs have a prefill.
5. **domain-checkup-report README is sha256-pinned** (its tests/test_listing_pinned.py + live_listing_snapshot.json): prepare the snapshot update with the pack.
6. **No price, visibility or slug change** in this CR. Store text fields are applied later by sync-store-meta.py or in Console, only after Dvir's yes.
