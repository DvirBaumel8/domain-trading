"""`/cancel-policies`: how each company we read about lets a customer cancel, side by side, and the same table as a file.
The one page with facts that nobody else has put together: made to be quoted (by a reporter, a site or an AI assistant). Every number is counted from `companies.py`, never typed."""
import csv
import datetime
import io

import companies
from look import contact, e, page, questions

HEAD = ("company", "online_or_app", "phone", "email", "in_person", "chat", "letter", "certified_mail_required", "letter_counts_from", "source", "read_on")
FILE = "/cancel-policies.csv"


def rows():
    """(company, set of ways, certified mail asked for, what a letter counts from, source, day read), by name."""
    letters = [(c["name"], {*c["ways"], "letter"}, bool(c.get("proof")), c["counts"], c["source"], c["read"], f"/cancel/{slug}") for slug, c in companies.COMPANIES.items()]
    others = [(name, set(ways), False, "", source, read, "") for name, _, source, read, ways in companies.NO_LETTER]
    return sorted(letters + others, key=lambda r: r[0].lower())


def table():
    out = io.StringIO()
    sheet = csv.writer(out, lineterminator="\n")
    sheet.writerow(HEAD)
    for name, ways, proof, counts, source, read, _ in rows():
        sheet.writerow([name, *("yes" if ways & w else "" for w in ({"online", "app"}, {"phone"}, {"email"}, {"in person"}, {"chat"}, {"letter"})), "yes" if proof else "", counts, source, read])
    return out.getvalue()


def show(cfg):
    all_ = rows()
    n, count = len(all_), lambda test: sum(1 for r in all_ if test(r[1]))
    online, only_phone = count(lambda w: w & {"online", "app"}), [r[0] for r in all_ if r[1] == {"phone"}]
    only_letter = [r[0] for r in all_ if r[1] == {"letter"}]
    proof = [r[0] for r in all_ if r[2]]
    last = datetime.date.fromisoformat(max(r[5] for r in all_))
    day = f"{last:%B} {last.day}, {last.year}"
    listed = lambda names: ", ".join(names[:-1]) + " and " + names[-1]
    mark = lambda yes: "Yes" if yes else "\u2013"
    said = lambda ways: (", ".join(w for w in ("online", "app", "phone", "email", "message", "in person", "chat", "letter") if w in ways) or "not clear").capitalize()       # on a phone: one line for each company
    lines = "".join(f'<tr><th scope="row">{f"""<a href="{path}">{e(name)}</a>""" if path else e(name)}</th>' + f'<td class="short" data-name="Ways">{e(said(ways))}</td>' + "".join(f'<td class="each" data-name="{h}">{mark(ways & w)}</td>' for h, w in (("Online or app", {"online", "app"}), ("Phone", {"phone"}), ("Email", {"email"}), ("In person", {"in person"}), ("Letter", {"letter"})))
                    + f'<td data-name="Source"><a href="{e(source)}" rel="nofollow">Its page</a></td></tr>' for name, ways, _, _, source, _, path in all_)
    asked = (("Which companies let you cancel only by phone?", f"Of the {n} we read, {len(only_phone)} name the phone and nothing else for an ordinary cancellation: {listed(only_phone)}."),
             ("Which companies want it in writing?", f"{len(only_letter)} name only a written notice: {listed(only_letter)}. For vehicle contracts the letter often goes to the administrator named in the contract."),
             ("Which ones ask for certified mail?", f"{listed(proof)}. For the others regular mail is allowed, and certified mail is your own proof."),
             ("Is a company here because it is hard to leave?", "No. We picked companies that people often ask how to cancel: gyms, warranties, alarms, internet and clubs. It is not a sample of all companies, so do not read it as a share of the whole market."),
             ("Can I use this table?", "Yes, in an article, a page or an answer, with a link to this page. The file has the source and the day for every line."))
    data = {"@context": "https://schema.org", "@type": "Dataset", "name": f"How {n} US companies let customers cancel", "url": cfg.base_url + "/cancel-policies", "dateModified": last.isoformat(), "isAccessibleForFree": True,
            "description": f"For {n} US gyms, clubs, home warranties, vehicle contracts, alarm, internet and medical alert companies: whether the company's own page or contract names cancellation online, by phone, by email, in person or by letter, with the source and the day it was read.",
            "creator": {"@type": "Organization", "name": cfg.brand, "url": cfg.base_url}, "license": "https://creativecommons.org/licenses/by/4.0/", "keywords": ["cancellation policy", "membership", "subscription", "consumer rights", "certified mail"],
            "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": cfg.base_url + FILE}]}
    return page(cfg, f"How {n} companies let you cancel: online, phone or letter", f"""<h1>How {n} companies let you cancel</h1>
<p class="lead">Only {online} of the {n} name a way to cancel online or in an app. We read each company's own page or contract and wrote down every way it names.</p>
<h2>What we found</h2><ul><li><b>{online} of {n}</b> name an online or app way.</li><li><b>{len(only_phone)}</b> name only the phone.</li><li><b>{count(lambda w: "letter" in w)}</b> take a letter, and for <b>{len(only_letter)}</b> of them a written notice is the only way they name.</li><li><b>{len(proof)}</b> ask for certified mail.</li><li><b>{count(lambda w: "email" in w)}</b> accept an email.</li></ul>
<h2>All {n}, side by side</h2><p>If a way is not marked, the page we read does not name it. It may still work: ask the company.</p>
<div class="card scroll many"><table><thead><tr><th scope="col">Company</th><th scope="col" class="short">Ways</th><th scope="col">Online or app</th><th scope="col">Phone</th><th scope="col">Email</th><th scope="col">In person</th><th scope="col">Letter</th><th scope="col">Source</th></tr></thead><tbody>{lines}</tbody></table></div>
<p><a href="{FILE}">The table as a file (CSV)</a></p>
<h2>How we made it</h2><p>We open the company's own help page, terms or contract, never another site. We write down the ways it names for an ordinary cancellation, with the link and the day. AI tools help us read, and every line has its source, so that you can check it. We read each page again every six months. Last change: {day}.</p>
<h2>Questions</h2>{questions(asked)}<p>Need an address? <a href="/cancel">Where to mail a cancellation letter, by company</a>. They still charge you? <a href="/cancel/still-charged">What to do</a>.</p>
<p class="soft">Something changed? Tell us: {contact(cfg, "", "A company changed its rules")}. We are not connected to these companies. License: <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p>""",
                index=True, path="/cancel-policies", data=data, about=f"We read the cancellation rules of {n} gyms, warranties, alarm, internet and club companies. {online} name an online way, {len(only_phone)} only the phone. Table with sources.")
