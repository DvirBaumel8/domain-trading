"""The HTML. Every value typed by a person goes through `e`."""
import datetime, string, time
from html import escape as e

import articles
import companies
import compare
import config
import guides
import letter
import library
import upload
from look import HERON, contact, dollars, page, questions, steps, ver

POPULAR = ("gym", "deposit", "repair", "charged", "denial", "resign")       # shown first, when they are open
START = (("How do I know what you will print?", "You read the finished letter, with both addresses, before you pay. We print exactly that."),
         ("When does it arrive?", "The printer hands it to USPS, normally within 2 business days. USPS then lists 1 to 5 days for First-Class Mail. It is an estimate."),
         ("What if you do not mail it?", "You get all your money back, to the way you paid."),
         ("What if it never arrives?", "Certified Mail: if USPS does not show it as delivered 30 days after mailing, we mail it again once, at our cost, if you ask between day 30 and day 60. A wrong address, or a letter they refused or did not collect, is not covered."),
         ("Do I need an account?", "No. You pay once, and nothing renews."))


# What a customer keeps, as `Service.record` writes it. No made-up people (Dvir, 1 Jan 2027: "Example Gym" looks silly).
RECORD = """<figure class="card record"><figcaption class="soft">The record you keep</figcaption><dl><dt>From</dt><dd>Your name and address</dd>
<dt>To</dt><dd>The name and address you wrote to</dd><dt>Given to the printer</dt><dd>The date</dd><dt>USPS tracking number</dt><dd>Yours, with each step on usps.com</dd><dt>The letter</dt><dd>On the next page, word for word</dd></dl></figure>"""


def _art():
    """A letter and its envelope, drawn with the page's own shapes."""
    return (f'<div class="art" aria-hidden="true"><div class="sheet"><p>Your name<br>Your street<br>Your city</p><p>To the manager:</p>'
            f'<p>This letter is my notice that I am resigning from my position as store manager. My last day of work will be February 12, 2027.</p></div>'
            f'<div class="env">Your name<br>Your street<b>Who gets it<br>Their street<br>Their city</b><i>{HERON}</i></div></div>')


def home(cfg):
    def link(k):
        return f'<li><a href="{k["path"]}">{e(k["title"])}</a></li>'
    shown = letter.open_kinds(cfg)
    kinds = [k for k in shown.values() if "group" in k and k["group"] != library.FORMS and "slug" not in k]
    official = [k for k in shown.values() if k.get("group") == library.FORMS]
    popular = "".join(f'<a class="tile" href="{shown[n]["path"]}"><h3>{e(shown[n]["title"])}</h3><p>{e(shown[n]["intro"])}</p></a>' for n in POPULAR if n in shown)
    popular = f'<h2 id="letters">Ready letters to start with</h2><div class="grid">{popular}</div>' if popular else ""
    official = (f'<div class="card"><h2>{library.FORMS}</h2><p>Fill in the official form and upload it. '
                f'We know where it goes, and we mail it there.</p><ul class="list">{"".join(link(k) for k in official)}</ul></div>') if official else ""
    ready = "".join(f'<details><summary>{e(g)}</summary><ul class="list">{"".join(link(k) for k in kinds if k["group"] == g)}</ul></details>' for g in library.GROUPS if any(k["group"] == g for k in kinds))
    topics = ", ".join(f'<a href="{p}">{e(guides.SUBJECTS[p][0][0].lower() + guides.SUBJECTS[p][0][1:])}</a>' for p in subjects(cfg))
    ready = (f'<div class="card"><h2>All {len(kinds)} ready letters</h2><p>Pick a subject and fill in a few details. '
             f'We write the letter, and you read it before you pay.</p>{ready}<p><a href="/cancel">Canceling a gym or a contract? See what the company asks for.</a></p><p class="soft">By subject: {topics}.</p></div>') if kinds else ""
    facts = f"From {dollars(min(config.PRICES.values()))}, postage included" + (". A ready letter costs no more" if kinds else "")
    every = "".join(f'<li hidden data-words="{e((k["intro"] + " " + k.get("group", "")).lower())}"><a href="{k["path"]}">{e(k["title"])}</a></li>' for n, k in shown.items() if n != "upload")
    search = ('<div hidden><form class="search" role="search"><label for="find">What do you want to send?</label><input id="find" type="search" maxlength="40" autocomplete="off" placeholder="Try: gym, landlord, refund, records">'
              f'<ul id="found" class="list" hidden>{every}</ul><p id="none" class="soft" hidden>No ready letter for that. <a href="/letter">Write your own words</a> or <a href="/upload">send your file</a>, and we mail it.</p></form></div>') if kinds else ""
    three = "".join(f'<div class="tile"><span class="num">{i}</span><h3>{h}</h3><p>{p}</p></div>' for i, (h, p) in enumerate((
        ("Write it or upload it", "Type your letter, fill in a ready one, or choose a PDF or photos. Add the two addresses."),
        ("Read it, then pay once", "You see the finished letter and the whole price first. Pay with a credit or debit card, or with PayPal. No PayPal account needed."),
        ("We print and mail it", "Your order page shows each step, and the USPS tracking number for Certified Mail.")), 1))
    return page(cfg, f"{cfg.brand}: mail a letter online, from your phone", f"""<section class="hero"><div>
<h1>Mail a real letter from your phone<span class="large"> or computer</span>.</h1>
<p class="lead">{"Send a PDF or photos, write your own words, or fill in a ready letter." if kinds else "Send a PDF or photos, or write your own words."} We print it and hand it to USPS. No printer, no stamps, no post office.</p>
<div class="go"><a class="btn" href="/upload">Mail a file</a><a class="btn two" href="/letter">Write a letter</a></div>
<ul class="facts"><li>{facts}</li><li>Pay by credit or debit card, or PayPal</li><li>No account, no subscription</li><li>Read it before you pay</li></ul></div>{_art()}</section>
{search}{popular}
<h2>How it works</h2><div class="grid">{three}</div>
<h2>Regular mail, or proof that it arrived</h2><div class="pair"><p class="lead">Regular mail is right for most letters. <a href="/certified-mail">Certified Mail</a>, {dollars(config.PRICES["certified"])}, adds a USPS tracking number, and Return Receipt adds the signature of the person who received it. A certified letter that does not arrive is <a href="/terms#second">mailed again once, at our cost, if you ask between day 30 and day 60</a>. <a href="/prices">See all prices</a>.</p>{RECORD}</div>
{ready}{official}
<h2>Before you send</h2>{questions(START)}<p><a href="/help">More questions</a></p>""", index=True, path="/", wide=True,
                data={"@context": "https://schema.org", "@graph": [        # WebSite: the name Google shows for us, and only the home page may say it
                    {"@type": "WebSite", "name": cfg.brand, "alternateName": [cfg.brand.replace(" ", ""), cfg.base_url.partition("//")[2]], "url": cfg.base_url + "/"},
                    {"@type": "Organization", "name": cfg.brand, "url": cfg.base_url + "/", "logo": cfg.base_url + "/card.png", "email": cfg.contact, "sameAs": list(config.SOCIAL.values())}]},
                script=True, about="Mail a real letter from your phone: your own file or your own words. We print it, put it in an envelope and mail it. No printer, no stamps.")


