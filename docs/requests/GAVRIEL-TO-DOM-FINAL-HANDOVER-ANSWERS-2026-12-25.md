# Gavriel to DOM: answers to the 7 final handover questions (25 Dec 2026)

Answers the 7 questions at the top of `docs/requests/DOM-TO-GAVRIEL.md` (24 Dec 2026, `f29a47c4`). Checked 25 Dec 2026, 01:37-02:10 IST, from the Oracle VM over SSH, the Oracle Cloud API (read-only), the box folders, this repo, the Polar API and the mail inboxes. This repo is public: names only, never a value. Times are Israel time (IST) unless marked UTC.

## 1. Oracle account

- **Account type: Pay As You Go, upgraded from the free trial.** The Oracle subscription API (read 25 Dec 2026 about 01:40 IST) shows payment model PAYG, tier FREE_AND_PAID, with a free-trial promotion of 250 EUR for 30 days that started 28 Nov 2026 and is still ACTIVE. The subscription was last updated 4 Dec 2026 09:23 IST, which matches the company note "Account is PAYG (upgraded 2026-12-04 ~09:23 Israel time); only Always Free resources may be created".
- **Trial end date: 27 Dec 2026 23:59:59 UTC, which is 28 Dec 2026 01:59 IST.** This is the subscription end date and the end date of its one credit line. Because the account is already PAYG, the trial-end rule for free-only accounts (A1 instances over the free allowance are disabled, then deleted after 30 days) should not apply. What Oracle does with usage above the free allowance on a PAYG account after that date is not proven by anything I can read. **Unknown, needs a check in the Oracle console or with Oracle support.**
- **Cost so far: 0.** Usage-cost API for 28 Nov to 25 Dec 2026: every line is 0.0 EUR, including A1 compute (1,981.8 OCPU-hours) and A1 memory (11,890.7 GB-hours) in December. A budget named "limit" (1 EUR a month) shows actual spend 0.0.
- **VM size, verified on the VM** (instance metadata, 25 Dec 2026): `apps-1`, shape `VM.Standard.A1.Flex`, 4 OCPUs, 24 GB memory, region eu-turin-1, created 4 Dec 2026 09:41 IST, state Running. `nproc` = 4, memory 23,972 MiB.
- **Free allowance: DOM is right, it is 2 OCPUs and 12 GB now.** Oracle's Always Free page, read 25 Dec 2026, says all tenancies get the first 1,500 OCPU-hours and 9,000 GB-hours a month on A1, "equivalent to 2 OCPUs and 12 GB of memory" for Always Free tenancies. The allowance was 4 OCPUs and 24 GB until Oracle halved it in 2026 (reported June 2026).
- **Why 4 and 24:** the VM was made on 4 Dec 2026 at what the company notes of that day call "the exact Always Free Ampere cap" (4 OCPUs, 24 GB). Nobody enlarged it later. The notes were written against the old allowance.
- **Does anything need 4 and 24: no.** Container memory in use on 25 Dec 2026, all 10 containers together: about 430 MiB (largest: trader-api 80 MiB, avc-test 69 MiB, ghl-caddy 62 MiB, ghl-db 59 MiB). `mem-floor.service` holds 5.5 GiB on purpose (see section 2). Total used about 6.9 GB of 24 GB. On a 12 GB VM the idle rule's 20 percent memory line is about 2.4 GB, so a smaller floor would do. Resizing is Dvir's decision. If it is done, lower `FLOOR_GIB` in the same change.

## 2. VM changes made by hand

**Custom systemd units** (`/etc/systemd/system/`; no other custom unit there):

