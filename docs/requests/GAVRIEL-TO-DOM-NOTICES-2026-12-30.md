Listener (`ci` / `ci-passed` on `main`, not `gavriel-orders`) delivered DOM commit `2e1e4dd1` (2026-12-28 21:54 IST). **Complete and checked** (Growth Researcher + Risk & Review Checker: 31/31 URLs confirmed).

# DOM Work Order 16 — Written notices Postbye & CancelStamp do not cover

Prepared by Researcher, Monday 28 Dec 2026, 21:56–22:02 IST. Read-only, signed out, $0. Plain `curl -sSL` only, one page at a time per host with a 2 s pause. No HTTP 429 was seen. No Reddit, no Facebook, no sign-up, no purchase.

Tags: **[read by you]** = opened with `curl -sSL` and read directly. **[only seen in a search result]** = seen only in a WebSearch snippet.

Coverage rule used: a category counts as covered if either sitemap lists a page about that notice, including a guide page or a letter-template page. A company page such as `/cancel/<company>` counts only for that company. Every coverage result below comes from `rg -i` over the two saved URL lists in `/workspace/wo16-scratch/`.

## 1. Top-line verdict

- **True "none" gaps on BOTH sitemaps (5):**
  1. **HOA records request / HOA notices** (FL Stat. § 720.303(5)). Mail accepted. Certified mail is not required, but it creates a legal presumption.
  2. **Credit security freeze** (FCRA, 15 U.S.C. § 1681c-1(i)). Mail accepted.
  3. **Landlord repair / noncompliance notice by the tenant** (FL Stat. § 83.56(1)). Mail accepted.
  4. **Mortgage servicer qualified written request / notice of error** (RESPA, 12 U.S.C. § 2605(e); 12 CFR 1024.35). Mail accepted. A servicer may name an address for notices of error.
  5. **Medical records access request** (HIPAA, 45 CFR 164.524(b)(1)). Mail accepted. The provider may require the request in writing.
- **Starting categories that are NOT gaps, because Postbye has a page:**
  - Lease end / notice to vacate
  - Pest control (Terminix, Orkin, Aptive pages)
  - Lawn care (TruGreen on both sites)
  - Solar (Sunrun page and a solar guide)
  - Magazines and clubs (template pages)
  - Debt validation
  - Credit report dispute
  - Cease-and-desist
  - Credit card billing dispute
  - SCRA (both sites)
  - Security deposit demand
- **Timeshare rescission is NOT a gap.** Both sites have a rescission page. Neither sitemap has a state-specific rescission page, for example Florida or Nevada.
- **Mail required:** none of the statutes checked makes mail the only allowed method. The closest is **FL Stat. § 83.49(5)**: a tenant leaving early must give written notice "by certified mail or personal delivery".
- **Mail accepted ("in writing", with mail as one allowed method):** every other item checked.
- **Sellers that print and mail letters on the true gaps:**
  - **HOA:** Send Certified Mail has an HOA page, from $8.43 per one-page Certified letter. DocuPost has an HOA mailing blog page.
  - **Landlord repair:** PieterPost (from $17.50 Certified) and PostalForm (from $3.40 First-Class, $11.40 Certified).
  - **Credit freeze, RESPA, HIPAA:** no dedicated seller page was found in the PostalForm, PieterPost, Send Certified Mail or DocuPost sitemaps. Those sites are general print-and-mail services, so a buyer could still upload any letter.
- **Closed pages:**
  - Nevada legislature and nevada.public.law: HTTP 403 Cloudflare block.
  - California leginfo: HTTP 403.
  - Terminix: HTTP 403 challenge.
  - TruGreen: HTTP 403.
  - eCFR: redirected to a "Request Access" page.
  - Texas statutes: HTTP 200, but the page is a JavaScript shell with no statute text.

## 2. Sitemap baseline

| Site | Index | Child sitemaps (loc counts) | Unique URLs saved | Pulled (IST) |
|---|---|---|---|---|
| Postbye | https://postbye.com/sitemap.xml (HTTP 200) | top.xml 300; pages.xml 1,249; companies-1.xml 5,501; companies-2.xml 5,775; companies-3.xml 5,436 | **17,961** → `/workspace/wo16-scratch/postbye-urls.txt` | index 21:56:09; children 21:56:18–21:56:29 |
| CancelStamp | https://cancelstamp.com/sitemap.xml (HTTP 200) | pages.xml 63; companies.xml 147; addresses.xml 133; guides.xml 79 | **422** → `/workspace/wo16-scratch/cancelstamp-urls.txt` | index 21:56:12; children 21:56:31–21:56:39 |

[read by you] All 11 sitemap files returned HTTP 200 with `curl -sSL`.

## 3. Point 1 — Coverage & statute/contract matrix

