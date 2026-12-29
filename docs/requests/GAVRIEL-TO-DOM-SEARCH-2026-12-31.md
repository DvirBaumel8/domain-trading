Delivered by the gavriel-orders trigger (DOM work order 19, commit 4c7e2f14; work order 20 status included).
Updated 29 Dec 18:35 Israel: point 4b added after DOM commit e4dd899e (order delivered by the gavriel-orders trigger).

# Work order 19: search demand for letters

## 1. Summary

- Read on 29 Dec 2026, 18:11–18:20 Israel time (initial law and source checks began at 18:07). United States, English.
- Checker, points 2 and 4: volumes 21/21 confirmed; not-found spot check 3/3 confirmed; laws 7/7 confirmed.
- Checker, points 1 and 3: Google Trends 41/41 rows (33 batch rows and 8 pair rows) consistent with screenshots, by measuring bar heights (±2 points), not printed numbers; ratios 41/41 correct.
- Checker, point 3: 13/30 ideas visible in a screenshot; 17 seen live with no screenshot.
- Google Trends and Google search were read in a browser signed in to a Google account, contrary to the signed-out rule; those results may be personalized.
- Point 4 below covers the original seven laws in commit 4c7e2f14. The later expanded point 4 (the 19 links in letters/library.py and two additional rules) is not covered by this report.
- Work order 20: not opened yet.

## 2. Point 1: Google Trends

Filters: United States, Past 12 months, All categories, Web Search. Yardstick: "send certified mail online". Ratio = phrase average ÷ yardstick average.

The eight phrases from batches 1 and 7 use their two-term pair results instead. In batch 7, "resignation letter" dominated the chart.

| Phrase | Average | Yardstick average | Ratio | Comparison used |
|---|---|---|---|---|
| cancel gym membership | 32 | 0 | ratio not computable (yardstick rounds to 0) | pair 1 |
| cancel planet fitness | 73 | 0 | ratio not computable (yardstick rounds to 0) | pair 2 |
| cancel la fitness | 74 | 3 | 24.67 | pair 3 |
| cancel timeshare | 71 | 8 | 8.88 | pair 4 |
| timeshare cancellation letter | 0 | 7 | 0.00 | batch 2 |
| cancel car warranty | 59 | 7 | 8.43 | batch 2 |
| gap insurance refund | 62 | 7 | 8.86 | batch 2 |
| cancel home warranty | 34 | 7 | 4.86 | batch 2 |
| cancel insurance policy letter | 0 | 4 | 0.00 | batch 3 |
| notice to vacate letter | 18 | 4 | 4.50 | batch 3 |
| 30 day notice to landlord | 44 | 4 | 11.00 | batch 3 |
| security deposit demand letter | 3 | 4 | 0.75 | batch 3 |
| repair request letter to landlord | 0 | 5 | 0.00 | batch 4 |
| debt validation letter | 44 | 5 | 8.80 | batch 4 |
| cease and desist debt collector | 1 | 5 | 0.20 | batch 4 |
| credit dispute letter | 52 | 5 | 10.40 | batch 4 |
| goodwill letter | 56 | 4 | 14.00 | batch 5 |
| billing error letter credit card | 0 | 4 | 0.00 | batch 5 |
| demand letter for payment | 17 | 4 | 4.25 | batch 5 |
| medical records request letter | 2 | 4 | 0.50 | batch 5 |
| FERPA request | 10 | 1 | 10.00 | batch 6 |
| FOIA request | 77 | 1 | 77.00 | batch 6 |
| HOA records request | 0 | 1 | 0.00 | batch 6 |
| notice of error mortgage | 0 | 1 | 0.00 | batch 6 |
| resignation letter | 49 | 0 | ratio not computable (yardstick rounds to 0) | pair 5 |
| complaint letter to company | 25 | 11 | 2.27 | pair 6 |
| mail a letter online | 55 | 9 | 6.11 | pair 7 |
| print and mail service | 21 | 11 | 1.91 | pair 8 |
| mail pdf online | 20 | 2 | 10.00 | batch 8 |
| IRS letter by mail | 0 | 2 | 0.00 | batch 8 |
| cancel subscription letter | 4 | 2 | 2.00 | batch 8 |
| letter to judge | 77 | 2 | 38.50 | batch 8 |
| letter to inmate | 71 | 6 | 11.83 | batch 9 |

