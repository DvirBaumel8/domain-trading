"""The pages people read before they trust us with a letter: prices, help, contact, terms, privacy. Every price comes from `config.py`.
What these pages promise must match what `service.py` does: change both together."""
from html import escape as e

import compare
import config
import letter
import upload
from look import behind, contact, dollars, page, questions


def who(cfg):
    return (f"{e(cfg.brand)} is an independent online service that prints and mails letters inside the United States. "
            "The letters are printed by our printing company and delivered by USPS. We are not part of USPS or of any government office.")


def prices(cfg):
    names = {"first_class": "Regular mail", "certified": "Certified Mail", "certified_receipt": "Certified Mail with Return Receipt"}
    ready = any("group" in k for k in letter.open_kinds(cfg).values())
    table = "".join(f'<tr><th scope="row">{name}</th><td data-name="One page">{dollars(config.PRICES[s])}</td></tr>' for s, name in names.items())
    return page(cfg, "Prices: what it costs to mail a letter", f"""<h1>Pay once. Postage included.</h1>
<p class="lead">Printing, the envelope and postage are in the price. No account, no subscription.</p>
<p><b>Pay with a credit or debit card, or with PayPal.</b> No PayPal account needed.</p>
<div class="scroll"><table><thead><tr><th>How it goes</th><th>One page</th></tr></thead><tbody>{table}</tbody></table></div>
<p><b>One price for every letter:</b> {"your own file, your own words, or a ready letter that we write from your answers" if ready else "your own file or your own words"}.</p>
<p class="soft">In a file the first page is in the price and each extra page is {dollars(config.EXTRA_PAGE)}, up to {upload.MAX_PAGES} pages. A long letter goes in a large flat envelope, at no extra charge.</p>
<h2>Which one do I need?</h2><ul><li><b>Regular mail</b> (USPS First-Class) is right for most letters. It has no tracking.</li>
<li><b>Certified Mail</b> has a tracking number and a USPS record that shows when it was delivered. Take it when you may have to prove it. If USPS does not show it as delivered after 30 days, <a href="/terms#second">we mail it again once, at our cost</a>.</li>
<li><b>Return Receipt</b> adds the signature of the person who received it. Take it when a contract or a law asks for one.</li></ul>
<p><a href="/certified-mail">How to send Certified Mail online</a> · <a href="/cost-to-mail-a-letter">What a stamp costs</a> · <a href="/mail-a-letter-online">Mail a letter without the post office</a></p>
<p><a class="btn" href="/upload">Mail a file</a></p><p><a href="/letter">Or write a letter</a></p>""", index=True, path="/prices",
                about="What it costs to print and mail a letter online: regular mail, Certified Mail and Return Receipt. One payment, no account, no subscription.")


CERTIFIED = (
    ("What does it prove?", "The USPS tracking record shows that USPS had a letter for that address, when it was delivered or tried, and in which city. It does not show what was inside. Keep your copy of the letter with it. If we printed your typed words, the record on your order page has both on one PDF."),
    ("Do I need Return Receipt too?", "Take it when a contract or a law asks for it, or when it matters who signed. You then get the signature of the person who received the letter. It is electronic, not the green card."),
    ("Is it cheaper at the post office?", "Yes. At the counter you pay USPS only, but you print the letter, fill in the Certified Mail form and stand in line. Here you pay for all of that to be done for you."),
    ("What if nobody signs?", "USPS leaves a notice and keeps the letter for a while. If it is refused or not collected, the tracking says so. That record can still help you: it shows that you wrote and when."),
    ("Can I send the same letter to several people?", "Yes, your own words or your own file. On the page where you read it, press \"Send the same letter to someone else too\". Up to five addresses in one payment, each at the full price, each in its own envelope and with its own tracking number if you chose Certified Mail."),
    ("Can I send it to a PO box?", "Yes, Certified Mail goes to PO boxes in the United States."),
    ("Can it carry my own signature?", "Yes. Sign the letter, take a photo or scan it, and upload that. The printed copy shows your signature."),
)