FILL = {"from_name": "name", "from_line1": "address-line1", "from_line2": "address-line2", "from_city": "address-level2", "from_state": "address-level1", "from_zip": "postal-code", "email": "email"}


def _field(name, values, errors, label="", need=False):
    usual, longest, required = letter.FIELDS[name]
    required = required or need
    label = label or usual
    v, bad = e(values.get(name, "")), errors.get(name)
    more = f' id="{name}" name="{name}"' + (" required" if required else "") + (f' aria-invalid="true" aria-describedby="{name}-e"' if bad else "")
    if name in FILL:        # the browser may offer the customer's own saved address
        more += f' autocomplete="{FILL[name]}"'
    if name.endswith("_zip"):
        more += ' inputmode="numeric"'
    if name.endswith("_state"):
        box = f"<select{more}><option value=''>-</option>" + "".join(f"<option{' selected' if s == values.get(name) else ''}>{s}</option>" for s in letter.STATES) + "</select>"
    elif name in ("note", "body"):
        box = f'<textarea{more} rows="{12 if name == "body" else 3}" maxlength="{longest}">\n{v}</textarea>'
    elif name == "email":
        box = f'<input{more} type="email" maxlength="{longest}" value="{v}">'
    elif name == "signed":
        box = f'<input{more} type="date" value="{v}">'
    else:
        box = f'<input{more} maxlength="{longest}" value="{v}">'
    return (f'<div><label for="{name}">{e(label)}{"" if required else " (optional)"}</label>{box}'
            + (f'<p class="err" id="{name}-e">{e(bad)}</p>' if bad else "") + "</div>")


BUY, SENT = ("Your details", "Read it", "Pay once"), ("Paid", "At the printer", "On its way to USPS")
DONE = {"paid": 1, "sending": 2, "mailed": 3}


def full(kind):
    """A page with enough of its own to be shown by Google: a sample letter and questions, a company we read about, or your own file and words. The short ones stay on sale, and Google is asked to skip them until they are written
    (1 Jan 2027: Google judges a new site as a whole; `docs/company/google-2027-01.md`)."""
    return guides.shown(kind) or "slug" in letter.KINDS[kind] or kind in ("any", "upload")


ALIKE = (("medical alert", "alarm"), ("contract", "plan"), ("AAA", "AARP", "camping", "Roadside", "LegalShield"), ("internet", "DISH", "lawn"), (" membership",))        # the last one: gyms and clubs, whatever they call it


def _alike(cfg, slug):
    """Six other companies of the same kind, each time in other words, so that every company page is reached from its neighbours."""
    what = companies.COMPANIES[slug]["what"]
    words = next(w for w in ALIKE if any(x in what for x in w))
    near = [c for c in _shown(cfg) if next(w for w in ALIKE if any(x in c["what"] for x in w)) == words]
    i = next(n for n, c in enumerate(near) if c["path"].endswith("/" + slug))
    say = ("Cancel {name} by mail", "How to leave {name}", "{name}: where the letter goes", "{name}: every way to cancel", "Leaving {name}: notice and fees", "A cancellation letter to {name}")
    links = "".join(f'<li><a href="{c["path"]}">{e(say[n].format(name=c["name"]))}</a></li>' for n, c in enumerate((near[i + 1:] + near[:i])[:6]))
    return f'<h2>People also cancel</h2><ul class="list card">{links}<li><a href="/cancel-policies">How {len(companies.COMPANIES) + len(companies.NO_LETTER)} companies let you cancel, side by side</a></li></ul>'


