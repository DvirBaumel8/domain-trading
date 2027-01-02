"""Offline tests: demo vendors, recorded-shape fakes for PayPal and Lob, a real server on a free local port."""
import csv, hashlib, html, datetime, http.client, io, json, os, re, sqlite3, sys, tempfile, threading, unittest
from http.server import ThreadingHTTPServer
from urllib.parse import urlencode
from html import escape as html_text
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fpdf import FPDF
from PIL import Image
from pypdf import PdfReader, PdfWriter

import addresses
import articles
import app
import companies
import compare
import config
import forms
import guides
import info
import letter
import look
import library
import limits
import pages
import policies
import proof
import timeshare
import upload
import vendors
from service import Busy, Service, words_for
from store import Store

GOOD = {"from_name": "Dana Miller", "from_line1": "12 Oak St", "from_line2": "", "from_city": "Austin", "from_state": "tx", "from_zip": "78701",
        "to_name": "Example Gym", "to_line1": "500 Main St", "to_line2": "", "to_city": "Dallas", "to_state": "TX", "to_zip": "75201",
        "account": "A-1001", "note": "", "service": "certified"}


SHARE = {**GOOD, "signed": "2027-01-15", "note": "Example Resort, unit 12, week 30"}


def own_pdf(pages=1, size="Letter", password="", turn=0):
    doc = FPDF(unit="in", format=size)
    doc.set_font("Helvetica", size=12)
    for i in range(pages):
        doc.add_page()
        doc.cell(text=f"My page {i + 1}")
    if password:
        doc.set_encryption(owner_password="o", user_password=password)
    raw = bytes(doc.output())
    if turn:
        w = PdfWriter(clone_from=io.BytesIO(raw))
        for page in w.pages:
            page.rotate(turn)
        out = io.BytesIO(); w.write(out); raw = out.getvalue()
    return raw


def multipart(fields, pdf):
    return vendors._multipart(fields, pdf)


def text(pdf):
    return " ".join(PdfReader(io.BytesIO(pdf)).pages[0].extract_text().split())


class Clock:
    t = 1_800_000_000

    def __call__(self):
        return self.t


LIVE = {"LETTERS_LIVE": "1", "LETTERS_BASE_URL": "https://x.example", "LETTERS_BRAND": "X", "LETTERS_CONTACT": "help@x.example",
        "PAYPAL_CLIENT_ID": "a", "PAYPAL_SECRET": "b", "LOB_API_KEY": "live_c"}


class Pay(vendors.DemoPayments):
    """Answers each capture and lookup from a list; the last answer repeats."""
    def __init__(self, *answers):
        self.answers, self.created, self.refunds, self.refunded = list(answers) or [True], 0, [], []

    def refund(self, order):
        self.refunded.append(order["id"])
        a = self.refunds.pop(0) if self.refunds else True
        if isinstance(a, Exception):
            raise a
        return a

    def create(self, order, back, cancel, card=True):
        self.created += 1
        return f"P{self.created}", "https://www.paypal.com/checkoutnow?token=x"

    def capture(self, order):
        a = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(a, Exception):
            raise a
        return a

    lookup = capture


class Printer:
    steps = {"in_transit"}

    def seen(self, letter_id):
        return self.steps

    def __init__(self, *answers, number="9407", later=()):
        self.answers, self.posted, self.number, self.later, self.asked = list(answers), [], number, list(later), 0

    def tracking(self, letter_id):
        self.asked += 1
        a = self.later.pop(0) if self.later else ""
        if isinstance(a, Exception):
            raise a
        return a

    def post(self, order, pdf):
        self.posted.append((order["id"], pdf))
        a = self.answers.pop(0) if self.answers else None
        if a:
            raise a
        return {"letter_id": "ltr_1", "tracking": self.number, "expected": ""}


def service(pay=None, printer=None, **env):
    clock = Clock()
    s = Service(config.Config(env), Store(":memory:", clock), pay or Pay(), printer or Printer())
    s.clock = clock
    return s


def order(s, **changes):
    link, _, errors = s.draft("gym", {**GOOD, **changes})
    assert not errors, errors
    return lambda: s.store.by_link(link)


