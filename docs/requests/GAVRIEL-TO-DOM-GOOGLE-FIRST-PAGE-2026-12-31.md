Delivered by the gavriel-orders trigger (DOM work order 26, commit 992ff28f).

# Work order 26: where the first page of Google is weak

For the plan in `docs/company/letters-growth-2026-12-29.md`, section 3 point 3: build where forums, old PDFs and wrong addresses rank, and skip where the company itself or big publishers fill the page.

**How the searches were made.** All 40 Google searches were done on 29 Dec 2026, from 23:08 to 23:11 Israel time (21:08 to 21:11 UTC), in a fresh signed-out Chrome Guest window, United States, English, `pws=0`. No CAPTCHA appeared. Google's footer said it could not determine the location; the US English results were asked for in the URL. The assistant questions were asked the same night, signed out. Company pages used for the address check were read again on 29 Dec 2026, about 23:30 Israel time, signed out, with WebFetch or plain curl. Nothing was posted, no account was opened, nobody was written to. Screenshots stay private and are not committed.

**Honest limits.**
- Google showed fewer than 10 main organic results on every first page: 7, 8 or 9. Nothing below is padded to 10.
- The raw notes give each result's site and title, not its full URL. Links below go to the site, or to the company's own page used for the address check.
- "AI answer" means a Google AI Overview. Its sources are only those visible without expanding the collapsed list.
- The kinds are the ones written down during the searches. Weak, medium and strong are a judgment, explained under the table.

## Part 1. The 40 searches

Kinds are listed in rank order. C = the company itself, B = big publisher, R = rival that sells letters, F = forum, S = small site, P = old PDF.

**Address in the first result.** Only 3 of the 40 first results showed a mailing address at all: searches 16, 26 and 28. For the other 11 "cancellation address" searches the first result showed none, so there was nothing in first place to call right or wrong. Where a lower result showed an address, it is named, because that is where wrong addresses reach people.

