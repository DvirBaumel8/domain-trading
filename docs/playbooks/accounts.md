# Accounts and access (names only)

> 26 Dec 2026: Gavriel stays about one more month, as DOM's operator. Read "after 26 Dec" below as "after Gavriel ends"; approvals still come only from Dvir himself. Roles: `docs/company/operating-model.md`.

Written 23 Dec 2026 by Gavriel for the handover; imported by DOM the same day. This repo is public: never add an address, a value, a recovery code or a 2FA seed here. DOM holds none of these accounts; its own access is in `DOM-TO-GAVRIEL.md` (22 Dec, §4). **Names only:** no addresses, no values, no recovery codes. "Login owner" is who holds the login today. "2FA device" is not recorded in company files for most accounts, so Dvir confirms each one. "Alert inbox" says which inbox is expected to receive alerts, by name only; Dvir confirms.

| Platform | Login owner | 2FA device | Bot API access still active (yes/no) | Alert inbox status |
|---|---|---|---|---|
| GitHub (repo DvirBaumel8/domain-trading, public) | Dvir | not recorded; Dvir confirms | yes: Grok Bot read/push entry on the box; Actions entries used by DOM | GitHub notifications to Dvir's GitHub inbox; confirm |
| Oracle Cloud console | Dvir | not recorded; Dvir confirms | yes: VM SSH entry exists only on the Grok Bot machine | billing alerts; confirm |
| Oracle VM apps-1 (SSH) | Dvir: on his Mac since 24 Dec 2026, tested by DOM (full admin) | not applicable (SSH) | yes, the same key: replace it after 26 Dec | not applicable |
| GoDaddy (3 names, auctions) | Dvir | not recorded; Dvir confirms | browser session on the Grok Bot machine; API entries listed in repo example file, use not confirmed | GoDaddy mail to Dvir's inbox; confirm |
| Afternic (all 6 listings) | Dvir | not recorded; Dvir confirms | no: Afternic API entry was never set | offer mail to the sales Gmail; confirm |
| Porkbun (3 names, product-site DNS) | Dvir | email code seen in Dvir's inbox (24 Nov); Dvir confirms | yes: API entries on the box | Porkbun mail to Dvir's inbox; confirm |
| Sedo | none: account deleted 23 Nov 2026 | not applicable | no | none |
| Dynadot (closed line) | Dvir | Dynadot asked to enable 2FA (15 Dec); state not confirmed | yes: API entries on the box | Dynadot mail to Dvir's inbox; Dvir decides keep or close |
| Polar (AVC payments) | Dvir | not recorded; Dvir confirms | yes: connector; server entries on the VM | support contact moved to the sales Gmail (14 Dec); confirm |
| Apify (looped_kite) | Dvir | not recorded; Dvir confirms | yes: Actions entry; personal entry used for Store sync, to revoke | Apify mail; confirm |
| RapidAPI (provider) | Dvir (Google sign-in) | follows the Google account; Dvir confirms | browser only | RapidAPI mail; confirm |
| GoHighLevel developer portal | Dvir | not recorded; Dvir confirms | browser; server entries on the VM | HighLevel mail; confirm |
| Chrome Web Store developer | Dvir | follows the Google account; Dvir confirms | browser only | Google support case open (21 Dec); confirm |
| Google Search Console | Dvir | follows the Google account; Dvir confirms | yes: connector | confirm |
| Gmail, sales inbox | Dvir | not recorded; Dvir confirms | yes: connectors (support routine) | this is the alert inbox for offers and support |
| Gmail, Dvir's own inbox | Dvir | Dvir's own device | yes: read-only connector | Dvir's own |
| Grok Bot inbox | Grok Bot | not applicable | yes | ends 26 Dec: check no account uses it for login or recovery |
| X (company account) | Dvir | not recorded; Dvir confirms | yes: login entry on the box | confirm |
| Render (unused; last service suspended 24 Dec 2026) | Dvir | not recorded | yes: API entries on the box, to revoke | Dvir decided to leave Render (24 Dec) |
| Cloudflare (old proxy, deleted) | Dvir | not recorded | yes: API entry on the box; revoke was pending | Dvir decides revoke or close |
| Brevo (email sending) | Dvir | not recorded | yes: entry on the box | Dvir decides |
| Price-watch mail sender | Dvir | not applicable | yes: mail sender entry on the box | Dvir decides |
| AI providers (OpenAI, Gemini, Anthropic, Perplexity) | Dvir | not recorded | server entries on the VM | billing alerts; confirm |
| Google Web Risk | Dvir | not recorded | yes: Actions entry | not applicable |
| PayPal (payouts) | Dvir | Dvir's own device | no | PayPal mail to Dvir |

## Owned domains: registrar and expiry (public RDAP, 23 Dec 2026 about 00:18 IST)
Not read inside the registrar accounts (no browser check); RDAP is the public registry record.

| Name | Registrar | Expiry | Outside Afternic |
|---|---|---|---|
| promptinjectionaudit.com | GoDaddy.com, LLC | 2027-10-04 | none found |
| ukcbamcompliance.com | Porkbun LLC | 2027-10-09 | none found |
| aievalsconsulting.com | Porkbun LLC | 2027-10-09 | none found |
| roofingvoiceagent.com | Porkbun LLC | 2027-10-10 | none found |
| mineunited.com | GoDaddy.com, LLC | 2027-09-07 | none found |
| podtutor.com | GoDaddy.com, LLC | 2027-11-05 | none found |

## Outside-Afternic listings
No evidence that any of the 6 owned names is listed on Sedo, the Porkbun marketplace or Dynadot today. Details and evidence: `domains.md`.

## Before 26 Dec (cutover)
1. Dvir holds the VM SSH entry, or adds his own public SSH entry to the VM.
2. Dvir confirms login and 2FA on his own device for every row above.
3. No login or recovery contact points to the Grok Bot inbox.
4. Bot sessions signed out; bot API entries revoked where nothing of ours uses them.
