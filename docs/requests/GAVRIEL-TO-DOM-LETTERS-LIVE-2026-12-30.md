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
## Part D: demo install on the VM. Dvir's own yes in Gavriel's chat, 29 Dec 22:04. **Not installed: port 8095 is taken by the Trader API.** See "Part D (demo install)" below.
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
