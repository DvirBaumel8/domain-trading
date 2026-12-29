"""The law of each state on cancelling a new timeshare contract, and whether our mail can still make the date. No network, no storage."""
import datetime

import library

# days: calendar days after signing. read: the day a person or DOM read the official text itself; without it there is no page.
# receipt: the law names certified mail with return receipt as the way to mail it, so nothing less is sold.
# Every state with a page counts a mailed notice from the day it is sent or postmarked (work orders 17 and 18, 29 Dec 2026).
# Left out on purpose: states that give 5 or 6 days (printing takes 2 business days, so a letter from us could be late);
# states whose law does not say when a mailed notice counts (Maine, checked in its statutes and rules); states whose
# official text could not be opened (Georgia, Tennessee, New York, Washington). Before live a lawyer reads the
# document-preparer and law-business rules of California (6400), Arizona (ACJA 7-208) and Tennessee (23-3-101).
LAWS = {
    "fl": {"state": "Florida", "days": 10, "law": "section 721.10, Florida Statutes", "read": "2026-12-28",
           "url": "https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0721/Sections/0721.10.html"},
    "az": {"state": "Arizona", "days": 10, "law": "section 32-2197.03, Arizona Revised Statutes", "read": "2026-12-29", "url": "https://www.azleg.gov/ars/32/02197-03.htm"},
    "ca": {"state": "California", "days": 7, "law": "section 11238, California Business and Professions Code", "read": "2026-12-29",
           "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=BPC&sectionNum=11238"},
    "hi": {"state": "Hawaii", "days": 7, "law": "section 514E-8, Hawaii Revised Statutes", "read": "2026-12-29",
           "url": "https://www.capitol.hawaii.gov/hrscurrent/Vol12_Ch0501-0588/HRS0514E/HRS_0514E-0008.htm"},
    "va": {"state": "Virginia", "days": 7, "law": "section 55.1-2221, Code of Virginia", "read": "2026-12-29", "receipt": True,
           "url": "https://law.lis.virginia.gov/vacode/title55.1/chapter22/section55.1-2221/"},
    "md": {"state": "Maryland", "days": 10, "law": "section 11A-114, Real Property Article, Maryland Code", "read": "2026-12-29",
           "url": "https://mgaleg.maryland.gov/mgawebsite/Laws/StatuteText?article=grp&section=11A-114&enactments=false"},
    "wv": {"state": "West Virginia", "days": 10, "law": "section 36-9-5, West Virginia Code", "read": "2026-12-29", "url": "https://code.wvlegislature.gov/36-9-5/"},
    "la": {"state": "Louisiana", "days": 7, "law": "section 9:1131.13, Louisiana Revised Statutes", "read": "2026-12-29", "receipt": True,
           "url": "https://legis.la.gov/legis/Law.aspx?d=106602"},
}
WORKDAYS = 3        # 2 business days of printing (Lob, 28 Dec 2026) and 1 spare for a holiday or a retry


def last_day(code, signed):
    """The law may count from a later day, when the last document arrived. We count from signing, the earlier one."""
    return signed + datetime.timedelta(days=LAWS[code]["days"])


def in_time(code, signed, today):
    day, left = today, WORKDAYS
    while left:
        day += datetime.timedelta(days=1)
        left -= day.weekday() < 5
    return day <= last_day(code, signed)


def kinds():
    return {f"timeshare-{code}": {
        "path": f"/cancel/timeshare/{x['state'].lower().replace(' ', '-')}", "fields": ("signed", "account", "note"), "need": ("signed", "note"), "law": code,
        "group": library.CANCEL,
        "title": f"Cancel a timeshare you just bought in {x['state']}",
        "company": "Developer name in the contract",
        "labels": {"account": "Contract number", "note": "Resort, and the unit, week or points, as the contract names them"},
        "intro": f"{x['state']} law gives a buyer {x['days']} days to cancel in writing. Fill in the details from your contract and we print and mail the notice.",
        "tips": [f"The {x['days']} days are counted from the day you signed. If your last document came later, the law may give you more time. The rule is {x['law']}.",
                 *(["This state's law asks for Certified Mail with Return Receipt when the notice is mailed, so that is the only way we send it."] if x.get("receipt") else []),
                 "If few days are left we do not take the order. Take a letter to a post office yourself that day, by Certified Mail, and keep the receipt.",
                 "Copy the address from the cancellation part of your contract. It is often not the resort's address.",
                 "If two people signed the contract, write both names. We print names, not handwritten signatures: if your contract asks for one, mail the letter yourself.",
                 "This is for a new purchase only. After these days, talk to a lawyer before you pay anyone who promises to get you out."],
    } for code, x in LAWS.items() if x["read"]}
