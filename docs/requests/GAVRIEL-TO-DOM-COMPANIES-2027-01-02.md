Delivered by the gavriel-orders trigger (DOM work order 27, commit a2b04a46).

# Work order 27: six companies and Good Sam

Read on 2026-12-30, from 11:23 Israel time (IST, UTC+2), with plain curl and WebFetch, and in a signed-out Chrome Incognito window for the pages marked as browser reads. No account, no login, no form and no chat. Refusals were not worked around.

Quotes are exact; letter case follows the source. Line breaks inside quotes are joined with spaces. Contact details inside quotes are replaced with [phone] or [email]. Hidden page metadata is labelled as such and is not a date displayed on the page. "Not stated" means only that the cited pages do not say it; it does not mean the company refuses that method. No third-party sites were used to fill gaps.

Code comparison: `letters/` on main at `44367e15`.

## Summary

| # | Company | Mailed letter accepted? | Mailing address | Notice | Fees | Our code |
|---|---|---|---|---|---|---|
| 1 | New York Sports Club | Yes, "to the Club" | Not stated; no single address for all members | 5 days, wording differs between pages | $150 for cancelling early in a 12-month commitment | No company page |
| 2 | Sport and Health (now Onelife Fitness) | Not stated on the pages read | Not stated on the pages read | Not stated on the pages read | Not stated on the pages read | No company page |
| 3 | Club Fitness | Yes, certified mail, return receipt requested | 7055 Mexico Road, St. Peters, MO 63376; pages differ between "Box 1210" and "Suite 1210" | 30 days | No separate cancellation fee stated | No company page |
| 4 | LawnStarter | Not stated on the pages read; cancellation is described in the app | Only an address for rejecting changes to dispute rules, in the Terms of Service | 48 hours before a scheduled service | Pages give different late-cancellation charges | No company page |
| 5 | Veritas | Not stated on the pages read | General administrator and corporate address only | Not stated on the pages read | Not stated on the pages read | No company page |
| 6 | Primerica LegalShield | Not stated on Primerica's pages read; LegalShield refused access | Not stated on the pages read | Not stated on the pages read | Not stated on the pages read | `letters/companies.py` LegalShield |
| 7 | Good Sam | Unverified today: refused | Unverified today: refused | Unverified today | Unverified today | `letters/companies.py` Good Sam Roadside |

## 1. New York Sports Club

