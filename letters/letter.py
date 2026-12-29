"""The letter: which kinds exist, checking what the customer typed, the words, and the PDF. No network, no storage."""
import datetime, re, time

from fpdf import FPDF

import timeshare

KINDS = {
    "upload": {
        "path": "/upload", "fields": (),
        "title": "Mail a PDF",
        "company": "Name of the person or company",
        "intro": "Choose a PDF from your phone or computer: a form, a letter, copies. We print it, put it in an envelope and mail it.",
        "tips": ["We print your file as it is, in black and white, and add one page in front with both addresses.",
                 "Up to 9 pages, US Letter size, up to 5 MB. From 5 pages we print on both sides.",
                 "Filled in a form? Open the saved file once more and check that your answers are in it.",
                 "Regular mail is enough for most letters. Choose Certified Mail when you may need proof."],
    },
    "any": {
        "path": "/letter", "fields": ("body",),
        "title": "Mail any letter",
        "company": "Name of the person or company",
        "intro": "Type your letter on your phone. We print it, put it in an envelope and mail it.",
        "tips": ["Write it the way it should read. We print your words and add nothing.",
                 "Regular mail is enough for most letters. Choose Certified Mail when you may need proof."],
    },
    "gym": {
        "path": "/cancel/gym", "fields": ("account", "note"),
        "title": "Cancel a gym membership by mail",
        "thing": "membership",
        "company": "Gym name",
        "intro": "Many gyms only accept a cancellation in writing. Fill in a few details and we print the letter, put it in an envelope and mail it.",
        "tips": ["Use the address your contract gives for cancellations. It is often your home club, not head office.",
                 "Check your contract for a notice period, so you know which charge is the last one.",
                 "Keep the tracking number. It shows when the letter was delivered."],
    },
    "service": {
        "path": "/cancel/service", "fields": ("account", "note"),
        "title": "Cancel a subscription or service by mail",
        "thing": "service",
        "company": "Company name",
        "intro": "For companies that make you call, wait or write. Fill in a few details and we print and mail a clear cancellation letter.",
        "tips": ["Use the address in your contract or on your latest bill.",
                 "Add your account number, so they can find you at once.",
                 "Keep paying until the company confirms the end date, or ask your bank what your options are."],
    },
    # Requests the two cancellation leaders have no page for (work order 16, knowledge/0034). Mail is accepted, not required.
    "hoa": {
        "path": "/request/hoa-records", "fields": ("account", "note"),
        "title": "Ask your HOA for its records by mail",
        "company": "Association name",
        "labels": {"account": "Lot, unit or account number", "note": "Records you want to see"},
        "intro": "Owners may ask to see the association's records: budgets, minutes, contracts, reserves. Fill in a few details and we print and mail your written request.",
        "tips": ["Use the address of the association or its management company that your HOA documents or statement give.",
                 "Name the records you want, for example the last two budgets and board minutes since January.",
                 "Certified Mail with Return Receipt gives you a dated signature, which some states treat as proof it arrived."],
    },
    "mortgage": {
        "path": "/request/mortgage-error", "fields": ("account", "note"), "need": ("note",),
        "title": "Tell your mortgage servicer about an error, by mail",
        "company": "Mortgage servicer name",
        "labels": {"account": "Loan number", "note": "The error, in a few lines"},
        "intro": "A wrong late fee, a payment not applied, an escrow mistake. Describe it and we print and mail a written notice of error to your servicer.",
        "tips": ["Send it to the address your servicer names for notices of error. It is often on your statement or website, and it is not the payment address.",
                 "Say what is wrong, the dates and the amounts. Keep it to the facts.",
                 "Keep the tracking number and a copy. Ask a housing counselor or a lawyer if you need advice."],
    },
}
KINDS.update(timeshare.kinds())
PATHS = {k["path"]: name for name, k in KINDS.items()}
STATES = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA "
          "RI SC SD TN TX UT VT VA WA WV WI WY").split()
_ZIP = re.compile(r"\d{5}(-\d{4})?")
# name: (label, longest, required)
FIELDS = {
    "from_name": ("Your full name", 40, True), "from_line1": ("Your street address", 64, True),
    "from_line2": ("Apartment or unit", 64, False), "from_city": ("City", 40, True),
    "from_state": ("State", 2, True), "from_zip": ("ZIP code", 10, True),
    "to_name": ("Name", 40, True), "to_line1": ("Street address", 64, True),
    "to_line2": ("Suite or department", 64, False), "to_city": ("City", 40, True),
    "to_state": ("State", 2, True), "to_zip": ("ZIP code", 10, True),
    "account": ("Member or account number", 40, False), "note": ("Anything to add", 400, False),
    "body": ("Your letter", 2000, True), "signed": ("Day you signed", 10, False),
}


def clean(kind, raw, now=None):
    """(values, errors): every field trimmed and checked. `errors` maps a field to a sentence for the customer."""
    values, errors = {}, {}
    for name, (label, longest, required) in FIELDS.items():
        if name in ("account", "note", "body", "signed") and name not in KINDS[kind]["fields"]:
            continue
        label = KINDS[kind].get("labels", {}).get(name, label)
        required = required or name in KINDS[kind].get("need", ())
        lines = [" ".join(x.split()) for x in str(raw.get(name, "")).splitlines()]
        v = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() if name == "body" else " ".join(" ".join(lines).split())
        if name.endswith("_state"):
            v = v.upper()
        values[name] = v
        if required and not v:
            errors[name] = f"{label} is missing."
        elif len(v) > longest:
            errors[name] = f"{label} can be up to {longest} characters."
        elif not _printable(v):
            errors[name] = f"{label} has a character we cannot print. Please use English letters."
        elif v and name.endswith("_state") and v not in STATES:
            errors[name] = "Please choose a US state."
        elif v and name.endswith("_zip") and not _ZIP.fullmatch(v):
            errors[name] = "A ZIP code has 5 digits, like 10001."
    if "signed" in values and "signed" not in errors:
        day = _date(values["signed"])
        if not day or day > _today(now):
            errors["signed"] = "Please give the day you signed, not a later one."
        elif late(kind, values, now):
            errors["signed"] = ("Too few days are left for us to print and mail this in time, so we do not take the order. "
                                "Take a letter to a post office yourself today, by Certified Mail, and keep the receipt.")
    if kind != "upload" and not errors and FPDFLetter(kind, values, datetime.datetime.now(datetime.timezone.utc)).pages_count != 1:
        errors[KINDS[kind]["fields"][-1]] = "The letter must fit on one page. Please make it shorter."
    return values, errors