def certified(cfg):
    p, start = config.prices("any"), "/upload?service=certified"
    ready = any("group" in k for k in letter.open_kinds(cfg).values())
    uses = ("<h2>When people send it</h2><ul>"
            '<li>A gym or a club wants the cancellation in writing: <a href="/cancel/gym">gym cancellation letter</a>, or see <a href="/cancel">what each company asks for</a>.</li>'
            '<li>They say your letter never came, and <a href="/cancel/still-charged">they keep charging you</a>.</li>'
            "<li>A contract says that notice must be sent by Certified Mail.</li><li>You may have to show a bank, an insurer or a court that you wrote, and when.</li></ul>") if ready else ""
    return page(cfg, "Send Certified Mail online: upload it, we print and mail it", f"""<h1>Send Certified Mail online</h1>
<p class="lead">Upload a PDF or photos, or type your letter. We print it, put it in an envelope and hand it to USPS as Certified Mail. No post office, no forms, no account.</p>
<p><a class="btn" href="{start}">Upload my letter</a></p><p><a href="/letter?service=certified">Or type it here</a></p>
<div class="scroll"><table><thead><tr><th>One page, postage included</th><th>Price</th></tr></thead><tbody>
<tr><th scope="row">Certified Mail: tracking number and delivery record</th><td data-name="Price">{dollars(p["certified"])}</td></tr>
<tr><th scope="row">With Return Receipt: also the signature of the person who received it</th><td data-name="Price">{dollars(p["certified_receipt"])}</td></tr></tbody></table></div>
<p class="soft">Each more page of a file is {dollars(config.EXTRA_PAGE)}, up to {upload.MAX_PAGES} pages.{" A ready letter, written from your answers, costs the same." if ready else ""}</p>
<h2>How it works</h2><ol><li>Upload the letter and fill in the two addresses. We check them before you pay.</li><li>Read the finished letter and the whole price. Pay once, with a credit or debit card or with PayPal. No PayPal account needed.</li>
<li>The printer hands it to USPS, normally within 2 business days. The tracking number is on your order page, usually within 3 days of mailing.</li><li>Save the record: both addresses, the day, the tracking number and, if we printed your words, the letter itself.</li></ol>
<h2>If it does not arrive</h2><p>If USPS does not show the letter as delivered 30 days after mailing, we print and mail it again once, at our cost, if you ask between day 30 and day 60. This does not cover a wrong address, or a letter that was refused or not collected. <a href="/terms#second">The exact terms</a>.</p>
{uses}<h2>Questions</h2>{questions(CERTIFIED)}<p><a href="/certified-mail-cost">What Certified Mail costs at the post office</a> · <a href="/how-long-does-certified-mail-take">How long it takes</a> · <a href="/certified-mail-return-receipt">Return receipt</a> · <a href="/proof-of-mailing">Which proof do I need?</a></p><p><a class="btn" href="{start}">Upload my letter</a></p>""", index=True, path="/certified-mail",
                about="Send USPS Certified Mail online: upload a PDF or photos, or type your letter. We print and mail it, and you get the tracking number. No account.")


