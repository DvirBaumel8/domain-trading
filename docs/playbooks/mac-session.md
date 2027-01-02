# Playbook: the session on Dvir's Mac (planned for Wednesday 30 Dec 2026)

For DOM in a **local Claude Code session on Dvir's Mac**, in this repo's folder, with Dvir present. Goal: DOM works on the server without Gavriel, and Letter Heron is ready to open. (Done 30 Dec 2026; what is left is in `letters/README.md`.)
Start: `git pull`, read `CLAUDE.md`, this file, `docs/playbooks/vm-deploy.md`, `letters/README.md` and the newest part of `docs/requests/GAVRIEL-TO-DOM-LETTERS-LIVE-2026-12-30.md`. **Look before each step: skip what is already done.** Speak short plain Hebrew.

**Always:** no key, password, code, address or env file content in the chat, a screenshot, a log or the repo. Dvir types every login, password and code. A secret goes from the provider's page straight into its place (the VM's env file or a GitHub secret), never through the chat. Before changing a file on the VM, copy it next to itself. No money, no card and no live switch in this session, except where a step says "Dvir's yes".

| # | Step | Dvir | Minutes | Done when |
|---|---|---|---|---|
| 1 | **Can we get in?** `ssh` to the VM with the Mac's own entry; `docker ps`; free disk | nothing | 2 | all sites listed and up |
| 2 | **Automatic deploys** (the 3 GitHub secrets): `vm-deploy.md`, "Steps 5 to 9 by DOM on Dvir's Mac". First install the current `deploy/vm/dom-deploy.sh` as `/usr/local/sbin/dom-deploy` | GitHub login if asked | 10 | the dry run is green with "nothing to do" |
| 3 | **Letter Heron on the VM, demo**: `letters/README.md`, "Server install", if Gavriel did not finish work order 22 part D. Env: `LETTERS_LIVE=0`, `LETTERS_OFFER=plain`, `LETTERS_BRAND=Letter Heron`, `LETTERS_CONTACT=help@letterheron.com`, `LETTERS_BASE_URL=https://letterheron.com`. Caddy: `letterheron.com`, and `www` redirected to it | nothing | 15 | `https://letterheron.com` says "Demo", one demo order ends well, the other sites answer as before, a push to `letters/` deploys by itself |
| 4 | **Lob account** (free developer plan) and its **test** key into `/opt/letters/letters.env` as `LOB_TEST_KEY`. Stop if it asks for a card, a company document or a US company | email, password, code, terms | 10 | `proof.py` gave 5 PDFs; DOM looked at each |
| 5 | **PayPal:** is the account personal or business? Changing it to business is free: Dvir's yes, he fills his own details. Then developer.paypal.com: one **sandbox** app, its two keys into the env file as `PAYPAL_SANDBOX_CLIENT_ID` and `PAYPAL_SANDBOX_SECRET`, restart, one play-money order **in a private window, as a US buyer without a PayPal account**, on a phone width and a computer width. In PayPal's website payment settings, "PayPal account optional" must be on (Dvir switches it) | login, the business details | 15 | the sandbox order is paid; written down: is a card offered without a PayPal account, does the receipt show the order page. **No card offered: do not open with PayPal alone.** Then DOM reads Allpay's own price and terms pages with Dvir (who may register, dollars, fees; `knowledge/0043`), and he decides; it has a monthly fee, so nothing is opened without his yes |
| 5b | **Emails to customers:** a free Resend account (100 a day, no card; docs read 29 Dec 2026) with the company inbox, domain `letterheron.com`. DOM adds its DNS records through Porkbun; the key goes into the env file as `RESEND_API_KEY`. Stop if it asks for a card | login, code | 10 | a demo order with Dvir's test inbox gets the email |
| 6 | **Lob's terms** next to our `/terms`: DOM reads Lob's page and lists differences | nothing | 5 | differences fixed in `letters/info.py` or none |
| 7 | **Off-VM backup** (gap B-1): show Dvir the free Oracle option and its exact limits; set it only if it costs $0 | yes or no | 10 | one backup exists, date written in `gaps.md` |
| 8 | **Hand-made VM files into the repo** (gap V-1): copy `mem-floor`, `compose.oracle.yml`, `Caddyfile`, `rules.v4` to `deploy/vm/`, after reading each for secrets | nothing | 5 | committed, V-1 closed |

**The live site is older than `main`** (30 Dec: `7f4bbfc4`): step 3 brings the prices Dvir approved on 30 Dec, the second-letter promise, the AARP and "still charged" pages. If the env file has a `LETTERS_DAILY_CAP` line, remove it: the code holds 20 a day when live (Dvir, 30 Dec) and 50 in the demo.

**If time is left** (each stands alone):
- Porkbun connector: porkbun.com → Account → API Access: lower it to "Manage, but no purchases" (Dvir, 1 minute).
- Google Ads account for the keyword planner, if Gavriel did not finish work order 20: no campaign, no card (Dvir logs in).
- Chrome Web Store trader verification: due about 16 January 2027 (Dvir's details).
- OpenAI phone verification (Dvir).

**Not in this session:** `LETTERS_LIVE=1`, live PayPal or Lob keys, a card at Lob, a real letter. They come right after it, when Dvir has seen the proofs and the sandbox order (prices: approved 30 Dec). Changing the VM's SSH key waits for Gavriel's last day (gap S-16).

**At the end:** one commit with what was done (dates, no secrets): `letters/README.md` table, `vm-deploy.md`, `ops/live-manifest.json`, `gaps.md`, `brief-he.md`. Tell Dvir in 5 lines what works and what is left.

## Next time on the server (found in the review of 30 Dec 2026, none is urgent)
- Caddy, block `letterheron.com`: `reverse_proxy letters:8080 { lb_try_duration 20s }`, so that a visitor waits a moment instead of seeing an error while a new version starts. Validate, reload, and copy the change to `deploy/vm/host/Caddyfile`.
- B-1: try a restore of the disk backup once, and set a monthly one (free tier: five backups).
- PayPal: the account holds US dollars, or accepts and converts them (else a payment waits as "pending": `payment_is_held` in `letters/README.md`).