class Letter(unittest.TestCase):
    def test_words_and_one_page(self):
        values, errors = letter.clean("gym", GOOD)
        self.assertEqual(errors, {})
        t = text(letter.FPDFLetter("gym", values, app_day(), preview=True).bytes)
        for part in ("My member or account number: A-1001", "Example Gym", "Dallas, TX 75201", "Dana Miller"):
            self.assertIn(part, t)

    def test_print_file_leaves_the_address_area_empty(self):
        values, _ = letter.clean("gym", GOOD)
        self.assertNotIn("500 Main St", text(letter.FPDFLetter("gym", values, app_day()).bytes))

    def test_bad_input_is_named(self):
        for change, field in (({"from_zip": "123"}, "from_zip"), ({"to_state": "ZZ"}, "to_state"), ({"from_name": ""}, "from_name"),
                              ({"note": "x" * 401}, "note"), ({"from_name": "דנה"}, "from_name"), ({"to_name": "x" * 41}, "to_name")):
            with self.subTest(change):
                self.assertIn(field, letter.clean("gym", {**GOOD, **change})[1])

    def test_own_words_are_printed_as_typed(self):
        values, errors = letter.clean("any", {**GOOD, "body": "Dear Sam,\r\n\r\n\r\n\r\nThank  you for the book.\r\nDana"})
        self.assertEqual((errors, values["body"]), ({}, "Dear Sam,\n\nThank you for the book.\nDana"))
        t = text(letter.FPDFLetter("any", values, app_day()).bytes)
        self.assertIn("Dear Sam, Thank you for the book. Dana", t)
        self.assertNotIn("cancel", t)
        self.assertIn("body", letter.clean("any", GOOD)[1])
        self.assertIn("one page", letter.clean("any", {**GOOD, "body": "x\n" * 60})[1]["body"])

    def test_longest_input_still_fits_on_one_page(self):
        big = {n: "W" * longest for n, (_, longest, _) in letter.FIELDS.items() if n != "email" and not n.endswith(("_state", "_zip"))}
        for kind in ("service", "hoa", "mortgage"):
            with self.subTest(kind=kind):
                self.assertEqual(letter.clean(kind, {**GOOD, **big, "note": "word " * 79})[1], {})

    def test_timeshare_notice_and_only_laws_that_were_read(self):
        values, errors = letter.clean("timeshare-fl", SHARE, Clock.t)
        self.assertEqual(errors, {})
        t = text(letter.FPDFLetter("timeshare-fl", values, app_day()).bytes)
        for part in ("On January 15, 2027 I signed", "Example Resort, unit 12", "721.10, Florida Statutes", "Contract number: A-1001"):
            self.assertIn(part, t)
        for code, law in timeshare.LAWS.items():
            self.assertEqual(f"timeshare-{code}" in letter.KINDS, bool(law["read"]))
            self.assertGreaterEqual(law["days"], 7)

    def test_every_ready_letter(self):
        full = {"account": "A-1001", "when": "February 1, 2027", "vin": "1HGCM82633A004352", "miles": "42,000", "amount": "$1,250.00", "note": "the fact in question", "extra": "a detail"}
        self.assertEqual({v[0] for v in library.LETTERS.values()}, set(library.GROUPS))
        self.assertEqual(len(letter.PATHS), len(letter.KINDS))
        for key, (_, _, _, _, _, fields, lines, _) in library.LETTERS.items():
            with self.subTest(key):
                names = {f for f, _, _ in fields}
                used = set(re.findall(r"{(\w+)}", " ".join(text for _, text in lines))) - {f for f in letter.FIELDS if f.startswith(("from_", "to_"))}
                self.assertEqual(used, names)                                       # nothing asked in vain, nothing printed unasked
                for field, text_ in lines:                                          # an optional answer never leaves a hole in a line
                    optional = {f for f, _, need in fields if not need}
                    self.assertLessEqual(set(re.findall(r"{(\w+)}", text_)) & optional, {field})
                base = {**GOOD, "account": "", "note": ""}
                values, errors = letter.clean(key, {**base, **{f: full[f] for f in names}})
                self.assertEqual(errors, {})
                printed = text(letter.FPDFLetter(key, values, app_day()).bytes)
                self.assertNotRegex(printed, r"[{}]|\$\$|\.\.")
                self.assertEqual(set(letter.clean(key, base)[1]), {f for f, _, need in fields if need})
                longest = {f: "x" * letter.FIELDS[f][1] for f in names & {"account", "when", "note", "extra"}}
                self.assertEqual(set(letter.clean(key, {**base, **{f: full[f] for f in names}, **longest})[1]), set())     # still one page
                words = " ".join(text_ for _, text_ in lines)
                for law in re.findall(r"\d+ (?:U\.S\.C\.|CFR) [\w.]+(?:\(\w+\))*(?:-\d+)?", words):
                    self.assertIn(law.rstrip("."), library.LAWS)                    # every law named has its official page
        for field, bad in (("amount", "a lot"), ("vin", "123"), ("miles", "many")):
            key = {"amount": "owed"}.get(field, "warranty")
            self.assertIn(field, letter.clean(key, {**GOOD, **full, field: bad})[1])

    def test_google_is_shown_only_pages_with_enough_of_their_own(self):
        cfg = config.Config(LIVE)
        listed = pages.sitemap(cfg)
        for kind, k in letter.open_kinds(cfg).items():
            body = pages.form(cfg, kind, {}, {})
            self.assertEqual("noindex" in body, not pages.full(kind), kind)
            self.assertEqual(f"{k['path']}</loc>" in listed, pages.full(kind), kind)
        self.assertIn("/cancel/la-fitness</loc><lastmod>2026-12-29</lastmod>", listed)
        self.assertNotIn("/prices</loc><lastmod>", listed)          # no day kept: none is claimed

    def test_every_company_page_is_reached_from_its_neighbours(self):
        cfg = config.Config(LIVE)
        shown = [k for k in letter.open_kinds(cfg).values() if "slug" in k]
        links = "".join(pages._alike(cfg, k["slug"]) for k in shown)
        for k in shown:
            self.assertGreaterEqual(links.count(f'href="{k["path"]}"'), 2, k["path"])

    def test_the_policy_table_counts_what_the_data_says(self):
        body, lines = policies.show(config.Config(LIVE)), policies.table().splitlines()
        n = len(companies.COMPANIES) + len(companies.NO_LETTER)
        self.assertEqual(len(lines), n + 1)
        online = sum(row["online_or_app"] == "yes" for row in csv.DictReader(lines))
        self.assertIn(f"Only {online} of the {n}", body)
        for name, how, _, _, ways in companies.NO_LETTER:
            for way, words in (("phone", ("phone", "calls")), ("email", ("email",)), ("in person", ("branch", "store", "club", "office", "desk", "in person"))):
                self.assertTrue(way not in ways or any(w in how.lower() for w in words), (name, way))
        self.assertNotIn("letter", {w for *_, ways in companies.NO_LETTER for w in ways})

    def test_no_two_pages_share_a_title_or_a_description(self):
        cfg, seen = config.Config(LIVE), {}
        bodies = {k["path"]: pages.form(cfg, kind, {}, {}) for kind, k in letter.open_kinds(cfg).items()} | {p: show(cfg) for p, (_, show) in articles.ARTICLES.items()} | {p: pages.subject(cfg, p) for p in guides.SUBJECTS}
        for path, body in bodies.items():
            for words in (re.search("<title>(.*?)</title>", body)[1], re.search('name="description" content="(.*?)"', body)[1]):
                self.assertEqual(seen.setdefault(words, path), path, words)

    def test_a_personal_letter_does_not_sound_like_an_office(self):
        for kind, k in letter.KINDS.items():
            if k.get("lines"):
                self.assertEqual(letter.manners(kind)[1] == "Warmly,", k["group"] == library.PEOPLE, kind)
        warm = letter.paragraphs("condolence", {**guides.DANA, **guides.GUIDES["condolence"][2]})
        self.assertEqual((warm[0], warm[-2]), ("Dear Morgan and family,", "Warmly,"))

    def test_the_guides_show_a_letter_we_would_really_print(self):
        for key, (title, about, answers, questions) in guides.GUIDES.items():
            with self.subTest(key):
                values, errors = letter.clean(key, {"account": "", "note": "", **guides.DANA, **answers})
                self.assertEqual(errors, {})
                self.assertNotRegex(" ".join(letter.paragraphs(key, values)), r"[{}]|\$\$|\.\.")
                self.assertLessEqual(len(title), 60)
                self.assertLessEqual(len(about), 160)
                self.assertGreaterEqual(len(questions), 5)
                words = about + " ".join(q + a for q, a in questions)
                self.assertNotRegex(words, r"\$\d")                                # prices live in config.py only
                for law in re.findall(r"\d+ (?:U\.S\.C\.|CFR) [\w.]+(?:\(\w+\))*(?:-\d+)?", words):
                    self.assertIn(law.rstrip("."), library.LAWS)
                self.assertIn("Sample letter", pages.form(config.Config(LIVE), key, {}, {}))
        self.assertLessEqual({k for k in guides.GUIDES if k not in ("debt", "credit")}, set(letter.open_kinds(config.Config(LIVE))))        # a long page for a letter that is not on sale helps nobody
        page = pages.form(config.Config(LIVE), "resign", {}, {})
        self.assertIn('<link rel="canonical" href="https://x.example/work/resignation-letter">', page)
        self.assertIn('<meta name="description"', page)

    def test_written_guides_open_for_google_on_their_day(self):
        waiting = [k for kinds in guides.OPENS.values() for k in kinds]
        self.assertEqual(len(waiting), len(set(waiting)))
        self.assertLessEqual(set(waiting), set(guides.GUIDES))
        self.assertEqual([guides.shown("storage", d) for d in ("2027-01-14", "2027-01-15")], [False, True])
        self.assertTrue(guides.shown("insurance", "2027-01-01"))
        for kind in letter.open_kinds(config.Config(LIVE)):          # none is for sale without a page of its own
            self.assertTrue(kind in guides.GUIDES or "slug" in letter.KINDS[kind] or kind in ("any", "upload"), kind)

    def test_regular_mail_is_chosen_first_where_nobody_needs_proof(self):
        """Dvir, 1 Jan 2027: a page that says "from" the low price must not choose the high one for no reason. The prices stay the same."""
        self.assertLessEqual(library.REGULAR_FIRST, set(library.LETTERS))
        for kind in library.LETTERS:
            if kind in library.REGULAR_FIRST:
                self.assertEqual((next(iter(config.prices(kind))), config.prices(kind)), ("first_class", config.PRICES), kind)
        for kind in ("gym", "deposit", "insurance", "leasebreak", "denial"):          # a date or money hangs on it
            self.assertEqual(next(iter(config.prices(kind))), "certified", kind)

    def test_bing_finds_our_name_on_the_site_and_the_day_of_each_guide(self):
        page = pages.sitemap(config.Config(LIVE))
        self.assertRegex(page, r"/cancel/insurance</loc><lastmod>2027-01-01<")
        self.assertRegex(config.INDEXNOW, r"^[0-9a-f]{32}$")

    def test_a_letter_with_an_unread_law_is_demo_only(self):
        demo, live = config.Config({}), config.Config({**LIVE, "LETTERS_OFFER": "all"})
        self.assertIn("debt", letter.open_kinds(demo))
        with mock.patch.dict(library.LAWS["15 U.S.C. 1692g"], read=""):
            self.assertNotIn("debt", letter.open_kinds(live))
            self.assertIn("deposit", letter.open_kinds(live))
        with mock.patch.dict(library.LAWS["15 U.S.C. 1692g"], read="2026-12-29"):
            self.assertIn("debt", letter.open_kinds(live))

    def test_the_first_opening_leaves_out_letters_that_lean_on_a_legal_right(self):
        cfg = config.Config(LIVE)
        kinds = letter.open_kinds(cfg)
        for name in ("upload", "any", "gym", "resign", "foia", "thanks", "medical", "agencyfile"):
            self.assertIn(name, kinds)
        for name in ("credit", "debt", "card", "mortgage", "pmi", "timeshare-fl"):
            self.assertNotIn(name, kinds)
        self.assertIn(library.WORK, pages.home(cfg))

    def test_every_letter_has_the_same_price_and_the_pages_say_so(self):
        for kind in letter.KINDS:
            for service, cents in config.prices(kind).items():
                self.assertEqual(cents, {"first_class": 395, "certified": 1195, "certified_receipt": 1495}[service], kind)
        cfg = config.Config(LIVE)
        self.assertIn("From $3.95, postage included. A ready letter costs no more", pages.home(cfg))
        self.assertIn("One price for every letter:", info.prices(cfg))
        for path in (pages.home(cfg), info.prices(cfg), info.certified(cfg), info.machines(cfg)):
            self.assertNotRegex(path, r"costs? more:|\$6\.95|\$16\.95|\$19\.95")

    def test_letters_opened_on_31_december_name_no_law(self):
        for name in library.OPENED:
            words = " ".join(text_ for _, text_ in library.LETTERS[name][6])
            self.assertNotRegex(words, r"U\.S\.C\.|CFR|\bAct\b|\blaw\b", name)
            self.assertIn(name, letter.open_kinds(config.Config(LIVE)))

    def test_articles_say_where_and_when_they_were_read(self):
        cfg = config.Config(LIVE)
        for path, (_, show) in articles.ARTICLES.items():
            body = show(cfg)
            title, about = re.search("<title>(.*?)</title>", body)[1], re.search('name="description" content="(.*?)"', body)[1]
            self.assertLessEqual(len(title), 65, path); self.assertLessEqual(len(about), 165, path)
            self.assertIn(articles.READ, body); self.assertIn("usps.com", body); self.assertIn(path + "<", pages.sitemap(cfg))
            self.assertIn(f'rel="canonical" href="https://x.example{path}"', body)
        cost = articles.certified_cost(cfg)
        for price in ("$6.37", "$9.28", "$11.02", "$11.95", "$14.95"):         # USPS alone, with each receipt, and ours
            self.assertIn(price, cost)

    def test_the_comparison_shows_every_price_with_its_page_and_ours_from_the_price_list(self):
        cfg = config.Config({**LIVE, "LETTERS_OFFER": "plain"})
        body, p = compare.show(cfg), config.prices("any")
        names = [s[0] for s in compare.services(cfg)]
        self.assertEqual((len(names), sorted(names)), (10, sorted([cfg.brand, *compare.SERVICES])))
        self.assertIn(">10 services", body); self.assertIn("Ten services", body)
        for name, (link, prices, *rest) in compare.SERVICES.items():
            self.assertTrue(link.startswith("https://") and len(prices) == 3 and len(rest) == 5, name)
            self.assertEqual(body.count(f'<a href="{link}" rel=nofollow>{name}</a>'), 2, name)
        ours = re.search("<tr class=ours>(.*?)</tr>", body)[1]
        for price in p.values():
            self.assertIn(f">{look.dollars(price)}<", ours)
        known = [s[2][0] for s in compare.services(cfg) if isinstance(s[2][0], int)]
        self.assertEqual(known, sorted(known))                                      # by price, so ours is not put first
        self.assertIn("We are not the cheapest", body); self.assertGreater(p["first_class"], min(known))
        self.assertIn("$11.98*", body); self.assertIn("$15.00*", body)              # the parts of Mailform, added up and marked
        self.assertIn(compare.PATH + "<", pages.sitemap(cfg)); self.assertIn(compare.PATH, info.machines(cfg))
        for there in re.findall('href="/#([a-z]+)"', body):
            self.assertIn(f'id="{there}"', pages.home(cfg))

    def test_every_subject_page_lists_its_open_letters(self):
        cfg = config.Config(LIVE)
        self.assertEqual(pages.subjects(cfg), list(guides.SUBJECTS))
        for path, (_, title, about, _, group, asked) in guides.SUBJECTS.items():
            body = pages.subject(cfg, path)
            self.assertLessEqual(len(title), 60); self.assertLessEqual(len(about), 160); self.assertGreaterEqual(len(asked), 3)
            self.assertIn(path + "<", pages.sitemap(cfg))
            for k in letter.open_kinds(cfg).values():
                self.assertEqual(f'class="tile" href="{k["path"]}"' in body, k.get("group") == group, k["path"])
        self.assertEqual(pages.subjects(config.Config({**LIVE, "LETTERS_OFFER": "own"})), [])

    def test_an_opening_with_only_the_customers_own_file_and_words(self):
        cfg = config.Config({**LIVE, "LETTERS_OFFER": "own"})
        self.assertEqual(set(letter.open_kinds(cfg)), {"upload", "any"})
        home = pages.home(cfg)
        self.assertNotIn("ready letter", home)
        self.assertNotIn("noindex", home)
        self.assertIn("help@x.example", home)
        self.assertEqual(pages.sitemap(cfg).count("<loc>"), 8 + len(articles.ARTICLES))
        self.assertNotIn("ready letter", info.prices(cfg))
        for text_ in (info.terms(cfg), info.privacy(cfg)):
            self.assertNotIn("Draft", text_)
        self.assertIn("Draft", info.terms(config.Config({})))
        self.assertIn("Disallow: /\n", pages.robots(config.Config({})))
        self.assertIn("Disallow: /order/", pages.robots(cfg))

    def test_requests_the_leaders_do_not_cover(self):
        values, errors = letter.clean("hoa", {**GOOD, "note": "the last two budgets"})
        t = text(letter.FPDFLetter("hoa", values, app_day()).bytes)
        self.assertEqual(errors, {})
        self.assertIn("inspect and copy the association's official records", t)
        self.assertIn("The records I ask for: the last two budgets", t)
        self.assertNotIn("cancel", t)
        missing = letter.clean("mortgage", GOOD)[1]
        self.assertEqual(missing, {"note": "The error, in a few lines is missing."})
        values, errors = letter.clean("mortgage", {**GOOD, "note": "A late fee of $35 on a payment made on time."})
        t = text(letter.FPDFLetter("mortgage", values, app_day()).bytes)
        self.assertIn("notice of error", t)
        self.assertIn("Loan number: A-1001", t)
        self.assertIn("A late fee of $35", t)


def app_day():
    import datetime
    return datetime.datetime(2027, 1, 4, tzinfo=datetime.timezone.utc)