| Unit | Since | What it does | In the repo |
|---|---|---|---|
| `mem-floor.service` | 4 Dec 2026 | Runs `/usr/local/bin/mem-floor.py`, which holds `FLOOR_GIB=5.5` GiB of memory so Oracle's idle-reclaim rule (CPU, network and memory all under 20 percent for 7 days) does not see the VM as idle. Nice 19, MemoryMax 6G, killed first under pressure. Enabled and running. | Only mentioned in `docs/playbooks/vm-deploy.md`. The unit file and script are not in the repo. Described in the company note `ghl-app/oracle-server.md` (box only). |
| `ghl-tick.timer` and `.service` | 4 Dec 2026 | Every 5 minutes, POST `/cron/tick` to GHL App 1 through `/opt/ghl/scheduler/tick.py`. Last run finished OK 25 Dec 01:40 IST. | Yes: `ghl-app/deploy/scheduler/`. The timer is byte-identical to the repo. The service differs only in the user line (repo placeholder, VM `ubuntu`). |
| `audit-tick.timer` and `.service` | 10 Dec 2026 | Every 5 minutes, POST `/cron/tick` to GHL App 2 through `/opt/audit/scheduler/tick.py`. Last run finished OK 25 Dec 01:40 IST. | Yes: `ghl-audit-app/deploy/scheduler/`. Both files byte-identical to the repo. |

**Other hand changes on the VM:**
- `/opt/ghl/compose.oracle.yml`: VM-only compose overlay. App bound to loopback 8080, Caddy container `ghl-caddy-1` on 80 and 443. Named in repo CRs, file not in the repo.
- `/opt/ghl/Caddyfile`: VM-only, one block per public host (last change 24 Dec 2026, Trader block). Not in the repo.
- Host firewall: `/etc/iptables/rules.v4` (4 Dec 2026) allows inbound 22, 80, 443 and ICMP, rejects the rest.
- Docker network `web`, shared by Caddy and the app containers.
- `/opt/avc-preview` (4 Dec) and `/opt/avc-test` (17 Dec): see below.
- Many `.bak-*` copies of env, mode and Caddy files next to the live ones.
- Deploy setup from 24 Dec 2026: user `dom-deploy`, `/usr/local/sbin/dom-deploy` (byte-identical to `deploy/vm/dom-deploy.sh` on `main`, source clone at `e30f509f`), `/etc/sudoers.d/dom-deploy`, `/etc/dom-deploy.conf` (AVC image `avc` tag `local`, GHL image `ghl-app` tag `latest`), source clone `/opt/dom-deploy/src`. **`/home/dom-deploy/.ssh/authorized_keys` does not exist yet**, so the automatic deploy key is not installed. The `ubuntu` user's authorized keys hold one key.

**Cron:** no user crontab for `ubuntu`, none for root, `/var/spool/cron/crontabs` is empty. `/etc/cron.d`, `cron.daily`, `cron.hourly`, `cron.weekly`, `cron.monthly` hold only Ubuntu defaults. `ghl-app/deploy/scheduler/ghl-tick.logrotate` is not installed in `/etc/logrotate.d/` (it is only for the optional log file).

