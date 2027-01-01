"""Settings from the environment. Demo is the default: nothing is charged and nothing is posted."""
import os

import companies
import library
import timeshare

# Prices in US cents. They change only with Dvir's yes.
# `extra` is Lob's `extra_service` (spec 1.22.0, read 28 Dec 2026). Lob cost, no monthly fee: letter $1.066,
# certified +$6.95, certified with electronic return receipt +$9.86, plus 3% when Lob is paid by card.
SERVICES = {
    "certified_receipt": {"label": "USPS Certified Mail with Return Receipt", "extra": "certified_return_receipt",
                          "note": "Tracking number, and the signature of the person who received it"},
    "certified": {"label": "USPS Certified Mail", "extra": "certified", "note": "Tracking number: if they say it never came, it shows the day it was delivered"},
    "first_class": {"label": "USPS First-Class Mail", "extra": "", "note": "Regular letter, no tracking"},
}
# The name of our site at Google, for "Choose from Google Drive" (`drive.js`). Not a secret: every visitor's browser sees it, and Google takes it only from our address. Empty: no button.
DRIVE = "846180385554-b6hragkn7j048bpdr7u1ub5247hamt4u.apps.googleusercontent.com"
# Our own accounts: said to Google on the home page, and shown in the footer (Dvir, 1 Jan 2027: all three from today). SOCIAL_SHOWN can hide one.
SOCIAL = {"YouTube": "https://www.youtube.com/@letterheron", "Instagram": "https://www.instagram.com/letterheron/", "TikTok": "https://www.tiktok.com/@letter.heron"}
SOCIAL_SHOWN = tuple(SOCIAL)
VIEWS = "https://raw.githubusercontent.com/dvirbaumel8/domain-trading/post-views/views.csv"        # how often our posts were watched: public numbers, for `/stats`
PRICES = {"first_class": 395, "certified": 1195, "certified_receipt": 1495}      # one price list for every letter (Dvir, 1 Jan 2027: a ready letter cost up to $5 more until then)
REGULAR, PROOF, RECEIPT = ("first_class", "certified", "certified_receipt"), ("certified", "certified_receipt", "first_class"), ("certified_receipt", "certified")
ORDER = {       # what is on sale, and the first is the one chosen
    "upload": REGULAR, "any": REGULAR,
    "form": PROOF, "company": PROOF,      # an official form, a cancellation: proof first
    "timeshare": RECEIPT,                 # a date matters, so never without proof of mailing
}


def prices(kind):
    """A state that names certified mail with return receipt is sold only that way, and a company that names certified mail never without it (with return receipt, only that way). A company that says itself that regular mail is enough starts on it (`regular`; Dvir, 1 Jan 2027)."""
    if kind in library.LETTERS:
        regular = kind in library.REGULAR_FIRST or library.LETTERS[kind][0] in library.REGULAR_GROUPS
        return {s: PRICES[s] for s in (REGULAR if regular else PROOF)}
    company = companies.COMPANIES.get(kind.removeprefix("company-"), {})
    found = {s: PRICES[s] for s in (REGULAR if company.get("regular") else ORDER[kind.split("-")[0]])}
    proof = company.get("proof")
    if proof:
        return {s: cents for s, cents in found.items() if SERVICES[s]["extra"] and (proof is True or s == proof)}
    law = timeshare.LAWS.get(kind.removeprefix("timeshare-")) if kind.startswith("timeshare-") else None
    return {"certified_receipt": found["certified_receipt"]} if law and law.get("receipt") else found


INDEXNOW = "b6ad9e6d69c4dc912bd2ea66fb0703b6"     # not a secret: `/<this>.txt` shows it, so that Bing knows that the news about our pages comes from us (`quality/tell_bing.py`)
ABOUT = {"before": "A question before I send", "letter": "My letter or my payment", "went": "How it went with my letter", "erase": "Erase my letter sooner", "misuse": "A letter was sent in my name", "other": "Something else"}      # on the contact page
SEVERAL, MOST_ADDRESSES = ("any", "upload"), 5      # the same letter to more people in one payment, each at the full price (Dvir, 1 Jan 2027). Own words and own files only: a cancellation names one company and one membership
MESSAGE = 3000          # characters of a message to us
EXTRA_PAGE = 25     # each page of an uploaded file after the first. Lob: $0.101, and the same for the address page
STATS_SHA256 = "c795c1a054aa835f369619bae86eb5ad4e8176249df8fbb737eaae177a8a6c8e"      # of the password for /stats; empty: nobody gets in
LIVE_NEEDS = ("LETTERS_BASE_URL", "LETTERS_BRAND", "LETTERS_CONTACT", "PAYPAL_CLIENT_ID", "PAYPAL_SECRET", "LOB_API_KEY")


