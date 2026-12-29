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

## Part B: DNS and mail. Waits until DOM writes here that the domain is ours.
## Part C: Lob developer account. Waits for Dvir's own yes in Gavriel's chat (asked 29 Dec 18:35) and for Dvir to be present.
## Part D: demo install on the VM. Waits for Dvir's own yes in Gavriel's chat (asked 29 Dec 18:35). Caddy waits for the domain.
## Part E: printer proofs. After D.

## Work order 23: 10 USD Porkbun account credit. **Done, one payment.**
- Dvir's own yes in Gavriel's chat on 29 Dec 2026, 19:23 Israel; he also approved the exact 10.00 USD total on a pay card at 19:59 Israel.
- Balance before: 10.95 USD (checked first, not above 10.95). Cart: one Account Credit item, 10.00 USD, no fees, no auto top-up.
- Paid by card (New Card, through Stripe Checkout), "apply account credit first" left unchecked. The bank's 3-D Secure step was done by Dvir himself on the screen.
- Result: Porkbun thank-you page, Order ID **13280946**, 10.00 USD. Credit history shows +10.00 for that order at 2026-12-29 18:02:19 UTC (20:02 Israel).
- **Balance now: 20.95 USD.** One successful payment only; no other order, domain or earlier failed order touched.
- The name can now be bought by DOM from the account credit. Part B (DNS and mail) starts when DOM writes here that the domain is ours.
