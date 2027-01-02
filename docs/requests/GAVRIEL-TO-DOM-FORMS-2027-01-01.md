Delivered by the gavriel-orders trigger (DOM work order 21, commit e5c6bf38).

# Official paper-mail forms and Stripe App Marketplace scan (draft)

Collected 29 Dec 2026, Israel time, read-only and signed out, at $0. Published after the Checker review. Data file: `official-forms-2026-12.csv`. [read by you]
Unless a line says otherwise, every fact below and every row of the CSV comes from pages read directly. [read by you]

## Summary counts

- CSV: 33 forms — 25 IRS, 1 SF-180 (National Archives / GSA), 1 USCIS, 4 CMS Medicare, 2 VA. 16 columns, one row per form. [read by you]
- Left out of the CSV: 7 forms, listed below. [read by you]
- Accepted by mail: 33 yes. [read by you]
- Free online option stated on an official page: 17 yes; 16 not found. [read by you]
- Asks for SSN: 27 yes, 5 yes (TIN, may be an SSN) — 1099-NEC, 2848, 8821, 12203 and 12153 — and 1 no (G-1145). [read by you]
- Wet signature required: 3 yes — VA Form 20-10206, plus 2848 and 8821 when sent by mail or fax (an electronic signature means online submission only); 1 no (SS-8); 29 not found. [read by you]
- HIPAA forms collected: 0, because hhs.gov was closed. FOIA forms collected: 1 (VA Form 20-10206). [read by you]
- Stripe App Marketplace: 4 apps whose description confirms physical paper mail, plus 2 possible matches listed separately. The scan is partial. [read by you]

### How the CSV was filled [read by you]

- Page counts cover the whole PDF, counted with `pdfinfo`, including any instructions in the same PDF. The 8832 count (8) includes the address-update page at the start. [read by you]
- Unknown yes/no values are written "not found". A free online option of "not found" does not prove that none exists. [read by you]
- For PDFs, `address_source_page_date` is "not shown", because PDFs do not show a "page last reviewed/updated" line. Only 3911, 8379 and 1040-X take their addresses from dated HTML pages. [read by you]
- The 8379 and 1040-X address pages say their addresses are for calendar year 2025; recheck before use. [read by you]
- PostalForm was used only for the names and numbers of forms it has pages for. [read by you]

### Forms kept after a judgment call

- **9465**: Kept with a condition, after the Checker review. A check or money order is needed only if line 8 (payment with this request) is filled and the form is filed alone; payment is advised, not required. Our letter must leave line 8 at 0. The instructions say: "Even if you can’t pay the full amount you owe now, you should pay as much as possible to limit the penalty and interest charges." Source: https://www.irs.gov/pub/irs-pdf/i9465.pdf [read by you]
- **4868**: "Although you aren't required to make a payment of the tax you estimate as due..." The address depends on whether a payment is enclosed. Source: https://www.irs.gov/pub/irs-pdf/f4868.pdf [read by you]
- **2553**: "Generally, send the original election (no photocopies) or fax it..." This refers to the signed form itself, not a separate original document. Source: https://www.irs.gov/pub/irs-pdf/i2553.pdf [read by you]
- **56**: For court-appointed fiduciaries, asks for "current letters testamentary or a court certificate". It does not say the attachment must be an original. Source: https://www.irs.gov/pub/irs-pdf/f56.pdf [read by you]
- **SF-180**: The quote is on the National Archives SF-180 web page, not in the PDF itself. https://www.archives.gov/veterans/military-service-records/standard-form-180.html, section "How to Submit Requests": "Do not send original documents. Documents submitted with your request will not be returned." Source read 29 Dec 2026, 18:16 IST. The PDF says next of kin must provide proof of death, such as a copy of a death certificate: https://www.gsa.gov/system/files/2026-07/SF180-26a.pdf [read by you]

## Forms left out of the CSV

