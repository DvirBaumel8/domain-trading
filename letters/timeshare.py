"""The law of each state on cancelling a new timeshare contract, and whether our mail can still make the date. No network, no storage."""
import datetime

# days: calendar days after signing. read: the day a person or DOM read the official text itself; without it there is no page.
# Left out on purpose: states that give 5 or 6 days. Printing takes 2 business days, so a letter from us could be late.
LAWS = {
    "fl": {"state": "Florida", "days": 10, "law": "section 721.10, Florida Statutes", "read": "2026-12-28",
           "url": "https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&URL=0700-0799/0721/Sections/0721.10.html"},
    "az": {"state": "Arizona", "days": 10, "law": "section 32-2197.03, Arizona Revised Statutes", "read": "", "url": "https://www.azleg.gov/ars/32/02197-03.htm"},
    "ca": {"state": "California", "days": 7, "law": "section 11238, California Business and Professions Code", "read": "", "url": "https://leginfo.legislature.ca.gov/"},
    "hi": {"state": "Hawaii", "days": 7, "law": "section 514E-8, Hawaii Revised Statutes", "read": "",
           "url": "https://data.capitol.hawaii.gov/hrscurrent/Vol12_Ch0501-0588/HRS0514E/HRS_0514E-0008.htm"},
    "va": {"state": "Virginia", "days": 7, "law": "section 55.1-2221, Code of Virginia", "read": "", "url": "https://law.lis.virginia.gov/vacode/title55.1/chapter22/section55.1-2221/"},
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
        "title": f"Cancel a timeshare you just bought in {x['state']}",
        "company": "Developer name in the contract",
        "labels": {"account": "Contract number", "note": "Resort, and the unit, week or points, as the contract names them"},
        "intro": f"{x['state']} law gives a buyer {x['days']} days to cancel in writing. Fill in the details from your contract and we print and mail the notice.",
        "tips": [f"The {x['days']} days are counted from the day you signed. If your last document came later, the law may give you more time. The rule is {x['law']}.",
                 "If few days are left we do not take the order. Take a letter to a post office yourself that day, by Certified Mail, and keep the receipt.",
                 "Copy the address from the cancellation part of your contract. It is often not the resort's address.",
                 "If two people signed the contract, write both names. We print names, not handwritten signatures: if your contract asks for one, mail the letter yourself.",
                 "This is for a new purchase only. After these days, talk to a lawyer before you pay anyone who promises to get you out."],
    } for code, x in LAWS.items() if x["read"]}
