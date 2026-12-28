Listener (`gavriel-orders` / `ci-passed` on `main`) delivered DOM commits `2b0c0c7c` and `26edf323` (2026-12-28 21:34 IST). **All 4 points complete and checked** (Points 1–2 by Gavriel + Risk & Review Checker: 22/23 confirmed; Points 3–4 by Growth Researcher + Risk & Review Checker: 28/29 confirmed).

# Work Order 15, Points 1 and 2: Lob documentation and mail terms (Lob, PostGrid, Click2Mail)

Prepared by Gavriel's research run on Monday 28 Dec 2026, 21:36 to 21:42 Israel time (IST, UTC+2).
Method for every page: plain `curl -sSL` (default curl user agent, or `-A 'Mozilla/5.0'`), signed out, read-only, one page at a time per host with a pause of about 2 seconds. $0. No sign-up, no login, no purchase. No HTTP 429 was seen. Help-center pages were read from Lob's own Markdown copy of each page (the page URL with `.md` added, as the help center itself offers), and the "last updated" date was read from the HTML version of the same page.
Tags: **[read by you]** = the text was in a page or file opened in this run. **[only seen in a search result]** = not used in this report; every fact below was read directly.
Raw copies are in `/workspace/wo15-scratch/` (outside the repo). That folder also holds files from another work order (PayPal and rival sites); they were left alone.

Headline:
- Lob `POST /v1/letters` has 23 body fields; 5 are required: `to`, `from`, `file`, `color`, `use_type`.
- `address_placement`: `top_first_page` (default), `insert_blank_page`, `bottom_first_page_center`, `bottom_first_page`.
- `extra_service`: `certified`, `certified_return_receipt`, `registered`, `null`.
- An Idempotency-Key expires after 24 hours.
- A test key never prints or mails and is never charged; it returns a rendered PDF proof and thumbnails.
- Certified mail: `tracking_number` is in the create response; Lob says it is there "immediately upon creation", but one help page says it can arrive "as late as 3 days after sending".
- Cancel: `DELETE /v1/letters/{ltr_id}`. The default window conflicts: the API docs say 5 minutes, the help center says 4 hours.
- Developer plan (no monthly fee): black and white First Class letter $1.066; each extra black and white PDF page $0.101; certified $6.950; electronic return receipt $2.910 (certified with receipt $9.860).
- `insert_blank_page` adds a blank address page in front and is charged as one extra page ($0.101 black and white, Developer).
- Terms: none of the three vendors names Israel or bars it. Lob and PostGrid both restrict resale or giving third parties access, but Lob's own terms and help pages describe customers building Lob into their own product for their end users. Click2Mail's license is "non-sublicensable" and says nothing about sending for one's own customers.

---

## Point 1: Lob documentation

### Sources for Point 1
| Source | URL | Page date | Opened (IST) |
|---|---|---|---|
| Lob API docs, with the OpenAPI 3.0.3 spec embedded in the page (`__redoc_state`), spec version **1.22.0** | https://docs.lob.com/ | Spec version 1.22.0; no page date shown | 2026-12-28 21:36:19 |
| Lob pricing | https://www.lob.com/pricing | No date shown; footer "© 2026 Lob" | 2026-12-28 21:36:21 |
| Pricing details (help) | https://help.lob.com/print-and-mail/ready-to-get-started/pricing-details | dateModified 2026-12-03 22:21 IST | 2026-12-28 21:37:13 |
| Letter design template linked from the API docs (`file` field) | https://s3-us-west-2.amazonaws.com/public.lob.com/assets/templates/letter_template.pdf | PDF ModDate 2023-06-21 | 2026-12-28 21:37:16 |
| Updated letter design template linked from the help "Letters" page | https://s3.us-west-2.amazonaws.com/public.lob.com/assets/letter_template_updated+4_25.pdf | PDF date 2025-04-15 | 2026-12-28 21:38:19 |
| Certified letter design template | https://s3-us-west-2.amazonaws.com/public.lob.com/assets/templates/letter_certified_template.pdf | PDF date 2019-03-05 | 2026-12-28 21:40:37 |
| Letters design specs (help) | https://help.lob.com/print-and-mail/designing-mail/mail-piece-design-specs/letters | dateModified 2026-12-08 21:13 IST | 2026-12-28 21:37:31 |
| Managing mail settings (help) | https://help.lob.com/print-and-mail/building-a-mail-strategy/managing-mail-settings | dateModified 2026-11-20 18:48 IST | 2026-12-28 21:37:33 |
| Certified or Registered Mail (help) | https://help.lob.com/print-and-mail/building-a-mail-strategy/mailing-classes-and-postage/certified-mail-or-registered-mail | dateModified 2025-09-17 19:22 IST | 2026-12-28 21:37:35 |
| Cancel a letter (help) | https://help.lob.com/print-and-mail/send-mail/cancel-a-letter-postcard-or-campaign | dateModified 2026-12-03 23:18 IST | 2026-12-28 21:37:37 |
| API keys (help) | https://help.lob.com/account-management/api-keys | dateModified 2026-11-20 01:32 IST | 2026-12-28 21:37:39 |
| Tracking your mail (help) | https://help.lob.com/print-and-mail/getting-data-and-results/tracking-your-mail | dateModified 2026-12-03 21:23 IST | 2026-12-28 21:37:42 |
| Override cancellation window (help) | https://help.lob.com/developer-docs/use-case-guides/override-cancellation-window | dateModified 2026-11-20 21:26 IST | 2026-12-28 21:37:46 |
| Using webhooks (help) | https://help.lob.com/print-and-mail/getting-data-and-results/using-webhooks | dateModified 2026-11-20 21:06 IST | 2026-12-28 21:40:22 |
| Letter envelopes (help) | https://help.lob.com/print-and-mail/designing-mail/mail-piece-design-specs/letter-envelopes | dateModified 2025-12-30 22:17 IST | 2026-12-28 21:40:27 |
| Letter renders an extra page (help) | https://help.lob.com/print-and-mail/designing-mail/creative-formatting/template-proof-wont-generate-or-letter-renders-an-extra-page | dateModified 2026-11-20 20:15 IST | 2026-12-28 21:40:29 |

The OpenAPI spec is published inside https://docs.lob.com/ itself (embedded JSON, version 1.22.0). No separate public spec file link was needed. All field lists below come from that embedded spec. [read by you]

### 1.1 Create a letter: `POST /v1/letters` (operation `letter_create`)
Source: https://docs.lob.com/ (embedded spec 1.22.0), opened 2026-12-28 21:36:19 IST. [read by you]

Request body content types accepted: `application/json`, `application/x-www-form-urlencoded`, `multipart/form-data`. The body is required.
**Required body fields (5):** `to`, `from`, `file`, `color`, `use_type`.

Parameters outside the body:
- Header `Idempotency-Key` (optional, string, max 256).
- Query `idempotency_key` (optional, string, max 256). "If multiple idempotency keys are provided, the request will fail."
- Header `Lob-Version` (optional). "Specifically for letters, if this header is set to `2024-01-01` and above, the `size` property is automatically included with the default value of `us_letter`."

Every request body field (23):

| # | Field | Type | Allowed values / default | Official description (verbatim, shortened only where marked …) |
|---|---|---|---|---|
| 1 | `to` **(required)** | address ID string (`adr_…`) or address object | | "Must either be an address ID or an inline object with correct address parameters. If an object is used, an address will be created, corrected, and standardized for free whenever possible using our US Address Verification engine (if it is a US address)…" |
| 2 | `from` **(required)** | address ID string or address object | | "Must either be an address ID or an inline object with correct address parameters. Must be a US address unless using a `custom_envelope`. All addresses will be standardized into uppercase without being modified by verification." |
| 3 | `file` **(required)** | string (one of 4 forms) | | HTML string "of under 10,000 characters"; or template ID `tmpl_…`; or remote URL, "Remote URLs have a 5 MB file size limit and must be downloaded within 40 seconds."; or a local file path (multipart upload). "All pages of a supplied PDF file must be sized at 8.5\"x11\"…" |
| 4 | `color` **(required)** | boolean | default `false` | "Set this key to `true` if you would like to print in color. Set to `false` if you would like to print in black and white." |
| 5 | `use_type` **(required)** | string | `marketing`, `operational`, `null` | "The use type for each mailpiece. Can be one of marketing, operational, or null. Null use_type is only allowed if an account default use_type is selected in Account Settings." |
| 6 | `description` | string, nullable, max 255 | | "An internal description that identifies this resource. Must be no longer than 255 characters." |
| 7 | `metadata` | object | | "…Must be an object with up to 20 key-value pairs. Keys must be at most 40 characters and values must be at most 500 characters…" |
| 8 | `mail_type` | string | `usps_first_class` (default), `usps_standard` | "A string designating the mail postage type… `usps_standard` - a cheaper option which is less predictable and takes longer to deliver." |
| 9 | `merge_variables` | object, nullable | | "You can input a merge variable payload object to your template or QR code redirect URLs to render dynamic content… The max length of the object is 25,000 characters." |
| 10 | `send_date` | date-time or date | | "A timestamp in ISO 8601 format which specifies a date after the current time and up to 180 days in the future to send the letter off for production. Setting a send date overrides the default cancellation window applied to the mailpiece. Until the `send_date` has passed, the mailpiece can be canceled." |
| 11 | `print_speed` | string, nullable | `core` (default) | "A string designating the mail speed type: `core` - 2 production business days" |
| 12 | `extra_service` | string, nullable | `certified`, `certified_return_receipt`, `registered`, `null` (default `null`) | "Add an extra service to your letter. Can only be non-`null` if `mail_type` isn't `usps_standard`… Not available for `us_legal` letter size." |
| 13 | `cards` | array, nullable | | "A single-element array containing an existing card id in a string format… Not available for `us_legal` letter size." |
| 14 | `double_sided` | boolean | default `true` | "Set this attribute to `true` for double sided printing, or `false` for for single sided printing. Defaults to `true`." |
| 15 | `address_placement` | string | `top_first_page` (default), `insert_blank_page`, `bottom_first_page_center`, `bottom_first_page` | see 1.2 |
| 16 | `return_envelope` | boolean, or string for custom return envelopes | default `false` | "Indicates if a return envelope is requested for the letter… To include a return envelope with your letter, set to `true` and specify the `perforated_page`." |
| 17 | `perforated_page` | integer, nullable | ≥ 1 | "Required if `return_envelope` is `true`. The number of the page that should be perforated for use with the return envelope… The blank page added by `address_placement=insert_blank_page` will be ignored when considering the perforated page number." |
| 18 | `custom_envelope` | string (`env_…`), nullable | | "Accepts an envelope ID for any customized envelope with available inventory… This feature is exclusive to certain customers." |
| 19 | `billing_group_id` | string | | "An optional string with the billing group ID to tag your usage with. Is used for billing purposes. Requires special activation to use." |
| 20 | `qr_code` | object | required inside: `position`, `redirect_url`, `width` | "Customize and place a QR code on the creative at the required position." Other keys: `top`, `right`, `left`, `bottom`, `pages`, `logo`, `style`. |
| 21 | `service_request_number` | string, nullable | | "The service request number (SR#) of an approved USPS promotion… This must be a **top-level** field… A misplaced `service_request_number` is silently ignored…" |
| 22 | `fsc` | boolean | default `false` | "This is in beta… Not available for `A4` and `us_legal` letter size." |
| 23 | `size` | string | `us_letter` (default), `us_legal` | "Specifies the size of the letter… attempting to include the `size` property in the request with the `Lob-Version` header predating to `2024-01-01` will result in an error." |