class Flow(unittest.TestCase):
    def test_paid_letter_is_posted_once(self):
        printer = Printer()
        s = service(printer=printer)
        o = order(s)
        self.assertTrue(s.pay(o()).startswith("https://www.paypal.com"))
        stale = o()
        s.paid(stale); s.paid(stale); s.paid(o()); s.tick()
        self.assertEqual((o()["status"], o()["result"]["tracking"], len(printer.posted)), ("mailed", "9407", 1))

    def test_nothing_is_posted_without_the_money(self):
        for answer in (False, vendors.Unclear("timeout"), vendors.Refused("no")):
            with self.subTest(answer):
                printer = Printer()
                s = service(Pay(answer), printer)
                o = order(s)
                s.paid(o())                     # the return address opened by hand, before paying
                self.assertEqual(o()["status"], "draft")
                s.pay(o()); s.paid(o())
                self.assertEqual((o()["status"], printer.posted), ("paying", []))

    def test_the_review_page_shows_the_date_and_the_money_back_promise(self):
        o = {**order(service())(), "created": 1798700000}             # the day printed on the letter, whenever the page is opened
        shown = pages.order(service().cfg, o)
        self.assertIn("<p>December 30, 2026</p>", shown)
        self.assertIn("Not mailed? You get all your money back.", shown)

    def test_the_seller_s_name_and_address_are_shown_only_to_a_sender_in_california(self):
        env = {**LIVE, "LETTERS_SELLER_NAME": "Test <Seller>", "LETTERS_SELLER_ADDRESS": "1 Example Street, Exampletown"}
        cfg, o = config.Config(env), order(service())()
        def shown(state, status="draft", cfg=cfg):
            return pages.order(cfg, {**o, "status": status, "values": {**o["values"], "from_state": state}})
        for status in ("draft", "paying"):
            html = shown("CA", status)
            self.assertIn("Test &lt;Seller&gt;", html)
            self.assertLess(html.index("1 Example Street"), html.index('/pay"'))
            self.assertNotIn("Exampletown", shown("TX", status))
        self.assertNotIn("Exampletown", shown("CA", "mailed"))
        self.assertNotIn("customers in California", shown("CA", cfg=config.Config(LIVE)))
        for page in (pages.home, info.contact_page, info.terms, info.machines):
            self.assertNotIn("Exampletown", page(cfg))
        with self.assertRaises(config.ConfigError):
            config.Config({**LIVE, "LETTERS_SELLER_NAME": "Test"})

    def test_a_declined_card_is_said_and_can_be_paid_again(self):
        printer, pay = Printer(), Pay(vendors.Declined("card declined"), False)
        s = service(pay, printer)
        o = order(s)
        s.pay(o()); s.paid(o())
        shown = pages.order(s.cfg, o())
        self.assertIn("Your card was declined", shown)
        self.assertIn("/pay", shown)
        self.assertEqual((o()["status"], printer.posted), ("paying", []))
        s.pay(o())                              # the next try starts clean
        self.assertNotIn("Your card was declined", pages.order(s.cfg, o()))

    def test_a_held_payment_is_never_asked_for_twice(self):
        held = vendors.Held("RECEIVING_PREFERENCE_MANDATES_MANUAL_ACTION")
        for end, status in ((True, "mailed"), (False, "paying")):
            with self.subTest(end):
                printer, pay = Printer(), Pay(held, held, held, end, end)
                s = service(pay, printer)
                o = order(s); s.pay(o()); s.paid(o())
                shown = pages.order(s.cfg, o())
                self.assertIn("do not pay again", shown)
                self.assertNotIn("/pay\"", shown)
                self.assertEqual((s.pay(o()), pay.created, printer.posted), ("", 1, []))
                self.assertIn("payment_is_held", s.attention())
                s.clock.t += 700; s.tick(); s.tick()
                self.assertEqual((o()["status"], bool(o()["result"].get("held"))), (status, False))
                self.assertNotIn("payment_is_held", s.attention())

    def test_a_payment_that_is_held_only_later_is_not_asked_for_twice(self):
        pay = Pay(vendors.Unclear("timeout"), vendors.Held("PENDING_REVIEW"))
        s = service(pay)
        o = order(s); s.pay(o()); s.paid(o())
        s.clock.t += 700; s.tick()
        self.assertIn("payment_is_held", s.attention())
        self.assertEqual((s.pay(o()), pay.created), ("", 1))

    def test_a_disk_that_fills_up_calls_a_person(self):
        s = service()
        for db, free, called in (("/tmp/x.sqlite3", 1, True), ("/tmp/x.sqlite3", 10 ** 12, False), (":memory:", 1, False)):
            s.cfg.db = db
            with mock.patch("service.shutil.disk_usage", return_value=mock.Mock(free=free)):
                self.assertEqual("disk_almost_full" in s.attention(), called)

    def test_a_full_day_calls_a_person(self):
        s = service()
        o = order(s)
        s.cfg.daily_letters = 0
        with self.assertRaises(Busy):
            s.pay(o())
        self.assertIn("customers_turned_away", s.attention())

    def test_unclear_capture_is_finished_by_the_tick(self):
        printer = Printer()
        s = service(Pay(vendors.Unclear("timeout"), True), printer)
        o = order(s); s.pay(o()); s.paid(o())
        self.assertEqual(o()["status"], "paying")
        s.clock.t += 700
        s.tick()
        self.assertEqual((o()["status"], len(printer.posted)), ("mailed", 1))

    def test_paying_again_never_takes_a_second_payment(self):
        pay = Pay(True)
        s = service(pay)
        o = order(s); s.pay(o())
        self.assertEqual((s.pay(o()), pay.created), ("", 1))
        self.assertEqual(o()["status"], "paid")

    def test_unclear_printer_is_asked_again_with_the_same_letter(self):
        printer = Printer(vendors.Unclear("timeout"))
        s = service(printer=printer)
        o = order(s); s.pay(o()); s.paid(o())
        self.assertEqual(o()["status"], "sending")
        s.tick()
        self.assertEqual(len(printer.posted), 1)        # too early
        s.clock.t += 700
        s.tick()
        self.assertEqual(o()["status"], "mailed")
        self.assertEqual(printer.posted[0], printer.posted[1])

    def test_a_clear_no_from_the_printer_returns_the_money(self):
        s = service(printer=Printer(vendors.Refused("printer HTTP 422")))
        o = order(s); s.pay(o()); s.paid(o())
        self.assertEqual((o()["status"], s.payments.refunded), ("refunded", [o()["id"]]))
        self.assertIn("returned the whole payment", pages.order(s.cfg, o()))
        s.tick()
        self.assertEqual((len(s.printer.posted), len(s.payments.refunded)), (1, 1))
        # An unclear refund is asked again; a refused one needs a person.
        for second, end in ((True, "refunded"), (vendors.Refused("refund HTTP 422"), "review")):
            s = service(printer=Printer(vendors.Refused("printer HTTP 422")))
            s.payments.refunds = [vendors.Unclear("x"), second]
            o = order(s); s.pay(o()); s.paid(o())
            self.assertEqual(o()["status"], "refunding")
            s.clock.t += 700
            s.tick()
            self.assertEqual(o()["status"], end)

    def test_a_no_after_an_unclear_try_is_never_refunded_by_the_machine(self):
        s = service(printer=Printer(vendors.Unclear("timeout"), vendors.Refused("printer HTTP 409")))     # the first try may have posted it
        o = order(s); s.pay(o()); s.paid(o())
        s.clock.t += 700
        s.tick()
        self.assertEqual((o()["status"], s.payments.refunded), ("review", []))

    def test_attention_names_what_a_person_should_look_at(self):
        s = service(printer=Printer(vendors.Refused("printer HTTP 422")))
        self.assertEqual(s.attention(), {})
        o = order(s); s.pay(o()); s.paid(o())
        self.assertEqual(s.attention(), {"letter_was_refunded": s.clock.t})
        s.clock.t += 4 * 86400
        self.assertEqual(list(s.attention()), ["background_work_stopped"])
        s.tick()
        self.assertEqual(s.attention(), {})
        s = service(printer=Printer(vendors.Unclear("x"), vendors.Unclear("x"), vendors.Refused("no")))
        o = order(s); s.pay(o()); s.paid(o())
        s.clock.t += 3700; s.ticked = s.clock.t
        self.assertEqual(list(s.attention()), ["order_is_stuck"])
        s.tick(); s.clock.t += 700; s.tick()
        self.assertEqual((o()["status"], list(s.attention())), ("review", ["order_needs_a_person"]))
        s = service(LETTERS_DAILY_CAP="1")
        a, b = order(s), order(s)
        for o in (a, b):
            s.pay(o()); s.paid(o())
        self.assertEqual(s.attention(), {})                     # waiting for tomorrow is normal
        s.clock.t += 27 * 3600; s.ticked = s.clock.t
        self.assertEqual(list(s.attention()), ["paid_letter_waits_too_long"])

    def test_somebody_is_told_each_time_money_or_a_letter_needs_a_look(self):
        """Broken on purpose, 1 Jan 2027: no test noticed when one of these messages was taken out."""
        def told(pay=None, printer=None, later=0):
            s = service(pay or Pay(), printer or Printer())
            o = order(s)
            with mock.patch("opslog.alert") as alert:
                s.pay(o()); s.paid(o())
                if later:
                    s.clock.t += later; s.tick()
            return [c.args[0] for c in alert.call_args_list], s
        self.assertEqual(told()[0], [])
        self.assertEqual(told(printer=Printer(vendors.Refused("no")))[0], ["letter_refund_started"])
        self.assertEqual(told(printer=Printer(vendors.Unclear("x")), later=21 * 3600)[0], ["letter_needs_a_person"])
        held = vendors.Held("wait")
        self.assertEqual(told(pay=Pay(held, held), later=700)[0], ["payment_is_held"])        # once, not on every look
        codes, s = told(printer=Printer(vendors.Unclear("x"), ValueError("a fault of our own")), later=700)
        self.assertEqual(codes, ["order_work_failed"])
        self.assertIn("order_work_failed", s.attention())
        s.clock.t += 86400
        self.assertNotIn("order_work_failed", s.attention())

    def test_opening_the_return_address_again_asks_paypal_nothing(self):
        s = service()
        o = order(s); s.pay(o()); s.paid(o())
        with mock.patch.object(s.payments, "capture") as capture:
            s.paid(o())
        capture.assert_not_called()

    def test_a_full_day_is_news_for_one_day(self):
        s = service()
        s.cfg.daily_letters = 0
        with self.assertRaises(Busy):
            s.pay(order(s)())
        s.clock.t += 86400
        self.assertNotIn("customers_turned_away", s.attention())

    def test_a_second_letter_is_told_too(self):
        for answer, code in ((None, "second_letter_mailed"), (vendors.Refused("no"), "second_letter_needs_a_person")):
            with self.subTest(code):
                s, o = self.mailed(Printer(None, answer))
                with mock.patch("opslog.alert") as alert:
                    s.again(o())
                self.assertEqual([c.args[0] for c in alert.call_args_list], [code])
                self.assertEqual("second_letter_needs_a_person" in s.attention(), bool(answer))

    def test_no_new_money_while_paid_letters_wait_for_tomorrow(self):
        s = service(LETTERS_DAILY_CAP="1")
        a, b, c = order(s), order(s), order(s)
        for o in (a, b):
            s.pay(o()); s.paid(o())
        self.assertEqual((a()["status"], b()["status"]), ("mailed", "paid"))
        with self.assertRaises(Busy):
            s.pay(c())
        self.assertEqual(c()["status"], "draft")

    def test_a_day_without_an_answer_goes_to_a_person(self):
        printer = Printer(vendors.Unclear("x"))
        s = service(printer=printer)
        o = order(s); s.pay(o()); s.paid(o())
        s.clock.t += 21 * 3600
        s.tick()
        self.assertEqual((o()["status"], len(printer.posted)), ("review", 1))

    def test_daily_cap_holds_letters_until_there_is_room(self):
        printer = Printer()
        s = service(printer=printer, LETTERS_DAILY_CAP="1")
        a, b = order(s), order(s)
        for o in (a, b):
            s.pay(o()); s.paid(o())
        self.assertEqual((a()["status"], b()["status"]), ("mailed", "paid"))
        s.clock.t += 86401
        s.tick()
        self.assertEqual(b()["status"], "mailed")

    def test_late_tracking_number_is_fetched_for_four_days(self):
        printer = Printer(number="", later=[vendors.Unclear("timeout"), "", "9400111"])
        s = service(printer=printer)
        o = order(s); s.pay(o()); s.paid(o())
        changed = o()["changed"]
        for _ in range(3):
            s.clock.t += 600
            s.tick()
        self.assertEqual((o()["result"]["tracking"], o()["changed"]), ("9400111", changed))
        s.tick()
        self.assertEqual(printer.asked, 3)          # found: not asked again
        late = Printer(number="")
        s = service(printer=late)
        o = order(s); s.pay(o()); s.paid(o())
        s.clock.t += 4 * 86400 + 1
        s.tick()
        self.assertEqual(late.asked, 0)

    def test_a_letter_that_could_miss_the_last_day_is_never_sold(self):
        clock = Clock()                                     # Friday 15 January 2027
        signed = lambda d: {**SHARE, "signed": f"2027-01-{d:02d}"}
        for day, sold in ((15, True), (10, True), (9, False), (16, False)):     # 3 workdays from Friday end on Wednesday the 20th
            self.assertEqual("signed" not in letter.clean("timeshare-fl", signed(day), clock.t)[1], sold, day)
        self.assertIn("signed", letter.clean("timeshare-fl", {**SHARE, "signed": "soon"}, clock.t)[1])
        s = service()
        o = s.store.by_link(s.draft("timeshare-fl", signed(10))[0])
        s.store.now = lambda: clock.t + 3 * 86400           # three days later the same draft is too late
        self.assertTrue(s.late(o))
        self.assertEqual(s.pay(o), "")
        self.assertEqual(s.store.by_link(o["link"])["status"], "draft")
        self.assertNotIn("/pay", pages.order(s.cfg, o, True))

    def test_a_dated_letter_that_waited_too_long_is_refunded_not_mailed(self):
        s = service()
        o = s.store.by_link(s.draft("timeshare-fl", {**SHARE, "signed": "2027-01-10"})[0])
        s.pay(o)
        s.store.move(o["id"], "paying", "paid")
        s.store.now = lambda: Clock.t + 3 * 86400
        s.tick()
        self.assertEqual((s.store.by_link(o["link"])["status"], s.payments.refunded), ("refunded", [o["id"]]))
        self.assertEqual(s.printer.posted, [])

    def test_details_are_erased(self):
        s = service()
        done, never = order(s), order(s)
        s.pay(done()); s.paid(done())
        s.clock.t += 86401
        s.tick()
        self.assertIsNone(never())
        s.clock.t += 60 * 86400
        s.tick()
        self.assertEqual(done()["values"]["to_name"], "Example Gym")          # certified: we may have to mail it again
        s.clock.t += 5 * 86400
        s.tick()
        self.assertEqual((done()["values"], done()["cents"], done()["payment_id"]), ({}, 1195, "P1"))

    def mailed(self, printer, days=31, **changes):
        s = service(printer=printer)
        o = order(s, **changes)
        s.pay(o()); s.paid(o())
        s.clock.t += days * 86400
        s.tick()
        return s, o

    def test_a_certified_letter_that_never_arrived_is_mailed_again_once(self):
        printer = Printer()
        s, o = self.mailed(printer, 29)
        self.assertEqual((s.second(o()), s.again(o())), ("wait", ""))
        self.assertIn("30 days after mailing", pages.order(s.cfg, o(), second="wait"))
        s.clock.t += 2 * 86400
        self.assertIn("Mail it again", pages.order(s.cfg, o(), second=s.second(o())))
        printer.number = "9408"
        s.again(o()); s.again(o())
        self.assertEqual([p[0] for p in printer.posted], [o()["id"], o()["id"] + "-2"])
        self.assertEqual(printer.posted[0][1], printer.posted[1][1])            # the very same letter
        self.assertEqual((s.second(o()), o()["result"]["tracking"], o()["result"]["first"]["tracking"]), ("mailed", "9408", "9407"))
        first = " ".join(PdfReader(io.BytesIO(s.record(o()))).pages[0].extract_text().split())
        self.assertIn("9407", first); self.assertIn("9408", first)

    def test_no_second_letter_when_it_arrived_or_was_regular_or_too_late(self):
        for steps, state in (({"in_transit", "delivered"}, "reached"), ({"pickup_available"}, "reached"), ({"in_transit", "returned_to_sender"}, "reached"),
                             (set(), "person"), ({"issue"}, "person")):
            printer = Printer()
            printer.steps = steps
            s, o = self.mailed(printer)
            s.again(o())
            self.assertEqual((s.second(o()), len(printer.posted)), (state, 1), steps)
            self.assertIn("A second letter", pages.order(s.cfg, o(), second=state))
        for days, changes in ((31, {"service": "first_class"}), (61, {})):
            printer = Printer()
            s, o = self.mailed(printer, days, **changes)
            s.again(o())
            self.assertEqual((s.second(o()), len(printer.posted)), ("", 1))

    def test_second_letter_without_a_clear_answer_is_asked_again_with_the_same_id(self):
        printer = Printer(None, vendors.Unclear("timeout"))
        s, o = self.mailed(printer)
        s.again(o())
        self.assertEqual(s.second(o()), "asked")
        s.clock.t += 60
        s.tick()
        self.assertEqual(len(printer.posted), 2)          # the printer gets ten minutes before we ask again
        s.clock.t += 541
        s.tick()
        self.assertEqual((s.second(o()), printer.posted[1][0]), ("mailed", printer.posted[2][0]))
        printer = Printer(None, vendors.Refused("bad address"))
        s, o = self.mailed(printer)
        s.again(o())
        self.assertEqual((s.second(o()), o()["status"]), ("person", "mailed"))

    def test_every_kind_has_a_price_for_every_service(self):
        for kind in letter.KINDS:
            law = timeshare.LAWS.get(letter.KINDS[kind].get("law"), {})
            dated = {"first_class"} if law else set()      # no regular mail where the day of mailing must be proven
            dated |= {"certified"} if law.get("receipt") else set()      # the law names certified mail with return receipt
            proof = companies.COMPANIES.get(letter.KINDS[kind].get("slug"), {}).get("proof")
            if proof:
                dated = {"first_class"} | ({"certified"} if proof == "certified_receipt" else set())
            self.assertEqual(set(config.prices(kind)), set(config.SERVICES) - dated, kind)

    def test_a_company_that_takes_regular_mail_starts_on_it_and_the_page_says_why(self):
        cfg, said = config.Config({"LETTERS_OFFER": "plain"}), {"aarp", "eos-fitness", "simplisafe", "workout-world"}
        self.assertEqual({s for s, c in companies.COMPANIES.items() if c.get("regular")}, said)          # a new one only after we read it on the company's own page
        for kind, k in letter.KINDS.items():
            if "slug" in k:
                page, regular = pages.form(cfg, kind, {}, {}), k["slug"] in said
                self.assertEqual('value="first_class" checked' in page, regular, kind)
                self.assertEqual("accepts regular mail. Certified Mail is for your own proof." in page, regular, kind)
                self.assertEqual(config.prices(kind).get("certified_receipt"), config.PRICES["certified_receipt"])

    def test_emails_say_what_happened_once_and_only_when_asked(self):
        class Mail:
            def __init__(self, *answers):
                self.answers, self.sent = list(answers), []

            def send(self, to, subject, text, key):
                self.sent.append((to, subject, text, key))
                if self.answers and (a := self.answers.pop(0)):
                    raise a

        def run(mail, printer=None, **changes):
            s = service(printer=printer)
            s.mail = mail
            get = order(s, **changes)
            s.pay(get()); s.paid(get()); s.tick(); s.tick()
            return s, get
        mail = Mail(vendors.Unclear("x"))
        s, get = run(mail, email="dana@example.com")
        self.assertEqual([m[3] for m in mail.sent], [get()["id"] + "-tracking"] * 2)       # no clear answer: asked again with the same key
        to, subject, body, _ = mail.sent[-1]
        self.assertEqual(to, "dana@example.com")
        self.assertIn("9407", body); self.assertIn(get()["link"], body)
        for private in ("Dana", "Example Gym", "Main St", "A-1001"):
            self.assertNotIn(private, subject + body)
        self.assertNotIn("dana@example.com", text(s.pdf(get(), preview=True)))
        mail = Mail()
        run(mail, Printer(number="", later=["", "9408"]), email="dana@example.com")
        self.assertEqual([m[3].split("-")[1] for m in mail.sent], ["mailed", "tracking"])
        mail = Mail(vendors.Refused("x"))
        run(mail, Printer(vendors.Refused("no")), email="dana@example.com")
        self.assertEqual([m[3].split("-")[1] for m in mail.sent], ["refunded"])
        mail = Mail()
        run(mail)
        self.assertEqual(mail.sent, [])
        self.assertIn("email", letter.clean("gym", {**GOOD, "email": "dana at example"})[1])
        live = Service(config.Config(LIVE), Store(":memory:"), Pay(), Printer())           # live without a mail key: the email is not kept
        self.assertEqual(live.store.by_link(live.draft("gym", {**GOOD, "email": "dana@example.com"})[0])["values"]["email"], "")
        self.assertNotIn('name="email"', pages.form(config.Config(LIVE), "gym", {}, {}))
        self.assertIn('name="email"', pages.form(config.Config({**LIVE, "RESEND_API_KEY": "k"}), "gym", {}, {}))

    def test_the_address_is_questioned_never_refused(self):
        good = letter.clean("gym", GOOD)[0]
        listed = "500 MAIN ST, DALLAS, TX, 75201"

        def ask(answer=None, **changes):
            seen = []
            return addresses.doubts({**good, **changes}, lambda *a: seen.append(a) or answer), seen
        self.assertEqual(ask(listed), ([], [("500 Main St", "Dallas", "TX", "75201")]))
        self.assertEqual(ask(listed, to_city="Big D")[0], [])                               # the street is right: a city can have several names
        self.assertEqual(ask(None)[0], [])                                                  # no answer: nothing to say
        self.assertIn("did not find this street", ask("")[0][0])
        self.assertIn("500 Main St, Dallas, TX 75202", ask("500 MAIN ST, DALLAS, TX, 75202")[0][0])
        self.assertIn("is in Dallas, TX, not in CA", ask("", to_state="CA")[0][0])
        self.assertIn("usually Dallas, TX", ask(None, to_city="Houston")[0][0])
        self.assertIn("Your own address: we do not know", ask(listed, from_zip="00000")[0][0])
        self.assertEqual(ask("", to_line1="P.O. Box 54170"), ([], []))                      # the list has no PO boxes
        self.assertEqual(addresses.doubts({**good, "to_city": "St Louis", "to_state": "MO", "to_zip": "63101"}), [])
        s = service()
        get = order(s, to_state="CA")
        shown = pages.order(s.cfg, get())
        self.assertIn("Please look at the address again", shown)
        self.assertIn("Pay $", shown)

    def test_draft_limit(self):
        s = service(LETTERS_HOURLY_DRAFTS="1")
        order(s)
        with self.assertRaises(Busy):
            order(s)