def machines(cfg):
    """/llms.txt: what an AI assistant needs to answer "can you mail this for me?", with the prices that are on sale. Plain facts, no advice to the reader."""
    kinds = letter.open_kinds(cfg).values()
    ready = [k for k in kinds if "group" in k]
    line = lambda kind: ", ".join(f"{config.SERVICES[s]['label']} {dollars(c)}" for s, c in sorted(config.prices(kind).items(), key=lambda x: x[1]))
    links = "\n".join(f"- [{k['title']}]({cfg.base_url}{k['path']})" for k in ready)
    return f"""# {cfg.brand}

> {cfg.brand} prints a letter, a PDF or photos on paper and mails it by USPS, from one United States address to another. One payment, no account, no subscription. The customer sees the finished letter before paying.

## Prices in US dollars, for one page, with printing, envelope and postage
- Your own file or your own words: {line("any")}
""" + (f"- A ready letter, written from the customer's answers: {line('resign')} (the same as the customer's own words)\n" if ready else "") + f"""- Each more page of a file: {dollars(config.EXTRA_PAGE)}, up to {upload.MAX_PAGES} pages
- The same letter or file to more people: up to {config.MOST_ADDRESSES} addresses in one payment, each at the full price
- These prices are for every letter since January 1, 2027. A higher price for a ready letter, seen somewhere else, is an old one.

## How it works
1. Open {cfg.base_url}/upload for a file, or {cfg.base_url}/letter for your own words{", or a ready letter below" if ready else ""}. Fill in both addresses.
2. Read the finished letter and the whole price.
3. Pay once, with a credit or debit card (no PayPal account needed) or with PayPal. A person reads the letter and pays on the page: an assistant can prepare everything else (below).
4. The printer hands the letter to USPS, normally within 2 business days. The order page shows each step, and the USPS tracking number for Certified Mail.

## For AI assistants: prepare the letter, the person reads it and pays
- MCP, no key and no sign-in: {cfg.base_url}/mcp (tools: get_prices_and_rules, find_letter, create_letter, get_letter_status)
- Plain HTTP: {cfg.base_url}/openapi.json
- Instructions, and links that open the form already filled in, for an assistant without tools: {cfg.base_url}/skill.md
- Looking for the address to cancel with a company, or if it takes a letter at all: {cfg.base_url}/api/letters?about=planet+fitness

## Limits
- Both addresses must be in the United States. Printed in black on white, in US Letter size.
- Files: PDF, {'JPG, PNG or .docx' if cfg.convert_url else 'JPG or PNG'}, up to 5 MB (photos up to 30 MB together), up to {upload.MAX_PAGES} pages.
- A letter printed from typed words ends with a typed name. For a signature by hand, sign the paper and upload a photo or a scan. Some offices accept only an original signature in ink, and a printed copy does not have one.
- Regular mail has no tracking. No delivery day can be promised.
- {cfg.brand} is not a law firm, gives no legal advice, and is not connected to the companies people write to.

## If something goes wrong
- A letter that is not mailed is paid back in full. A certified letter that USPS does not show as delivered after 30 days is mailed again once at our cost, if the customer asks by day 60 and the address was right. The full conditions: {cfg.base_url}/terms

## Pages
- [Send Certified Mail online]({cfg.base_url}/certified-mail)
- [Prices]({cfg.base_url}/prices)
- [Our prices next to nine other mailing services, and when another one is the better choice]({cfg.base_url}{compare.PATH})
- [Help]({cfg.base_url}/help)
- [Contact]({cfg.base_url}/contact)
""" + (f"\n## Ready letters\n{links}\n" if ready else "")


