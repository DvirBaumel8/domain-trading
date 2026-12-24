# Playbook: customer support, business email and outreach

Written 24 Dec 2026 by Gavriel for handover bundle 3. This repo is public: no email address, customer name or prospect name goes here. The full private support policy, the outreach list and the suppression list stay in Dvir's private handover folder, off git.

## 1. Where the mail is
- **The business inbox** is the sales Gmail that the product pages name as the support contact (support contact for Polar moved there on 14 Dec 2026). It receives customer support mail, marketplace offers for the domains, and platform notices.
- **Dvir's own inbox** receives registrar mail and some platform mail. Read it only when Dvir asks.
- Which inbox receives which alert is listed by name only in `accounts.md`.
- The old bot inbox ends on 26 Dec 2026. Before then, no account login, recovery or alert may still point to it.

## 2. How to check the business inbox (read-only)
1. In a local session with Dvir present, open the business inbox in the browser, or use a mail connector if Dvir has connected one.
2. Look at mail since the last check. Sort each message into one group:
   - **Customer support** (a question or problem about one of our products, an order, delivery, invoice or refund, or a privacy request).
   - **Domain offer or marketplace message** (an offer or inquiry on one of the owned names).
   - **Platform notice** (see section 4).
   - **Outreach reply** (a reply from a business we contacted).
   - **Spam, phishing, sales pitch to us**: ignore, one line in the log.
3. Report each message by group, sender type (not the address), subject, date and time in Israel time, and what it asks.
4. Open no links and no attachments from unknown senders. Never reply, forward, archive, delete or mark as read on purpose; if opening marks it read, say so.

## 3. Support policy (summary of the written policy, 8 Dec 2026)
- **Reply times we promise publicly:** HighLevel app, first response within 24 hours; AI Visibility Check, within 2 business days. Internal aim: a first reply within 12 hours. Warn Dvir if a HighLevel message has waited 18 hours, or an AI Visibility Check message 1 business day.
- **Language:** reply in the customer's language. Short, plain, polite. Answer the question first.
- **Sign as the product** ("AI Visibility Check support" or the app's support name), never as Dvir.
- **Refunds:** follow the live refund page. A full refund is promised when a paid report is not delivered within 5 business days after payment and completed intake, or when the paid assistants could not be run. No refund only because an assistant still does not name the business, or because the customer disagrees with a finding.
- **Always to Dvir:** refunds outside the policy, legal notices, chargebacks and disputes, press, partnerships, anything from someone Dvir knows personally.
- **Never:** promise a ranking or a result, promise a date we cannot keep, send marketing or follow-ups, blame the customer.

## 4. Platform notices to watch
Report each one to Dvir with sender name, subject, date and what it asks:
- **Google Chrome Web Store:** trader verification (blocked on 21 Dec 2026, reset expected within a few days), review results, policy warnings.
- **GoHighLevel:** App 1 review result or reviewer comments, payout onboarding.
- **Polar:** orders, refunds, payouts, account or compliance questions.
- **Apify and RapidAPI:** payouts, listing review, policy notices.
- **Registrars (GoDaddy, Porkbun) and Afternic:** renewals, transfers, offers, listing changes, account notices.
- **Server and cloud (Oracle):** billing or maintenance notices.
- **Security:** any sign-in alert or login-change notice. Report at once; do not act.

## 5. Drafting replies
1. Draft the reply in the customer's language, following section 3.
2. Show Dvir: the incoming message (short), the draft, and one yes/no question: send as drafted.
3. **Send only after Dvir's own yes in the session for that exact reply.** The standing permission of 8 Dec was given to Gavriel only and ends with the handover; after 26 Dec nothing goes out without Dvir's own yes.
4. After sending, report the time sent (Israel time). Log one line per conversation, without addresses, in Dvir's private folder.

## 6. Cold outreach
- **Nothing is sent without Dvir's own yes** for that batch, naming the batch and the number of messages.
- **Before any batch, check:**
  - **Stop rules:** stop a message variant at 100 sends with 0 replies, or on any complaint. Pause all outreach on 2 spam complaints, a day bounce rate above 5 percent, or any angry reply.
  - **Never-pitch and suppression:** skip every address on the private suppression list, every prior contact in the private outreach list, and every same-name firm on a domain we sell (never pitch them).
  - **Country rules:** United States leads may be reviewed; Canada (not Quebec) and Australia only with the stricter footer and Dvir's country OK; United Kingdom and EU held. Ask Dvir before any new country.
  - **Public source:** every lead comes from a public business page; no bought lists.
  - **Honesty:** no fake claims, no fake reviews, no misleading subject lines; include a way to opt out.
- Replies to outreach are shown to Dvir with a draft; same send rule as section 5.
- The outreach list, suppression list and batch drafts are private and never go into this repo.

## Never
- Never send, reply, forward or delete mail without Dvir's own yes for that exact message.
- Never write an email address, customer name or prospect name into this repo or a report that goes into it.
- Never click links or open attachments from unknown senders.