Inline address object fields (for `to` and `from`): US address requires `address_line1`, `address_city`, `address_state`, `address_zip`; international requires `address_line1`, `address_country`. Either `name` or `company` is required. Optional: `address_line2`, `description`, `phone`, `email`, `metadata`. Limits: `address_line1`/`address_line2` max 64; `name`/`company` max 40. [read by you]

Note for our code: `double_sided` defaults to `true`. A one-page letter sent double-sided stays one sheet, but see 1.6 for odd page counts.

### 1.2 `address_placement` allowed values
Spec 1.22.0, https://docs.lob.com/, opened 21:36:19 IST. [read by you] Verbatim:
> "Specifies the location of the address information that will show through the double-window envelope… Some values are exclusive to certain customers. Upgrade to the appropriate Print & Mail Edition to gain access.
> * `top_first_page` - (default) print address information at the top of your provided first page
> * `insert_blank_page` - insert a blank address page at the beginning of your file (you will be charged for the extra page)
> * `bottom_first_page_center` - **(exclusive, deprecation planned within a few months)** print address information at the bottom center of your provided first page
> * `bottom_first_page` - **(exclusive)** print address information at the bottom of your provided first page"

Help "Letters" page (modified 2026-12-08), opened 21:37:31 IST. [read by you]: "Options are `top_first_page` and `insert_blank_page`." (The help page lists only the two non-exclusive values.)

### 1.3 `extra_service` allowed values
Spec 1.22.0, opened 21:36:19 IST. [read by you] Enum: `certified`, `certified_return_receipt`, `registered`, `null`. Verbatim:
> "* `certified` - track and confirm delivery for domestic destinations. An extra sheet (1 PDF page single-sided or 2 PDF pages double-sided) is added to the beginning of your letter for address and barcode information… You will not be charged for this extra sheet.
> * `certified_return_receipt` - request an electronic copy of the recipient's signature to prove delivery of your certified letter
> * `registered` - provides tracking and confirmation for international addresses
> Not available for `us_legal` letter size."
Also: "Can only be non-`null` if `mail_type` isn't `usps_standard`."
(The response schema lists the enum as `certified`, `certified_return_receipt` only.)

### 1.4 Where text may not be printed when the address goes on the first page (`top_first_page`)
Template linked from the API docs, https://s3-us-west-2.amazonaws.com/public.lob.com/assets/templates/letter_template.pdf (PDF ModDate 2023-06-21), opened 21:37:16 IST. [read by you] Verbatim:
> "The red area represents a white box which will be printed on top of all artwork to hold address and barcode information. Any content provided underneath this area will be covered. It is 3.15in w x 2in h, placed 0.6in from the left edge and 0.84in from the top edge."
> "The blue areas represents the area which will be visible through the #10 double window envelope. The top box is 3.25in w x 0.875in h, placed 0.63in from the left edge and 0.5in from the top edge. The bottom box is 4in w x 1in h, placed 0.63in from the left edge and 1.71in from the top edge"
> "8.4375" x 10.9375" Safe Zone — All text and important information should be within this area (1/32" margin on all sides)"
> "There should be a white box printed below the barcode (area marked in red). This is to ensure the readability of the 2d barcode. The white box is .5in x .5in placed 0.087" from the left and bottom edges of the page. The 2d barcode is 0.2" x 0.2", centered inside the white box. The serial number should not surpass 2.25" from the bottom of the page."

Updated template linked from the help page, https://s3.us-west-2.amazonaws.com/public.lob.com/assets/letter_template_updated+4_25.pdf (PDF date 2025-04-15), opened 21:38:19 IST. [read by you] The red address box and the blue window boxes have the same dimensions and positions as above. The safe zone changed:
> "8.375" x 10.875" Safe Zone — All text and design must be 1/16" from all sides. Standard letters do not bleed and require 1/16" clear space on all sides."

Computed from those stated numbers (not printed on the template): the red no-print box runs from 0.6" to 3.75" from the left edge, and from 0.84" to 2.84" from the top edge. The lower blue window (recipient address) runs from 1.71" to 2.71" from the top.

Help "Letters" page, opened 21:37:31 IST. [read by you]:
> "Lob standard letters cannot accommodate letters that bleed or print edge-to-edge. All text and design must be 1/16" from all sides leaving the required 1/16" clear space on all sides."
> "Letters may shift slightly within their envelope during transit. As such, we do not recommend putting any sensitive content close to the window area."
> "Your logo should be entirely within the blue box of the letter template, with no overlap of the red box, in order to print appropriately."
> On the small code at the bottom: "Typically, this appears on the lower corner of letters (as noted on our templates), though some print partners may place it in the address block area"

