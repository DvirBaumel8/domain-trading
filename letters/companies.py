"""Companies people want to leave, one page each: what the company itself says about cancelling, and where a letter goes. Data only.

Rules: a company is here only when DOM or Gavriel read its own page or contract (`source`, `read`), and that text accepts a written cancellation.
Facts are said in our own words and nothing is added from memory or from another site. The other ways to cancel come first, also when they are free.
`office` is filled in for the customer, who can change it: the contract in their hand wins. No office: the address is in their own contract.
`proof`: the company asks for certified mail, so regular mail is not sold. No logos, and never a word that we are connected to them.
Read each page again every six months. Left out on purpose: American Home Shield (its contract takes a cancellation by phone only) and
Consumer Reports (two addresses on its own site that do not agree)."""
import library

COMPANIES = {
    "la-fitness": {
        "name": "LA Fitness", "what": "gym membership", "side": "Gym name",
        "office": ("LA Fitness", "PO Box 54170", "", "Irvine", "CA", "92619"),
        "short": "You can cancel by letter, at the front desk of a club, or in your online account. The online account is free.",
        "facts": (("Ways to cancel", "A mailed written notice, in person at a club, or your online account. Your agreement may give more ways."),
                  ("Where a letter goes", "PO Box 54170, Irvine, CA 92619."),
                  ("Which mail", "LA Fitness recommends registered or certified mail, and keeping a record."),
                  ("When payments stop", "A notice postmarked at least 5 business days before your next billing date should mean no more billing. Closer than that, you may be billed once more, and LA Fitness says it refunds it."),
                  ("Possible fee", "If your agreement has a first term of three months or more and you want to end before it is over, a termination fee applies.")),
        "asked": (("Can I still use the gym after I cancel?", "Yes, for the time you already paid for. LA Fitness says prepaid dues are used up first."),
                  ("How early should I order?", "The printer needs up to 2 business days before USPS has your letter. Order at least 8 business days before your next billing date.")),
        "source": "https://www.lafitness.com/Pages/MembershipQuestions.aspx", "read": "2026-12-29"},
    "vasa-fitness": {
        "name": "VASA Fitness", "what": "gym membership", "side": "Gym name", "proof": True,
        "office": ("VASA Fitness", "1259 S 800 E", "Member Services", "Orem", "UT", "84097"),
        "short": "You can cancel in the VASA app, in its help center, by email or by certified mail. The first three are free. A certified letter is for people who want proof of delivery.",
        "facts": (("Ways to cancel", "The VASA mobile app, support.vasafitness.com, an email to support@vasafitness.com, or a letter by certified mail."),
                  ("Where a letter goes", "Member Services, VASA Fitness, 1259 S 800 E, Orem, UT 84097."),
                  ("Which mail", "Certified mail. VASA names it, so we do not offer regular mail here."),
                  ("When payments stop", "There is a 30-day notice period. Payments that fall inside it are still taken."),
                  ("Possible fee", "$25 if you cancel in the first six months, unless your employer's wellness plan paid for part of it.")),
        "asked": (("I joined a few days ago. Can I get out?", "VASA says you can cancel without penalty until midnight of the third business day after you signed. A letter ordered here may be too late for that: use the app or email the same day."),
                  ("Does this cancel personal training too?", "No. VASA has separate rules and fees for personal training. Ask your club.")),
        "source": "https://vasafitness.com/rules-regulations/", "read": "2026-12-29"},
    "equinox": {
        "name": "Equinox", "what": "club membership", "side": "Club name",
        "short": "You can cancel in the club, by mail, by email, by phone or in your online account. Email and the online account are free.",
        "facts": (("Ways to cancel", "With a club manager, by mail, by email to Cancellations@Equinox.com, by phone with Equinox Concierge, or in your account on Equinox.com."),
                  ("Where a letter goes", "To the address in your own Membership Agreement. Equinox does not print one address for all members. No copy? Ask Concierge@equinox.com for it."),
                  ("When payments stop", "The notice period depends on your state. It is in your agreement."),
                  ("Only going away?", "Equinox also lets you freeze a membership for a time.")),
        "asked": (("What is the One Park Avenue address?", "Equinox gives One Park Avenue, New York, for its coaching, Pilates and spa packages. For the membership itself, use the address in your agreement."),
                  ("My dues just went up. Does it matter?", "Equinox says that in some states you may have more rights if you cancel soon after an increase. Your agreement tells you.")),
        "source": "https://www.equinox.com/faq", "read": "2026-12-29"},
    "carshield": {
        "name": "CarShield", "what": "vehicle service contract", "side": "Administrator in your contract", "sample": "Example Administrator, LLC",
        "short": "Your contract is run by an administrator, a separate company named on its first pages. The letter goes to that company, not to CarShield.",
        "facts": (("Ways to cancel", "The sample monthly contract we read asks you to cancel in writing, to the administrator."),
                  ("Where a letter goes", "To the administrator in your contract. If it is American Auto Shield, LLC: 1597 Cole Boulevard, Suite 200, Lakewood, CO 80401."),
                  ("Money back", "In that contract, a full refund in the first month if you made no claim. In a later month, the unused days, less claims paid and a $50 fee. Your state may have its own rules."),
                  ("Other contracts", "CarShield sells contracts of more than one kind. Yours decides: look for the part called Cancellation.")),
        "asked": (("Where do I find the administrator?", "In the definitions at the start of the contract, under Administrator or Obligor."),
                  ("Do I have to send the mileage?", "Some contracts ask for the odometer reading. If yours does, add it in the last field.")),
        "source": "https://carshield.com/policies/AAS%20Platinum%20M2M.pdf", "read": "2026-12-29"},
}


def kinds():
    return {f"company-{slug}": {
        "path": f"/cancel/{slug}", "slug": slug, "group": library.CANCEL, "company": c["side"],
        "title": f"Cancel {c['name']} by mail",
        "about": f"How to cancel {c['name']}: the ways the company accepts, where a letter goes and when payments stop. We print and mail the letter for you.",
        "intro": f"What {c['name']} says about cancelling, and a ready letter that we print and mail for you.",
        "start": dict(zip(("to_name", "to_line1", "to_line2", "to_city", "to_state", "to_zip"), c["office"])) if "office" in c else {},
        "fields": ("account", "note"), "need": (), "labels": {"account": "Contract number" if slug == "carshield" else "Member number", "note": "Anything to add"},
        "lines": library._cancel(c["what"]),
        "tips": ["Your own agreement comes first. If it gives another address or another way, follow it.",
                 f"Write your name as {c['name']} has it, and add your number, so they find you at once.",
                 "Watch your bank statement until the company confirms the end date in writing.", library.KEEP],
    } for slug, c in COMPANIES.items()}
