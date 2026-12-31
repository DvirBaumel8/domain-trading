"""Answers to what people ask before they mail a letter: what it costs, how long it takes, which proof to buy. The post office's own way comes first, ours next to it.
Every USPS fact was read on the page in `SOURCE`. `USPS` holds the prices once: when USPS changes them (`weekly-check` says so), read the list again and change it here."""
from html import escape as e

import config
import upload
from look import dollars, page, questions

READ, EFFECTIVE = "December 31, 2026", "October 04, 2026"       # EFFECTIVE: as the price list writes it
SOURCE = {"list": ("USPS price list, Notice 123", "https://pe.usps.com/text/dmm300/Notice123.htm"), "rules": ("USPS mailing rules, 503", "https://pe.usps.com/text/dmm300/503.htm"),
          "delivery": ("USPS mailing rules, 508", "https://pe.usps.com/text/dmm300/508.htm"), "first": ("USPS First-Class Mail", "https://www.usps.com/ship/first-class-mail.htm")}
USPS = {"stamp": 82, "two": 111, "three": 140, "most": 169, "odd": 131, "flat": 169, "flat_more": 29, "card": 65, "certified": 555, "green": 465, "electronic": 291, "mailing": 245, "registered": 2090, "restricted": 1435}


def _table(heads, rows):
    body = "".join(f'<tr><th scope="row">{name}</th>' + "".join(f'<td data-name="{h}">{c}</td>' for h, c in zip(heads[1:], cells)) + "</tr>" for name, *cells in rows)
    return f'<div class="scroll"><table><thead><tr>{"".join(f"<th>{h}</th>" for h in heads)}</tr></thead><tbody>{body}</tbody></table></div>'


def _page(cfg, path, title, about, heading, lead, body, asked, sources, start="/upload"):
    links = ", ".join(f'<a href="{SOURCE[s][1]}" rel="nofollow">{SOURCE[s][0]}</a>' for s in sources)
    more = "".join(f'<li><a href="{p}">{e(name)}</a></li>' for p, (name, _) in ARTICLES.items() if p != path)
    return page(cfg, title, f"""<h1>{heading}</h1><p class="lead">{lead}</p>{body}
<div class="card"><h2>Or let us do it</h2><p>Upload a PDF or type your letter. We print it, put it in an envelope and hand it to USPS. From {dollars(min(config.prices("any").values()))}, postage included, no account.</p>
<p><a class="btn" href="{start}">Upload my letter</a></p><p><a href="{start.replace("/upload", "/letter")}">Or type it here</a></p></div>
<h2>Questions</h2>{questions(asked)}<p class="soft">Read on {READ}: {links}. USPS can change prices and rules. We are not part of USPS.</p>
<h2>More about mailing a letter</h2><ul class="list card">{more}<li><a href="/certified-mail">Send Certified Mail online</a></li></ul>""", index=True, path=path, about=about)


def certified_cost(cfg):
    u, p = USPS, config.prices("any")
    base = u["stamp"] + u["certified"]
    return _page(cfg, "/certified-mail-cost", "How much does Certified Mail cost? USPS prices, line by line", f"What USPS charges for Certified Mail: postage, the {dollars(u['certified'])} fee and a return receipt, added up for one letter. And what it costs to have it done for you.",
        "How much does Certified Mail cost?", f"At the post office, a letter of up to one ounce by Certified Mail costs {dollars(base)}. With the green return receipt card it is {dollars(base + u['green'])}.",
        _table(("What you pay for", "At the post office", "With us, printed and mailed"), [
            ("Postage, up to 1 ounce", dollars(u["stamp"]), "included"), ("Certified Mail fee", dollars(u["certified"]), "included"), ("<b>Certified Mail, together</b>", f"<b>{dollars(base)}</b>", f"<b>{dollars(p['certified'])}</b>"),
            ("Return receipt, electronic", "+ " + dollars(u["electronic"]), "included below"), ("Return receipt, green card", "+ " + dollars(u["green"]), "not offered"),
            ("<b>With electronic return receipt</b>", f"<b>{dollars(base + u['electronic'])}</b>", f"<b>{dollars(p['certified_receipt'])}</b>")])
        + f"<p>The post office is cheaper. You print the letter, bring the envelope, fill in the form and wait in line. With us you pay for that work, and you send it from your phone.</p><h2>What makes it cost more</h2><ul><li>More weight: {dollars(u['two'])} postage up to 2 ounces and {dollars(u['three'])} up to 3, in place of {dollars(u['stamp'])}.</li>"
          f"<li>A large flat envelope: {dollars(u['flat'])} for the first ounce.</li><li>Restricted Delivery, only into the hands of the person you name: the Certified Mail fee is {dollars(u['restricted'])}.</li></ul>",
        (("Do I need the return receipt?", "Only if a contract or a law asks for a signature, or if it matters who signed. The tracking record already shows the day of delivery."),
         ("Is the electronic receipt as good as the green card?", "Both show who signed and when. The electronic one is cheaper and does not get lost in the mail. If your contract names the green card, use that one."),
         ("Can I buy Certified Mail online from USPS?", "USPS sells the fee through approved partners and postage software, and you still print and mail the letter. A mailing service like ours also prints it and hands it over."),
         ("Is there a cheaper way to prove that I mailed something?", f"Yes. A Certificate of Mailing costs {dollars(u['mailing'])} plus postage. It shows that you mailed something that day, and nothing about delivery."),
         ("When do prices change?", "USPS announces changes ahead of time, usually for January or July, and sometimes in between. These prices are from October 4, 2026.")), ("list", "rules"), "/upload?service=certified")


