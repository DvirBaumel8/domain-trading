"""The letter: which kinds exist, checking what the customer typed, the words, and the PDF. No network, no storage."""
import datetime, re, time

from fpdf import FPDF

import companies
import forms
import library
import timeshare

KINDS = {
    "upload": {
        "path": "/upload", "fields": (),
        "title": "Mail a PDF, a Word file or photos", "search": "Mail a PDF online: we print it and send it by USPS",
        "company": "Name of the person or company",
        "intro": "Choose a file from your phone or computer, or take photos of the pages: a form, a letter, copies. We print them, put them in an envelope and mail them.",
        "tips": ["More than one address? On the next page you can send the same file to up to four more, in one payment.", "We print your pages as they are, in black and white, and add one page in front with both addresses.",
                 "Up to 60 pages. A PDF or a Word file must be US Letter size. From 5 pages we print on both sides, and a long one goes in a large flat envelope.",
                 "Filled in a form? Open the saved file once more and check that your answers are in it.",
                 "Regular mail is enough for most letters. Choose Certified Mail when you may need proof."],
    },
    "any": {
        "path": "/letter", "fields": ("body",),
        "title": "Mail any letter", "search": "Mail a letter online: type it, we print and send it",
        "company": "Name of the person or company",
        "intro": "Type your letter here. We print it, put it in an envelope and mail it.",
        "tips": ["More than one address? On the next page you can send the same letter to up to four more, in one payment.", "Write it the way it should read. We print your words as they are, under the two addresses and the date.",
                 "Regular mail is enough for most letters. Choose Certified Mail when you may need proof."],
    },
}
KINDS.update({key: {"group": group, "path": path, "title": title, "company": company, "intro": intro, "lines": lines, "tips": tips,
                    "fields": tuple(f for f, _, _ in fields), "labels": {f: label for f, label, _ in fields}, "need": tuple(f for f, _, need in fields if need)}
              for key, (group, path, title, company, intro, fields, lines, tips) in library.LETTERS.items()})
KINDS.update(timeshare.kinds())
KINDS.update(companies.kinds())
KINDS.update(forms.kinds())
PATHS = {k["path"]: name for name, k in KINDS.items()}


def takes_file(kind):
    """The customer's own PDF is printed: the plain upload, and an official form."""
    return kind == "upload" or bool(KINDS[kind].get("file"))


def open_kinds(cfg):
    """What the site offers. A letter that names a law nobody has read on its official page is shown in the demo only."""
    def offered(name, k):
        return "group" not in k or cfg.offer == "all" or (cfg.offer == "plain" and "law" not in k and (k["group"] in library.PLAIN or name in library.OPENED))
    return {name: k for name, k in KINDS.items() if offered(name, k) and not (cfg.live and library.unread(name))}


STATES = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA "
          "RI SC SD TN TX UT VT VA WA WV WI WY").split()
_ZIP = re.compile(r"\d{5}(-\d{4})?")
_NUMBER = r"(\d{1,3}(,\d{3})+|\d+)"
_SHAPES = {"amount": (re.compile(_NUMBER + r"(\.\d{2})?"), "Please write the amount in numbers, like 350 or 350.00."),
           "miles": (re.compile(_NUMBER), "Please write the miles in numbers, like 42,000."),
           "email": (re.compile(r"[^@\s,;<>\"]+@[^@\s,;<>\"]+\.[A-Za-z]{2,}"), "Please check your email address."),
           "vin": (re.compile(r"[A-HJ-NPR-Z0-9]{17}"), "A VIN has 17 letters and numbers. It is on your registration.")}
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
    "when": ("Date", 40, False), "amount": ("Amount in dollars", 12, False), "vin": ("Vehicle VIN", 17, False), "miles": ("Miles", 9, False),
    "extra": ("Details", 80, False), "email": ("Your email", 100, False),
}


def is_email(text):
    return len(text) <= FIELDS["email"][1] and bool(_SHAPES["email"][0].fullmatch(text))


def clean(kind, raw, now=None):
    """(values, errors): every field trimmed and checked. `errors` maps a field to a sentence for the customer."""
    values, errors = {}, {}
    raw = {**raw, **KINDS[kind].get("to", {})}         # an official form goes where the form says, whatever was sent
    for name, (label, longest, required) in FIELDS.items():
        if not name.startswith(("from_", "to_")) and name != "email" and name not in KINDS[kind]["fields"]:
            continue
        label = KINDS[kind].get("labels", {}).get(name, label)
        required = required or name in KINDS[kind].get("need", ())
        lines = [" ".join(x.split()) for x in str(raw.get(name, "")).splitlines()]
        v = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() if name == "body" else " ".join(" ".join(lines).split())
        if name.endswith("_state") or name == "vin":
            v = v.upper()
        if name == "amount":
            v = v.lstrip("$ ")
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
        elif v and name in _SHAPES and not _SHAPES[name][0].fullmatch(v):
            errors[name] = _SHAPES[name][1]
    if "signed" in values and "signed" not in errors:
        day = _date(values["signed"])
        if not day or day > _today(now):
            errors["signed"] = "Please give the day you signed, not a later one."
        elif late(kind, values, now):
            errors["signed"] = ("Too few days are left for us to print and mail this in time, so we do not take the order. "
                                "Take a letter to a post office yourself today, by Certified Mail, and keep the receipt.")
    if not takes_file(kind) and not errors and FPDFLetter(kind, values, datetime.datetime.now(datetime.timezone.utc)).pages_count != 1:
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


