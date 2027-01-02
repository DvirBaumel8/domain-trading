Delivered by the gavriel-orders trigger (DOM work order 24, commit ff803e70).

# Work order 24: how 12 companies say customers can cancel

Read on 2026-12-29, from 22:52 Israel time (IST, UTC+2), with plain curl, HTTP GET and WebFetch. No cookies, no account, no login, no form and no chat. The pages were read through these fetch methods, not by hand in a browser.

Quotes are exact; letter case follows the source. Contact details inside quotes are replaced with [phone] or [email]. Unless marked, hidden page metadata is labelled as such and is not a date displayed on the page. "not stated on the page" means only that the cited pages do not say it; it does not mean the company refuses that method. No third-party cancellation sites were used to fill gaps, per DOM's rule.

Code comparison: `letters/` on main at `c3ccf2ec`.

## Summary

| # | Company | Mailed letter accepted? | Mailing address | Notice | Fees | Our code |
|---|---|---|---|---|---|---|
| 1 | Planet Fitness | Yes, to home club; certified not stated | Home club | At least 7 days before next billing date | $58 buyout fee before the end of a minimum term | No company page |
| 2 | 24 Hour Fitness | Not stated on the pages read | Not stated on the pages read | 30 days for monthly memberships, except NY | Cancellation fee may apply; amount not stated | No company page |
| 3 | Life Time | Yes, to the Life Time center; certified not stated | Own Life Time center; Connecticut initial cancellation: Stamford, CT | Per the member's General Terms Agreement | No general cancellation fee stated; no termination fee in Minnesota | `letters/companies.py:75-85`; wording differences, see below |
| 4 | EoS Fitness | Yes, first-class mail; Texas names certified mail for some special cases | Arizona and Texas 2026 agreements: Phoenix, AZ. Archived SoCal agreement: Dallas, TX. Not one address for every state | 30 days before next scheduled dues payment | No general cancellation fee stated; relocation may carry up to $100; annual fee not refundable | No company page |
| 5 | Crunch | Not stated on the pages read | Not stated on the pages read | Varies by location | Cancellation fee not stated | No company page |
| 6 | Anytime Fitness (US) | Not stated on the pages read; see own agreement | Not stated on the pages read; contact home club | See own agreement | See own agreement | No company page |
| 7 | Gold's Gym | Not stated on the pages read | Not stated on the pages read | 30 days on the Pacific Northwest page; locations differ | $125 early termination fee for installment agreements on the Pacific Northwest page | No company page |
| 8 | AARP | Unverified: the requested help page could not be read | Unverified | Not stated on the pages read | Not stated on the pages read | No company page |
| 9 | DIRECTV | Not listed as a cancellation method | Not stated on the pages read | No advance notice period stated; effective at end of billing cycle | ETF up to $480, $20 per remaining month; $10 in some equipment cases | No company page |
| 10 | SiriusXM | Not listed among cancellation methods; a general notice clause mentions written notices by post | General contact only: PO Box 33174, Detroit, MI 48232 | At least 24 hours before renewal | Cancellation or early termination fees for certain offers | Excluded on purpose, `letters/companies.py:8` |
| 11 | ADT | Help page does not list mail; contract mentions written notice in specific cases, without giving a cancellation mailing address | Not stated on the pages read | 30 days before end of term after initial term | 75% of remaining monthly charges if cancelled during initial term | No company page |
| 12 | Xfinity | Not listed as a cancellation method | No official cancellation mailing address found | Any time if no minimum term | Early termination fee may apply under a minimum term | No company page |

## 1. Planet Fitness