class ConfigError(Exception):
    pass


class Config:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.live = env.get("LETTERS_LIVE", "0") == "1"
        self.brand = env.get("LETTERS_BRAND", "Letter Desk")
        # What is on sale. "own": the customer's own file and own words. "plain": also the everyday letters of `library.PLAIN`. "all": everything.
        self.offer = env.get("LETTERS_OFFER", "plain" if self.live else "all")
        self.contact = env.get("LETTERS_CONTACT", "help@example.com")
        self.commit = env.get("GIT_SHA", "unknown")
        self.db = env.get("LETTERS_DB", "letters.sqlite3")
        self.insight_db = env.get("LETTERS_INSIGHT_DB") or (":memory:" if self.db == ":memory:" else os.path.join(os.path.dirname(self.db), "insight.sqlite3"))
        self.post_views = env.get("LETTERS_POST_VIEWS", VIEWS if self.live else "")
        self.stats_sha256 = env.get("LETTERS_STATS_SHA256", STATS_SHA256)
        self.base_url = env.get("LETTERS_BASE_URL", "http://127.0.0.1:8095").rstrip("/")
        self.paypal_id = env.get("PAYPAL_CLIENT_ID", "")
        self.paypal_secret = env.get("PAYPAL_SECRET", "")
        self.lob_key = env.get("LOB_API_KEY", "")
        self.convert_url = env.get("LETTERS_CONVERT_URL", "")                  # the Word helper (`convert.py`); empty: Word files are not offered
        self.drive = env.get("LETTERS_DRIVE", DRIVE)
        self.address_check = env.get("LETTERS_ADDRESS_CHECK", "0") == "1"      # ask the Census Bureau about the street (`addresses.py`)
        # The seller's legal name and street address, for a sender in California only (`pages.seller`). They live in the server's env file (`deploy/seller.sh`), never here, in a log or on /health.
        self.seller = (env.get("LETTERS_SELLER_NAME", "").strip(), env.get("LETTERS_SELLER_ADDRESS", "").strip())
        self.mail_key = env.get("RESEND_API_KEY", "")                          # email updates; without it a live site does not ask for an email
        self.mails = bool(self.mail_key) or not self.live
        # Demo only: PayPal's sandbox (play money), to try the whole payment before going live. The printer stays the demo one.
        self.sandbox = ("", "") if self.live else (env.get("PAYPAL_SANDBOX_CLIENT_ID", ""), env.get("PAYPAL_SANDBOX_SECRET", ""))
        # Each posted letter costs us money, so a runaway day stops here and waits for a person. Live: 5, set by Dvir on 30 Dec 2026 (after 20 and 1 the same day); `deploy/compose.yml` sets it on the server.
        # A demo letter costs nothing, so the demo default is higher and a day of checks is not blocked (work order 25, 29 Dec 2026).
        self.daily_letters = int(env.get("LETTERS_DAILY_CAP", "5" if self.live else "50"))
        self.hourly_drafts = int(env.get("LETTERS_HOURLY_DRAFTS", "600"))
        self.files_mb = int(env.get("LETTERS_FILES_MB", "2000"))        # room for customers' files; full means "try later"
        if any(self.seller) and not all(self.seller):
            raise ConfigError("LETTERS_SELLER_NAME and LETTERS_SELLER_ADDRESS go together")
        if self.offer not in ("own", "plain", "all"):
            raise ConfigError("LETTERS_OFFER is own, plain or all")
        if self.live:
            missing = [k for k in LIVE_NEEDS if not env.get(k)]
            if missing:
                raise ConfigError("live mode needs " + ", ".join(missing))
            if not self.base_url.startswith("https://"):
                raise ConfigError("live mode needs an https LETTERS_BASE_URL")
            if not self.lob_key.startswith("live_"):
                raise ConfigError("live mode needs a live printing key: a test key would take money and post nothing")