TWO = {"to_name": "North Management", "to_line1": "12 Elm St", "to_city": "Austin", "to_state": "TX", "to_zip": "78701"}


class SeveralAddresses(unittest.TestCase):
    """The same letter to up to five addresses in one payment (Dvir, 1 Jan 2027)."""
    def start(self, s, n=1, kind="any", **more):
        link, _, errors = s.draft(kind, {**GOOD, "body": "Hello", "service": "certified", **more})
        self.assertFalse(errors)
        for i in range(n):
            self.assertEqual(s.also(s.store.by_link(link), {**TWO, "to_line1": f"{i + 12} Elm St"}), ({}, {}))
        return lambda: s.store.together(s.store.by_link(link))

    def test_one_payment_for_all_and_each_letter_on_its_own(self):
        pay, printer = Pay(), Printer()
        s = service(pay, printer)
        bills = []
        create, capture = pay.create, pay.capture
        pay.create = lambda order, *a: bills.append((order["cents"], order["letters"])) or create(order, *a)
        pay.capture = lambda order: bills.append((order["cents"], order["letters"])) or capture(order)
        there = self.start(s, 2)
        s.pay(there()[0]); s.paid(there()[0])
        self.assertEqual(bills, [(3 * 1195, 3)] * 2)
        self.assertEqual([x["status"] for x in there()], ["mailed"] * 3)
        self.assertEqual({x["payment_id"] for x in there()}, {"P1"})
        self.assertEqual(len({x["created"] for x in there()}), 1)
        self.assertEqual(len(s.store.sold(0)), 3)

    def test_one_address_refused_by_the_printer_gets_only_its_own_price_back(self):
        pay, printer = Pay(), Printer()
        s = service(pay, printer)
        there, asked = self.start(s, 2), []
        post = printer.post
        bad = there()[1]["id"]

        def choosy(order, pdf):
            if order["id"] == bad:
                raise vendors.Refused("bad address")
            return post(order, pdf)
        printer.post = choosy
        pay.refund = lambda order: asked.append((order["id"], order["cents"], order["share"])) or True
        s.pay(there()[0]); s.paid(there()[0])
        self.assertEqual([x["status"] for x in there()], ["mailed", "refunded", "mailed"])
        self.assertEqual(asked, [(bad, 1195, True)])

    def test_five_at_most_no_address_twice_and_only_own_words_and_files(self):
        s = service()
        there = self.start(s, 4)
        self.assertEqual(s.also(there()[0], {**TWO, "to_line1": "99 Elm St"}), ({}, {}))
        self.assertEqual(len(there()), 5)
        there = self.start(s, 1)
        self.assertIn("to_line1", s.also(there()[0], {**TWO, "to_line1": "12 Elm St"})[1])
        self.assertIn("to_zip", s.also(there()[0], {**TWO, "to_zip": "1"})[1])
        self.assertEqual(len(there()), 2)
        gym = order(s)
        s.also(gym(), TWO)
        self.assertEqual(len(s.store.together(gym())), 1)

    def test_nothing_is_added_or_taken_out_once_the_payment_page_was_opened(self):
        s = service()
        there = self.start(s, 1)
        s.pay(there()[0])
        s.also(there()[0], {**TWO, "to_line1": "99 Elm St"}); s.without(there()[0], there()[1]["link"])
        self.assertEqual([x["status"] for x in there()], ["paying", "waiting"])

    def test_a_changed_letter_keeps_its_other_addresses(self):
        s = service()
        there = self.start(s, 2)
        link = s.draft("any", {**GOOD, "body": "Better words", "service": "first_class", "with": there()[0]["link"]})[0]
        now = s.store.together(s.store.by_link(link))
        self.assertEqual([(x["values"]["body"], x["cents"]) for x in now], [("Better words", 395)] * 3)

    def test_more_letters_than_the_day_has_room_for_are_not_sold(self):
        s = service(LETTERS_DAILY_CAP="3")
        there = self.start(s, 3)
        with self.assertRaises(Busy):
            s.pay(there()[0])
        self.assertEqual([x["status"] for x in there()], ["draft", *["waiting"] * 3])
        s.without(there()[0], there()[3]["link"])
        s.pay(there()[0]); s.paid(there()[0])
        self.assertEqual([x["status"] for x in there()], ["mailed"] * 3)

    def test_each_address_keeps_its_own_file_and_unpaid_ones_are_erased_together(self):
        s = service()
        link, _, errors = s.draft("upload", {**GOOD, "service": "first_class"}, [own_pdf(2)])
        self.assertFalse(errors)
        s.also(s.store.by_link(link), TWO)
        one, two = s.store.together(s.store.by_link(link))
        self.assertEqual((s.store.file(one["id"]), two["cents"]), (s.store.file(two["id"]), 420))
        s.clock.t += 2 * 86400
        s.tick()
        self.assertEqual(s.store._run("SELECT (SELECT COUNT(*) FROM orders) + (SELECT COUNT(*) FROM files)")[0][0], 0)

    def test_an_old_database_learns_about_it(self):
        with tempfile.TemporaryDirectory() as d:
            old = sqlite3.connect(d + "/l.db")
            old.execute("CREATE TABLE orders (id TEXT PRIMARY KEY, link TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, service TEXT NOT NULL, cents INTEGER NOT NULL, details TEXT NOT NULL, status TEXT NOT NULL, "
                        "payment_id TEXT NOT NULL DEFAULT '', result TEXT NOT NULL DEFAULT '{}', created INTEGER NOT NULL, changed INTEGER NOT NULL, sent_at INTEGER NOT NULL DEFAULT 0)")
            old.execute("INSERT INTO orders (id, link, kind, service, cents, details, status, created, changed) VALUES ('a', 'b', 'any', 'certified', 1195, '{}', 'mailed', 1, 1)")
            old.commit(); old.close()
            for _ in range(2):
                self.assertEqual([x["lead"] for x in Store(d + "/l.db").together(Store(d + "/l.db").by_link("b"))], [""])

    def test_the_email_says_which_letter_it_is_about(self):
        subject, words = words_for("refunded", "X", "https://x.example/order/a", "", (2, 3))
        self.assertIn("(letter 2 of 3)", subject)
        self.assertIn("returned its price", words)
        self.assertIn("returned the whole payment", words_for("refunded", "X", "p", "")[1])