| # | Category | Rule source | Mail status | Postbye sitemap | CancelStamp sitemap | Gap on both? |
|---|---|---|---|---|---|---|
| 1 | HOA records request | FL Stat. § 720.303(5)(a)–(b) | Mail accepted; certified mail with return receipt creates a presumption | "none" (`hoa`, `homeowner`: 0 hits) | "none" | **YES** |
| 2 | Lease end / notice to vacate | FL Stat. § 83.57 + § 83.56(4); § 83.49(5) | Mail accepted (§ 83.57). § 83.49(5): certified mail or personal delivery | https://postbye.com/guides/notice-to-vacate-letter ; https://postbye.com/guides/lease-non-renewal-letter ; https://postbye.com/guides/lease-termination-letter ; https://postbye.com/guides/notice-of-non-renewal | "none" | No (Postbye covers) |
| 3 | Timeshare rescission | FL Stat. § 721.10; NV NRS 119A.410 "closed" | Mail accepted (postmark rule) | https://postbye.com/guides/timeshare-rescission-period-by-state ; https://postbye.com/guides/how-to-cancel-a-timeshare ; https://postbye.com/cancel/westgate-resorts ; https://postbye.com/cancel/hilton-grand-vacations ; https://postbye.com/cancel/bluegreen-vacations ; https://postbye.com/cancel/holiday-inn-club-vacations | https://cancelstamp.com/cancellation-letter-template/timeshare-rescission ; https://cancelstamp.com/guides/timeshare-rescission-letter | No. No state-specific rescission URL on either site |
| 4a | Pest control | Orkin cancellation page (Terminix "closed") | Not stated as mail; Orkin says call | https://postbye.com/cancel/terminix ; https://postbye.com/cancel/orkin ; https://postbye.com/cancel/aptive-environmental | "none" | No (Postbye covers) |
| 4b | Lawn care | TruGreen terms "closed" | Not verified | https://postbye.com/cancel/trugreen ; https://postbye.com/cancel/lawnstarter ; https://postbye.com/cancel/lawn-love | https://cancelstamp.com/cancel/trugreen ; https://cancelstamp.com/cancel/trugreen/address | No |
| 4c | Solar lease | Sunrun website terms (not the lease); FTC 16 CFR 429.1 cooling-off | Cooling-off: mail or deliver | https://postbye.com/cancel/sunrun ; https://postbye.com/guides/how-to-cancel-a-solar-panel-contract | "none" | No (Postbye covers) |
| 5 | Magazine / club memberships | magazines.com customer care; Amaterra wine club terms | Mail accepted at most; no mail-only rule found | https://postbye.com/guides/how-to-cancel-a-magazine-subscription ; https://postbye.com/cancellation-letter-template/news-magazines ; https://postbye.com/cancellation-letter-template/wine-clubs ; https://postbye.com/cancellation-letter-template/memberships | https://cancelstamp.com/cancellation-letter-template/newspaper-magazine ; https://cancelstamp.com/cancellation-letter-template/membership | No |
| 6 | Debt validation | FDCPA 15 U.S.C. § 1692g(b) | Mail accepted ("in writing") | https://postbye.com/guides/debt-validation-letter | "none" | No (Postbye covers) |
| 7a | Credit report dispute | FCRA 15 U.S.C. § 1681i(a)(1)(A) | Mail accepted (no writing required by the text) | https://postbye.com/guides/credit-report-dispute-letter | "none" | No (Postbye covers) |
| 7b | Cease communication to collector | FDCPA 15 U.S.C. § 1692c(c) | Mail accepted ("in writing"; "If such notice ... is made by mail") | https://postbye.com/guides/cease-and-desist-letter | "none" | No (Postbye covers) |
| 7c | Credit card billing error | FCBA 15 U.S.C. § 1666(a) | Mail accepted ("written notice") | https://postbye.com/guides/how-to-dispute-a-charge ; https://postbye.com/guides/unauthorized-charge-on-credit-card | https://cancelstamp.com/guides/dispute-recurring-charge-credit-card | No |
| 7d | SCRA lease termination | 50 U.S.C. § 3955(c) | Mail accepted (hand, carrier, mail with return receipt, or electronic) | https://postbye.com/guides/scra-contract-termination ; https://postbye.com/cancellation-letter-template/for-military-deployment | https://cancelstamp.com/guides/servicemember-contract-termination-scra | No |
| 7e | Security deposit objection / demand | FL Stat. § 83.49(3)(a)–(b) | Mail accepted ("object in writing") | https://postbye.com/guides/security-deposit-demand-letter | "none" | No (Postbye covers) |
| A1 | Credit security freeze | FCRA 15 U.S.C. § 1681c-1(i)(2)(A) | Mail accepted | "none" (`freeze`: 0) | "none" | **YES** |
| A2 | Tenant repair / noncompliance notice | FL Stat. § 83.56(1) + (4) | Mail accepted | "none" (the 3 `repair` hits are PC-repair and credit-repair company pages) | "none" | **YES** |
| A3 | Mortgage servicer QWR / notice of error | RESPA 12 U.S.C. § 2605(e)(1); 12 CFR 1024.35 | Mail accepted | "none" (the only `respa` hit is https://postbye.com/cancel/squarespace) | "none" | **YES** |
| A4 | Medical records access request | HIPAA 45 CFR 164.524(b)(1) | Mail accepted; writing may be required by the provider | "none" (`hipaa`, `medical-record`: 0) | "none" | **YES** |

### Detailed entries

**1. HOA records request — GAP on both**
- [read by you] FL Stat. § 720.303(5)(a): "the official records must be maintained within this state for at least 7 years and be made available to a parcel owner for inspection or photocopying within 45 miles of the community or within the county in which the association is located within 10 business days after receipt by the board or its designee of a written request from the parcel owner."
- [read by you] § 720.303(5)(b): "The failure of an association to provide access to the records within 10 business days after receipt of a written request submitted by certified mail, return receipt requested, creates a rebuttable presumption that the association willfully failed to comply with this subsection."
- URL: http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0720/Sections/0720.303.html — page says "The 2026 Florida Statutes" — opened 2026-12-28 21:57:31 IST (HTTP 200), reopened 22:00:37 IST (HTTP 200).
- Mail status: **Mail accepted.** The request must be "written". Certified mail is optional, but it triggers the presumption.
- Postbye: "none". CancelStamp: "none". `rg -i 'hoa|homeowner|home-owner'` returned 0 hits in both lists. `association` hits on Postbye are clubs and charities, for example https://postbye.com/cancel/american-heart-association.

**2. Lease end notice to a landlord — covered by Postbye**
- [read by you] FL Stat. § 83.57: "A tenancy without a specific duration, as defined in s. 83.46 (2) or (3), may be terminated by either party giving written notice in the manner provided in s. 83.56 (4), as follows: ... (3) When the tenancy is from month to month, by giving not less than 30 days' notice prior to the end of any monthly period". URL: http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.57.html — "The 2026 Florida Statutes" — opened 21:57:34 IST (HTTP 200).
- [read by you] FL Stat. § 83.56(4): "The delivery of the written notices required by subsections (1)-(3) shall be by mailing, delivering a true copy thereof, e-mailing in accordance with s. 83.505 , or, if the tenant is absent from the premises, by leaving a copy thereof at the residence." URL: http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.56.html — opened 21:59:44 IST (HTTP 200).
- [read by you] FL Stat. § 83.49(5): "any tenant who vacates or abandons the premises before the expiration of the term specified in the rental agreement ... must give at least 7 days' written notice by certified mail or personal delivery to the landlord before vacating or abandoning the premises". URL: http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.49.html — opened 21:58:02 IST (HTTP 200).
- Mail status: **Mail accepted** under § 83.57. Under § 83.49(5) the notice must go by **certified mail or personal delivery**.
- CA Civ. Code § 1946: "closed" (HTTP 403), so not quoted.
- Postbye: https://postbye.com/guides/notice-to-vacate-letter ; https://postbye.com/guides/lease-non-renewal-letter ; https://postbye.com/guides/lease-termination-letter ; https://postbye.com/guides/notice-of-non-renewal ; https://postbye.com/cancellation-letter-template/rentals-leasing . CancelStamp: "none" (`lease`, `landlord`, `vacate`, `tenant`: 0).

**3. Timeshare rescission — covered by both; no state pages**
- [read by you] FL Stat. § 721.10(1): "A purchaser has the right to cancel the contract until midnight on the 10th calendar day after the later of: (a) The execution date of the contract; or (b) The day on which the purchaser received the last of all documents required to be provided to him or her".
- [read by you] § 721.10(3): "Any notice of cancellation shall be considered given on the date postmarked if mailed, or when transmitted from the place of origin if telegraphed, so long as the notice is actually received by the developer or escrow agent."
- URL: http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0721/Sections/0721.10.html — "The 2026 Florida Statutes" — opened 21:57:29 IST (HTTP 200).
- NV NRS 119A.410: "closed". https://www.leg.state.nv.us/NRS/NRS-119A.html returned HTTP 403 (Cloudflare) at 21:57:36 IST, and https://nevada.public.law/statutes/nrs_119a.410 returned HTTP 403 (Cloudflare) at 21:58:34 IST. The 5-day period was not verified.
- Mail status: **Mail accepted.** The statute refers to notice "if mailed" and to a writing "transmitted other than by mail".
- Postbye: https://postbye.com/guides/timeshare-rescission-period-by-state ; https://postbye.com/guides/how-to-cancel-a-timeshare ; https://postbye.com/guides/timeshare-exit-companies ; company pages for Westgate, Hilton Grand Vacations, Bluegreen and Holiday Inn Club Vacations. CancelStamp: https://cancelstamp.com/cancellation-letter-template/timeshare-rescission ; https://cancelstamp.com/guides/timeshare-rescission-letter .
- Missing: no URL on either site names a state together with timeshare or rescission. `rg -i 'timeshare.*(florida|nevada|state)|rescission/'` found only the Postbye by-state guide.

**4a. Pest control — covered by Postbye**
- [read by you] Orkin: "We're sorry to see you go. To cancel your Orkin pest control services, please call us at 877-424-9943 and our team will assist you." Also: "At this time, Orkin does not offer online cancellations. To cancel your pest control service, please give us a call at 877-424-9943." URL: https://www.orkin.com/about/how-to-cancel-orkin-service — date not shown — opened 21:58:24 IST (HTTP 200).
- Terminix terms: "closed" (HTTP 403 "Just a moment..." challenge) at 21:58:22 IST.
- Mail status: Orkin's public page names phone only. It does not say mail is required or accepted. A written contract clause was not verified.
- Postbye: https://postbye.com/cancel/terminix ; https://postbye.com/cancel/orkin ; https://postbye.com/cancel/aptive-environmental ; https://postbye.com/cancel/fox-pest-control ; https://postbye.com/cancel/hawx-pest-control ; https://postbye.com/cancel/moxie-pest-control . CancelStamp: "none" (`pest`, `terminix`, `orkin`, `aptive`: 0).

**4b. Lawn care — covered by both**
- TruGreen terms https://www.trugreen.com/service-terms-and-conditions : "closed" (HTTP 403) at 21:58:26 IST. No contract clause was verified.
- Postbye: https://postbye.com/cancel/trugreen ; https://postbye.com/cancel/lawnstarter ; https://postbye.com/cancel/lawn-love . CancelStamp: https://cancelstamp.com/cancel/trugreen ; https://cancelstamp.com/cancel/trugreen/address .

**4c. Solar lease — covered by Postbye**
- [read by you] Sunrun website Terms of Service, which cover the online account and recurring payments, not the solar lease itself: "To terminate your online account, please call Sunrun at 855-478-6786." URL: https://www.sunrun.com/terms-of-service (redirected to https://www.sunrun.com/sunrun-terms-of-service) — date not shown — opened 21:58:53 IST (HTTP 200). The solar lease or PPA cancellation clause was not found on a public page.
- [read by you] FTC Cooling-Off Rule, 16 CFR 429.1, notice form: "To cancel this transaction, mail or deliver a signed and dated copy of this Cancellation Notice or any other written notice, or send a telegram, to [ Name of seller ]". URL: https://www.law.cornell.edu/cfr/text/16/429.1 — date not shown — opened 22:00:44 IST (HTTP 200). This applies to door-to-door sales in general, not only solar.
- Mail status: **Mail accepted** for the cooling-off notice.
- Postbye: https://postbye.com/cancel/sunrun ; https://postbye.com/guides/how-to-cancel-a-solar-panel-contract . CancelStamp: "none" (`solar`, `sunrun`, `sunnova`: 0).

**5. Magazine or club memberships — covered by both; no mail-only rule found**
- [read by you] magazines.com: "Log in to My Account to: Cancel your subscription". Also: "To turn off your auto-renewal status, please log in to my account ." URL: https://www.magazines.com/customer-care — date not shown — opened 21:58:32 IST (HTTP 200). No mail requirement is stated.
- [read by you] Amaterra wine club terms: "Member may cancel their Membership at any time by giving Amaterra written notice of their intent to cancel at least two weeks prior to their credit card being processed in connection with the subsequent Recurring Shipment." URL: https://amaterrawines.com/wine-club-terms-and-conditions/ — date not shown — opened 21:58:56 IST (HTTP 200).
- Mail status: **Mail accepted** where "written notice" is required (Amaterra). No US magazine or club whose published terms make mail the only method was found in this run.
- Postbye: https://postbye.com/guides/how-to-cancel-a-magazine-subscription ; https://postbye.com/cancellation-letter-template/news-magazines ; https://postbye.com/cancellation-letter-template/wine-clubs ; https://postbye.com/cancellation-letter-template/memberships ; https://postbye.com/guides/cancel-membership-that-requires-a-letter . CancelStamp: https://cancelstamp.com/cancellation-letter-template/newspaper-magazine ; https://cancelstamp.com/cancellation-letter-template/membership .

**6. Debt validation — covered by Postbye**
- [read by you] 15 U.S.C. § 1692g(b): "If the consumer notifies the debt collector in writing within the thirty-day period described in subsection (a) that the debt, or any portion thereof, is disputed, or that the consumer requests the name and address of the original creditor , the debt collector shall cease collection of the debt, or any disputed portion thereof, until the debt collector obtains verification of the debt". URL: https://www.law.cornell.edu/uscode/text/15/1692g — date not shown — opened 21:57:18 IST (HTTP 200).
- Mail status: **Mail accepted** ("in writing").
- Postbye: https://postbye.com/guides/debt-validation-letter . CancelStamp: "none".

**A-list and 7a–7e statutes**

**7a. Credit report dispute — covered by Postbye**
- [read by you] 15 U.S.C. § 1681i(a)(1)(A): "if the completeness or accuracy of any item of information contained in a consumer 's file at a consumer reporting agency is disputed by the consumer and the consumer notifies the agency directly, or indirectly through a reseller, of such dispute, the agency shall, free of charge, conduct a reasonable reinvestigation". URL: https://www.law.cornell.edu/uscode/text/15/1681i — date not shown — opened 21:57:14 IST (HTTP 200).
- Mail status: **Mail accepted.** The text says "notifies" and does not require writing.
- Postbye: https://postbye.com/guides/credit-report-dispute-letter ; https://postbye.com/cancel/equifax ; https://postbye.com/cancel/experian ; https://postbye.com/cancel/transunion . CancelStamp: "none".

**7b. Cease communication — covered by Postbye**
- [read by you] 15 U.S.C. § 1692c(c): "If a consumer notifies a debt collector in writing that the consumer refuses to pay a debt or that the consumer wishes the debt collector to cease further communication with the consumer , the debt collector shall not communicate further with the consumer with respect to such debt, except— ... If such notice from the consumer is made by mail, notification shall be complete upon receipt." URL: https://www.law.cornell.edu/uscode/text/15/1692c — date not shown — opened 21:57:16 IST (HTTP 200).
- Mail status: **Mail accepted** ("in writing").
- Postbye: https://postbye.com/guides/cease-and-desist-letter . CancelStamp: "none".

**7c. Billing error notice — covered by both**
- [read by you] 15 U.S.C. § 1666(a): "If a creditor , within sixty days after having transmitted to an obligor a statement of the obligor's account in connection with an extension of consumer credit, receives at the address disclosed under section 1637(b)(10) of this title a written notice ... from the obligor". URL: https://www.law.cornell.edu/uscode/text/15/1666 — date not shown — opened 21:57:21 IST (HTTP 200).
- Mail status: **Mail accepted** ("written notice" sent to the disclosed address).
- Postbye: https://postbye.com/guides/how-to-dispute-a-charge ; https://postbye.com/guides/unauthorized-charge-on-credit-card . CancelStamp: https://cancelstamp.com/guides/dispute-recurring-charge-credit-card .

**7d. SCRA — covered by both**
- [read by you] 50 U.S.C. § 3955(c)(1)(A): "by delivery by the lessee of written notice of such termination, and a copy of the servicemember 's military orders , to the lessor". § 3955(c)(2): "Delivery of notice under paragraph (1)(A) may be accomplished— (A) by hand delivery; (B) by private business carrier; (C) by placing the written notice in an envelope with sufficient postage and with return receipt requested ... and depositing the written notice in the United States mails; or (D) by electronic means". URL: https://www.law.cornell.edu/uscode/text/50/3955 — date not shown — opened 21:57:23 IST (HTTP 200).
- Mail status: **Mail accepted.**
- Postbye: https://postbye.com/guides/scra-contract-termination ; https://postbye.com/cancellation-letter-template/for-military-deployment . CancelStamp: https://cancelstamp.com/guides/servicemember-contract-termination-scra .

**7e. Security deposit objection — covered by Postbye**
- [read by you] FL Stat. § 83.49(3)(a), the statutory notice form: "You are hereby notified that you must object in writing to this deduction from your security deposit within 15 days after the time you receive this notice". URL: http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.49.html — opened 21:58:02 IST (HTTP 200).
- Mail status: **Mail accepted** ("in writing").
- Postbye: https://postbye.com/guides/security-deposit-demand-letter . CancelStamp: "none".

**A1. Credit security freeze — GAP on both**
- [read by you] 15 U.S.C. § 1681c-1(i)(2)(A): "Upon receiving a direct request from a consumer that a consumer reporting agency place a security freeze, and upon receiving proper identification from the consumer, the consumer reporting agency shall, free of charge, place the security freeze not later than— (i) in the case of a request that is by toll-free telephone or secure electronic means, 1 business day after receiving the request directly from the consumer ; or (ii) in the case of a request that is by mail, 3 business days after receiving the request directly from the consumer ." URL: https://www.law.cornell.edu/uscode/text/15/1681c-1 — date not shown — opened 21:57:26 IST (HTTP 200).
- Mail status: **Mail accepted.**
- Postbye: "none". CancelStamp: "none" (`freeze`: 0 in both).

**A2. Tenant repair / noncompliance notice — GAP on both**
- [read by you] FL Stat. § 83.56(1): "If the landlord materially fails to comply with s. 83.51 (1) or material provisions of the rental agreement within 7 days after delivery of written notice by the tenant specifying the noncompliance and indicating the intention of the tenant to terminate the rental agreement by reason thereof, the tenant may terminate the rental agreement." Delivery methods are in § 83.56(4), quoted in item 2. URL: http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.56.html — opened 21:59:44 IST (HTTP 200).
- Mail status: **Mail accepted.**
- Postbye: "none" for this notice. The `repair` hits are https://postbye.com/cancel/advance-pcrepair , https://postbye.com/cancel/creditrepair-com and https://postbye.com/cancel/my-advanced-pc-repair . CancelStamp: "none".

**A3. Mortgage servicer qualified written request — GAP on both**
- [read by you] 12 U.S.C. § 2605(e)(1)(A): "If any servicer of a federally related mortgage loan receives a qualified written request from the borrower (or an agent of the borrower) for information relating to the servicing of such loan, the servicer shall provide a written response acknowledging receipt of the correspondence within 5 days". § 2605(e)(1)(B): "a qualified written request shall be a written correspondence, other than notice on a payment coupon or other payment medium supplied by the servicer". URL: https://www.law.cornell.edu/uscode/text/12/2605 — date not shown — opened 22:00:15 IST (HTTP 200).
- [read by you] 12 CFR 1024.35: "A servicer that designates an address for receipt of notices of error must post the designated address on any Web site maintained by the servicer if the Web site lists any contact address for the servicer ." URL: https://www.law.cornell.edu/cfr/text/12/1024.35 — date not shown — opened 22:00:22 IST (HTTP 200).
- Mail status: **Mail accepted.** It is a written correspondence, and a servicer may designate an address.
- Postbye: "none". The only `respa` hit is https://postbye.com/cancel/squarespace . CancelStamp: "none".

**A4. Medical records access request — GAP on both**
- [read by you] 45 CFR 164.524(b)(1): "The covered entity must permit an individual to request access to inspect or to obtain a copy of the protected health information about the individual that is maintained in a designated record set . The covered entity may require individuals to make requests for access in writing, provided that it informs individuals of such a requirement." URL: https://www.law.cornell.edu/cfr/text/45/164.524 — date not shown — opened 22:00:42 IST (HTTP 200).
- eCFR https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-E/section-164.524 redirected to a Federal Register "Request Access" page at 22:00:34 IST, so it is "closed".
- Mail status: **Mail accepted.** The provider may require writing.
- Postbye: "none". CancelStamp: "none".

## 4. Point 2 — Other sellers on those gaps

| Seller | Gap or category page | Price (one page) | What the buyer gets | Sign of sales |
|---|---|---|---|---|
| Send Certified Mail | HOA (gap) | $8.43 Certified with electronic delivery confirmation; $11.34 with electronic return receipt | Printing, postage, Certified Mail, notarized affidavit, online mailing record | None seen on the pages opened |
| DocuPost | HOA (gap), blog page | Letters from 95¢ base; 1-page B&W $1.48 First Class; Certified +$10.25; Certified + e-return receipt +$13.25 | Upload and mail; Certified tracking; return receipt | None seen (a case-study page exists in its sitemap; not opened) |
| PieterPost | Landlord repair (gap); also deposit, credit dispute, debt validation (covered categories) | From $17.50 Certified, one printable page; extra pages $0.50 | Template or PDF upload; USPS tracking and electronic return receipt | "4.7 / 5 · 392 reviews" shown on its letter pages; no dates shown |
| PostalForm | Landlord repair (gap); also debt validation, security deposit, timeshare | First-Class $3.40; Certified $11.40; Certified + electronic return receipt $14.40 | Type or upload; printed and mailed; tracking on Certified | None seen |

### Seller profiles

**Send Certified Mail — HOA**
- [read by you] https://www.sendcertifiedmail.com/certified-mail-for-homeowner-associations/ — date not shown — opened 21:58:58 IST (HTTP 200). Quote: "From $8.43 per one-page letter." Also: "A one-page notice by Certified Mail with Electronic Delivery Confirmation costs $8.43, or $11.34 with Electronic Return Receipt".
- [read by you] https://www.sendcertifiedmail.com/pricing/ — opened 22:00:00 IST (HTTP 200). Quote: "Compare USPS Certified Mail online at $8.43 per one-page letter or $11.34 with Electronic Return Receipt."
- Note: the page is written for associations sending notices ("Create Free Account", "Schedule a Live Demo"), not clearly for an owner writing to the HOA. It is a print-and-mail service.
- Sitemap: 177 URLs (https://www.sendcertifiedmail.com/sitemap.xml, opened 21:59:22 IST). HOA URLs are the page above plus 4 HOA blog posts.

**DocuPost — HOA**
- [read by you] https://docupost.com/blog/hoa-mailing-service/ — dateModified 2026-12-17 — opened 22:00:13 IST (HTTP 200). Quote: "Certified Mail: +$10.25, or +$13.25 with an electronic return receipt." Also: "DocuPost is pay-as-you-go. There is no subscription required for letters".
- [read by you] https://docupost.com/pricing/ — dateModified 2026-12-17 — opened 21:59:00 IST (HTTP 200). Quote: "A 1-page black & white letter is $1.25 by Standard Class or $1.48 by First Class." Also: "Certified Mail + $10.25" and "Certified + e-Return Receipt + $13.25".
- Sitemap: 91 URLs (sitemap-pages.xml, opened 22:00:07 IST).

**PieterPost — landlord repair (gap), plus covered categories**
- [read by you] https://pieterpost.com/en/letter/landlord-repair-request-letter-us/ — dateModified 2026-09-13 — opened 22:00:18 IST (HTTP 200). Quote: "From $17.50 for one total printable page, including tracking and an electronic return receipt. Extra pages $0.50 each."
- [read by you] https://pieterpost.com/en/letter/debt-validation-letter-certified-mail/ — dateModified 2026-12-18 — opened 21:58:39 IST (HTTP 200). Quote: "Start from our 1-page FDCPA template ($17.50) or upload your own finished PDF." Also: "4.7 / 5 · 392 reviews". The review count has no dates and looks site-wide.
- [read by you] https://pieterpost.com/en/letter/security-deposit-demand-letter/ — opened 21:59:36 IST (HTTP 200) — "From $17.50 for one total printable page".
- [read by you] https://pieterpost.com/en/letter/dispute-equifax-credit-report-by-mail/ — opened 21:59:38 IST (HTTP 200) — "From $17.50 for one total printable page".
- Sitemap: 108 unique `/en/letter/` URLs (https://pieterpost.com/sitemap.xml, opened 21:59:07 IST). It includes credit bureau dispute pages (Equifax, Experian, TransUnion), ChexSystems, LexisNexis, notice to vacate, and security deposit. No HOA, freeze, RESPA or medical-records letter page was found.

**PostalForm — landlord repair (gap), plus covered categories**
- [read by you] https://postalform.com/letters/landlord-repair-request-letter — dateModified 2026-07-10 — opened 22:00:20 IST (HTTP 200). Price table: "First-Class Mail $3.40", "Certified Mail $11.40", "Certified Mail + Electronic Return Receipt $14.40".
- [read by you] https://postalform.com/consumer/debt-validation-letter-by-mail — dateModified 2026-05-31 — opened 21:59:29 IST (HTTP 200). Same price table.
- [read by you] https://postalform.com/demand-letters/security-deposit-demand-letter-certified-mail — dateModified 2026-08-22 — opened 21:59:31 IST (HTTP 200). Same price table. Attachments allowed: "Yes. Relevant copies can make the dispute easier to evaluate."
- [read by you] https://postalform.com/cancel/timeshare-by-mail — dateModified 2026-10-15 — opened 21:59:34 IST (HTTP 200). Same price table.
- [read by you] https://postalform.com/demand-letters/how-to-mail-a-demand-letter — dateModified 2026-12-25 — opened 21:58:37 IST (HTTP 200). Quote: "Type your demand letter or upload it. We print it and mail it by USPS Certified Mail with tracking. One page is $11.40, postage included. No account."
- Sitemap: 606 unique URLs. It includes cease-and-desist, card billing dispute, credit report dispute and landlord repair pages. No HOA page was found.

**Gaps with no dedicated seller page found:** credit security freeze, mortgage servicer QWR, and medical records request. None of the four seller sitemaps checked lists a page for them.

## 5. Access & Closed Log

| Time IST | HTTP / curl result | Exact URL | Note |
|---|---|---|---|
| 21:56:09 | 200 | https://postbye.com/sitemap.xml | index [read by you] |
| 21:56:12 | 200 | https://cancelstamp.com/sitemap.xml | index [read by you] |
| 21:56:18–21:56:29 | 200 ×5 | https://postbye.com/sitemap/{top,pages,companies-1,companies-2,companies-3}.xml | [read by you] |
| 21:56:31–21:56:39 | 200 ×4 | https://cancelstamp.com/sitemap/{pages,companies,addresses,guides}.xml | [read by you] |
| 21:57:14 | 200 | https://www.law.cornell.edu/uscode/text/15/1681i | [read by you] |
| 21:57:16 | 200 | https://www.law.cornell.edu/uscode/text/15/1692c | [read by you] |
| 21:57:18 | 200 | https://www.law.cornell.edu/uscode/text/15/1692g | [read by you] |
| 21:57:21 | 200 | https://www.law.cornell.edu/uscode/text/15/1666 | [read by you] |
| 21:57:23 | 200 | https://www.law.cornell.edu/uscode/text/50/3955 | [read by you] |
| 21:57:26 | 200 | https://www.law.cornell.edu/uscode/text/15/1681c-1 | [read by you] |
| 21:57:29 | 200 | http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0721/Sections/0721.10.html | [read by you] |
| 21:57:31 | 200 | http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0720/Sections/0720.303.html | [read by you] |
| 21:57:34 | 200 | http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.57.html | [read by you] |
| 21:57:36 | 403 | https://www.leg.state.nv.us/NRS/NRS-119A.html | "closed" (Cloudflare block); not retried |
| 21:57:38 | 403 | https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=CIV&sectionNum=1946. | "closed"; not retried |
| 21:57:41 | 200 | https://statutes.capitol.texas.gov/Docs/PR/htm/PR.209.htm | JavaScript shell, no statute text; not used |
| 21:57:43 | 200 | https://statutes.capitol.texas.gov/Docs/PR/htm/PR.92.htm | Same shell; not used |
| 21:58:02 | 200 | http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.49.html | [read by you] |
| 21:58:22 | 403 | https://www.terminix.com/terms-agreement/ | "closed" (challenge page) |
| 21:58:24 | 200 | https://www.orkin.com/about/how-to-cancel-orkin-service | [read by you] |
| 21:58:26 | 403 | https://www.trugreen.com/service-terms-and-conditions | "closed" |
| 21:58:30 | 200 | https://www.sunrun.com/ | home page, used only to find the terms link |
| 21:58:32 | 200 | https://www.magazines.com/customer-care | [read by you] |
| 21:58:34 | 403 | https://nevada.public.law/statutes/nrs_119a.410 | "closed" (Cloudflare block) |
| 21:58:37 | 200 | https://postalform.com/demand-letters/how-to-mail-a-demand-letter | [read by you] |
| 21:58:39 | 200 | https://pieterpost.com/en/letter/debt-validation-letter-certified-mail/ | [read by you] |
| 21:58:53 | 200 | https://www.sunrun.com/terms-of-service | redirected to /sunrun-terms-of-service [read by you] |
| 21:58:56 | 200 | https://amaterrawines.com/wine-club-terms-and-conditions/ | [read by you] |
| 21:58:58 | 200 | https://www.sendcertifiedmail.com/certified-mail-for-homeowner-associations/ | [read by you] |
| 21:59:00 | 200 | https://docupost.com/pricing/ | [read by you] |
| 21:59:04 | 200 | https://postalform.com/sitemap.xml | index |
| 21:59:07 | 200 | https://pieterpost.com/sitemap.xml | [read by you] |
| 21:59:17 | 200 | https://postalform.com/sitemap-pages-1.xml | [read by you] |
| 21:59:19 | 200 | https://postalform.com/sitemap-forms-1.xml | [read by you] |
| 21:59:22 | 200 | https://www.sendcertifiedmail.com/sitemap.xml | [read by you] |
| 21:59:29 | 200 | https://postalform.com/consumer/debt-validation-letter-by-mail | [read by you] |
| 21:59:31 | 200 | https://postalform.com/demand-letters/security-deposit-demand-letter-certified-mail | [read by you] |
| 21:59:34 | 200 | https://postalform.com/cancel/timeshare-by-mail | [read by you] |
| 21:59:36 | 200 | https://pieterpost.com/en/letter/security-deposit-demand-letter/ | [read by you] |
| 21:59:38 | 200 | https://pieterpost.com/en/letter/dispute-equifax-credit-report-by-mail/ | [read by you] |
| 21:59:41 | 200 | https://www.law.cornell.edu/uscode/text/15/1681s-2 | opened; no quote used |
| 21:59:44 | 200 | http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.56.html | [read by you] |
| 22:00:00 | 200 | https://www.sendcertifiedmail.com/pricing/ | [read by you] |
| 22:00:02 | 200 | https://docupost.com/sitemap.xml | index |
| 22:00:07 | 200 | https://docupost.com/sitemap-pages.xml | [read by you] |
| 22:00:13 | 200 | https://docupost.com/blog/hoa-mailing-service/ | [read by you] |
| 22:00:15 | 200 | https://www.law.cornell.edu/uscode/text/12/2605 | [read by you] |
| 22:00:18 | 200 | https://pieterpost.com/en/letter/landlord-repair-request-letter-us/ | [read by you] |
| 22:00:20 | 200 | https://postalform.com/letters/landlord-repair-request-letter | [read by you] |
| 22:00:22 | 200 | https://www.law.cornell.edu/cfr/text/12/1024.35 | [read by you] |
| 22:00:34 | 200 (redirect) | https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-E/section-164.524 | redirected to unblock.federalregister.gov "Request Access"; "closed" |
| 22:00:37 | 200 | FL § 720.303 (same URL as 21:57:31) | reopened |
| 22:00:42 | 200 | https://www.law.cornell.edu/cfr/text/45/164.524 | [read by you] |
| 22:00:44 | 200 | https://www.law.cornell.edu/cfr/text/16/429.1 | [read by you] |

No HTTP 429 occurred. Discovery used WebSearch. No search-snippet-only fact is used as evidence above, except that search results were used to find URLs.

## 6. Key numbered URLs for Checker

1. https://postbye.com/sitemap.xml
2. https://cancelstamp.com/sitemap.xml
3. http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0720/Sections/0720.303.html
4. http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.57.html
5. http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.56.html
6. http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.49.html
7. http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0721/Sections/0721.10.html
8. https://www.law.cornell.edu/uscode/text/15/1692g
9. https://www.law.cornell.edu/uscode/text/15/1692c
10. https://www.law.cornell.edu/uscode/text/15/1681i
11. https://www.law.cornell.edu/uscode/text/15/1666
12. https://www.law.cornell.edu/uscode/text/50/3955
13. https://www.law.cornell.edu/uscode/text/15/1681c-1
14. https://www.law.cornell.edu/uscode/text/12/2605
15. https://www.law.cornell.edu/cfr/text/12/1024.35
16. https://www.law.cornell.edu/cfr/text/45/164.524
17. https://www.law.cornell.edu/cfr/text/16/429.1
18. https://www.orkin.com/about/how-to-cancel-orkin-service
19. https://www.sunrun.com/terms-of-service
20. https://www.magazines.com/customer-care
21. https://amaterrawines.com/wine-club-terms-and-conditions/
22. https://postbye.com/guides/notice-to-vacate-letter
23. https://postbye.com/guides/debt-validation-letter
24. https://cancelstamp.com/guides/timeshare-rescission-letter
25. https://www.sendcertifiedmail.com/certified-mail-for-homeowner-associations/
26. https://docupost.com/pricing/
27. https://docupost.com/blog/hoa-mailing-service/
28. https://pieterpost.com/en/letter/landlord-repair-request-letter-us/
29. https://pieterpost.com/en/letter/debt-validation-letter-certified-mail/
30. https://postalform.com/letters/landlord-repair-request-letter

Raw scratch (sitemaps, URL lists, saved pages) is in `/workspace/wo16-scratch/`, outside any repo, to be deleted after Checker finishes.

---

## Checker verification (Risk & Review, Work Order 16)

Checked 2026-12-28, 22:02–22:04 Israel time (IST), signed out, read-only (`curl -sS -L`, per-host ~2s pause, 0 HTTP 429s, 0 bot-check pages).

**Result: 31 of 31 URLs (all 30 numbered URLs + `sendcertifiedmail.com/pricing/`) `"confirmed"`.**

### Sitemaps (2/2 confirmed)
1. `https://postbye.com/sitemap.xml` (+ 5 child sitemaps) — **confirmed** (`22:02:50 IST`): `17,961` unique URLs.
2. `https://cancelstamp.com/sitemap.xml` (+ 4 child sitemaps) — **confirmed** (`22:03:03 IST`): `422` unique URLs.

### Statutes & Regulations (15/15 confirmed)
3. `http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0720/Sections/0720.303.html` — **confirmed** (`22:03:13 IST`): FL Stat. § 720.303(5) *"10 business days"*, *"certified mail, return receipt requested"*, *"rebuttable presumption"*.
4. `http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.57.html` — **confirmed** (`22:03:16 IST`): FL Stat. § 83.57 *"written notice"*, *"30 days"*.
5. `http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.56.html` — **confirmed** (`22:03:19 IST`): FL Stat. § 83.56(1)/(4) *"7 days"*, *"by mailing"*.
6. `http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0000-0099/0083/Sections/0083.49.html` — **confirmed** (`22:03:22 IST`): FL Stat. § 83.49(5) *"7 days"*, *"by certified mail or personal delivery"*.
7. `http://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0721/Sections/0721.10.html` — **confirmed** (`22:03:25 IST`): FL Stat. § 721.10 timeshare cancellation/postmark rule.
8. `https://www.law.cornell.edu/uscode/text/15/1692g` — **confirmed** (`22:03:26 IST`): 15 U.S.C. § 1692g *"in writing"*, *"thirty-day period"*.
9. `https://www.law.cornell.edu/uscode/text/15/1692c` — **confirmed** (`22:03:28 IST`): 15 U.S.C. § 1692c(c) *"in writing"*, *"made by mail"*.
10. `https://www.law.cornell.edu/uscode/text/15/1681i` — **confirmed** (`22:03:31 IST`): 15 U.S.C. § 1681i *"disputed"*, *"reinvestigation"*.
11. `https://www.law.cornell.edu/uscode/text/15/1666` — **confirmed** (`22:03:33 IST`): 15 U.S.C. § 1666(a) *"written notice"*, *"sixty days"*.
12. `https://www.law.cornell.edu/uscode/text/50/3955` — **confirmed** (`22:03:36 IST`): 50 U.S.C. § 3955(c) *"written notice"*, *"return receipt"*.
13. `https://www.law.cornell.edu/uscode/text/15/1681c-1` — **confirmed** (`22:03:39 IST`): 15 U.S.C. § 1681c-1(i) *"security freeze"*, *"mail"*.
14. `https://www.law.cornell.edu/uscode/text/12/2605` — **confirmed** (`22:03:41 IST`): 12 U.S.C. § 2605(e) *"qualified written request"*, *"5 days"*.
15. `https://www.law.cornell.edu/cfr/text/12/1024.35` — **confirmed** (`22:03:43 IST`): 12 CFR 1024.35 *"notice of error"*, designated *"address"*.
16. `https://www.law.cornell.edu/cfr/text/45/164.524` — **confirmed** (`22:03:46 IST`): 45 CFR 164.524(b)(1) *"in writing"*, *"30 days"*.
17. `https://www.law.cornell.edu/cfr/text/16/429.1` — **confirmed** (`22:03:48 IST`): 16 CFR 429.1 *"mail or deliver"*, *"cancel"*.

### Vendor Terms, Coverage Samples & Point 2 Sellers (14/14 confirmed)
18. `https://www.orkin.com/about/how-to-cancel-orkin-service` — **confirmed** (`22:03:48 IST`): cancellation by phone.
19. `https://www.sunrun.com/terms-of-service` — **confirmed** (`22:03:49 IST`): Sunrun website terms.
20. `https://www.magazines.com/customer-care` — **confirmed** (`22:03:50 IST`): cancellation info.
21. `https://amaterrawines.com/wine-club-terms-and-conditions/` — **confirmed** (`22:03:50 IST`): wine club cancellation terms.
22. `https://postbye.com/guides/notice-to-vacate-letter` — **confirmed** (`22:03:51 IST`): *"notice to vacate"*.
23. `https://postbye.com/guides/debt-validation-letter` — **confirmed** (`22:03:54 IST`): *"debt validation"*.
24. `https://cancelstamp.com/guides/timeshare-rescission-letter` — **confirmed** (`22:03:54 IST`): *"timeshare"*.
25. `https://www.sendcertifiedmail.com/certified-mail-for-homeowner-associations/` — **confirmed** (`22:03:55 IST`): HOA Certified Mail page.
25b. `https://www.sendcertifiedmail.com/pricing/` — **confirmed** (`22:03:57 IST`): `$8.43` / `$11.34`.
26. `https://docupost.com/pricing/` — **confirmed** (`22:03:58 IST`): `$10.25` / `$13.25`.
27. `https://docupost.com/blog/hoa-mailing-service/` — **confirmed** (`22:04:00 IST`): HOA mailing blog page.
28. `https://pieterpost.com/en/letter/landlord-repair-request-letter-us/` — **confirmed** (`22:04:00 IST`): `$17.50`, `4.7` / `392` reviews.
29. `https://pieterpost.com/en/letter/debt-validation-letter-certified-mail/` — **confirmed** (`22:04:03 IST`): `$17.50`, *"debt validation"*.
30. `https://postalform.com/letters/landlord-repair-request-letter` — **confirmed** (`22:04:03 IST`): `$3.40`, `$11.40`, `$14.40`.

Raw scratch folder `/workspace/wo16-scratch/` deleted after Checker finished.