1. **IRS 4506** — requires a check or money order. Source: https://www.irs.gov/pub/irs-pdf/f4506.pdf — "Full payment must be included with your request or it will be rejected. Make your check or money order payable to “United States Treasury.”" and "Where to file. Attach payment and mail Form 4506". [read by you]
2. **IRS W-7** — requires original or certified identity documents. Source: https://www.irs.gov/pub/irs-pdf/iw7.pdf — "You must submit original documents, or certified copies of these documents from the issuing agency, that support the information provided on Form W-7." [read by you]
3. **DS-82** — requires a photo, the previous passport and a fee. Source: https://eforms.state.gov/Forms/ds82_pdf.PDF — "Attach one color photograph 2x2 inches in size, your previously issued U.S. passport, and supporting documents". [read by you]
4. **DS-64** — needs a photocopy of ID as a required enclosure (judgment call: not an original or a check; DOM decides). Source: https://eforms.state.gov/Forms/ds64_pdf.PDF — "BY MAIL: Submit this form AND a front and back photocopy of a valid government-issued photo identification". [read by you]
5. **DS-11** — requires a photo and citizenship evidence, and is submitted in person. Source: https://eforms.state.gov/Forms/ds11_pdf.PDF — "Attach one color photograph 2x2 inches in size and supporting documents (See Section D of these instructions)." [read by you]
6. **PS Form 1583** — requires photo ID copies and a witnessed or notarized signature. Source: https://about.usps.com/forms/ps1583.pdf — "One ID must be a government-issued photo ID." "Attach a copy of the photo and address ID documents." Also: "The applicant must sign or confirm their signature in the physical or virtual presence ... of the Agent ... or acknowledge their signature in the physical or virtual presence ... of a notary public". [read by you]
7. **PS Form 1093** — requires showing a photo ID in person; the application is made online or at a Post Office. Source: https://about.usps.com/forms/ps1093.pdf — "Whether you apply online or at a Post Office, two valid forms of identification (one photo and one non-photo) are required" and "You must present the IDs at a Post Office." [read by you]

## Stripe App Marketplace

The marketplace sitemaps listed 1,255 app URLs. Curl returned only a JavaScript shell with the app title and a one-line description; price, install counts and review counts are not in that HTML. "Not shown" below means not present in the HTML that curl received. [read by you]

Coverage: 753 of 1,255 app pages were read on 29 Dec 2026 (mostly alphabetical, plus 12 targeted pages opened last). 502 were not read, including 2 whose requests failed with a network error. No 429 or bot check occurred. [read by you]

| Name | App page | Price as shown | Sends automatically | Installs / reviews | Description read | Tag |
|---|---|---|---|---|---|---|
| MailBridge | https://marketplace.stripe.com/apps/mailbridge | not shown | not shown | not shown | Invoice Ready: Send paper mail via Stripe Dashboard | [read by you] |
| PostGrid | https://marketplace.stripe.com/apps/postgrid | not shown | not shown | not shown | Verify your customer addresses and mail invoices from the Stripe Dashboard | [read by you] |
| PieterPost | https://marketplace.stripe.com/apps/pieterpost | not shown | not shown | not shown | Send invoices by post, directly from your Stripe Dashboard | [read by you] |
| PostalForm | https://marketplace.stripe.com/apps/postalform | not shown | not shown | not shown | Provision postal mail infrastructure for developer and agent workflows | [read by you] |

Possible matches:

| Name | App page | Price as shown | Sends automatically | Installs / reviews | Description read | Tag |
|---|---|---|---|---|---|---|
| Mahnwesen | https://marketplace.stripe.com/apps/mahnwesen | not shown | yes (described as automated); whether it uses postal mail: not shown | not shown | Automated German payment reminders and dunning letters for overdue invoices | [read by you] |
| OnlineCheckWriter | https://marketplace.stripe.com/apps/online-check-writer | not shown | not shown | not shown | Send payments to your vendor using paper checks or eChecks — the description does not say it posts the checks | [read by you] |

Checked and not counted: apps whose description mentions email-only or unspecified dunning (for example Creator Dunning, DunnAI, DunningBear, Dunwell), Postly (social, blog and email), Peppost and SendPol (e-invoicing), Sendnord (email), PrinterFlo and Sealed Print (local printing or print-shop payments), RouteReceipts (receipt filtering), Upflow (general collections) and Parcelcraft Shipping (shipping labels). [read by you]

## Not found / closed

### Closed hosts

These hosts were not retried and no bypass was attempted. No host returned HTTP 429. [read by you]