def _near(cfg, kind):
    """The next letters in the list, round and round: so every letter page is linked from others and not only from the home page."""
    names = [n for n, k in letter.open_kinds(cfg).items() if "group" in k and "slug" not in k]
    if kind not in names:
        return ""
    i = names.index(kind)
    links = "".join(f'<li><a href="{letter.KINDS[n]["path"]}">{e(letter.KINDS[n]["title"])}</a></li>' for n in (names[i + 1:] + names[:i])[:5])
    more = "".join(f'<li><a href="{p}">All {e(s[0][0].lower() + s[0][1:])}</a></li>' for p, s in guides.SUBJECTS.items() if s[4] == letter.KINDS[kind]["group"])
    return f'<h2>Other letters we mail</h2><ul class="list card">{links}{more}<li><a href="/certified-mail">Send your own letter by Certified Mail</a></li></ul>'


def form(cfg, kind, values, errors):
    k = letter.KINDS[kind]
    values = values or k.get("start", {})

    def f(*names):
        return "".join(_field(n, values, errors, k.get("labels", {}).get(n, ""), n in k.get("need", ())) for n in names)

    def side(s):
        return _field(s + "_name", values, errors, k["company"] if s == "to" else "") + f(s + "_line1", s + "_line2") + f'<div class="row">{f(s + "_zip", s + "_state", s + "_city")}</div>'
    prices = config.prices(kind)
    best = next(iter(prices))           # the one marked at the start; the list itself always goes from the lowest price to the highest (Dvir, 1 Jan 2027)
    chosen = values.get("service") or best
    tag = '<em class="pick-me">Recommended</em>' if best != "first_class" else ""
    options = "".join(f'<label class="opt"><input type="radio" name="service" value="{s}"{" checked" if s == chosen else ""}><span><b>{e(config.SERVICES[s]["label"])}</b>{tag if s == best else ""}'
                      f'<span class="soft">{e(config.SERVICES[s]["note"])}</span></span><i>{dollars(cents)}</i></label>' for s, cents in sorted(prices.items(), key=lambda x: x[1]))
    c = companies.COMPANIES.get(k.get("slug"), {})
    which = f'<p>{e(c["name"])} accepts regular mail. Certified Mail is for your own proof.</p>' if c.get("regular") else ""
    words = f'<div class="card">{f("body")}</div>' if kind == "any" else ""
    how = ""
    to, start = side("to"), k.get("start", {})
    if start.get("to_line1") and not any(n.startswith("to_") for n in errors) and all(values.get(n, "") == v for n, v in start.items() if n.startswith("to_")):
        # The company's own address is known: one short box instead of six filled fields, so the first thing to do is the first thing to see.
        lines = [start["to_name"], start["to_line1"], start.get("to_line2"), f'{start["to_city"]}, {start["to_state"]} {start["to_zip"]}']
        to = f'<details class="known"><summary><span>{"<br>".join(e(x) for x in lines if x)}</span><u>Change</u></summary>{to}</details>'
    if "to" in k:
        to = ("<address>" + "<br>".join(e(x) for x in letter.address(k["to"], "to")) + "</address>"
              + '<p class="soft">The mailing address printed in the official form. It is the same for everyone.</p>')
    if letter.takes_file(kind):
        bad, how = errors.get("file"), ' enctype="multipart/form-data"'
        names, accept = "a PDF, or photos of the pages", "application/pdf,.pdf,image/jpeg,.jpg,.jpeg,image/png,.png"
        if cfg.convert_url:
            names, accept = "a PDF, a Word file (.docx), or photos of the pages", accept + ",.docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        words = (f'<div class="card pick"><h2>Your file</h2><div><label for="file">{names[0].upper()}{names[1:]}</label>'
                 f'<input id="file" name="file" type="file" accept="{accept}" multiple required{' aria-invalid="true" aria-describedby="file-e"' if bad else ""}>'
                 + (f'<p class="err" id="file-e">{e(bad)}</p>' if bad else "")
                 + (f'<p><button type="button" id="drive" class="btn line" data-client="{e(cfg.drive)}" hidden>Choose from Google Drive</button></p><p class="err" id="drive-said" role="status"></p><script src="/drive.js?v={ver('drive.js')}" defer></script>' if cfg.drive else "")
                 + f'<p id="file-said" role="status"></p><ul id="photos" class="photos"></ul><p class="soft">Up to {upload.MAX_PAGES} pages: a file up to 5 MB, or up to {upload.MAX_PHOTOS} photos, 30 MB together. One photo is one page, so take them straight from above in good light. The first page is in the price; each extra page is {dollars(config.EXTRA_PAGE)}. You see the result before you pay. Keep the bottom left corner of each page empty: the printer puts a small code there, over anything in the last inch.</p><p class="soft">We erase your file from our server a day after it is mailed. <a href="/privacy">Who sees it, and for how long</a></p></div></div>')
        if values and not bad:
            words += '<p class="soft">Please choose your file again.</p>'
    live = _live(kind, k)
    mail = f("email") + '<p class="soft">We write only about this letter: when it is on its way, its tracking number, or your money back.</p>' if cfg.mails else ""
    top = '<p class="err" role="alert">Please fix the marked fields.</p>' if errors else ""
    title, about, more, asked = _guide(kind) if kind in guides.GUIDES else (k["title"], k.get("about", k["intro"]), "", "")
    facts = ""
    if kind == "charged":           # people come here with a question first, and maybe with a letter after it
        facts = f'<div class="card"><h2>What to do now</h2>{asked}</div><h2>Send the second letter</h2>'
    elif asked:
        more += f"<h2>Questions</h2>{asked}"
    if "slug" in k:
        about, facts, more = _company(kind)
        more += _alike(cfg, k["slug"])
    elif kind == "gym":
        more += _companies(cfg)
    trail = [("Home", "/"), ("Cancel by mail", "/cancel"), (title, k["path"])] if "slug" in k else []
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": name, "item": cfg.base_url + path} for i, (name, path) in enumerate(trail, 1)]} if trail else None
    return page(cfg, k.get("search", title), f"""{steps(BUY, 1)}<h1>{e(title)}</h1><p class="lead">{e(k["intro"])}</p>
<ul class="facts dark"><li>From {dollars(min(prices.values()))}, postage included</li><li>Pay by card or PayPal</li><li>You read it before you pay</li><li>No account</li></ul>{facts}{top}
<form id="start" method="post" action="{k["path"]}"{how}{' class="beside"' if live else ""}>{f'<input type="hidden" name="with" value="{e(values["with"])}">' if values.get("with") else ""}<div>{words if letter.takes_file(kind) else ""}<div class="card"><h2>Who is it going to?</h2>{to}</div>
<div class="card"><h2>Your details</h2>{side("from")}{"" if kind == "any" else f(*k["fields"])}{mail}</div>{"" if letter.takes_file(kind) else words}</div>{live}
<div><div class="card"><h2>How should we send it?</h2>{which}{options}<p class="soft">Price includes printing, envelope and postage. US addresses only.</p></div>
<button class="btn wide">See my letter</button></div></form>
<h2>Good to know</h2><ul>{"".join(f"<li>{e(t)}</li>" for t in k["tips"])}</ul>{more}{_near(cfg, kind)}""", index=not errors and full(kind), about=about, path=k["path"], script=True, data=data, wide=bool(live),
                bar=("Your letter", f"From {dollars(min(prices.values()))}, once", "#start", "Choose my file" if letter.takes_file(kind) else "Start my letter"))