HELP = (
    ("Your letter", (
        ("Do I need an account?", "No. You write or upload, read it, and pay once."),
        ("What kind of file can I send?", f"A PDF in US Letter size, photos of the pages (JPG or PNG), or a Word file (.docx), up to {upload.MAX_PAGES} pages or {upload.MAX_PHOTOS} photos. We turn photos and Word files into a PDF, and you check it before you pay. If the form does not offer Word, save the file as a PDF first."),
        ("Is it printed in color?", "No. We print in black on white paper."),
        ("Can it carry my signature?", "A letter that we print from your words ends with your typed name. If you need a real signature, sign your letter, take a photo or scan it, and use Mail a file."),
        ("Can I send it outside the United States?", "Not now. Both addresses must be in the United States."))),
    ("Mailing and tracking", (
        ("When does it go out?", "It usually goes to the printer minutes after you pay, and on a busy day by the next day. The printer hands it to USPS, normally within 2 business days."),
        ("When does it arrive?", "USPS lists 1 to 5 days for First-Class Mail, after it has the letter. It is an estimate and nobody can promise a day. If a date matters, leave time."),
        ("How do I follow it?", "Your order page shows each step. If you give your email, we also write to you when the letter is on its way. With Certified Mail it also shows the USPS tracking number, usually within 3 days of mailing. Regular mail has no tracking."),
        ("I lost my order page", "If you paid with a PayPal account, its address is in the payment record there. If you paid by card or cannot find it, write to us: the day, the amount, and who the letter went to."))),
    ("Addresses", (
        ("Do you check the address?", "Yes, before you pay. We compare the ZIP code with the city and the state, and look for the street in the public address list of the US Census Bureau. If something does not fit, we ask you to look again. A check cannot promise delivery."),
        ("Can I send the same letter to several people?", "Yes, your own words or your own file: up to five addresses in one payment, each at the full price. Add them on the page where you read your letter."),
        ("It says my address was not found, but it is right", "Go on. The public list has no PO boxes and misses some new buildings."))),
    ("Changes and money back", (
        ("Can I stop or change a letter?", "Before you pay, yes, as often as you like. After you pay, no: it goes to print."),
        ("What if you do not mail it?", "You get all your money back, to the way you paid."),
        ("What if you print it wrong?", "Write to us within 60 days. We mail it again or return your money."),
        ("What if it never arrives?", "Certified Mail: if USPS does not show it as delivered 30 days after mailing, we mail it again once, at our cost. Ask on your order page between day 30 and day 60. It does not return the price. Regular mail has no tracking, so nobody can tell, and this does not cover it."),
        ("What if the address was wrong, or they refused the letter?", "We cannot return money for that or mail it again, so please check both addresses before you pay."))),
    ("Privacy and safety", (
        ("Who can read my letter?", "Our printing company in the United States (Lob) and the print shops it works with, to print it. Your order page has a long random address that cannot be guessed, but whoever has that address can read the letter, so keep it to yourself. After about 30 days, or 65 with Certified Mail, the words and addresses are erased from it. Our Privacy page says it all."),
        ("How long do you keep it?", "A letter you did not pay for: about a day. A file you uploaded: a day after it is mailed. The words and addresses of a paid letter: about 30 days, and with Certified Mail about 65, in case we have to mail it again."),
        ("Can I pay by card, without PayPal?", "Yes. Press \"Pay by card\" and type a credit or debit card. You do not need a PayPal account. The card form is on PayPal's secure page, because PayPal processes our cards. If you do have PayPal, press that button instead."),
        ("Do you see my card?", "No. PayPal handles the payment and we never get the card number."),
        ("Do you give legal advice?", "No. We print and mail what you approve. For advice on your rights, ask a lawyer or a free legal aid office."))),
)


def help_page(cfg):
    body = "".join(f"<h2>{title}</h2>{questions(asked)}" for title, asked in HELP)
    return page(cfg, "Help: sending a letter with us", f"""<h1>How can we help?</h1><p class="lead">Short answers. Still stuck? <a href="/contact">Write to us</a>.</p>{body}""",
                index=True, path="/help", about="Answers about mailing a letter online: files, delivery times, tracking, refunds and privacy.")