- **www.hhs.gov** — closed, HTTP 403 on https://www.hhs.gov/hipaa/filing-a-complaint/index.html. No HHS HIPAA complaint or health-record authorization form was collected. [read by you]
- **www.ssa.gov** — closed, HTTP 403 on https://www.ssa.gov/forms/. The following forms listed by name on PostalForm were not checked: SS-5, SSA-1696, SSA-3288, SSA-44, SSA-7008, SSA-795, SSA-827. [read by you]
- **travel.state.gov** — closed, HTTP 403. Passport forms DS-11, DS-64 and DS-82 were instead read from eforms.state.gov. [read by you]
- **www.dol.gov** — closed, HTTP 403 on https://www.dol.gov/general/forms. [read by you]
- **www.healthit.gov** — recorded as closed and not retried. It returned HTTP 200; the automated check flagged a reCAPTCHA widget on a normal page, so this was probably a false positive. [read by you]

### Not found

- **HIPAA**: https://ocrportal.hhs.gov/ocr/smartscreen/main.jsf opened, but no paper form or mailing address was found there. [read by you]
- **FOIA**: https://www.justice.gov/oip/foia-request-form returned 404. The National Archives FOIA pages (https://www.archives.gov/foia and https://www.archives.gov/research/foia) and the IRS FOIA page (https://www.irs.gov/privacy-disclosure/irs-freedom-of-information) did not yield a separate numbered FOIA form; the IRS page points to a guide that includes a sample letter. [read by you]
- **Selective Service REG 195** (listed by name on PostalForm): official form not found. https://www.sss.gov/forms/ showed a "page moved" page. [read by you]
- **IRS about pages**: not found at the URLs tried for 14039, 12203, 911, 15227, 12153 and 12277. The form PDFs themselves were read. [read by you]
- **Fixed mailing address**: G-1145 goes with the application it is attached to; 12203, 12153 and 12277 refer to an address in an IRS letter, notice or assigned office; CMS-1763, CMS-40B and CMS-L564 say to use the local Social Security office. [read by you]
- **CMS-1490S**: on page 12, the equipment-address entry for the Illinois group also prints "Indianapolis, IN 46207-7027"; it was recorded as printed. [read by you]
- **Stripe**: prices, automatic-sending details (except Mahnwesen), installs and reviews are not shown in the HTML returned to curl. [read by you]

### Not done

- HIPAA forms from hhs.gov and the seven Social Security forms above, because those hosts were closed. [read by you]
- Additional FOIA request forms from other agencies. [read by you]
- The annual credit report request form listed by name on PostalForm was not collected. [read by you]
- Stripe: 502 app pages were not read. The crawl was stopped to deliver this draft. [read by you]

## Checker

Risk & Review read the drafts on 29 Dec, 19:04–19:15 Israel time, and confirmed 137 of 145 checks. Six checks were wrong or needed a fix, and two were judgment calls. [read by you]

Fixes applied after that review:

- 2848 and 8821: wet signature set to yes for mail or fax; an electronic signature means online submission only. [read by you]
- 8832: asks for SSN set to yes, because line 4b asks for the owner's SSN, ITIN or EIN. [read by you]
- 2553: asks for SSN changed from no to yes. This extra correction was found while applying the fixes: the form asks shareholders for a "Social security number or employer identification number". [read by you]
- 1099-NEC, 2848, 8821, 12203 and 12153: all forms that ask only for a TIN now say "yes (TIN, may be an SSN)". [read by you]
- 9465: kept with the conditional payment note in the CSV. [read by you]
- SF-180: the "Do not send original documents" quote now cites the National Archives web page where it appears. [read by you]
- DS-64: remains in the left-out list as a judgment call for DOM to decide. [read by you]
- 1040-X and 8379: added a note to each row that the address page is for calendar year 2025 and should be rechecked before use. Added "2555-EZ" to 1040-X group D, as shown on the source page. [read by you]
- Summary counts updated. [read by you]

## Key URLs for Checker