class WhileWriting(unittest.TestCase):
    def test_the_letter_on_the_screen_has_the_words_we_print(self):
        """`form.js` fills the spots; with every field filled, the page must say what `letter.paragraphs` prints, for every letter."""
        import re
        v = {n: f"<{n}>" for n in letter.FIELDS}
        for kind, k in letter.KINDS.items():
            live = pages._live(kind, k)
            if not live:
                continue
            with self.subTest(kind):
                filled = re.sub(r'<span data-f="(\w+)"[^>]*></span>', r"&lt;\1&gt;", live.partition("</address><p")[2])
                shown = [html.unescape(re.sub(r"<[^>]+>", "", p)) for p in re.findall(r"<p[^>]*>(.*?)</p>", "<p" + filled)]
                self.assertRegex(shown.pop(0), r"^[A-Z][a-z]+ \d+, 20\d\d$")
                self.assertEqual(shown, letter.paragraphs(kind, v))

    def test_who_runs_it_is_on_every_page_and_we_do_not_call_it_a_company(self):
        cfg = config.Config(LIVE)
        for shown in (pages.home(cfg), info.contact_page(cfg), info.terms(cfg)):
            self.assertIn("is a small independent service, run by its founder, Dvir.", shown)
        self.assertEqual(info.contact_page(cfg).count("run by its founder"), 2)

    def test_google_reads_our_name_on_the_home_page_and_every_letter_has_links_from_other_letters(self):
        cfg = config.Config({**LIVE, "LETTERS_BRAND": "Letter Heron", "LETTERS_BASE_URL": "https://letterheron.com"})
        facts = json.loads(re.search(r'ld\+json">(.*?)</script>', pages.home(cfg))[1])["@graph"][0]
        self.assertEqual((facts["@type"], facts["name"], facts["alternateName"]), ("WebSite", "Letter Heron", ["LetterHeron", "letterheron.com"]))
        shown = letter.open_kinds(cfg)
        near = "".join(pages._near(cfg, n) for n in shown)
        for name, k in shown.items():
            if "group" in k and "slug" not in k:
                self.assertGreaterEqual(near.count(f'href="{k["path"]}"'), 5, name)

    def test_an_assistant_reads_the_prices_on_sale_and_only_open_letters(self):
        cfg = config.Config(LIVE)
        text = info.machines(cfg)
        for kind in ("any", "resign"):
            for cents in config.prices(kind).values():
                self.assertIn(info.dollars(cents), text)
        for name, k in letter.KINDS.items():
            if "group" in k:
                self.assertEqual(f"]({cfg.base_url}{k['path']})" in text, name in letter.open_kinds(cfg), name)

    def test_a_sentence_that_ends_with_the_customers_words_has_one_full_stop(self):
        v = {"to_name": "X", "from_name": "Y", "account": "", "when": "May 1, 2027"}
        for note, line in (("$20 in June", "Charges after I canceled: $20 in June."), ("$20.", "Charges after I canceled: $20."), ("why?", "Charges after I canceled: why?")):
            self.assertIn(line, letter.paragraphs("charged", {**v, "note": note}))

    def test_every_open_letter_can_be_found_on_the_home_page(self):
        cfg = config.Config({"LETTERS_DB": ":memory:"})
        found = pages.home(cfg).partition('id="found"')[2].partition("</ul>")[0]
        for kind, k in letter.open_kinds(cfg).items():
            if kind != "upload":
                self.assertIn(f'href="{k["path"]}"', found)

    def test_a_file_comes_first_where_people_came_with_a_file(self):
        shown = pages.form(config.Config({"LETTERS_DB": ":memory:"}), "upload", {}, {})
        self.assertLess(shown.index('id="file"'), shown.index('id="to_name"'))


class Upload(unittest.TestCase):
    ADDRESSES = {k: v for k, v in GOOD.items() if k not in ("account", "note", "service")}

    def test_only_files_we_can_print(self):
        for pdf, count, word in ((own_pdf(3), 3, ""), (own_pdf(60), 60, ""), (own_pdf(turn=180), 1, ""), (own_pdf(61), 61, "up to 60"), (own_pdf(size="A4"), 1, "US Letter"),
                                 (own_pdf(turn=90), 1, "US Letter"), (own_pdf(password="x"), 0, "password"), (b"", 0, "choose"), (b"PK\x03\x04 word", 0, "cannot read"),
                                 (b"%PDF-1.7 broken", 0, "could not open"), (own_pdf()[:300], 0, "could not open"), (b"%PDF-" + b"x" * upload.MAX_FILE, 0, "5 MB")):
            got, problem = upload.check(pdf)
            self.assertEqual((got, bool(problem)), (count, bool(word)), problem)
            self.assertIn(word, problem)

    def test_more_than_six_sheets_go_flat(self):
        self.assertEqual([upload.flat(n, c) for n, c in ((4, True), (9, True), (10, True), (11, False), (12, False), (60, False))], [False, False, True, False, True, True])

    def test_thirty_photos_make_one_file_the_printer_takes(self):
        out = io.BytesIO()
        Image.effect_noise((1500, 2000), 40).save(out, "JPEG", quality=60)
        pdf, pages_, _, problem = upload.prepare([out.getvalue()] * 30)
        self.assertEqual((pages_, problem), (30, ""))
        self.assertLessEqual(len(pdf), upload.MAX_FILE)

    def test_form_parts_keep_every_byte(self):
        raw = b"%PDF-\r\n--x\r\n\x00\xff\r\n"
        body, kind = multipart({"to_name": "Zo\u00eb"}, raw)
        got = upload.parts(kind, body)
        self.assertEqual((got["file"], got["to_name"].decode()), ([raw], "Zo\u00eb"))
        self.assertEqual(upload.parts("multipart/form-data", body), {})

    def test_photos_become_letter_pages(self):
        def photo(kind="JPEG", mode="RGB", size=(900, 600), turn=1):
            im, out = Image.new(mode, size, "red" if mode == "RGB" else (0, 0, 0, 0)), io.BytesIO()
            exif = Image.Exif(); exif[274] = turn
            im.save(out, kind, exif=exif)
            return out.getvalue()
        pdf, pages_, made, problem = upload.prepare([photo(), photo(turn=6), photo("PNG", "RGBA")])
        self.assertEqual((pages_, made, problem), (3, "photos", ""))
        images = [p.images[0].image for p in PdfReader(io.BytesIO(pdf)).pages]
        self.assertEqual([im.size for im in images], [(1700, 2200)] * 3)
        self.assertEqual([im.convert("L").getpixel((850, 2050)) < 128 for im in images], [False, True, False])      # only the turned one is tall
        self.assertGreater(images[2].convert("L").getpixel((850, 300)), 250)                                        # see-through is white paper
        for files, word in (([photo()] * 31, "up to 30 photos"), ([photo(), own_pdf()], "one file"), ([photo()[:200]], "could not open a photo"),
                            ([b"\xff\xd8\xff" + b"0" * upload.MAX_PHOTO], "10 MB"), ([], "choose your file")):
            self.assertIn(word, upload.prepare(files)[3])

    def test_a_word_file_goes_to_the_helper_only(self):
        docx = b"PK\x03\x04 word/document.xml"
        self.assertIn("cannot read", upload.prepare([docx])[3])                    # no helper: not offered
        with mock.patch.object(upload, "_word", return_value=own_pdf(2)) as helper:
            self.assertEqual(upload.prepare([docx], "http://helper")[1:], (2, "Word file", ""))
            helper.assert_called_once_with(docx, "http://helper")
        self.assertIn("Save it as a PDF", upload.prepare([docx], "http://127.0.0.1:9")[3])
        self.assertIn(".docx", pages.form(config.Config({"LETTERS_CONVERT_URL": "http://helper"}), "upload", {}, {}))
        self.assertNotIn(".docx", pages.form(config.Config({}), "upload", {}, {}))

    def test_the_same_file_is_priced_posted_and_erased(self):
        printer, pdf = Printer(), own_pdf(5)
        s = service(printer=printer)
        link, _, errors = s.draft("upload", {**self.ADDRESSES, "service": "certified"}, [pdf])
        self.assertEqual(errors, {})
        o = s.store.by_link(link)
        self.assertEqual((o["cents"], o["values"]["pages"]), (1195 + 4 * config.EXTRA_PAGE, 5))
        s.pay(o); s.paid(s.store.by_link(link))
        self.assertEqual(printer.posted[0][1], pdf)
        s.store._clock = lambda: Clock.t + 66 * 86400
        s.tick()
        self.assertEqual((s.store.file(o["id"]), s.store.by_link(link)["values"]), (b"", {}))

    def test_second_letter_of_a_file_needs_the_file_again(self):
        printer, pdf = Printer(), own_pdf(2)
        s = service(printer=printer)
        link, _, _ = s.draft("upload", {**self.ADDRESSES, "service": "certified"}, [pdf])
        s.pay(s.store.by_link(link)); s.paid(s.store.by_link(link))
        s.store._clock = lambda: Clock.t + 31 * 86400
        s.tick()
        self.assertIn("page", s.again(s.store.by_link(link), [own_pdf(3)]))
        self.assertTrue(s.again(s.store.by_link(link), []))
        self.assertEqual((s.again(s.store.by_link(link), [pdf]), printer.posted[1][1]), ("", pdf))
        s.tick()
        self.assertEqual(s.store.file(s.store.by_link(link)["id"]), b"")

    def test_an_unpaid_file_is_erased_and_room_is_limited(self):
        s = service(LETTERS_FILES_MB="0")
        with self.assertRaises(Busy):
            s.draft("upload", {**self.ADDRESSES, "service": "first_class"}, [own_pdf()])
        s = service()
        o = s.store.by_link(s.draft("upload", {**self.ADDRESSES, "service": "first_class"}, [own_pdf()])[0])
        self.assertTrue(s.store.file(o["id"]))
        s.store._clock = lambda: Clock.t + 2 * 86400
        s.tick()
        self.assertEqual(s.store.file(o["id"]), b"")

    def test_an_official_form_goes_to_its_own_address_and_its_file_goes_soon(self):
        printer = Printer()
        s = service(printer=printer)
        mine = {k: v for k, v in self.ADDRESSES.items() if k.startswith("from_")}
        link, _, errors = s.draft("form-irs-ss-8", {**self.ADDRESSES, "to_name": "Someone Else", "service": "certified"}, [own_pdf(5)])
        self.assertEqual(errors, {})
        o = s.store.by_link(link)
        self.assertEqual(letter.address(o["values"], "to"), ["IRS Form SS-8 Determinations", "PO Box 630", "Stop 631", "Holtsville, NY 11742-0630"])
        self.assertEqual(o["cents"], 1195 + 4 * config.EXTRA_PAGE)
        self.assertIn("file", s.draft("form-irs-ss-8", {**mine, "service": "certified"}, [])[2])
        s.pay(o); s.paid(s.store.by_link(link))
        self.assertEqual(len(printer.posted), 1)
        s.store._clock = lambda: Clock.t + 2 * 86400
        s.tick()
        self.assertEqual(s.store.file(o["id"]), b"")
        self.assertTrue(s.store.by_link(link)["values"])        # the addresses stay for the order page, the file does not

    def test_official_forms_are_demo_only_and_need_no_check_or_original(self):
        self.assertTrue(all(k.startswith("form-") for k in letter.KINDS if letter.KINDS[k].get("group") == library.FORMS))
        self.assertEqual(len(forms.kinds()), len(forms.FORMS))
        self.assertNotIn("form-irs-ss-8", letter.open_kinds(config.Config(LIVE)))
        self.assertIn("form-irs-ss-8", letter.open_kinds(config.Config({})))
        for left_out in ("irs-4506", "irs-w-7", "va-20-10206", "irs-14039"):
            self.assertNotIn(left_out, forms.FORMS)
        self.assertIn(library.FORMS, pages.home(config.Config({})))
        self.assertNotIn(library.FORMS, pages.home(config.Config(LIVE)))

    def test_an_address_we_know_is_one_short_box_until_it_is_wrong_or_changed(self):
        """A person from a video sees first what only they can fill in. All the fields are still in the page, so the letter is the same."""
        cfg, kind = config.Config({"LETTERS_OFFER": "plain"}), letter.PATHS["/cancel/la-fitness"]
        start = letter.KINDS[kind]["start"]
        shut = pages.form(cfg, kind, {}, {})
        self.assertIn("<span>LA Fitness<br>PO Box 54170<br>Irvine, CA 92619</span><u>Change</u>", shut)
        self.assertIn('name="to_line1" required maxlength="64" value="PO Box 54170"', shut)
        self.assertIn('class="known"', pages.form(cfg, kind, {**start, "from_name": "Dana"}, {"from_zip": "Please write it"}))
        for values, errors in (({**start, "to_line1": "1 Other St"}, {}), ({**start}, {"to_zip": "Please write it"})):
            self.assertNotIn('class="known"', pages.form(cfg, kind, values, errors))
        self.assertNotIn('class="known"', pages.form(cfg, letter.PATHS["/cancel/planet-fitness"], {}, {}))       # every club has its own address

    def test_company_pages(self):
        cfg = config.Config(LIVE)
        for slug, c in companies.COMPANIES.items():
            kind = f"company-{slug}"
            self.assertIn(kind, letter.open_kinds(cfg))
            self.assertTrue(c["source"].startswith("https://") and datetime.date.fromisoformat(c["read"]))
            html = pages.form(cfg, kind, {}, {})
            for text in (html_text(c["source"]), html_text(c["short"]), html_text(f"We are not connected to {c['name']}"), f"/cancel/{slug}"):
                self.assertIn(text, html)
            start = letter.KINDS[kind]["start"]
            values, errors = letter.clean(kind, {**GOOD, **start})
            self.assertEqual(errors, {})
            self.assertEqual(addresses.place(values["to_zip"])[1], values["to_state"])
            self.assertIn(f"/cancel/{slug}", pages.sitemap(cfg))
            self.assertIn(f"/cancel/{slug}", pages.cancel(cfg))
        self.assertIn('value="PO Box 54170"', pages.form(cfg, "company-la-fitness", {}, {}))
        mine = letter.clean("company-la-fitness", {**GOOD, "to_line1": "9 Contract Rd"})[0]
        self.assertEqual(mine["to_line1"], "9 Contract Rd")                   # the customer's own contract wins
        self.assertNotIn("first_class", config.prices("company-vasa-fitness"))        # VASA asks for certified mail
        self.assertIn("first_class", config.prices("company-la-fitness"))
        self.assertEqual(list(config.prices("company-club-fitness")), ["certified_receipt"])   # Club Fitness asks for a return receipt
        self.assertIn('value="Box 1210"', pages.form(cfg, "company-club-fitness", {}, {}))

    def test_the_address_list_has_every_source_and_sells_nothing_to_companies_that_name_no_letter(self):
        cfg = config.Config(LIVE)
        html = pages.cancel(cfg)
        for c in companies.COMPANIES.values():
            self.assertIn(html_text(c["source"]), html)
            if "office" in c:
                self.assertIn(html_text(c["office"][1]), html)
        for name, how, source, read, _ in companies.NO_LETTER:
            self.assertIn(source, html)
            self.assertNotIn(name, [c["name"] for c in companies.COMPANIES.values()])
            self.assertNotIn("letter", how)

    def test_companies_table_says_free_ways_and_which_day_counts(self):
        html = pages.cancel(config.Config(LIVE))
        self.assertIn(f"What {len(companies.COMPANIES)} companies ask for", html)
        for c in companies.COMPANIES.values():
            self.assertIn(c["counts"], pages.COUNTS)
            self.assertIn(html_text(c["name"]), html)
            said = (c["short"] + " ".join(text for _, text in c["facts"])).lower()
            for way in c["ways"]:                       # the table never says more than the page itself
                self.assertTrue(way in said or way == "online" and "support." in said, (c["name"], way))
            if c["counts"]:
                self.assertTrue(("postmark" if c["counts"] == "postmark" else "receive") in said, c["name"])

    def test_record_of_a_mailed_letter(self):
        s = service(**LIVE)
        o = order(s)
        s.pay(o())
        self.assertIn("record", pages.order(s.cfg, {**o(), "status": "mailed"}))
        s.paid(o())
        self.assertEqual(o()["status"], "mailed")
        first, second = (" ".join(p.extract_text().split()) for p in PdfReader(io.BytesIO(s.record(o()))).pages)
        for text in ("X: record of a mailed letter", "Dana Miller, 12 Oak St", "Example Gym, 500 Main St", "9407", "USPS Certified Mail"):
            self.assertIn(text, first)
        self.assertNotIn("Demo", first)
        self.assertIn("A-1001", second)
        self.assertIn("tLabels=9407", pages.order(s.cfg, o()))

    def test_search_and_share_facts(self):
        cfg = config.Config(LIVE)
        html = pages.form(cfg, "company-viasat", {}, {})
        self.assertIn('property="og:image" content="https://x.example/card.png"', html)
        data = json.loads(re.search(r'ld\+json">(.*?)</script>', html)[1])
        self.assertEqual([i["name"] for i in data["itemListElement"]], ["Home", "Cancel by mail", "Cancel Viasat by mail"])
        self.assertEqual(json.loads(re.search(r'ld\+json">(.*?)</script>', pages.home(cfg))[1])["@graph"][1]["name"], "X")

    def test_printer_gets_an_address_page_and_the_right_sides(self):
        seen = {}

        def send(method, url, headers, body=None):
            seen["body"] = body
            return 200, {"id": "ltr_1"}
        for count, both in ((4, b"false"), (5, b"true")):
            vendors.Lob("live_x", send).post({"id": "o1", "kind": "upload", "service": "first_class", "values": {**self.ADDRESSES, "pages": count}}, b"%PDF")
            self.assertIn(b'name="address_placement"\r\n\r\ninsert_blank_page', seen["body"])
            self.assertIn(b'name="double_sided"\r\n\r\n' + both, seen["body"])