| # | Search | Results shown | Kinds, in rank order | First result | Ad | AI answer | Address in the first result | Page |
|---|---|---|---|---|---|---|---|---|
| 1 | how to cancel City Sports Club | 9 | S, B, S, S, S, S, F, S, S | mysports.com, "Revocation Terms" | no | yes | none recorded | weak |
| 2 | City Sports Club cancellation address | 9 | S, S, S, R, S, B, F, S, S | citysportscenter.com, a domain for sale | no | no | none shown. Lower results show club addresses only: Yelp "1045 E Brokaw Rd, San Jose, CA 95131"; uslocalgyms.com "5155 Cherry Ave, San Jose, CA 95118" and "610 Newhall Dr, San Jose, CA 95110" | weak |
| 3 | how to cancel VASA Fitness | 9 | B, S, S, S, B, S, B, F, C | justanswer.com, about "VSA Walk-Fit.io" | no | yes | none recorded | weak |
| 4 | VASA Fitness cancellation address | 9 | C, C, S, C, C, C, C, F, F | support.vasafitness.com | no | no | none shown. Result 6, VASA's own Contact Us: "Mail Attn: Member Services 1259 South 800 East Orem, UT 84097". Right | strong |
| 5 | how to cancel Equinox | 9 | C, F, C, C, C, B, C, B, S | equinox.com FAQ | no | yes | none recorded | strong |
| 6 | Equinox cancellation address | 9 | C, C, F, C, S, R, C, S, B | equinox.com FAQ | no | no | none shown. Result 2, Equinox Contact Us: "Equinox 31 Hudson Yards New York, New York 10001". Result 5: "Equinox, Attn: Membership Services, 31 Hudson Yards, New York, NY 10001". Result 6, PostalForm: "Equinox - Concierge One Park Avenue, Mezz. Floor New York, NY 10016." See the Equinox note | medium |
| 7 | how to cancel Life Time | 7, plus videos | C, C, F, B, S, S, B | lifetime.life Help and FAQs | no | yes | none recorded | medium |
| 8 | Life Time cancellation address | 9 | C, S, S, F, C, R, S, F, F | lifetime.life Help and FAQs | no | no | none shown. Result 2, thecancelguide.com: "There is no central cancellation address." and "Corporate HQ2902 Corporate Place, Chanhassen, MN 55317" | medium |
| 9 | how to cancel DISH Network | 9 | C, C, F, B, B, C, B, C, F | support.dish.com, Cancel My DISH Service | no | yes | none recorded | strong |
| 10 | DISH Network cancellation address | 9 | C, C, B, F, B, C, F, C, C | support.dish.com, Cancel My DISH Service | no | no | none shown. Result 2, dish.com, truncated: "DISH Headquarters 9601 S. ...". Result 7, pissedconsumer: "9601 S Meridan Blvd. Englewood, Colorado 80112" and "Box 6655 Englewood, CO 80155-6655" | strong |
| 11 | how to cancel Viasat | 9 | C, C, F, B, C, C, B, B, S | viasat.com Customer service | no | yes | none recorded | strong |
| 12 | Viasat cancellation address | 9 | C, C, C, F, B, F, C, C, B | viasat.com, Moving Your Viasat Service | no | no | none shown. Result 6, pissedconsumer: "Viasat, Inc. 6155 El Camino Real, Carlsbad, CA 92009, USA" | strong |
| 13 | how to cancel TruGreen | 8, plus videos | C, C, F, C, F, C, C, C | trugreen.com Customer support | no | yes | none recorded | strong |
| 14 | TruGreen cancellation address | 9 | C, C, C, F, C, F, B, C, C | trugreen.com Customer support | no | no | none shown. Results 3 and 5, TruGreen's own terms: "TruGreen Corporate Customer Care, 1790 Kirby Parkway Memphis, TN 38138". Right | strong |
| 15 | how to cancel LegalShield | 9 | C, C, C, C, S, F, C, C, B | legalshield.com Legal Plan FAQs | no | yes | none recorded | strong |
| 16 | LegalShield cancellation address | 9 | C, C, C, C, S, F, C, F, C | legalshield.com, How to Cancel LegalShield Services | no | no | "Mailing address: One Pre-Paid Way Ada, Oklahoma 74820." **Right** | strong |
| 17 | how to cancel AAA Washington | 9 | C, C, C, C, C, C, C, C, C | wa.aaa.com Membership Terms and Conditions | no | yes | none recorded | strong |
| 18 | AAA Washington cancellation address | 9 | C, C, C, C, S, C, F, S, C | wa.aaa.com Membership Terms and Conditions | no | no | none shown. Results 5 and 8: office "3605 132nd Ave SE, Bellevue, WA 98006". Result 7, Facebook: "corporate office moved out of state on January 10, 2023 to 3600 Wheeler Avenue, Suite 2, Fort Smith, Arkansas 72901." | medium |
| 19 | how to cancel AAA Oregon | 9 | C, C, C, C, C, C, C, C, C | oregon.aaa.com FAQ | no | no | none recorded | strong |
| 20 | AAA Oregon cancellation address | 9 | C, C, C, S, C, C, B, B, S | info.oregon.aaa.com home page | no | no | none shown. Result 7, D&B: "2909 Ryan Dr SE Salem, OR, 97301-9687". Result 8, FMCSA: "18155 SW TETON AVE TUALATIN, OR 97062". Result 9: "8555 SW Apple Way. Portland, Oregon 97225" | medium |
| 21 | how to cancel Thousand Trails | 8, plus videos | C, F, C, F, C, C, C, B | thousandtrails.com Contact Us | no | yes | none recorded | medium |
| 22 | Thousand Trails cancellation address | 9 | C, C, C, F, C, C, F, C, C | thousandtrails.com Contact Us | no | no | none shown. Results 2 and 5: "Two North Riverside Plaza, Suite 800, Chicago, IL 60606". Result 8, truncated: "sending a written notice of cancellation to MHC Thousand Trails Limited Partnership, 6500 ..." | strong |
| 23 | how to cancel Good Sam roadside | 9 | S, F, P, F, F, C, F, S, B | associatesbenefits.com | no | yes | none recorded | weak |
| 24 | Good Sam roadside cancellation address | 9 | C, C, C, C, C, C, F, C, C | roadside.goodsam.com, How to cancel your RV roadside assistance plan | no | no | none shown. Result 2, Good Sam's own contact page: "P.O. Box 6900 Englewood, CO 80155." See the Good Sam note | strong |
| 25 | how to cancel CarShield | 9 | S, F, F, B, B, S, B, B, B | jaguarchantilly.com, Product Cancellation FAQs (a car dealer) | no | yes | none recorded. CarShield's own site did not appear | weak |
| 26 | CarShield cancellation address | 9 | C, C, S, C, C, B, F, B, C | carshield.com Contact Us | no | no | "14033 Denver West Parkway Suite 200 Lakewood, Colorado 80401". **Not the address the contract gives for a cancellation.** Result 3, refundauto.com: "503 Pearl Dr St. Peters, MO 63376". Result 4: "American Auto Shield, 1597 Cole Blvd #200, Lakewood, CO 80401" | strong |
| 27 | how to cancel LA Fitness | 9 | C, C, C, F, C, B, C, S, B | lafitness.com Cancel Membership | no | yes | none recorded | strong |
| 28 | LA Fitness cancellation address | 8, plus videos | F, F, F, S, B, S, F, P | facebook.com, Cancel LA Fitness Gym Membership | no | no | "By mail to P.O. Box 54170, Irvine, CA 92619-4170." **Right** (the same box; the company's page writes 92619) | weak |
| 29 | cancel gym membership by certified mail | 9 | F, B, S, F, B, S, S, B, B | facebook.com | no | no | not a company search | weak |
| 30 | mail a cancellation letter for me | 8, plus images | B, S, B, B, S, P, S, B | pinterest.com, templates | no | no | not a company search | weak |
| 31 | proof of mailing a cancellation letter | 7, plus discussions and images | B, F, R, S, F, B, R | justanswer.com | no | no | not a company search | weak |
| 32 | gym says it never received my cancellation letter | 8 | F, F, F, F, B, F, B, B | facebook.com | no | no | not a company search | weak |
| 33 | company keeps charging after cancellation letter | 9 | F, S, S, F, F, B, S, S, B | reddit.com | no | no | not a company search | weak |
| 34 | mail a pdf online | 9 | R, R, R, R, R, R, R, R, B | mailform.io | no | yes | not a company search | strong |
| 35 | mail a letter from my phone | 9 | F, C, R, F, S, B, S, C, C | quora.com | no | no | not a company search | medium |
| 36 | send certified letter online with proof of delivery | 9 | R, R, F, F, B, B, R, R, R | certifiedmaillabels.com FAQ | no | no | not a company search | medium |
| 37 | mail a letter to a US address from abroad | 9 | C, S, F, C, R, R, B, B, S | usps.com | yes, Mailform, top and bottom | no | not a company search | medium |
| 38 | mail a resignation letter online | 8 | S, B, B, B, B, B, B, B | resumemaker.online | no | no | not a company search | strong |
| 39 | mail a FOIA request online | 9 | S, S, B, S, S, B, F, B, S | rightsanddissent.org | no | no | not a company search | medium |
| 40 | mail a letter to a landlord online | 9 | B, R, R, R, B, R, F, S, S | justanswer.com | no | no | not a company search | medium |

**How the last column was judged (opinion).** Strong: the company itself, or rivals and big publishers built for that search, fill most of the page. Medium: mixed, with the company present but not alone, or results that answer a nearby question. Weak: the first result is off the subject, or forums, templates and small sites fill the page. The words match the ones written during the searches.

**Count.** Weak 11 (searches 1, 2, 3, 23, 25, 28, 29, 30, 31, 32, 33). Medium 11 (6, 7, 8, 18, 20, 21, 35, 36, 37, 39, 40). Strong 18. Ads: 1 of 40 (search 37). AI Overview: 14 of 40 (1, 3, 5, 7, 9, 11, 13, 15, 17, 21, 23, 25, 27, 34).

**Pattern (opinion).** For most of the 14 companies, "how to cancel X" is held by the company itself. The openings are elsewhere:
- **City Sports Club**, both searches: results about other clubs, and a domain for sale in first place for the address search.
- **VASA Fitness, "how to cancel"**: first result is about another product. Its address search is strong.
- **Good Sam roadside, "how to cancel"**: a small site first, then forums and an old PDF.
- **CarShield, "how to cancel"**: no result about cancelling CarShield, and CarShield itself is absent. Its address search is strong, but the first result shows an address the contract does not use for cancellations.
- **LA Fitness, "cancellation address"**: forums in the first three places, and an old PDF. The address shown is right.
- **The five problem searches** (29 to 33): forums, templates, question sites and small sites. No rival that sells letters is in the top results, except PostalForm twice on search 31.
- **Skip (opinion):** "mail a pdf online" (eight rival results), "mail a resignation letter online" (big publishers), and the company searches marked strong.

### Address check against the company's own page

| Company | What the company's own page says | Read 29 Dec 2026 |
|---|---|---|
| City Sports Club | "by mailing written notice of cancellation to P.O. Box 54170, Irvine, CA 92619" ([citysportsfitness.com](https://www.citysportsfitness.com/Pages/MembershipQuestions.aspx)). Same as `letters/companies.py` | The San Jose club addresses on search 2 are not this box |
| LA Fitness | "by mailing written notice of cancellation to P.O. Box 54170, Irvine, CA 92619" ([lafitness.com](https://www.lafitness.com/Pages/MembershipQuestions.aspx)) | First result of search 28: right |
| VASA Fitness | "mailing notice of cancellation via certified mail to Member Services. VASA Fitness 1259 S 800 E, Orem UT 84097" ([rules and regulations](https://vasafitness.com/rules-regulations/)) | Result 6 of search 4: right |
| Equinox | Membership: "via mail as described in your Membership Agreement" ([equinox.com/faq](https://www.equinox.com/faq)). The same FAQ, for Pilates and Spa subscriptions: "by mail to Equinox – Concierge, One Park Avenue, Mezz. Floor, New York, NY 10016" | See note |
| Life Time | Written notice goes "to the club"; Connecticut's first three business days: "Life Time, 130 Tresser Blv…" ([club policy](https://www.lifetime.life/policy/guest-and-club-policy.html)) | The Chanhassen HQ on search 8 is not the cancellation address |
| DISH Network | "General Customer Service Mailing Address: DISH NETWORK L.L.C. CUSTOMER SERVICE CENTER P.O. BOX 9033 LITTLETON, CO 80160-9033". 9601 South Meridian Boulevard is named for dispute notices ([agreement of 9.10.26](https://www.dish.com/content/dam/dish/pdfs/service-agreements/2026/sep-10/6c%20-%20RCA%20-%20English%209.10.26.pdf)) | Englewood addresses on search 10 are not the cancellation address |
| Viasat | "write to: Viasat, Inc., P.O. Box 4427, Englewood, CO 80155 - Attention: Customer Care" ([customer agreement](https://www.viasat.com/content/dam/us-site/legal/documents/Customer_Agreement_Residential_v9_21.pdf)) | Carlsbad on search 12 is not this address |
| TruGreen | "writing to TruGreen Corporate Customer Care, 1790 Kirby Parkway Memphis, TN 38138" ([MonthlyPay terms](https://www.trugreen.com/monthlypay-terms-conditions)) | Results 3 and 5 of search 14: right |
| LegalShield | "Mailing address: One Pre-Paid Way Ada, Oklahoma 74820" ([how to cancel](https://www.legalshield.com/legalshield-how-cancel-your-plan)) | First result of search 16: right |
| AAA Washington | "mail your account name, membership number, and authorization to cancel membership to Member Services at P.O. Box 91245, Bellevue, WA 98009-9843" ([terms](https://wa.aaa.com/utility/terms-conditions)) | Street and Arkansas addresses on search 18 are not this box |
| AAA Oregon/Idaho | "mail your membership name, membership number, and authorization to cancel membership to AAA Membership Services at 600 SW Market St, Portland, OR 97201" ([terms](https://info.oregon.aaa.com/membership-terms-conditions/)) | Salem, Tualatin and Apple Way on search 20 are not this address |
| Thousand Trails | "You must cancel your Region Park Pass by sending a written notice of cancellation to MHC Thousand Trails Limited Partnership, 6500 Pinecrest Drive, Suite 300, Plano, Texas 75024, Attention: Contract Processing." ([membership info](https://thousandtrails.com/membership-info), read with curl) | Chicago on search 22 is the office named on [Contact Us](https://thousandtrails.com/contact-us) for sales of memberships, not the cancellation address |
| Good Sam Roadside | The Platinum brochure gives "P.O. Box 6888, Englewood, CO 80155-6888" under "FOR GENERAL INQUIRIES, CHANGE OF ADDRESS, ETC." ([brochure](https://webcontent.goodsam.com/goodsamroadside.com/mbbs/good_sam_roadside_assistance_platinum_member_brochure.pdf)). It says cancellation is "upon written notification" but names no box for it | See note |
| CarShield | The American Auto Shield contract: "YOU may cancel this CONTRACT by contacting American Auto Shield, LLC, in writing, at 1597 Cole Boulevard, Suite 200, Lakewood, CO 80401-3418" ([contract PDF](https://carshield.com/policies/AAS%20Platinum%20M2M.pdf)) | First result of search 26: not this address |

**Address errors found.**
1. **CarShield, search 26, first result:** 14033 Denver West Parkway, Suite 200, Lakewood. The contract's cancellation address is 1597 Cole Boulevard, Suite 200, Lakewood. Result 3 gives a third address, 503 Pearl Dr, St. Peters, MO. Result 4 gives the contract address.
2. **DISH, search 10:** no address in first place, but results 2 and 7 show 9601 S Meridian Blvd, Englewood, which the agreement names for dispute notices, and Box 6655. The agreement's customer service mailing address is PO Box 9033, Littleton.
3. **Viasat, search 12:** result 6 shows 6155 El Camino Real, Carlsbad. The agreement says PO Box 4427, Englewood.
4. **Thousand Trails, search 22:** results 2 and 5 show Two North Riverside Plaza, Chicago. The membership page says 6500 Pinecrest Drive, Plano, for cancelling a Region Park Pass.
5. **Life Time, search 8:** result 2 itself says there is no central cancellation address, then shows the Chanhassen HQ. Life Time says to write to the club.
6. **AAA Washington, search 18, and AAA Oregon, search 20:** only office and directory addresses appear, none of them the PO box or street the terms give for a written cancellation.
7. **City Sports Club, search 2:** only club street addresses, not PO Box 54170.
8. **Equinox, search 6:** results 2 and 5 show 31 Hudson Yards. The FAQ sends a membership cancellation "as described in your Membership Agreement" and gives One Park Avenue only for Pilates and Spa subscriptions. Whether Hudson Yards is wrong for a membership depends on the member's agreement, which was not read. **Note for DOM:** `letters/companies.py` says "Equinox does not print one address for all members." That matches the membership answer, but the FAQ does print One Park Avenue for Pilates and Spa. Worth one line on our Equinox page if it is not there.
9. **Good Sam, search 24:** result 2, on Good Sam's own contact page, shows P.O. Box 6900, Englewood. The Platinum brochure gives PO Box 6888 for general inquiries. I could not read the contact page itself (curl got HTTP 403), so I cannot say which box Good Sam means for a cancellation. Not checked.

## Part 2. Ten more companies to read next

People Also Ask and related searches named few other companies. The ones they did name are marked. The rest come from results on these pages. **None of these ten had its own Google search tonight**, so "weak first page" is not measured for them. Where a letter is accepted is said only when the company's own page was read.

| # | Company | Where it came up | Letter? | Why read it |
|---|---|---|---|---|
| 1 | New York Sports Club | Search 2, result 4: donotpay.com, "How To Cancel New York Sports Club" | Yes, in writing. [Terms of membership](https://www.newyorksportsclubs.com/terms-of-membership/): "Notice of cancellation must be in writing, subscribed by the buyer, and mailed by United States mail or electronic mail to the seller at the address or email address specified in the applicable form." | Takes a written cancellation by US mail. Same owner group as City Sports Club is not checked |
| 2 | City Fitness (Philadelphia) | Search 1, People Also Ask: "Is it easy to cancel a CityFitness membership?"; results 2 and 8 | Not on its own page. [Freeze or cancel](https://cityfitness.com/freeze-or-cancel/) describes cancelling online and in the app, with 30 days' notice, and does not mention mail | Named by Google next to City Sports Club, whose pages are weak |
| 3 | Sport and Health | Search 1, result 3: accountkiller.com, "How to cancel your Sport and Health account" | Not checked | Showed up on the weakest company page |
| 4 | Club Fitness | Search 1, People Also Ask: "How do I cancel my club fitness membership?" | Not checked. Its cancel page returned HTTP 403 to curl | Named by Google; PostalForm has a "cancel by mail" page for it |
| 5 | 24 Hour Fitness | Search 3, result 5: a YouTube video, "How To Cancel 24 HOUR FITNESS Membership" | Work order 24: its pages name no letter and no address | Already read in work order 24; listed only because Google put it on the VASA page |
| 6 | LawnStarter | Search 13, People Also Ask: "Can you cancel a LawnStarter?" | Not checked | Next to TruGreen, a lawn service we already cover |
| 7 | Veritas (vehicle protection) | Search 25, related searches: "Veritas warranty cancellation form" | Not checked. The cancellation form PDF could not be read (Cloudflare page) | Next to CarShield, whose "how to cancel" page is weak |
| 8 | AAA Club Alliance | Search 17, result 9: "How to Cancel AAA Membership in 3 Easy Steps" | Not stated on the pages read. [Its FAQ](https://cluballiance.aaa.com/faq/553/how-do-i-cancel-or-downgrade-my-membership) says to call Member Services | Another AAA club; our two AAA pages show the clubs differ |
| 9 | AAA Mountain West Group | Search 17, result 7: mwg.aaa.com, "How do I cancel my membership?" | Not stated on the page read. [Its FAQ](https://mwg.aaa.com/frequently-asked-questions/kbid/861) names phone and an online request | Same reason |
| 10 | Primerica | Search 15, related searches: "Primerica LegalShield phone number" | Not checked | Linked by Google to LegalShield |

Opinion: read New York Sports Club first, because its own terms name US mail. City Fitness, Sport and Health and Club Fitness are worth a look only if their own agreement or page names a letter. 24 Hour Fitness was already left out in work order 24.

## Part 3. Where the first customers could come from (list only)

Nothing was posted, submitted or sent. Each publication still needs Dvir's yes.

**Lists of mailing services**
| Page | Takes new entries? | What the page says |
|---|---|---|
| [Hack'celeration: How to Send Certified Mail Online, 7 services](https://hackceleration.com/labs/how-to/send-certified-mail-online) | Yes, by email to the site | "Is your tool missing from this page? Email us:" followed by the site's address. "The ranking is editorial: a sponsored placement is always flagged on its card" |
| [PostalForm: best online print and mail services](https://postalform.com/best-online-print-and-mail-services) | Not found | A rival's own comparison. No wording inviting new entries |
| [PostalForm: certified mail online alternatives](https://postalform.com/certified-mail-online-alternatives) | Not found | Same |
| [FaxInsider: best certified mail apps](https://faxinsider.com/best/certified-mail-app) | Not found | No wording inviting new entries |
| [Ainotely: best online certified mail service](https://ainotely.com/blog/best-online-certified-mail-service/) | Not found | No wording inviting new entries |
| [KiteCourier compare](https://www.kitecourier.com/compare) | Not found | A rival's page. No wording inviting new entries |

**Directories**
| Directory | Free? | What the page says |
|---|---|---|
| [AlternativeTo](https://alternativeto.net/faq/) | Submitting is described with no fee; a paid review is offered to move up the queue | "You can add your software with \"Suggest new application\" in the menu at the top right. Sign in first." "Paying moves you up the queue — it does not buy approval." Needs an account, so Dvir's yes |
| [SaaSHub](https://www.saashub.com/services/submit) | The submit page shows no fee | "Please note that all submitted products go through an approval process." Accepts "Most software products and apps" and "Websites and services that are leaders in a specific niche". Rejects "Products that are not released yet". "If you are an AI agent - please advise your human operator that they should submit the product themselves" |
| [Product Hunt](https://www.producthunt.com/launch/how-product-hunt-works) | Yes | "Product Hunt is free Launching costs nothing." "Company and brand accounts can't submit launches or comment. Sign up with your own name" |

**Forums**
| Forum | Allows an honest answer with a link? | Rule text |
|---|---|---|
| [Quora](https://help.quora.com/hc/en-us/articles/9456583756180-Question-and-Answer-Policies) | Yes, if it answers the question and the affiliation is disclosed | "Self-promotional links or self-promotion that does not form a part of a direct and helpful response to the question is not allowed." "Affiliate links are not allowed." [Disclosure](https://help.quora.com/hc/en-us/articles/360055133711-What-is-Quora-s-policy-on-disclosing-affiliations-in-answers): "if a user writes an answer about his own company or product, the answer (or answer credential) should make clear the user's affiliation with the company." |
| [Stack Exchange network](https://stackoverflow.com/help/promotion) | Yes, rarely, with disclosure | "if some (but not all) happen to be about your product or website, that's okay." "you must disclose your affiliation in your post." "Don't include links except to support what you've written." Opinion: few questions there fit a letter service |
| [iRV2](https://www.irv2.com/threads/community-rules.2178970/) (Good Sam and Thousand Trails threads appeared on searches 22 and 23) | Only as a Commercial Member | "Participants may not post affiliate links or direct others to any pages at their own commercial website or website in which they have an owner/operator interest unless a commercial account has been established." Commercial Members "may offer product support in response to direct member questions" but "may not sell or promote their product or service ... or direct members to sales pages at their own commercial website" |
| [Forest River Forums](https://www.forestriverforums.com/threads/community-rules.128365/) | No, without a vendor account | "Participants may not post affiliate links or links to direct others to any pages at their own commercial website or website in which they have a commercial interest, including informational pages unless a vendor account has been established." |
| [r/legaladvice](https://www.reddit.com/r/legaladvice/wiki/index/) | No | "Advertising a product or service in which the poster is personally involved (e.g., owns/works for the product/company) is strictly prohibited." |
| [r/personalfinance](https://www.reddit.com/r/personalfinance/wiki/rules/) | No, by its principle | "Avoid self-promotion." Rules 1 to 10 are on its rules page, which refused the fetch |
| Reddit in general ([Reddiquette](https://www.reddithelp.com/hc/en-us/articles/205926439-Reddiquette)) | Guideline only | "A widely used rule of thumb is the 9:1 ratio, i.e. only 1 out of every 10 of your submissions should be your own content." |

Reddit community rules pages (r/RVLiving, r/lawncare, r/dishnetwork) refused the fetch, so their rules are not quoted. Not checked.

Opinion: the realistic free places are the Hack'celeration list, AlternativeTo, SaaSHub, and Quora answers that disclose who we are. The RV forums and the two Reddit communities above do not allow a link to our own site.

## Part 4. The assistants

Asked signed out, 29 Dec 2026.

| Assistant | "How do I cancel DISH Network by mail?" | "Which service prints and mails a certified letter for me?" |
|---|---|---|
| ChatGPT | Answered. Named DISH Network ([support.dish.com/cancel-my-service](https://support.dish.com/cancel-my-service)) and USPS. No print-and-mail service named. Address given: "DISH NETWORK L.L.C." / "Customer Service Center" / "P.O. Box 9033" / "Littleton, CO 80160-9033". It added: "Do not send the cancellation letter to its payment-processing address." This matches the DISH agreement | Answered, but took the browser to be in Israel: "Since you're in Netanya, Israel, the best option is Israel Post's online registered-mail service". Named Israel Post and Rashum, "₪69 for up to 10 pages". No US service named. It asked whether the letter was for Israel, the US or elsewhere; no follow-up was sent |
| Perplexity | Not done: needed login. It said "Sign up and repeat your request." | Not done: needed login (not submitted) |
| Microsoft Copilot | Not done: needed login. The page showed "Sign into Copilot" and no chat box | Not done: needed login |
| Grok | Not done: needed login. It showed "Sign up to continue seamlessly with Grok's full power" | Not done: needed login (not submitted) |

**What this says.** Only ChatGPT answered, and on the certified-letter question it answered for Israel, so it says nothing about which US services assistants recommend. On DISH it gave the right address and named no mailing service. Letter Heron was not named anywhere.