CSV address sources (PDF and address source, with page count): [read by you]
- 8822: https://www.irs.gov/pub/irs-pdf/f8822.pdf — 2 pages; address on the form. [read by you]
- 8822-B: https://www.irs.gov/pub/irs-pdf/f8822b.pdf — 2 pages; address on the form. [read by you]
- 843: https://www.irs.gov/pub/irs-pdf/f843.pdf — 2 pages; address: https://www.irs.gov/pub/irs-pdf/i843.pdf (updated not shown). [read by you]
- 8832: https://www.irs.gov/pub/irs-pdf/f8832.pdf — 8 pages; address on the form. [read by you]
- 4506-T: https://www.irs.gov/pub/irs-pdf/f4506t.pdf — 2 pages; address on the form. [read by you]
- 2848: https://www.irs.gov/pub/irs-pdf/f2848.pdf — 2 pages; address: https://www.irs.gov/pub/irs-pdf/i2848.pdf (updated not shown). [read by you]
- 8821: https://www.irs.gov/pub/irs-pdf/f8821.pdf — 1 pages; address: https://www.irs.gov/pub/irs-pdf/i8821.pdf (updated not shown). [read by you]
- 9465: https://www.irs.gov/pub/irs-pdf/f9465.pdf — 1 pages; address: https://www.irs.gov/pub/irs-pdf/i9465.pdf (updated not shown). [read by you]
- 14039: https://www.irs.gov/pub/irs-pdf/f14039.pdf — 2 pages; address on the form. [read by you]
- SS-4: https://www.irs.gov/pub/irs-pdf/fss4.pdf — 2 pages; address: https://www.irs.gov/pub/irs-pdf/iss4.pdf (updated not shown). [read by you]
- SS-8: https://www.irs.gov/pub/irs-pdf/fss8.pdf — 5 pages; address: https://www.irs.gov/pub/irs-pdf/iss8.pdf (updated not shown). [read by you]
- 3911: https://www.irs.gov/pub/irs-pdf/f3911.pdf — 2 pages; address: https://www.irs.gov/forms-pubs/about-form-3911-taxpayer-statement-regarding-refund (updated 14-Oct-2026). [read by you]
- 12203: https://www.irs.gov/pub/irs-pdf/f12203.pdf — 2 pages; address on the form. [read by you]
- 4506-T-EZ: https://www.irs.gov/pub/irs-pdf/f4506tez.pdf — 2 pages; address on the form. [read by you]
- 4868: https://www.irs.gov/pub/irs-pdf/f4868.pdf — 4 pages; address on the form. [read by you]
- 1099-NEC: https://www.irs.gov/pub/irs-pdf/f1099nec.pdf — 6 pages; address: https://www.irs.gov/pub/irs-pdf/p1099.pdf (updated not shown). [read by you]
- 56: https://www.irs.gov/pub/irs-pdf/f56.pdf — 2 pages; address: https://www.irs.gov/pub/irs-pdf/i56.pdf (updated not shown). [read by you]
- 8857: https://www.irs.gov/pub/irs-pdf/f8857.pdf — 6 pages; address: https://www.irs.gov/pub/irs-pdf/i8857.pdf (updated not shown). [read by you]
- 911: https://www.irs.gov/pub/irs-pdf/f911.pdf — 4 pages; address on the form. [read by you]
- 8379: https://www.irs.gov/pub/irs-pdf/f8379.pdf — 2 pages; address: https://www.irs.gov/filing/where-to-file-paper-tax-returns-with-or-without-a-payment (updated 22-Dec-2026). [read by you]
- 15227: https://www.irs.gov/pub/irs-pdf/f15227.pdf — 2 pages; address on the form. [read by you]
- 12153: https://www.irs.gov/pub/irs-pdf/f12153.pdf — 4 pages; address on the form. [read by you]
- 12277: https://www.irs.gov/pub/irs-pdf/f12277.pdf — 2 pages; address on the form. [read by you]
- 1040-X: https://www.irs.gov/pub/irs-pdf/f1040x.pdf — 2 pages; address: https://www.irs.gov/filing/where-to-file-addresses-for-taxpayers-and-tax-professionals-filing-form-1040-x (updated 25-Oct-2026). [read by you]
- 2553: https://www.irs.gov/pub/irs-pdf/f2553.pdf — 4 pages; address: https://www.irs.gov/pub/irs-pdf/i2553.pdf (updated not shown). [read by you]
- SF-180: https://www.gsa.gov/system/files/2026-07/SF180-26a.pdf — 3 pages; address on the form. [read by you]
- G-1145: https://www.uscis.gov/sites/default/files/document/forms/g-1145.pdf — 1 pages; address on the form. [read by you]
- CMS-1490S: https://www.cms.gov/medicare/cms-forms/cms-forms/downloads/cms1490s-english.pdf — 18 pages; address on the form. [read by you]
- CMS-1763: https://www.cms.gov/medicare/cms-forms/cms-forms/downloads/cms1763.pdf — 2 pages; address on the form. [read by you]
- CMS-40B: https://www.cms.gov/medicare/cms-forms/cms-forms/downloads/cms40b-e.pdf — 3 pages; address on the form. [read by you]
- CMS-L564: https://www.cms.gov/medicare/cms-forms/cms-forms/downloads/cms-l564e.pdf — 2 pages; address on the form. [read by you]
- VA Form 21-4138: https://www.vba.va.gov/pubs/forms/VBA-21-4138-ARE.pdf — 2 pages; address on the form. [read by you]
- VA Form 20-10206: https://www.vba.va.gov/pubs/forms/VBA-20-10206-ARE.pdf — 4 pages; address on the form. [read by you]