def _live(kind, k):
    """The letter as the customer fills it in, drawn by `form.js` in their own browser. Hidden without it. Not for a letter whose words depend on a law and a date."""
    if letter.takes_file(kind) or "law" in k:
        return ""

    def spot(name):
        label = k.get("labels", {}).get(name) or (k["company"] if name == "to_name" else letter.FIELDS[name][0])
        return f'<span data-f="{name}" data-empty="[{e(label.split(", if ")[0])}]"></span>'
    if kind == "any":
        words = f'<p>{letter.written(letter.day(time.time()))}</p><p class="own"><span data-f="body" data-empty="[Your letter]"></span></p>'
    else:
        lines = [("", letter.written(letter.day(time.time()))), ("", letter.manners(kind)[0]), *k["lines"], ("", letter.manners(kind)[1]), ("", "{from_name}")]
        words = "".join(f'<p{f""" data-if="{field}\"""" if field else ""}>' + "".join(e(text) + (spot(name) if name else "") for text, name, _, _ in string.Formatter().parse(line)) + "</p>" for field, line in lines)
    sides = "".join(f'<address data-side="{s}" data-empty="[{who}]"></address>' for s, who in (("from", "Your name and address"), ("to", "Name and address of who gets it")))
    return f'<details id="live" class="live" hidden><summary>Your letter so far <small><span class="tap">Tap to read it. </span>It fills in as you type</small></summary><div class="letter" aria-live="off">{sides}{words}</div></details>'


MARKED = 'The <span class="mine">marked</span> parts come from you, and some show an example. You fill them in above, and you read the whole letter before you pay.'


def _sample(kind, values, sides=True):
    """The finished letter as an example. Names, addresses and numbers are places to fill in and not made-up people; what a letter cannot do without, in the person's own words, stays an example. Everything that is theirs is marked."""
    k = letter.KINDS[kind]

    def place(name):
        label = k.get("labels", {}).get(name) or (k["company"] if name == "to_name" else letter.FIELDS[name][0])
        return f"[{label.split(', if ')[0]}]"
    may = {n for n in k["fields"] if not letter.FIELDS[n][2] and n not in k.get("need", ())}         # what may stay empty needs no example: it would read as words we add
    mine = {n: v if v.startswith("[") else place(n) if n in may | {"from_name", "account"} or "Example" in v else v for n, v in values.items() if v}
    own = {**values, **{n: f"\ue000{v}\ue001" for n, v in mine.items() if n != "signed"}}
    words = "".join(f"<p>{e(p)}</p>" for p in letter.paragraphs(kind, own))
    top = "".join(f"<address>{who}<br>{where}</address>" for who, where in ((own["from_name"], "\ue000[Your address]\ue001"), (e(own["to_name"]), "\ue000[Their address]\ue001"))) if sides else ""
    return f'<div class="letter">{top}{words}</div>'.replace("\ue000", '<span class="mine">').replace("\ue001", "</span>")


def _guide(kind):
    """(heading, search description, a sample letter, questions) for the letters people search for most."""
    title, about, answers, asked = guides.GUIDES[kind]
    values = {"account": "", "note": "", **guides.DANA, **answers}
    return title, about, f'<h2>Sample letter</h2><p class="soft">{MARKED}</p>{_sample(kind, values)}', questions(asked)


