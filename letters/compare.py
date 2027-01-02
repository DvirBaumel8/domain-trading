"""`/compare-mailing-services`: who prints and mails a letter for you, at what price, ours among them.
Assistants quote pages like this one (work order 49). So each number comes from that service's own page, read on `READ`, with the link beside it, and the page says plainly when somebody else is the better choice.
Read all of them again every two months (`quality/run.py` A5 says when), and change `SERVICES` and `READ` together. No logo, no opinion about a service, no "best"."""
import datetime

import config
import upload
from look import contact, dollars, e, page, questions

PATH, READ = "/compare-mailing-services", "2027-01-02"
UNKNOWN = "Not on its page"
# name: price page, [one page by regular mail, Certified Mail, Certified Mail with electronic return receipt] in cents, account, one more page, the most pages, color, abroad.
# A tuple of cents is a price that the service gives in parts: we add them up, and the page says so.
SERVICES = {
    "DocuPost": ("https://docupost.com/pricing/", (148, (148, 1025), (148, 1325)), "Yes, $10 deposit", "$0.30, and $2.50 once from page 6", "118", "Yes", "Yes"),
    "LetterStream": ("https://www.letterstream.com/pricing/", (127, 863, 1154), "Yes, free", "$0.12 a side", "14 sheets, then a large envelope", "Yes", "Registered Mail only"),
    "Postmarkr": ("https://postmarkr.com/pricing", (225, 1295, 1595), "Yes, free", "$0.20 and a small fee", "118", "Yes", "No"),
    "Mailform": ("https://www.mailform.io/pricing/", (299, (299, 899), (299, 899, 302)), "No", "$0.49", UNKNOWN, "Yes", "Yes"),
    "Fax and Mail": ("https://faxandmail.com/pricing", (299, 1179, 1489), "No", "In the price, up to 6", "6", UNKNOWN, UNKNOWN),
    "PostalForm": ("https://postalform.com/pricing", (340, 1140, 1440), "No", "$0.20", "398, or 118 certified", "Yes", "Yes"),
    "CancelStamp": ("https://cancelstamp.com/pricing", (995, 1995, 2195), UNKNOWN, "It writes the letter", UNKNOWN, UNKNOWN, UNKNOWN),
    "Online Certified Mail": ("https://www.onlinecertifiedmail.com/", ("No", "Signed only", 1149), UNKNOWN, "In the price, up to 8 sheets", "14 sheets", UNKNOWN, UNKNOWN),
    "Send Certified Mail": ("https://www.sendcertifiedmail.com/pricing", (UNKNOWN, 843, 1134), "Yes", "$0.40", UNKNOWN, "Yes", UNKNOWN)}


def _total(price):
    return sum(price) if isinstance(price, tuple) else price


def _price(price):
    return price if isinstance(price, str) else dollars(_total(price)) + ("*" if isinstance(price, tuple) else "")


def services(cfg):
    """(name, link, three prices, the rest), ours with the prices on sale now, by the price of one page; the two without one come last."""
    p = config.prices("any")
    ours = (cfg.base_url + "/prices", (p["first_class"], p["certified"], p["certified_receipt"]), "No", dollars(config.EXTRA_PAGE), str(upload.MAX_PAGES), "No", "No")
    return sorted(((name, *s) for name, s in ({cfg.brand: ours} | SERVICES).items()), key=lambda s: (not isinstance(s[2][0], int), s[2][0] if isinstance(s[2][0], int) else 0, s[0]))


def _table(cfg, heads, cells, more=""):
    body = "".join(f'<tr{" class=ours" if s[0] == cfg.brand else ""}><th scope="row"><a href="{e(s[1])}"{"" if s[0] == cfg.brand else " rel=nofollow"}>{e(s[0])}</a></th>' + "".join(f'<td data-name="{h}">{e(c)}</td>' for h, c in zip(heads, cells(s))) + "</tr>" for s in services(cfg))
    return f'<div class="card scroll many compare {more}"><table><thead><tr><th scope="col">Service</th>{"".join(f"""<th scope="col">{h}</th>""" for h in heads)}</tr></thead><tbody>{body}</tbody></table></div>'