def _stop(text, filled):
    """One full stop at the end: theirs and ours are not two, and "What happened: ..." does not end without one."""
    filled = re.sub(r"(?<!\.)\.\.$", ".", filled)
    return filled + "." if re.search(r": \{\w+\}$", text) and filled[-1].isalnum() else filled


def manners(kind):
    """How the letter opens and closes. A letter to a friend or a grieving family is not a letter to an office."""
    k = KINDS[kind]
    return ("Dear {to_name},", "Warmly,") if k.get("group") == library.PEOPLE else (f"To {k.get('greet') or '{to_name}'}:", "Thank you,")


def paragraphs(kind, v):
    """The words. The customer's own, or a plain notice in the customer's name: no legal claims and no advice."""
    if takes_file(kind):
        return []
    if kind == "any":
        return v["body"].split("\n")
    if "law" in KINDS[kind]:
        return [f"To {v['to_name']}:", *_timeshare(timeshare.LAWS[KINDS[kind]["law"]], v), "Thank you,", v["from_name"]]
    lines = [_stop(text, text.format(**v)) for field, text in KINDS[kind]["lines"] if not field or v[field]]
    first, last = manners(kind)
    return [first.format(**v), *lines, last, v["from_name"]]


def _timeshare(law, v):
    day = _date(v["signed"])
    number = f" Contract number: {v['account']}." if v["account"] else ""
    return [f"On {day:%B} {day.day}, {day.year} I signed a contract to buy a timeshare: {v['note']}.{number}",
            f"This letter is my written notice that I cancel that contract, under {law['law']}.",
            "Please return every payment I made and stop any loan or automatic payment connected to the contract.",
            "Please confirm the cancellation and the refund in writing to my address above."]


def address(v, side):
    lines = [v[side + "_name"], v[side + "_line1"], v[side + "_line2"], f"{v[side + '_city']}, {v[side + '_state']} {v[side + '_zip']}"]
    return [x for x in lines if x]


def day(t):
    """US Pacific, so that no letter carries tomorrow's date."""
    return datetime.datetime.fromtimestamp(t, datetime.timezone(datetime.timedelta(hours=-8)))


def written(d):
    return f"{d:%B} {d.day}, {d.year}"


class FPDFLetter:
    """US Letter, one page. The printer adds both addresses in the empty top part, so `preview` draws them and the print file does not."""
    TOP = 3.6           # inches kept free for the addresses

    def __init__(self, kind, values, day, preview=False, record=None):
        pdf = FPDF(unit="in", format="Letter")
        pdf.core_fonts_encoding = "cp1252"
        pdf.set_creation_date(day)
        pdf.set_margins(1, 1, 1)
        pdf.set_auto_page_break(True, 0.8)
        pdf.add_page()
        if record:
            self._record(pdf, *record)
            pdf.add_page()
        if preview:
            pdf.set_font("Helvetica", size=10)
            for side, y in (("from", 0.6), ("to", 2.1)):
                for i, text in enumerate(address(values, side)):
                    pdf.set_xy(0.75, y + i * 0.18)
                    pdf.cell(6, 0.18, text)
        pdf.set_font("Times", size=12)
        pdf.set_xy(1, self.TOP)
        pdf.cell(6.5, 0.25, written(day))
        pdf.set_xy(1, self.TOP + 0.45)
        for text in paragraphs(kind, values):
            if text:
                pdf.multi_cell(6.5, 0.22, text, align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(0.13)
        self.pages_count = pdf.page_no()
        self.bytes = bytes(pdf.output())

    @staticmethod
    def _record(pdf, title, rows):
        """One page of facts about a mailed letter, for the customer to keep or to show a bank."""
        pdf.set_font("Times", size=22)
        pdf.cell(6.5, 0.5, title, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(0.2)
        for name, text in rows:
            pdf.set_font("Helvetica", "B", 10)
            pdf.cell(6.5, 0.22, name, new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", size=11)
            pdf.multi_cell(6.5, 0.2, text, align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(0.12)