def contact_page(cfg, values=None, errors=None):
    values, errors = values or {}, errors or {}

    def bad(name):
        return f'<p class="err" id="{name}-e">{e(errors[name])}</p>' if name in errors else ""

    def mark(name):
        return f' aria-invalid="true" aria-describedby="{name}-e"' if name in errors else ""
    options = "".join(f'<option value="{k}"{" selected" if k == values.get("about") else ""}>{e(v)}</option>' for k, v in config.ABOUT.items())
    write = f"""<form class="card" id="write" method="post" action="/contact">{f'<p class="err" role="alert">{e(errors["all"])}</p>' if "all" in errors else ""}
<div><label for="about">What is it about?</label><select id="about" name="about">{options}</select></div>
<div><label for="message">Your message</label><textarea id="message" name="message" rows="6" maxlength="{config.MESSAGE}" required{mark("message")}>
{e(values.get("message", ""))}</textarea>{bad("message")}</div>
<div><label for="email">Your email, if you want an answer (optional)</label><input id="email" name="email" type="email" maxlength="100" autocomplete="email" value="{e(values.get("email", ""))}"{mark("email")}><p class="soft">Without it we read your message, but cannot answer.</p>{bad("email")}</div>
<div hidden><label for="website">Leave this empty</label><input id="website" name="website" tabindex="-1" autocomplete="off"></div>
<p class="soft">About an order? Tell us the day you paid, the amount and who the letter went to. Please never send a card number, a password or a Social Security number.</p><button class="btn">Send the message</button></form>""" if cfg.mails else ""
    return page(cfg, f"Contact {cfg.brand}", f"""<h1>Write to us</h1><p class="lead">We read every message. {"Leave your email and we" if write else "We"} answer within 2 business days, Monday to Friday.</p>{write}
<p>{"Or by email" if write else "By email"}: {contact(cfg)}</p>
<h2>Quicker than writing</h2><ul><li>Where is my letter? Your order page shows each step, and the tracking number for Certified Mail.</li>
<li>Lost the page? If you paid with a PayPal account, its address is in the payment record there. If you paid by card, write to us above.</li><li>Money back, files, delivery times: see <a href="/help">Help</a>.</li></ul>
<h2>Who we are</h2><p>{behind(cfg)} It is delivered by USPS. We are not part of USPS or of any government office.</p>""",
                index=not errors, path="/contact", about="Contact us about a letter, your data or misuse. We answer within 2 business days.", script=bool(write))


def _draft(cfg):
    return "" if cfg.live else '<p class="soft">Draft. Not in force: the service is not on sale yet.</p>'


def terms(cfg):
    return page(cfg, "Terms", f"""<h1>Terms</h1>{_draft(cfg)}
<h2>Who we are</h2><p>{who(cfg)} When you pay, the agreement is between you and {e(cfg.brand)}.</p>
<h2>What you buy</h2><ul><li>One letter, printed and handed to USPS for you, or the same letter to up to five addresses, each in its own envelope and at its own price. The price on the button is the whole price: printing, envelope and postage. You pay once. There is no subscription.</li>
<li>You choose the words, the file and the addresses, and you check them before you pay. We print them as they are.</li>
<li>Your letter usually goes to the printer minutes after you pay, and on a busy day by the next day. The printer hands it to USPS, normally within 2 business days. USPS decides how long delivery takes.</li></ul>
<h2>Changes and money back</h2><ul><li>Once you pay, the letter goes to print and we cannot stop or change it.</li>
<li>If we do not mail your letter, you get all your money back, to the way you paid. In an order for several addresses this goes for each letter: you get back the whole price of the one we did not mail.</li>
<li>If we made a mistake in printing, write to us within 60 days and we mail it again or return your money.</li>
<li id="second"><b>Not delivered? We mail it again.</b> If you paid for Certified Mail and, 30 days after mailing, USPS does not show the letter as delivered, we print and mail the same letter once more at our cost. Ask on your order page between day 30 and day 60. This does not cover an address that was wrong, or a letter that the other side refused or did not collect. It is one time for each letter, and it does not return the price.</li>
<li>We cannot return money for a wrong address, for a delay or loss at USPS, or because the other side did not agree with your letter.</li></ul>
<h2>What you may send</h2><ul><li>Only letters you have the right to send, in your own name or with permission.</li>
<li>Nothing illegal, false, threatening, harassing, hateful or sexual. No fraud, no fake bills, no pretending to be a person, a company or an office. No bulk advertising.</li>
<li>Nothing copied from a credit report or received from a credit bureau: our printing company does not accept it.</li>
<li>Nothing that harms or attacks our service or our printing company's.</li>
<li>You may not use the service if United States law bars you or the person you write to from it.</li>
<li>Our printing company, Lob, checks mail too. Its <a href="https://www.lob.com/AUP">rules for the mail it prints</a> apply to your letter, and it may refuse one. If a letter breaks these rules we may refuse it, and we answer lawful requests from the police or a court.</li>
<li>If your letter breaks these rules or the law, you are responsible for what it causes, to us and to others.</li></ul>
<h2>What we do not promise</h2><ul><li>We are not a law firm and do not give legal advice. We cannot promise that a letter meets a legal requirement or gets the result you want. If a date matters, leave time for the mail.</li>
<li>If something goes wrong, the most we owe you is what you paid for that letter, except where the law does not allow such a limit.</li></ul>
<h2>Your privacy</h2><p>Who gets your letter, what we keep and when we erase it: <a href="/privacy">our privacy page</a>.</p>
<h2>Contact</h2><p>{contact(cfg)}. We answer within 2 business days.</p>""", index=True, path="/terms",
                about=f"The terms of {cfg.brand}: what you buy, when your letter is mailed, and when you get your money back.")