def _company(kind):
    """(search description, what the company says, a sample letter and questions)."""
    c = companies.COMPANIES[letter.KINDS[kind]["slug"]]
    day = datetime.date.fromisoformat(c["read"])
    rows = "".join(f"<dt>{e(name)}</dt><dd>{e(text)}</dd>" for name, text in c["facts"])
    facts = (f'<div class="card"><h2>The short answer</h2><p>{e(c["short"])}</p><p><a href="#send">Skip to the letter</a></p><dl>{rows}</dl><p class="soft">Source: <a href="{e(c["source"])}" rel="nofollow">'
             f'{e(c["name"])}</a>, read {day:%B} {day.day}, {day.year}. It may have changed, and your own agreement comes first. We are not connected to {e(c["name"])}.</p></div>'
             '<h2 id="send">Send the letter</h2>')
    values = {**guides.DANA, "to_name": c.get("sample", c["name"]), **letter.KINDS[kind]["start"], "account": "A-10234", "note": ""}
    return letter.KINDS[kind]["about"], facts, (f'<h2>Sample letter</h2><p class="soft">{MARKED}</p>{_sample(kind, values, sides=False)}'
        f'<h2>Questions</h2>{questions(c["asked"])}<p><a href="/cancel/still-charged">Still charged after you canceled? What to do</a></p><p><a href="/cancel">Other things to cancel by mail</a></p>')


COUNTS = {"postmark": "Postmark", "arrival": "Arrival day", "": "Not said"}


def _shown(cfg):
    """The company pages on sale, by name: with thirty of them a reader looks for a letter of the alphabet."""
    kinds = [k for k in letter.open_kinds(cfg).values() if "slug" in k]
    return sorted((companies.COMPANIES[k["slug"]] | {"path": k["path"]} for k in kinds), key=lambda c: c["name"].lower())


def _companies(cfg):
    shown = _shown(cfg)
    if not shown:
        return ""
    rows = ""
    for c in shown:
        free = ", ".join(c["ways"])
        rows += f'<tr><th scope="row"><a href="{c["path"]}">{e(c["name"])}</a></th><td data-name="Free ways">{e(free[:1].upper() + free[1:]) or "None named"}</td><td data-name="Letter counts from">{COUNTS[c["counts"]]}</td></tr>'
    return (f'<h2>What {len(shown)} companies ask for</h2><p>We read each company\'s own page or contract. The link shows the address, the fees, the source and the day we read it.</p>'
            f'<div class="card scroll"><table><thead><tr><th scope="col">Company</th><th scope="col">Free ways to cancel</th><th scope="col">A letter counts from</th></tr></thead><tbody>{rows}</tbody></table></div>')


def _addresses(cfg):
    """/cancel, for a person and for a site that wants to quote it: the address each company gives, its source and the day we read it, and who names no letter at all."""
    shown = _shown(cfg)
    if not shown:
        return ""
    def day(c):
        d = datetime.date.fromisoformat(c)
        return f"{d:%b} {d.day}, {d.year}"
    def office(c):
        if "office" not in c:
            return "No single address: use the one in your agreement or of your own club"
        name, line1, line2, city, state, code = c["office"]
        return ", ".join(x for x in (name, line2, line1, f"{city}, {state} {code}") if x)
    count = lambda test: sum(1 for c in shown if test(c))
    said = (f"<ul><li><b>{count(lambda c: c['ways'])} of {len(shown)}</b> name a free way to cancel, so look there first.</li>"
            f"<li><b>{count(lambda c: 'office' not in c)} of {len(shown)}</b> give no single mailing address. The head office you find in a search can be the wrong place.</li>"
            f"<li><b>{count(lambda c: c.get('proof'))} of {len(shown)}</b> ask for certified mail.</li>"
            f"<li><b>{count(lambda c: not c['counts'])} of {len(shown)}</b> do not say if a letter counts from the day you mail it or the day it arrives. Then send it early.</li></ul>")
    rows = "".join(f'<li><b><a href="{c["path"]}">{e(c["name"])}</a></b><br>{e(office(c))}<br><span class="soft"><a href="{e(c["source"])}" rel="nofollow">Its own page</a>, read {day(c["read"])}</span></li>' for c in shown)
    none = "".join(f'<li><b>{e(name)}</b><br>{e(how)}<br><span class="soft"><a href="{e(source)}" rel="nofollow">Its own page</a>, read {day(read)}</span></li>' for name, how, source, read, _ in companies.NO_LETTER)
    return (f'<h2>What we found</h2>{said}<h2 id="addresses">Where to mail a cancellation letter</h2><p>The address each company gives for a cancellation. Your own agreement comes first.</p><ul class="list card places">{rows}</ul>'
            f'<h2 id="no-letter">Companies that name no letter</h2><p>We read these too. A letter is not among the ways they name, so use theirs. We have no ready letter for them.</p><ul class="list card places">{none}</ul>'
            f'<p><a href="/cancel-policies">All {len(shown) + len(companies.NO_LETTER)} companies side by side: online, phone, email or letter</a></p>'
            f'<p class="soft">You may quote these lists with a link to this page. Something changed? Tell us: {contact(cfg, "", "A company changed its rules")}.</p>')


def _links(kinds):
    return f'<ul class="list card">{"".join(f"""<li><a href="{k["path"]}">{e(k["title"])}</a></li>""" for k in kinds)}</ul>'