def show(cfg):
    day = datetime.date.fromisoformat(READ)
    read, n = f"{day:%B} {day.day}, {day.year}", len(SERVICES) + 1
    say = lambda name, i: dollars(_total(SERVICES[name][1][i]))
    asked = (("What is the cheapest way to mail one page online?", f"Without an account: Mailform and Fax and Mail, {say('Mailform', 0)}. With an account: LetterStream from {say('LetterStream', 0)} and DocuPost {say('DocuPost', 0)}, where you first put at least $10 on the account."),
             ("Who sends Certified Mail for the lowest price?", f"With an account, Send Certified Mail ({say('Send Certified Mail', 1)}) and LetterStream (from {say('LetterStream', 1)}). Without one, PostalForm ({say('PostalForm', 1)}) and Fax and Mail ({say('Fax and Mail', 1)})."),
             ("Is it cheaper to mail it myself?", "Yes, if you have a printer, an envelope and the time. A stamp costs much less than any service here, and so does Certified Mail at the post office counter."),
             ("Does the post office print and mail letters for me?", "No. USPS carries the letter. Printing, folding and handing it over is what these services sell."),
             ("Do these letters arrive faster?", "No. They all travel with USPS, like a letter from your mailbox. What differs is how soon each service hands it over."))
    return page(cfg, f"{n} services that mail a letter for you: prices compared", f"""<h1>Which service should mail your letter?</h1>
<p class="lead">Ten services print your letter and mail it in the United States. Here is what each one charges for the same page, from its own price page.</p>
<p>We run {e(cfg.brand)}, one of the {n}. We are not the cheapest, and below we say when another one fits you better.</p>
<h2>The price of one page</h2><p>Black and white, with printing, envelope and postage. Read on {read}.</p>
{_table(cfg, ("Regular", "Certified", "Signed", "Account"), lambda s: (*map(_price, s[2]), s[3]))}
<p class="soft">* This service gives its price in parts, and we added them up. "Signed" is Certified Mail with the USPS electronic return receipt, which shows who signed. At {e("Online Certified Mail")} it is always in the price. CancelStamp does not say which kind it sends. LetterStream writes "as low as".</p>
<h2>Take another service when</h2><ul>
<li><b>price is all that matters.</b> With an account, DocuPost and LetterStream cost the least. Without one, look at Mailform and Fax and Mail.</li>
<li><b>you need a certified letter with a signature record and already have the letter.</b> Online Certified Mail asks {say("Online Certified Mail", 2)} for up to 8 sheets, and Send Certified Mail {say("Send Certified Mail", 2)} for one page, with an account.</li>
<li><b>you want color, or it goes abroad.</b> We do neither. PostalForm, Mailform and DocuPost do both.</li>
<li><b>it is very long.</b> PostalForm takes up to 398 pages. We stop at {upload.MAX_PAGES}.</li>
<li><b>you may change your mind after paying.</b> Fax and Mail waits about 4 hours before it prints.</li>
<li><b>you send hundreds.</b> We take up to {config.MOST_ADDRESSES} addresses in one order. LetterStream and DocuPost take whole lists.</li></ul>
<h2>Take {e(cfg.brand)} when</h2><ul>
<li><b>the letter is not written yet.</b> <a href="/#letters">Our ready letters</a> cover landlords, refunds, bills, jobs and memberships. You answer a few questions and read the finished letter before you pay. It costs the same as your own file. For cancellations, CancelStamp writes the letter too.</li>
<li><b>you cancel with a company and do not know where to write.</b> We looked up <a href="/cancel">the address on the company's own page</a>, with the link and the day.</li>
<li><b>you have the pages on your phone.</b> Photos of them are fine, and so is a PDF{" or a Word file" if cfg.convert_url else ""}.</li>
<li><b>it must not get lost.</b> If USPS does not show a certified letter as delivered after 30 days, we mail it once more at our cost. <a href="/terms#second">The exact terms</a>.</li></ul>
<p><a class="btn" href="/#letters">Find my letter</a></p><p><a href="/upload">I already have a file</a></p>
<h2>Pages, color and mail abroad</h2>
{_table(cfg, ("One more page", "Most pages", "Color", "Abroad"), lambda s: s[4:], "two")}
<h2>How we made this page</h2><p>We opened each service's own home, price and help pages as a visitor on {read}. We did not order from them, so this says nothing about how well they work. "{UNKNOWN}" means that we did not find it there. It may still be possible. Click2Mail is not in the table: it shows only "starting from" prices. Nobody paid to be here. Prices change, so open the link before you decide.</p>
<h2>Questions</h2>{questions(asked)}<p>More: <a href="/cost-to-mail-a-letter">what a stamp costs</a>, <a href="/certified-mail-cost">what Certified Mail costs at the post office</a>.</p>
<p class="soft">A price is wrong or a service is missing? Tell us: {contact(cfg, "", "The comparison page")}. We are not connected to the other services.</p>""",
                index=True, path=PATH, wide=True, about=f"One page by regular or Certified Mail at {n} online services, from {dollars(min(s[2][0] for s in services(cfg) if isinstance(s[2][0], int)))}. Prices from their own pages, with links, and when each one fits.")