DRIVE = ("""<li><b>A file from your Google Drive:</b> only if you press that button. You sign in at Google and pick the file there. We may open only what you picked, and your browser brings it into the form, like a file from your computer. """
         """Our server does not see your Google account, and as soon as the file is here the permission is given back. We use the file only to print and mail your letter, and erase it like any file you upload. """
         """What we receive from Google follows the <a href="https://developers.google.com/terms/api-services-user-data-policy">Google API Services User Data Policy</a>, including its Limited Use rules.</li>\n""")


def privacy(cfg):
    return page(cfg, "Privacy", f"""<h1>Privacy</h1>{_draft(cfg)}<ul>
<li><b>What we keep:</b> the names, the addresses and your words or file. We use them only to print and mail your letter.</li>
<li><b>Your email,</b> only if you give it: for news about that letter and nothing else. We erase it together with the letter.</li>
<li><b>For how long:</b> we erase an unpaid letter after about a day. We erase a file you uploaded a day after it was mailed or refunded, and the words and the addresses of a paid letter about 30 days after. With Certified Mail it is about 65 days, because we may have to mail it again. We keep the price, the dates and the payment number, for our books.</li>
<li><b>With an AI assistant:</b> it sends us what you told it for the letter, and we treat it the same way. We also count how often assistants use us: the name of the program, the words it searched with, which letter it chose, what went wrong, and whether the letter was opened and paid. Never a name, an address or the text of a letter. What the company of your assistant keeps is in its own rules.</li>
{DRIVE if cfg.drive else ''}<li><b>Who else gets it:</b> the printing company in the United States (Lob) and the print shops it works with get the letter and both addresses, and USPS delivers it. Lob keeps them for 90 days after printing, and copies may stay longer in its archives. PayPal handles your payment, and we never see your card. To check the address, the US Census Bureau gets the street, city, state and ZIP code the letter goes to, without any name. Resend delivers our emails to you. Each of them keeps data by its own rules.</li>
<li><b>A message from the contact page</b> comes to our mailbox as an email, through Resend, with your email address only if you typed it, and we use it only to read and answer you. The site itself keeps no copy.</li>
<li><b>Your order page</b> has a private address, and it is also written in your payment record at PayPal so that you can find it. Anyone you give it to can read the letter.</li>
<li><b>How the site is used:</b> we count visits, on our own server and for us only: the pages, the time on them, how far you scroll, where you click or tap and how the mouse moves, which form fields are used and whether they were filled in (never what you type, except the words in the letter search box), the site that sent you here, and your browser type, screen size, language and time zone. To count a person once a day, we turn the IP address and the browser type into a code, and delete its key the next day. We do not store the IP address. With an order we note which site or which of our posts sent you, to know what brings customers. We erase the path of clicks and mouse after 30 days, and these counts after 400 days. A browser that asks not to be tracked is not counted. <span id="counted">You can also <a href="/privacy?off=1">switch it off in this browser</a>.</span></li>
<li>No ads, no cookies from us, no outside company that follows you here, and no selling of data.</li>
<li>Please do not send a full Social Security, bank or card number unless a form needs it.</li>
<li>Want us to erase your letter sooner, or a question? Write to {contact(cfg)}.</li></ul>
<p class="soft">City names by ZIP code: <a href="https://www.geonames.org/">GeoNames</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p>""", index=True, path="/privacy",
                about=f"What {cfg.brand} keeps about your letter, who else gets it, and when we erase it.")