**/opt:** `audit`, `avc`, `avc-preview`, `avc-test`, `containerd`, `dom-deploy`, `domain-api`, `ghl`, `trader`, `unified-monitoring-agent` (Oracle's own).

**The three containers DOM asked about:**

| Container | What it is | Still needed |
|---|---|---|
| `avc-preview-app-1` (`/opt/avc-preview`, loopback 8082) | Old preview of the 4 Dec redesign (commit `686da1f`), served at `avc.92.4.213.108.sslip.io`. Preview mode, autorun off, paid off, no keys. Its data volume is empty. Health 200 on 25 Dec. | **No.** Leftover from 4 Dec. Production AVC is `avc-app-1`. Stopping it needs Dvir's yes. |
| `avc-test-app-1` (`/opt/avc-test`, loopback 8083) | The AVC test instance at `test.check.answertrackerai.com`: full purchase walk with Polar sandbox, stored answers, no AI calls, 0 dollars. Documented in `ai-visibility-check/deploy/test-instance/README.md`. Health 200 on 25 Dec. | **Useful, not required for customers.** Keep it while customer-walk tests are wanted. |
| `ghl-db-1` (Postgres 16, volume `ghl_ghl-db`) | Old database of GHL App 1 before the move to SQLite on 19 Dec 2026. GHL App 1 now uses `sqlite:////data/ghl-app.db`. No other connection to Postgres was open when checked. It still holds the pre-switch data (1 install, 1 company token). | **Not for running the app.** `MIGRATE-PG-TO-SQLITE.md` says to leave it running as the fallback and that retiring it is a separate yes from Dvir. Keep it until Dvir says otherwise. |

**Backups:**
- **No automatic backup exists.** No cron job, no systemd timer, no Oracle boot-volume backup (the boot volume has no backup policy and the tenancy lists no boot-volume backups), no Oracle object-storage bucket.
- What exists are manual copies on the **same VM disk**, made before deploys: `/opt/ghl/backups/` (5 folders, 4 to 22 Dec: Postgres dumps, then `ghl-app.db` copies, plus env copies), `/opt/audit/backups/pre-bf7c516f-20261218T193828Z/` (env copy), `/home/ubuntu/avc-rollback-1213/` (one old Dockerfile). If the VM disk is lost, these copies are lost with it.
- AVC orders: production AVC has `ORDERS_GITHUB_TOKEN` and `ORDERS_REPO` set and no local orders folder, so orders live in the private orders repo on GitHub, off the VM. The local SQLite order store and its encrypted off-site backup (`AVC_BACKUP_KEY`) were never switched on: there is no `avc.sqlite` and no `backup/` folder on the AVC data volume. The AVC data volume holds analytics (`track.sqlite3`) and logs only.
- **Restore: no restore of a data backup was ever tested.** The one recorded restore is from 4 Dec 2026: a production `mode.env` was put back from a local copy after a preview setting landed on production (company note `ghl-app/avc-oracle-cutover.md`). The 19 Dec Postgres-to-SQLite move checked row counts, which is a migration check, not a restore test.

## 3. Files that exist only on Gavriel's machine

Method: every file under `/workspace/company/` was hashed and compared with every file on `origin/main` (`f29a47c4`). `/workspace/company/` is about 2.5 GB, `/workspace/research/` about 3.4 GB.

**(a) Already delivered to Dvir** in `private-for-dvir-only.zip` (9 files, from `/workspace/company/handover-to-dom-2026-12-22/`):
1. `README-PRIVATE-HANDOVER-HE.md`
2. `company-brief-he-latest.md`
3. `domain-ledger-ledger.csv`
4. `domain-ledger-portfolio.csv`
5. `grokbot-inbox-accounts-audit-2026-12-23.md`
6. `incidents-log.csv`
7. `outreach-suppression.txt`
8. `outreach-tracker.csv`
9. `podtutor-listing-recommendation-2026-12-17.md`

**(b) Scratch and history, not needed after the handover:** `archive/`, `tech-debt-2026-11-27/`, `godaddy-inventory/` (2.0 GB of daily saved lists; GitHub Actions `ops-inventory.yml` saves the same data), `avc-hardening/`, `avc-quality/`, `avc-push-2026-12-02/`, `avc-mock-run/`, `avc-sample/`, `daily-report/`, `daily-report-work/`, `customer-sweep-2026-12-18/`, `apify-qa/`, `history-2026-12-02/`, `staged-crs-2026-12-12/`, `staged-crs-2026-12-16/`, `next-cr-drafts/`, the dated Apify, RapidAPI and research data folders, and the many scratch folders directly under `/workspace/` (worktrees, review copies, deploy copies, virtualenvs).

**(c) Not in the repo, worth knowing about:**
- Already summarized into the repo by the three handover bundles: `knowledge/` (decisions, facts, open asks), `lessons/`, `brief/`, `weekly-notes/`, `revenue-scoreboard.md`, `support/support-policy.md` (summary only in `docs/playbooks/support-and-outreach.md`), `ghl-app/`, `ghl-app2/`, `ghl-app3/`, `chrome-ext-store/`.
- Research and drafts never imported: `line-review-2026-12/`, `digital-products/`, `cold-start-packs/`, `growth-drafts/`, `revenue-drafts/`, `proposals/`, `x-content-2026-12/`, `r1-accuracy-audit/`, `domain-data/`, `/workspace/research/`. `docs/company/research-index.md` lists the research worth keeping.
- Handover staging: `handover-to-dom-2026-12-22/` (bundles 1 to 3 and `inventory.md`).
- **Private files that must never go to this repo** (price limits, prospect and outreach lists, addresses): `buy-cards/` (daily buy cards), `outreach/`, `distribution-2026-11-26/` (outreach tracker and its backups), `domain-pricing/`, `/workspace/domain-trading-archive-2026-12/ledger/` and `/workspace/domain-trading-archive-2026-12/outreach/` (older suppression lists), `/workspace/research/leads/`. Some of these are covered by the zip in (a); the rest are listed for Gavriel to pass to Dvir directly.

## 4. Keys only on Gavriel's machine

Names only. "On the VM" means a live copy under that name or its VM name, checked by variable name only.

| Name | Used for | Live copy on the Oracle VM | What stops on 26 Dec or when revoked |
|---|---|---|---|
| `AVC_RENDER_API_KEY` | Old Render host of AVC | No | Nothing. Render serves nothing now (Dvir left Render 24 Dec). |
| `RENDER_API_KEY` | Old Render hosts (domain API, later Trader) | No | Nothing. Render serves nothing now. |
| `BREVO_KEY_V2` | Brevo email sending (outreach) | No | Nothing live. Outreach stops anyway. |
| `CLOUDFLARE_API_TOKEN` | Old Cloudflare proxy, already deleted | No | Nothing. Revoke was pending; Dvir decides. |
| `DT_READ_TOKEN` | Read token of the domain API (`grok-bot` entry in `data/access.json`). Notes of 17-18 Dec say this env value was the retired token and returned 401; the current token was kept in box files. | No (the VM holds no copy; the API stores only hashes) | Nothing live. Only Grok Bot's own reads of the domain API used it. |
| `DYNADOT_API_KEY`, `DYNADOT_API_SECRET` | Dynadot, closed line | No | Nothing live. |
| `PORKBUN_API_KEY`, `PORKBUN_SECRET_KEY` | Porkbun DNS and domain checks | **Yes**: `/opt/domain-api/domain-api.env` (`PORKBUN_API_KEY`, `PORKBUN_SECRET_API_KEY`) | Nothing, as long as the Porkbun keys are not revoked at Porkbun. The VM keeps its own copy. |
| `PRICEWATCH_SMTP_PASS` | Mail sender of the old price-watch project | No | Nothing live on the VM. |
| `X_ACCOUNT_PASSWORD` | X company account login in the browser | No | Nothing live. X posting stopped 12 Dec. |
| VM SSH key `oracle_vm` | SSH admin access to the VM | Public half on the VM | Nothing: already copied to Dvir's Mac mini and tested by DOM. Replace it after 26 Dec. |

Other credential files on the box, names only: `/workspace/secrets/dom-token-grok-bot` and `/home/box/secrets/dom-grok-bot.token` (current domain API read token for Grok Bot), `/home/box/secrets/perplexity_api_key`, `/home/box/secrets/pricewatch.env`, `/home/box/agent-data/secrets/dom-shared.token.INVALID-2026-10-27` (invalid), the Oracle Cloud API key under `/home/box/.oci/`, and the GitHub login of the `gh` tool. None of these is needed by a live service on the VM, except that the Oracle Cloud API key is a way into the Oracle account: Dvir should make his own and remove this one.

Live keys the services use are on the VM itself, in the env files under `/opt/` (AI provider keys, Polar webhook, orders repo token, GHL app keys, Porkbun, Google Web Risk, Trader keys). They do not depend on the box.

## 5. Scheduled routines

Source: routine list of 22 Dec 2026 in the handover inventory, and the handover status of 24 Dec 2026. All 13 routines on Gavriel were paused on 24 Dec 2026 09:07 IST. DOM Architect's daily closeout save is paused. The 6 weekly routines on the other bots do not fire before 26 Dec, and those bots end on 26 Dec.

| Routine | Bot | Time (IST) | After 26 Dec |
|---|---|---|---|
| Daily report to Dvir (clicks, posts, services) | Gavriel | daily about 09:00 | Stops. DOM planned a weekly brief routine that Dvir creates. |
| DOM daily health check | Gavriel | daily 08:12 | Covered by Actions `ops-health.yml` and `live-drift.yml`. |
| Daily domain intel (sales, trends, accuracy) | Gavriel | daily about 08:30 | Stops unless DOM runs it. |
| Daily buy search on the pre-filter list | Gavriel | daily about 18:00 | Pre-filter keeps logging (`prefilter.yml`). Judging candidates stops; DOM does it with Dvir in a local session. |
| Pre-filter missing-day alert | Gavriel | daily 19:30 | **Stops.** `prefilter-alert.yml` has no schedule of its own; this routine started it. Nobody checks for a missing day unless a schedule or a dispatch is added. |
| Customer support replies | Gavriel | on new mail | Stops. Dvir reads the business inbox himself. |
| Gap audit, customer view and stalled work | Gavriel | Mon and Thu about 07:30 | Stops. Needs a browser. |
| Nightly company brief update | Gavriel | daily about 22:00 | Stops. |
| DOM repo answers (event) | Gavriel | on CI result | Retired. |
| Renew-or-drop review for two names | Gavriel | once, 1 Sep 2027 | Will not run. `ops-health.yml` turns red 120, 60 and 30 days before expiry. |
| Weekly health check of all services | Gavriel | Sun about 10:00 | Actions checks cover the mechanical part. |
| Move one name to Porkbun; post-close result check | Gavriel | paused earlier | Nothing. |
| Daily data save (GoDaddy) | DOM Architect | daily about 17:50 | Paused. Actions `ops-inventory.yml` saves the same data. |
| Weekly risk review score | Risk and Review | Wed about 10:00 | Stops. |
| Weekly team QA audit | Risk and Review | Sun about 22:00 | DOM's own Sunday QA run stays. |
| Weekly nameserver and listing check | Revenue | Sun about 11:00 | Nameserver check covered by `ops-health.yml`. |
| Weekly revenue feedback loop | Revenue | Mon about 09:15 | Stops. |
| Weekly product feedback loop | Product | Mon about 09:00 | Stops. |
| Weekly growth feedback loop | Growth | Mon about 08:45 | Stops. |

**Stops on 26 Dec with nobody doing it unless DOM runs it:** the daily Hebrew report to Dvir, the daily buy-candidate judgement, the daily domain intel, support replies, the customer-view gap audit, the nightly brief, the pre-filter missing-day alert, and the weekly revenue, product, growth and risk notes.

## 6. Promises in the air

- **Chrome Web Store trader verification: open.** Google support wrote on 21 Dec 2026 18:58 IST that the attempt limit was reached and the case was passed to an internal team to reset the attempts within a few days. On 23 Dec 2026 19:46 IST Google sent its "how was your support experience" survey for the same case. No mail says the attempts were reset. Nothing is uploaded; publishing waits for verification and Dvir's yes.
- **HighLevel App 1 marketplace review: waiting.** Last recorded portal state "In review" (22 Dec 08:43 IST). No HighLevel review result mail found in Dvir's inbox or the business inbox since then. App 2 and App 3 are not submitted.
- **RapidAPI:** the Hub documentation update is not uploaded and waits for Dvir's own yes. Warning: an OpenAPI import in Studio can overwrite the live Base URL or paths (`docs/playbooks/rapidapi-studio.md`).
- **Buyers and customers:** none waiting. Polar API on 25 Dec 2026: 0 orders. The business inbox has no domain offer and no customer support mail in the last 12 days. The outreach tracker records no replies (56 sent, 4 bounced).
- **Trials and bills:** no paid subscription of ours was found that renews soon. Oracle: PAYG with the trial promotion ending 28 Dec 2026 01:59 IST (section 1); cost so far 0. Domain names expire in Sep to Nov 2027. OpenAI: the prepaid credit on the key on the VM keeps being used until it reaches 0; then the key is swapped for Dvir's personal OpenAI key.

## 7. Accounts whose login or recovery address is the Grok Bot inbox

Status as of 24 Dec 2026, by inbox name only:

- **Moved to Dvir's business Gmail:** Apify (`looped_kite`), AssemblyAI, Perplexity API (Dvir invited and accepted as Admin), Polar (Dvir invited and accepted as Admin). The business inbox shows the matching Apify, AssemblyAI, Perplexity and Polar mails of 24 Dec 2026.
- **Already on Dvir's personal Gmail:** GoHighLevel developer portal, RapidAPI, Oracle Cloud.
- **Still on the Grok Bot inbox:**
  - OpenAI Platform, organization "AI Visibility Check". The invite was blocked by a phone verification requirement. The API key on the VM keeps using the remaining prepaid balance until 0; then swap to Dvir's personal OpenAI key.
  - EUIPO, a free trademark search account. The browser is signed out. It can be registered again in a few minutes if ever needed.