class Vendors(unittest.TestCase):
    O = {"kind": "gym", "id": "o1", "cents": 1995, "payment_id": "PP1", "service": "certified", "values": letter.clean("gym", GOOD)[0]}

    def paypal(self, *answers):
        calls, left = [], list(answers)

        def send(method, url, headers, body=None):
            if url.endswith("/oauth2/token"):
                return 200, {"access_token": "t"}
            calls.append((method, url, headers, body))
            return left.pop(0)
        return vendors.PayPal("id", "secret", "Brand", send), calls

    def test_does_the_account_hold_us_dollars(self):
        for answer, said in (((200, {"balances": [{"currency": "ILS"}, {"currency": "USD"}]}), "yes"), ((200, {"balances": [{"currency": "ILS"}]}), "no"),
                             ((403, {"name": "NOT_AUTHORIZED"}), "unknown: HTTP 403")):
            pay = vendors.PayPal("id", "secret", "Brand", lambda m, url, h, b=None, answer=answer: (200, {"access_token": "t"}) if "oauth2" in url else answer)
            self.assertEqual(pay.dollars(), said)

    @staticmethod
    def captured(value="19.95", currency="USD", custom="o1", status="COMPLETED"):
        return {"purchase_units": [{"payments": {"captures": [{"status": status, "custom_id": custom, "amount": {"currency_code": currency, "value": value}}]}}]}

    def test_capture_checks_amount_currency_order_and_status(self):
        self.assertTrue(self.paypal((201, self.captured()))[0].capture(self.O))
        for bad in ({"value": "0.01"}, {"currency": "ILS"}, {"custom": "o2"}, {"status": "DECLINED"}):
            with self.subTest(bad):
                self.assertFalse(self.paypal((201, self.captured(**bad)))[0].capture(self.O))

    def test_money_that_paypal_holds_is_neither_a_payment_nor_a_no(self):
        for ask in ("capture", "lookup"):
            with self.assertRaises(vendors.Held):
                getattr(self.paypal((201 if ask == "capture" else 200, self.captured(status="PENDING")))[0], ask)(self.O)

    def test_refund_returns_the_whole_payment_once(self):
        order_ = self.captured()
        order_["purchase_units"][0]["payments"]["captures"][0]["id"] = "CAP1"
        p, calls = self.paypal((200, order_), (201, {"status": "COMPLETED"}))
        self.assertTrue(p.refund(self.O))
        method, url, headers, body = calls[1]
        self.assertEqual((method, url.rsplit("/v2/", 1)[1], headers["PayPal-Request-Id"], body), ("POST", "payments/captures/CAP1/refund", "refund-o1", b"{}"))
        p, calls = self.paypal((200, self.captured(status="REFUNDED")))
        self.assertTrue(p.refund(self.O))
        self.assertEqual(len(calls), 1)
        for answers in (((404, {}),), ((200, order_), (422, {}))):
            with self.assertRaises(vendors.Refused):
                self.paypal(*answers)[0].refund(self.O)

    def test_a_share_returns_the_price_of_one_letter_once(self):
        mine, paid = {**self.O, "share": True}, self.captured(status="PARTIALLY_REFUNDED")
        paid["purchase_units"][0]["payments"]["captures"][0]["id"] = "CAP1"
        paid["purchase_units"][0]["payments"]["refunds"] = [{"id": "R1", "invoice_id": "another", "status": "COMPLETED"}]
        p, calls = self.paypal((200, paid), (201, {"status": "COMPLETED"}))
        self.assertTrue(p.refund(mine))
        body = json.loads(calls[1][3])
        self.assertEqual((body["amount"], body["invoice_id"]), ({"currency_code": "USD", "value": vendors.money(self.O["cents"])}, self.O["id"]))
        paid["purchase_units"][0]["payments"]["refunds"].append({"id": "R2", "invoice_id": self.O["id"], "status": "PENDING"})
        p, calls = self.paypal((200, paid))
        self.assertTrue(p.refund(mine))
        self.assertEqual(len(calls), 1)

    def test_the_buyer_lands_on_the_card_form_in_english(self):
        p, calls = self.paypal(*[(201, {"id": "PP1", "links": [{"rel": "payer-action", "href": "https://pay.example/x"}]})] * 2)
        self.assertEqual(p.create(self.O, "https://a.example/paid", "https://a.example/order"), ("PP1", "https://pay.example/x"))
        page = json.loads(calls[0][3])["payment_source"]["paypal"]["experience_context"]
        self.assertEqual((page["landing_page"], page["locale"]), ("GUEST_CHECKOUT", "en-US"))
        p.create(self.O, "b", "c", card=False)          # the customer chose the PayPal button
        self.assertEqual(json.loads(calls[1][3])["payment_source"]["paypal"]["experience_context"]["landing_page"], "LOGIN")

    def test_the_payment_record_holds_the_order_page(self):
        page = "https://foldedletters.example/order/" + "x" * 32
        self.assertIn(page, vendors.PayPal._words(page))
        self.assertLessEqual(len(vendors.PayPal._words(page)), 127)
        self.assertNotIn("http", vendors.PayPal._words(page + "y" * 60))
        self.assertIn("one letter", vendors.PayPal._words(page))
        self.assertIn("3 letters", vendors.PayPal._words(page, 3))

    def test_a_reply_goes_to_us_or_to_the_visitor_who_wrote(self):
        sent = []
        mail = vendors.Resend("k", "X", "help@x.example", lambda method, url, headers, body: sent.append(json.loads(body)["reply_to"]) or (200, {}))
        mail.send("a@b.co", "s", "t", "k1")
        mail.send("help@x.example", "s", "t", "k2", answer="a@b.co")
        self.assertEqual(sent, ["X <help@x.example>", "a@b.co"])

    def test_a_declined_card_is_its_own_answer(self):
        p, calls = self.paypal((422, {"name": "UNPROCESSABLE_ENTITY", "details": [{"issue": "INSTRUMENT_DECLINED"}]}))
        with self.assertRaises(vendors.Declined):
            p.capture(self.O)
        self.assertEqual(len(calls), 1)

    def test_already_captured_is_looked_up(self):
        p, calls = self.paypal((422, {"name": "UNPROCESSABLE_ENTITY"}), (200, self.captured()))
        self.assertTrue(p.capture(self.O))
        self.assertEqual([c[0] for c in calls], ["POST", "GET"])

    def test_create(self):
        p, calls = self.paypal((200, {"id": "PP1", "links": [{"rel": "payer-action", "href": "https://www.paypal.com/x"}]}))
        self.assertEqual(p.create(self.O, "b", "c"), ("PP1", "https://www.paypal.com/x"))
        unit = json.loads(calls[0][3])["purchase_units"][0]
        self.assertEqual((unit["custom_id"], unit["amount"]["value"]), ("o1", "19.95"))
        with self.assertRaises(vendors.Refused):
            self.paypal((400, {}))[0].create(self.O, "b", "c")

    def test_what_a_real_answer_over_the_network_means(self):
        """A clear no may return the money. An answer that is not clear must never do that: the letter may be in the mail."""
        answers = {"/ok": (200, b'{"a": 1}'), "/empty": (204, b""), "/no": (422, b'{"b": 2}'), "/500": (500, b"{}"), "/503": (503, b"{}"), "/408": (408, b"{}"), "/429": (429, b"{}"), "/page": (200, b"<html>")}

        class Far(app.BaseHTTPRequestHandler):
            def do_GET(self):
                status, raw = answers[self.path]
                self.send_response(status)
                if raw:
                    self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *_):
                pass
        far = ThreadingHTTPServer(("127.0.0.1", 0), Far)
        threading.Thread(target=far.serve_forever, daemon=True).start()
        self.addCleanup(far.server_close)
        self.addCleanup(far.shutdown)
        base = f"http://127.0.0.1:{far.server_port}"
        for path, said in (("/ok", (200, {"a": 1})), ("/empty", (204, {})), ("/no", (422, {"b": 2}))):
            self.assertEqual(vendors.http("GET", base + path, {}), said)
        for path in ("/500", "/503", "/408", "/429", "/page"):
            with self.subTest(path), self.assertRaises(vendors.Unclear):
                vendors.http("GET", base + path, {})
        with self.assertRaises(vendors.Unclear):
            vendors.http("GET", "http://127.0.0.1:9/", {}, timeout=2)        # nobody answers there

    def test_half_an_answer_is_never_taken_for_a_yes(self):
        link = [{"rel": "approve", "href": "https://www.paypal.com/x"}]
        for answer in ((200, {"id": "P"}), (200, {"links": link}), (400, {"id": "P", "links": link})):
            with self.subTest(answer), self.assertRaises(vendors.Refused):
                self.paypal(answer)[0].create(self.O, "b", "c")
        for login in ((401, {"access_token": "t"}), (200, {})):
            with self.subTest(login), self.assertRaises(vendors.Refused):
                vendors.PayPal("id", "secret", "Brand", lambda *a, r=login: r).create(self.O, "b", "c")
        order_ = self.captured()
        order_["purchase_units"][0]["payments"]["captures"][0]["id"] = "CAP1"
        for answer in ((201, {"status": "FAILED"}), (400, {"status": "COMPLETED"})):
            with self.subTest(answer), self.assertRaises(vendors.Refused):
                self.paypal((200, order_), answer)[0].refund(self.O)
        for status in (200, 201):
            vendors.Resend("k", "Brand", "a@x.example", lambda *a, s=status: (s, {})).send("b@x.example", "s", "t", "key")
        with self.assertRaises(vendors.Refused):
            vendors.Resend("k", "Brand", "a@x.example", lambda *a: (403, {})).send("b@x.example", "s", "t", "key")

    def test_the_tracking_number_and_the_day_come_from_the_printers_answer(self):
        full = vendors.Lob("live_x", lambda *a: (200, {"id": "l", "tracking_number": "9407", "expected_delivery_date": "2027-01-09"})).post(self.O, b"%PDF")
        self.assertEqual((full["tracking"], full["expected"]), ("9407", "2027-01-09"))
        page = "x" * (110 - len("Printing and mailing one letter"))
        self.assertIn(page, vendors.PayPal._words(page))

    def test_lob_request(self):
        seen = {}

        def send(method, url, headers, body=None):
            seen.update(headers=headers, body=body)
            return 200, {"id": "ltr_1", "tracking_number": None}
        self.assertEqual(vendors.Lob("live_x", send).post(self.O, b"%PDF")["letter_id"], "ltr_1")
        events = {"tracking_events": [{"name": "In Transit"}, {"name": "Returned to Sender"}, {"name": "Re-Routed"}]}
        self.assertEqual(vendors.Lob("live_x", lambda *a: (200, events)).seen("ltr_1"), {"in_transit", "returned_to_sender", "re_routed"})
        self.assertEqual(seen["headers"]["Idempotency-Key"], "o1")
        for part in (b'name="to[address_line1]"\r\n\r\n500 Main St', b'name="extra_service"\r\n\r\ncertified', b"%PDF"):
            self.assertIn(part, seen["body"])
        for answer, error in (((422, {}), vendors.Refused), ((200, {}), vendors.Unclear)):
            with self.assertRaises(error):
                vendors.Lob("live_x", lambda *a, r=answer: r).post(self.O, b"%PDF")
        vendors.Lob("live_x", send).post({**self.O, "service": "certified_receipt"}, b"%PDF")
        self.assertIn(b'name="extra_service"\r\n\r\ncertified_return_receipt', seen["body"])
        vendors.Lob("live_x", send).post({**self.O, "service": "first_class"}, b"%PDF")
        self.assertNotIn(b"extra_service", seen["body"])
        asked = []
        lob = vendors.Lob("live_x", lambda m, u, h, b=None: (asked.append((m, u)), (200, {"tracking_number": "9400"}))[1])
        self.assertEqual((lob.tracking("ltr_1"), asked), ("9400", [("GET", "https://api.lob.com/v1/letters/ltr_1")]))

    def test_proofs_use_a_test_key_only_and_made_up_data(self):
        seen = []

        def send(method, url, headers, body=None):
            seen.append((headers, body))
            return 200, {"id": f"ltr_{len(seen)}", "url": "https://lob-assets.example/x.pdf"}
        with self.assertRaises(SystemExit):
            proof.run("live_x", send, lambda url: b"")
        with tempfile.TemporaryDirectory() as folder:
            lines = proof.run("test_x", send, lambda url: b"%PDF-proof", folder)
            self.assertEqual(len(os.listdir(folder)), len(proof.SAMPLES))
        self.assertEqual((len(seen), len(lines)), (len(proof.SAMPLES), len(proof.SAMPLES)))
        self.assertEqual(len({h["Idempotency-Key"] for h, _ in seen}), len(seen))
        self.assertNotIn("test_x", " ".join(lines))

    def test_the_sandbox_is_for_the_demo_only(self):
        keys = {"PAYPAL_SANDBOX_CLIENT_ID": "s", "PAYPAL_SANDBOX_SECRET": "t", "LETTERS_DB": ":memory:"}
        demo = app.build(config.Config(keys))
        self.assertEqual(demo.payments.API, vendors.PayPal.SANDBOX)
        self.assertIsInstance(demo.printer, vendors.DemoPrinter)
        self.assertIsInstance(app.build(config.Config({"LETTERS_DB": ":memory:"})).payments, vendors.DemoPayments)
        live = app.build(config.Config({**LIVE, **keys}))
        self.assertEqual(live.payments.API, "https://api-m.paypal.com")

    def test_live_mode_needs_everything(self):
        env = LIVE
        self.assertTrue(config.Config(env).live)
        for k, v in (("LOB_API_KEY", "test_c"), ("LETTERS_BASE_URL", "http://x.example"), ("PAYPAL_SECRET", ""), ("LETTERS_CONTACT", ""), ("LETTERS_OFFER", "some")):
            with self.subTest(k), self.assertRaises(config.ConfigError):
                config.Config({**env, k: v})