Certified letters: the API says certified mail adds "An extra sheet (1 PDF page single-sided or 2 PDF pages double-sided) … to the beginning of your letter for address and barcode information." The certified template (https://s3-us-west-2.amazonaws.com/public.lob.com/assets/templates/letter_certified_template.pdf, opened 21:40:37 IST) shows only: "The blue area represents the approximate area which will be visible through the certified envelope window." It gives no inch measurements. [read by you]

### 1.5 Idempotency-Key
https://docs.lob.com/, section "Idempotent Requests", spec 1.22.0, opened 21:36:19 IST. [read by you] Verbatim:
> "To perform an idempotent POST request to one of the mailpiece product endpoints, provide an additional Idempotency-Key header or an idempotency_key query parameter to the request. If multiple idempotency keys are provided, the request will fail… Idempotency keys are intended to prevent issues over a short periods of time, therefore keys expire after 24 hours. Keys are unique by mode (Test vs. Live) as well as by resource (postcard vs. letter, etc.)."
> "When a request is sent with an idempotency key for an already created resource, the response object for the existing resource will be returned."

Help "Managing mail settings", opened 21:37:33 IST. [read by you]:
> "This key will expire after 24 hours, meaning if you resend the same request with the same Idempotency Key after 24 hours, a second resource will be created."

**Answer:** 24 hours. It can be sent as the `Idempotency-Key` header or the `idempotency_key` query parameter, but not both. A retry within 24 hours returns the existing letter; after 24 hours the same key creates a second letter.

### 1.6 Test key (`test_…`)
https://docs.lob.com/, "Test and Live Environments", opened 21:36:19 IST. [read by you]:
> "You're not charged any fees in the test environment…"
> "Requests made in the test environment always validate request arguments, simulate live environment behavior, and enforce rate limits. They never print, mail nor, for verification services, verify addresses."
> "test API keys are always prefixed with test_ and production API keys with live_."

Help "API keys", opened 21:37:39 IST. [read by you]:
> "When you send a request in test mode, a digital proof and thumbnails will be rendered, but the mail piece will not actually be printed and mailed. PDF proofs and thumbnail images of your mail-pieces are returned in the API response…"
> "without incurring any charges."

Response fields, spec 1.22.0. [read by you]: `tracking_number`: "Dummy tracking numbers are created in test mode." `tracking_events`: "Not populated in test mode."
Help "Tracking your mail", opened 21:37:42 IST. [read by you]: "Note that any mail pieces sent in the Test Environment will not receive tracking events."
Help "Using webhooks", opened 21:40:22 IST. [read by you]: "Events and webhooks exist in both environments. Test webhooks fire on events from your Test API key…" and "Tracking events only happen in Live, so you can't subscribe to them in Test. To debug them, send a mock event from the Debugger."

**Answer:** a test key validates the request and renders a PDF proof (`url`) and thumbnails, but never prints or mails and is never charged. Tracking events are not produced in test mode; dummy tracking numbers are.

### 1.7 Certified mail tracking number, and when it is available
Spec 1.22.0, letter response field `tracking_number`, opened 21:36:19 IST. [read by you]:
> "The tracking number will be here immediately upon creation. Dummy tracking numbers are created in test mode."
The example letter response in the spec has `"extra_service": null` and `"tracking_number": null`. [read by you]

Help "Certified Mail or Registered Mail", opened 21:37:35 IST. [read by you]:
> "When you make a request for Certified Mail you will immediately receive a carrier tracking number (retrievable via your Lob dashboard), which can be used to track the mail via the carrier's website, or you can choose to track the mail via the scan events within your Lob dashboard."

Help "Tracking your mail", opened 21:37:42 IST. [read by you]:
> "If you decide to send Certified Mail through Lob, you will receive a carrier tracking number and tracking link retrievable via your Lob dashboard, which can be used to track the mail piece via USPS's website. You can also track the mail via scan events within your Lob dashboard. Sometimes certified mail tracking will be available immediately, or as late as 3 days after sending the mail piece."
> "Additionally, each U.S. mail piece is printed with a unique Intelligent Mail Barcode (IMb), similar to a package tracking number."

Webhook event names for certified letters (spec `letter_types` enum). [read by you]: `letter.certified.mailed`, `letter.certified.in_transit`, `letter.certified.in_local_area`, `letter.certified.processed_for_delivery`, `letter.certified.re-routed`, `letter.certified.returned_to_sender`, `letter.certified.delivered`, `letter.certified.pickup_available`, `letter.certified.issue`. Also `letter.created`, `letter.rendered_pdf`, `letter.deleted`, and others.

**Answer:** the field is `tracking_number` in the letter object. Lob calls it a "carrier tracking number". The API docs and the certified help page say it is there immediately on creation; the tracking help page says it is sometimes immediate and sometimes "as late as 3 days after sending". Code should handle `tracking_number` being empty at first and read it again later with `GET /v1/letters/{ltr_id}`. No page says the tracking number itself arrives by webhook; webhooks carry the certified tracking events.

### 1.8 How to cancel a letter
Spec 1.22.0, `DELETE /v1/letters/{ltr_id}` (operation `letter_cancel`), opened 21:36:19 IST. [read by you]:
> "Completely removes a letter from production. This can only be done if the letter has a `send_date` and the `send_date` has not yet passed. If the letter is successfully canceled, you will not be charged for it… Scheduling and cancellation is a premium feature. Upgrade to the appropriate Print & Mail Edition to gain access."
Success response fields: `id`, `deleted` ("Only returned if the resource has been successfully deleted."). Example: `curl -X DELETE https://api.lob.com/v1/letters/ltr_…`.

Cancellation window, **conflict between Lob's own pages**:
- API docs, "Cancellation Windows", opened 21:36:19 IST [read by you]: "By default, all new accounts have a 5 minute cancellation window for postcards, self mailers, letters, and checks. Within that timeframe, you can cancel mailings from production, free of charge. Once the window has passed for a postcard, self mailer, letter, or check, the mailing is no longer cancelable."
- Help "Managing mail settings" (modified 2026-11-20), opened 21:37:33 IST [read by you]: "By default, all new accounts have a 4-hour cancellation window for any single mail piece that is created."
- Help "Cancel a letter, postcard, or campaign" (modified 2026-12-03), opened 21:37:37 IST [read by you]: "**Default:** new accounts have a 4-hour cancellation window, starting when each mail piece is created." and "on the Growth edition and above, you can set a window for each mail format, from 0 minutes to 3 days".
- Help "Override cancellation window" (modified 2026-11-20), opened 21:37:46 IST [read by you]: "By default, new accounts have a 4-hour cancellation window."

After the window, help "Cancel a letter" [read by you]: "Once the window closes, the mail is with our print partner. You can't cancel it from the dashboard or the API, and Lob can't stop it either. It's billed as usual."
Scheduled mail: "if you set a send date (up to 180 days out), you can cancel until that date, and the window doesn't apply. Scheduling is available on Enterprise plans only". [read by you]

The string `completely_canceled` does not appear anywhere in the Lob API docs page or the embedded spec. [read by you]

**Answer:** `DELETE https://api.lob.com/v1/letters/{ltr_id}`; success returns `"deleted": true`. Safe assumption for code: plan on the shorter 5-minute default from the API docs until the real window is seen on our own account. After the window the letter cannot be canceled and is billed.

### 1.9 Pricing with no monthly fee (Developer plan)
https://www.lob.com/pricing, opened 21:36:21 IST. [read by you]: "Developer — Access core features and start sending fast — Up to 6,000 mailings — 1 user — Standard print & mail rates — Starting at $0/ month". FAQ: "except on the Developer plan, which has no subscription fee". Letters "Starting at $0.834/piece" (Developer).
Help "Pricing details" (modified 2026-12-03), opened 21:37:13 IST. [read by you] Developer column, letters table ("Prices are inclusive of print, postage and envelopes (where applicable)."):

| Item | Developer |
|---|---|
| Monthly subscription | "-" |
| Black & White Letter, First Class | **$1.066** |
| Color Letter, First Class | $1.226 |
| Black & White Letter, Standard Class | $0.834 |
| Color Letter, Standard Class | $0.994 |
| Black & White Additional Page (pdf page) | **$0.101** |
| Color Additional Page (pdf page) | $0.201 |
| Letter over 6 sheet fee* | $2.495 |
| Certified Mail (1st class only) | **$6.950** |
| Electronic Return Receipt | **$2.910** |
| Certified Mail With Electronic Return Receipt | **$9.860** |
| Registered Mail (1st class only) | $24.500 |

Footnote: "* Extra postage fees for 8.5x11 letters over 6 sheets (6 pages single-sided, or 12 pages double-sided)…"

Answers:
- 1 black and white page, First Class: **$1.066** (Developer). The "$0.834" on the pricing page is the Standard Class black and white price.
- Certified mail: **$6.950** on top (listed as "Certified Mail (1st class only)"). Estimate: $1.066 + $6.950 = $8.016 for a one-page black and white certified letter, before any extra pages.
- Electronic return receipt: **$2.910**; the combined line "Certified Mail With Electronic Return Receipt" is **$9.860** (= 6.950 + 2.910). The API value is `certified_return_receipt`: "request an electronic copy of the recipient's signature to prove delivery of your certified letter". Help certified page: "An Electronic Return Receipt is available to the sender as a USPS add-on to Certified Mail."
- Each extra page: **$0.101** black and white, **$0.201** color (Developer), priced per "pdf page". No separate simplex and duplex prices are listed. Help "Letters": "Lob charges based on the length of a letter in PDF pages, while the length of a letter in sheets is used to determine what envelope a letter uses."
- Over 6 sheets: extra $2.495.

### 1.10 Page limit and file size
Spec 1.22.0, `file` field, opened 21:36:19 IST. [read by you]:
> "For domestic destinations, the file limit is 60 pages single-sided or 120 pages double-sided. For international destinations, the file limit is 6 pages single-sided or 12 pages double-sided. PDFs that surpass the file limit will error, while HTML that renders more pages than the file limit will be trimmed."
> "Any letters over 6 pages single-sided or 12 pages double-sided will be placed in a flat envelope instead of the standard double window envelope."
> "All pages of a supplied PDF file must be sized at 8.5\"x11\""
> Remote URL: "Remote URLs have a 5 MB file size limit and must be downloaded within 40 seconds."
Help "PDF preflight checklist", opened 21:37:48 IST [read by you]: "File size under 5MB".
No separate page limit for certified mail is stated in the API docs. Help "Letter envelopes", opened 21:40:27 IST [read by you]: the certified #10 envelope "Fits up to 6 sheets of tri-folded 8.5 x 11" paper / 12 duplexed pages". The API `extra_service` text links a flat-envelope template "used for letters over 6 pages single-sided or 12 pages double-sided", so certified letters over 6 sheets appear to be allowed, but no certified maximum is stated.

### 1.11 `insert_blank_page` (customer's own PDF)
Spec 1.22.0 [read by you]: "`insert_blank_page` - insert a blank address page at the beginning of your file (you will be charged for the extra page)".
Help "Letters", opened 21:37:31 IST [read by you]:
> "If you pass `address_placement = insert_blank_page`, a blank address page will be inserted at the beginning of your file where we will print the address information to show through our standard double-windowed envelope."
> "If a blank address page is inserted, note that you *will* be charged for the extra page."
Help "Letter renders an extra page", opened 21:40:29 IST [read by you]:
> "With address placement set to insert_blank_page, Lob adds a page at the start of your letter for the recipient's address. You're charged for that page."
> "Letters sent through the API are double-sided unless you set double_sided to false. When a double-sided letter has an odd number of pages (3, 5, 7 and so on), Lob adds a blank page at the end so the last sheet has a back. You aren't charged for that blank page."
> "A 2-page letter with an inserted address page has 3 pages. Printed double-sided, the PDF has 4: the address page, your 2 pages, and a blank back."
Spec, `perforated_page` [read by you]: "The blank page added by `address_placement=insert_blank_page` will be ignored when considering the perforated page number."

**Answer:** `insert_blank_page` puts a blank sheet in front with the addresses printed on it; the customer's own pages are not covered. It is charged as one extra page, i.e. the "Additional Page" price: **$0.101** black and white or **$0.201** color on Developer. No separate fee is listed. Whether the inserted page counts toward the 60/120 page limit is **not stated** on the pages read. Certified mail adds its own extra sheet, which is "not charged"; how that combines with `insert_blank_page` is not stated.

Estimate for a customer's own PDF, black and white, First Class, Developer: 1-page PDF + inserted address page = $1.066 + $0.101 = $1.167 regular; certified adds $6.950.

---

## Point 2: Terms of Service and eligibility

### Lob
Sources, all [read by you]:
- https://www.lob.com/terms — "Last Updated: August 14, 2026" — opened 2026-12-28 21:38:21 IST.
- https://www.lob.com/service-specific-terms — "Last Updated: December 16, 2026" — opened 21:38:37 IST.
- https://www.lob.com/aup — "Last Updated: November 5th, 2021" — opened 21:38:39 IST.
- https://help.lob.com/print-and-mail/ready-to-get-started/build-lob-into-your-product — dateModified 2026-11-25 00:30 IST — opened 21:37:44 IST.

**Question A (may a business in Israel open an account?):** Israel is not mentioned. No country list and no US-entity requirement is stated. The relevant clauses:
> Export Control: "Customer acknowledges that the Lob Services, documentation, website, and all related products, information, technology, and software are subject to export control laws and regulations of the United States (including, but not limited to, the US Export Administration Act, sanction regulations from the U.S. Department of Treasury Office of Foreign Assets Control ["OFAC"]), and of other jurisdictions. Customer is responsible for obtaining any required export or import authorizations for use of the Lob Services. Customer represents and warrants that it, its affiliates, and its Authorized Users are not on any U.S. government list of prohibited or restricted parties or located in (or a national of) a country subject to a U.S. government embargo or that has been designated by the U.S. government as a "terrorist supporting" country. Customer must not access or use the Lob Service in violation of any U.S. export embargo, prohibition or restriction." (Terms, last updated August 14, 2026)
> ACH Payment Terms: "If you choose to use a bank account as your payment method, you will be able to pay the fees due for your use of our Services by using any valid automated clearing house ("ACH") enabled bank account at a United States-based financial institution." (Terms)

**Stated:** barred only for parties on US restricted lists or located in / nationals of embargoed or "terrorist supporting" countries. **Not stated:** anything about Israel, or a requirement to be a US business. ACH needs a US bank; the terms do not say a card must be US-issued. Help "Build Lob into your product": "Credit card payments are usually available right away and include a 3% processing charge."

**Question B (may it send letters for its own customers?):**
> Terms, General Restrictions: "Customer must not (and must not allow any third party to): rent, lease, copy, transfer, resell, sublicense, lease, time-share, or otherwise provide access to the Lob Service to a third party (except Authorized Users or as permitted under the Service Specific Terms); incorporate the Lob Service (or any portion of such) with, or use it with or to provide, any site, product, or service, other than on Cust. mer Applications and as specifically permitted herein;" (the "Cust. mer" typo is on Lob's page)
> Terms, definitions: "Lob also provides application programming interfaces that allows customers to write and execute software applications or websites (the "Customer Applications") that interface with the Lob Services using the APIs."
> Service-Specific Terms, APIs section 5: "except as authorized by Lob in writing, incorporate, use, distribute, or provide the Lob API, including any portion thereof, with any website, product, service, or other similar offering; or (J) access or use the Lob API for any purpose other than to use Lob's products and services, including, without limitation, to rent, lease, copy, resell, time-share, or otherwise provide access to the Lob API to any third party other than authorized users as expressly permitted under the Agreement."
> Service-Specific Terms: "Customer represents and warrants to Lob that (A) all Customer website(s), product(s), service(s), or other similar offering(s) that access and/or use the Lob API comply with all applicable data protection laws…; (B) Customer has made all disclosures and obtained all authorizations necessary…; and (C) users of all Customer website(s), product(s), service(s), or other similar offering(s) that access and/or use the Lob API have agreed to terms and conditions substantively the same as those contained herein."
> Service-Specific Terms: "Customer (and, if applicable, Customer's end user) must not use Lob products and services to send mailpieces to recipients unless and until Customer (and, if applicable, Customer's end user) has all necessary and required authorizations to do so."
> AUP: "…and any user of any software application or service made available by Customer that interfaces with the Services to Customer's end users ("End Users")… Customer is responsible for its End Users' compliance with this AUP."
> Help "Build Lob into your product": "This guide is for Lob, Built In: software platforms that send letters, postcards or checks for their own customers." and "One Lob account for your platform. You send all mail with your own API keys and tag each piece with your customer's ID. Lob sends you one invoice, and you bill your customers. This works best when your customers never log in to Lob."

**Reading:** Lob's terms forbid reselling or handing over access to Lob, but they define "Customer Applications" as the customer's own websites that use the API, and Lob's help center describes platforms sending mail for their own customers from one Lob account. Condition stated: our end users must agree to terms "substantively the same" as Lob's. The phrase "except as authorized by Lob in writing" in section 5 is a caveat; written authorization was not found on the public pages.

### PostGrid
Sources, all [read by you]:
- https://www.postgrid.com/legal/terms-of-service/ — "Effective Date: April 1, 2026", "Last Updated: December 23, 2026" — opened 2026-12-28 21:38:53 IST.
- https://www.postgrid.com/legal/print-mail-product-terms/ — Effective April 1, 2026, Last Updated December 23, 2026 — opened 21:39:29 IST.
- https://www.postgrid.com/legal/acceptable-use-policy/ — "Last updated: April 1, 2026" — opened 21:39:32 IST.

**Question A:** Israel is not mentioned; no country restriction is stated.
> "2.1 Eligibility — You may use the Services only if you: are at least 18 years old; have legal capacity to enter into a contract; and are not barred from using the Services under applicable law."
> "16.1 Governing Law & Venue — These Terms are governed by the laws of the State of Delaware…"
**Stated:** age, capacity, not barred by law. **Not stated:** Israel or any country list.

**Question B:**
> "4.1 License — PostGrid grants you a non-exclusive, non-transferable, revocable license to access and use the Services for your internal business purposes during your Subscription Term."
> "4.2 Restrictions — You must not (and must not authorize others to): … share, resell, sublicense, or otherwise provide access to the Services to any third party, except to your employees and individual contractors who require access solely for your internal business purposes and who are bound by confidentiality and use restrictions no less protective than these Terms;"
**Reading:** PostGrid limits use to "internal business purposes" and bars giving access to third parties. The pages read do not say whether sending letters ordered by our own customers through our own account counts as "internal business purposes". Not stated either way; would need PostGrid's written answer.

### Click2Mail
Sources, all [read by you]:
- https://click2mail.com/terms — "Effective Date February 20, 2026" — opened 2026-12-28 21:39:01 IST.
- https://click2mail.com/terms-of-service — no effective date shown — opened 21:38:59 IST.
- https://developers.click2mail.com/docs/getting-access-to-the-api — page "Updated over 1 year ago"; metadata modified 2025-05-28 — opened 21:40:04 IST.
- https://developers.click2mail.com/llms.txt — **HTTP 403**, a Cloudflare page "You are unable to access click2mail.com" — opened 21:39:51 IST — marked **"closed"**, not retried.

**Question A:** Israel is not mentioned.
> "User Eligibility — This Service is available only to persons over the age of 18 who can form legally binding agreement(s) under applicable law. If you do not qualify, you are not permitted to use the Service or order products or services from Click2Mail. We may refuse any or all of our services to anyone at any time, in our sole discretion." (click2mail.com/terms)
> "Users located outside of the United States can add their non-US address at registration but due to postal regulations, a domestic return address must be used on mailings. Click2Mail may provide a post office box address at the time of mailing." (click2mail.com/terms)
> "Click2Mail and the Site are based in the United States. The United States and certain other jurisdictions control the export of products and information. You agree to comply with all such applicable restrictions and not to export or re-export any software or information to countries or persons prohibited under the United States or other applicable export control laws or regulations." (click2mail.com/terms-of-service)
**Stated:** users outside the US are expected and may register a non-US address; mailings need a US return address. **Not stated:** Israel specifically.

**Question B:**
> "License — Click2Mail grants you a non-exclusive, non-sublicensable, revocable, non-transferable, limited right to access the Service and use it to create, print and have placed in the United States Mail or with other delivery providers, based upon the intended destination, of printed materials ("Printed Material") in accordance with the terms of this Agreement." (click2mail.com/terms)
> "You are solely responsible for and assume all liability arising from all use of the Service, including but not limited to Printed Materials, by you or anyone using your account."
**Reading:** the license is "non-sublicensable". Nothing on the pages read permits or forbids sending letters for one's own customers. Not stated.

---

## Closed pages
- https://developers.click2mail.com/llms.txt — HTTP 403 Cloudflare "You are unable to access" — 2026-12-28 21:39:51 IST — "closed", not retried. The developer pages themselves opened normally.
- No other page was closed. No HTTP 429.

## Key numbered URLs for Checker
1. https://docs.lob.com/ — letter fields, address_placement, extra_service, idempotency 24h, test environment, tracking_number, cancel endpoint, 5-minute window, page limits (spec 1.22.0)
2. https://s3-us-west-2.amazonaws.com/public.lob.com/assets/templates/letter_template.pdf — red address box 3.15in x 2in at 0.6in / 0.84in
3. https://s3.us-west-2.amazonaws.com/public.lob.com/assets/letter_template_updated+4_25.pdf — same address box; safe zone 1/16in
4. https://help.lob.com/print-and-mail/designing-mail/mail-piece-design-specs/letters — insert_blank_page charged extra page; 1/16in clear space
5. https://help.lob.com/print-and-mail/building-a-mail-strategy/managing-mail-settings — idempotency key expires after 24 hours; 4-hour window
6. https://help.lob.com/account-management/api-keys — test key: proof and thumbnails, not printed or mailed, no charges
7. https://help.lob.com/print-and-mail/building-a-mail-strategy/mailing-classes-and-postage/certified-mail-or-registered-mail — certified tracking number immediately; electronic return receipt
8. https://help.lob.com/print-and-mail/getting-data-and-results/tracking-your-mail — certified tracking "immediately, or as late as 3 days"; no tracking events in test
9. https://help.lob.com/print-and-mail/send-mail/cancel-a-letter-postcard-or-campaign — DELETE, 4-hour default, after window billed as usual
10. https://help.lob.com/developer-docs/use-case-guides/override-cancellation-window — 4-hour default; send_date Enterprise only
11. https://help.lob.com/print-and-mail/getting-data-and-results/using-webhooks — tracking events only in Live
12. https://www.lob.com/pricing — Developer "Starting at $0/ month"
13. https://help.lob.com/print-and-mail/ready-to-get-started/pricing-details — $1.066, $0.101, $6.950, $2.910, $9.860
14. https://help.lob.com/print-and-mail/designing-mail/creative-formatting/template-proof-wont-generate-or-letter-renders-an-extra-page — inserted address page charged; odd double-sided page not charged
15. https://help.lob.com/print-and-mail/designing-mail/mail-piece-design-specs/letter-envelopes — certified envelope fits up to 6 sheets
16. https://www.lob.com/terms — export/OFAC clause; resale restriction; ACH US bank
17. https://www.lob.com/service-specific-terms — API section 5; end users must accept same terms
18. https://www.lob.com/aup — End Users definition
19. https://help.lob.com/print-and-mail/ready-to-get-started/build-lob-into-your-product — platforms sending for their own customers
20. https://www.postgrid.com/legal/terms-of-service/ — eligibility 2.1; license 4.1; restrictions 4.2
21. https://click2mail.com/terms — Effective February 20, 2026; eligibility; non-US address; non-sublicensable license
22. https://click2mail.com/terms-of-service — export clause
23. https://developers.click2mail.com/docs/getting-access-to-the-api — business account for API

---

## Checker verification (Risk & Review, Points 1 and 2)

Checked 2026-12-28, 21:46–21:47 Israel time (IST), signed out, read-only (`curl -sS -L`, `pdftotext` for PDFs, `.md` copies for Lob Help Center, per-host ~2s pause, 0 HTTP 429s, no bot-check bypass).

**Result: 22 of 23 key URLs `"confirmed"`, 1 `"could not open"` (`postgrid.com/legal/terms-of-service/`, HTTP 520, not bypassed).**

1. `https://docs.lob.com/` — **confirmed** (`21:46:06` & `21:46:49 IST`): embedded spec `1.22.0`, `top_first_page`, `insert_blank_page`, `certified_return_receipt`, `Idempotency-Key` (`24 hours`), `DELETE /v1/letters/{ltr_id}`, *"all new accounts have a 5 minute cancellation window"*, `tracking_number`, `60`/`120` page limits.
2. `https://s3-us-west-2.amazonaws.com/public.lob.com/assets/templates/letter_template.pdf` — **confirmed** (`21:46:07 IST`): `3.15` x `2in` address box at `0.6` / `0.84`.
3. `https://s3.us-west-2.amazonaws.com/public.lob.com/assets/letter_template_updated+4_25.pdf` — **confirmed** (`21:46:08 IST`): `3.15` / `0.6` / `0.84` address box and `1/16` safe zone.
4. `https://help.lob.com/print-and-mail/designing-mail/mail-piece-design-specs/letters` (`.md`) — **confirmed** (`21:46:08 IST`): `insert_blank_page` and `1/16` clear space.
5. `https://help.lob.com/print-and-mail/building-a-mail-strategy/managing-mail-settings` (`.md`) — **confirmed** (`21:46:11 IST`): `24 hours` idempotency expiry and `4 hours` window.
6. `https://help.lob.com/account-management/api-keys` (`.md`) — **confirmed** (`21:46:13` & `21:46:50 IST`): test keys generate proofs *"without incurring any charges"*.
7. `https://help.lob.com/print-and-mail/building-a-mail-strategy/mailing-classes-and-postage/certified-mail-or-registered-mail` (`.md`) — **confirmed** (`21:46:15 IST`): certified tracking number *"immediately"* and electronic *Return Receipt*.
8. `https://help.lob.com/print-and-mail/getting-data-and-results/tracking-your-mail` (`.md`) — **confirmed** (`21:46:17 IST`): *"3 days"* certified tracking caveat and no tracking events in test.
9. `https://help.lob.com/print-and-mail/send-mail/cancel-a-letter-postcard-or-campaign` (`.md`) — **confirmed** (`21:46:19` & `21:46:50 IST`): `DELETE` endpoint and *"new accounts have a 4-hour cancellation window"*.
10. `https://help.lob.com/developer-docs/use-case-guides/override-cancellation-window` (`.md`) — **confirmed** (`21:46:21` & `21:46:50 IST`): *"By default, new accounts have a 4-hour cancellation window"*, `send_date` / `Enterprise`.
11. `https://help.lob.com/print-and-mail/getting-data-and-results/using-webhooks` (`.md`) — **confirmed** (`21:46:24 IST`): `Live`-only `tracking` webhook events.
12. `https://www.lob.com/pricing` — **confirmed** (`21:46:24 IST`): `Developer` plan `$0`/month.
13. `https://help.lob.com/print-and-mail/ready-to-get-started/pricing-details` (`.md`) — **confirmed** (`21:46:26 IST`): `$1.066`, `$0.101`, `$6.950`, `$2.910`, `$9.860`.
14. `https://help.lob.com/print-and-mail/designing-mail/creative-formatting/template-proof-wont-generate-or-letter-renders-an-extra-page` (`.md`) — **confirmed** (`21:46:28 IST`): *extra page* billing rule.
15. `https://help.lob.com/print-and-mail/designing-mail/mail-piece-design-specs/letter-envelopes` (`.md`) — **confirmed** (`21:46:30 IST`): `Certified` envelope fits up to `6 sheets`.
16. `https://www.lob.com/terms` — **confirmed** (`21:46:30 IST`): *"August 14, 2026"*, `OFAC`, `resell` restriction, ACH *"United States-based financial institution"*, 0 matches for "Israel".
17. `https://www.lob.com/service-specific-terms` — **confirmed** (`21:46:32 IST`): *"December 16, 2026"*, end users must agree to terms *"substantively the same"*.
18. `https://www.lob.com/aup` — **confirmed** (`21:46:34 IST`): *"November 5th, 2021"*, `End Users` definition.
19. `https://help.lob.com/print-and-mail/ready-to-get-started/build-lob-into-your-product` (`.md`) — **confirmed** (`21:46:34 IST`): *"send letters, postcards or checks for their own customers"*, `3%` card charge.
20. `https://www.postgrid.com/legal/terms-of-service/` — **could not open** (`21:46:35` & `21:46:50 IST`): HTTP 520 (17-byte error body); not bypassed.
21. `https://click2mail.com/terms` — **confirmed** (`21:46:35 IST`): *"February 20, 2026"*, *"outside of the United States"* registration allowed, *"non-sublicensable"* license, 0 matches for "Israel".
22. `https://click2mail.com/terms-of-service` — **confirmed** (`21:46:37 IST`): US `export` control clause.
23. `https://developers.click2mail.com/docs/getting-access-to-the-api` — **confirmed** (`21:46:38 IST`): `business` account requirement for `API`.

---

# Work Order 15, Points 3 and 4: PayPal Israel, and the 5 cancellation-letter rivals

Researcher report, 28 Dec 2026, 21:36–21:42 IST. Read-only, signed out, no sign-up, no purchase, $0. Pages opened with plain `curl -sSL`, one page at a time per host with a pause of about 2 s. Raw scratch: `/workspace/wo15-scratch/p34/` (outside any repo).

Tags: `[read by you]` = opened with curl and read directly. `[only seen in a search result]` = seen only in a WebSearch snippet.

## 1. Top-line verdict

**Point 3, PayPal Israel**
- **Access:** `paypal.com` answered curl with HTTP 403 and a DataDome bot-check page, so every `paypal.com/il/...` page is **"closed"**. The official PayPal Israel fee PDFs and the Israel User Agreement are hosted on `www.paypalobjects.com` and opened (HTTP 200). `developer.paypal.com` opened.
- **1. Card without a PayPal account:** **Likely yes, with caveats.** PayPal's developer page "Guest payments supported countries" (last updated 14 Sep 2026) lists **ISRAEL** among the countries where guest payments are available to merchants using Buy Now buttons, Donations or Shopping carts. The guest-payments page says that with "PayPal account optional" on, "your buyers don't need a PayPal account to pay with PayPal." Caveats: both pages sit under `/archive/`; and **Advanced Credit and Debit Card Payments (custom card fields) does not list Israel** among its 37 countries. No page read says anything specific about a US buyer paying an Israeli merchant.
- **2. Fee on a $19.95 sale from the US:** 3.40% domestic + 1.00% extra for a US sender = **4.40% + $0.30 fixed** = **$1.18 fee, $18.77 net in USD**. With 18% VAT: 4.01% + 1.18% = 5.19% + $0.35 = **$1.39 fee, $18.56 net**.
- **3. Withdrawal:** USD **cannot** go to an Israeli bank as USD: "You can only withdraw funds to Israeli bank accounts or Israeli credit cards in Israeli Shekels (ILS)." So the USD is converted to ILS, with a **2.5%** conversion fee on the base rate (2.95% with VAT). Withdrawal to a local bank costs **no fee at 1,000.00 ILS or more**, and **8.00 ILS** below 1,000.00 ILS. After conversion, about **$18.30** of value is left from $19.95 before the withdrawal fee (about $18.02 if VAT applies). No minimum withdrawal amount and no number of days for a bank transfer were found on the pages opened. Risk-based holds, including for new sellers, "generally remain in place for up to 30 days".

**Point 4, rivals**
- **Postbye** (postbye.com): first US letter **$23.99** including tax; certified mail with signed delivery is "an optional extra" whose price is not shown on the pages opened. Each order starts a **3-day free trial of Postbye Plus, then $49.99 every 4 weeks**. Self-reported "4.8 out of 5 from 2,931 reviews" and "24,410 cancellations handled this month". Sitemap: 17,961 unique URLs.
- **CancelStamp** (cancelstamp.com): **$21.95** Certified Mail with Return Receipt, **$19.95** Certified Mail, **$9.95** First-Class; one-time payment. It says it is "a new service" and, on reviews: "Nowhere yet, and we will not invent any." Sitemap: 422 unique URLs. Its trust page names an Israeli operator in Efrat.
- **ByeGym** (byegym.com): **$29** standard, certified mail included; **$45** life-event cancellation. Gyms only. No review count seen. Sitemap: 36 URLs.
- **Docsmit** (docsmit.com): general PDF-to-USPS mail service. Certified **$7.60**, Certified with electronic return receipt **$10.30**, Certified with green card **$12.60**, First Class **$1.04**. Its gym "Instant Cancellation Mailer" is **$14.99**. One testimonial on a gym page; Trustpilot "closed". Sitemap: 16 URLs, dated-looking pages (COVID-19 notice, 2017 price comments).
- **Quit My Gym** (quitmygym.com): **dead / for sale.** It redirects (302, then 301) to an Afternic/GoDaddy "forsale" page, which answered 403 "Access Denied" ("closed"). No price or product could be read.
- **Non-gym gap verdict:** **None of the 6 categories is without a page from all 5 rivals.** Postbye and CancelStamp both have pages for insurance, alarm/home security, storage, dating and warranties. **Timeshare is the thinnest:** CancelStamp has a timeshare rescission template and guide plus Thousand Trails and RCI pages; Postbye has timeshare guides and pages for timeshare companies (Bluegreen, Hilton Grand Vacations, Westgate Resorts, Holiday Inn Club Vacations). Neither has a timeshare category hub. ByeGym, Docsmit and Quit My Gym have no non-gym pages at all.

## 2. Point 3: PayPal Israel

### 3.1 Can a US buyer pay an Israeli business by card without a PayPal account?

- [read by you] `https://www.paypal.com/il/webapps/mpp/merchant-fees`: HTTP 403, DataDome challenge page. **"closed"** for curl. Opened 2026-12-28 21:36:55 IST.
- [read by you] Guest payments supported countries, `https://developer.paypal.com/archive/payments/guest-payments/supported-countries`, "Last updated: September 14, 2026", opened 2026-12-28 21:38:07 IST: "Guest payments are available in these countries to merchants who use: Buy Now buttons Donations Shopping carts". The list includes "ISRAEL" and "UNITED STATES".
- [read by you] Guest payments, `https://developer.paypal.com/archive/payments/guest-payments` (redirected from `https://developer.paypal.com/docs/integration/direct/payments/guest-payments`), "Last updated: September 14, 2026", opened 2026-12-28 21:37:43 IST: "When the account optional feature is turned on, your buyers don't need a PayPal account to pay with PayPal. They use an alternate checkout and have the option to sign up for a PayPal account after making their payment." Also: "This feature is available if you use one of these products in a supported country : Buy Now buttons Donations Shopping carts".
- [read by you] Standalone payment buttons, `https://developer.paypal.com/cards/standalone-payment-button`, "Last updated: November 24, 2026", opened 2026-12-28 21:38:20 IST: "With PayPal's JavaScript SDK v6, you can accept basic card and debit card processing without requiring payers to log in or create a PayPal account." Also: "The code examples on this page use USD and US-based scenarios." The page does not list countries, so it does not confirm Israel.
- [read by you] Advanced Credit and Debit Card Payments, `https://developer.paypal.com/platforms/checkout/advanced` (from `https://developer.paypal.com/docs/checkout/advanced/`), "Last updated: November 30, 2026", opened 2026-12-28 21:37:54 IST: "Expanded Checkout payments are available for 37 countries and 22 currencies." The country table lists AU, AT, BE, BG, CA, CN, CY, CZ, DK, EE, FI, FR, DE, GR, HK, HU, IE, IT, JP, LV, LI, LT, LU, MT, MX, NL, NO, PL, PT, RO, SG, SK, SI, ES, SE, GB, US. **Israel is not listed.** So the branded card-fields product is not shown as available to an Israeli merchant.
- [read by you] `https://developer.paypal.com/docs/checkout/standard/customize/guest-payments/`: HTTP 404, opened 2026-12-28 21:37:26 IST.
- **Answer:** Yes for guest checkout through PayPal's own buttons, if the Israel listing on the archived guest-payments page still applies: Israel is named, and the feature lets buyers pay without an account. Not confirmed for the newer card-fields product, which does not list Israel. A sandbox order (as the letters README plans) is still needed to confirm it for this checkout.

### 3.2 Fee for a $19.95 sale from the US

Source for all quotes in this subsection: PayPal Merchant Fees, Israel, `https://www.paypalobjects.com/marketing/ua/OA/merchant-fees/en-IL-070626.pdf`, "Last Updated: 6, July 2026", opened 2026-12-28 21:37:06 IST. [read by you]

- "Standard rate for receiving domestic commercial transactions ... Commercial Transactions 3.40% + fixed fee 4.01% + fixed fee" (second column = Rate + 18% VAT).
- "Rate for receiving international commercial transactions. The fee for receiving domestic commercial transactions applies plus the additional percentage-based fee for international commercial transactions." "Canada, Europe I, Northern Europe, or U.S. +1.00% +1.18%". "All other countries +2.00% +2.36%".
- "Fixed fee for commercial transactions (based on currency received) ... US dollar 0.30 USD 0.35 USD"; "Israeli new shekel 1.20 ILS 1.42 ILS".
- "International: A transaction occurring when the sender and receiver are registered with or identified by PayPal as residents of different markets."
- Currency conversion: "The transaction exchange rate used for your currency conversion includes a fee applied and retained by us on a base exchange rate to form the rate applicable to your conversion." "2.5% applied on the base exchange rate (to form the transaction exchange rate)"; with VAT "2.95%".

**Fee calculation for $19.95 received in USD from a US buyer**

| Step | Without VAT | With 18% VAT |
|---|---|---|
| Percentage rate | 3.40% + 1.00% = 4.40% | 4.01% + 1.18% = 5.19% |
| Percentage part of $19.95 | 19.95 × 0.044 = $0.8778 → $0.88 | 19.95 × 0.0519 = $1.0354 → $1.04 |
| Fixed fee (USD received) | $0.30 | $0.35 |
| **Total PayPal fee** | **$1.18** | **$1.39** |
| **Net in USD balance** | **$18.77** | **$18.56** |
| Conversion to ILS for an Israeli bank (2.5% / 2.95%) | 18.7722 × 0.025 = $0.47 of value | 18.5646 × 0.0295 = $0.55 of value |
| **Value left after conversion, before withdrawal fee** | **about $18.30** (× the base USD→ILS rate) | **about $18.02** (× the base USD→ILS rate) |
| Withdrawal fee to local bank | 0 if the withdrawal is ≥ 1,000.00 ILS; 8.00 ILS if under | 0; or 9.44 ILS |

Notes: PayPal's own rounding of the percentage part is not stated on the page; rounding half-up to cents is used here. The ILS amount depends on PayPal's base rate on the conversion day, which is not published on these pages. The pages do not say when the VAT column applies to a given seller. If the buyer pays in ILS, the fixed fee is 1.20 ILS (1.42 with VAT) instead of $0.30.

### 3.3 Withdrawing to an Israeli bank

- [read by you] User Agreement for PayPal Services (Israel), `https://www.paypalobjects.com/marketing/ua/OA/useragreement-full/en-IL-070626.pdf`, "Last updated on 6 July 2026", opened 2026-12-28 21:37:32 IST:
  - "You can only withdraw funds to Israeli bank accounts or Israeli credit cards in Israeli Shekels (ILS)."
  - "If you have a balance in U.S. dollars, you may withdraw it to a linked U.S. bank account or card (if this option is available)."
  - "Generally, if your balance is in a foreign currency (not ILS), it must be converted before withdrawal: to ILS when withdrawing to a local (Israeli) bank account or card".
  - "PayPal's transaction exchange rate (including our currency conversion fee) will apply in addition to the withdrawal fee, if applicable".
  - "You may be charged with currency conversion fees also by your card issuer and/or your bank."
  - Holds: "Some common situations where PayPal will hold payments include: New sellers or sellers who have limited selling activity." "Risk-based holds generally remain in place for up to 30 days from the date the payment was received into your PayPal account unless PayPal has a reason to continue to hold the payment."
  - "Business Day" "means Sunday through Thursday, excluding the official national holidays recognized in Israel."
- [read by you] Merchant Fees PDF (same URL and date as 3.2), "Withdrawing a balance from a business PayPal account":
  - Bank account, local account, "Equal to or greater than 1000.00 ILS": "No Fee (when no currency conversion is involved)".
  - Bank account, local account, "Less than 1000.00 ILS": "8.00 ILS per withdrawal (when no currency conversion is involved)"; "9.44 ILS per withdrawal" with VAT.
  - "Withdrawals made to your U.S. account": "35.00 USD (when no currency conversion is involved)"; "41.30 USD" with VAT.
  - "Currency Conversions: If you withdraw your balance in a currency other than the currency in which the balance on your account is denominated, you will additionally be charged currency conversion fees."
- [read by you] Consumer fees, Israel, `https://www.paypalobjects.com/marketing/ua/OA/consumer-fees/en-IL-070626.pdf`, "Last Updated: 6, July 2026", opened 2026-12-28 21:37:19 IST: personal accounts have the same local-bank rule (no fee at 1,000.00 ILS or more, 8.00 ILS below) and the same 2.5% conversion rate.
- **Not found on the pages opened:** a minimum withdrawal amount, and how many days a bank withdrawal takes. The PayPal Israel help pages that might say this are on `paypal.com`, which is "closed" to curl.

## 3. Point 4: the 5 rivals and non-gym cancellation gaps

### 4.1 Rival profiles

**Postbye: https://postbye.com/**
- [read by you] Homepage opened 2026-12-28 21:38:26 IST (HTTP 200). "Cancel any subscription. Stop the charges. It takes 2 minutes." "4.8 / 5 2,931 reviews Trustpilot".
- [read by you] Price, homepage FAQ: "How much does it cost? Your first US letter costs $23.99. It covers writing your cancellation, sending it to the company and our confirmation check. Signed delivery by certified mail is an optional extra. Your order also starts a free 3-day trial of Postbye Plus." "The standard US plan renews automatically at $49.99 every 4 weeks until you cancel."
- [read by you] Terms, `https://postbye.com/terms`, opened 21:40:35 IST: "The first US cancellation letter costs $23.99 including tax." "Signed delivery by certified mail is an optional extra." "Additional letters in the same order cost $9.99 each." Date not shown.
- **Price of the certified extra: not shown** on the homepage, how-it-works, legit, Plus help or terms pages opened.
- [read by you] What the buyer gets, `https://postbye.com/reviews`, opened 21:39:52 IST: "A formal cancellation letter you see in full before it is mailed"; "USPS Certified Mail with Return Receipt, usually mailed the next business day"; "The tracking number and a copy of your letter by email on the mailing day"; "The signed delivery proof: who received your letter and on which date"; "A follow-up to confirm your cancellation went through". Money-back guarantee "within 10 business days".
- [read by you] Signs of sales (self-reported): "4.8 from 2,931 reviews" and "24,410 cancellations handled this month" (`https://postbye.com/reviews` and homepage). The reviews shown carry month labels such as "December 2026", "October 2026". Sitemap index lastmod 2026-12-22 and 2026-12-28; 17,961 unique URLs across 5 child sitemaps. A founder page exists (`https://postbye.com/founder`, opened 21:39:54 IST); it gives no revenue figure.

**CancelStamp: https://cancelstamp.com/**
- [read by you] Homepage opened 21:38:28 IST (HTTP 200). "USPS Certified Mail® with Return Receipt $21.95 total today Nothing renews".
- [read by you] Pricing, `https://cancelstamp.com/pricing`, opened 21:39:59 IST: "USPS Certified Mail® with Return Receipt $21.95 total today, per letter"; "USPS Certified Mail® $19.95 total today, per letter"; "USPS First-Class Mail® $9.95 total today, per letter". "Each letter after the first costs $3.00 less than its listed price." Date not shown.
- [read by you] What the buyer gets (pricing page): certified with return receipt = "USPS tracking number", "Delivery record", "Recipient's signature record when USPS provides it"; First-Class = "No tracking number and no delivery record". Homepage: "The letter, as a PDF You read the whole page before you pay."
- [read by you] Signs of sales, `https://cancelstamp.com/trust`, opened 21:40:02 IST: "CancelStamp is a new service"; "Where can I read CancelStamp reviews? Nowhere yet, and we will not invent any." Sitemap: 422 unique URLs (index lastmod 2026-12-13). The trust page names the operator and an address in Efrat, Israel (name left out here).

**ByeGym: https://byegym.com/**
- [read by you] Homepage opened 21:38:31 IST (HTTP 200). "Cancel My Gym — $29 Certified mail included". "Standard Cancellation $29 one-time For general gym cancellations Legal cancellation letter USPS Certified Mail Proof of delivery Chargeback kit if needed". "Life Event Cancellation $45 one-time Medical, military*, relocation, gym closure". "*Military cancellations are $29". "Full refund guarantee". Date not shown.
- [read by you] `https://byegym.com/cancel`, opened 21:41:05 IST: "Start cancellation $29 - No account needed - Certified mail included".
- What the buyer gets: a written letter with state and federal law citations, USPS Certified Mail with return receipt, tracking, and a "Chargeback kit". No regular-mail option seen. Gyms only.
- Signs of sales: no review count or rating on the homepage. [read by you] `https://byegym.com/blog`, opened 21:40:52 IST: "Failed to load blog posts." Sitemap: 36 URLs, lastmod 2026-11-08.

**Docsmit: https://docsmit.com/**
- [read by you] Homepage opened 21:38:33 IST (HTTP 200). "Send PDF as USPS Certified and First Class Mail Online". "Drag and drop your PDF and enter the address." The homepage shows a "COVID-19 UPDATE" notice.
- [read by you] Pricing, `https://docsmit.com/pricing`, opened 21:39:33 IST (`/pricing/` gave 404): visible prices "Certified, Return Receipt Electronic $ 10.30"; "First Class $ 1.04"; "Certified, Return Receipt (Green Card) $ 12.60"; "Certified $ 7.60"; "Priority (Flat env.) $ 12.25"; "Priority with Signature (Flat env.) $ 16.20"; "Priority Mail Express $ 31.95". "Additional charges: Flat Envelope (max capacity 47 sheets) is $1.05 extra"; "$0.10 per page". Older prices sit in HTML comments and are not shown. Date not shown.
- [read by you] Gym mailer, `https://docsmit.com/Cancel_Planet_Fitness_Membership.php`, opened 21:40:50 IST: "Be Done in 3 Minutes with our Instant Cancellation Mailer! ... we'll use Docsmit to mail the cancellation letter by certified mail. You don't even need a Docsmit account. ... Only $14.99".
- What the buyer gets: the buyer uploads their own PDF (or uses the gym mailer form); printing, stuffing, mailing and tracking; certified, return receipt (electronic or green card), first class, priority.
- Signs of sales: one testimonial on the gym page, no date, no count. [only seen in a search result] Trustpilot and Capterra list Docsmit review pages; [read by you] `https://www.trustpilot.com/review/docsmit.com` gave HTTP 403, **"closed"**, 21:41:07 IST. Sitemap: 16 URLs.

**Quit My Gym: https://quitmygym.com/**
- [read by you] Opened 21:38:35 IST: HTTP 302 to `https://www.afternic.com/forsale/quitmygym.com?...`, then 301 to `https://forsale.godaddy.com/forsale/quitmygym.com?...`, which answered **HTTP 403 "Access Denied"**, **"closed"**. Checked again for redirect headers at 21:38:40 IST, same result. So the domain is pointed at a domain-for-sale page; no product, price or reviews could be read.
- [only seen in a search result] Searches for "Quit My Gym" found no live cancellation-letter site under that name.

### 4.2 Comparison

| Rival | Regular mail | Certified | Certified + return receipt | Renews? | Buyer supplies | Signs of sales |
|---|---|---|---|---|---|---|
| Postbye | first US letter $23.99 (certified is an optional extra) | extra, price not shown | extra, price not shown | yes, Plus $49.99 / 4 weeks after 3-day trial | picks company, form | self-reported 2,931 reviews, 4.8/5; 24,410 cancellations this month |
| CancelStamp | $9.95 | $19.95 | $21.95 | no | picks company, approves letter | says no reviews yet; "new service" |
| ByeGym | not offered | $29 (return receipt stated) | $29; life event $45 | no | gym info | none seen |
| Docsmit | $1.04 first class | $7.60 | $10.30 electronic / $12.60 green card; gym mailer $14.99 | account-based | own PDF | one undated testimonial |
| Quit My Gym | n/a | n/a | n/a | n/a | n/a | domain for sale |

### 4.3 Non-gym category matrix (5 rivals × 6 categories)

Sitemaps read: Postbye `https://postbye.com/sitemap.xml` and its 5 child sitemaps; CancelStamp `https://cancelstamp.com/sitemap.xml` and its 4 child sitemaps; ByeGym `https://byegym.com/sitemap.xml`; Docsmit `https://docsmit.com/sitemap.xml`. All opened 21:38:56–21:39:31 IST. [read by you]

| Category | Postbye | CancelStamp | ByeGym | Docsmit | Quit My Gym |
|---|---|---|---|---|---|
| Timeshare | Guides only plus company pages: `https://postbye.com/guides/how-to-cancel-a-timeshare` (opened, "Last reviewed November 4, 2026"), `/guides/timeshare-exit-companies`, `/guides/timeshare-rescission-period-by-state`; company pages `/cancel/bluegreen-vacations` (opened), `/cancel/hilton-grand-vacations`, `/cancel/westgate-resorts`, `/cancel/holiday-inn-club-vacations`. No timeshare category hub. | Template and guide: `https://cancelstamp.com/cancellation-letter-template/timeshare-rescission` (opened), `/guides/timeshare-rescission-letter`; company pages `https://cancelstamp.com/cancel/thousand-trails` (opened), `/cancel/rci`. No category hub. | No | No | Dead |
| Insurance | Yes: `/cancel/category/insurance` (5 pages), `/cancel/category/health-insurance`, `/cancel/category/car-insurance`, `/cancel/category/home-insurance`, `/cancel/category/life-insurance`; template `/cancellation-letter-template/insurance` | Yes: `/cancel/category/insurance`, `/cancel/category/health-insurance`, `/cancellation-letter-template/insurance-policy`; e.g. `/cancel/state-farm`, `/cancel/progressive`, `/cancel/aetna` | No | No | Dead |
| Alarm / home security | Yes: `/cancel/category/security` (2 pages); `/cancel/adt`, `/cancel/vivint`, `/cancel/brinks-home-security`, `/cancel/simplisafe` | Yes: `https://cancelstamp.com/cancel/category/security` (opened, "11 companies · facts checked December 13, 2026"); `/cancel/adt`, `/cancel/vivint`, `/cancel/brinks-home`, `/cancel/simplisafe`; `/cancellation-letter-template/home-security`; `/guides/cancel-alarm-monitoring-contract` | No | No | Dead |
| Storage | Yes, company pages: `https://postbye.com/cancel/public-storage` (opened, "Verified October 27, 2026"), `/cancel/extra-space-storage`, `/cancel/cubesmart`. No storage category hub. | Yes, company pages: `https://cancelstamp.com/cancel/public-storage` (opened, "Facts on this page checked November 18, 2026"; it says mail is "Not a route Public Storage lists"), `/cancel/extra-space-storage` | No | No | Dead |
| Dating | Yes: `https://postbye.com/cancel/category/dating` (opened); `/cancel/eharmony`, `/cancel/match-com`, `/cancel/tinder`, `/cancel/bumble`, `/cancel/hinge` | Yes: `/cancel/category/dating`; `/cancel/eharmony`, `/cancel/match-com`, `/cancel/tinder`, `/cancel/bumble`, `/cancel/hinge` | No | No | Dead |
| Warranties | Yes: `/cancel/category/home-warranty`; `/cancel/american-home-shield`, `/cancel/choice-home-warranty`, `/cancel/carshield`, `/cancel/first-american-home-warranty`, `/cancel/select-home-warranty` | Yes: `/cancel/category/home-warranty`; `/cancel/american-home-shield`, `/cancel/choice-home-warranty`, `/cancel/carshield`, `/cancel/endurance-auto-warranty` | No | No | Dead |

URLs written as `/cancel/...` are on the rival's own domain named in the column. Sitemap presence is [read by you] from the sitemap files; pages marked "opened" were also opened.

ByeGym sitemap: 36 URLs, all gym, fitness studio, life-event, state-law, blog or legal pages. Docsmit sitemap: 16 URLs, including 4 gym pages (LA Fitness, Lifetime Athletic, Planet Fitness, Anytime Fitness) and no non-gym cancellation page.

**Other non-gym categories seen:** Postbye has category hubs for telecom, news-magazines, streaming, memberships, subscription boxes, rentals-leasing, donations, pets, software, wine clubs and more. CancelStamp has category hubs for telecom, news-magazines, donations, memberships, rentals-leasing and more. Neither sitemap has an HOA page (keyword "hoa": 0 hits).

**Gap analysis:** Among these 5 rivals, Postbye and CancelStamp already cover all 6 non-gym categories with dedicated pages. The only thin spot is **timeshare**: covered by guides, a template and a few company pages, with no category hub on either site. A new page would compete with those two on every one of the 6 categories.

## 4. Access & Closed Log

| Time IST (28 Dec 2026) | HTTP / curl result | Exact URL | Note |
|---|---|---|---|
| 21:36:55 | 403, DataDome challenge | https://www.paypal.com/il/webapps/mpp/merchant-fees | "closed" |
| 21:37:06 | 200 PDF | https://www.paypalobjects.com/marketing/ua/OA/merchant-fees/en-IL-070626.pdf | opened |
| 21:37:19 | 200 PDF | https://www.paypalobjects.com/marketing/ua/OA/consumer-fees/en-IL-070626.pdf | opened |
| 21:37:26 | 404 | https://developer.paypal.com/docs/checkout/standard/customize/guest-payments/ | not found |
| 21:37:28 | 200 | https://developer.paypal.com/platforms/checkout/payment-methods | opened |
| 21:37:32 | 200 PDF | https://www.paypalobjects.com/marketing/ua/OA/useragreement-full/en-IL-070626.pdf | opened |
| 21:37:43 | 200 (redirect to /archive/) | https://developer.paypal.com/docs/integration/direct/payments/guest-payments | opened |
| 21:37:48 | 200 (redirect) | https://developer.paypal.com/docs/multiparty/checkout/advanced/ | opened |
| 21:37:54 | 200 (redirect) | https://developer.paypal.com/docs/checkout/advanced/ | opened |
| 21:38:07 | 200 | https://developer.paypal.com/archive/payments/guest-payments/supported-countries | opened |
| 21:38:20 | 200 | https://developer.paypal.com/cards/standalone-payment-button | opened |
| 21:38:26 | 200 | https://postbye.com/ | opened |
| 21:38:28 | 200 | https://cancelstamp.com/ | opened |
| 21:38:31 | 200 | https://byegym.com/ | opened |
| 21:38:33 | 200 | https://docsmit.com/ | opened |
| 21:38:35 | 302 → 301 → 403 | https://quitmygym.com/ (ends at forsale.godaddy.com) | for-sale redirect; landing page "closed" |
| 21:38:40 | 302 → 301 → 403 | https://quitmygym.com/ (headers only) | same |
| 21:38:56 | 200 | https://postbye.com/sitemap.xml | opened |
| 21:38:58 | 200 | https://cancelstamp.com/sitemap.xml | opened |
| 21:39:00 | 200 | https://byegym.com/sitemap.xml | opened |
| 21:39:03 | 200 | https://docsmit.com/sitemap.xml | opened |
| 21:39:05 | 404 | https://docsmit.com/pricing/ | not found; /pricing opened later |
| 21:39:11–21:39:21 | 200 | https://postbye.com/sitemap/top.xml, pages.xml, companies-1.xml, companies-2.xml, companies-3.xml | opened |
| 21:39:23–21:39:31 | 200 | https://cancelstamp.com/sitemap/pages.xml, companies.xml, addresses.xml, guides.xml | opened |
| 21:39:33 | 200 | https://docsmit.com/pricing | opened |
| 21:39:52 | 200 | https://postbye.com/reviews | opened |
| 21:39:54 | 200 | https://postbye.com/founder | opened |
| 21:39:57 | 200 | https://postbye.com/how-it-works | opened |
| 21:39:59 | 200 | https://cancelstamp.com/pricing | opened |
| 21:40:02 | 200 | https://cancelstamp.com/trust | opened |
| 21:40:04 | 200 | https://byegym.com/recover | opened |
| 21:40:22 | 200 | https://postbye.com/help/postbye-plus | opened |
| 21:40:24 | 200 | https://postbye.com/is-postbye-legit | opened |
| 21:40:35 | 200 | https://postbye.com/terms | opened |
| 21:40:42 | 200 | https://postbye.com/cancel/public-storage | opened |
| 21:40:45 | 200 | https://cancelstamp.com/cancellation-letter-template/timeshare-rescission | opened |
| 21:40:47 | 200 | https://cancelstamp.com/cancel/public-storage | opened |
| 21:40:50 | 200 | https://docsmit.com/Cancel_Planet_Fitness_Membership.php | opened |
| 21:40:52 | 200 | https://byegym.com/blog | opened (blog posts failed to load) |
| 21:41:02 | 200 | https://postbye.com/guides/how-to-cancel-a-timeshare | opened |
| 21:41:05 | 200 | https://byegym.com/cancel | opened |
| 21:41:07 | 403 | https://www.trustpilot.com/review/docsmit.com | "closed" |
| 21:41:09 | 200 | https://docsmit.com/howitworks | opened |
| 21:41:16 | 200 | https://postbye.com/cancel/bluegreen-vacations | opened |
| 21:41:19 | 200 | https://cancelstamp.com/cancel/thousand-trails | opened |
| 21:41:22 | 200 | https://postbye.com/cancel/category/dating | opened |
| 21:41:24 | 200 | https://cancelstamp.com/cancel/category/security | opened |

No HTTP 429 from any host.

## 5. Key numbered URLs for Checker

1. https://www.paypalobjects.com/marketing/ua/OA/merchant-fees/en-IL-070626.pdf (3.40%, +1.00% US, $0.30 fixed, 2.5% conversion, withdrawal fees 0 / 8.00 ILS / 35.00 USD, VAT column)
2. https://www.paypalobjects.com/marketing/ua/OA/useragreement-full/en-IL-070626.pdf (ILS-only to Israeli banks, holds up to 30 days)
3. https://www.paypalobjects.com/marketing/ua/OA/consumer-fees/en-IL-070626.pdf (2.5% conversion, personal withdrawal fees)
4. https://developer.paypal.com/archive/payments/guest-payments/supported-countries (Israel listed)
5. https://developer.paypal.com/archive/payments/guest-payments (account optional)
6. https://developer.paypal.com/platforms/checkout/advanced (37 countries, Israel not listed)
7. https://developer.paypal.com/cards/standalone-payment-button (card without login)
8. https://postbye.com/ ($23.99, 2,931 reviews, 4.8/5, $49.99 / 4 weeks)
9. https://postbye.com/terms ($23.99 including tax, extra letters $9.99, Plus $49.99)
10. https://postbye.com/reviews (2,931 reviews, 24,410 cancellations this month)
11. https://cancelstamp.com/pricing ($21.95 / $19.95 / $9.95, $3.00 less per extra letter)
12. https://cancelstamp.com/trust (new service, no reviews yet)
13. https://byegym.com/ ($29, $45)
14. https://byegym.com/cancel ($29)
15. https://docsmit.com/pricing ($10.30, $1.04, $12.60, $7.60, $12.25, $16.20, $31.95)
16. https://docsmit.com/Cancel_Planet_Fitness_Membership.php ($14.99)
17. https://quitmygym.com/ (redirects to for-sale page)
18. https://postbye.com/sitemap.xml and child sitemaps (17,961 URLs, category coverage)
19. https://cancelstamp.com/sitemap.xml and child sitemaps (422 URLs, category coverage)
20. https://byegym.com/sitemap.xml (36 URLs)
21. https://docsmit.com/sitemap.xml (16 URLs)
22. https://postbye.com/cancel/public-storage
23. https://cancelstamp.com/cancel/public-storage
24. https://cancelstamp.com/cancellation-letter-template/timeshare-rescission
25. https://postbye.com/guides/how-to-cancel-a-timeshare
26. https://postbye.com/cancel/bluegreen-vacations ($23.99)
27. https://cancelstamp.com/cancel/thousand-trails ($21.95)
28. https://postbye.com/cancel/category/dating
29. https://cancelstamp.com/cancel/category/security (11 companies)

---

## Checker verification (Risk & Review, Points 3 and 4)

Checked 2026-12-28, 21:43–21:45 Israel time (IST), signed out, read-only (`curl -sS -L`, `pdftotext` for PDFs, per-host ~2s pause, 0 HTTP 429s, no bot-check bypass).

**Result: 28 of 29 key numbered URLs `"confirmed"`, 1 `"could not open"` (`https://postbye.com/` HTTP 503, while `/terms` and `/reviews` opened HTTP 200 and confirmed all Postbye prices and counts).**

### Point 3 — PayPal Israel (7/7 confirmed)
1. `https://www.paypalobjects.com/marketing/ua/OA/merchant-fees/en-IL-070626.pdf` — **confirmed** (`21:43:35 IST`): `3.40%`, `1.00%`, `$0.30`, `2.5%`/`2.95%` currency conversion, VAT column, `No Fee`/`8.00 ILS` (`9.44 ILS` w/ VAT) withdrawal, `35.00 USD` US bank withdrawal.
2. `https://www.paypalobjects.com/marketing/ua/OA/useragreement-full/en-IL-070626.pdf` — **confirmed** (`21:43:39 IST`): *"Israeli Shekels (ILS)"* withdrawal rule and holds *"up to 30 days"*.
3. `https://www.paypalobjects.com/marketing/ua/OA/consumer-fees/en-IL-070626.pdf` — **confirmed** (`21:43:43 IST`): `2.5%` conversion and `8.00 ILS` withdrawal fee.
4. `https://developer.paypal.com/archive/payments/guest-payments/supported-countries` — **confirmed** (`21:43:46 IST`): `ISRAEL` listed.
5. `https://developer.paypal.com/archive/payments/guest-payments` — **confirmed** (`21:43:49 IST`): *"PayPal account optional"* / *"don't need a PayPal account"*.
6. `https://developer.paypal.com/platforms/checkout/advanced` — **confirmed** (`21:43:55 IST`): Advanced Card Payments country list excludes Israel (0 matches).
7. `https://developer.paypal.com/cards/standalone-payment-button` — **confirmed** (`21:44:00 IST`): standalone card payment button docs.

### Point 4 — 5 Rivals, Sitemaps & Non-Gym Samples (21/22 confirmed, 1 could not open)
8. `https://postbye.com/` — **could not open** (`21:44:02` & `21:45:08 IST`): HTTP 503.
9. `https://postbye.com/terms` — **confirmed** (`21:44:05 IST`): `$23.99`, `$9.99` extra letters, `$49.99` Plus plan.
10. `https://postbye.com/reviews` — **confirmed** (`21:44:07 IST`): `2,931` reviews, `24,410` cancellations this month.
11. `https://cancelstamp.com/pricing` — **confirmed** (`21:44:08 IST`): `$21.95`, `$19.95`, `$9.95`.
12. `https://cancelstamp.com/trust` — **confirmed** (`21:44:10 IST`): *"new service"*, *"Nowhere yet"*.
13. `https://byegym.com/` — **confirmed** (`21:44:11 IST`): `$29`, `$45`.
14. `https://byegym.com/cancel` — **confirmed** (`21:44:13 IST`): `$29`.
15. `https://docsmit.com/pricing` — **confirmed** (`21:45:08 IST`): `$10.30`, `$1.04`, `$12.60`, `$7.60`, `$12.25`, `$16.20`, `$31.95`.
16. `https://docsmit.com/Cancel_Planet_Fitness_Membership.php` — **confirmed** (`21:44:16 IST`): `$14.99`.
17. `https://quitmygym.com/` — **confirmed** (`21:45:09 IST`): HTTP 302 → `afternic.com/forsale/quitmygym.com` → `forsale.godaddy.com/forsale/quitmygym.com`.
18. `https://postbye.com/sitemap.xml` (+ 5 child sitemaps) — **confirmed** (`21:44:16 IST`): `17,961` unique URLs.
19. `https://cancelstamp.com/sitemap.xml` (+ 4 child sitemaps) — **confirmed** (`21:44:29 IST`): `422` unique URLs.
20. `https://byegym.com/sitemap.xml` — **confirmed** (`21:44:39 IST`): `36` unique URLs.
21. `https://docsmit.com/sitemap.xml` — **confirmed** (`21:44:39 IST`): `16` unique URLs.
22–29. Non-gym sample pages — **8/8 confirmed** (`21:44:39–21:44:50 IST`, all HTTP 200): `postbye.com/cancel/public-storage`, `cancelstamp.com/cancel/public-storage`, `cancelstamp.com/cancellation-letter-template/timeshare-rescission`, `postbye.com/guides/how-to-cancel-a-timeshare`, `postbye.com/cancel/bluegreen-vacations` (`$23.99`), `cancelstamp.com/cancel/thousand-trails` (`$21.95`), `postbye.com/cancel/category/dating`, `cancelstamp.com/cancel/category/security`.

Raw scratch folder `/workspace/wo15-scratch/` deleted after Checker finished.