def letter_cost(cfg):
    u = USPS
    return _page(cfg, "/cost-to-mail-a-letter", "How much does it cost to mail a letter? Stamps by weight", f"One stamp is {dollars(u['stamp'])} for a letter up to one ounce, about four sheets. See the price by weight, for large envelopes and postcards, and with tracking.",
        "How much does it cost to mail a letter?", f"One First-Class stamp, {dollars(u['stamp'])}, mails a normal letter of up to one ounce anywhere in the United States. That is about four sheets of paper in a standard envelope.",
        _table(("What you mail", "USPS price"), [("Letter, up to 1 ounce (about 4 sheets)", dollars(u["stamp"])), ("Letter, up to 2 ounces (about 10 sheets)", dollars(u["two"])), ("Letter, up to 3 ounces (about 16 sheets)", dollars(u["three"])),
            ("Letter, up to 3.5 ounces, the most for a letter", dollars(u["most"])), ("Square or stiff envelope, up to 1 ounce", dollars(u["odd"])), ("Large flat envelope, up to 1 ounce", dollars(u["flat"])), ("Postcard", dollars(u["card"])), ("Certified Mail, on top of postage", "+ " + dollars(u["certified"]))])
        + f"<p class=\"soft\">Sheets: normal 20-pound paper, about 0.16 ounce each, with a standard envelope. Weigh it if you are close to the limit. A large envelope costs about {dollars(u['flat_more'])} more for each further ounce.</p>",
        (("How many pages can I send with one stamp?", "About four sheets in a standard envelope. Printed on both sides, that is eight pages."),
         ("What happens if there is not enough postage?", "The letter can come back to you, or the person you wrote to may be asked to pay the rest. If you are not sure, add postage."),
         ("Does a stamp include tracking?", f"No. For a letter you buy Certified Mail ({dollars(u['certified'])} on top of postage), which shows the day it was delivered."),
         ("What does it cost without a printer, stamps or envelopes?", f"With us one page by regular mail is {dollars(config.prices('any')['first_class'])}, with the paper, the envelope and the postage. Each more page of a file is {dollars(config.EXTRA_PAGE)}, up to {upload.MAX_PAGES} pages."),
         ("Does a Forever stamp still work after the price goes up?", "Yes. A Forever stamp always covers the first ounce of a letter, whatever the price is that day.")), ("list", "first"))


