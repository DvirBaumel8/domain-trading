# Playbook: Polar dashboard and the weekly revenue scoreboard

Written 24 Dec 2026 by Gavriel for handover bundle 3. This repo is public: no customer name, address, order reference or login value goes here. Browser rule as in `CLAUDE.md`: only in a local session Dvir runs and is present in.

## State at handover
- Polar is the payment provider for the AI Visibility Check, 149 dollars, plus the agency packs (Dvir, 25 Nov 2026).
- 20 Dec (weekly QA): 5 active products; all 4 active Agency Report Pack products had an empty description (shown as empty at checkout); organization country not set; 0 orders and 0 customers ever; 175 checkout sessions in total, newest 13 Dec, expired.
- Whether the empty agency descriptions or the country were fixed after 20 Dec is not recorded. Check live.

## Dvir's approval rule
Any change in Polar is a publish or money action: product text, price, archive or restore, checkout links, organization settings, refunds, payouts. Each needs **Dvir's own yes in the session, naming the product and the change**. Reading is always allowed.

## 1. Check real outside orders (read-only)
1. Open the Polar dashboard and sign in as Dvir if asked. If a sign-in, code or two-step step appears, stop and let Dvir do it.
2. Open **Sales**, then **Orders**. Write down the total order count and, for each order: date, product, amount, status (paid, refunded), and whether the buyer is an outside person.
3. **Separate real outside buyers from our own tests.** An order counts only if the buyer is a real outside person. Our own test purchases, Dvir's own purchases and bot runs never count. If unsure, write "unverified" and ask Dvir; never guess.
4. Open **Customers**. Write down the count and compare with the orders.
5. Open **Checkouts** (or the checkout sessions list). Write down the total and the newest session date. A checkout session is not a sale; report it separately.
6. Cross-check with the site's own funnel numbers only if DOM has them, and keep internal and outside traffic apart.

## 2. Payouts (read-only)
1. Open **Finance** (or **Payouts**). Write down the balance, the next payout date and the last payout, if shown.
2. Note any warning about payout account setup. Setting up or changing a payout account is Dvir's own step.

## 3. Products and descriptions (read-only check, then a proposed fix)
1. Open **Products**. For each active product write down: name, price, status (active or archived), and whether the description is filled in.
2. Compare with the site: every Buy button on `https://check.answertrackerai.com` and `/agency.html` must lead to a product that is active and has the same price as the page shows. Read the button targets only; do not start a payment.
3. **Empty agency descriptions:** if any Agency Report Pack still has an empty description, draft one plain line per pack (what the buyer gets, how many reports, delivery time as the site states it) and bring the drafts to Dvir for a yes. Do not save anything before his yes.
4. **Country not set:** report it; setting it is Dvir's choice.
5. After any approved change, re-open the product and the checkout page and confirm the new text shows.

## 4. Checkout link smoke check (no payment)
1. From the live site, click the Buy button for the 149-dollar check.
2. Confirm the checkout page opens on Polar, shows the right product name and 149 dollars, and shows a filled description.
3. Stop there. Never enter card details, never complete a payment, never use a discount code.
4. Repeat for each agency pack button on `/agency.html` if they are on sale.
5. Report: product, price shown, description shown, date and time (Israel time).

## 5. Weekly revenue scoreboard (once a week)
One table, one row per line: AI Visibility Check, accuracy audit (if live), Apify Store, RapidAPI, GoHighLevel apps, Chrome extension, domains.

| Column | Rule |
|---|---|
| Visits or installs | Real outside visitors only; keep internal and test traffic apart; write "unverified" if the split is unknown |
| Paid | Real outside orders only, from the platform dashboard |
| Revenue, refunds, cost, net (USD) | From the platform dashboard or the ledger |
| Source and date | Every number has where it was read and when (Israel time) |

Rules:
- **Evidence first.** A number with no source is written "no data source", never 0.
- **Count only real outside people.** Never count our own tests, Dvir's runs or bots. Apify total-user counts include our own runs.
- Compare with last week and name one change to improve the weakest line.
- Write the note to `docs/` only with public-safe facts; customer names and order references stay out.
- The scoreboard never triggers a price, publish or spend action by itself; proposals go to Dvir as yes/no questions.

## Never
- Never refund, archive, reprice, edit text or change settings without Dvir's own yes.
- Never complete a checkout or enter payment details.
- Never copy buyer names, emails or order references into the repo.