class Web(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.Handler.svc = cls.svc = app.build(config.Config({"LETTERS_DB": ":memory:"}))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close()

    def ask(self, method, path, form=None):
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        c.request(method, path, urlencode(form) if form else None)
        r = c.getresponse()
        body = r.read()
        c.close()
        return r.status, r.headers, body

    def test_no_page_starts_on_the_dearest_mail(self):
        """Work order 25: where a cheaper choice is sold, the one chosen at the start is never the dearest. Timeshare: a last day by law, proof of delivery first."""
        for kind in letter.KINDS:
            prices = config.prices(kind)
            if len(prices) > 1 and not kind.startswith("timeshare-"):
                self.assertNotEqual(next(iter(prices)), max(prices, key=prices.get), kind)

    def test_ready_letter_starts_on_certified_not_the_dearest(self):
        body = self.ask("GET", "/cancel/gym")[2]
        self.assertIn(b'value="certified" checked', body)
        self.assertNotIn(b'value="certified_receipt" checked', body)

    def test_demo_cap_is_higher_than_live(self):
        self.assertEqual(config.Config({}).daily_letters, 50)
        self.assertEqual(config.Config(LIVE).daily_letters, 5)     # Dvir, 30 Dec 2026

    def test_whole_order_in_demo(self):
        status, h, _ = self.ask("POST", "/cancel/gym", {**GOOD, "to_name": "<script>x</script>"})
        self.assertEqual(status, 303)
        page = h["Location"]
        body = self.ask("GET", page)[2].decode()
        self.assertIn("&lt;script&gt;", body)
        self.assertNotIn("<script>", body)
        self.assertIn("Pay $11.95", body)
        self.assertEqual(self.ask("GET", page + "/letter.pdf")[1]["Content-Type"], "application/pdf")
        self.assertIn(b"500 Main St", self.ask("GET", page + "/edit")[2])
        paid = self.ask("POST", page + "/pay")[1]["Location"]
        self.assertTrue(paid.endswith(page + "/paid"))
        self.assertEqual(self.ask("GET", page + "/paid")[1]["Location"], page)
        self.assertIn(b"DEMO-NOT-MAILED", self.ask("GET", page)[2])
        self.assertEqual(self.ask("POST", page + "/pay")[1]["Location"], page)

    def test_a_message_from_the_contact_page_reaches_only_our_own_mailbox(self):
        sent, was = [], self.svc.mail
        self.addCleanup(setattr, self.svc, "mail", was)

        class Mail:
            def send(self, to, subject, text, key, answer=""):
                sent.append((to, subject, text, key, answer))
        self.svc.mail = Mail()
        app.Handler.limits = limits.Limits()
        self.assertIn(b'action="/contact"', self.ask("GET", "/contact")[2])
        good = {"about": "letter", "message": "Where is it?\nThanks", "email": "a@b.co"}
        for _ in range(2):
            self.assertEqual(self.ask("POST", "/contact", good)[1]["Location"], "/contact/sent")
        self.assertEqual(sent[0][0], self.svc.cfg.contact)
        self.assertEqual((sent[0][1], sent[0][4], sent[0][3] == sent[1][3]), ("From the site: My letter or my payment", "a@b.co", True))
        self.assertIn("Where is it?", sent[0][2])
        self.assertIn("Answer to: a@b.co", sent[0][2])
        self.assertEqual(self.ask("GET", "/contact/sent")[0], 200)
        for wrong, field in (({**good, "message": " "}, b"message-e"), ({**good, "email": "a@b.co, c@d.co"}, b"email-e")):
            status, _, body = self.ask("POST", "/contact", wrong)
            self.assertEqual((status, field in body), (422, True))
        self.assertEqual(self.ask("POST", "/contact", {**good, "website": "x"})[0], 303)          # a program: thanked, not sent
        self.assertEqual(len(sent), 2)
        self.assertEqual(self.ask("POST", "/contact", good)[0], 429)
        app.Handler.limits = limits.Limits()

        class Broken:
            def send(self, *a, **k):
                raise vendors.Unclear("x")
        self.svc.mail = Broken()
        status, _, body = self.ask("POST", "/contact", {**good, "message": "<b>Keep me</b>"})
        self.assertEqual((status, b"&lt;b&gt;Keep me" in body, b"did not leave" in body), (502, True, True))
        app.Handler.limits = limits.Limits()
        quiet = config.Config(LIVE)
        self.assertNotIn('action="/contact"', info.contact_page(quiet))          # live without an email key: the address only

    def test_the_same_letter_to_two_addresses_on_the_page(self):
        page = self.ask("POST", "/letter", {**GOOD, "body": "Hello", "service": "certified"})[1]["Location"]
        self.assertIn("Send the same letter to someone else too", self.ask("GET", page)[2].decode())
        status, _, body = self.ask("POST", page + "/also", {**TWO, "to_zip": ""})
        self.assertEqual((status, b"North Management" in body), (422, True))
        self.assertEqual(self.ask("POST", page + "/also", TWO)[1]["Location"], page + "#who")
        body = self.ask("GET", page)[2].decode()
        self.assertIn("This letter goes to 2 addresses", body)
        self.assertIn("Pay $23.90 by card", body)
        self.assertRegex(body, r"You pay for <b>2 letters</b>, to [^<]+ and North Management\.")
        self.assertIn(f'name="with" value="{page[7:]}"', self.ask("GET", page + "/edit")[2].decode())
        two = re.search(r'name="letter" value="([^"]+)"', body)[1]
        self.assertEqual(self.ask("GET", f"/order/{two}")[1]["Location"], page)          # not paid: back to the one that pays
        self.assertEqual(self.ask("POST", f"/order/{two}/pay")[1]["Location"], page)
        self.assertEqual(self.ask("GET", f"/order/{two}/letter.pdf")[0], 200)
        self.ask("POST", page + "/pay"); self.ask("GET", page + "/paid")
        self.assertIn("The 2 letters in your order", self.ask("GET", page)[2].decode())
        self.assertIn("DEMO-NOT-MAILED", self.ask("GET", f"/order/{two}")[2].decode())
        other = self.ask("POST", "/letter", {**GOOD, "body": "Hello", "service": "certified"})[1]["Location"]
        self.ask("POST", other + "/also", TWO)
        two = re.search(r'name="letter" value="([^"]+)"', self.ask("GET", other)[2].decode())[1]
        self.ask("POST", other + "/without", {"letter": two})
        self.assertIn("Pay $11.95 by card", self.ask("GET", other)[2].decode())

    def test_the_pages_people_read_before_they_trust_us(self):
        home = self.ask("GET", "/")[2]
        for path in ("/prices", "/help", "/contact", "/terms", "/privacy", "/upload", "/letter"):
            self.assertIn(f'href="{path}"'.encode(), home)
            self.assertEqual(self.ask("GET", path)[0], 200)
        self.assertEqual(json.loads(self.ask("GET", "/zip/78701")[2]), {"city": "Austin", "state": "TX"})
        self.assertEqual((self.ask("GET", "/zip/00000")[0], self.ask("GET", "/zip/7870")[0]), (404, 404))
        self.assertIn(b"/form.js", self.ask("GET", "/letter")[2])
        for path, kind in (("/form.js", "text/javascript; charset=utf-8"), ("/icon.svg", "image/svg+xml"), ("/young-serif.woff2", "font/woff2"), ("/style.css", "text/css; charset=utf-8")):
            status, headers, _ = self.ask("GET", path)
            self.assertEqual((status, headers["Content-Type"]), (200, kind))
        shown = self.ask("GET", "/prices")[2].decode()
        # Scripts and styles are kept an hour: each build gives them a new address, so nobody runs yesterday's script (Gavriel, 1 Jan 2027: the pay guard did not run right after a deploy).
        mark = hashlib.sha256(app.FORM_JS).hexdigest()[:10]
        self.assertIn(f'src="/form.js?v={mark}"'.encode(), self.ask("GET", "/letter")[2])
        self.assertIn(b'href="/style.css?v=', self.ask("GET", "/")[2])
        self.assertEqual(self.ask("GET", f"/form.js?v={mark}")[0], 200)
        for kind in ("any", "resign"):
            for cents in config.prices(kind).values():
                self.assertIn(look.dollars(cents), shown)

    def test_review_of_31_december(self):
        """Gavriel's review: /faq leads to Help, terms and privacy say what they are, no retired header, no form posted from another site, few tries at /stats."""
        status, h, _ = self.ask("GET", "/faq")
        self.assertEqual((status, h["Location"]), (301, "/help"))
        for path in ("/terms", "/privacy"):
            body = self.ask("GET", path)[2]
            self.assertIn(b'<meta name="description"', body)
            self.assertIn(f'<link rel="canonical" href="{self.svc.cfg.base_url}{path}">'.encode(), body)
        self.assertNotIn("interest-cohort", self.ask("GET", "/")[1]["Permissions-Policy"])
        self.assertIn(b'href="#send"', self.ask("GET", "/cancel/la-fitness")[2])

    def test_our_accounts_are_said_to_google_and_shown_once_they_have_something_in_them(self):
        home = self.ask("GET", "/")[2].decode()
        self.assertIn('"sameAs": ["https://www.youtube.com/@letterheron"', home)
        self.assertEqual('class="social"' in home, bool(config.SOCIAL_SHOWN))
        with mock.patch.object(config, "SOCIAL_SHOWN", tuple(config.SOCIAL)):
            for path in ("/", "/help", "/cancel/la-fitness"):
                foot = self.ask("GET", path)[2].decode().split("<footer>")[1]
                for name, url in config.SOCIAL.items():
                    self.assertIn(f'<a href="{url}" rel="me noopener" aria-label="{name}">', foot)

    def test_google_drive_is_offered_only_when_set_and_only_the_upload_page_lets_google_in(self):
        with mock.patch.object(self.svc.cfg, "drive", ""):
            _, h, body = self.ask("GET", "/upload")
            self.assertNotIn(b"Google Drive", body + self.ask("GET", "/privacy")[2])
            self.assertNotIn("google", h["Content-Security-Policy"])
        with mock.patch.object(self.svc.cfg, "drive", "7-x.apps.googleusercontent.com"):
            _, h, body = self.ask("GET", "/upload")
            self.assertIn(b'data-client="7-x.apps.googleusercontent.com"', body)
            self.assertIn("https://apis.google.com", h["Content-Security-Policy"])
            self.assertEqual(h["Cross-Origin-Opener-Policy"], "same-origin-allow-popups")
            self.assertIn(b"A file from your Google Drive", self.ask("GET", "/privacy")[2])
            for path in ("/", "/letter", "/cancel/la-fitness"):
                h = self.ask("GET", path)[1]
                self.assertNotIn("google", h["Content-Security-Policy"])
                self.assertEqual(h["Cross-Origin-Opener-Policy"], "same-origin")

    def test_the_ways_to_send_go_from_the_lowest_price_up_and_the_marked_one_says_why(self):
        for path, marked in (("/cancel/la-fitness", "certified"), ("/letter", "first_class"), ("/upload", "first_class")):
            page = self.ask("GET", path)[2].decode()
            ways = re.findall(r'name="service" value="(\w+)"( checked)?', page)
            self.assertEqual([w for w, _ in ways], sorted(config.PRICES, key=config.PRICES.get), path)
            self.assertEqual([w for w, on in ways if on], [marked])
            self.assertEqual(">Recommended<" in page, marked != "first_class")

    def test_a_sample_letter_has_places_to_fill_in_and_no_made_up_people(self):
        cfg = config.Config(LIVE)
        for kind in letter.open_kinds(cfg):
            page = pages.form(cfg, kind, {}, {})
            sample = page.partition("<h2>Sample letter</h2>")[2].partition("<h2>")[0]
            self.assertNotIn("Example", page.partition("<main>")[2].partition("</main>")[0], kind)
            if sample:
                self.assertIn('<span class="mine">[Your full name]</span>', sample, kind)
                self.assertNotRegex(sample, "[\ue000\ue001]")
        self.assertIn('<span class="mine">[Anything to add]</span>', pages.form(cfg, "service", {}, {}))
        self.assertNotIn("Example", pages.home(cfg).partition("<main>")[2])
        gym = pages.form(cfg, "gym", {}, {}).partition("<h2>Sample letter</h2>")[2]
        self.assertIn('<span class="mine">[A reason, only if you want one: for example, I moved]</span>', gym)     # Gavriel, work order 40: no made-up sentence
        self.assertNotIn("another city", gym)

    def test_the_live_letter_says_tap_on_a_phone_and_certified_says_why(self):
        page = pages.form(config.Config(LIVE), "gym", {}, {})
        self.assertIn('<span class="tap">Tap to read it. </span>', page)
        self.assertIn("if they say it never came, it shows the day it was delivered", page)

    def test_the_bar_says_the_lowest_price_and_leads_to_the_letter(self):
        for path, to in (("/cancel/la-fitness", "#start"), ("/upload", "#start"), ("/", "/upload"), ("/certified-mail-cost", "/upload")):
            bar = self.ask("GET", path)[2].decode().split('<div class="bar" hidden>')[1].split("</div>")[0]
            self.assertIn(f"From ${min(config.PRICES.values()) / 100:.2f}, once", bar)
            self.assertIn(f'href="{to}"', bar)
        for path in ("/help", "/terms", "/privacy", "/cancel"):
            self.assertNotIn(b'class="bar"', self.ask("GET", path)[2])
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        c.request("POST", "/cancel/gym", urlencode(GOOD), {"Sec-Fetch-Site": "cross-site", "Content-Type": "application/x-www-form-urlencoded"})
        r = c.getresponse(); r.read(); c.close()
        self.assertEqual(r.status, 403)
        self.assertEqual(self.ask("POST", "/cancel/gym", GOOD)[0], 303)       # no header, or the same site: as before
        clock = [0.0]
        app.Handler.limits = limits.Limits(clock=lambda: clock[0])
        try:
            self.assertEqual([self.ask("GET", "/stats")[0] for _ in range(limits.STATS[0] + 1)][-2:], [401, 429])
            clock[0] += limits.STATS[1]
            self.assertEqual(self.ask("GET", "/stats")[0], 401)
        finally:
            app.Handler.limits = limits.Limits()

    def test_request_pages_show_their_own_labels(self):
        status, _, body = self.ask("GET", "/request/mortgage-error")
        self.assertEqual(status, 200)
        self.assertIn(b"Loan number (optional)", body)
        self.assertIn(b'<label for="note">The error, in a few lines</label>', body)
        self.assertIn(b"Lot, unit or account number", self.ask("GET", "/request/hoa-records")[2])

    def test_timeshare_page_and_a_refused_service(self):
        status, _, body = self.ask("GET", "/cancel/timeshare/florida")
        self.assertEqual(status, 200)
        for part in (b'type="date"', b"10 days", b"Certified Mail"):
            self.assertIn(part, body)
        self.assertNotIn(b'value="first_class"', body)
        self.assertEqual(self.ask("GET", "/cancel/timeshare/maine")[0], 404)           # its law does not say when a mailed notice counts
        self.assertEqual(self.ask("GET", "/cancel/timeshare/california")[0], 200)
        self.assertEqual(self.ask("GET", "/cancel/timeshare/arizona")[0], 200)
        virginia = self.ask("GET", "/cancel/timeshare/virginia")[2]
        self.assertIn(b'value="certified_receipt"', virginia)
        self.assertNotIn(b'value="certified"', virginia)
        today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        self.assertEqual(self.ask("POST", "/cancel/timeshare/florida", {**SHARE, "signed": today})[0], 303)
        self.assertEqual(self.ask("POST", "/cancel/timeshare/florida", {**SHARE, "signed": today, "service": "first_class"})[0], 422)
        self.assertEqual(self.ask("POST", "/cancel/timeshare/florida", {**SHARE, "signed": "2026-01-01"})[0], 422)
        self.assertEqual(self.ask("POST", "/cancel/timeshare/virginia", {**SHARE, "signed": today, "service": "certified"})[0], 422)
        self.assertEqual(self.ask("POST", "/cancel/timeshare/louisiana", {**SHARE, "signed": today, "service": "certified_receipt"})[0], 303)

    def send_file(self, fields, pdf, path="/upload"):
        body, kind = multipart(fields, pdf)
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=20)
        c.request("POST", path, body, {"Content-Type": kind})
        r = c.getresponse(); out = r.read(); c.close()
        return r.status, r.headers, out

    def test_upload_in_demo(self):
        good, pdf = {**Upload.ADDRESSES, "service": "first_class"}, own_pdf(2)
        status, h, _ = self.send_file(good, pdf)
        self.assertEqual(status, 303)
        page = self.ask("GET", h["Location"])[2]
        for part in (b"Pay $4.20", b"2 pages", b"one side", b"Open your file"):
            self.assertIn(part, page)
        self.assertEqual(self.ask("GET", h["Location"] + "/letter.pdf")[2], pdf)
        self.assertIn(b"US Letter size", self.send_file(good, own_pdf(size="A4"))[2])
        self.assertIn(b"choose your file again", self.send_file({**good, "to_zip": "1"}, pdf)[2])
        self.assertEqual(self.send_file(good, b"%PDF-" + b"x" * 6_000_000)[0], 422)
        self.assertEqual(self.send_file(good, b"%PDF-" + b"x" * app.MAX_UPLOAD)[0], 413)
        self.assertEqual(self.ask("POST", "/upload", good)[0], 413)      # not a file form

    def test_official_form_in_demo(self):
        page = self.ask("GET", "/form/va-21-4138")[2]
        for part in (b"VA Evidence Intake Center", b"PO Box 4444", b'type="file"', b"Social Security"):
            self.assertIn(part, page)
        self.assertNotIn(b'name="to_name"', page)
        status, h, _ = self.send_file({**Upload.ADDRESSES, "service": "certified"}, own_pdf(2), "/form/va-21-4138")
        self.assertEqual(status, 303)
        body = self.ask("GET", h["Location"])[2]
        for part in (b"Janesville, WI 53547-4444", b"Pay $12.20", b"Open your file"):
            self.assertIn(part, body)

    def test_regular_letter_in_demo(self):
        status, h, _ = self.ask("POST", "/letter", {**GOOD, "service": "first_class", "body": "Hello\n\n<b>you</b>"})
        self.assertEqual(status, 303)
        body = self.ask("GET", h["Location"])[2]
        for part in (b"Pay $3.95", b"First-Class", b"&lt;b&gt;you&lt;/b&gt;"):
            self.assertIn(part, body)
        self.assertIn(b"Hello\n\n&lt;b&gt;", self.ask("GET", h["Location"] + "/edit")[2])
        for path in letter.PATHS:
            self.assertEqual(self.ask("GET", path)[0], 200)

    def test_errors_and_headers(self):
        status, _, body = self.ask("POST", "/cancel/gym", {**GOOD, "to_zip": "1"})
        self.assertEqual(status, 422)
        self.assertIn(b"A ZIP code has 5 digits", body)
        self.assertEqual(self.ask("POST", "/cancel/gym", {**GOOD, "note": "x" * 30000})[0], 413)
        for path in ("/nope", "/order/" + "a" * 32, "/cancel/nope"):
            self.assertEqual(self.ask("GET", path)[0], 404)
        status, h, body = self.ask("GET", "/")
        self.assertEqual((status, h["Referrer-Policy"]), (200, "no-referrer"))
        self.assertIn(b"Demo: nothing is charged", body)
        self.assertIn(b"noindex", body)


if __name__ == "__main__":
    unittest.main()