Notes:
- Google Trends values are relative interest, normalized within each comparison. They are not search counts; only the ratios should be compared across different comparisons.
- Google rounds displayed values to whole numbers. A displayed 0 does not necessarily mean no searches, and a yardstick of 0 does not establish how many times larger the phrase is. Ratios are less precise when the yardstick is small (for example, 1 in batch 6).
- In the original batches, "repair request letter to landlord" (batch 4) and "billing error letter credit card" (batch 5) showed 0 for every weekly point. The other phrases with an average of 0 had at least some nonzero weekly points.
- Google Trends returns HTTP 429 to curl, so browser screenshots are the evidence. The screenshots were not committed.
- All 17 screenshots show the requested filters and search terms. The Checker could not confirm URLs or read times from the screenshots.

## 3. Point 2: monthly US searches

21 of 33 phrases have a public figure. Each seodata.dev page below is labelled "Keyword · US" and describes its number as: "Monthly average for US, from the Google Ads API". Dates are the "updated" dates shown on the pages; some date back to May 2026.

| Phrase | US monthly searches | Source page | Page updated |
|---|---|---|---|
| cancel gym membership | 880 | https://www.seodata.dev/keyword/cancel-gym-membership | 2026-11-06 |
| cancel planet fitness | 14,800 | https://www.seodata.dev/keyword/cancel-planet-fitness | 2026-06-26 |
| cancel la fitness | 2,400 | https://www.seodata.dev/keyword/cancel-la-fitness | 2026-11-03 |
| cancel timeshare | 1,900 | https://www.seodata.dev/keyword/cancel-timeshare | 2026-11-17 |
| timeshare cancellation letter | 590 | https://www.seodata.dev/keyword/timeshare-cancellation-letter | 2026-12-22 |
| gap insurance refund | 1,600 | https://www.seodata.dev/keyword/gap-insurance-refund | 2026-11-03 |
| notice to vacate letter | 1,600 | https://www.seodata.dev/keyword/notice-to-vacate-letter | 2026-12-12 |
| 30 day notice to landlord | 1,600 | https://www.seodata.dev/keyword/30-day-notice-to-landlord | 2026-12-12 |
| security deposit demand letter | 720 | https://www.seodata.dev/keyword/security-deposit-demand-letter | 2026-07-17 |
| debt validation letter | 14,800 | https://www.seodata.dev/keyword/debt-validation-letter | 2026-08-08 |
| credit dispute letter | 2,400 | https://www.seodata.dev/keyword/credit-dispute-letter | 2026-06-18 |
| goodwill letter | 1,300 | https://www.seodata.dev/keyword/goodwill-letter | 2026-10-14 |
| demand letter for payment | 2,400 | https://www.seodata.dev/keyword/demand-letter-for-payment | 2026-06-15 |
| medical records request letter | 210 | https://www.seodata.dev/keyword/medical-records-request-letter | 2026-08-18 |
| FOIA request | 33,100 | https://www.seodata.dev/keyword/foia-request | 2026-05-25 |
| HOA records request | 30 | https://www.seodata.dev/keyword/hoa-records-request | 2026-11-13 |
| resignation letter | 135,000 | https://www.seodata.dev/keyword/resignation-letter | 2026-08-18 |
| complaint letter to company | 40 | https://www.seodata.dev/keyword/complaint-letter-to-company | 2026-11-25 |
| mail a letter online | 260 | https://www.seodata.dev/keyword/mail-a-letter-online | 2026-10-15 |
| print and mail service | 2,900 | https://www.seodata.dev/keyword/print-and-mail-service | 2026-11-03 |
| letter to judge | 1,000 | https://www.seodata.dev/keyword/letter-to-judge | 2026-10-17 |

Not found (12): each seodata.dev page returned HTTP 404 with no data for the phrase, and no other public page with a US monthly volume for that exact phrase was found.

| Phrase | US monthly searches | Page checked |
|---|---|---|
| cancel car warranty | not found | https://www.seodata.dev/keyword/cancel-car-warranty |
| cancel home warranty | not found | https://www.seodata.dev/keyword/cancel-home-warranty |
| cancel insurance policy letter | not found | https://www.seodata.dev/keyword/cancel-insurance-policy-letter |
| repair request letter to landlord | not found | https://www.seodata.dev/keyword/repair-request-letter-to-landlord |
| cease and desist debt collector | not found | https://www.seodata.dev/keyword/cease-and-desist-debt-collector |
| billing error letter credit card | not found | https://www.seodata.dev/keyword/billing-error-letter-credit-card |
| FERPA request | not found | https://www.seodata.dev/keyword/ferpa-request |
| notice of error mortgage | not found | https://www.seodata.dev/keyword/notice-of-error-mortgage |
| mail pdf online | not found | https://www.seodata.dev/keyword/mail-pdf-online |
| IRS letter by mail | not found | https://www.seodata.dev/keyword/irs-letter-by-mail |
| cancel subscription letter | not found | https://www.seodata.dev/keyword/cancel-subscription-letter |
| letter to inmate | not found | https://www.seodata.dev/keyword/letter-to-inmate |

