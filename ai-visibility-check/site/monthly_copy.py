"""The public wording of the $29 monthly plan (CR-AVC-FREEMIUM-B2, part W). The only place this text lives.

It is served by server.render_page swaps only with AVC_MONTHLY=1 **and** a valid AIVIS_MONTHLY_EFFECTIVE (a YYYY-MM-DD
date: the stamp that Dvir said yes to the wording; anything else counts as unset). Every number and claim is read from
the constant that the code uses, and tests/test_monthly_wording.py ties each one to its behaviour. No HTML file is
edited: each text is swapped in at serve time at a byte anchor that tests/test_avc_copy_leftovers.py guards.

This module reads no store, calls nothing and imports nothing from the free-check or findings code.
"""
import datetime, html as _html, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import products   # noqa: E402

CANCEL_BUSINESS_DAYS = 2        # "we aim to cancel within 2 business days of your email" (Gavriel's rule, README)
REFUND_BUSINESS_DAYS = 5        # the refund promise; the same number delivery.open_refund_task uses for its due date
ENGINE_NAMES = {"openai": "ChatGPT", "gemini": "Gemini", "claude": "Claude"}
_STAMP = re.compile(r"\d{4}-\d{2}-\d{2}")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")

# The byte anchors render_page looks for (guarded by tests/test_avc_copy_leftovers.py)
# The old false sentence: deleted from terms.html (CR Polar compliance, 12 Dec 2026); still stripped at serve time as a guard.
TERMS_FIXPACK = (b" The monthly plan repeats the same questions and includes a done-for-you fix pack as described on the "
                 b"site at the time you order.")
TERMS_SERVICE_ANCHOR = b"send you a written report and a list of possible fixes.</p>"   # W-T1 goes before its </p>
TERMS_SECTION_ANCHOR = b"<h2>Intellectual property</h2>"
REFUNDS_PARA_ANCHOR = b"applies equally to an add-on or bundle deliverable.</p>"
REFUNDS_SECTION_ANCHOR = b"<h2>What we do not refund</h2>"
PRIVACY_PARA_ANCHOR = b"unless we must keep it by law.</p>"
THANKS_ANCHOR = b'<form id="intake" class="card">'
INDEX_ANCHOR = b'<section id="buy"><div class="wrap">\n {{PRICE_CARD}}'
MORE_ANCHOR = (b'<p style="margin-top:22px">Monthly plans: coming soon. <a href="mailto:{{SUPPORT_EMAIL}}?subject=AVC%20monthly'
               b'%20plans">Email us</a> and we will tell you when they open.</p>')
CARD_PATH = "/go/" + products.MONTHLY_PAY_KEY


def effective():
    """AIVIS_MONTHLY_EFFECTIVE as a date, or None (unset or not a real YYYY-MM-DD date)."""
    v = os.environ.get("AIVIS_MONTHLY_EFFECTIVE", "").strip()
    if not _STAMP.fullmatch(v):
        return None
    try:
        return datetime.date.fromisoformat(v)
    except ValueError:
        return None


def active():
    """The wording is served: the flag is on and the stamp is valid."""
    return products.monthly_on() and effective() is not None


def date_text():
    d = effective()
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}" if d else ""


# ---------------------------------------------------------------- numbers, each from the constant the code uses
def lean():
    from aivis.order import TIERS
    n, r = TIERS["lean"]
    return int(n), int(r)


def engines_text():
    from aivis import config
    names = [ENGINE_NAMES.get(e, e) for e in config.PAID_ENGINES]
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]


def times_text(r):
    return "once" if r == 1 else f"{r} times"


def base_price():
    return next(p["price_usd"] for p in products.PRODUCTS.values() if p["type"] == "base")


def pool_days():
    """The reuse window a monthly re-check really has, or 0 when the answer pool is off."""
    from aivis import config
    from aivis.order import LEAN_POOL_MAX_DAYS
    if not config.pool_dir() or config.pool_days() <= 0:
        return 0
    return min(config.pool_days(), LEAN_POOL_MAX_DAYS)


def pool_sentence():
    n = pool_days()
    return (f"Where we collected answers to the same question in the same city and trade within the last {n} days, "
            "we may reuse them, and the report says so.") if n else ""


def email_sent_sentence():
    import delivery
    return " When a re-check is ready we also email you the link." if delivery.buyer_email_on() else ""


def _b(text):
    return text.encode("utf-8")


