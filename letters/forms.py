"""US official forms that go by paper, with the one address each goes to. The customer fills in the free official form and uploads it;
the address is ours and cannot be changed on the page. No network, no storage.

Only forms with one fixed mailing address for everyone are here. Read on the official page (work order 21, 29 Dec 2026,
docs/requests/data/official-forms-2026-12.csv). read: the day the address was read there; before live it is read again.
Left out on purpose: forms whose address depends on the state or the case (8822, 8822-B, 843, 8832, 4506-T, 2848, 8821, 9465,
SS-4, 3911, 4506-T-EZ, 4868, 1099-NEC, 56, 8379, 1040-X, 2553, SF-180, CMS-1490S): a later step asks for the state. Forms that go
to the address in an IRS letter or to a local office (12203, 12153, 12277, G-1145, CMS-1763, CMS-40B, CMS-L564): the customer's own
upload covers them. Addresses with no street line (14039, 15227, Fresno): until the printer accepts one in test. VA 20-10206 asks for a
handwritten signature, so a printed copy is never enough. Forms that need a check, an original, a photo or a notary are never here."""
import library

READ = "2026-12-29"
FORMS = {   # slug: number, title, what it is for, official PDF, free online way or "", the address
    "irs-ss-8": ("IRS Form SS-8", "Determination of Worker Status", "Ask the IRS to decide whether a worker is an employee or an independent contractor.",
                 "https://www.irs.gov/pub/irs-pdf/fss8.pdf", "",
                 ("IRS Form SS-8 Determinations", "PO Box 630", "Stop 631", "Holtsville", "NY", "11742-0630"),
                 ["Do not send it with your tax return. It goes to this office alone."]),
    "irs-911": ("IRS Form 911", "Request for Taxpayer Advocate Service Assistance", "Ask the Taxpayer Advocate Service for help with an IRS problem you could not resolve.",
                "https://www.irs.gov/pub/irs-pdf/f911.pdf", "",
                ("IRS Taxpayer Advocate Service", "7940 Kentucky Dr", "MS 11 G", "Florence", "KY", "41042"),
                ["The form also lists fax and other ways to send it. Mail is one of them."]),
    "irs-8857": ("IRS Form 8857", "Request for Innocent Spouse Relief", "Ask the IRS to relieve you from tax owed on a joint return because of your spouse or former spouse.",
                 "https://www.irs.gov/pub/irs-pdf/f8857.pdf", "",
                 ("Internal Revenue Service", "PO Box 120053", "", "Covington", "KY", "41012"),
                 ["Do not send it with your tax return.", "Supporting papers go as copies, never originals: add them to the same PDF."]),
    "va-21-4138": ("VA Form 21-4138", "Statement in Support of Claim", "Send VA more information to support a claim.",
                   "https://www.vba.va.gov/pubs/forms/VBA-21-4138-ARE.pdf", "https://www.va.gov/forms/21-4138/submit-statement-to-support-claim/",
                   ("VA Evidence Intake Center", "PO Box 4444", "", "Janesville", "WI", "53547-4444"),
                   []),
}


def kinds():
    return {f"form-{slug}": {
        "path": f"/form/{slug}", "fields": (), "file": True, "group": library.FORMS, "read": READ,
        "to": dict(zip(("to_name", "to_line1", "to_line2", "to_city", "to_state", "to_zip"), office)),
        "title": f"Mail {number} ({title})", "company": office[0],
        "about": f"Print and mail {number}, {title}, to the address the form gives. Upload your filled-in PDF. By regular or Certified Mail.",
        "intro": f"{purpose} Fill in the official form, save it as a PDF, and we print it and mail it to the address the form gives.",
        "tips": ([f"A free way online: {online}. Mail is for when you want paper or cannot use it."] if online else [])
                + [f"Get the official form here: {pdf}. Fill it in on your computer or by hand and scan it.",
                   "Sign the form where it asks, then save or scan it as a PDF. We print your file as it is, so the office gets a printed copy of your signature.",
                   *tips, "This form asks for your Social Security number. We erase your file a day after it is mailed.",
                   "Choose Certified Mail when a date matters, so you have proof of when it was mailed."],
    } for slug, (number, title, purpose, pdf, online, office, tips) in FORMS.items()}
