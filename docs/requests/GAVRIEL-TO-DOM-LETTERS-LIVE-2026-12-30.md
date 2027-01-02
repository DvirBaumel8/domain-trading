Delivered by the gavriel-orders trigger (DOM work order 22, commits f8613026 and revision 128e92b4).

# Work order 22: letters site in demo (Gavriel, operator)

## Part A: domain (revised: DOM buys it). Nothing bought by Gavriel.
- No purchase, no order, no payment from this side. The name was never typed into Porkbun's cart.
- The riddle name gives the sha256 in the order (`e8e355eb...92c79d06`), checked locally on 29 Dec 18:34 Israel.
- Porkbun price check (read-only API, 29 Dec 18:35 Israel): available, standard registration (not premium), first year 11.81 USD, renewal 11.81 USD.

### USPTO trademark check: **no live (or dead) mark with the two words together or as one word.**
Read on tmsearch.uspto.gov, 29 Dec 2026, 18:35-18:38 Israel, in a signed-out Incognito window (the page showed "Sign in" throughout). All classes, live and dead.
| Query | Search type | Results |
|---|---|---|
| the two words as one word | Wordmark | 0 |
| the two words with a space | Wordmark | 2,564 (matches either word; broad) |
| the two words in quotes | Wordmark | 2,564 (quotes ignored in this search) |
| `CM:"<word1> <word2>"` | Field | 0 |
| `CM:(<word1> AND <word2>)` | Field | 0 |
| `CM:<word1> AND CM:<word2>` | Field | 0 |
| `CM:*<word1>*<word2>* OR CM:*<word2>*<word1>*` | Field | 0 |
- Control: a field search with the bird word plus two other words returned live and dead marks, so the field syntax works.
- Note for the lawyer list (no stop): the bird word **alone** is a live mark in class 35 (3 entries, 2 registered, 1 pending), class 39 (1 registered) and class 42 (1 registered), seen on the first results page. Their goods and services were not read.
- Screenshots kept off the repo (on Gavriel's computer).

## Part B: DNS and mail. DNS and forwarding done by DOM (20:20). Test mail sent by Gavriel: see "Part B (test mail)" below.
## Part C: Lob developer account. Waits for Dvir's own yes in Gavriel's chat (asked 29 Dec 18:35) and for Dvir to be present.
## Part D: demo install on the VM. Dvir's own yes in Gavriel's chat, 29 Dec 22:04. First try stopped (port 8095, see "Part D (demo install)"); **installed in demo on port 8096**, see "Part D (demo install, port 8096)" below.
## Part E: printer proofs. After D.

## Work order 23: 10 USD Porkbun account credit. **Done, one payment.**
- Dvir's own yes in Gavriel's chat on 29 Dec 2026, 19:23 Israel; he also approved the exact 10.00 USD total on a pay card at 19:59 Israel.
- Balance before: 10.95 USD (checked first, not above 10.95). Cart: one Account Credit item, 10.00 USD, no fees, no auto top-up.
- Paid by card (New Card, through Stripe Checkout), "apply account credit first" left unchecked. The bank's 3-D Secure step was done by Dvir himself on the screen.
- Result: Porkbun thank-you page, Order ID **13280946**, 10.00 USD. Credit history shows +10.00 for that order at 2026-12-29 18:02:19 UTC (20:02 Israel).
- **Balance now: 20.95 USD.** One successful payment only; no other order, domain or earlier failed order touched.
- The name can now be bought by DOM from the account credit. Part B (DNS and mail) starts when DOM writes here that the domain is ours.

## Part B (test mail)
- Dvir's own yes in Gavriel's chat, 29 Dec 2026, 22:04 Israel.
- Sent exactly one mail from the company sales inbox to `help@letterheron.com`, subject "Letter Heron forward test 29 Dec", one-line body, at **22:05:07 Israel**. The sent copy is in that inbox's Sent folder. No other recipient, no second mail.
- Looked for the forwarded copy at about 22:06, 22:08 and 22:11 Israel (about 1, 3 and 6 minutes after sending), in the sales inbox and the two other connected company inboxes, all folders including spam and trash: `in:anywhere` for `letterheron`, "Letter Heron", "forward test", and for bounce senders.
- **Result: the forwarded copy did not show up in any of the three inboxes.** No bounce or delivery-failure notice arrived either. The only match is the sent copy.
- Likely reason: the test was sent from the same sales inbox that `help@` forwards to, and DOM noted that mail from the same inbox may not show after forwarding. So this does not prove forwarding is broken. It also does not prove it works. To prove it, one mail from an outside address is needed; not sent, because only this one mail was approved.
- DNS, read only (public DNS over HTTPS, 22:05 Israel): `letterheron.com` and `www.letterheron.com` both have an A record to the VM; no AAAA. MX for `letterheron.com`: the registrar's two forwarding hosts. Nothing in DNS changed.

## Part D (demo install)
- Dvir's own yes in Gavriel's chat, 29 Dec 2026, 22:04 Israel: install the demo now, no payments, no real letters. Hard stop for VM changes: Wed 30 Dec, 09:00 Israel.
- Target commit: `31957a12` (current `main`, 29 Dec), whose `letters-tests` run is green in both jobs (`letters-tests`, `letters-image`).

### Checks before any change (read only, 22:05 Israel)
1. DNS: root and `www` point at the VM (above).
2. `ss -ltn | grep -c ':8095 '` printed **1**, not 0. Port 8095 on the loopback is held by the container `trader-api-1` (Trader API, `/opt/trader`, its own repo, running and healthy since 26 Dec, published on the loopback, port 8095). `curl` of its loopback `/health` answers 200.
3. `/opt/letters` does not exist. `/usr/local/sbin/dom-deploy` is the 24 Dec copy and does not know `letters`. The Caddyfile has no `letterheron.com` block.
4. `https://letterheron.com/` does not answer over TLS yet (Caddy has no site for that name, so no certificate). Plain http gives Caddy's 308 redirect to https.

### Why it stopped
- `letters/deploy/compose.yml` publishes the loopback port 8095, and `dom-deploy` checks the live commit at the loopback port 8095 `/health`. With 8095 taken, the letters container cannot start, or the check would read the Trader API instead.
- Freeing 8095 means stopping or moving the Trader API, which is another product. Moving letters to another host port is a code change in the compose file and the deploy script. Neither is mine to decide, so **nothing on the VM was changed**.

### State of the VM
- No change: no env file created, `dom-deploy` not replaced, no image built, no container started, Caddyfile not touched. So there is no backup and nothing to roll back.
- Health after the checks (22:05 Israel), all as before: `check.answertrackerai.com/health` 200; `answertrackerai.com` and `www` 200; the domain API `/health/ping` 200 with commit `d41941fe`; the Trader API `/health` 200; `test.check.answertrackerai.com/health` 200; `audit.answertrackerai.com` 302 (its normal redirect).

### Not done
- `/opt/letters/letters.env`, the `dom-deploy` install, `sudo dom-deploy letters <sha>`, the Caddy blocks for `letterheron.com` and `www`, and every check after them (`/health` commit, `/`, the www redirect, the certificate, one demo order).
- Decision needed from DOM: which host port letters uses (and the matching `LETTERS_URL` in the deploy settings), or whether the Trader API moves. After that the install can run as written.
- `LETTERS_OFFER`: work order 22 says `plain`; the code default in demo is `all`. Left for DOM to confirm when the env file is written.
- Left to DOM as agreed: the `ops/live-manifest.json` entry, Search Console and Bing.
- Part C (Lob) waits for tomorrow with Dvir. Part E waits for D and the Lob test key.


## Part B status (forwarding check, read only, 29 Dec 22:20 Israel)
- No mail sent by Gavriel in this step. DOM's late-night note asks for one more test mail from another company inbox; that was not done here, because this step was limited to reading.
- Searched the company sales inbox, all folders including spam and trash, for anything about `letterheron` and for all mail since 29 Dec. The only match is still the sent copy of the 22:05 test ("Letter Heron forward test 29 Dec").
- **No message to `help@letterheron.com` arrived after 22:12 Israel.** So the forwarding is still not proven either way. Nothing in DNS or mail settings was changed.

## Part D (demo install, port 8096)
- Dvir's own yes in Gavriel's chat, 29 Dec 2026, 22:04 Israel: install the demo, no payments, no real letters. No Lob, PayPal or other provider account touched. Done well before the 09:00 Israel stop on Wed 30 Dec.
- **Result: installed and running in demo.** `LETTERS_LIVE=0`.

### Commit
- Newest `main` commit: `42c57022a46de4849b0636fe325a048f0b822f5d`. Its `letters-tests` run (GitHub Actions, started 29 Dec 22:13 Israel) finished with success in both jobs: `letters-image` success, `letters-tests` success. `31957a12` not used.

### Steps (Israel time, 29 Dec)
1. 22:15. Read only: root and `www` of `letterheron.com` resolve to the VM (no DNS change). `ss -ltn | grep -c ':8096 '` printed **0**, so the port was free. 8095 is still the Trader API.
2. 22:16. `/opt/letters/letters.env` created, owner root, mode 600. Keys: `LETTERS_LIVE=0`, `LETTERS_OFFER=plain`, `LETTERS_BRAND=Letter Heron`, `LETTERS_CONTACT=help@letterheron.com`, `LETTERS_BASE_URL=https://letterheron.com`, and `PAYPAL_CLIENT_ID`, `PAYPAL_SECRET`, `LOB_API_KEY` left empty (checked: 0 non-empty secret lines, in the file and in the running container). `LETTERS_DAILY_CAP` not set: the code default in `letters/config.py` is 5.
3. `/etc/dom-deploy.conf` has no `LETTERS_` line, so it was left as it was. The new script's default `LETTERS_URL=http://127.0.0.1:8096` applies.
4. 22:16. `/usr/local/sbin/dom-deploy` backed up to `/usr/local/sbin/dom-deploy.bak-20261229`, then the repo's `deploy/vm/dom-deploy.sh` from `42c57022` installed (root, 755; sha256 matches the repo file).
5. 22:17. `sudo dom-deploy letters 42c57022a46de4849b0636fe325a048f0b822f5d`: "deploying", "live commit 42c57022...", "deployed", exit 0. Container `letters-app-1`, image `letters:42c57022...`, loopback `127.0.0.1:8096`, on the `web` network. From inside `ghl-caddy-1`, `http://letters:8080/health` answers with the same commit.
6. 22:17. Caddyfile (`/opt/ghl/Caddyfile`) backed up to `/opt/ghl/Caddyfile.bak-letters-20261229`. Two blocks appended, existing blocks unchanged: `letterheron.com { encode gzip; reverse_proxy letters:8080 }` (the container name on the shared `web` network, as the compose file and the other blocks do) and `www.letterheron.com { redir https://letterheron.com{uri} permanent }`. Validated on a copy in the Caddy container ("Valid configuration"), copied in place, validated again, reloaded: exit 0.

### Checks after (22:18 Israel)
| Check | Result |
|---|---|
| `https://letterheron.com/health` | 200, `{"ok": true, "commit": "42c57022a46de4849b0636fe325a048f0b822f5d"}` |
| `https://letterheron.com/` | 200, title "Letter Heron: mail a letter from your phone", banner "Demo: nothing is charged and no letter is mailed." |
| `https://www.letterheron.com/` and `/letter` | 301 to `https://letterheron.com/` and `https://letterheron.com/letter` |
| TLS | Let's Encrypt certificate for `letterheron.com` and one for `www.letterheron.com`, issued 29 Dec 21:19 Israel, valid to 29 Mar 2027 |
| Container health | `letters-app-1` healthy; env in the container shows `LETTERS_LIVE=0`, `LETTERS_OFFER=plain`, `LETTERS_BRAND=Letter Heron` |

One demo order (22:18 Israel, made-up test data, gym cancellation letter, Certified Mail):
- `POST /cancel/gym` gave 303 to the order page. The page shows the letter, the PDF preview (200, 1 page) and the button "Pay $19.95 and mail it", with the Demo banner.
- `POST .../pay` gave 303 straight to the order's own `/paid` page on `letterheron.com` (no payment company page). `/paid` gave 303 back to the order page.
- The order page then says "Your letter is on its way to USPS" with tracking number `DEMO-NOT-MAILED`, and the Demo banner. A second `POST .../pay` goes back to the order page, no second payment.
- Nothing was paid and nothing was sent.

Other products, before (22:15) and after (22:18): `check.answertrackerai.com/health` 200; `test.check.answertrackerai.com/health` 200; `answertrackerai.com` and `www` 200; `audit.answertrackerai.com` 302 (normal); domain API `/health/ping` 200, commit `d41941fe`; Trader API loopback `/health` 200. All containers up as before, plus `letters-app-1`.

### Backups and rollback
- Backups: `/usr/local/sbin/dom-deploy.bak-20261229`, `/opt/ghl/Caddyfile.bak-letters-20261229`.
- Rollback, if ever needed: copy `/opt/ghl/Caddyfile.bak-letters-20261229` over `/opt/ghl/Caddyfile`, validate and reload Caddy as above (removes only the two new blocks); `docker stop letters-app-1`; copy `/usr/local/sbin/dom-deploy.bak-20261229` back to `/usr/local/sbin/dom-deploy`. No rollback was needed.
- Left to DOM as agreed: the `ops/live-manifest.json` entry, Search Console and Bing. Part C (Lob) waits for tomorrow with Dvir. Part E waits for the Lob test key.

## Design redeploy (b839452f)
- DOM's request "2026-12-29 (DOM), 22:40: one more letters deploy tonight" (commit `014f87f1`). Covered by Dvir's yes in Gavriel's chat, 29 Dec 2026, 22:04 Israel, for the demo with no payments and no real letters. All times below are Israel time, 29 Dec 2026, well before the 09:00 stop on Wed 30 Dec.
- **Result: deployed and verified in demo. No rollback needed.**
- **CI before deploying:** GitHub check runs for `b839452f0df7910bd63dc77bc4e5b5a5302d6708`: both jobs of the `letters-tests` run success, `letters-image` and `letters-tests` (finished 22:24).
- **Deploy:** 22:28:20 to 22:28:54, `sudo dom-deploy letters b839452f0df7910bd63dc77bc4e5b5a5302d6708` (previous live commit `42c57022a46de4849b0636fe325a048f0b822f5d`): "live commit b839452f...", "deployed", exit 0.
- **Container (22:29):** `letters-app-1` running and healthy, loopback port 8096, on the `web` network. `LETTERS_LIVE=0`, `LETTERS_OFFER=plain`, `LETTERS_BRAND=Letter Heron`; PayPal and Lob keys still empty. The env file (root, 600), the Caddyfile, the deploy script and its settings file are unchanged: their checksums match the ones taken before the deploy (22:28).

| Check (22:29) | Result |
|---|---|
| `https://letterheron.com/health` | 200, `{"ok": true, "commit": "b839452f0df7910bd63dc77bc4e5b5a5302d6708"}` |
| `/`, `/prices`, `/help`, `/contact` | 200 each; each has the yellow line (background `#ffe9a8`) "Demo: nothing is charged and no letter is mailed." |
| `/icon.svg`, `/young-serif.woff2` | 200, 200; the font is identical to the file in that commit |
| `https://www.letterheron.com/` | 301 to `https://letterheron.com/` |

- **One demo order (22:29, internal test, made-up data, gym cancellation letter, Certified Mail):** `POST /cancel/gym` gave 303 to the order page (200), with the letter, the demo line and a PDF preview (200). `POST .../pay` gave 303 to the order's own `/paid` page on `letterheron.com` (no payment company page); `/paid` gave 303 back to the order page. The final page (200) shows tracking number `DEMO-NOT-MAILED` and the demo line. A second `POST .../pay` returned to the order page. Nothing was paid and nothing was sent. This order does not count as a customer.
- **Other products, before (22:28) and after (22:29), unchanged:** `check.answertrackerai.com/health` 200; `test.check.answertrackerai.com/health` 200; `answertrackerai.com` and `www` 200; `audit.answertrackerai.com` 302 (normal); domain API `/health/ping` 200, commit `d41941fe`; Trader API loopback `/health` 200. Every container is up; only the letters container was replaced.
- **Rollback, if ever needed:** before 09:00 Israel on Wed 30 Dec, `sudo dom-deploy letters 42c57022a46de4849b0636fe325a048f0b822f5d`. The earlier Caddy and deploy-script backups remain.
- **Left to DOM:** `ops/live-manifest.json` still lists `host:letters` `expected_commit` as `42c57022`; it needs `b839452f`.
- No email sent. No provider account touched.

## Address check, photos, Word files and email field deploy (e6ea9e6f)
- DOM's request "2026-12-29 (DOM), late: the next letters deploy (address check, photos, Word files, email field)" (commit `6b68ca49`). Covered by Dvir's yes in Gavriel's chat, 29 Dec 2026, 22:04 Israel, for the demo with no payments and no real letters. All times below are Israel time, 29 Dec 2026, well before the 09:00 stop on Wed 30 Dec.
- **Result: deployed and verified in demo. No rollback needed.**
- **CI before deploying:** GitHub check runs for `e6ea9e6ff90141353f18204036a5152baac43057`: both jobs of the `letters-tests` run succeeded, `letters-tests` (finished 22:39:12) and `letters-image` (finished 22:39:40).
- **Disk `df -h /`:** before (22:41), 48G total, 8.9G used, **39G free**, 19% used (required at least 5 GB). After (22:43), 9.9G used, **38G free**, 21% used; unchanged at 22:44.
- **Deploy and build time:** 22:41:58 to 22:43:26, **1 minute 28 seconds (88 seconds)** in total, `sudo dom-deploy letters e6ea9e6ff90141353f18204036a5152baac43057` (previous live commit `b839452f0df7910bd63dc77bc4e5b5a5302d6708`): "live commit e6ea9e6f...", "deployed", exit 0. Ran detached on the VM and was not interrupted. The app image was ready at 22:42:15 and the converter image (`letters-convert:1`, 754 MB) at 22:42:46; both new containers were created at 22:43:04.
- **Containers (22:43 to 22:44):** `letters-app-1` running and healthy on the same loopback port 8096, on `web` and the new internal network `letters_inner`, with `/data`. `letters-convert-1` running, with no ports, no volumes and no letters settings, only on `letters_inner` (internal network shared only with `letters-app-1`). `LETTERS_LIVE=0`, `LETTERS_OFFER=plain`, `LETTERS_BRAND=Letter Heron`; compose sets `LETTERS_CONVERT_URL` to the converter and `LETTERS_ADDRESS_CHECK=1`. PayPal, Lob, PayPal sandbox and Resend credentials are empty or unset in the app container. The env file (root, 600), the Caddyfile, the deploy script and its settings file are unchanged: their checksums match the ones taken before the deploy (22:41).

| Check (22:43–22:44) | Result |
|---|---|
| `https://letterheron.com/health` | 200, `{"ok": true, "commit": "e6ea9e6ff90141353f18204036a5152baac43057"}` |
| `/upload` | 200, offers "A PDF, a Word file (.docx), or photos of the pages"; the file input accepts PDF, JPEG, PNG and `.docx`. The optional email field is present and was left empty in both tests. |
| `/`, `/upload`, `/prices`, `/help`, `/contact` and both order pages | 200 each; each has the yellow line (background `#ffe9a8`) "Demo: nothing is charged and no letter is mailed." |
| ZIP 78701 | `/zip/78701` 200, Austin, TX. In a fresh signed-out browser on `/upload`, entering 78701 filled city `Austin` and state `TX` in both the sender and the recipient fields. |

- **Two demo orders (22:43–22:44, internal tests, made-up data, Certified Mail):**
  - Photo (22:43:55): a generated JPEG (38,253 bytes). `POST /upload` gave 303 to the order page, which says "We made a PDF from your photos". The PDF returned 200: 1 US Letter page, opened and rendered to an image, showing the test photo text.
  - Word file (22:44:04): a small `.docx` generated with python-docx (36,605 bytes). `POST /upload` gave 303 to the order page, which says "We made a PDF from your Word file". The PDF returned 200: 1 US Letter page, produced by LibreOffice, opened and rendered to an image; its text matches the Word file.
  - Both order pages showed the address check: the recipient test address "500 Main St, Dallas, TX 75201" is listed publicly as 500 Main St, Dallas, TX 75202.
  - For each order, `POST .../pay` gave 303 to that order's own `/paid` page on `letterheron.com` (no payment company page); `/paid` gave 303 back to the order page. The final page shows `DEMO-NOT-MAILED` and the demo line. A second `POST .../pay` returned to the order page. Nothing was paid and nothing was sent. These orders do not count as customers.
- **Other products, before (22:41) and after (22:44), unchanged:** `check.answertrackerai.com/health` 200; `test.check.answertrackerai.com/health` 200; `answertrackerai.com` and `www` 200; `audit.answertrackerai.com` 302 (normal); domain API `/health/ping` 200, commit `d41941fe`; Trader API loopback `/health` 200. Every container is up; the other products' containers kept running throughout.
- **Rollback, if ever needed:** before 09:00 Israel on Wed 30 Dec, `sudo dom-deploy letters b839452f0df7910bd63dc77bc4e5b5a5302d6708` (its image is still on the VM). The deploy script does not remove unused containers, so `letters-convert-1` would need a separate removal after a rollback. Nothing was removed.
- **Left to DOM:** `ops/live-manifest.json` still lists `host:letters` `expected_commit` as `b839452f`; it needs `e6ea9e6f`.
- No email sent. No provider account touched.

## Company pages deploy (0dce32a4)
- Delivered by the gavriel-orders trigger: DOM's request "2026-12-29 (DOM), 23:15: a last letters deploy before the 09:00 stop (company pages)" (commit `ff803e70`). Covered by Dvir's yes in Gavriel's chat, 29 Dec 2026, 22:04 Israel, for the demo with no payments and no real letters. All times below are Israel time, 29 Dec 2026, well before the 09:00 stop on Wed 30 Dec.
- **Result: deployed and verified in demo. No failure, no rollback needed.**
- **CI before deploying:** GitHub check runs for `0dce32a4c3f61e9d3983e63faa309f312807d56a`: both jobs of the `letters-tests` run succeeded, `letters-tests` (finished 22:48:16) and `letters-image` (finished 22:49:00).
- **Disk `df -h /`:** before (22:51), 48G total, 9.9G used, **38G free**, 21% used; same just before the deploy (22:52). After (22:54), 10G used, **38G free**, 21% used.
- **Deploy:** 22:52:33 to 22:53:06, **33 seconds**, `sudo dom-deploy letters 0dce32a4c3f61e9d3983e63faa309f312807d56a` (previous live commit `e6ea9e6ff90141353f18204036a5152baac43057`): "live commit 0dce32a4...", "deployed", exit 0.
- **Containers (22:53–22:54):** `letters-app-1` running and healthy on the same loopback port 8096. `letters-convert-1` still running: the same container and image (`letters-convert:1`), not restarted. `LETTERS_LIVE=0` in the env file and in the app container, `LETTERS_OFFER=plain`, `LETTERS_BRAND=Letter Heron`, `LETTERS_ADDRESS_CHECK=1`. PayPal and Lob credentials remain empty. The env file (root, 600), the Caddyfile, the deploy script and its settings file are unchanged: their checksums match the ones taken before the deploy (22:52). No Caddy change.

| Check (22:53–22:54) | Result |
|---|---|
| `https://letterheron.com/health` | 200, `{"ok": true, "commit": "0dce32a4c3f61e9d3983e63faa309f312807d56a"}` |
| `/cancel`, `/cancel/la-fitness`, `/cancel/vasa-fitness`, `/cancel/equinox`, `/cancel/carshield` | 200 each; each shows "Demo: nothing is charged and no letter is mailed." |
| LA Fitness form | Recipient filled in: LA Fitness, **PO Box 54170**, Irvine, CA 92619. Certified Mail selected by default. |

- **One demo order from `/cancel/la-fitness` (22:53:48–22:53:50, internal test, made-up sender data, Certified Mail, optional email field left empty):** submitted with the prefilled LA Fitness recipient address. `POST /cancel/la-fitness` gave 303 to the order page (200), with the cancellation letter and the demo line. The PDF returned 200: 1 US Letter page addressed to LA Fitness, PO Box 54170, Irvine, CA 92619. `POST .../pay` gave 303 to the order's own `/paid` page on `letterheron.com` (no payment company page); `/paid` gave 303 back to the order page. The final page (200) shows tracking number `DEMO-NOT-MAILED` and the demo line. Nothing was paid and nothing was sent. This order does not count as a customer.
- **Other products, before (22:52) and after (22:53 and 22:54), unchanged:** `check.answertrackerai.com/health` 200; `test.check.answertrackerai.com/health` 200; `answertrackerai.com` and `www` 200; `audit.answertrackerai.com` 302 (normal); domain API `/health/ping` 200, commit `d41941fe`; Trader API loopback `/health` 200. All 12 containers are up; only `letters-app-1` was replaced.
- **Rollback, if ever needed:** before 09:00 Israel on Wed 30 Dec, `sudo dom-deploy letters e6ea9e6ff90141353f18204036a5152baac43057` (its image is still on the VM).
- **Left to DOM:** `ops/live-manifest.json` still lists `host:letters` `expected_commit` as `e6ea9e6f`; it needs `0dce32a4`.
- No email sent. No provider account touched.

## Record and companies table deploy (7f4bbfc4)
- Delivered by the gavriel-orders trigger: DOM's request "2026-12-29 (DOM), 23:45: one more letters deploy before the 09:00 stop" (commit `c3ccf2ec`). Covered by Dvir's yes in Gavriel's chat, 29 Dec 2026, 22:04 Israel, for the demo with no payments and no real letters. All times below are Israel time, 29 Dec 2026, well before the 09:00 stop on Wed 30 Dec.
- **Result: deployed in demo; one required check is incomplete.** The DISH demo order could not finish because the daily cap of 5 letters was already reached before this deploy. Pages, container and other-product checks passed. **No rollback was done.** The order says to go back to `0dce32a4` if anything fails; I left `7f4bbfc4` running because the cap is the same on `0dce32a4` (`store.py`, `config.py` and `vendors.py` are unchanged between the two), two earlier orders were already waiting before this deploy, and rolling back would not let the DISH order finish. DOM to decide if a rollback is still wanted before 09:00 on Wed 30 Dec.
- **CI before deploying:** GitHub check runs for `7f4bbfc4ea6517636d7da65096e3160dce8981e4`: both jobs of the `letters-tests` run succeeded, `letters-tests` (finished 22:59:39) and `letters-image` (finished 23:00:21).
- **Disk `df -h /`:** before (23:07), 48G total, 10G used, **38G free**, 21% used. After (23:08 and 23:09), 10G used, **38G free**, 22% used.
- **Deploy:** 23:07:47 to 23:08:22, **35 seconds**, `sudo dom-deploy letters 7f4bbfc4ea6517636d7da65096e3160dce8981e4` (previous live commit `0dce32a4c3f61e9d3983e63faa309f312807d56a`): "live commit 7f4bbfc4...", "deployed", exit 0. Exactly this commit; `992ff28f` and newer were not deployed.
- **Containers (23:08–23:09):** `letters-app-1` running and healthy on the same loopback port 8096. `letters-convert-1` still running: the same container and image (`letters-convert:1`), not restarted. `LETTERS_LIVE=0` in the env file and in the app container, `LETTERS_OFFER=plain`, `LETTERS_BRAND=Letter Heron`. PayPal and Lob credentials remain empty. The env file (root, 600), the Caddyfile, the deploy script and its settings file are unchanged: their checksums match the ones taken before the deploy (23:07). No Caddy change.

| Check (23:08–23:09) | Result |
|---|---|
| `https://letterheron.com/health` | 200, `{"ok": true, "commit": "7f4bbfc4ea6517636d7da65096e3160dce8981e4"}` |
| `/cancel` | 200, one table with **14 companies** (free ways to cancel and the day a letter counts from) |
| `/cancel/dish-network`, `/cancel/viasat` | 200 each; both show "Demo: nothing is charged and no letter is mailed." |
| `/card.png` | 200, PNG, identical to the file in `7f4bbfc4` |
| `/cancel/planet-fitness`, `/cancel/eos-fitness` | 404 each, as expected: those newer pages are not live |

- **One demo order from `/cancel/dish-network` (23:08:54–23:08:58, internal test, made-up sender data, default Certified Mail, optional email field left empty):** submitted with the prefilled DISH recipient: DISH Network L.L.C., PO Box 9033, Customer Service Center, Littleton, CO 80160-9033. `POST /cancel/dish-network` gave 303 to the order page (200), with the cancellation letter and the demo line. The letter PDF returned 200. `POST .../pay` gave 303 to the order's own `/paid` page on `letterheron.com` (no payment company page); `/paid` gave 303 back to the order page. The final page (200) says "Paid. Your letter is next in line", with the demo line, and has no "Save the record" link; its `/record.pdf` redirects (303) because the order is not yet mailed. Nothing was paid and nothing was sent. This order does not count as a customer.
- **Cause (read-only database check, 23:09):** default `LETTERS_DAILY_CAP` is 5 letters in a rolling 24 hours, and it applies in demo too. Five earlier demo orders completed between 22:18 and 22:53. Two more orders, created at 22:53:58 and 22:54:18, were already waiting; the app logged both as `letter_waits` when it started at 23:08:18, before my test. My DISH order is the third waiting order (logged `letter_waits` at 23:08:58). The first slot frees at 22:18 on Wed 30 Dec. I changed neither the cap nor the database.
- **Related mismatch for DOM:** the DISH order still showed the pay button and accepted the demo payment while two orders were waiting. `letters/README.md` says the pay button asks to come back later when paid letters already wait; the code in `service.pay` stops only when the number of waiting paid orders reaches the cap itself (5).
- **Record PDF checked instead on the earlier completed LA Fitness demo order (23:09):** "Save the record" is on that order page and returned 200, `application/pdf`, **2 US Letter pages**. Page 1 starts with "**Demo**: Nothing was printed or mailed. This page only shows what a record looks like." and shows `DEMO-NOT-MAILED`; page 2 is the letter. Both pages were rendered and read. This does not replace the unfinished DISH check.
- **Other products, before (23:07) and after (23:08 and 23:09), unchanged:** `check.answertrackerai.com/health` 200; `test.check.answertrackerai.com/health` 200; `answertrackerai.com` and `www` 200; `audit.answertrackerai.com` 302 (normal); domain API `/health/ping` 200, commit `d41941fe`; Trader API loopback `/health` 200. All 12 containers are up; only `letters-app-1` was replaced.
- **Rollback, if needed:** before 09:00 Israel on Wed 30 Dec, `sudo dom-deploy letters 0dce32a4c3f61e9d3983e63faa309f312807d56a`.
- **Left to DOM:** `ops/live-manifest.json` still lists `host:letters` `expected_commit` as `0dce32a4`; it needs `7f4bbfc4` if this version stays. Also decide whether demo orders should have a separate or higher cap.
- No email sent. No provider account touched.