# ---------------------------------------------------------------- W1: the card
def card_html(ref=""):
    """The public card (W1). `ref` is a normalised campaign ref (TRACK on) or ""; the link is always the same-site /go/ one."""
    n, r = lean()
    href = CARD_PATH + ("?ref=" + urllib.parse.quote(ref, safe="") if ref else "")
    price = products.MONTHLY_PRICE_USD
    return (
        '<div class="pricecard monthlycard"><p class="priceline"><b>$%d</b> a month</p>\n'
        "<p>The monthly re-check, for one business: the same %d questions, asked %s of %s, added each month to a private plan "
        "page, so you can see whether your business is named more or less often over time.</p>\n"
        '<p class="small">A lighter check than the $%d report: with %d answers per assistant the ranges are wide, so small '
        "changes are usually normal variation. It does not include a fix pack or any done-for-you work. Cancel any time: "
        "cancelling stops the next payment and the month you paid for stays.</p>\n"
        '<a class="btn ghost" href="%s" rel="nofollow noopener">Start the monthly re-check &mdash; $%d a month</a>\n'
        '<p class="small"><a href="/refunds.html">Refund policy</a> &middot; <a href="/terms.html">Terms</a> &middot; '
        'Secure checkout by Polar &middot; For many clients, see <a href="/agency.html">the agency page</a>.</p></div>'
        % (price, n, times_text(r), engines_text(), base_price(), n * r, _html.escape(href, quote=True),
           price))


# ---------------------------------------------------------------- W-T1 .. W-T3 (terms)
def terms_service_sentence():
    n, _ = lean()
    return (f"The monthly plan repeats the same {n} questions once a month and adds the result to your private plan page. "
            "It does not include a fix pack or any done-for-you work.")


def terms_cancel_sentence():
    """W-T2 (and, built from the same cancel words, copy-leftovers' C3 text: see server.render_page)."""
    import monthly
    return ("The monthly plan renews each month until you cancel. You can " + monthly.cancel_words() +
            "; cancelling stops the next payment, and the month you have paid for stays. Refunds follow the refund policy.")


def terms_section():
    n, r = lean()
    pool = pool_sentence()
    return (
        "<h2>The monthly plan</h2>\n"
        f'<p class="updated">Applies from {date_text()}.</p>\n'
        f"<p>The monthly plan costs ${products.MONTHLY_PRICE_USD} a month for one business. It is billed through Polar when "
        "you sign up and then once a month until you cancel. Each payment buys one re-check: the same "
        f"{n} questions for your business's trade and city, put to {engines_text()} {times_text(r)} each, with the result "
        f"added to your private plan page. It is a lighter check than the ${base_price()} report."
        + (" " + pool if pool else "") + "</p>\n"
        "<p>If a payment does not go through, we do not run that month's re-check. If you cancel, we stop running re-checks "
        "after the month you have paid for, and you keep that month's report. We do not refund part of a month after you "
        "cancel; refunds follow the refund policy. We aim to cancel within "
        f"{CANCEL_BUSINESS_DAYS} business days of your email. If a payment is taken after you asked us to cancel and we had "
        "not yet done so, we refund it.</p>\n"
        "<p>Your plan page and each report are private links. Anyone who has a link can read what is behind it, so keep them "
        "private. If you lose your plan page link, email {{SUPPORT_EMAIL}} from the address you ordered with and we will send "
        f"it again.{email_sent_sentence()}</p>\n")


# ---------------------------------------------------------------- W-R1, W-R2 (refunds)
REFUNDS_PARA_ADD = " The monthly plan has its own section below."


def refunds_section():
    n, r = lean()
    return (
        f"<h2>The monthly plan (${products.MONTHLY_PRICE_USD} a month)</h2>\n"
        f'<p class="updated">Applies from {date_text()}.</p>\n'
        "<p>Each monthly payment buys one re-check. If we have not delivered that month's re-check to your plan page within "
        f"<b>{REFUND_BUSINESS_DAYS} business days</b> after we receive that month's payment, you get a <b>full refund of that "
        f"payment</b>. If we cannot run the paid AI assistants named for the plan ({engines_text()}), we will not substitute "
        "a free-model result and call it the monthly re-check. We will either complete the run within those "
        f"{REFUND_BUSINESS_DAYS} business days or refund that payment in full.</p>\n"
        "<p>We do not refund a delivered re-check because your score did not rise, because it differs from last month, or "
        f"because you disagree with a finding. The re-check asks {n} questions {times_text(r)} per assistant, so its ranges "
        "are wide, and your plan page says so.</p>\n"
        "<p>Cancelling stops the next payment. It does not refund the month you have already paid for. A refund covers the "
        "one payment it is for and does not cancel the plan: to stop the next payment, cancel as described in the "
        '<a href="terms.html">terms</a>. To ask for a refund, use the email and steps above.</p>\n')


