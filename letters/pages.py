"""The HTML. Every value typed by a person goes through `e`."""
from html import escape as e

import config
import letter
import library
import upload

CSS = """:root{--ink:#1c2430;--soft:#5b6675;--paper:#fffdf8;--bg:#f3efe6;--line:#ddd5c5;--stamp:#b3372b;--go:#1d4f47}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:var(--go)}.wrap{max-width:720px;margin:0 auto;padding:20px 18px 60px}header{display:flex;justify-content:space-between;align-items:center;padding:6px 0 26px}
.brand{font:700 20px Georgia,serif;color:var(--ink);text-decoration:none}.post{border:2px solid var(--stamp);color:var(--stamp);border-radius:4px;padding:2px 9px;font-size:12px;letter-spacing:.09em;text-transform:uppercase;transform:rotate(-3deg)}
h1{font:700 clamp(30px,7vw,44px)/1.12 Georgia,serif;margin:0 0 14px;text-wrap:balance}h2{font:700 22px Georgia,serif;margin:34px 0 10px}.lead{font-size:19px;color:var(--soft);margin:0 0 22px}
.card{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:20px;margin:16px 0}.btn{display:inline-block;background:var(--go);color:#fff;border:0;border-radius:9px;padding:14px 22px;font:600 17px system-ui,sans-serif;text-decoration:none;cursor:pointer}.wide{width:100%;text-align:center}
.btn:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid #e0a63b;outline-offset:2px}
label{display:block;font-weight:600;font-size:15px;margin:12px 0 4px}input,select,textarea{width:100%;font:inherit;padding:11px;border:1px solid #b9b1a1;border-radius:8px;background:#fff;color:var(--ink)}input,select{height:50px}input[type=file]{height:auto}summary{font:700 17px Georgia,serif;padding:13px 0;cursor:pointer;border-top:1px solid var(--line)}.list{list-style:none;padding:0;margin:0}.list li{margin:0;border-top:1px solid var(--line)}.list a{display:block;padding:11px 0}
.row{display:grid;grid-template-columns:1fr 92px 98px;gap:10px;align-items:end}.opt{display:flex;gap:12px;align-items:flex-start;border:1px solid var(--line);border-radius:9px;padding:13px;margin:10px 0;font-weight:400}.opt input{flex:none;width:20px;height:20px;margin-top:3px}.opt b{display:block}.opt i{margin-left:auto;font:700 18px Georgia,serif}
.err{color:var(--stamp);font-size:14px;margin:4px 0 0}.soft{color:var(--soft);font-size:15px}.demo{background:#ffe9a8;padding:9px 18px;text-align:center;font-size:15px}
.letter{background:#fff;border:1px solid var(--line);box-shadow:0 10px 26px #0002;padding:clamp(20px,6vw,48px);font:16px/1.6 Georgia,serif;overflow-wrap:anywhere}.letter p:empty{height:.6em;margin:0}.letter address{font-style:normal;margin-bottom:22px}
ol{padding-left:22px}li{margin:7px 0}footer{border-top:1px solid var(--line);margin-top:44px;padding-top:16px}"""


def page(cfg, title, body, index=False):
    demo = "" if cfg.live else '<div class="demo">Demo: nothing is charged and no letter is mailed.</div>'
    robots = "" if index and cfg.live else '<meta name="robots" content="noindex">'
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)}</title>{robots}<link rel="stylesheet" href="/style.css"></head><body>{demo}<div class="wrap">'
            f'<header><a class="brand" href="/">{e(cfg.brand)}</a><span class="post">By mail</span></header><main>{body}</main>'
            f'<footer class="soft">We print and mail letters you approve. We are not a law firm, and we are not connected to the companies you write to. Questions: {_contact(cfg)}. '
            f'<a href="/terms">Terms</a> &middot; <a href="/privacy">Privacy</a></footer></div></body></html>')