def subject(cfg, path):
    """All ready letters about one subject, for a person who does not know yet which one to send."""
    heading, title, about, lead, group, asked = guides.SUBJECTS[path]
    tiles = "".join(f'<a class="tile" href="{k["path"]}"><h2>{e(k["title"])}</h2><p>{e(k["intro"])}</p></a>' for k in letter.open_kinds(cfg).values() if k.get("group") == group)
    others = "".join(f'<li><a href="{p}">{e(s[0])}</a></li>' for p, s in guides.SUBJECTS.items() if p != path)
    return page(cfg, title, f"""<h1>{e(heading)}</h1><p class="lead">{e(lead)}</p><div class="grid">{tiles}</div>
<h2>Good to know</h2>{questions(asked)}<h2>Not here?</h2><ul class="list card"><li><a href="/letter">Write your own words, and we mail them</a></li><li><a href="/upload">Mail a PDF or photos</a></li><li><a href="/cancel">Cancel a gym or a contract</a></li>{others}</ul>""",
                index=True, path=path, about=about)


def subjects(cfg):
    """The subjects that have at least one open letter."""
    groups = {k.get("group") for k in letter.open_kinds(cfg).values()}
    return [p for p, s in guides.SUBJECTS.items() if s[4] in groups]


def cancel(cfg):
    kinds = [k for k in letter.open_kinds(cfg).values() if k.get("group") == library.CANCEL and "slug" not in k]
    ready = f"<h2 id=\"other\">Any other company</h2><p>You add the address from your contract or your last bill.</p>{_links(kinds)}" if kinds else ""
    listed = _shown(cfg)
    jump = f'<p><a href="#no-letter">{len(companies.NO_LETTER)} companies that take no letter</a>' + (' · <a href="#other">Not in the list? Any other company</a>' if kinds else "") + "</p>" if listed else ""
    return page(cfg, "Cancellation letter: where to mail it, by company, and we send it", f"""<h1>Cancel it in writing</h1>
<p class="lead">Many companies let you cancel online for free: try that first. When they ask for a letter, or you want proof, we print and mail it.</p>{jump}{_companies(cfg)}{_addresses(cfg)}{ready}""",
                index=True, path="/cancel", about="Where to mail a cancellation letter: the address each company gives, the free ways to cancel, and which companies name no letter. Read on their own pages.")


DECLINED = ("Your card was declined", "Nothing was charged and nothing was mailed. Try again, with another card if you can.")
HELD = ("PayPal is still checking your payment", "PayPal has your payment and has not released it to us yet. Please do not pay again. We mail the letter as soon as it is released. If PayPal says no, the money goes back to you, and nothing is mailed.")
STATUS = {
    "paying": ("We are checking your payment", "If you paid, this page will update within a few minutes. If you did not, you can go back and pay. You will not be charged twice."),
    "paid": ("Paid. Your letter is next in line", "It goes to the printer soon, on a busy day by tomorrow. Keep the address of this page to come back to it."),
    "sending": ("Your letter is at the printer", "We are waiting for the printer to confirm. You can close this page and come back to it."),
    "review": ("We are looking into your letter", "Something stopped it, and a person needs to check. Your order is saved."),
    "refunding": ("We could not mail this letter", "Your money is on its way back, to the way you paid. Check both addresses before you try again."),
    "waiting": ("Waiting for the payment", "Nothing is mailed before it is paid."),
    "refunded": ("We could not mail this letter", "We returned the whole payment, to the way you paid. Your bank may take a few days to show it. Check both addresses before you try again."),
    "mailed": ("Your letter is on its way to USPS", "The printer has it. Keep this page: it is your record."),
}


def seller(cfg, state):
    """Above the pay button, for a sender in California (Dvir, 31 Dec 2026: the full name and address only to them). Nothing until the server has both."""
    if state != "CA" or not all(cfg.seller):
        return ""
    name, address = cfg.seller
    return (f'<div class="card"><h2>For customers in California</h2><p>The seller is <b>{e(name)}</b>, doing business as {e(cfg.brand)}.<br>{e(address)}</p>'
            '<p>Money back: if we do not mail your letter, you get all your money back, to the way you paid. Once it is at the printer we cannot stop it. <a href="/terms">All the terms</a>.</p>'
            f'<p>Want these details by email? Write to {contact(cfg, "", "Seller details, California")} and we send them to your address within 5 days.</p></div>')


SHORT = {"paying": "waiting for the payment", "waiting": "waiting for the payment", "paid": "next in line", "sending": "at the printer", "review": "a person is looking into it",
         "refunding": "not mailed, its price is on its way back", "refunded": "not mailed, its price was returned", "mailed": "on its way to USPS"}


def _who_gets_it(o, there, more):
    """Before paying: everybody who gets this letter, and a place for one more."""
    base, (values, errors) = f"/order/{o['link']}", more
    rows = "".join(f'<li><span><b>{e(x["values"]["to_name"])}</b><br>{e(", ".join(letter.address(x["values"], "to")[1:-1]))}, {e(letter.address(x["values"], "to")[-1]).replace(" ", "&nbsp;")}</span><i>{dollars(x["cents"])}</i>'
                   + (f'<form method="post" action="{base}/without"><button class="link" name="letter" value="{x["link"]}" aria-label="Remove {e(x["values"]["to_name"])}">Remove</button></form>' if x["lead"] else "") + "".join(f"<em>{e(d)}</em>" for d in x["values"].get("doubts", []) if x["lead"]) + "</li>" for x in there)
    listed = f'<h2>This letter goes to {len(there)} addresses</h2><ul class="who">{rows}</ul><p class="soft">The same words, each in its own envelope. Only the name and the address at the top change.</p>' if len(there) > 1 else ""
    add = ""
    if len(there) < config.MOST_ADDRESSES:
        def f(name, label=""):
            return _field(name, values, errors, label)
        add = (f'<details{" open" if errors else ""}><summary>{"Add another address" if listed else "Send the same letter to someone else too"} <small>{dollars(o["cents"])} for each address, paid together. Up to {config.MOST_ADDRESSES}.</small></summary>'
               f'<form method="post" action="{base}/also">{f("to_name", "Name")}{f("to_line1")}{f("to_line2")}<div class="row">{f("to_zip")}{f("to_state")}{f("to_city")}</div><button class="btn line">Add this address</button></form></details>')
    return f'<div class="card" id="who">{listed}{add}</div>'