# ---------------------------------------------------------------- W-P1, W-P2 (privacy), W5 (thanks)
def privacy_item():
    return ("<li><b>Monthly plan:</b> if you sign up, we store the Polar subscription number; the business details you gave "
            "in the intake form (business name, city, type of business, website, email address and the competitors you "
            "listed), so each month's re-check runs without asking you again; a private code for your plan page; the date "
            "and status of each monthly payment; and each month's report. If you press \"Stop emails about this plan\" we "
            "store the time you did. Card details stay with Polar and we never see them. Anyone who has your plan page link "
            "can read your reports, so keep it private.</li>\n")


def privacy_paragraph():
    return (f"\n<p><b>Monthly plan.</b> Applies from {date_text()}. We use your saved details only to run your monthly "
            "re-checks, and we stop when your plan ends. While the plan is active we keep its records. After it ends we keep "
            "them for as long as needed for refunds, tax and legal duties, and then delete or anonymise them. You can ask us "
            "to delete your plan page and reports sooner, at the email below, unless we must keep them by law.</p>")


def thanks_paragraph():
    return ('<p class="sub">Signed up for the monthly plan? Fill in this form once. We use it for every monthly re-check, so '
            "you will not be asked again. Your first re-check appears on your private status page, which links to your plan "
            "page. Keep both links.</p>\n")


# ---------------------------------------------------------------- the swaps (called by server.render_page)
def terms_page(raw, cancel_c3, term_anchor):
    """terms.html. Returns raw with: the old fix-pack sentence removed if a file ever carries it again (a guard: the file
    no longer has it); W-T1 at the end of "The service" only "on with a valid stamp"; the monthly renewal sentence; and,
    with the stamp, the W-T3 section."""
    on = active()
    raw = raw.replace(TERMS_FIXPACK, b"")
    if on:
        raw = raw.replace(TERMS_SERVICE_ANCHOR, TERMS_SERVICE_ANCHOR[:-4] + _b(" " + terms_service_sentence()) + b"</p>", 1)
    if products.monthly_on():
        raw = raw.replace(term_anchor, _b(terms_cancel_sentence()) if on else cancel_c3)
    else:
        raw = raw.replace(b" " + term_anchor, b"")
    if on:
        raw = raw.replace(TERMS_SECTION_ANCHOR, _b(terms_section()) + TERMS_SECTION_ANCHOR, 1)
    return raw


def swap(raw, ref=""):
    """The stamped wording and the card for refunds, thanks, index and more. Does nothing unless active()."""
    if not active():
        return raw
    raw = raw.replace(REFUNDS_PARA_ANCHOR, REFUNDS_PARA_ANCHOR[:-4] + _b(REFUNDS_PARA_ADD) + b"</p>", 1)
    raw = raw.replace(REFUNDS_SECTION_ANCHOR, _b(refunds_section()) + REFUNDS_SECTION_ANCHOR, 1)
    raw = raw.replace(THANKS_ANCHOR, _b(thanks_paragraph()) + THANKS_ANCHOR, 1)
    return raw


def card_page(raw, ref=""):
    """The public card in index.html (after the #buy price card) and in more.html (in place of "coming soon")."""
    import monthly
    if not monthly.public_on():
        return raw
    card = _b(card_html(ref))
    raw = raw.replace(INDEX_ANCHOR, INDEX_ANCHOR + b"\n" + card, 1)
    return raw.replace(MORE_ANCHOR, card, 1)


def privacy_page(raw):
    """privacy.html, run after freemium.privacy_page so the monthly item is last in the list."""
    if not active():
        return raw
    from freemium import PRIVACY_ANCHOR
    i = raw.find(PRIVACY_ANCHOR)
    j = raw.find(b"</ul>", i) if i >= 0 else -1
    if j >= 0:
        raw = raw[:j] + _b(privacy_item()) + raw[j:]
    return raw.replace(PRIVACY_PARA_ANCHOR, PRIVACY_PARA_ANCHOR + _b(privacy_paragraph()), 1)