def certified_time(cfg):
    return _page(cfg, "/how-long-does-certified-mail-take", "How long does Certified Mail take?", "USPS lists 1 to 5 days for First-Class Mail, and Certified Mail travels with it. What can make it slower, and what to do when the tracking stands still.",
        "How long does Certified Mail take?", "Usually 1 to 5 days. A certified letter goes First-Class and travels with ordinary mail, so the proof does not make it faster. No day is guaranteed.",
        "<h2>What can add days</h2><ul><li><b>Nobody is home to sign.</b> USPS leaves a notice. The letter waits at the post office until somebody collects it or asks for it to be brought again.</li><li><b>Sundays and holidays.</b> Regular mail is not delivered on those days.</li>"
        "<li><b>A mail room.</b> Large companies often sign for a whole bag, and the letter then takes time to reach the right desk.</li></ul><h2>If nobody collects it</h2><p>USPS sends it back to you after 15 days. The tracking shows the attempt and the return. Keep both: they show that you wrote, and when.</p>"
        "<h2>If a date matters</h2><p>Look in your contract: does notice count from the day you mail it, or from the day they receive it? If it is the day they receive it, send it at least two weeks early.</p>",
        (("Is Certified Mail faster than regular mail?", "No. USPS handles it in transit as ordinary mail. What you buy is the mailing receipt and the delivery record."),
         ("What is faster?", "Priority Mail Express is for a letter that has to be there in 1 to 3 days. It costs much more, and you take it to a post office."),
         ("The tracking has not moved for days. What now?", "Letters are often scanned only at a few points, so wait a few days more. After that ask at your post office with the number, or send it again if a date is near."),
         ("How long does it take with you?", "The printer normally hands your letter to USPS within 2 business days. Then the 1 to 5 days of USPS begin. If USPS does not show it as delivered after 30 days, we mail it again once, at our cost."),
         ("Is it delivered on Saturday?", "Yes, on Saturdays like other mail, if somebody is there to sign.")), ("first", "rules", "delivery"), "/upload?service=certified")


def return_receipt(cfg):
    u, p = USPS, config.prices("any")
    return _page(cfg, "/certified-mail-return-receipt", "Certified Mail with return receipt: green card or electronic?", f"The green card costs {dollars(u['green'])} and comes back by mail. The electronic receipt costs {dollars(u['electronic'])} and is a file. What each shows, and when you need one.",
        "Certified Mail with return receipt", "Certified Mail shows that your letter was delivered, and when. A return receipt adds who signed for it. You buy it when you mail the letter, not later.",
        _table(("", "Certified Mail alone", "Electronic receipt", "Green card"), [("Price at USPS, on top of postage", dollars(u["certified"]), dollars(u["certified"] + u["electronic"]), dollars(u["certified"] + u["green"])),
            ("Day of delivery", "Yes, in the tracking", "Yes", "Yes"), ("Signature of who took it", "No copy for you", "Yes, a file", "Yes, on paper"), ("How you get it", "usps.com", "By email", "By mail"), ("With us, printed and mailed", dollars(p["certified"]), dollars(p["certified_receipt"]), "Not offered")])
        + "<h2>When you need it</h2><ul><li>Your contract, your lease or a law says \"return receipt requested\".</li><li>It may matter who in the company took the letter.</li><li>You are getting ready for small claims court and want the signature in your papers.</li></ul><p>For most cancellations and complaints Certified Mail alone is enough.</p>",
        (("Does the electronic receipt count?", "USPS offers both forms as its return receipt. Read your contract or the rule you follow: if it names the green card, or PS Form 3811, use the card."),
         ("What if they refuse to sign?", "Then nobody signs, and the letter comes back to you. The tracking shows that it was refused. Keep the letter closed, with that record."),
         ("Can I add it after I mailed the letter?", "The normal way is to buy it with the mailing. Ask at the post office about a delivery record if you forgot."),
         ("Does it show what I wrote?", "No. It shows that something was delivered, and to whom. Keep a copy of the letter with it. When you type your letter with us, the record on your order page has the words and the number together."),
         ("Can only one person be allowed to sign?", f"Yes, with Restricted Delivery. At USPS that Certified Mail fee is {dollars(u['restricted'])}. We do not offer it.")), ("list", "rules"), "/upload?service=certified_receipt")