**Sources:**
1. [Terms of Membership](https://www.newyorksportsclubs.com/terms-of-membership/). Page date: none shown. Read 2026-12-30 in the browser. Plain curl got HTTP 403.
2. [How To Cancel New York Sports Club Membership](https://www.newyorksportsclubs.com/how-to-cancel/). Page date: none shown. Read 2026-12-30 in the browser. Plain curl got HTTP 403.
3. [Club Policies](https://www.newyorksportsclubs.com/club-policies/). Page date: none shown. Read 2026-12-30 in the browser. Plain curl got HTTP 403.
4. [Membership Privileges and Disclosures](https://assets.newyorksportsclubs.com/wp-content/uploads/2024/01/16063450/website-general-info-re-contract-12-12-23v2.pdf). Document version: "Ver.12-12-23(2)". Read 2026-12-30 11:23 IST.

- **The "applicable form" (source 1):** the phrase is in the section "CONSUMER RIGHT TO CANCEL". "You may cancel your Membership Agreement without penalty or further obligation within three (3) business days from the date you signed the agreement." "Notice of cancellation must be in writing, subscribed by the buyer, and mailed by United States mail or electronic mail to the seller at the address or email address specified in the applicable form." The page does not show or link that form and does not say which mailing address is meant. **That address: not stated.**
- **Mailed letter:** "Members may initiate a cancellation in person at any Club location or by sending a cancellation via mail, email, or phone to the Club." (source 3). Whether the mail must be certified: not stated on the pages read.
- **One address for all members:** none given. Source 3: "Policies may vary based on membership type, enrollment date, region, and Club location. Please review your specific membership agreement to confirm the terms and conditions that are applicable to you." Source 1: "The terms of your membership are also subject to your individual Membership Agreement." Source 4: "You may cancel your membership at any time. See your contract for details on the manner by which you may cancel."
- **Other ways to cancel:** online, in person at the club, phone or email (sources 1, 2 and 3). For the three-day consumer right, source 2 says to "reach out to our Club Team or our billing partner’s Customer Care team; this option is not available in app/online."
- **Notice period:** the pages differ.
  - Source 1: "A month-to-month agreement may be cancelled at any time with 5 days’ written notice. To help ensure no additional billing occurs, cancellation requests should be submitted at least 5 days before the next billing date."
  - Source 2: "Cancellations received within 5 days of your next billing will result in an additional billing cycle and month of club access".
  - Source 3: "At any time by providing notice in the manner and time frame specified in your membership agreement with a minimum of 5 business days’ notice before the end of the month to avoid being billed for the following month."
  - Source 3 also: "Your membership will remain active until you receive confirmation of cancellation."
- **Fees (source 1):** "A Commit Membership Agreement has a minimum 12-month commitment period." "If you cancel before your Commitment Period or any renewal thereof expires for reasons other than the permitted cancellation reasons described below, you will be charged a $150 cancellation fee." No cancellation fee for an ordinary month-to-month cancellation is stated. The three-day cancellation is "without penalty or further obligation" (source 1).

- **Other pages (browser, 2026-12-30):** the [FAQ](https://www.newyorksportsclubs.com/frequently-asked-questions/) says: "Yes. To freeze or cancel, click here or contact your club for assistance." The linked [online cancellation page](https://cancelfreeze.newyorksportsclubs.com/) is a form, left untouched, and shows no mailing address.

## 2. Sport and Health (now Onelife Fitness)

**Sources:**
1. [sportandhealth.com](https://www.sportandhealth.com/), which redirects to [Onelife Fitness](https://www.onelifefitness.com/). Read 2026-12-30 11:23 IST.
2. [Sport&Health is Joining Onelife](https://www.onelifefitness.com/news/sport-and-health-is-joining-onelife). Page date: none shown; hidden metadata gives a publication date of 2022-10-18. Read 2026-12-30 11:24 IST.
3. [Onelife FAQ](https://www.onelifefitness.com/faq) and [Memberships](https://www.onelifefitness.com/hub-membership-page). Page date: none shown. Read 2026-12-30 11:24 IST. [Gym Membership](https://www.onelifefitness.com/membership) gives the same cancellation answer; page date: none shown; read 2026-12-30 11:31 IST.
4. [Onelife Terms of Use](https://www.onelifefitness.com/terms-of-use). Page date: "Effective: September 28, 2026". Read 2026-12-30 11:24 IST.
5. [Onelife Contact Us](https://www.onelifefitness.com/contact-us). Read 2026-12-30 11:30 IST.

- **Background (source 2):** "We are so excited to announce that our sister clubs, Sport&Health, will be joining the Onelife Fitness family on November 1."
- **Ways to cancel (source 3):** under "How do I pause or cancel my membership?": "Members who want to change their membership status can speak to the front desk at the club, or contact Member Services at [email]"
- **Mailed letter:** not stated on the pages read.
- **Mailing address:** not stated as a cancellation address on the pages read.
- **Agreement (source 4):** "These Terms are separate from, and do not replace, the membership agreement that governs your relationship with Onelife Fitness as a member or guest at any of our clubs." The Terms of Use mention written notice by email for opting out of arbitration, which is a different purpose. The individual membership agreement was not read.
- **Notice period and fees:** not stated on the pages read. Source 3: "After the initial term, most memberships continue on a month-to-month basis until you cancel."

## 3. Club Fitness

**Sources:**
1. [Auto Renew Terms and Consent to Membership Agreement](https://clubfitness.fit/terms-auto-renew/). Page date: none shown. Read 2026-12-30 11:24 IST. The root of clubfitness.fit redirects to [Club Fitness locations](https://www.clubfitness.us/locations/).
2. [Club Fitness Online Membership - Terms and Conditions](https://www.clubfitness.us/join-online-notes/). Page date: none shown. Read 2026-12-30 11:31 IST.
3. [Privacy Policy & Legal](https://www.clubfitness.us/privacy-policy/), which includes "TERMS AND CONDITIONS TO MEMBERSHIP AGREEMENT". Page date: none shown. Read 2026-12-30 11:31 IST.
4. [Cancel Membership](https://www.clubfitness.us/members/cancel-account/). Page date: none shown. Read 2026-12-30 11:24 IST.

- **Ways to cancel (source 1):** "You may cancel, your Membership Agreement online, in writing by certified mail, return receipt requested, to Club Fitness 7055 Mexico Road Box 1210, St. Peters, MO 63376 or by personally visiting any Club Fitness location during business hours and informing the staff of your intention to terminate your Membership Agreement."
- **Mailed letter:** yes. For mail, all three agreements name certified mail with return receipt requested.
- **Mailing address:** the company's own pages differ.
  - Source 1: "Club Fitness 7055 Mexico Road Box 1210, St. Peters, MO 63376".
  - Source 2: "After the first three days, you may terminate this Agreement in writing by certified mail, return receipt requested, to 7055 Mexico Road. Suite 1210, St. Peters, MO 63376".
  - Source 3: "You may cancel, terminate this Agreement in person, online,or in writing by certified mail, return receipt requested, to 7055 Mexico Road. Box 1210, St. Peters, MO 63376".
  - Source 4 shows only "Ending your health club membership?" and a "Cancel Membership" link, with no address.
- **Notice period (source 1):** "A thirty (30) day notice period is required for termination of your Membership Agreement. You are required to pay the annual membership fee, as set forth in Exhibit A, if it falls within this thirty-day notice period. You will also be responsible for any past due amounts owed. Your membership must be active (i.e., not frozen) for a termination to be processed". "Your last billing will occur within 30 days of your termination notice being received, as well as being billed for all past dues amount owed."
- **Initial three days (source 2):** "Under state law, you have the right to terminate this Agreement within three (3) business days of signing."
- **Fees:** separate cancellation fee not stated on the pages read. Source 2: "Nonpayment or cancellation of reoccurring payment does not terminate or reduce your obligation of your membership and will result in additional fee(s)."
- [clubfitness.com](https://www.clubfitness.com/) returned HTTP 200 with no readable text (a script redirects to "/lander"); it was not used.

## 4. LawnStarter

**Sources:**
1. [Terms of Service](https://www.lawnstarter.com/terms-of-service). Page date: "Last Updated November 2023". Read 2026-12-30 11:24 IST.
2. [When You Move: How to Transfer LawnStarter Service to Your New Address](https://www.lawnstarter.com/blog/lawnstarter/how-to-transfer-lawnstarter-service/). Page date: "Published: September 15, 2026". Read 2026-12-30 11:24 IST.
3. [LawnStarter FAQ](https://www.lawnstarter.com/faq). Page date: none shown. Read 2026-12-30 11:30 IST.
4. [Lawn Care Services Agreement](https://www.lawnstarter.com/lawn-care-services-agreement). Page date: none shown. Read 2026-12-30 11:24 IST.
5. [How to Cancel a Service](https://support.lawnstarter.com/hc/en-us/articles/24398376568850--Customer-How-to-Cancel-a-Service). Page date: "1 year ago Updated". Read 2026-12-30 in the browser. Plain curl got HTTP 403 (Cloudflare).
6. [Customer Policy FAQs](https://support.lawnstarter.com/hc/en-us/articles/24262731140498--Customer-Customer-Policy-FAQs). Page date: "1 year ago Updated". Read 2026-12-30 in the browser. Plain curl got HTTP 403 (Cloudflare).

- **Ways to cancel (source 2):** "In the app or your online account, select “Cancel” in the Help/Support area."
- **App cancellation (source 5):** describes cancelling from the Service tab or the Profile tab in the app, ending with "Select Confirm Cancellation." "Canceling your Lawn Mowing will cancel your account but you will have to cancel Lawn Treatment services separately." It names no mailed letter and no mailing address.
- **Policy (source 6):** "We require 48 hours in advance to make any changes to the schedule. Any less than that and you could be billed for the cost of your normal cut." No mailed letter or mailing address.
- **Mailed letter:** the Terms of Service do not name a letter for cancelling a customer's service. General notices (source 1): "Unless otherwise specified herein, all notices will be in writing and will be deemed to have been duly given when received, if personally delivered or sent by certified or registered mail, return receipt requested; when receipt is electronically confirmed, if transmitted by facsimile or e-mail; or the day after it is sent, if sent for next day delivery by recognized overnight delivery service."
- **Mailing address (source 1):** given for rejecting changes to the dispute resolution section: "you may reject these changes by providing us written notice of your rejection by mail or hand delivery to: LawnStarter, Inc., 814 San Jacinto Blvd Suite 202 Austin, TX 78701". This is not presented as a cancellation address.
- **Service providers (source 4):** this agreement is for people performing services. Either party may end it "upon written notice to the other Party". Notices may be "mailed by registered or certified mail" to "addresses listed on the Platform or at another address as may be provided by a party from time to time." No specific mailing address.
- **Notice period:** source 2: "To avoid a cancellation fee, cancel your LawnStarter service at least 48 hours before the next scheduled service at your old home." "All new mowing plans require a 3-cut minimum. This minimum requires you to have 3 completed mows before you’re allowed to cancel the service." The same article adds that customers with 0 completed mows can cancel anytime.
- **Fees:** the pages differ.
  - Source 1: "If you do not cancel or reschedule a service date already scheduled at least 48 hours prior to such date, you will be charged the full amount for the canceled or rescheduled service."
  - Source 3: "The only fee is if you cancel within 24 hours of your scheduled service: $15, since your pro already planned their route."

## 5. Veritas (vehicle protection)

**Sources:**
1. [Contact Us](https://veritasprotection.com/contact-us/). Page date: none shown. Read 2026-12-30 11:24 IST.
2. [Home](https://veritasprotection.com/), [Customer Resource Center](https://veritasprotection.com/resources/agent-resource-center/), [Veritas Guard](https://veritasprotection.com/protection-plans/auto-protection-plans/guard/) and [FAQs](https://veritasprotection.com/resources/agent-resource-center/faqs/). Page date: none shown. Read 2026-12-30 11:23-11:24 IST.
3. [File a Claim](https://veritasprotection.com/claims/), [Select brochure](https://veritasprotection.com/wp-content/uploads/2021/07/Veritas-Select-Brochure-070121-Update-1.pdf), [Guard brochure](https://veritasprotection.com/wp-content/uploads/2020/03/Veritas-Guard-Brochure.pdf) and [Guard information pamphlet](https://veritasprotection.com/wp-content/uploads/2020/03/SLIC-Guard_General.pdf). Document date: none shown. Read 2026-12-30 11:30-11:31 IST.

- **Ways to cancel:** not stated on the pages read. The FAQs page says "PAGE COMING SOON".
- **Mailed letter:** not stated on the pages read.
- **Mailing address (source 1):** general contact only: "Phoenix Office (Corporate Office) Veritas Global Protection Services, INC (DBA Veritas Global Insurance Services INC in California & Central Administrative Service Corporation of Florida, INC in Florida) 3550 N Central Ave, STE 800 Phoenix, AZ 85012". The Guard information pamphlet prints the same Phoenix address for Veritas as administrator. None of these pages says this address is for cancellation.
- **Another address checked:** [veritasprotection.com/veritascanx](https://www.veritasprotection.com/veritascanx) redirected on 2026-12-30 to Veritas's California privacy notice, not to a cancellation form.
- **Earlier record only:** work order 26 (2026-12-29) noted that a cancellation form PDF showed a Cloudflare page. The individual customer contract was not read.

## 6. Primerica's LegalShield plans

**Sources:**
1. [Primerica Legal Protection Program](https://www.primerica.com/public/primerica-legal-protection-program.html). Page date: none shown. Read 2026-12-30 with WebFetch.
2. [Primerica Important Disclosures](https://www.primerica.com/public/primerica_disclosures.html). Page date: none shown. Read 2026-12-30 with WebFetch.

- **Provider (source 1):** "Primerica Legal Protection Program services are offered through Pre-Paid Legal Services, Inc."
- **Provider (source 2):** names "Pre-Paid Legal Services, Inc. d/b/a LegalShield" and says: "See legal plan contract for specific state of residence for complete terms, conditions, limitations, and availability."
- **Ways to cancel, mailed letter, mailing address, notice period and fees:** not stated on these two Primerica pages.
- **Refused on 2026-12-30**, both with plain curl and in the signed-out browser (HTTP 403):
  - [How to Cancel LegalShield Services](https://www.legalshield.com/legalshield-how-cancel-your-plan): Cloudflare, "Sorry, you have been blocked".
  - [Primerica enrollment at LegalShield](https://primerica.legalshield.com/en-us): Cloudflare, "Sorry, you have been blocked".
  - [LegalShield group enrollment](https://groups.legalshield.com/): Cloudflare, "Sorry, you have been blocked".
  - [LegalShield contract LSOK950](https://contracts.legalshield.com/contracts/LSOK950.pdf): HTTP 403; the browser showed "Failed to load PDF document."

## 7. Good Sam

**Sources:**
1. [Good Sam Roadside Contact Us](https://roadside.goodsam.com/contact-us).
2. [How To Cancel Your RV Roadside Assistance](https://roadside.goodsam.com/resources/how-to-cancel-your-rv-roadside-assistance-plan).
3. [Good Sam Roadside FAQs](https://roadside.goodsam.com/faqs).
4. [Good Sam Roadside Platinum brochure](https://webcontent.goodsam.com/goodsamroadside.com/mbbs/good_sam_roadside_assistance_platinum_member_brochure.pdf).
5. [Good Sam Club](https://www.goodsamclub.com/).

All five refused access on 2026-12-30 in the signed-out browser with a Cloudflare page: "Sorry, you have been blocked". Plain curl earlier the same day got HTTP 403 from Good Sam pages too, including [Good Sam](https://www.goodsam.com/), [Good Sam Roadside](https://roadside.goodsam.com/) and [TravelAssist contact](https://travelassist.goodsam.com/contact). No other route was used.

- **Which PO box the contact page names:** unverified today.
- **Box for cancellations:** unverified today.
- **Earlier record only (work order 26, 2026-12-29):** a search result for the contact page showed P.O. Box 6900, Englewood, CO 80155. The Platinum brochure gave P.O. Box 6888, Englewood, CO 80155-6888 under "FOR GENERAL INQUIRIES, CHANGE OF ADDRESS, ETC.", and said cancellation is "upon written notification" without naming a box for it.

## Comparison with our Letter Heron pages

- **LegalShield:** our page gives "LegalShield, One Pre-Paid Way, Ada, OK 74820", from LegalShield's cancellation page read on 2026-12-29. That page refused access today, so the address could not be rechecked. Neither Primerica page read today contradicts our page, and neither confirms that this address applies to Primerica's plans.
- **Good Sam:** our page pre-fills PO Box 6888 and says: "The brochure gives it for general inquiries, not for cancellations by name." Nothing could be read today, so this is neither confirmed nor contradicted. The difference between PO Box 6900 and PO Box 6888 remains unresolved.
- **Other five companies:** our `letters/` folder has no pages for them. No contradiction found.

Nothing was posted or sent, and no account was created.
