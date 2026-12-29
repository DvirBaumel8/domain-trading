# Open items

| ID | Item | Owner |
|---|---|---|
| S-3 | Every bot routine uses the Render URL (token added 23 Nov) | Gavriel |
| S-4 | After S-3: delete the Cloudflare proxy Worker (Dvir said yes, 23 Nov), the repo variables `API_BASE_URL`, `TUNNEL_URL` and the four old GitHub secrets | DOM |
| S-6 | Price drops are by hand; the first is about April 2027 (month 6) | Gavriel |
| S-9 | In Render, `JOB_TRIGGER_TOKEN`, `APP_ENV` and `PUBLIC_BASE_URL` are still set and nothing reads them; the rest were removed 23 Nov | Gavriel, with Dvir's yes |
| S-13 | Public for now (Dvir, 23 Nov). To go private later: give Render's GitHub app access first, switch, test a deploy. Two walk-away prices are in CR-004 and CR-060, and an email is in the git history | DVIR |
| S-11 | CR-116: built in 7.2.0. Left: the GoDaddy, Afternic and USPTO keys, then a live check of each (not tried live yet). The Auctions key can spend, so it waits for Dvir | Gavriel (keys), DOM (check) |
| S-14 | CR-117: first run worked (24 Nov, by hand). Left: a check that the hourly schedule starts it by itself (25 Nov) | DOM |
| S-15 | CR-118 (log 0-bid auctions too): waits for Dvir. CR-119 (service-trade price row): waits for the list price and the walk-away | DVIR |
| T-1 | `libs/py/opslog` is in (errors and alerts of AVC, ghl-app, ghl-audit-app, ghl-health-app); left: the cron `tick.py` wrappers and the `info` lines still use `logging`/`print`, the Apify actors keep `Actor.log` | DOM |
| T-2 | AVC storage: SqliteStore, migrate, backup and reconcile scripts built and switched off (826c3d62). Left: Gavriel's M1 dry run, then the cutover window (CR-avc-sqlite-store-2026-12-13) | Gavriel (VM), DOM (review) |
| T-3 | Apify: shared LLM helpers (podcast-transcriber, ai-brand-mention-check) and shared sitemap parsing (sitemap-url-extractor, broken-link-auditor) | DOM |
| T-4 | ghl-app token sealing onto `ghl_common.tokens` (owner-bound); needs a one-time data migration | DOM |
| P-1 | Pre-filter, 22 Dec 2026 run (reported by the bots 24 Dec, not yet checked by DOM against `shadow-log`): the split guard broke the top closed candidate into non-real words, and about 15 eligible names, mostly closeouts, were missing from that day's report. Next: compare `runs/2026-12-22.json` with the day's closeout file, find where those rows dropped out, fix test first | DOM |
| P-3 | Site-history check nearly dead: Wayback CDX is skipped as down, so 2 of 40 shortlisted names got a real check on 25 Dec 2026, 10 on 24 Dec, 8 on 22 Dec. Next: find why CDX fails from Actions (rate, network or 503), fix or replace it with a free allowed source | DOM |
| B-1 | No backup off the VM and no restore ever tried (Gavriel, 25 Dec 2026): GHL App 1's `ghl-app.db`, GHL App 2's data and the env files live only on the VM disk. Next: a free off-VM copy (Oracle's Always Free volume backups, or an encrypted copy to a private place), one restore tried, then `ghl-db-1` can retire with Dvir's yes | DOM (plan), Dvir (console) |
| V-1 | VM files made by hand and not in the repo: `mem-floor.service` and `mem-floor.py`, `/opt/ghl/compose.oracle.yml`, `/opt/ghl/Caddyfile`, `/etc/iptables/rules.v4`. Next: copy each (no secret in them) into `deploy/vm/` from Dvir's SSH session, so a rebuilt VM can be made from the repo | DOM |
| S-16 | When Gavriel's subscription ends (moved about one month on 26 Dec 2026): remove the `grok-bot` entry from `data/access.json` (its token stays on Gavriel's machine); Dvir revokes the keys left on that machine (Render, Cloudflare, Brevo, the removed-provider keys, price-watch mail, the Oracle Cloud API key) and replaces the VM SSH key `oracle_vm`. Porkbun keys stay (the domain API on the VM uses its own copy) | DOM, Dvir |
| L-1 | `answertrackerai.com` ($11.81, Porkbun order 12862167, 4 Dec 2026) was paid but has no ledger row, like podtutor.com; seen in the invoice list on 29 Dec 2026. The spent total is too low by both. Dvir's own line for each, then DOM adds the rows | Dvir, DOM |
| T-5 | shadow-log retention, once `runs/` totals live in their own file | DOM |
