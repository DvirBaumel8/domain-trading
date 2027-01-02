"""Answers to what people ask before they mail a letter: what it costs, how long it takes, which proof to buy. The post office's own way comes first, ours next to it.
Every USPS fact was read on the page in `SOURCE`. `USPS` holds the prices once: when USPS changes them (`weekly-check` says so), read the list again and change it here."""
from html import escape as e

import compare
import config
import upload
from look import dollars, page, questions

READ, EFFECTIVE = "December 31, 2026", "October 04, 2026"       # EFFECTIVE: as the price list writes it
SOURCE = {"list": ("USPS price list, Notice 123", "https://pe.usps.com/text/dmm300/Notice123.htm"), "rules": ("USPS mailing rules, 503", "https://pe.usps.com/text/dmm300/503.htm"),
          "delivery": ("USPS mailing rules, 508", "https://pe.usps.com/text/dmm300/508.htm"), "first": ("USPS First-Class Mail", "https://www.usps.com/ship/first-class-mail.htm"),
          "letters": ("USPS, how to send a letter", "https://www.usps.com/ship/letters.htm"), "address": ("USPS Business Mail 101, delivery address", "https://pe.usps.com/businessmail101?ViewName=DeliveryAddress"), "services": ("USPS mail services", "https://www.usps.com/ship/mail-shipping-services.htm")}