def _date(v):
    try:
        return datetime.date.fromisoformat(v)
    except ValueError:
        return None


def _today(now):
    """The date in UTC, never behind the customer's own date in the US."""
    return datetime.datetime.fromtimestamp(now if now is not None else time.time(), datetime.timezone.utc).date()


def late(kind, values, now=None):
    """True when the law sets a last day and a letter ordered now could miss it."""
    law = KINDS[kind].get("law")
    return bool(law and values) and not timeshare.in_time(law, _date(values["signed"]), _today(now))


def _printable(v):
    try:
        v.encode("cp1252")
    except UnicodeEncodeError:
        return False
    return v.replace("\n", "").isprintable()


def paragraphs(kind, v):
    """The words. The customer's own, or a plain notice in the customer's name: no legal claims and no advice."""
    if kind == "upload":
        return []
    if kind == "any":
        return v["body"].split("\n")
    if "law" in KINDS[kind]:
        return [f"To {v['to_name']}:", *_timeshare(timeshare.LAWS[KINDS[kind]["law"]], v), "Thank you,", v["from_name"]]
    if kind in REQUESTS:
        return [f"To {v['to_name']}:", *REQUESTS[kind](v), "Thank you,", v["from_name"]]
    thing = KINDS[kind]["thing"]
    account = f" (number {v['account']})" if v["account"] else ""
    out = [f"To {v['to_name']}:",
           f"This letter is my written notice that I am cancelling my {thing}{account}. Please end it on the earliest date my agreement allows.",
           "Please stop all future charges to my payment method after that date, and withdraw any permission I gave for automatic payments."]
    if v["note"]:
        out.append(v["note"])
    out += ["Please confirm the cancellation in writing to my address above, with the end date and any final amount. "
            "If you believe a notice period or a fee applies, please send me the exact part of the agreement.",
            "Thank you,", v["from_name"]]
    return out


def _timeshare(law, v):
    day = _date(v["signed"])
    number = f" Contract number: {v['account']}." if v["account"] else ""
    return [f"On {day:%B} {day.day}, {day.year} I signed a contract to buy a timeshare: {v['note']}.{number}",
            f"This letter is my written notice that I cancel that contract, under {law['law']}.",
            "Please return every payment I made and stop any loan or automatic payment connected to the contract.",
            "Please confirm the cancellation and the refund in writing to my address above."]


def _hoa(v):
    unit = f" (lot, unit or account {v['account']})" if v["account"] else ""
    out = [f"I am an owner in the association{unit}. This letter is my written request to inspect and copy the association's official records."]
    if v["note"]:
        out.append(f"The records I ask for: {v['note']}")
    return out + ["Please tell me in writing, within the time the law and the association's documents allow, when and where I may inspect them, "
                  "or mail copies to my address above. If there is a charge for copies, please tell me the amount before you make them."]


def _mortgage(v):
    loan = f"Loan number: {v['account']}" if v["account"] else "Please find my loan under my name and the address above."
    return [loan,
            "This letter is a written notice of error under the Real Estate Settlement Procedures Act (12 U.S.C. 2605(e) and 12 CFR 1024.35).",
            f"The error I believe has occurred: {v['note']}",
            "Please correct the error, or look into it and tell me in writing why you believe no error occurred, with the documents you relied on. "
            "Please confirm in writing that you received this letter."]


REQUESTS = {"hoa": _hoa, "mortgage": _mortgage}


def address(v, side):
    lines = [v[side + "_name"], v[side + "_line1"], v[side + "_line2"], f"{v[side + '_city']}, {v[side + '_state']} {v[side + '_zip']}"]
    return [x for x in lines if x]


class FPDFLetter:
    """US Letter, one page. The printer adds both addresses in the empty top part, so `preview` draws them and the print file does not."""
    TOP = 3.6           # inches kept free for the addresses

    def __init__(self, kind, values, day, preview=False):
        pdf = FPDF(unit="in", format="Letter")
        pdf.core_fonts_encoding = "cp1252"
        pdf.set_creation_date(day)
        pdf.set_margins(1, 1, 1)
        pdf.set_auto_page_break(True, 0.8)
        pdf.add_page()
        if preview:
            pdf.set_font("Helvetica", size=10)
            for side, y in (("from", 0.6), ("to", 2.1)):
                for i, text in enumerate(address(values, side)):
                    pdf.set_xy(0.75, y + i * 0.18)
                    pdf.cell(6, 0.18, text)
        pdf.set_font("Times", size=12)
        pdf.set_xy(1, self.TOP)
        pdf.cell(6.5, 0.25, f"{day:%B} {day.day}, {day.year}")
        pdf.set_xy(1, self.TOP + 0.45)
        for text in paragraphs(kind, values):
            if text:
                pdf.multi_cell(6.5, 0.22, text, align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(0.13)
        self.pages_count = pdf.page_no()
        self.bytes = bytes(pdf.output())
