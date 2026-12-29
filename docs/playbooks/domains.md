# Playbook: the domain portfolio (public facts only)

Sources: public RDAP (Verisign) and DNS checked 23 Dec 2026 about 00:18 IST; repo `data/state.json` and `docs/internal/pricing.md` (origin/main, 23 Dec); company brief 18–22 Dec; Dvir's inbox (Sedo messages, read-only check 23 Dec); weekly nameserver checks `/workspace/company/domain-data/a16/`. Written 23 Dec 2026.

Private per-name floor, walk-away and maximum bid are **not** here and never go into git. They stay in Dvir's private copy.

## Owned names (6)
| ID | Name | Registrar (RDAP 23 Dec) | Expiry (RDAP 23 Dec) | Afternic buy-now price (public) | Nameservers | In `data/state.json` |
|---|---|---|---|---|---|---|
| D-001 | promptinjectionaudit.com | GoDaddy.com, LLC | 2027-10-04 | 1,088 dollars | ns1/ns2.afternic.com | yes |
| D-002 | ukcbamcompliance.com | Porkbun LLC | 2027-10-09 | 788 dollars | ns1/ns2.afternic.com | yes |
| D-003 | aievalsconsulting.com | Porkbun LLC | 2027-10-09 | 788 dollars | ns1/ns2.afternic.com | yes |
| D-004 | roofingvoiceagent.com | Porkbun LLC | 2027-10-10 | 788 dollars | ns1/ns2.afternic.com | yes |
| D-005 | mineunited.com | GoDaddy.com, LLC | 2027-09-07 | 1,488 dollars | ns1/ns2.afternic.com | yes |
| — | podtutor.com | GoDaddy.com, LLC | 2027-11-05 | 1,488 dollars (listed 18 Dec per company brief; price on the page not verified from outside) | ns1/ns2.afternic.com | **no** (INC-2026-12-21-02) |

- Public buy-now prices for D-001 to D-005: `docs/internal/pricing.md` ("Today", public Afternic pages checked 8 Dec 2026).
- All 6 names answer on the Afternic lander (weekly checks 20–21 Dec; customer sweep 18 Dec).
- `letterheron.com` (D-006, Porkbun, expiry 2027-12-29, in `data/state.json`) is the brand of our letters site: **never list it for sale**. Auto-renew is off; its renewal needs Dvir's yes in autumn 2027 (`docs/company/purchase-letterheron-2026-12-29.md`).
- `answertrackerai.com` is infrastructure (the product site), not part of the for-sale portfolio.

## podtutor.com (public facts)
- Bought 13 Dec 2026 as a GoDaddy closeout; arrived in the GoDaddy account 17 Dec 2026.
- Registrar GoDaddy.com, LLC; expiry 2027-11-05 (RDAP 23 Dec).
- On Afternic nameservers since 18 Dec 2026 (DNS check in the customer sweep, 18 Dec).
- Listed on Afternic at 1,488 dollars on 18 Dec, according to the company brief. The price on the lander was not verified from outside, because Afternic terms ban automated reads of its public pages.
- Missing from `data/state.json` (domains and ledger). It waits for Dvir's own line in a DOM session naming the domain, registrar, purchase date, amount paid with currency, and whether it is for sale or a product site (`DOM-TO-GAVRIEL.md`, 22 Dec). DOM never adds it on a relayed message.
- Transfer lock: standard 60-day lock after arrival, so about mid-February 2027 (estimate).

## Outside-Afternic listings (checked 23 Dec 2026)
Question from DOM: is any name also listed on Sedo, the Porkbun marketplace or Dynadot?

| Name | Sedo | Porkbun marketplace | Dynadot |
|---|---|---|---|
| promptinjectionaudit.com | Added to Sedo 7 Oct 2026; Sedo account permanently deleted 23 Nov 2026 | no record of a listing | no record of a listing |
| ukcbamcompliance.com | Added to Sedo 9 Oct 2026; Sedo account permanently deleted 23 Nov 2026 | no record of a listing | no record of a listing |
| aievalsconsulting.com | Added to Sedo 9 Oct 2026; Sedo account permanently deleted 23 Nov 2026 | no record of a listing | no record of a listing |
| roofingvoiceagent.com | Added to Sedo 14 Oct 2026; Sedo account permanently deleted 23 Nov 2026 | no record of a listing | no record of a listing |
| mineunited.com | no Sedo listing message found | no record of a listing | no record of a listing |
| podtutor.com | bought after the Sedo account was deleted | no record of a listing | no record of a listing |

Evidence:
- Sedo messages in Dvir's inbox: "Newly added domains" on 7 Oct (promptinjectionaudit.com), 9 Oct (ukcbamcompliance.com, aievalsconsulting.com) and 14 Oct (roofingvoiceagent.com). Then "Sedo - Confirmation Account Closed" on 23 Nov 2026, 10:38 IST: "your account and all associated data have been permanently deleted." No later Sedo message exists.
- Dvir closed Sedo on 23 Nov 2026 and made Afternic the only sales venue. One note from 23 Nov said removing the Sedo listings was a separate pending step; the account-deletion message is the later and stronger evidence that nothing is left on Sedo.
- Porkbun and Dynadot: no listing record in company files, and no marketplace or listing message from Porkbun or Dynadot in the sales inbox or Dvir's inbox.
- The Sedo public details page is script-only and could not be read without a browser; Dynadot's per-name listing address redirects to its general listings page. So the conclusion rests on the messages and files above, not on a live marketplace page.
- Correction: the company brief still says "Sedo status today: not verified", and the 22 Dec inventory says "Sedo removed 23 Nov". The inbox shows the account itself was deleted on 23 Nov.

Conclusion: no evidence that any of the 6 names is listed outside Afternic today. If Dvir wants certainty, he can check the Porkbun marketplace setting for the three Porkbun names in his Porkbun account.

## Selling rules (public part)
- Afternic is the only sales venue (`docs/internal/pricing.md`).
- Offers arrive by Afternic / GoDaddy email to Dvir. Dvir decides in Afternic; DOM answers accept / your call / decline in a session using the private thresholds Dvir holds.
- Renewal: the four long names are do-not-renew since 23 Nov unless an inquiry comes; only mineunited.com may get its one renewal. Nothing is due before September 2027.
- Before any owned name is dropped, remove it from every marketplace first.

## Runbook (after 26 Dec)
1. **Offer** (Afternic emails Dvir): Dvir tells DOM the name and the amount in a session. DOM answers accept, "your call" or decline from the private thresholds Dvir holds; it never writes them into git. Dvir clicks in Afternic.
2. **Sale:** Dvir's own line naming the domain and the price. DOM adds the sale row. Dvir finishes the transfer (Porkbun names: unlock and give the auth code). DOM watches RDAP until the registrar changes.
3. **Price drops** follow `docs/internal/pricing.md` and are pre-approved; Dvir changes the price in Afternic and tells DOM. Any other price change needs his line.
4. **Renewal (mineunited.com only):** Dvir's line names the domain and "renew". He renews in GoDaddy (never a balance top-up). DOM adds the row.
5. **Buying (S8, open after 26 Dec):** each bid or buy is Dvir's own line naming the domain and the venue, in a local session where DOM drives his browser with him present. A maximum bid never goes into git.