**Source:** [Planet Fitness Customer Service and FAQ](https://www.planetfitness.com/about-planet-fitness/customer-service). Also [Membership FAQs](https://www.planetfitness.com/about-planet-fitness/customer-service/membership-faqs), which returned the same content.
- Page date: none shown.
- Read: 2026-12-29 22:52 IST, with WebFetch. Plain curl got HTTP 403 (Cloudflare challenge).

- **Ways to cancel:** "You can send written notification via mail to your home club requesting to end your membership, visit your home club in person, or log into your account online through the member portal on the website." And: "Some policies and procedures may vary by location based on state and local guidelines."
- **Mailed letter:** Yes. See the quote above. Whether it must be certified: not stated on the page.
- **Mailing address:** "your home club". No single postal address is given.
- **Notice period:** "to stop the billing of your monthly membership on your next billing date, cancel your membership at least 7 days before your next billing date. To stop the billing of the annual fee, you must cancel your membership at least 7 days prior to the annual fee date."
- **Fees:** "if your membership has a minimum term and is ended prior to the end of contract term, a $58 buyout fee is required."

## 2. 24 Hour Fitness

**Sources:**
1. [24 Hour Fitness, /members/cancel](https://www.24hourfitness.com/members/cancel). Page date: none shown. Read 2026-12-29 22:52 IST.
2. [Membership offers](https://www.24hourfitness.com/promo/specials/membership-offers). Page date: none shown. Read 2026-12-29 22:57 IST.
3. [Member Policies](https://www.24hourfitness.com/company/policies/member_policies). Page date: none shown. Read 2026-12-29 22:54 IST. It describes freezes and termination by the company, but no member cancellation method.

- **Ways to cancel:** The `/members/cancel` page mainly shows a retention offer. Its decline link leads to the member account: <https://www.24hourfitness.com/myaccount/membership.html#/cancel/> (not opened). Footnote: "For members with limited-term or prepaid memberships, please come see a team member in club or contact us here."
- **Mailed letter:** not stated on the page. Certified mail: not stated on the page.
- **Mailing address:** not stated on the page.
- **Notice period (source 2):** "A 30-day notice is required to cancel monthly memberships, except in NY. See membership agreement for future Annual Fee details and applicable cancellation requirements."
- **Fees (source 2):** "Commitment memberships are non-cancelable and non-refundable within the commitment period, except as provided in the membership agreement. Cancellation fee may apply."

## 3. Life Time

**Sources:**
1. [Guest and club Policies](https://www.lifetime.life/policy/guest-and-club-policy.html). Page date: "Effective November 11, 2026". Read 2026-12-29 22:52 IST.
2. [Membership Changes](https://www.lifetime.life/faq/membership-changes.html). Page date: none shown. Read 2026-12-29 22:52 IST.

The older help URL <https://my.lifetime.life/faq/membership/membership-changes/how-do-i-cancel-my-membership.html> redirected to Life Time's general FAQ.

- **Ways to cancel (source 1):** "You may provide notice of termination in person at the center; by mail to your Life Time center; online; or as otherwise permitted by Life Time or the State Law Provisions of your General Terms Agreement or Digital Membership Terms, as applicable."
- **Minnesota (source 1):** "you may terminate in-person, over the phone, by delivering or mailing a written notice to the club, via email or an online message through the club's website, through the "termination election" provided on the club's website (if applicable)".
- **Mailed letter:** Yes, "by mail to your Life Time center". Whether it must be certified: not stated on the page.
- **Mailing address:** the member's own Life Time center. Minnesota notice: "SEE PRIMARY CENTER ADDRESS IN YOUR GENERAL TERMS AGREEMENT OR ON YOUR PRIMARY CLUB’S WEBSITE".
- **Connecticut, only the initial right to cancel (source 1):** "The notice must be delivered or mailed before midnight of the third business day after you sign this contract. The notice must be delivered or mailed to: Life Time, 130 Tresser Blvd., Stamford, CT 06901".
- **Notice period:** "To terminate a membership, you must provide advance notice to Life Time in accordance with your General Terms Agreement or Digital Membership Terms, as applicable." The number of days: not stated on the page. (The 30-day notice on source 2 is for suspending club access and inactivating members, not for cancelling.)
- **Minnesota timing (source 1):** "If you terminate, your membership will terminate at the end of the membership term in which you provided the club with notice of termination. If your membership is at-will without a defined membership term, then your membership will terminate immediately, unless you indicate a future effective date of termination."
- **Fees:** A general cancellation fee: not stated on the page. "If you do not provide timely advanced notice, you must continue to pay monthly membership dues and will continue to have center or digital access, as applicable." Minnesota: "The club may not impose a termination fee or any other liability on you for termination."
- **First days, all members except Minnesota (source 1):** "If we receive your notice within 7 days of activation of your membership (or a certain number of days as allowed by law) or prior to the opening of your center, we will refund your paid Joining Fees and Membership Dues."

## 4. EoS Fitness

**Is the Dallas address for all states? No.** None of the agreements read says that one address applies to all states. The Dallas address appears only in the archived Southern California agreement. The October 2026 Arizona and Texas agreements both use Phoenix.

**Sources:**
1. [EoS Terms & Conditions](https://www.eosfitness.com/tnc). Page date: none shown on the visible text; hidden metadata says modified 2026-12-28 18:34 IST. Read 2026-12-29 22:52 IST.
2. [EoS Fitness Arizona month-to-month agreement, PDF](https://marketingsftp.blob.core.windows.net/non-website-assets/20261023-AZ-month-to-month.pdf). Page date: "Arizona 10/26/2026". Read 2026-12-29 22:57 IST.
3. [EoS Fitness Texas month-to-month agreement, PDF](https://marketingsftp.blob.core.windows.net/non-website-assets/20261023-TX-month-to-month.pdf). Page date: "EōS Fitness TX 10/26/2026". Read 2026-12-29 22:57 IST.
4. **Archived:** [EoS Fitness SoCal agreement terms, Wayback Machine](https://web.archive.org/web/20260121154021id_/https://join.socal.eosfitness.com/agreement-terms/), snapshot **2026-01-21 17:40 IST**. Page date: none shown. Read 2026-12-29 22:57 IST.
5. [EoS Privacy & Overarching Policies](https://www.eosfitness.com/privacy-policy). Read 2026-12-29 22:54 IST.

Sources 2 and 3 are blank EoS Fitness agreement forms, but they are hosted on a storage domain, not on eosfitness.com. I did not find the link from the EoS pages I read to these files. Treat them as EoS's own documents with that caveat, and confirm against a member's agreement.

- **Ways to cancel, Arizona and Texas (sources 2 and 3):** "IF YOU CHOOSE TO CANCEL THIS AGREEMENT, YOU MUST EITHER: PHYSICALLY GO TO AN EōS FITNESS CLUB AND PERSONALLY CANCEL, SEND OR DELIVER A SIGNED AND DATED WRITTEN NOTICE OF CANCELLATION BY FIRST-CLASS MAIL TO 3200 N. CENTRAL AVE., SUITE 2225, PHOENIX, AZ 85012, EMAIL A NOTICE OF CANCELLATION FROM AN EMAIL ADDRESS ON FILE WITH THE HEALTH STUDIO TO [email], OR CANCEL ONLINE AT https://myiclubonline.com/." (Texas wording quoted; Arizona has the same wording and the address "3200 N. Central Ave., Suite 2225, Phoenix, AZ 85012", with a line break in "FIRST- CLASS".)
- **Ways to cancel, archived SoCal (source 4):** "Send or deliver a signed and dated written notice of cancellation by first-class mail to 5005 LBJ Freeway, Suite 1150, Dallas, TX 75244, or email a notice of cancellation from an email address on file with the health studio to [email]."
- **Mailed letter:** Yes, first-class mail, signed and dated.
- **Certified mail:** Not required for an ordinary cancellation in the sources read. Texas special cases do name it. Death or total and permanent disability (source 3): "THE WRITTEN NOTICE MUST BE MAILED BY CERTIFIED MAIL TO THE FOLLOWING ADDRESS: EōS FITNESS AT 3200 N. CENTRAL AVE., SUITE 2225, PHOENIX, AZ 85012; VIA EMAIL [...]". The same Texas agreement also names certified mail, among other methods, for closure or relocation of the club. Separately, revoking payment authorization mentions "certified mail". Neither Arizona nor Texas mentions Dallas.
- **Mailing address:**
  - Arizona and Texas (2026): **3200 N. Central Ave., Suite 2225, Phoenix, AZ 85012**. The Arizona form calls this the "Eos Fitness Corporate Headquarters Address".
  - Southern California (archived January 2026): **5005 LBJ Freeway, Suite 1150, Dallas, TX 75244**. The current privacy policy also uses a Dallas address, for privacy requests: "5005 Lyndon B Johnson Fwy, #1150, Dallas, TX 75244". That page is about privacy, not cancellation.
  - Other states: not read.
- **Notice period (sources 2, 3 and 4):** "You the Buyer, may cancel this Agreement by giving a minimum thirty (30) days notice prior to your next scheduled dues payment." Source 1: "Memberships are month to month and require 30 days’ advance notice to cancel, as described in the EōS Membership Agreement."
- **Fees:** A general cancellation fee: not stated on the page. Source 1: "a non-refundable, non-cancellable $59.99 annual fee apply". Texas and archived SoCal, for cancellation after moving: "Member may be charged a predetermined fee not exceeding one-hundred dollars ($100), or, if more than half the life of the contract has expired, such person may be charged a predetermined fee not exceeding fifty dollars ($50)". Arizona refunds: "after midnight of the fifth operating day after receiving a copy of this Agreement no refunds shall be made for membership dues prepaid, except as follows". Texas uses "the third business day" in the same clause.

## 5. Crunch

**Sources:**
1. [Crunch FAQ](https://www.crunch.com/faq). Page date: none shown. Read 2026-12-29 22:52 IST.
2. [Crunch Terms of Use](https://www.crunch.com/terms-of-use). Read 2026-12-29 22:57 IST. It does not add a membership cancellation method.

- **Ways to cancel:** "Some clubs offer online cancellation through your Member Portal under Manage Membership." "Otherwise, contact your club directly by phone or in person." Also: "You can either stop by or call your home gym to learn about their cancellation policy."
- **Crunch+ only:** "How do I cancel Crunch+ ?" The answer sends members to the Crunch+ website and says: "Canceling your Crunch+ subscription will  not affect your Crunch gym membership."
- **Mailed letter:** not stated on the page. Certified mail: not stated on the page.
- **Mailing address:** not stated on the page. The FAQ gives "Crunch, LLC PO Box 481 Elmsford, NY 10523" only as the answer to "What is the Crunch corporate address and telephone number?" It does not say cancellations can be sent there.
- **Notice period:** "Cancellation policies vary by location based on state and local guidelines." A number of days: not stated on the page.
- **Fees:** Cancellation fee: not stated on the page. Refunds: "The only valid reason for a refund is if you cancel within the first few days of having your membership (each state has laws for this grace period) OR if we missed your request by some extenuating circumstance."

## 6. Anytime Fitness (US)

**Sources:**
1. [Anytime Fitness FAQs](https://www.anytimefitness.com/faqs) (en-US). Page date: none shown; hidden metadata says modified 2024-12-06 13:43 IST. Read 2026-12-29 22:52 IST.
2. [Anytime Fitness Contact Us](https://www.anytimefitness.com/contact) (en-US). Page date: none shown; hidden metadata says modified 2025-04-16 12:49 IST. Read 2026-12-29 22:52 IST.

- **Ways to cancel (source 1):** "All cancellation policies are outlined in the membership agreement for each location. The agreement covers the cost to cancel, how to cancel and more information on any additional termination fees you may incur."
- **Ways to cancel (source 2):** "As each club is independently owned and operated, and each state has different cancellation policies, please review your Membership Agreement prior to contacting your home club. Your specific cancellation policy will be outlined on that agreement." "If you have concerns about canceling your membership, contact your home club directly." The second sentence is about contacting the club, not explicitly about mailing a cancellation.
- **Mailed letter:** not stated on the page. Certified mail: not stated on the page.
- **Mailing address:** not stated on the page.
- **Notice period:** not stated on the page.
- **Fees:** no amount stated; see the source 1 quote referring to the agreement.

## 7. Gold's Gym

**Sources:**
1. [Gold's Gym Cancellation Request](https://www.goldsgym.com/cancellation-request/). Page date: none shown; hidden metadata says updated 2025-08-27 16:04 IST. Read 2026-12-29 22:54 IST.
2. [Gold's Gym Pacific Northwest cancel requests](https://www.goldsgym.com/williams/cancel-requests/) (one franchise region only). Page date: none shown; hidden metadata says modified 2026-08-19 19:46 IST. Read 2026-12-29 22:52 IST.
3. [Gold's Gym New Braunfels cancellation link](https://www.goldsgym.com/cancellation-link-new-braunfels/). Page date: none shown; hidden metadata says updated 2026-04-09 00:06 IST. Read 2026-12-29 22:57 IST.

- **Ways to cancel (source 1):** An online cancellation request form, after selecting a gym. If another gym is selected: "please use the following specific link provided by your gym owner, as each location manages cancellations individually".
- **Ways to cancel (source 2):** "Cancel your membership online:", through myiclubonline.com. This applies only to members of six named clubs; otherwise "we kindly request that you get in touch with your home gym directly for assistance." Kid's Club add-on only: the page asks members to email.
- **Ways to cancel (source 3):** "Cancellations for this location must take place at the gym. Please proceed to the gym to process cancellation."
- **Mailed letter:** not stated on the page. Certified mail: not stated on the page. The phrase "a letter from a physician" on source 2 is a medical document, not a mailing method.
- **Mailing address:** not stated on the page.
- **Notice period (source 2 only):** "Month-to-Month: Can be canceled with a 30-day notice required that may include one (1) final billing." "Bi-weekly Month-to-Month: Can be canceled with a 30-day notice that may include two (2) final billings."
- **Fees (source 2 only):** "Installment: Cannot be canceled during your initial term unless you can provide proof of move more than 25-miles from the club and you will be required to pay an early termination fee of $125.00. Or if you can provide a letter from a physician stating you have a permanent disability."
- No nationwide Gold's Gym cancellation policy was found on the pages read.

## 8. AARP

The requested page, [How To Cancel Your AARP Membership](https://help.aarp.org/s/article/cancel-my-aarp-membership), did not load without JavaScript. See "Needs a signed-out browser read".

**Sources read:**
1. [AARP Membership FAQs](https://www.aarp.org/membership/faqs/). Page date: none shown; hidden metadata says modified 2026-09-17 17:34 IST. Read 2026-12-29 22:54 IST.
2. [AARP Membership](https://www.aarp.org/membership/). Page date: none shown; hidden metadata says modified 2026-12-23 15:07 IST. Read 2026-12-29 22:58 IST.

- **Ways to cancel:** not stated on the pages read. Source 1: "it’s risk-free and can be canceled at any time." Source 2: "Cancel anytime." Source 1, about changing **automatic renewal** (not necessarily cancelling the membership): "If you need to make any changes to your payment method or automatic renewal status you may call us at [phone] or email us at [email]." It also describes changing payment online.
- **Mailed letter:** not stated on the page. Certified mail: not stated on the page.
- **Mailing address:** not stated on the page.
- **Notice period:** not stated on the page. Source 1: cancellable "at any time".
- **Fees:** not stated on the page.

**Search-result excerpts only, not a direct read.** A web search on 2026-12-29 returned short excerpts from AARP's own help pages:
- Requested help page (search result dated 2026-11-12): lists "Chat with a representative by selecting the CHAT icon on the right" and the start of "Call us toll-f...". The rest of the list was not returned.
- [Another AARP help article](https://help.aarp.org/s/article/cancellation-refund) (search result dated 2026-10-28): "you can cancel your membership and receive a prorated refund."
- Third-party sites give different mailing addresses for AARP. They were not used.

## 9. DIRECTV

**Sources:**
1. [DIRECTV Residential Terms of Service](https://www.directv.com/legal/directv-residential-terms-of-service/). The page itself returned no text without JavaScript; the terms were read from the [public document that this page loads](https://privacyportal-directv-cdn.my.onetrust.com/3b914375-b2e4-4a25-878c-eefaa1367c68/privacy-notices/a663d792-8659-4bc8-84ee-c638c1226c70-en-us.json). Page date: "Effective as of April 13, 2025, until replaced." Read 2026-12-29 22:57 IST. Applies to "DIRECTV residential customers".
2. [DIRECTV cancel help](https://www.directv.com/customer/cancel-help). Page date: none shown. Read 2026-12-29 22:54 IST.

- **Ways to cancel (source 1, section 4.a):**
  - MyFree DIRECTV: "You don’t need to cancel. If You don’t want to receive the programing any more, just uninstall the App from Your devices and delete any other copy You have." 
  - Streaming App Only: "You can chat with Us online to cancel Your Service by going to www.directv.com or You can call Us at [phone] and speak to an agent to cancel Your Service."
  - Streaming App + Equipment and Satellite: "You can call Us at [phone] and speak to an agent to cancel Your Service. If You are a customer in a state that requires it, such as NY, IL, or CO, You may click to cancel online www.directv.com ."
- **Ways to cancel (source 2):** "If you get your DIRECTV service over the internet (no satellite dish) sign in and select "Cancel service"."
- **Mailed letter:** not listed in section 4.a. The terms do not say expressly that a letter is refused. Whether certified mail is required: not stated on the page.
- **Mailing address:** for cancellation, not stated on the page. The terms give a mailing address only for a notice of dispute, which is a different purpose.
- **Notice period:** no advance notice period stated. "Your cancellation is effective on the last day of the billing cycle in which You cancel." Source 1 also gives early rights for some services, for example Streaming App + Equipment: "You can cancel Your Service within 14 days of purchase for any reason."
- **Fees:** "The maximum ETF is $480, prorated at $20 per month over 24 months." For existing Satellite customers who add or upgrade leased equipment: "The ETF is $10 per month for each remaining month left on Your Term Commitment when Your Service is cancelled." "You will not receive a prorated credit or refund for any partial periods or Content You did not watch when Your Service is cancelled, unless prohibited by law." Equipment non-return fees may also apply.

## 10. SiriusXM

**Sources:**
1. [SiriusXM Customer Agreement](https://www.siriusxm.com/customer-agreement). Page date: "Last Updated: June 5, 2025". Read 2026-12-29 22:52 IST.
2. [SiriusXM Manage or Cancel Service](https://www.siriusxm.com/help/manage-or-cancel-service). Page date: none shown. Read 2026-12-29 22:52 IST.

- **Ways to cancel (source 1, section 4):** "All Subscriptions may be cancelled by phone or online chat as follows:". "In certain circumstances or where required by law, you may be permitted to cancel through other means." "Streaming (App-Only) Subscriptions through siriusxm.com may be cancelled any time (except for scheduled or emergency maintenance) by logging into your online account at siriusxm.com/myaccount and following the cancellation instructions." Podcast+ subscriptions powered by Supporting Cast can be cancelled through the Podcast+ online account.
- **Ways to cancel (source 2):** "To cancel your subscription you can either:" go to the Subscriptions tab in the Online Account Center, chat with an agent, or call.
- **Third-party billing:** "You must manage and cancel your Subscription directly with that External Service." Source 2 lists Apple, Google Play, Roku, T-Mobile and other providers.
- **Does not cancel:** "Uninstalling our app, selling or trading in your vehicle, or not using the Service (or any part thereof) does not cancel your Subscription."
- **Mailed letter:** not listed in section 4, "HOW TO CANCEL". The agreement does not expressly say a letter is refused. It has three related mentions of mail:
  - General contact: "If you wish to contact us by mail, write to: Sirius XM Care, PO Box 33174, Detroit, MI 48232."
  - Section 14, general notices: "Your notices to us will be deemed given when we receive them at the telephone number or, in writing at the postal address, in Section 8(e) above." This clause refers to Section 8(e); the mailing address quoted above is in the text under "e. Billing Disputes".
  - A letter is named specifically only to prevent a Free Access Plan: "You may request at any time that your radio not be activated by SiriusXM with this Plan after your Trial or paid Subscription ends by mailing a letter to Sirius XM Care, PO Box 33174, Detroit, MI 48232, Attention: No Free Access Subscription."
  - Certified mail for cancellation: not stated on the page.
- **Mailing address for cancellation:** not stated on the page. General postal contact: **Sirius XM Care, PO Box 33174, Detroit, MI 48232**.
- **Notice period:** "You must cancel at least 24 hours before your upcoming renewal date to avoid being automatically renewed and charged for a new Subscription Period." Audio: "Your cancellation will become effective at the end of your current Subscription Period (i.e., billing cycle), and no refunds or credits will be given for any partial period, except as provided below or as required by law."
- **Fees:** "Cancellation fees or early termination fees may be charged in connection with certain offers." Refunds: monthly audio subscriptions cancelled within seven days of the start, and non-monthly audio subscriptions cancelled within thirty days of the start or a renewal charge, "are eligible for a pro-rata refund, if requested."

## 11. ADT

**Sources:**
1. [How Do I Cancel My ADT Monitoring?](https://help.adt.com/s/article/How-Do-I-Cancel-My-ADT-Monitoring). Page date: none shown in the text read. Read 2026-12-29 22:54 IST, with WebFetch.
2. [ADT Monitoring Terms and Conditions](https://www.adt.com/about-adt/legal/monitoring-terms-and-conditions). Page date: none shown. Read 2026-12-29 22:56 IST, with WebFetch.

- **Ways to cancel (source 1):** "For your security, we cannot accept cancellation requests via email." If the system was purchased online: MyADT, "click Account > Manage Subscriptions, and fill out the cancellation form"; or ADT+, "click Billing > under Manage Subscriptions click Cancel Subscription and fill out the cancellation form." "If you do not see a cancellation form, you did not purchase your system online. Please call [phone]."
- **Ways to cancel (source 2):** "I may terminate my service by calling ADT at [phone]."
- **Mailed letter:** neither page expressly says that a mailed cancellation letter is accepted. Certified mail for cancellation: not stated on the page. Source 2 mentions written notice in these cases:
  - Price increase: "then I may terminate this Contract effective thirty (30) days after ADT's receipt of my written notice of termination."
  - A separate QSP plan: it renews "unless terminated by either party's written notice at least thirty (30) days before the end of the then-current term."
- **Mailing address:** for cancellation, not stated on the page. Source 2 gives a Boca Raton address only for a "Notice of Dispute".
- **Notice period (source 2):** "This Contract will automatically renew for successive thirty (30)-day terms unless terminated by either party at least thirty (30) days before the end of the current term. If terminated, this Contract ends on the last day of the then-current term."
- **Fees (source 2):** "IF I CANCEL SERVICE OR OTHERWISE TERMINATE THIS CONTRACT DURING ITS INITIAL TERM [...] I WILL PAY ADT 75% OF THE TOTAL REMAINING MONTHLY CHARGES". The omitted part refers to cancellation by ADT under paragraph 20(B). "NO CONTRACT TERMINATION CHARGES ARE DUE IF I TERMINATE, OR IF ADT CANCELS, DURING THE THIRTY (30)DAY RENEWAL PERIOD(S)."

## 12. Xfinity

**Is there an official page with a cancellation mailing address? I did not find one.** None of the official pages below gives a postal address for cancelling Xfinity services. Forum posts were not used.

**Sources:**
1. [Xfinity cancel page](https://www.xfinity.com/cancel). Page date: none shown. Read 2026-12-29 22:52 IST.
2. [Xfinity Residential Services Agreement](https://www.xfinity.com/corporate/customers/policies/subscriberagreement). Page date: none shown. Read 2026-12-29 22:54 IST.
3. [What to know when canceling your Xfinity services](https://www.xfinity.com/support/articles/important-information-when-canceling-services). Page date: none shown; hidden metadata says modified 2026-08-29 02:47 IST. Read 2026-12-29 22:52 IST.
4. [Comcast Xfinity subscriber agreement, Pennsylvania, PDF](https://assets.xfinity.com/assets/dotcom/learn/Files/FEDCM-MIG/Batch-1/PDF/pages/secureagreement/Comcast_Xfinity%20Subscriber%20Agreement%20PENNSYLVANIA%202025_ID.pdf). PDF metadata modified 2025-06-06. Read 2026-12-29 22:58 IST. Its text extraction is poor because of the page layout. It includes early-cancellation notices for home security, which say the notice "must be sent by first class mail or delivered to the Company’s address as set forth in the Notice of Cancellation provided to you".

- **Ways to cancel (source 1):** "Call us at [phone], schedule a call or visit an Xfinity Store to cancel your service."
- **Ways to cancel (source 2):** "You must notify us that you want to terminate in one of the ways listed on xfinity.com/cancel ."
- **Mailed letter:** not listed among the cancellation methods. The pages do not say expressly that a letter is refused. Certified mail for cancellation: not stated on the page.
- **Mailing address:** for cancellation, not stated on the page. Source 2 gives "Comcast, 1701 John F. Kennedy Boulevard, Philadelphia, PA 19103-2838" for a **Notice of Dispute**, and a similar Philadelphia address for opting out of arbitration. Neither is described as a cancellation address.
- **Notice period (source 2):** "If your Services are not subject to a minimum term agreement, you may terminate the Services and this Agreement for any reason at any time." "Applicable fees and charges for the Services may accrue until the Services have been disconnected, all Xfinity Equipment has been returned, and this Agreement has been terminated". Xfinity may also "continue all Services (or any part of them) through the end of the billing cycle in which we received your notice".
- **Fees:** "If your Services are subject to a minimum term agreement, and you terminate all or any portion of the Services under the minimum term agreement before the end of the minimum term, you may be charged an early termination fee." The terms add: "Review your minimum term agreement for additional details." Source 3: "You may see charges on your final bill for any rental equipment that has not been returned."

## Comparison with the letters code

Of the 12 companies, only **Life Time** has a company page in `letters/companies.py:13-176`. **SiriusXM** is named there as excluded on purpose (`letters/companies.py:8`). The other ten have no company-specific data in `letters/`. LA Fitness (`letters/companies.py:17`, PO Box 54170, Irvine, CA 92619) is not one of the 12 and was not rechecked.

**Differences found:**
1. **Life Time, new members in Minnesota:** `letters/companies.py:82` says that if Life Time gets the notice within 7 days of the start, it refunds the joining fee and dues. On the official page, that 7-day section is headed "Membership Termination Rights for All Members Except Minnesota Members". Minnesota's initial right is to cancel before midnight "of the seventh business day after you sign this contract", with a return of "any payments you have made".
2. **Life Time, when a new member's notice counts:** `letters/companies.py:83` says generally that "Life Time counts the day it receives your notice." This matches the general 7-day rule. For Connecticut's initial cancellation, the official page says the notice "must be delivered or mailed before midnight of the third business day after you sign this contract", so mailing within that period is enough.
3. **Life Time, free online cancellation:** `letters/companies.py:78` says "Online is free." The Life Time pages read do not say this in those words, and they state no fee for online cancellation either. Unsupported wording, not a direct contradiction.
4. **Life Time, Connecticut address:** `letters/companies.py:80` sends every letter to the member's own center. This matches the general rule. It does not mention the separate Stamford address that Life Time gives for Connecticut members' initial three-business-day cancellation. An omission for a narrow case, not a contradiction of the general rule.

**Consistent:**
- Life Time's main cancellation methods (`letters/companies.py:78-79`), notice period (`letters/companies.py:81`) and who may cancel (`letters/companies.py:84`) match the official policy.
- SiriusXM is excluded as "phone or chat" (`letters/companies.py:8`), which matches its main cancellation methods. For completeness, SiriusXM's help page also offers the online account, and its agreement has the general notice clause quoted in section 10.

**Generic letter templates to review (no company named):**
- `letters/library.py:201-205`, the generic internet, phone and TV cancellation letter, says "We print and mail your written cancellation." and lets the customer choose an end date: "Please cancel all services on my account number {account}, effective {when}." DIRECTV and Xfinity do not list mail as a cancellation method, and DIRECTV says cancellation is effective on the last day of the billing cycle.
- `letters/library.py:55` (generic gym) and `letters/library.py:207-211` (generic home security) are general templates. They name none of these companies and prefill no company address, so no direct conflict.

## Needs a signed-out browser read

| Company | Page | Reason |
|---|---|---|
| AARP | <https://help.aarp.org/s/article/cancel-my-aarp-membership> | Live page, with curl, HTTP GET and WebFetch, returned only "Loading" or a CSS error. The Wayback snapshot of 2026-05-12 returned the same empty page. |
| AARP | <https://help.aarp.org/s/article/cancellation-refund> | Same JavaScript-only page. The Wayback snapshot of 2025-02-19 was also empty. |
| 24 Hour Fitness | <https://www.24hourfitness.com/company/faq> | Redirected to <https://www.24hourfitness.com/search?verticalUrl=faqs.html>, which needs JavaScript. A 2022 archive of the FAQ was also empty. The member account cancellation link on `/members/cancel` was not opened because it leads to the member account. |
| EoS Fitness | <https://join.socal.eosfitness.com/agreement-terms/> | WebFetch: the connection dropped. curl: TLS handshake failure. Only the archived copy from 2026-01-21 was read, so the current California address is not confirmed. |
| Crunch (franchise help center) | <https://crunchfitness-fitfusion.zendesk.com/hc/en-us/articles/41330924932243-General-Membership-Cancellations> | curl got HTTP 403 (Cloudflare challenge). This is a franchise help center, not crunch.com; the main Crunch FAQ was read. |
| Gold's Gym | <https://www.goldsgym.com/join-online-abc-authorization-terms/> | curl got HTTP 403 (Cloudflare). Lower priority: another Gold's payment-authorization page was read through WebFetch. |

Read successfully through another route, so no browser read is required unless DOM wants to confirm the displayed page: Planet Fitness (curl 403, WebFetch worked), DIRECTV (curl 403, the terms were read from the document the page loads) and ADT (one help URL worked through WebFetch; that help page showed no date in the text read).

## AARP (browser read, as asked in DOM's 23:15 answer)
Read 29 Dec 2026, 23:14-23:16 Israel, in a signed-out Chrome Guest window (JavaScript page). Screenshots kept off the repo.
- **Page:** https://help.aarp.org/s/article/cancel-my-aarp-membership (article date shown: Nov 12, 2026).
- **Ways to cancel (exact):** "Chat with a representative by selecting the CHAT icon on the right"; "Call us toll-free at 1-800-514-4564"; "You may send a cancellation request by standard mail in a note to the address below:"
- **Mailing address (exact):** "SPS North America / Attn: AARP Cancel Membership / 5951 Luckett Ct. Bldg. A / El Paso, TX 79932-1873"
- **So:** a mailed letter is accepted, by standard mail. The page links to separate steps for a deceased member. It states no online self-cancel, no notice period and no refund terms.
- **Refund page:** https://help.aarp.org/s/article/cancellation-refund ("Do I Get a Refund if I Cancel My Membership?", dated Oct 28, 2026). Its title loaded but the body stayed empty after waiting, a reload and a fresh Guest window, so its refund terms are **not read**.