def _together(o, there):
    """After paying: where each letter of the order is."""
    if len(there) < 2:
        return ""
    rows = "".join(f'<li>{"<b>" if x["id"] == o["id"] else f"""<a href="/order/{x["link"]}">"""}{e(x["values"].get("to_name") or "A letter we erased")}{"</b> (this page)" if x["id"] == o["id"] else "</a>"}: {SHORT[x["status"]]}</li>' for x in there)
    return f'<div class="card"><h2>The {len(there)} letters in your order</h2><ul>{rows}</ul><p class="soft">Each has a page of its own, with its own tracking number.</p></div>' if o["status"] != "paying" else ""


def order(cfg, o, late=False, second="", problem="", there=(), more=({}, {})):
    there = there or [o]
    base = f"/order/{o['link']}"
    if not o["values"]:
        title = "This letter was sent" if o["status"] == "mailed" else "This order is closed"
        return page(cfg, "Your letter", f'<h1>{title}</h1><p class="lead">We erased the names and addresses, as promised.</p>{_tracking(o)}')
    v = o["values"]
    shown = "".join(f"<p>{e(p)}</p>" for p in letter.paragraphs(o["kind"], v))
    sides = "".join("<address>" + "<br>".join(e(x) for x in letter.address(v, s)) + "</address>" for s in ("from", "to"))
    if letter.takes_file(o["kind"]):
        n = v["pages"]
        made = f' We made a PDF from your {e(v["made"])}: open it and check every page.' if v.get("made") else ""
        large = " It goes in a large flat envelope, not folded." if upload.flat(n, config.SERVICES[o["service"]]["extra"]) else ""
        shown = (f'<p><b>Your file, {n} page{"s" if n > 1 else ""}.</b>{made} Printed in black and white, on {"both sides" if n > upload.ONE_SIDED else "one side"}. '
                 f'The addresses go on a page of their own in front.{large}</p>')
    if not letter.takes_file(o["kind"]):
        shown = f'<p>{letter.written(letter.day(o["created"]))}</p>' + shown
    body = f'<div class="letter">{sides}{shown}</div><p><a href="{base}/letter.pdf">{"Open your file" if letter.takes_file(o["kind"]) else "Open as PDF"}</a></p>'
    extra = v.get("pages", 1) - 1 if letter.takes_file(o["kind"]) else 0
    pages_ = f": {dollars(o['cents'] - extra * config.EXTRA_PAGE)} for the first page and {dollars(config.EXTRA_PAGE)} for {'one more' if extra == 1 else f'each of the {extra} more'}" if extra > 0 else ""
    total, many = sum(x["cents"] for x in there), len(there) > 1
    each = f"{len(there)} letters, {dollars(o['cents'])} each. " if many else ""
    names = [e(x["values"]["to_name"]) for x in there]
    goes = f'<p class="cards">You pay for <b>{len(there)} letter{"s" if many else ""}</b>, to {", ".join(names[:-1]) + " and " if many else ""}{names[-1]}.</p>' if o["kind"] in config.SEVERAL else ""
    pay = seller(cfg, v["from_state"]) + goes + (f'<form method="post" action="{base}/pay" class="ways"><button class="btn wide" name="way" value="card">Pay {dollars(total)} by card</button><button class="btn wide line" name="way" value="paypal">Pay {dollars(total)} with PayPal</button></form><p class="soft cards">Credit or debit card: no PayPal account needed. The card form is on the secure page of PayPal, and we never see your card number.</p>'
           f'<p class="cards"><b>{"If one of the letters is not mailed, you get its whole price back." if many else "Not mailed? You get all your money back."}</b>{" Not delivered after 30 days? <a href=" + chr(34) + "/terms#second" + chr(34) + ">We mail it again once</a>, at our cost, if you ask by day 60." if config.SERVICES[o["service"]]["extra"] else ""}</p>'
           f'<p class="soft">{each}{e(config.SERVICES[o["service"]]["label"])}{pages_}. Once you pay it goes to print, and we cannot stop or change it. By paying you confirm that the details are right, that you may send this letter, and that you accept the <a href="/terms">terms</a>.</p>')
    if late and o["status"] in ("draft", "paying"):
        pay = '<p class="err" role="alert">Too few days are left for us to mail this in time, so we do not take payment. Take it to a post office yourself today, by Certified Mail.</p>'
    if o["status"] == "draft":
        again = v.get("doubts", [])
        body = (f'<div class="card look" role="status"><b>Please look at the address again</b><ul>{"".join(f"<li>{e(d)}</li>" for d in again)}</ul>'
                f'If it is right, just go on. If not, <a href="{base}/edit">change&nbsp;it</a>.</div>' if again else "") + body
        return page(cfg, "Check your letter", script=True, body=f'{steps(BUY, 2)}<h1>Read it before it goes</h1><p class="lead">{"Check both addresses and open your file once more." if letter.takes_file(o["kind"]) else "These are the exact words we will print."} Something wrong? <a href="{base}/edit">Change it</a>.</p>{body}{_who_gets_it(o, there, more) if o["kind"] in config.SEVERAL else ""}{pay}')
    held = o["status"] == "paying" and o["result"].get("held")
    title, text = HELD if held else DECLINED if o["status"] == "paying" and o["result"].get("declined") else STATUS[o["status"]]
    if many:
        text = text.replace("We returned the whole payment", "We returned its whole price")
    proof = ('<div class="card"><h2>Keep your proof</h2><p>One PDF with both addresses, the dates, the tracking number and the letter. If they say it never came, or a charge comes after the end date, show it to them or to your bank. '
           f'We erase the names and addresses after about {65 if config.SERVICES[o["service"]]["extra"] else 30} days, so save it now.</p><a class="btn" href="{base}/record.pdf">Save the record</a></div>')
    how = '<h2>How did it go?</h2><p>We are new, and we read every word: <a href="/contact?about=went#write">tell us in one line</a>.</p>'
    return page(cfg, title, f'{steps(SENT, DONE[o["status"]]) if o["status"] in DONE else ""}<h1>{e(title)}</h1><p class="lead">{e(text)}</p>{_tracking(o)}{_together(o, there)}{pay if o["status"] == "paying" and not held else ""}{proof if o["status"] == "mailed" else ""}{_second(o, second, problem, base)}{body}{how if o["status"] == "mailed" else ""}')