USPS = {"stamp": 82, "two": 111, "three": 140, "most": 169, "odd": 131, "flat": 169, "flat_more": 29, "card": 65, "certified": 555, "green": 465, "electronic": 291, "mailing": 245, "registered": 2090, "restricted": 1435, "express": 3825}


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
<h2>More about mailing a letter</h2><ul class="list card">{more}<li><a href="{compare.PATH}">Which service should mail your letter? Prices compared</a></li><li><a href="/certified-mail">Send Certified Mail online</a></li></ul>""", index=True, path=path, about=about)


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
         ("How long does it take with you?", "The printer normally hands your letter to USPS within 2 business days. Then the 1 to 5 days of USPS begin. If USPS does not show it as delivered after 30 days, we mail it again once, at our cost, if you ask by day 60."),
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


def envelope(cfg):
    sample = ('<div class="envelope" role="img" aria-label="An envelope: return address top left, stamp top right, delivery address in the middle"><p>DANA EXAMPLE<br>210 KING ST APT 4<br>AUSTIN TX&nbsp; 78701</p><b>STAMP</b>'
              '<p>JORDAN EXAMPLE<br>475 EXAMPLE AVE STE 200<br>COLUMBUS OH&nbsp; 43215</p></div>')
    return _page(cfg, "/how-to-address-an-envelope", "How to address an envelope, with a picture", "Your address top left, theirs in the bottom center, the stamp top right. See a picture, how to write apartments, companies and PO boxes, and the common mistakes.",
        "How to address an envelope", "Your address goes in the top left corner, their address in the bottom center, and the stamp in the upper right corner. All on the same side.",
        sample + "<h2>Line by line</h2><ol><li><b>Name.</b> The person or the company, in full.</li><li><b>Street address</b>, with the apartment or suite on the same line. If it does not fit, put it on its own line <b>above</b> the street, not below.</li>"
          "<li><b>City, state and ZIP code</b> on the last line. Nothing goes under it.</li></ol><h2>So that a machine can read it</h2><ul><li>Capital letters, in pen or permanent marker. No commas and no periods.</li><li>Two letters for the state: TX, NY, CA.</li>"
          "<li>Do not leave out words like East or West. USPS calls them very important.</li><li>Straight lines, parallel to the long side of the envelope.</li></ul>",
        (("How do I write to a person at a company?", "Put the person on the first line and the company on the second, then the street. USPS asks for the attention line on top, never at the bottom."),
         ("How do I address a letter to a PO box?", "Name, then PO BOX and the number in place of the street, then city, state and ZIP code. Certified Mail can go to a PO box too."),
         ("Do I have to write my own address?", "Write it. Without it the letter cannot come back to you if it cannot be delivered."),
         ("What if I do not know the ZIP code?", "Look it up on usps.com: it is free, and you only need the street and the city."),
         ("Can I write \"Resident\" instead of a name?", "Yes, for example for a neighbor whose name you do not know. For an official letter, use the full name."),
         ("Do you print the envelope for me?", "Yes. You type both addresses, we check them, and they are printed in the right place.")), ("letters", "address"))


def mail_time(cfg):
    u = USPS
    return _page(cfg, "/how-long-does-mail-take", "How long does it take for a letter to arrive?", "USPS lists 1 to 5 days for a First-Class letter. How it compares with Priority Mail Express, what makes a letter late, and what to do if it does not come.",
        "How long does it take for a letter to arrive?", "A letter with a stamp goes First-Class Mail, and USPS lists 1 to 5 days inside the United States. It is an estimate, not a promise.",
        _table(("USPS service", "Time USPS lists", "Price from", "Tracking"), [("First-Class letter", "1 to 5 days", dollars(u["stamp"]), "No"), ("First-Class with Certified Mail", "1 to 5 days", dollars(u["stamp"] + u["certified"]), "Yes"), ("Priority Mail Express, flat envelope", "1 to 3 days, with a money-back guarantee", dollars(u["express"]), "Yes")])
        + "<h2>What makes a letter late</h2><ul><li>It went into the mailbox after the last pickup of the day.</li><li>A Sunday or a holiday on the way.</li><li>A wrong ZIP code or a missing apartment number. USPS says that almost one in four pieces of mail has something wrong with the address.</li><li>They moved, and the letter is being forwarded.</li></ul>"
          "<h2>If a date matters</h2><p>Mail it at least two weeks early, or choose a service with tracking. If the date of mailing counts, ask at the counter for a postmark by hand. USPS does it for free.</p>",
        (("Can I track a letter with a normal stamp?", f"No. A letter gets a tracking number only with an added service. Certified Mail costs {dollars(u['certified'])} on top of postage."),
         ("Is mail delivered on Saturday?", "Yes. Regular mail comes Monday to Saturday, and not on postal holidays."),
         ("How long should I wait before I send it again?", "About two weeks for a regular letter. For anything with a deadline, do not wait: send a second one with tracking."),
         ("How long does it take with you?", "Add our printing. The printer normally hands your letter to USPS within 2 business days, and then the 1 to 5 days begin."),
         ("Does a letter across town arrive faster?", "Often, but not always. A local letter usually still goes through a sorting center first.")), ("first", "services", "address"))


def print_and_mail(cfg):
    p, extra = config.prices("any"), dollars(config.EXTRA_PAGE)
    return _page(cfg, "/print-and-mail-service", "Print and mail service: one letter or a 60-page file", f"Upload a file and we print it, put it in an envelope and mail it by USPS. {dollars(p['first_class'])} for one page with postage, {extra} for each more. No account, no monthly plan.",
        "Print and mail service for one letter at a time", "You send a file or type a letter. We print it, close the envelope, pay the postage and hand it to USPS. One payment, no account and no monthly plan.",
        _table(("What you mail", "Regular mail", "Certified Mail", "With return receipt"), [(name, *(dollars(p[s] + (n - 1) * config.EXTRA_PAGE) for s in ("first_class", "certified", "certified_receipt"))) for name, n in (("1 page", 1), ("5 pages", 5), ("20 pages", 20), ("60 pages, the most", 60))])
        + "<p class=\"soft\">Everything is in the price: paper, printing, envelope and postage.</p><h2>What people send</h2><ul><li>A signed form or a notice, scanned or as a photo.</li><li>An invoice to a customer who does not read email.</li><li>An appeal or a claim with its papers, in one file.</li><li>A letter to a landlord, an employer or an office.</li></ul>"
          "<h2>When another way is better</h2><ul><li>You have a printer, an envelope and a stamp: it is cheaper.</li><li>You mail hundreds of letters a month: a bulk mail company costs less for each.</li><li>The office wants ink on the original page: we print a copy.</li><li>You need color, or an address outside the United States: we do not do that now.</li></ul>",
        (("What files can I send?", "A PDF in US Letter size, a Word file, or photos of the pages. We show you the finished file before you pay."),
         ("How fast does it go out?", "The printer hands it to USPS normally within 2 business days. USPS then lists 1 to 5 days."),
         ("How do I know that it was mailed?", "Your order page shows each step. With Certified Mail it also shows the USPS tracking number."),
         ("Does the post office print documents?", "Bring your letter already printed: a post office is there to mail it. A copy shop or a library can print it, and then you mail it yourself."),
         ("Is my file private?", "It goes to our printing company in the United States and is erased from our server a day after it is mailed."),
         ("Can I send the same letter to several people?", "Yes, up to five addresses in one payment, each at the full price. Add them on the page where you read your letter.")), ("services", "list"))


def mail_pdf(cfg):
    p = config.prices("any")
    return _page(cfg, "/mail-a-pdf", "How to mail a PDF as a paper letter, step by step", f"Turn a PDF into a real paper letter: upload it, add two addresses, check it and pay. From {dollars(p['first_class'])} with postage, up to 60 pages, with Certified Mail if you need proof.",
        "How to mail a PDF as a paper letter", "Upload the PDF, type who it is from and who it goes to, look at the pages and pay. We print it and hand it to USPS. It takes about three minutes.",
        "<h2>Step by step</h2><ol><li><b>Save it as one PDF.</b> From an email: open the attachment and save it. From Google Docs: File, Download, PDF. On a phone: use Share, then Save to Files.</li><li><b>Upload it.</b> Up to 60 pages, in US Letter size.</li><li><b>Type both addresses.</b> We check them. The address is printed on a page of its own, so your pages stay as they are.</li>"
        f"<li><b>Choose the mail.</b> Regular {dollars(p['first_class'])}, Certified {dollars(p['certified'])}, each more page {dollars(config.EXTRA_PAGE)}.</li><li><b>Look at every page, then pay.</b></li></ol><h2>Before you upload</h2><ul><li>Is every form field filled in? Save the file, close it, and open it again to check.</li><li>Is it signed where it asks? Sign the paper and scan it, or sign in your PDF app.</li><li>Is it readable in black and white? We do not print in color.</li></ul>",
        (("My form has a password. Can I send it?", "Save a copy without the password first. We cannot print a locked file."),
         ("I only have paper. What now?", "Take a photo of each page from above, in good light, and upload the photos. We turn them into one PDF."),
         ("I have two PDFs. Can I send them together?", "Join them into one file first. On a Mac, Preview does it. On a phone or on Windows, print both into one PDF or use photos."),
         ("Is a printed signature enough?", "For most letters and many forms, yes. Some offices want ink on the original page. Read the form's instructions first."),
         ("Can I mail a tax form or a court paper?", "Only if the office takes a copy and you know its exact address. Look at the instructions of that form. For anything with a deadline, choose Certified Mail.")), ("first",))


def mail_invoice(cfg):
    p = config.prices("any")
    return _page(cfg, "/mail-an-invoice", "Mail an invoice online: upload it, we print and send it", f"Send a paper invoice without a printer or stamps. Upload the PDF from your invoicing app, and we mail it from {dollars(p['first_class'])} with postage. Certified Mail if it is overdue.",
        "How to mail an invoice", "Download the invoice from your app as a PDF, upload it here and type your customer's address. We print it and mail it, with the postage in the price.",
        _table(("When", "What to send", "With us"), [("The first invoice", "The invoice, by regular mail", dollars(p["first_class"])), ("A week or two late", "The invoice again, with a short friendly note", dollars(p["first_class"] + config.EXTRA_PAGE)), ("Still no answer", "A letter with the amount and a last day, with a record of delivery", dollars(p["certified"]))])
        + '<h2>What a paper invoice needs</h2><ul><li>Your name or company, address and phone.</li><li>An invoice number and the date.</li><li>What you did or sold, with the price of each part.</li><li>The total, the day it is due, and how to pay.</li></ul><p>No invoice file? Use our <a href="/business/overdue-invoice">letter about an overdue invoice</a> or our <a href="/money/payment-request">letter that asks for payment</a>: you fill in the details and we write it.</p>',
        (("Why mail an invoice at all?", "Some customers and public offices still work from paper, and an email is easy to miss. A letter on the desk is a second chance."),
         ("Does Certified Mail help me get paid?", "It does not make anyone pay. It shows that the invoice arrived, and on which day, which helps if it goes further."),
         ("Can I add a return envelope?", "No. Write on the invoice how to pay: a check to your address, a bank transfer or a payment link."),
         ("Can I send many invoices each month?", "One order is one letter. That is fine for a few. For hundreds, a bulk mail company costs less."),
         ("Will my logo be printed?", "Yes, as it is in your PDF, in black and white.")), ("first",))


def two_kinds(cfg):
    u, p = USPS, config.prices("any")
    return _page(cfg, "/certified-mail-vs-regular-mail", "Certified Mail or regular mail: which one do I need?", f"Regular mail costs {dollars(u['stamp'])} and leaves no record. Certified Mail adds {dollars(u['certified'])} and shows the day of delivery. When each one is right, with examples.",
        "Certified Mail or regular mail?", "Both travel the same way and take the same time. Certified Mail adds a receipt, a tracking number and a signature. You pay for the proof, not for speed.",
        _table(("", "Regular mail", "Certified Mail"), [("USPS price, 1 ounce", dollars(u["stamp"]), dollars(u["stamp"] + u["certified"])), ("With us, printed and mailed", dollars(p["first_class"]), dollars(p["certified"])), ("Time USPS lists", "1 to 5 days", "1 to 5 days"), ("Tracking number", "No", "Yes"), ("Somebody signs", "No", "Yes"), ("Left in the mailbox if nobody is home", "Yes", "No, a notice is left")])
        + "<h2>Take Certified Mail when</h2><ul><li>a contract or a rule says so, or gives a last day;</li><li>you cancel something that takes money every month;</li><li>you ask for a deposit, dispute a bill or appeal a decision;</li><li>you may have to show later that you wrote.</li></ul>"
          "<h2>Take regular mail when</h2><ul><li>it is a thank-you, a personal letter or a friendly reminder;</li><li>the person may not be home to sign. A regular letter still lands in the mailbox.</li></ul>",
        (("Can someone refuse Certified Mail?", "Yes. Then it comes back to you, and the tracking shows that. Some people send the same letter by regular mail too, so that one copy is in the mailbox."),
         ("Does Certified Mail look more serious?", "It does, because somebody has to sign. For a friend or a neighbor that can be too much."),
         ("Is it safer?", "It is recorded, not guarded. For something valuable, USPS has Registered Mail."),
         ("Can I send Certified Mail without going to the post office?", "Yes. Upload the letter here, and we print it, fill in the form and hand it over."),
         ("Do I also need the return receipt?", "Only if it matters who signed. The tracking already shows the day.")), ("list", "rules", "first"), "/upload?service=certified")


ARTICLES = {"/cost-to-mail-a-letter": ("How much it costs to mail a letter", letter_cost), "/certified-mail-cost": ("How much Certified Mail costs", certified_cost), "/how-long-does-certified-mail-take": ("How long Certified Mail takes", certified_time),
            "/certified-mail-return-receipt": ("Return receipt: green card or electronic", return_receipt), "/proof-of-mailing": ("Proof of mailing: which service shows what", kinds_of_proof), "/mail-a-letter-online": ("How to mail a letter without the post office", without_post_office),
            "/print-and-mail-service": ("Print and mail service: what it costs", print_and_mail), "/mail-a-pdf": ("How to mail a PDF", mail_pdf), "/mail-an-invoice": ("How to mail an invoice", mail_invoice),
            "/how-to-address-an-envelope": ("How to address an envelope", envelope), "/how-long-does-mail-take": ("How long a letter takes to arrive", mail_time), "/certified-mail-vs-regular-mail": ("Certified Mail or regular mail", two_kinds)}