def kinds_of_proof(cfg):
    u = USPS
    return _page(cfg, "/proof-of-mailing", "Proof of mailing: certificate, Certified or Registered Mail?", "Four ways to prove that you mailed a letter, what each one shows and what USPS charges: Certificate of Mailing, Certified Mail, return receipt, Registered Mail.",
        "How to prove that you mailed a letter", "First decide what you may have to show: that you mailed it, that it arrived, who signed, or that something valuable was kept safe. Each has its own service.",
        _table(("USPS service", "What it shows", "Fee, on top of postage"), [("Certificate of Mailing", "That you mailed something on that day. Nothing about delivery.", dollars(u["mailing"])), ("Certified Mail", "That you mailed it, and the day it was delivered or tried.", dollars(u["certified"])),
            ("Certified Mail with return receipt", "The same, and who signed.", f"{dollars(u['certified'] + u['electronic'])} electronic, {dollars(u['certified'] + u['green'])} green card"), ("Registered Mail", "The same as Certified. The letter is also kept under lock on the way, and can be insured.", f"from {dollars(u['registered'])}")])
        + "<h2>Certified or Registered?</h2><p>Certified Mail is for words that matter: a notice, a cancellation, a dispute. Registered Mail is for things that are worth money: a passport, a deed, jewelry. It is slower and costs much more. For a letter, Certified Mail is what people mean.</p>"
          "<h2>What is not good proof</h2><ul><li>A photo of the envelope. It shows that you wrote it, not that you mailed it.</li><li>A stamp from the mailbox. You do not keep the envelope.</li><li>A tracking number without a copy of the letter. Keep both together.</li></ul>",
        (("Is a Certificate of Mailing enough?", "It is, where the rule is that notice counts on the day you mail it. It does not help if they say that nothing came."),
         ("Can I get a Certificate of Mailing from you?", "No. We offer regular mail, Certified Mail, and Certified Mail with electronic return receipt."),
         ("Does any of them prove what was inside?", "No, none of them. Keep a copy of the letter with the receipt. A second person who saw you close the envelope can also help."),
         ("Is email proof enough?", "Sometimes. If your contract accepts email, an answer from them is good proof. If it says \"in writing by mail\", mail it."),
         ("How long should I keep the record?", "Until the matter is closed, and for a contract a few years longer. Save it as a file: the page at usps.com does not stay forever.")), ("list", "rules"), "/upload?service=certified")


def without_post_office(cfg):
    p = config.prices("any")
    return _page(cfg, "/mail-a-letter-online", "How to mail a letter online, without printer or stamps", "No printer, no stamps, no post office: three ways to mail a real paper letter from your phone or computer, what each costs, and what to check before you pay.",
        "How to mail a letter without going to the post office", "You have three ways: buy postage online and print it yourself, leave a stamped letter for your mail carrier, or use a service that prints and mails it for you.",
        _table(("Way", "You need", "Good for"), [("Stamp it and leave it in your own mailbox", "Printer, envelope, stamp", "A regular letter of a few pages"), ("Postage software", "Printer, envelope, and often a monthly plan", "Many letters every month"), ("A mailing service like ours", "A phone", "One letter now, or Certified Mail without the form")])
        + f"<h2>How it works with us</h2><ol><li>Upload a PDF, a Word file or photos of the pages, or type the letter.</li><li>Fill in both addresses. We check them.</li><li>Read the finished letter and see the whole price: {dollars(p['first_class'])} for a page by regular mail, {dollars(p['certified'])} by Certified Mail.</li><li>Pay by card or PayPal. We print it and hand it to USPS, normally within 2 business days.</li></ol>"
          "<h2>What to check in any service</h2><ul><li>Do you see the letter before you pay?</li><li>Is postage in the price, or is it added at the end?</li><li>Is it one payment, or a plan that renews?</li><li>What happens if the letter does not arrive?</li></ul>",
        (("Can I send a letter that I signed by hand?", "Yes. Sign the paper, take a photo or scan it, and upload that. The printed copy shows your signature."),
         ("Who sees my letter?", "It is printed by machine at our printing company in the United States and closed in an envelope. What we keep and for how long is on our privacy page."),
         ("Can I mail it from outside the United States?", "Yes, you can order from anywhere. Both addresses on the letter must be in the United States."),
         ("Can an AI assistant do it for me?", "It can prepare the letter and give you a link. You read it and pay. See the page about AI assistants."),
         ("Can I send a form to the government this way?", "Often yes. First check whether the office wants ink on the original page, because we print a copy.")), ("first",))


ARTICLES = {"/cost-to-mail-a-letter": ("How much it costs to mail a letter", letter_cost), "/certified-mail-cost": ("How much Certified Mail costs", certified_cost), "/how-long-does-certified-mail-take": ("How long Certified Mail takes", certified_time),
            "/certified-mail-return-receipt": ("Return receipt: green card or electronic", return_receipt), "/proof-of-mailing": ("Proof of mailing: which service shows what", kinds_of_proof), "/mail-a-letter-online": ("How to mail a letter without the post office", without_post_office)}