def dollars(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def home(cfg):
    def link(k):
        return f'<li><a href="{k["path"]}">{e(k["title"])}</a></li>'
    own = "".join(f'<div class="card"><h2 style="margin-top:0">{e(k["title"])}</h2><p>{e(k["intro"])}</p><a class="btn" href="{k["path"]}">{word}</a></div>'
                  for k, word in ((letter.KINDS["upload"], "Choose my file"), (letter.KINDS["any"], "Write my letter")))
    kinds = [k for k in letter.open_kinds(cfg).values() if "group" in k and k["group"] != library.FORMS]
    official = [k for k in letter.open_kinds(cfg).values() if k.get("group") == library.FORMS]
    official = (f'<div class="card"><h2 style="margin-top:0">{library.FORMS}</h2><p>Fill in the official form and upload it. '
                f'We know where it goes, and we mail it there.</p><ul class="list">{"".join(link(k) for k in official)}</ul></div>') if official else ""
    ready = "".join(f'<details><summary>{e(g)}</summary><ul class="list">{"".join(link(k) for k in kinds if k["group"] == g)}</ul></details>' for g in library.GROUPS if any(k["group"] == g for k in kinds))
    ready = (f'<div class="card"><h2 style="margin-top:0">{len(kinds)} ready letters</h2><p>Pick a subject and fill in a few details. '
             f'We write the letter, and you read it before you pay.</p>{ready}</div>') if kinds else ""
    return page(cfg, f"{cfg.brand}: mail a letter from your phone", f"""
<h1>Mail a real letter from your phone.</h1>
<p class="lead">{"Send your own file, write your own words, or fill in a ready letter." if kinds else "Send your own file or write your own words."} We print it and mail it. No printer, no stamps, no post office.</p>{own}
{ready}{official}
<h2>How it works</h2><ol><li>You type your details and the address it goes to.</li><li>You read the finished letter before you pay.</li>
<li>We print it and hand it to USPS. Pick regular mail, or Certified Mail with a tracking number.</li></ol>""", index=True)


def _field(name, values, errors, label="", need=False):
    usual, longest, required = letter.FIELDS[name]
    required = required or need
    label = label or usual
    v, bad = e(values.get(name, "")), errors.get(name)
    more = f' id="{name}" name="{name}"' + (" required" if required else "") + (f' aria-invalid="true" aria-describedby="{name}-e"' if bad else "")
    if name.endswith("_state"):
        box = f"<select{more}><option value=''>-</option>" + "".join(f"<option{' selected' if s == values.get(name) else ''}>{s}</option>" for s in letter.STATES) + "</select>"
    elif name in ("note", "body"):
        box = f'<textarea{more} rows="{12 if name == "body" else 3}" maxlength="{longest}">\n{v}</textarea>'
    elif name == "signed":
        box = f'<input{more} type="date" value="{v}">'
    else:
        box = f'<input{more} maxlength="{longest}" value="{v}">'
    return (f'<div><label for="{name}">{e(label)}{"" if required else " (optional)"}</label>{box}'
            + (f'<p class="err" id="{name}-e">{e(bad)}</p>' if bad else "") + "</div>")


def form(cfg, kind, values, errors):
    k = letter.KINDS[kind]

    def f(*names):
        return "".join(_field(n, values, errors, k.get("labels", {}).get(n, ""), n in k.get("need", ())) for n in names)

    def side(s):
        return _field(s + "_name", values, errors, k["company"] if s == "to" else "") + f(s + "_line1", s + "_line2") + f'<div class="row">{f(s + "_city", s + "_state", s + "_zip")}</div>'
    prices = config.prices(kind)
    chosen = values.get("service") or next(iter(prices))
    options = "".join(f'<label class="opt"><input type="radio" name="service" value="{s}"{" checked" if s == chosen else ""}><span><b>{e(config.SERVICES[s]["label"])}</b>'
                      f'<span class="soft">{e(config.SERVICES[s]["note"])}</span></span><i>{dollars(cents)}</i></label>' for s, cents in prices.items())
    words = f'<div class="card">{f("body")}</div>' if kind == "any" else ""
    how = ""
    to = side("to")
    if "to" in k:
        to = ("<address>" + "<br>".join(e(x) for x in letter.address(k["to"], "to")) + "</address>"
              + '<p class="soft">The mailing address printed in the official form. It is the same for everyone.</p>')
    if letter.takes_file(kind):
        bad, how = errors.get("file"), ' enctype="multipart/form-data"'
        words = ('<div class="card"><h2 style="margin-top:0">Your file</h2><div><label for="file">PDF file</label>'
                 f'<input id="file" name="file" type="file" accept="application/pdf,.pdf" required{' aria-invalid="true" aria-describedby="file-e"' if bad else ""}>'
                 + (f'<p class="err" id="file-e">{e(bad)}</p>' if bad else "")
                 + f'<p class="soft">Up to {upload.MAX_PAGES} pages, US Letter, 5 MB. The first page is in the price; each more is {dollars(config.EXTRA_PAGE)}.</p></div></div>')
        if values and not bad:
            words += '<p class="soft">For your privacy the browser does not keep the file. Please choose it again.</p>'
    top = '<p class="err" role="alert">Please fix the marked fields.</p>' if errors else ""
    return page(cfg, k["title"], f"""<h1>{e(k["title"])}</h1><p class="lead">{e(k["intro"])}</p>{top}
<form method="post" action="{k["path"]}"{how}><div class="card"><h2 style="margin-top:0">Who is it going to?</h2>{to}</div>
<div class="card"><h2 style="margin-top:0">Your details</h2>{side("from")}{"" if kind == "any" else f(*k["fields"])}</div>{words}
<div class="card"><h2 style="margin-top:0">How should we send it?</h2>{options}<p class="soft">Price includes printing, envelope and postage. US addresses only.</p></div>
<button class="btn wide">See my letter</button></form>
<h2>Good to know</h2><ul>{"".join(f"<li>{e(t)}</li>" for t in k["tips"])}</ul>""", index=not errors)


STATUS = {
    "paying": ("We are checking your payment", "If you paid, this page will update within a few minutes. If you did not, you can go back and pay. You will not be charged twice."),
    "paid": ("Paid. Your letter is next in line", "It goes to the printer soon, on a busy day by tomorrow. Keep the address of this page to come back to it."),
    "sending": ("Your letter is at the printer", "We are waiting for the printer to confirm. You can close this page and come back to it."),
    "review": ("We are looking into your letter", "Something stopped it, and a person needs to check. Your order is saved."),
    "refunding": ("We could not mail this letter", "Your money is on its way back, to the way you paid. Check both addresses before you try again."),
    "refunded": ("We could not mail this letter", "We returned the whole payment, to the way you paid. Your bank may take a few days to show it. Check both addresses before you try again."),
    "mailed": ("Your letter is on its way to USPS", "The printer has it. Keep this page: it is your record."),
}


def order(cfg, o, late=False):
    base = f"/order/{o['link']}"
    if not o["values"]:
        title = "This letter was sent" if o["status"] == "mailed" else "This order is closed"
        return page(cfg, "Your letter", f'<h1>{title}</h1><p class="lead">We erased the names and addresses, as promised.</p>{_tracking(o)}')
    v = o["values"]
    shown = "".join(f"<p>{e(p)}</p>" for p in letter.paragraphs(o["kind"], v))
    sides = "".join("<address>" + "<br>".join(e(x) for x in letter.address(v, s)) + "</address>" for s in ("from", "to"))
    if letter.takes_file(o["kind"]):
        n = v["pages"]
        shown = (f'<p><b>Your file, {n} page{"s" if n > 1 else ""}.</b> Printed in black and white, on {"both sides" if n > upload.ONE_SIDED else "one side"}. '
                 'The addresses go on a page of their own in front.</p>')
    body = f'<div class="letter">{sides}{shown}</div><p><a href="{base}/letter.pdf">{"Open your file" if letter.takes_file(o["kind"]) else "Open as PDF"}</a></p>'
    pay = (f'<form method="post" action="{base}/pay"><button class="btn wide">Pay {dollars(o["cents"])} and mail it</button></form>'
           f'<p class="soft">{e(config.SERVICES[o["service"]]["label"])}. By paying you confirm that the details are right, that you may send this letter, and that you accept the <a href="/terms">terms</a>.</p>')
    if late and o["status"] in ("draft", "paying"):
        pay = '<p class="err" role="alert">Too few days are left for us to mail this in time, so we do not take payment. Take it to a post office yourself today, by Certified Mail.</p>'
    if o["status"] == "draft":
        return page(cfg, "Check your letter", f'<h1>Read it before it goes</h1><p class="lead">{"Check both addresses and open your file once more." if letter.takes_file(o["kind"]) else "These are the exact words we will print."} Something wrong? <a href="{base}/edit">Change it</a>.</p>{body}{pay}')
    title, text = STATUS[o["status"]]
    return page(cfg, title, f'<h1>{e(title)}</h1><p class="lead">{e(text)}</p>{_tracking(o)}{pay if o["status"] == "paying" else ""}{body}')


def _tracking(o):
    number = o["result"].get("tracking")
    if not number and o["status"] == "mailed" and config.SERVICES[o["service"]]["extra"]:
        number = "It appears here within 3 days of mailing."
    return f'<div class="card"><b>USPS tracking number</b><br>{e(number)}</div>' if number else ""


def message(cfg, title, text):
    return page(cfg, title, f'<h1>{e(title)}</h1><p class="lead">{e(text)}</p><p><a class="btn" href="/">Start here</a></p>')


def _draft(cfg):
    return "" if cfg.live else '<p class="soft">Draft. Not in force: the service is not on sale yet.</p>'


def _contact(cfg):
    return f'<a href="mailto:{e(cfg.contact)}">{e(cfg.contact)}</a>'


def terms(cfg):
    return page(cfg, "Terms", f"""<h1>Terms</h1>{_draft(cfg)}
<h2>What you buy</h2><ul><li>One letter, printed and handed to USPS for you. The price on the button is the whole price: printing, envelope and postage. You pay once. There is no subscription.</li>
<li>You choose the words, the file and the addresses, and you check them before you pay. We print them as they are.</li>
<li>Your letter usually goes to the printer minutes after you pay, and on a busy day by the next day. The printer hands it to USPS, normally within 2 business days. USPS decides how long delivery takes.</li></ul>
<h2>Changes and money back</h2><ul><li>Once you pay, the letter goes to print and we cannot stop or change it.</li>
<li>If we do not mail your letter, you get all your money back, to the way you paid.</li>
<li>If we made a mistake in printing, write to us within 60 days and we mail it again or return your money.</li>
<li>We cannot return money for a wrong address, for a delay or loss at USPS, or because the other side did not agree with your letter.</li></ul>
<h2>What you may send</h2><ul><li>Only letters you have the right to send, in your own name or with permission.</li>
<li>Nothing illegal, false, threatening, harassing, hateful or sexual. No fraud, no fake bills, no pretending to be a person, a company or an office. No bulk advertising.</li>
<li>You may not use the service if United States law bars you or the person you write to from it.</li>
<li>Our printing company checks mail too. Its rules for the mail it prints apply to your letter, and it may refuse one. If a letter breaks these rules we may refuse it, and we answer lawful requests from the police or a court.</li>
<li>If your letter breaks these rules or the law, you are responsible for what it causes, to us and to others.</li></ul>
<h2>What we do not promise</h2><ul><li>We are not a law firm and do not give legal advice. We cannot promise that a letter meets a legal requirement or gets the result you want. If a date matters, leave time for the mail.</li>
<li>If something goes wrong, the most we owe you is what you paid for that letter, except where the law does not allow such a limit.</li></ul>
<h2>Contact</h2><p>{_contact(cfg)}. We answer within 2 business days.</p>""", index=True)


def privacy(cfg):
    return page(cfg, "Privacy", f"""<h1>Privacy</h1>{_draft(cfg)}<ul>
<li><b>What we keep:</b> the names, the addresses and your words or file. We use them only to print and mail your letter.</li>
<li><b>For how long:</b> we erase an unpaid letter after about a day. We erase a file you uploaded a day after it was mailed or refunded, and the words and the addresses of a paid letter about 30 days after. We keep the price, the dates and the payment number, for our books.</li>
<li><b>Who else gets it:</b> the printing company in the United States (Lob) gets the letter and both addresses, and USPS delivers it. PayPal handles your payment, and we never see your card. Each of them keeps data by its own rules.</li>
<li><b>Your order page</b> has a private address, and it is also written in your payment record at PayPal so that you can find it. Anyone you give it to can read the letter.</li>
<li>No ads, no tracking, no cookies from us, and no selling of data.</li>
<li>Please do not send a full Social Security, bank or card number unless a form needs it.</li>
<li>Want us to erase your letter sooner, or a question? Write to {_contact(cfg)}.</li></ul>""", index=True)


def robots(cfg):
    if not cfg.live:
        return "User-agent: *\nDisallow: /\n"
    return f"User-agent: *\nDisallow: /order/\nSitemap: {cfg.base_url}/sitemap.xml\n"


def sitemap(cfg):
    paths = ["/", *(k["path"] for k in letter.open_kinds(cfg).values())] if cfg.live else []
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>{e(cfg.base_url + p)}</loc></url>" for p in paths) + "</urlset>\n")