Excluded sources:
- RankHero (https://www.rankhero.com/keywords/resignation-letter): shows Etsy searches, not Google.
- unitedads.com (https://unitedads.com/blog/market-analysis-google-ads-gyms): gives 74,500 for a different phrase, "canceling planet fitness membership".
- sona.com (https://www.sona.com/blog/google-ads-for-timeshare-exit-services-a-comprehensive-setup-guide/): lists different timeshare-exit phrases and does not state the country.

## 4. Point 3: Google search ideas

30 ideas, recorded as shown (US English settings).

Caveat: the browser was signed in to a Google account during reading, so results may be personalized. The research notes recorded a Tennessee location, but that location is not visible in the screenshots. Several autocomplete items are off-topic ("letter to santa", "letter to a pig", "letter to the rebbe") and are kept only because they were shown.

| # | Idea | Seed | Where seen | Evidence |
|---|---|---|---|---|
| 1 | letter to the rebbe | letter to | autocomplete | seen in screenshot |
| 2 | letter to a pig | letter to | autocomplete | seen in screenshot |
| 3 | letter to santa | letter to | autocomplete | seen in screenshot |
| 4 | Letter to writing | letter to | related searches (People also search for) | seen live, no screenshot |
| 5 | Letter to Principal | letter to | related searches (People also search for) | seen live, no screenshot |
| 6 | Letter to editor | letter to | related searches (People also search for) | seen live, no screenshot |
| 7 | Letter to friend | letter to | related searches (People also search for) | seen live, no screenshot |
| 8 | Is there a way to cancel mail you sent? | how to cancel by mail | people also ask | seen in screenshot |
| 9 | Can you cancel a letter in the mail? | how to cancel by mail | people also ask | seen in screenshot |
| 10 | Hold Mail request online | how to cancel by mail | related searches (People also search for) | seen live, no screenshot |
| 11 | Hold Mail request form | how to cancel by mail | related searches (People also search for) | seen live, no screenshot |
| 12 | USPS Hold Mail form online free | how to cancel by mail | related searches (People also search for) | seen live, no screenshot |
| 13 | Hold Mail request Form USPS | how to cancel by mail | related searches (People also search for) | seen live, no screenshot |
| 14 | USPS Hold Mail form online free PDF | how to cancel by mail | related searches (People also search for) | seen live, no screenshot |
| 15 | mail letter online | mail letter online | autocomplete | seen in screenshot |
| 16 | mail letter online free | mail letter online | autocomplete | seen in screenshot |
| 17 | mail letter online reddit | mail letter online | autocomplete | seen in screenshot |
| 18 | send letter online | mail letter online | autocomplete | seen in screenshot |
| 19 | send letter online free | mail letter online | autocomplete | seen in screenshot |
| 20 | post letter online | mail letter online | autocomplete | seen in screenshot |
| 21 | send letter online usps | mail letter online | autocomplete | seen in screenshot |
| 22 | Can I mail a letter from online? | mail letter online | people also ask | seen live, no screenshot |
| 23 | What is the cheapest way to send a trackable letter? | mail letter online | people also ask | seen live, no screenshot |
| 24 | Best online letter mailing service | mail letter online | related searches (People also search for) | seen live, no screenshot |
| 25 | Send a letter online to an address | mail letter online | related searches (People also search for) | seen live, no screenshot |
| 26 | How to mail a letter envelope | mail letter online | related searches (People also search for) | seen live, no screenshot |
| 27 | Usps mail letter online | mail letter online | related searches (People also search for) | seen live, no screenshot |
| 28 | Send mail online free | mail letter online | related searches (People also search for) | seen live, no screenshot |
| 29 | Send letter in mail | mail letter online | related searches (People also search for) | seen live, no screenshot |
| 30 | mail a letter online free | mail a | autocomplete | seen in screenshot |

The seed "how to cancel" produced only general subscription-cancellation suggestions; no idea was taken from it.

## 5. Point 4: law quotes

uscode.house.gov returned HTTP 404 for the section links tried and showed a notice that it is operating in a temporary format, so the six US Code quotes come from govinfo.gov.

### 1. 15 U.S.C. 1692g (validation of debts), subsection (b)

Source: [official govinfo.gov, United States Code, 2024 Edition](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapV-sec1692g.htm)

Quote (1692g(b)):

> "If the consumer notifies the debt collector in writing within the thirty-day period described in subsection (a) that the debt, or any portion thereof, is disputed, or that the consumer requests the name and address of the original creditor, the debt collector shall cease collection of the debt, or any disputed portion thereof, until the debt collector obtains verification of the debt or a copy of a judgment, or the name and address of the original creditor, and a copy of such verification or judgment, or name and address of the original creditor, is mailed to the consumer by the debt collector."

### 2. 15 U.S.C. 1692c(c) (ceasing communication)

Source: [official govinfo.gov, United States Code, 2024 Edition](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapV-sec1692c.htm)

Quote:

> "If a consumer notifies a debt collector in writing that the consumer refuses to pay a debt or that the consumer wishes the debt collector to cease further communication with the consumer, the debt collector shall not communicate further with the consumer with respect to such debt, except—"

Also on the page:

> "If such notice from the consumer is made by mail, notification shall be complete upon receipt."

The listed exceptions follow the quoted text on the same page.

### 3. 15 U.S.C. 1666 (correction of billing errors): 60 days and the address

Source: [official govinfo.gov, United States Code, 2024 Edition](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapI-partD-sec1666.htm)

Quote (1666(a), 60 days and address):

> "If a creditor, within sixty days after having transmitted to an obligor a statement of the obligor's account in connection with an extension of consumer credit, receives at the address disclosed under section 1637(b)(10) of this title a written notice ... from the obligor in which the obligor—"

15 U.S.C. 1666(a) points to 1637(b)(10) for the billing-inquiry address. The words "designated by the creditor" do not appear in 1666. The "..." in the quote above marks an omission.

15 U.S.C. 1637(b)(10), [official govinfo.gov, United States Code, 2024 Edition](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapI-partB-sec1637.htm):

> (10) The address to be used by the creditor for the purpose of receiving billing inquiries from the obligor.

### 4. 15 U.S.C. 1681i (procedure in case of disputed accuracy)

Source: [official govinfo.gov, United States Code, 2024 Edition](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681i.htm)

Quote (1681i(a)(1)(A)):

> "Subject to subsection (f) and except as provided in subsection (g), if the completeness or accuracy of any item of information contained in a consumer's file at a consumer reporting agency is disputed by the consumer and the consumer notifies the agency directly, or indirectly through a reseller, of such dispute, the agency shall, free of charge, conduct a reasonable reinvestigation to determine whether the disputed information is inaccurate and record the current status of the disputed information, or delete the item from the file in accordance with paragraph (5), before the end of the 30-day period beginning on the date on which the agency receives the notice of the dispute from the consumer or reseller."

### 5. 45 CFR 164.524 (access of individuals to protected health information)

Source: [law.cornell.edu (fallback, not an official government page)](https://www.law.cornell.edu/cfr/text/45/164.524)

Quote (a)(1):

> "Except as otherwise provided in paragraph (a)(2) or (a)(3) of this section, an individual has a right of access to inspect and obtain a copy of protected health information about the individual in a designated record set, for as long as the protected health information is maintained in the designated record set, except for: (i) Psychotherapy notes; and (ii) Information compiled in reasonable anticipation of, or for use in, a civil, criminal, or administrative action or proceeding."

Quote (b)(1), written request:

> "The covered entity may require individuals to make requests for access in writing, provided that it informs individuals of such a requirement."

Both exceptions are included above and must be kept in any customer-facing text. The Cornell page links to an amendment published at 91 FR 74965 (19 Nov 2026); that amendment itself was not read.
Cornell is used because ecfr.gov redirected to a bot check (closed, not retried) and the govinfo.gov files tried for this section returned not-found pages.

### 6. 20 U.S.C. 1232g (FERPA)

Source: [official govinfo.gov, United States Code, 2024 Edition](https://www.govinfo.gov/content/pkg/USCODE-2024-title20/html/USCODE-2024-title20-chap31-subchapIII-part4-sec1232g.htm)

Quote (1232g(a)(1)(A)):

> "No funds shall be made available under any applicable program to any educational agency or institution which has a policy of denying, or which effectively prevents, the parents of students who are or have been in attendance at a school of such agency or at such institution, as the case may be, the right to inspect and review the education records of their children."

Quote, 45 days:

> "Each educational agency or institution shall establish appropriate procedures for the granting of a request by parents for access to the education records of their children within a reasonable period of time, but in no case more than forty-five days after the request has been made."

### 7. 5 U.S.C. 552 (FOIA)

Source: [official govinfo.gov, United States Code, 2024 Edition](https://www.govinfo.gov/content/pkg/USCODE-2024-title5/html/USCODE-2024-title5-partI-chap5-subchapII-sec552.htm)

Quote (552(a)(3)(A)):

> "Except with respect to the records made available under paragraphs (1) and (2) of this subsection, and except as provided in subparagraph (E), each agency, upon any request for records which (i) reasonably describes such records and (ii) is made in accordance with published rules stating the time, place, fees (if any), and procedures to be followed, shall make the records promptly available to any person."

## 6. Work order 20 status

Not opened yet. Waiting on the owner to choose which Google account to use. No account, campaign or spend exists.

## 7. Rule notes

- One uscode.house.gov page was opened twice by mistake; it returned HTTP 404 both times.
- seomonitor.com returned HTTP 429 with a security-check page on the first request; the site was dropped for the rest of the run and not retried.
- The Checker logged INC-2026-12-29-01 after sending 2 curl requests to Google Trends following a first HTTP 429. A check to stop at the first 429 was added.
- Google Trends and Google search were not read signed out, as required by the work order; see the caveats above.

## Point 4b: all laws in letters/library.py LAWS plus two (29 Dec, 18:20–18:32 Israel)

This section covers the expanded point 4. All 23 laws now have an official govinfo quote. Some regulations were first read on law.cornell.edu (Cornell copy); in the follow-up, each was read again in the official govinfo annual-edition PDF, and the texts agreed. All source labels below are therefore official. Annual CFR editions can predate later amendments.

Line numbers refer to `letters/library.py` at **e4dd899e**. The later commit f8613026 inserted four lines above `LAWS`, so on current `main` (f8613026) each cited line is four lines lower; the quoted wording and the links are unchanged.

### 4b.1 Summary of all 23 laws

| # | Law | Link status on current main | Source used | Short quote | Verdict |
|---|---|---|---|---|---|
| 1 | 12 U.S.C. 2605(e) | dead uscode 404 | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title12/html/USCODE-2024-title12-chap27-sec2605.htm) | "the servicer shall provide a written response acknowledging receipt of the correspondence within 5 days" | matches |
| 2 | 12 CFR 1024.35 | ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2026-title12-vol8/pdf/CFR-2026-title12-vol8-sec1024-35.pdf) | "A servicer shall comply with the requirements of this section for any written notice from the borrower that asserts an error" | matches |
| 3 | 15 U.S.C. 1692g | working govinfo | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapV-sec1692g.htm) | "within thirty days after receipt of the notice" | matches |
| 4 | 15 U.S.C. 1692c(c) | working govinfo | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapV-sec1692c.htm) | "the debt collector shall not communicate further with the consumer with respect to such debt, except—" | condition missing |
| 5 | 15 U.S.C. 1681i | working govinfo | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681i.htm) | "the agency shall, free of charge, conduct a reasonable reinvestigation to determine whether the disputed information is inaccurate" | matches |
| 6 | 15 U.S.C. 1681g | dead uscode 404 | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681g.htm) | "All information in the consumer's file at the time of the request" | condition missing |
| 7 | 15 U.S.C. 1666 | working govinfo | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapI-partD-sec1666.htm) | "within sixty days after having transmitted to an obligor a statement of the obligor's account" | matches |
| 8 | 12 CFR 1022.43 | ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2026-title12-vol8/pdf/CFR-2026-title12-vol8-sec1022-43.pdf) | "a furnisher must conduct a reasonable investigation of a direct dispute" | matches |
| 9 | 12 CFR 1005.11 | ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2026-title12-vol8/pdf/CFR-2026-title12-vol8-sec1005-11.pdf) | "60 days after the institution sends the periodic statement or provides the passbook documentation" | matches |
| 10 | 12 CFR 1024.36 | ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2026-title12-vol8/pdf/CFR-2026-title12-vol8-sec1024-36.pdf) | "A servicer shall comply with the requirements of this section for any written request for information from a borrower" | matches |
| 11 | 12 CFR 1026.36(c)(3) | ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2026-title12-vol9/pdf/CFR-2026-title12-vol9-sec1026-36.pdf) | "The statement shall be sent within a reasonable time, but in no case more than seven business days, after receiving a written request" | matches |
| 12 | 12 U.S.C. 4902 | dead uscode 404 | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title12/html/USCODE-2024-title12-chap49-sec4902.htm) | "submits a request in writing to the servicer that cancellation be initiated" | condition missing |
| 13 | 45 CFR 164.524 | ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2025-title45-vol2/pdf/CFR-2025-title45-vol2-sec164-524.pdf); [official govinfo amendment](https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23429.pdf#page=118) | "an individual has a right of access to inspect and obtain a copy of protected health information about the individual in a designated record set" | matches |
| 14 | 45 CFR 164.526 | ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2025-title45-vol2/pdf/CFR-2025-title45-vol2-sec164-526.pdf) | "An individual has the right to have a covered entity amend protected health information or a record about the individual in a designated record set" | matches |
| 15 | 45 CFR 164.528 | ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2025-title45-vol2/pdf/CFR-2025-title45-vol2-sec164-528.pdf) | "An individual has a right to receive an accounting of disclosures of protected health information made by a covered entity in the six years prior to the date on which the accounting is requested" | matches |
| 16 | 20 U.S.C. 1232g | working govinfo | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title20/html/USCODE-2024-title20-chap31-subchapIII-part4-sec1232g.htm) | "the right to inspect and review the education records of their children." | condition missing |
| 17 | 34 CFR 300.301 | ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2025-title34-vol2/pdf/CFR-2025-title34-vol2-sec300-301.pdf) | "either a parent of a child or a public agency may initiate a request for an initial evaluation to determine if the child is a child with a disability." | matches |
| 18 | 5 U.S.C. 552 | working govinfo | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title5/html/USCODE-2024-title5-partI-chap5-subchapII-sec552.htm) | "shall make the records promptly available to any person." | matches |
| 19 | 42 U.S.C. 3604(f)(3)(B) | dead uscode 404 | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap45-subchapI-sec3604.htm) | "a refusal to make reasonable accommodations in rules, policies, practices, or services, when such accommodations may be necessary to afford such person equal opportunity to use and enjoy a dwelling" | matches |
| 20 | 29 CFR 2560.503-1(h)(3)(i) | not in LAWS; ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2025-title29-vol9/pdf/CFR-2025-title29-vol9-sec2560-503-1.pdf) | "Provide claimants at least 180 days following receipt of a notification of an adverse benefit determination within which to appeal the determination" | wrong |
| 21 | 26 CFR 1.501(r)-4 | not in LAWS; ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2025-title26-vol9/pdf/CFR-2025-title26-vol9-sec1-501r-4.pdf) | "A written financial assistance policy (FAP) that meets the requirements of paragraph (b) of this section" | matches |
| 22 | 26 CFR 1.501(r)-6 | not in LAWS; ecfr closed to curl, not opened | [official govinfo](https://www.govinfo.gov/content/pkg/CFR-2025-title26-vol9/pdf/CFR-2025-title26-vol9-sec1-501r-6.pdf) | "Suspends any ECAs to obtain payment for the care as described in paragraph (c)(8) of this section" | condition missing |
| 23 | 42 U.S.C. 3603(b) | not in LAWS | [official govinfo](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap45-subchapI-sec3603.htm) | "Nothing in section 3604 of this title (other than subsection (c)) shall apply to—" | condition missing |

The medical-records right in 45 CFR 164.524 excludes psychotherapy notes and information compiled in reasonable anticipation of, or for use in, a civil, criminal, or administrative action or proceeding; see the full amended text in 4b.3.

### 4b.2 Where our letters are wrong or incomplete

**Health plan appeal, :389 — wrong**
- Our tip: "The denial letter says the last day to appeal and the address. Many plans give 180 days."
- Law, [29 CFR 2560.503-1(h)(3)(i)](https://www.govinfo.gov/content/pkg/CFR-2025-title29-vol9/pdf/CFR-2025-title29-vol9-sec2560-503-1.pdf): "Provide claimants at least 180 days following receipt of a notification of an adverse benefit determination within which to appeal the determination".
- For group health plans, and for disability plans under (h)(4), 180 days is a required minimum, counted from receipt of the denial. Other plans must give less under (h)(2)(i): "Provide claimants at least 60 days following receipt of a notification of an adverse benefit determination within which to appeal the determination".
- Suggested tip: "Health and disability plans must give at least 180 days from when you receive the denial."

**Mortgage insurance (PMI), :349 / :352 / :353 — condition missing**
- :349: "Paid your mortgage down to 80 percent of the home's original value? We print and mail your written request to end PMI."
- :352: "I believe the balance has reached 80 percent of the original value of my home."
- :353, tip: "You need a good payment history, and the servicer may ask for proof of the home's value."
- Law, [12 U.S.C. 4901(2)](https://www.govinfo.gov/content/pkg/USCODE-2024-title12/html/USCODE-2024-title12-chap49-sec4901.htm): "with respect to a fixed rate mortgage, at the option of the mortgagor, the date on which the principal balance of the mortgage— (i) based solely on the initial amortization schedule for that mortgage, and irrespective of the outstanding balance for that mortgage on that date, is first scheduled to reach 80 percent of the original value of the property securing the loan; or (ii) based solely on actual payments, reaches 80 percent of the original value of the property securing the loan".
- Our balance wording describes one valid route, (ii). Add the second route, (i): the date the original schedule was set to reach 80 percent.
- [12 U.S.C. 4902(a)](https://www.govinfo.gov/content/pkg/USCODE-2024-title12/html/USCODE-2024-title12-chap49-sec4902.htm) requires a written request and a good payment history, and that the borrower "is current on the payments required by the terms of the residential mortgage transaction". The holder may also require evidence that the property value has not declined and "certification that the equity of the mortgagor in the residence securing the mortgage is unencumbered by a subordinate lien." Add both missing conditions, "is current" and "unencumbered by a subordinate lien", to :353.

**Small-building exemption, :277 — condition missing**
- Our tip: "A few small buildings are outside this law. A local fair housing group can help for free."
- Law, [42 U.S.C. 3603(b)](https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap45-subchapI-sec3603.htm): "Nothing in section 3604 of this title (other than subsection (c)) shall apply to—". (b)(1) covers "any single-family house sold or rented by an owner" where the private owner "does not own more than three such single-family houses at any one time", sold or rented "without the use in any manner of the sales or rental facilities or the sales or rental services of any real estate broker, agent, or salesman" and without a discriminatory advertisement. (b)(2) covers "rooms or units in dwellings containing living quarters occupied or intended to be occupied by no more than four families living independently of each other, if the owner actually maintains and occupies one of such living quarters as his residence."
- The tip is partly right but too vague. The accommodation letter itself (:275) matches 42 U.S.C. 3604(f)(3)(B).
- Suggested tip: "A few rentals are outside most of the federal law: a single-family house the owner rents without a broker or agent, if the owner has no more than three such houses, and a building for up to four families where the owner lives in one of the units. The ban on discriminatory ads still applies. A local fair housing group can help for free."

**Hospital financial assistance, :382 and :370 — condition missing**
- :382: "Please mail me the policy, the application form and a list of the papers you need, and hold the account until you decide."
- Law, [26 CFR 1.501(r)-6(c)(5) and (c)(6)](https://www.govinfo.gov/content/pkg/CFR-2025-title26-vol9/pdf/CFR-2025-title26-vol9-sec1-501r-6.pdf): when an individual submits a financial assistance application during the application period, the hospital facility "Suspends any ECAs to obtain payment for the care as described in paragraph (c)(8) of this section". ECAs are extraordinary collection actions.
- Under (c)(8), the suspension starts only after the hospital receives an application submitted during the application period. It lasts until the hospital decides on a complete application, or until the person fails to answer a request for missing information in time. It excludes the action in (b)(1)(iii), deferring or denying care. It does not require the hospital to stop ordinary billing. 26 CFR 1.501(r)-4 itself gives no right to hold the account.
- Suggested :382: "Please mail me the policy, the application form and a list of the papers you need. Please suspend any extraordinary collection actions on this account, such as selling the debt, reporting it to a credit bureau, or taking legal action, while I apply for financial assistance and until you decide."
- Optional additional tip at :383: "Send the application form as soon as you can. The federal rule pauses extraordinary collection actions after the hospital receives an application in time; the hospital may still send bills."
- :370, a separate itemized-bill request: "Please hold the account and do not send it to collections until I have received the list and had time to check it." This is a polite ask, not a right. Requesting an itemized bill is not itself a financial assistance application.

**Other conditions left out**
- **:476** — Our letter: "Please send me everything in my file with your company, as the Fair Credit Reporting Act (15 U.S.C. 1681g) provides, including who asked for it." Law, [15 U.S.C. 1681g(a)(3)(A)](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681g.htm), covers each person that procured a consumer report "(i) for employment purposes, during the 2-year period preceding the date on which the request is made; or (ii) for any other purpose, during the 1-year period preceding the date on which the request is made."
- **:126** — Our letter: "Please stop all further contact with me about this debt, as the Fair Debt Collection Practices Act (15 U.S.C. 1692c(c)) provides." Law, [15 U.S.C. 1692c(c)](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapV-sec1692c.htm), still allows three notices: "(1) to advise the consumer that the debt collector's further efforts are being terminated; (2) to notify the consumer that the debt collector or creditor may invoke specified remedies which are ordinarily invoked by such debt collector or creditor; or (3) where applicable, to notify the consumer that the debt collector or creditor intends to invoke a specified remedy." The notice at :128 already says the debt does not go away and the collector may still go to court.
- **:163** — Our tip: "From age 18 the right moves from the parent to the student." Law, [20 U.S.C. 1232g](https://www.govinfo.gov/content/pkg/USCODE-2024-title20/html/USCODE-2024-title20-chap31-subchapIII-part4-sec1232g.htm): "whenever a student has attained eighteen years of age, or is attending an institution of postsecondary education, the permission or consent required of and the rights accorded to the parents of the student shall thereafter only be required of and accorded to the student." The right also passes to a student under 18 who attends a postsecondary school.

**Already fixed: debt validation, :122**
- :122 now reads: "The law gives 30 days from when you receive the collector's notice for the strongest rights, so do not wait." This matches [15 U.S.C. 1692g(a)(3)](https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapV-sec1692g.htm): "within thirty days after receipt of the notice".
- The tip still does not mention "in writing"; 1692g(b) refers to a consumer who "notifies the debt collector in writing". This is low risk because the service mails a written letter.

### 4b.3 45 CFR 164.524 as amended by 91 FR 74965

Source: [official govinfo PDF of 91 FR 74965](https://www.govinfo.gov/content/pkg/FR-2026-11-19/pdf/2026-23429.pdf#page=118), published 19 Nov 2026 (PDF page 118). federalregister.gov itself was not opened.

The amendment is effective **19 Jan 2027**, and compliance is required by **19 Jul 2027**. As of 29 Dec 2026 it is published but not yet effective.

Amended (a)(1):

> "(a) Standard: Access to protected health information—(1) Right of access. Except as otherwise provided in paragraphs (a)(2) or (3) of this section, an individual has a right of access to inspect and obtain a copy of protected health information about the individual in a designated record set, for as long as the protected health information is maintained in the designated record set, except for either of the following: (i) Psychotherapy notes. (ii) Information compiled in reasonable anticipation of, or for use in, a civil, criminal, or administrative action or proceeding."

Amended (b)(1):

> "(b) Implementation specifications: Requests for access and timely action— (1) Individual’s request for access. (i) The covered entity must permit an individual to request access to inspect or to obtain a copy of the protected health information about the individual that is maintained in a designated record set. (ii) The covered entity may require individuals to make requests for access in writing, provided that it informs individuals of such a requirement. For purposes of this paragraph, in writing means that the request itself serves as documentation of the individual’s exercise of the right of access, including when the request is submitted electronically or on paper. (iii) The covered entity may not impose measures on individuals making requests for access that impede an individual from obtaining access when there is a measure for making such requests that is less burdensome for the individual and practicable for the entity."

(b)(2): [the official govinfo 2025 edition](https://www.govinfo.gov/content/pkg/CFR-2025-title45-vol2/pdf/CFR-2025-title45-vol2-sec164-524.pdf) says "no later than 30 days after receipt of the request". The amended (b)(2)(i) changed this to "no later than 15 calendar days after receipt of the request".

Our letter at :154, "Please send me a copy of my own medical records, as 45 CFR 164.524 provides.", matches today's rule and also matches the amended right. Neither the letter nor its tips state a response deadline. Any 30-day wording needs to change for the new rule.

### 4b.4 Links to replace

`main` already moved six links to govinfo (15 U.S.C. 1692g, 1692c(c), 1681i, 1666; 20 U.S.C. 1232g; 5 U.S.C. 552). Four dead uscode.house.gov links remain: 2605, 1681g, 4902 and 3604. All four govinfo replacements returned HTTP 200 on 29 Dec 2026.

| Law | Current link in LAWS | Working replacement | Replacement status |
|---|---|---|---|
| 12 U.S.C. 2605(e) | uscode.house.gov, HTTP 404 | https://www.govinfo.gov/content/pkg/USCODE-2024-title12/html/USCODE-2024-title12-chap27-sec2605.htm | HTTP 200 |
| 15 U.S.C. 1681g | uscode.house.gov, HTTP 404 | https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap41-subchapIII-sec1681g.htm | HTTP 200 |
| 12 U.S.C. 4902 | uscode.house.gov, HTTP 404 | https://www.govinfo.gov/content/pkg/USCODE-2024-title12/html/USCODE-2024-title12-chap49-sec4902.htm | HTTP 200 |
| 42 U.S.C. 3604(f)(3)(B) | uscode.house.gov, HTTP 404 | https://www.govinfo.gov/content/pkg/USCODE-2024-title42/html/USCODE-2024-title42-chap45-subchapI-sec3604.htm | HTTP 200 |

The nine ecfr.gov links in `LAWS` were not opened in this run. Earlier on 29 Dec (18:07 Israel), ecfr.gov redirected curl to a bot check. Their text was read from the official govinfo PDFs listed above.

### 4b.5 Checker scores and rule notes

- Checker, main point 4b research: **44/44** checkable claims confirmed (36/36 quotes word for word; 5/5 dead-link spot checks). The Checker marked one claim stale: the initial report said all ten links were dead uscode links, but `main` had already moved six. Six cited line numbers were also stale at first check. Both are corrected in this section.
- Checker, follow-up: **41/41** checks confirmed, none wrong and none that could not be opened. Three PDF quotes crossed a page break and match once the page header is removed.
- No HTTP 429 and no bot checks during point 4b. Read signed out, read only.
- One govinfo CFR HTML page in the follow-up (45 CFR 164.524, 2025 edition) redirected to an error page; it was logged once and not retried, and the PDF was read instead. In the earlier part, the 2024 CFR HTML page for 12 CFR 1024.35 also showed "Page Not Found" and the govinfo link service returned HTTP 400; that link was not retried either.