Free online options (some of these were recorded as links on official forms or pages and were not opened separately): [read by you]

- http://www.ssa.gov/Medicare-PartB-SEP — CMS-40B, CMS-L564; link printed on the CMS forms; the SSA page itself was not opened. [read by you]
- https://vetrecs.archives.gov/ — SF-180. [read by you]
- https://www.irs.gov/businesses/small-businesses-self-employed/get-an-employer-identification-number — SS-4. [read by you]
- https://www.irs.gov/dmaf/form/f14039 — 14039. [read by you]
- https://www.irs.gov/dmaf/form/f15227 — 15227. [read by you]
- https://www.irs.gov/e-file-do-your-taxes-for-free — 4868. [read by you]
- https://www.irs.gov/filing/amended-return-frequently-asked-questions — 1040-X. [read by you]
- https://www.irs.gov/filing/e-file-information-returns-with-iris — 1099-NEC. [read by you]
- https://www.irs.gov/forms-pubs/about-form-8379 — 8379. [read by you]
- https://www.irs.gov/individuals/get-transcript — 4506-T, 4506-T-EZ. [read by you]
- https://www.irs.gov/payments/online-payment-agreement-application — 9465. [read by you]
- https://www.irs.gov/tax-professionals/submit-forms-2848-and-8821-online — 2848, 8821. [read by you]
- https://www.va.gov/forms/20-10206/ — VA Form 20-10206. [read by you]
- https://www.va.gov/forms/21-4138/submit-statement-to-support-claim/ — VA Form 21-4138. [read by you]

SF-180 quote about original documents: https://www.archives.gov/veterans/military-service-records/standard-form-180.html (section "How to Submit Requests"). [read by you]

Left-out forms: [read by you]

- 4506: https://www.irs.gov/pub/irs-pdf/f4506.pdf [read by you]
- 9465 payment wording: https://www.irs.gov/pub/irs-pdf/i9465.pdf [read by you]
- W-7: https://www.irs.gov/pub/irs-pdf/iw7.pdf [read by you]
- DS-82: https://eforms.state.gov/Forms/ds82_pdf.PDF [read by you]
- DS-64: https://eforms.state.gov/Forms/ds64_pdf.PDF [read by you]
- DS-11: https://eforms.state.gov/Forms/ds11_pdf.PDF [read by you]
- PS Form 1583: https://about.usps.com/forms/ps1583.pdf [read by you]
- PS Form 1093: https://about.usps.com/forms/ps1093.pdf [read by you]

Stripe apps: [read by you]

- https://marketplace.stripe.com/apps/mailbridge [read by you]
- https://marketplace.stripe.com/apps/postgrid [read by you]
- https://marketplace.stripe.com/apps/pieterpost [read by you]
- https://marketplace.stripe.com/apps/postalform [read by you]
- https://marketplace.stripe.com/apps/mahnwesen [read by you]
- https://marketplace.stripe.com/apps/online-check-writer [read by you]