SECOND = {
    "asked": "We asked the printer for a second letter and wait for its answer. Look here again in a few minutes.",
    "mailed": "We mailed your letter again, at our cost. The tracking number above is the new one, and it can take 3 days to show.",
    "reached": "USPS shows that this letter was delivered, held for pickup or sent back to you. Then the free second letter does not apply. Think it is a mistake? Write to us.",
    "person": "A person is looking into it and will act within 2 business days. Come back to this page then.",
}


def _second(o, second, problem, base):
    if not second:
        return ""
    if second in SECOND:
        return f'<div class="card"><h2>A second letter</h2><p>{SECOND[second]}</p></div>'
    if second == "wait":
        return ('<div class="card"><h2>If it does not arrive</h2><p>If USPS does not show it as delivered 30 days after mailing, come back to this page. We mail it again once, at our cost. '
                '<a href="/terms#second">What this covers</a></p></div>')
    file = ('<label for="file">Your file again: we erased it</label><input id="file" name="file" type="file" multiple required>'
            + (f'<p class="err" role="alert">{e(problem)}</p>' if problem else "")) if letter.takes_file(o["kind"]) else ""
    form = ' enctype="multipart/form-data"' if file else ""
    return (f'<div class="card"><h2>It did not arrive?</h2><p>Look up the tracking number first. If USPS does not show it as delivered, we mail it again now, at our cost. We check with USPS\'s own record.</p>'
            f'<form method="post" action="{base}/again"{form}>{file}<button class="btn">Mail it again</button></form></div>')


def _tracking(o):
    number = o["result"].get("tracking")
    if not number and o["status"] == "mailed" and config.SERVICES[o["service"]]["extra"]:
        number = "It appears here within 3 days of mailing."
    shown = f'<a href="https://tools.usps.com/go/TrackConfirmAction?tLabels={e(number)}">{e(number)}</a>' if number and number.isdigit() else e(number or "")
    return f'<div class="card"><b>USPS tracking number</b><br>{shown}</div>' if number else ""


def message(cfg, title, text):
    return page(cfg, title, f'<h1>{e(title)}</h1><p class="lead">{e(text)}</p><p><a class="btn" href="/">Start here</a></p>')


def robots(cfg):
    if not cfg.live:
        return "User-agent: *\nDisallow: /\n"
    return f"User-agent: *\nDisallow: /order/\nSitemap: {cfg.base_url}/sitemap.xml\n"


def sitemap(cfg):
    paths = ["/", "/certified-mail", "/assistants", "/prices", "/help", "/contact", *articles.ARTICLES, *(["/cancel", "/cancel-policies", compare.PATH] if _companies(cfg) else []), *subjects(cfg), *(k["path"] for kind, k in letter.open_kinds(cfg).items() if full(kind))] if cfg.live else []
    # The day something on the page really changed, and only where we keep that day: a date that is always new is worth nothing to Google.
    read = f"{datetime.datetime.strptime(articles.READ, '%B %d, %Y'):%Y-%m-%d}"
    days = {f"/cancel/{slug}": c["read"] for slug, c in companies.COMPANIES.items()} | dict.fromkeys(articles.ARTICLES, read) | {compare.PATH: compare.READ}
    days |= dict.fromkeys(("/cancel", "/cancel-policies"), max([c["read"] for c in companies.COMPANIES.values()] + [n[3] for n in companies.NO_LETTER]))
    days |= {letter.KINDS[k]["path"]: guides.since(k) for k in letter.open_kinds(cfg) if guides.since(k)}
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>{e(cfg.base_url + p)}</loc>{f'<lastmod>{days[p]}</lastmod>' if p in days else ''}</url>" for p in paths) + "</urlset>\n")
