"""The AI Visibility Check web server: landing site, form endpoints, webhooks and reports. Runs in production on the VM (deploy/GO-LIVE.md) and locally for previews.

python3 server.py [--port 8080] [--free-run]

POST /api/check   free self-check. Instant answer from data/markets/*.json when we
                  have that niche+city; else, with --free-run, a short free run
                  (Gemini search with an OpenAI fallback, one call, monthly spend caps) in the background; else the
                  request is just saved. Requests go to the private orders store (leads/).
                  Limits per client address: 5 checks an hour, 3 free jobs at once (429 beyond).
GET  /api/check/<id>  status of a background free run.
POST /api/intake  order intake -> orders store (private GitHub repo via ORDERS_REPO +
                  ORDERS_GITHUB_TOKEN; else a local folder that is never served).
POST /api/polar/webhook  Polar payment webhook (POLAR_WEBHOOK_SECRET) marks the order paid.
New orders, payments and failed runs alert: a GitHub issue in ORDERS_REPO (ids, status and product type only)
and/or ORDER_ALERT_WEBHOOK_URL. A background thread resumes lost runs and sweeps stuck orders every 10 minutes.
Only the files in PUBLIC_FILES / PUBLIC_DIRS are served. Nothing here sends email or spends money.
"""
import argparse, base64, ipaddress, queue, shutil, tempfile, datetime, hashlib, hmac, http.server, json, mimetypes, os, posixpath, re, sys, threading, time, urllib.parse, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
from aivis.parse import match_name          # noqa: E402
from aivis.niches import NICHES, get_niche  # noqa: E402
from aivis.order import US_STATES, US_ONLY_MSG, intake_website, FREE_MIN_ANSWERS, NAME_MIN, NAME_MAX, NAME_LENGTH_MSG
from aivis import names as names_mod
from aivis import free_caps             # noqa: E402
from aivis.uscities import is_us_place  # noqa: E402
from site_config import BUSINESS_ADDRESS, SUPPORT_EMAIL    # noqa: E402
import _libpath                             # noqa: E402,F401
import opslog                               # noqa: E402
import delivery                             # noqa: E402
import testmode                             # noqa: E402
import products                             # noqa: E402
import polar_adapter                        # noqa: E402
import ratelimit                            # noqa: E402
import agency                               # noqa: E402
import agent_connect                        # noqa: E402
import agency_web                           # noqa: E402
import discovery                            # noqa: E402
import refs                                 # noqa: E402
import track                                # noqa: E402
import attrib                               # noqa: E402
import funnel                               # noqa: E402
import cities                               # noqa: E402
import answer_index                         # noqa: E402
import crawler_check                        # noqa: E402
import monthly                              # noqa: E402
import monthly_copy                         # noqa: E402
import freemium                             # noqa: E402
import paid_only                            # noqa: E402
import legal_links                          # noqa: E402
import accuracy_purge                       # noqa: E402
import accuracy_copy                        # noqa: E402
import share                                # noqa: E402
import store_sqlite                         # noqa: E402
from aivis.accuracy.facts import validate_facts as accuracy_facts   # noqa: E402
from aivis.order import OrderError as _OrderError                   # noqa: E402
import html as _html

DATA = os.path.join(HERE, "data")
JOBS = {}
LOCK = threading.Lock()
FREE_RUN = False
MAX_BODY = 4096
MAX_HOOK_BODY = 65536
ACCURACY_MAX_BODY = 8192    # POST /api/intake-accuracy (R1, AVC_ACCURACY=1 only)
ACCURACY_FIELD_MAX = {"business_name": 120, "city": 80, "niche": 40, "street": 100, "zip": 10, "phone": 40, "email": 120,
                      "website": 200}
BAD_FORM_MSG = "Please send the form again."
BUSY_MSG = "Too many checks right now, try again in a few minutes."
FREE_PER_HOUR = 5           # free checks per client address per hour
FREE_CONCURRENT = 3         # free jobs running at once per client address
FREE_QUESTIONS = 1          # one structured call per free run
FAIL_MSG = "We could not get answers from the AI model right now. Please try again in a few minutes."
UNAVAILABLE_MSG = "The free check is temporarily unavailable. Please try again later."
DAILY_MSG = "We've reached today's free-check limit. Please try again tomorrow."
LIVE_KEYS = ("names", "suggestions", "citations")    # shown once to the visitor who asked, never stored
BYPASS_ENV = "AVC_TEST_BYPASS_TOKEN"
BYPASS_HEADER = "X-AVC-Test-Token"
BYPASS_MIN_LEN = 24
ROSTER_TTL = 4 * 3600       # seconds a fetched register list is reused
ROSTER_TIMEOUT = 8          # seconds per register request
ROSTER_CACHE = {}           # (niche, city) -> (time, entries)
ROSTER_OPENER = None        # tests inject a fake
JOB_KEEP_SECONDS = 3600     # finished JOBS entries are dropped after this
JOB_META = {}               # job id -> {"ip", "started", "finished"}; never sent to the browser
CHECK_LOG = {}              # client address -> start times of recent checks
PUBLIC_FILES = {"index.html", "more.html", "faq.html", "reserve.html", "privacy.html", "refunds.html", "sample-report.html",
                "sample-report.pdf", "terms.html", "thanks.html", "favicon.ico", "chrome-ext-privacy.html",
                "accuracy.html", "sample-accuracy.html", "sample-accuracy.pdf", "agency.html", "agency-terms.html", "agency-thanks.html"}
ACCURACY_FILES = {"accuracy.html", "sample-accuracy.html", "sample-accuracy.pdf"}   # R1: in PUBLIC_FILES, but served only with AVC_ACCURACY=1
AGENCY_FILES = {"agency.html", "agency-terms.html", "agency-thanks.html"}   # in PUBLIC_FILES, but served only with AIVIS_AGENCY=1
PUBLIC_DIRS = {"assets": {".css", ".js", ".png"}}   # direct children only, these extensions only
LOCAL_ORDERS = os.environ.get("ORDERS_LOCAL_DIR") or os.path.join(HERE, "..", "private-orders")


def run_dir():
    """Folder for files the server writes at run time (track.sqlite3, ref-hits.jsonl, free-checks/). AVC_RUN_DIR, else DATA.
    Read at call time, so a test that swaps DATA or the env moves the files too. Read-only data stays in DATA."""
    return os.environ.get("AVC_RUN_DIR") or DATA


def run_dir_writable():
    """True when run_dir() exists (or can be made) and a file can be created in it. Never raises."""
    d = run_dir()
    try:
        if not os.path.isdir(d):
            os.makedirs(d, exist_ok=True)
        return os.access(d, os.W_OK | os.X_OK)
    except Exception:
        return False


def check_run_dir():
    """One startup line, folder name only, when the run folder cannot be written."""
    if not run_dir_writable():
        folder = os.path.basename(run_dir().rstrip("/\\")) or "?"
        opslog.log("run_dir_not_writable", "error", folder=folder, message="run dir not writable: " + folder)


track.data_dir = lambda: run_dir()     # read at call time, so a test that swaps DATA moves the counts too


_REF_TAG = re.compile(rb'<script src="/?assets/ref\.js"></script>')
_PAY_HREF = re.compile(rb'(data-pay=")([A-Za-z0-9]{1,40})(" href=")[^"]*(")')
GO_REL = b' rel="nofollow noopener"'    # every /go/ link: crawlers and link checkers do not follow it (CR 13 Dec 2026)


PRIVACY_ANCHOR = b"<li><b>Free check:</b>"
PRIVACY_ITEM = ("<li><b>Usage counts:</b> when our usage counting is switched on, we count page views, free-check starts and "
                "completions, clicks on our buy buttons and paid orders, by campaign tag and by day. We use no cookies for this "
                "and store no IP address and no browser information in these counts. A tag in an email link is a random code "
                "that only we can link to the business it was sent to, and that tag is passed to Polar at checkout.</li>\n").encode()


PRIVACY_ATTRIB_SENTENCE = (" We count which website sent a visit and any utm tag in the link, as totals only; no address, "
                           "cookie or user agent is kept.").encode()


PRIVACY_ORIGIN_SENTENCE = (" To tell repeat visits apart we also keep a one-way code made from your IP address and the date; it "
                           "changes every day and the address itself is not kept.").encode()


def track_page(raw, ref=""):
    """AVC_TRACK=1 only: the beacon script next to ref.js, and each buy button points at the same-site /go/<key>
    (only keys the site shows right now), with ?ref=<ref> when the caller passes a valid, normalised ref (so the tag
    survives without JavaScript). With the flag off render_page never calls this."""
    tag = b'<script src="/assets/track.js" defer></script>'
    m = _REF_TAG.search(raw)
    raw = raw[:m.end()] + tag + raw[m.end():] if m else raw.replace(b"</body>", tag + b"</body>", 1)
    shown = products.visible_pay_links()
    i = raw.find(PRIVACY_ANCHOR)
    j = raw.find(b"</ul>", i) if i >= 0 else -1
    if j >= 0:                      # privacy.html: one more item at the end of "What we collect"
        item = PRIVACY_ITEM
        if track.origins_on():      # AVC_TRACK_INTERNAL=1 and a valid AVC_TRACK_ORIGIN_KEY: one more sentence
            item = item.replace(b"</li>\n", PRIVACY_ORIGIN_SENTENCE + b"</li>\n")
        if attrib.on():             # CR-dist-1, AVC_ATTRIB=1: one more sentence
            item = item.replace(b"</li>\n", PRIVACY_ATTRIB_SENTENCE + b"</li>\n")
        raw = raw[:j] + item + raw[j:]
    tail = b"?ref=" + urllib.parse.quote(ref, safe="").encode() if refs.clean_ref(ref) == ref and ref else b""
    return _PAY_HREF.sub(lambda m: m.group(0) if m.group(2).decode() not in shown
                         else m.group(1) + m.group(2) + m.group(3) + b"/go/" + m.group(2) + tail + m.group(4) + GO_REL, raw)


REFUND_SUBSTITUTE_GROUNDED = (b"we will not substitute a free-model or memory-only result and call it the paid report. "
                              b"We will either complete")
REFUND_SUBSTITUTE_MEMORY = (b"we will not substitute a free-model result, or a memory-only result for an assistant your "
                            b"report shows as web-search, and call it the paid report. In your report Gemini is shown as "
                            b"model-memory (no web search); that is how Gemini is delivered, not a substitute. "
                            b"We will either complete")


AGENCY_METHOD_TODAY = b"Fixed questions, repeats and 95% ranges, plus names"
AGENCY_METHOD_COST_CUT = b"Fixed questions, 95% ranges, and a re-ask when your client is named, plus names"


# The home captions and the sample header say how today's paid reports ask Gemini. The files carry the live (memory)
# wording; when AIVIS_GEMINI_MODE is not memory (grounded, the default) the render says all three search the web.
GEMINI_TODAY_MEMORY = (b"today's paid reports ask Gemini from the model's own knowledge, without web search",
                       b"Today&#x27;s paid reports ask ChatGPT and Claude with web search and Gemini from the model&#x27;s own "
                       b"knowledge, without web search.")
GEMINI_TODAY_GROUNDED = (b"today's paid reports also ask all 3 with web search",
                         b"Today&#x27;s paid reports also ask ChatGPT, Gemini and Claude with web search.")


THANKS_EMAIL_ANCHOR = b"Your AI Visibility Check report appears on a private page within 2 business days after payment and completed intake."
TERMS_MONTHLY = b"The monthly plan renews until you cancel by email."


def terms_monthly_on():
    """C3's text for the terms (flag on, no stamp), built from the one cancel function."""
    return (b"The monthly plan renews each month until you cancel. You can " + monthly.cancel_words().encode()
            + b"; cancelling stops the next payment and the current month's report stays.")


_NO_MAIL_LINK = re.compile(rb"""<a [^>]*href=(["'])mailto:\{\{SUPPORT_EMAIL\}\}[^"']*\1[^>]*>(.*?)</a>""", re.S)
_NO_ADDRESS = re.compile(rb' \xc2\xb7 <span class="addr">\{\{BUSINESS_ADDRESS\}\}</span>')


def render_page(raw, origin="", counted=True, ref=""):
    """Fill the {{BUSINESS_ADDRESS}} token (and the discovery tokens) of an HTML page; add-on buttons follow products.addons_checkout_on (off).
    `ref` (a normalised ref of this request, AVC_TRACK=1 only) goes on the /go/ buy links; only uncached pages pass one."""
    raw = monthly_copy.card_page(raw, ref if refs.clean_ref(ref) == ref and ref and track.enabled() else "")
    raw = discovery.fill_tokens(raw, origin)
    if delivery.buyer_email_on():       # C7 on: thanks.html also says the ready email is sent (the file keeps the flag-off words)
        raw = raw.replace(THANKS_EMAIL_ANCHOR, THANKS_EMAIL_ANCHOR + b" When it is ready we also email you the link and the PDF.")
    if monthly_copy.TERMS_SERVICE_ANCHOR in raw or TERMS_MONTHLY in raw:   # terms.html (a stray fix-pack sentence goes in every state)
        raw = monthly_copy.terms_page(raw, terms_monthly_on() if products.monthly_on() else b"", TERMS_MONTHLY)
    raw = monthly_copy.swap(raw)        # AVC_MONTHLY=1 and a valid AIVIS_MONTHLY_EFFECTIVE: refunds and thanks wording
    if discovery.memory_mode():     # AIVIS_GEMINI_MODE=memory only: refunds.html says how Gemini is delivered
        raw = raw.replace(REFUND_SUBSTITUTE_GROUNDED, REFUND_SUBSTITUTE_MEMORY)
    else:                           # grounded (default): no page may say Gemini answers without web search
        for mem, grounded in zip(GEMINI_TODAY_MEMORY, GEMINI_TODAY_GROUNDED):
            raw = raw.replace(mem, grounded)
    raw = discovery.muse_words(raw)     # AIVIS_MUSE=1 only
    if products.agency_on():        # AIVIS_AGENCY=1 only: "For agencies" links and the pack sentences in terms, privacy and refunds
        raw = agency_web.links_page(raw)
        if discovery.cost_cut_mode():   # AIVIS_ROUNDS / AIVIS_PROMPTS changed: the agency page no longer promises repeats
            raw = raw.replace(AGENCY_METHOD_TODAY, AGENCY_METHOD_COST_CUT)
    if SUPPORT_EMAIL:
        raw = raw.replace(b"{{SUPPORT_EMAIL}}", _html.escape(SUPPORT_EMAIL).encode())
    else:       # AVC_SUPPORT_EMAIL unset: mail links become plain text, the address becomes a neutral line
        raw = _NO_MAIL_LINK.sub(rb"\2", raw).replace(b"{{SUPPORT_EMAIL}}", b"via the support form")
    if BUSINESS_ADDRESS:
        raw = raw.replace(b"{{BUSINESS_ADDRESS}}", _html.escape(BUSINESS_ADDRESS).encode())
    else:
        raw = _NO_ADDRESS.sub(b"", raw).replace(b"{{BUSINESS_ADDRESS}}", b"")
    if counted and track.enabled():
        raw = track_page(raw, ref)
    if freemium.on():               # AVC_FREEMIUM_UI=1: the email-gate item on privacy.html
        raw = freemium.privacy_page(raw)
    raw = monthly_copy.privacy_page(raw)    # after the free-check and email-gate items: the monthly item is last
    raw = share.legal_page(raw)             # CR-dist-2, AVC_SHARE=1 only: the public-link item and terms paragraph
    raw = accuracy_copy.render(raw)         # AVC_ACCURACY=1 only: the R1 page tokens and refund, terms and privacy wording
    raw = agent_connect.page(raw)           # AVC_AGENT_CONNECT=1 only: the script that offers our tools to an assistant
    raw = paid_only.page(raw)               # last of the content steps: nothing free is offered (AVC_FREE_CHECK=1 brings it back)
    if testmode.on():               # the test host: a TEST strip and noindex on every page
        return testmode.test_page(raw)
    return preview_page(raw) if discovery.preview_on() else raw


PREVIEW_STRIP = ('<div class="preview-strip" role="note">PREVIEW \u2014 not the live site. '
                 'Checkout buttons are real: do not pay.</div>').encode()
PREVIEW_META = b'<meta name="robots" content="noindex, nofollow">'


def preview_page(raw):
    """AIVIS_PREVIEW=1 only: a thin strip at the top of the body and noindex, nofollow in the head."""
    raw = re.sub(rb"(<body[^>]*>)", lambda m: m.group(1) + PREVIEW_STRIP, raw, count=1)
    return raw.replace(b"</head>", PREVIEW_META + b"</head>", 1)


def config_js():
    """The served assets/config.js, generated: add-on checkout URLs never (products.addons_checkout_on)."""
    links = products.visible_pay_links()
    if track.enabled():             # AVC_TRACK=1: every checkout link is the same-site /go/<key>
        links = {k: "/go/" + k for k in links}
    cfg = {"brand": "AI Visibility Check", **links, "contactEmail": SUPPORT_EMAIL, "apiBase": ""}
    return ("window.AIVIS_CONFIG = " + json.dumps(cfg, indent=2) + ";\n").encode()


def clock():
    return time.time()      # tests replace this


def client_ip(headers, peer):
    """The client address. Forwarded headers are client-controlled unless a trusted proxy added them, so:
    AVC_TRUSTED_PROXY_HOPS (default 1) is the number of proxies in front of this server; the address is the entry
    that many places from the RIGHT of X-Forwarded-For (1 = the one the nearest proxy added). 0 = the socket address.
    CF-Connecting-IP is used only with AVC_TRUST_CF=1 (the server is reachable only through Cloudflare).
    Anything missing or invalid falls back to the socket address."""
    def valid(v):
        try:
            return str(ipaddress.ip_address(str(v).strip()))
        except ValueError:
            return None
    h = headers or {}
    if os.environ.get("AVC_TRUST_CF") == "1":
        ip = valid(h.get("CF-Connecting-IP") or "")
        if ip:
            return ip
    try:
        hops = int(os.environ.get("AVC_TRUSTED_PROXY_HOPS", "1").strip())
    except ValueError:
        hops = 1
    parts = [p for p in str(h.get("X-Forwarded-For") or "").split(",")]
    if hops >= 1 and len(parts) >= hops:
        ip = valid(parts[-hops])
        if ip:
            return ip
    return str(peer)


# ---- unauthenticated token routes (/r/, /status/, /free/, /sub/): each lookup is a GitHub read, so they are limited
TOKEN_ROUTE_PER_MINUTE = 30        # requests a minute per client address across these routes
UNKNOWN_TTL = 600                  # seconds an unknown token is remembered (a repeat costs no read)
UNKNOWN_MAX = 2000
_TOKEN_HITS, _UNKNOWN, _TOKEN_LOCK = {}, {}, threading.Lock()


def token_route_limited(ip):
    """True when this address has used its requests for the minute on the token routes (counts this request)."""
    t = time.monotonic()
    with _TOKEN_LOCK:
        if len(_TOKEN_HITS) > 5000:
            for k in [k for k, v in _TOKEN_HITS.items() if not v or t - v[-1] >= 60]:
                del _TOKEN_HITS[k]
            if len(_TOKEN_HITS) > 5000:
                _TOKEN_HITS.clear()
        hits = [x for x in _TOKEN_HITS.get(ip, []) if t - x < 60]
        limited = len(hits) >= TOKEN_ROUTE_PER_MINUTE
        if not limited:
            hits.append(t)
        _TOKEN_HITS[ip] = hits
        return limited


def _unknown_key(kind, token):
    return hashlib.sha256(f"{kind}|{token}".encode()).hexdigest()[:24]


def is_unknown(kind, token):
    k, t = _unknown_key(kind, token), time.monotonic()
    with _TOKEN_LOCK:
        seen = _UNKNOWN.get(k)
        if seen is None:
            return False
        if t - seen > UNKNOWN_TTL:
            del _UNKNOWN[k]
            return False
        return True


def remember_unknown(kind, token):
    t = time.monotonic()
    with _TOKEN_LOCK:
        if len(_UNKNOWN) >= UNKNOWN_MAX:
            for k in [k for k, v in _UNKNOWN.items() if t - v > UNKNOWN_TTL]:
                del _UNKNOWN[k]
            for k in sorted(_UNKNOWN, key=_UNKNOWN.get)[:max(0, len(_UNKNOWN) - UNKNOWN_MAX + 1)]:
                del _UNKNOWN[k]
        _UNKNOWN[_unknown_key(kind, token)] = t


def reset_token_limits():
    with _TOKEN_LOCK:
        _TOKEN_HITS.clear(); _UNKNOWN.clear()


def free_id(job_id):
    """The id of a new free report: the whole job uuid (32 hex). Older reports keep their 8-hex ids."""
    return "FREE-" + str(job_id).replace("-", "")[:32]


track.client_ip = client_ip            # the origin hash is made over this same address
attrib.path_ok = lambda p: beacon_path_ok(p)   # noqa: E731  CR-dist-1: a landing path is one the beacon may count


def prune_jobs(t=None):
    """Drop finished JOBS entries (and their metadata) older than JOB_KEEP_SECONDS, and old check times."""
    t = clock() if t is None else t
    with LOCK:
        for j, m in list(JOB_META.items()):
            if m.get("finished") and t - m["finished"] > JOB_KEEP_SECONDS:
                JOB_META.pop(j, None); JOBS.pop(j, None)
        for j in list(JOBS):
            if j not in JOB_META and JOBS[j].get("status") != "running":
                JOBS.pop(j, None)       # no record of when it ended: do not keep it forever
        for ip, ts in list(CHECK_LOG.items()):
            ts[:] = [x for x in ts if t - x < 3600]
            if not ts:
                CHECK_LOG.pop(ip, None)
        alive = set(JOBS)
    freemium.prune(t)       # the held gated parts go with their jobs
    share.prune(alive)      # CR-dist-2: so do the shareable fields


def bypass_ok(headers):
    """True only when the test token is configured (24+ characters) and the request header matches it.
    Header only (never form or query); compared in constant time. Off when the env var is unset or short."""
    tok = os.environ.get(BYPASS_ENV, "")
    if len(tok) < BYPASS_MIN_LEN:
        return False
    got = str((headers or {}).get(BYPASS_HEADER) or "")
    return hmac.compare_digest(got.encode("utf-8"), tok.encode("utf-8"))


def admit_check(ip, free_run):
    """True and the check is counted, or False when this address is over its limits."""
    t = clock()
    prune_jobs(t)
    with LOCK:
        if len(CHECK_LOG.get(ip, [])) >= FREE_PER_HOUR:
            return False
        if free_run and sum(1 for j, m in JOB_META.items()
                            if m.get("ip") == ip and not m.get("finished") and JOBS.get(j, {}).get("status") == "running") >= FREE_CONCURRENT:
            return False
        CHECK_LOG.setdefault(ip, []).append(t)
        return True


def job_alive(job_id):
    """A running job, or a finished one whose teaser is still held in memory."""
    with LOCK:
        st = JOBS.get(job_id, {}).get("status")
    return st == "running" or (st == "done" and freemium.take(job_id, clock()) is not None)


def finish_job(job_id, result):
    with LOCK:
        JOBS[job_id] = result
        JOB_META.setdefault(job_id, {})["finished"] = clock()


def http_call(req, timeout=15):
    """The only network entry point (tests replace it). Returns (status, body bytes)."""
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def normalize_path(raw):
    """Decode (repeatedly), unify separators and case, resolve dots. Returns None for unsafe input."""
    p = urllib.parse.urlsplit(raw).path
    for _ in range(6):
        d = urllib.parse.unquote(p)
        if d == p:
            break
        p = d
    else:
        return None
    if "\x00" in p:
        return None
    p = p.replace("\\", "/").lower()
    p = posixpath.normpath("/" + p).lstrip("/")
    return p


def public_file(raw):
    """Absolute path of an allow-listed public file for this request path, else None."""
    p = normalize_path(raw)
    if p is None:
        return None
    if p == "":
        p = "index.html"
    if p == "reserve":
        p = "reserve.html"
    if p == "agency-thanks":            # the pack checkout success URL has no extension; this one page only
        p = "agency-thanks.html"
    if p in ACCURACY_FILES and not products.accuracy_on():      # off: the 404 of any unknown path
        return None
    if p in AGENCY_FILES and not products.agency_on():          # off: the 404 of any unknown path
        return None
    if p in PUBLIC_FILES:
        return os.path.join(HERE, p)
    d, _, name = p.rpartition("/")
    if d in PUBLIC_DIRS and name and not name.startswith(".") and os.path.splitext(name)[1] in PUBLIC_DIRS[d]:
        f = os.path.join(HERE, d, name)
        if os.path.isfile(f):
            return f
    return None


def beacon_path_ok(p):
    """The public path of a page the beacon may count: the public HTML files plus /for/<trade>, /city, /city/<slug>
    and /ai-answers/<slug>, from the same lists the routes use. Never a private page or /agency-thanks."""
    if not isinstance(p, str) or not 1 <= len(p) <= 80:
        return False
    if crawler_check.beacon_path(p):        # the free crawler check page and its result, only while its switch is on
        return True
    if p in ("/", "/reserve"):
        return True
    m = re.fullmatch(r"/([a-z0-9-]+\.html)", p)
    if m:
        name = m.group(1)
        if name in ("index.html", "agency-thanks.html") or name not in PUBLIC_FILES:
            return False
        if name in ACCURACY_FILES and not products.accuracy_on():
            return False
        return products.agency_on() or name not in AGENCY_FILES
    m = re.fullmatch(r"/for/([a-z0-9-]{1,80})", p)
    if m:
        return discovery.trade_by_slug(m.group(1)) is not None
    if p == "/city":
        return bool(cities.load_markets())
    m = re.fullmatch(r"/city/([a-z0-9-]{1,80})", p)
    if m:
        return m.group(1) in cities.load_markets()
    m = re.fullmatch(r"/ai-answers/([a-z0-9-]{1,80})", p)
    return bool(m) and m.group(1) in answer_index.load_pages()


RESERVE_PER_HOUR = 5
RESERVE_ID = re.compile(r"\d{8}-[0-9a-f]{32}")
RESERVE_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s.]+")
RESERVE_OK ="Reserved. Nothing was charged. We'll email you before anything starts."


def reserve_check(d):
    """-> (clean fields, {field: message}). Every limit is checked after trimming."""
    err, out = {}, {}
    agency_name = d.get("agency")
    agency_name = agency_name.strip() if isinstance(agency_name, str) else ""
    if not 2 <= len(agency_name) <= 120:
        err["agency"] = "Enter your agency name (2 to 120 characters)."
    out["agency"] = agency_name
    email = d.get("email")
    email = email.strip() if isinstance(email, str) else ""
    if not email or len(email) > 254 or not RESERVE_EMAIL.fullmatch(email) or re.search(r"[\x00-\x1f\x7f]", email):
        err["email"] = "Enter a valid work email address."
    out["email"] = email.lower()
    c = d.get("clients")
    if isinstance(c, str) and re.fullmatch(r"\s*[0-9]{1,6}\s*", c):
        c = int(c)
    if isinstance(c, bool) or not isinstance(c, int) or not 1 <= c <= 1000:
        err["clients"] = "Enter a whole number of clients from 1 to 1000."
        c = 0
    out["clients"] = c
    note = d.get("note")
    note = note.strip() if isinstance(note, str) else ""
    if len(note) > 1000:
        err["note"] = "Keep the note under 1000 characters."
    out["note"] = note
    return out, err


def reserve_admin(headers, peer=""):
    """None when the operator token is accepted; else (status, message). 404 while the feature is off."""
    want = os.environ.get("RESERVE_ADMIN_TOKEN", "")
    if len(want) < 24:
        return 404, "not found"
    ip = client_ip(headers, peer)
    if ratelimit.limited("badtoken", ip, ratelimit.BAD_TOKEN_PER_MINUTE):
        return 429, "Too many attempts, try again in a minute."
    h = headers.get("Authorization") or ""
    got = h[7:].strip() if h.lower().startswith("bearer ") else ""
    if not got or not hmac.compare_digest(got.encode(), want.encode()):
        ratelimit.note("badtoken", ip)
        return 401, "unauthorized"
    return None


def reservation_list(store):
    out = []
    for p in store.list_prefix("reservations/"):
        o = store.get(p)[0]
        if isinstance(o, dict):
            out.append(o)
    return sorted(out, key=lambda o: (str(o.get("at", "")), str(o.get("id", ""))), reverse=True)



def _write_sleep(sec):
    """Short wait between store write attempts, with jitter. Tests replace it."""
    import random
    time.sleep(sec + random.random() * 0.2)


class GithubStore:
    """Private order storage. GitHub contents API when configured, else a local folder."""
    kind = property(lambda self: "remote" if self.remote else "local")

    def __init__(self):
        self.repo = os.environ.get("ORDERS_REPO", "").strip()
        self.token = os.environ.get("ORDERS_GITHUB_TOKEN", "").strip()
        self.remote = bool(self.repo and self.token)

    def _url(self, path):
        return f"https://api.github.com/repos/{self.repo}/contents/{urllib.parse.quote(path)}"

    def _hdr(self):
        return {"Authorization": "Bearer " + self.token, "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "aivis-orders"}

    def get(self, path):
        """-> (obj, sha) or (None, None)."""
        store_sqlite.check_path(path)
        if not self.remote:
            f = os.path.join(LOCAL_ORDERS, path)
            if not os.path.isfile(f):
                return None, None
            with open(f, encoding="utf-8") as fh:
                return json.load(fh), None
        st, body = http_call(urllib.request.Request(self._url(path), headers=self._hdr()))
        if st == 404:
            return None, None
        if st != 200:
            raise RuntimeError(f"orders store read failed ({st})")
        j = json.loads(body)
        return json.loads(base64.b64decode(j["content"])), j["sha"]

    def put(self, path, obj, overwrite=False):
        """Create (or replace if overwrite). Returns False if it exists and overwrite is False."""
        store_sqlite.check_path(path)
        if not self.remote:
            f = os.path.join(LOCAL_ORDERS, path)
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with LOCK:
                if os.path.exists(f) and not overwrite:
                    return False
                tmp = f"{f}.{uuid.uuid4().hex}.tmp"     # readers never see a half-written file
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(obj, fh, indent=1)
                os.replace(tmp, f)
            return True
        return self._remote_write(path, json.dumps(obj, indent=1).encode(), overwrite, json_get=True)

    SKIP = delivery.SKIP               # what an update function returns to leave the file as it is
    _PATH_LOCKS, _PATH_LOCKS_GUARD = {}, threading.Lock()

    def update(self, path, fn, retries=5):
        """Read-modify-write of one JSON file that does not lose a concurrent change. `fn(obj)` gets the stored object
        (None when the file is missing), changes it in place or returns a new one, or returns Store.SKIP to write nothing;
        it may run more than once, so keep side effects (alerts, mail) outside it. -> the object written (SKIP: None).
        Remote: the write carries the sha that was read; a conflict re-reads and runs fn again, up to `retries` times.
        Local: one lock per path."""
        store_sqlite.check_path(path)
        if not self.remote:
            with self._PATH_LOCKS_GUARD:
                lock = self._PATH_LOCKS.setdefault(path, threading.RLock())
            with lock:
                obj, _ = self.get(path)
                new = fn(obj)
                if new is Store.SKIP:
                    return None
                new = obj if new is None else new
                self.put(path, new, overwrite=True)
                return new
        for _ in range(max(1, retries)):
            obj, sha = self.get(path)
            new = fn(obj)
            if new is Store.SKIP:
                return None
            new = obj if new is None else new
            if self._remote_write(path, json.dumps(new, indent=1).encode(), True, True, sha=sha, strict=True) is True:
                return new
        raise RuntimeError("orders store update kept conflicting")

    WRITE_WAITS = (0.3, 0.6, 1.2)      # seconds between the 4 attempts of a remote write, plus jitter

    def _remote_write(self, path, raw, overwrite, json_get, sha=None, strict=False):
        """PUT to the contents API. 409 and 422 (an overwrite only), 429 and 5xx are retried up to 4 attempts, the file's sha
        re-read before each overwrite attempt. A create-only write that meets 409/422 returns False. The error keeps the status.
        strict (Store.update): the caller's own `sha` is sent and never re-read; a 409/422 returns "conflict" so the caller re-reads."""
        payload = {"message": "order data", "content": base64.b64encode(raw).decode()}
        st = 0
        for attempt in range(len(self.WRITE_WAITS) + 1):
            if attempt:
                _write_sleep(self.WRITE_WAITS[attempt - 1])
            body = dict(payload)
            if strict:
                if sha:
                    body["sha"] = sha
            elif overwrite:
                try:
                    _, sha = self.get(path) if json_get else self.get_raw(path)
                except Exception:
                    sha = None
                    st = 0
                    continue
                if sha:
                    body["sha"] = sha
            st, _ = http_call(urllib.request.Request(self._url(path), data=json.dumps(body).encode(), method="PUT",
                                                     headers={**self._hdr(), "Content-Type": "application/json"}))
            if st in (200, 201):
                return True
            if st in (409, 422) and strict:
                return "conflict"
            if st in (409, 422) and not overwrite:
                return False
            if not (st in (409, 422, 429) or 500 <= st < 600):
                break
        raise RuntimeError(f"orders store write failed ({st})")

    def delete(self, path):
        """Remove one file. True if it existed and is gone, False if there was nothing to remove."""
        store_sqlite.check_path(path)
        if not self.remote:
            f = os.path.join(LOCAL_ORDERS, path)
            with LOCK:
                if not os.path.isfile(f):
                    return False
                os.remove(f)
            return True
        _, sha = self.get_raw(path)
        if not sha:
            return False
        req = urllib.request.Request(self._url(path), data=json.dumps({"message": "order data", "sha": sha}).encode(),
                                     method="DELETE", headers={**self._hdr(), "Content-Type": "application/json"})
        st, _ = http_call(req)
        if st == 200:
            return True
        if st == 404:
            return False
        raise RuntimeError(f"orders store delete failed ({st})")

    def list_prefix(self, prefix):
        """Paths of the files directly under a folder prefix like 'orders/' (paginated for the remote store)."""
        folder = prefix.strip("/")
        if not self.remote:
            d = os.path.join(LOCAL_ORDERS, folder)
            return [f"{folder}/{n}" for n in sorted(os.listdir(d))
                    if os.path.isfile(os.path.join(d, n)) and not n.endswith(".tmp")] if os.path.isdir(d) else []
        out, seen, page = [], set(), 1
        while True:
            st, body = http_call(urllib.request.Request(f"{self._url(folder)}?per_page=100&page={page}", headers=self._hdr()))
            if st == 404:
                break
            if st != 200:
                raise RuntimeError(f"orders store list failed ({st})")
            rows = [r for r in json.loads(body) if isinstance(r, dict) and r.get("type") == "file"]
            new = [r["path"] for r in rows if r["path"] not in seen]
            if not new:
                break               # an empty page, or an API that ignores paging and repeats itself
            seen.update(new); out += new
            if len(rows) < 100:
                break
            page += 1
        return out

    def put_text(self, path, text):
        """Store a text file (report.html etc.), replacing any older copy."""
        store_sqlite.check_path(path)
        if not self.remote:
            f = os.path.join(LOCAL_ORDERS, path)
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with LOCK, open(f, "w", encoding="utf-8") as fh:
                fh.write(text)
            return
        self._remote_write(path, text.encode(), True, json_get=False)

    def get_raw(self, path):
        """-> (text, sha) or (None, None)."""
        store_sqlite.check_path(path)
        if not self.remote:
            f = os.path.join(LOCAL_ORDERS, path)
            if not os.path.isfile(f):
                return None, None
            with open(f, encoding="utf-8") as fh:
                return fh.read(), None
        st, body = http_call(urllib.request.Request(self._url(path), headers=self._hdr()))
        if st == 404:
            return None, None
        if st != 200:
            raise RuntimeError(f"orders store read failed ({st})")
        j = json.loads(body)
        return base64.b64decode(j["content"]).decode("utf-8"), j["sha"]

    def get_text(self, path):
        return self.get_raw(path)[0]

    def list_open(self, prefix):
        """-> [(path, obj)] of the open records under a folder (store_sqlite.is_open), sorted by path. Reads every file;
        the SQLite store answers the same from its index."""
        folder = prefix.strip("/")
        out = []
        for p in self.list_prefix(folder + "/"):
            o = self.get(p)[0]
            if store_sqlite.is_open(folder, o):
                out.append((p, o))
        return out


class Store(GithubStore):
    """What every caller builds with Store(): the SQLite store when AVC_STORE=sqlite, else GithubStore (GitHub contents API,
    or the local folder without ORDERS_REPO). AVC_STORE unset or github: no change."""
    def __new__(cls, *a, **k):
        if cls is Store:
            mode = os.environ.get("AVC_STORE", "").strip().lower()
            if mode == "sqlite":
                return store_sqlite.SqliteStore()
            if mode not in ("", "github"):
                raise RuntimeError("AVC_STORE must be github or sqlite")
        return super().__new__(cls)


def freeze_on():
    """AVC_FREEZE=1: maintenance window of the storage cutover. Intake and webhooks answer 503 + Retry-After, nothing is resumed."""
    return os.environ.get("AVC_FREEZE", "").strip() == "1"


def frozen_json(handler):
    """Answer a frozen route (503, Retry-After: 60). Polar retries a 503 webhook."""
    handler._json(503, {"error": "Temporarily down for maintenance, try again in a minute."}, no_store=True,
                  extra=(("Retry-After", "60"),))


def redact(text):
    """Webhook/log text never carries an email address or a link."""
    return re.sub(r"https?://\S+", "[link]", re.sub(r"[^\s@]+@[^\s@]+", "[email]", str(text)))


def alert(text):
    """The one operator alert: an opslog line at level "alert", then the ORDER_ALERT_WEBHOOK_URL post when it is set (the body is unchanged)."""
    text = redact(text)
    url = os.environ.get("ORDER_ALERT_WEBHOOK_URL", "").strip()

    def post(t):
        req = urllib.request.Request(url, data=json.dumps({"text": t, "content": t}).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "User-Agent": "aivis-alert"})
        st, _ = http_call(req)
        return 200 <= st < 300
    return bool(opslog.alert("operator_alert", text, sender=post if url else None, webhook=bool(url)))


ALERT_LOCK = threading.RLock()
ALERT_TITLES = {"free_check": "free check degraded", "free_cap": "free check monthly cap reached", "new": "new order", "failed": "failed run", "blocked": "blocked run", "stuck": "stuck order",
                "overdue": "overdue manual order", "unmatched": "unmatched payment", "held": "held payment",
                "unknown_product": "unknown product payment", "reservation": "new reservation", "webhook_failed": "webhook event failed",
                "email_failed": "ready email not sent", "refunded": "order refunded"}


# CR-avc-redesign-analytics-v1 M18: the real-error alerts that no bot filter, traffic rule or dedupe change may silence
# (tests/test_alert_never_mute.py). Bot filtering applies to traffic counts only; 404s and crawler bursts never alert.
NEVER_MUTE_EVENTS = ("webhook_failed", "unmatched", "held", "unknown_product", "failed", "blocked", "stuck", "overdue",
                     "email_failed", "free_cap")                     # notify_event kinds
NEVER_MUTE_OPSLOG = ("order_held", "order_pilot_failed", "order_spend_cap_partial", "order_spend_cap_stopped",
                     "free_cap_reached", "free_daily_cap_reached")   # opslog.alert events of the engine
NEVER_MUTE_TEXTS = ("[AVC] database backup failed", "[AVC] database backup is older than 13 hours")   # backup_step / backup_db
# Named in the M18 list but with no alert in the code today (logged only, never silenced by a filter either): a Polar
# webhook 401 (bad signature, `handle_polar`), and a 5xx on /api/intake, /api/polar/webhook, /go/ or a report page
# (opslog `request_error`, level error). Adding an alert for them is a separate change.
ALERT_GAPS = ("webhook_401", "5xx_api_intake", "5xx_polar_webhook", "5xx_go", "5xx_report_page")


def github_alert_token():
    return (os.environ.get("ALERT_GITHUB_TOKEN") or os.environ.get("ORDERS_GITHUB_TOKEN") or "").strip()


def github_alerts_on():
    return bool(os.environ.get("ORDERS_REPO", "").strip() and github_alert_token())


def alerts_configured():
    return github_alerts_on() or bool(os.environ.get("ORDER_ALERT_WEBHOOK_URL", "").strip())


def alert_text(kind, oid="", status="", ptype="", ref="", detail=""):
    """-> (title, body). Only the internal order id, the status, the product type and (for a payment with
    no order) the opaque Polar order id and a reason code. Every value is checked against a fixed shape."""
    oid = oid if re.fullmatch(r"(ORD-\d{6}-[a-f0-9]{6}|MAN-[a-f0-9]{12}|\d{8}-[0-9a-f]{32})", oid or "") else ""
    if kind == "reservation":       # the id and the kind only: never the email or the agency name
        return f"[AVC] new reservation {oid}".strip(), "\n".join([f"Reservation: {oid}", "Reason: reservation"])
    ptype = ptype if ptype in products.known_types() or ptype == "agency_bundle" else "unknown"
    status = re.sub(r"[^a-z_ ]", "", str(status or "").lower())[:30]
    ref = clean_ref(ref)
    what = ALERT_TITLES.get(kind, "alert")
    subject = oid or ref
    title = f"[AVC] {what} {subject} ({ptype})".replace("  ", " ")
    if kind == "free_check":
        title = f"[AVC] {what}"
    if kind == "free_cap":
        title = f"[AVC] {what} ({ref.replace('free-cap-', '')})"
        detail = detail if re.fullmatch(r"[A-Za-z0-9 .;$:=-]{0,100}", detail or "") else ""
        return title, "\n".join(["Reason: cap_reached"] + ([detail] if detail else []))
    if kind == "free_check":
        return title, "\n".join(([f"Status: {status}"] if status else []) + [f"Reason: {kind}"])
    lines = [f"Order: {oid}"] if oid else [f"Payment (opaque id): {ref}"]
    lines += ([f"Status: {status}"] if status else []) + [f"Product type: {ptype}", f"Reason: {kind}"]
    if kind == "failed" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", detail or ""):
        lines.append(f"Refund task: open, due by {detail}")
    return title, "\n".join(lines)


def send_github_issue(title, body):
    url = f"https://api.github.com/repos/{os.environ['ORDERS_REPO'].strip()}/issues"
    hdr = {"Authorization": "Bearer " + github_alert_token(), "Accept": "application/vnd.github+json",
           "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "aivis-orders", "Content-Type": "application/json"}
    for labels in (["avc-alert"], None):         # a missing label never blocks the alert
        payload = {"title": title, "body": body, **({"labels": labels} if labels else {})}
        st, _ = http_call(urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST", headers=hdr))
        if st in (200, 201):
            return True
        if st != 422 or not labels:
            return False
    return False


def notify_event(kind, oid="", status="", ptype="", ref="", unique="", webhook=False, detail=""):
    """One alert per event: the dedupe key (id + kind [+ window]) is stored create-only, so replays, resumes and
    sweeps never open a second issue. A failed GitHub call is logged by type, kept as pending and retried by the
    next sweep. Never raises."""
    try:
        title, body = alert_text(kind, oid, status, ptype, ref, detail)
        key = clean_ref("-".join(x for x in (oid or ref, kind, unique) if x), 120)
        if not key:
            return False
        store = Store()
        with ALERT_LOCK:
            rec = {"sent": False, "title": title, "body": body}
            first = store.put(f"alerts/{key}.json", rec)
            if not first:
                rec = store.get(f"alerts/{key}.json")[0] or rec
                if rec.get("sent"):
                    return False
            if first and webhook:
                alert(title + " | " + body.replace("\n", " | "))
            return deliver_alert(store, key, rec)
    except Exception as e:
        opslog.log("alert_event_failed", "error", error=type(e).__name__, message="alert event failed: " + type(e).__name__)
        return False


def deliver_alert(store, key, rec):
    if not github_alerts_on():
        return False
    try:
        ok = send_github_issue(rec["title"], rec["body"])
    except Exception as e:
        opslog.log("alert_github_failed", "error", error=type(e).__name__, message="alert github failed: " + type(e).__name__)
        ok = False
    if ok:
        store.put(f"alerts/{key}.json", {**rec, "sent": True}, overwrite=True)
    return ok


def retry_pending_alerts(store):
    if not github_alerts_on():
        return
    with ALERT_LOCK:
        for path in store.list_prefix("alerts/"):
            rec = store.get(path)[0]
            if isinstance(rec, dict) and rec.get("sent") is False and rec.get("title"):
                deliver_alert(store, path[len("alerts/"):-len(".json")], rec)


delivery.EVENT = notify_event
testmode.install(lambda text: alert(text))     # MAILER is the test transport; it sends nothing while test mode is off
delivery.CHANNEL = alerts_configured
agency.install(lambda text: alert(text))
monthly.bind(sys.modules[__name__], lambda text: alert(text))
monthly.install(lambda text: alert(text))     # chained in front of the agency pair; answers "" for any other order


def email_key(email):
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()[:32]


verify_polar = polar_adapter.verify      # the signature check lives in the one Polar adapter file


def mark_paid(store, oid, ref):
    found = []

    def mark(o):
        found[:] = [o is not None]
        if o is None or o.get("paid"):
            return delivery.SKIP
        o.update({"paid": True, "paid_ref": ref or o.get("paid_ref", ""),
                  "paid_at": datetime.datetime.now().isoformat(timespec="seconds")})
    delivery.update_json(store, f"orders/{oid}.json", mark)
    return bool(found and found[0])


def start_delivery(store, oid, lead=""):
    try:
        if testmode.on():           # the test instance: a sandbox payment runs the stored-answer scenarios, never an engine
            testmode.ensure_test_order(store, oid)
        delivery.on_paid(store, oid, alert, lead)
    except Exception as e:      # a delivery problem must never fail the webhook
        opslog.log("delivery_start_failed", "error", error=type(e).__name__, message="delivery start failed: " + type(e).__name__)
        if lead:
            alert(lead)


def now():
    return datetime.datetime.now()      # tests replace this


IDX_LOCK = threading.RLock()


def clean_ref(v, limit=60):
    return re.sub(r"[^A-Za-z0-9_-]", "", str(v or ""))[:limit]


def manual_id(ref, part):
    return "MAN-" + hashlib.sha256(f"{ref}|{part}".encode()).hexdigest()[:12]


def index_purchase(store, ek, ref):
    """payments/<email_key>.json lists every purchase ref of that email (several can coexist)."""
    with IDX_LOCK:
        idx = store.get(f"payments/{ek}.json")[0] or {}
        refs = [r for r in idx.get("refs", []) if isinstance(r, str)]
        if ref not in refs:
            store.put(f"payments/{ek}.json", {"refs": refs + [ref]}, overwrite=True)


def intake_fields(o):
    return {k: o.get(k, "") for k in ("business_name", "city", "niche", "website", "email")}


def manual_task(store, rec, part, intake):
    """The manual-delivery order of one part. Created once (keyed by Polar order id + part)."""
    mid = manual_id(rec["ref"], part)
    m, _ = store.get(f"orders/{mid}.json")
    if m is not None:
        return mid, False
    info = products.MANUAL_PARTS[part]
    paid_dt = datetime.datetime.fromisoformat(rec["paid_at"])
    m = {"order_id": mid, "order_type": part, "product_name": info["name"], "delivery": "manual_delivery",
         "status": "manual_delivery", "status_at": rec["paid_at"], "paid": True, "paid_ref": rec["ref"],
         "paid_at": rec["paid_at"], "parts": list(info["owed"]), "bundle": rec["type"] == "bundle",
         "intake_missing": intake is None, "intake_order": "", "due_at": products.due_date(paid_dt)}
    if intake is not None:
        m.update(intake_fields(intake)); m["intake_order"] = intake["order_id"]
    created = store.put(f"orders/{mid}.json", m)
    return mid, created


def link_manual(store, mid, oid, intake):
    """Intake arrived: fill the business details and re-compute the due date from payment/intake."""
    def fill(m):
        if m is None:
            return delivery.SKIP
        m.update(intake_fields(intake))
        m.update({"intake_order": oid, "intake_missing": False,
                  "due_at": products.due_date(datetime.datetime.fromisoformat(m["paid_at"]), now())})
    m = delivery.update_json(store, f"orders/{mid}.json", fill)
    if m is None:
        return None

    def add(o):
        if o is None or mid in o.get("manual_orders", []):
            return delivery.SKIP
        o["manual_orders"] = o.get("manual_orders", []) + [mid]
    delivery.update_json(store, f"orders/{oid}.json", add)
    return m


def manual_summary(store, mids):
    parts = []
    for mid in mids:
        m = store.get(f"orders/{mid}.json")[0] or {}
        parts.append(f"{mid} {m.get('product_name', '')} due {m.get('due_at', '?')}")
    return "; ".join(parts)


def consumer(store, ref):
    return (store.get(f"consumed/{ref}.json")[0] or {}).get("order_id", "")


def consume(store, ref, oid):
    """A payment is used by exactly one order. Create-only: True when `oid` holds the payment, False
    when another order already does."""
    if store.put(f"consumed/{ref}.json", {"order_id": oid}):
        return True
    return consumer(store, ref) == oid


def pay_order(store, oid, ref):
    """Mark an order paid by this payment. An order already paid by another payment is never touched."""
    o, _ = store.get(f"orders/{oid}.json")
    if o is None:
        return False
    if o.get("paid"):
        return o.get("paid_ref") == ref
    return mark_paid(store, oid, ref)


def pay_report(store, oid, ref, lead, order_type):
    """Report part of base/bundle: mark paid, then the one gated delivery path (delivery.on_paid)."""
    o, _ = store.get(f"orders/{oid}.json")
    if o is None or (o.get("paid") and o.get("paid_ref") != ref):
        return False
    if order_type == "bundle" and o.get("order_type") != "bundle":
        def to_bundle(o):
            if o is None or o.get("order_type") == "bundle":
                return delivery.SKIP
            o["order_type"] = "bundle"
        delivery.update_json(store, f"orders/{oid}.json", to_bundle)
    if not pay_order(store, oid, ref):
        return False
    start_delivery(store, oid, lead)
    return True


def intake_orders(store, ek):
    return [i for i in (store.get(f"index/{ek}.json")[0] or {}).get("order_ids", []) if isinstance(i, str)]


def find_intake(store, rec, meta_oid):
    """Intake order for a payment: metadata order id, then the intake that typed this Polar order id,
    then the email's only eligible intake. -> (order id or "", why not)."""
    ref, report = rec["ref"], rec["type"] in products.autorun_types()

    def order_of(oid):
        return store.get(f"orders/{oid}.json")[0] if re.fullmatch(r"[A-Za-z0-9_-]{3,40}", oid or "") else None

    def type_ok(o):         # R1: an accuracy payment matches only an accuracy intake, and the reverse (base and bundle: as before)
        return (rec["type"] == "accuracy") == (o.get("order_type") == "accuracy")

    def usable(oid):
        o = order_of(oid)
        return o is not None and not (report and o.get("paid")) and type_ok(o)

    def refused(oid):
        o = order_of(oid)
        return "order type does not match this payment" if o is not None and not type_ok(o) else "order already paid"

    if re.fullmatch(r"ORD-\d{6}-[a-f0-9]{6}", meta_oid) and store.get(f"orders/{meta_oid}.json")[0] is not None:
        return (meta_oid, "") if usable(meta_oid) else ("", refused(meta_oid))
    typed = (store.get(f"intake_refs/{ref}.json")[0] or {}).get("order_id", "")
    if typed:
        return (typed, "") if usable(typed) else ("", refused(typed))
    if rec.get("email_key"):
        cands = [o for o in intake_orders(store, rec["email_key"]) if usable(o)]
        if len(cands) == 1:
            return cands[0], ""
        if len(cands) > 1:
            return "", "several intakes share this email"
    return "", ""


def process_paid(store, d, eid):
    with IDX_LOCK:
        return _process_paid(store, d, eid)


def paid_internal(store, d, meta_oid, bundle=None):
    """CR-AVC-TRACK-INTERNAL rule (d): the Polar payload says test, or (not a bundle) the intake order has "test": true.
    Switch off: False without reading anything. Rule (c), the ref, is applied by track.record. Never raises."""
    if not track.internal_on():
        return False
    try:
        if d.get("test") is True:
            return True
        if bundle or not re.fullmatch(r"ORD-\d{6}-[a-f0-9]{6}", meta_oid):
            return False
        o = store.get(f"orders/{meta_oid}.json")[0]
        return isinstance(o, dict) and o.get("test") is True
    except Exception:
        return False


def paid_count(kind, attr_ref, internal):
    """One paid_order / renewal count; the call has its old shape unless the order is internal."""
    if not internal and not track.ref_internal(attr_ref):      # CR-dist-1: per channel from the Polar reference_id only
        attrib.record(kind, "", attr_ref)
    return track.record(kind, attr_ref, True) if internal else track.record(kind, attr_ref)


def _process_paid(store, d, eid):
    ref = clean_ref(d.get("id")) or ("evt-" + eid)
    email = str((d.get("customer") or {}).get("email") or d.get("customer_email") or "").strip().lower()
    meta_oid = str((d.get("metadata") or {}).get("order_id", "")).strip()
    attr_ref = refs.clean_ref((d.get("metadata") or {}).get("reference_id"))   # campaign tag from the checkout link
    raw_ids = products.product_ids(d)
    ids = products.test_product_ids(raw_ids)        # test instance: sandbox base id -> base; production ids refused
    sandbox = bool(products.sandbox_base_id()) and raw_ids == [products.sandbox_base_id()]
    info = products.PRODUCTS.get(ids[0]) if len(ids) == 1 else None
    bundle = products.agency_info(ids[0]) if len(ids) == 1 and info is None else None
    kind = "renewal" if d.get("billing_reason") == "subscription_cycle" else "paid_order"
    if not meta_oid and agent_connect.paid_order_id(attr_ref):      # paid from /order: the link carried the order id
        meta_oid, attr_ref = agent_connect.paid_order_id(attr_ref), "assistant"
    internal = paid_internal(store, d, meta_oid, bundle)
    if bundle:          # Agency Report Pack: one normalised event, one create-only pack (bundle) per Polar order id
        res = agency.handle_paid(store, polar_adapter.parse("order.paid", d), bundle, ref, alert, notify_event)
        if res.get("status") == "bundle":       # the create-only pack write succeeded: count once
            paid_count(kind, attr_ref, internal)
        elif res.get("status") == "held":       # held: no pack, but a paid order; the create-only marker counts it once
            if store.put(f"paid_marks/{ref}.json", {"ref": ref, "kind": kind, "at": now().isoformat(timespec="seconds")}):
                paid_count(kind, attr_ref, internal)
        return res
    if info is None and len(ids) == 1:      # None unless AVC_MONTHLY=1 and this is the monthly product, or (flag off) a renewal of a known plan
        info = products.monthly_info(ids[0]) or products.accuracy_info(ids[0]) or monthly.existing_info(store, d, ids[0])
    off_signup = info is None and len(ids) == 1 and monthly.off_signup(d, ids[0])   # a new $29 sign-up while AVC_MONTHLY is off
    rec, _ = store.get(f"purchases/{ref}.json")
    if rec and rec.get("done"):
        return {"status": "duplicate"}
    if rec is None:         # record the purchase first; the write is create-only (keyed by Polar order id)
        status, why = ("ok", "") if info else ("unknown", "")
        if info:
            ok, why = products.check_payment(d, info)
            status = "ok" if ok else "held"
        if off_signup:      # held: type monthly and no email_key, so no later intake can match it
            status, why = "held", "monthly_off"
        rec = {"ref": ref, "product_id": clean_ref(",".join(ids)) if len(ids) != 1 else clean_ref(ids[0]),
               "type": info["type"] if info else "monthly" if off_signup else "unknown", "status": status, "reason": why,
               "email_key": email_key(email) if email and status == "ok" else "",
               "paid_at": now().isoformat(timespec="seconds"), "order_id": "", "manual_orders": [], "done": False}
        if attr_ref:
            rec["attr_ref"] = attr_ref
        if sandbox:         # the test instance: a Polar sandbox payment (testmode.ensure_test_order reads it)
            rec["sandbox"] = True
        if info and info["type"] == "monthly":
            rec["subscription_id"], rec["billing_reason"] = products.subscription_id(d), str(d.get("billing_reason"))[:30]
            if d.get("billing_reason") == "subscription_cycle":
                rec["email_key"] = ""               # a renewal never matches a later intake by email
        if store.put(f"purchases/{ref}.json", rec):     # created now (a replay finds it): count once, held or not
            paid_count(kind, attr_ref, internal)
        rec, _ = store.get(f"purchases/{ref}.json")
    held_off = rec.get("status") == "held" and rec.get("reason") == "monthly_off" and rec.get("type") == "monthly"
    if not info and not held_off:
        alert(f"UNKNOWN Polar product {rec['product_id'] or '(none)'} on Polar order {ref}: nothing was run and no order "
              "was marked paid. Check it by hand.")
        notify_event("unknown_product", ref=ref, ptype="unknown")
        rec["done"] = True
        store.put(f"purchases/{ref}.json", rec, overwrite=True)
        return {"status": "unknown_product"}
    if rec.get("status", "ok") == "held":
        alert(f"MONTHLY PLAN OFF: Polar order {ref} is a $29 plan sign-up (subscription_create) but AVC_MONTHLY is off; nothing "
              "was run and no order was made. Refund it in Polar, or turn the plan on and match it by hand." if held_off else
              f"Polar order {ref}: payment needs manual review ({rec.get('reason', '')}). Product type {rec['type']}; "
              "nothing was run, no order was marked paid and no task was created.")
        notify_event("held", ref=ref, ptype=rec["type"])
        rec["done"] = True
        store.put(f"purchases/{ref}.json", rec, overwrite=True)
        return {"status": "held"}
    if rec["email_key"]:
        index_purchase(store, rec["email_key"], ref)
    if rec["type"] == "monthly":
        return monthly.paid(store, d, rec, ref, meta_oid)
    why = ""
    oid = consumer(store, ref)          # a resumed payment keeps its order
    if not oid:
        oid, why = find_intake(store, rec, meta_oid)
        if oid and not consume(store, ref, oid):
            oid, why = "", "payment already used by another order"
    intake = store.get(f"orders/{oid}.json")[0] if oid else None
    rec["order_id"] = oid if intake else ""
    mids = []
    for part in info["manual"]:     # manual parts first: a failed report run must not hide them
        mid, _ = manual_task(store, rec, part, intake)
        mids.append(mid)
    rec["manual_orders"] = mids
    if intake is not None and mids:
        intake["manual_orders"] = sorted(set(intake.get("manual_orders", [])) | set(mids))
        store.put(f"orders/{oid}.json", intake, overwrite=True)
    text = ""
    if mids and not rec.get("manual_alerted"):
        text = (f"{info['name']} paid (Polar {ref}): MANUAL delivery, by hand, nothing automatic. "
                + manual_summary(store, mids) + ("" if intake else "; intake missing, due dates re-computed when it arrives"))
        rec["manual_alerted"] = True
    if info["autorun"]:
        paid = False
        if intake is not None:
            lead = (text + "; " if text else "") + f"Order {oid} PAID (Polar {ref})"
            paid = pay_report(store, oid, ref, lead, info["type"])
            text = ""
        if not paid:
            alert((text + "; " if text else "") + f"UNMATCHED Polar payment {ref}: the report waits for the intake form"
                  + (f" ({why})" if why else "") + ". Match it by hand if no intake arrives.")
            notify_event("unmatched", ref=ref, ptype=info["type"])
            text = ""
        res = {"status": "paid", "order_id": oid} if paid else {"status": "unmatched"}
    else:
        res = {"status": "manual_delivery", "order_type": info["type"]}
    if text:
        alert(text)
    rec["done"] = True
    store.put(f"purchases/{ref}.json", rec, overwrite=True)
    return res


EVENT_CLAIM_TTL = 900


def claim_event(store, eid, etype, data=None):
    """Create-only claim of a webhook event before any work. A failed (or long-stuck) claim can be taken again.
    The payload is kept (private store) so a lost or failed background run can be retried without Polar."""
    claim = {"status": "claimed", "type": etype, "claimed_at": int(time.time()), "tries": 1,
             **({"data": data} if data else {})}
    if store.put(f"events/{eid}.json", claim):
        return True
    with IDX_LOCK:
        cur = store.get(f"events/{eid}.json")[0] or {}
        stale = cur.get("status") == "claimed" and time.time() - cur.get("claimed_at", 0) > EVENT_CLAIM_TTL
        if cur.get("status") == "failed" or stale:
            claim["tries"] = int(cur.get("tries", 1)) + 1
            if not data and cur.get("data"):
                claim["data"] = cur["data"]
            store.put(f"events/{eid}.json", claim, overwrite=True)
            return True
    return False


MAX_EVENT_TRIES = 3
_EQ = queue.Queue()
_ewlock = threading.Lock()
_eworker = None


def _store_status(e):
    """' (store write 409)' from a RuntimeError('orders store write failed (409)'), else ''. The status number only."""
    m = re.search(r"orders store (read|write|delete|list) failed \((\d{3})\)", str(e))
    return f" (store {m.group(1)} {m.group(2)})" if m else ""


def run_event(store, d, eid, etype, reraise=False):
    """Order matching, status changes and delivery start for one claimed event. A failure marks the event
    `failed` (payload kept) and alerts, so a retry or a human can pick it up."""
    try:
        if isinstance(d, dict) and (products.monthly_on() or etype == "order.refunded"
                                    or (etype in monthly.EVENTS and monthly.known(store, d.get("id")))):
            mon = monthly.run(store, d, etype)    # subscription events and monthly refunds (an existing plan is served whatever the flag)
        else:
            mon = None
        base_oid = delivery.refund_base_order(store, clean_ref(d.get("id"))) if mon is None and etype == "order.refunded" and isinstance(d, dict) and clean_ref(d.get("id")) else ""
        if base_oid:
            alert(f"Order {base_oid}: refunded")
            notify_event("refunded", oid=base_oid, status="refunded", ptype="base")
        res = (mon if mon is not None else {"status": "refunded", "order_id": base_oid} if base_oid else
               process_paid(store, d, eid) if etype == "order.paid" else
               agency.handle_refund(store, polar_adapter.parse(etype, d), clean_ref(d.get("id")) or "x", alert)
               if etype == "order.refunded" and isinstance(d, dict) else {"status": "ignored"})
    except BaseException as e:
        opslog.log("event_failed", "error", error=type(e).__name__, message="event failed: " + type(e).__name__)
        try:
            cur = store.get(f"events/{eid}.json")[0] or {}
            store.put(f"events/{eid}.json", {"status": "failed", "type": etype, "tries": cur.get("tries", 1),
                                             **({"data": d} if d else {})}, overwrite=True)
        except Exception:
            pass
        try:
            ids = products.product_ids(d) if isinstance(d, dict) else []
            info = products.PRODUCTS.get(ids[0]) if len(ids) == 1 else None
            alert(f"Webhook event {clean_ref(eid, 80)} failed in the background; it is kept for a retry.")
            notify_event("webhook_failed", ref=eid, ptype=info["type"] if info else "unknown")
        except BaseException:
            pass
        if reraise:
            raise
        return None
    for attempt in (1, 2):      # the done marker: retry once, then leave the claim for retry_events (answers `duplicate` if the work was done)
        try:
            store.put(f"events/{eid}.json", {"status": "done", "type": etype}, overwrite=True)
            break
        except Exception as e:
            if attempt == 2:
                opslog.log("event_done_marker_failed", "error", error=type(e).__name__, message="event done-marker failed: " + type(e).__name__ + _store_status(e))
    return res


def _event_loop():
    while True:
        store, d, eid, etype = _EQ.get()
        try:
            run_event(store, d, eid, etype)
        except BaseException as e:
            opslog.log("event_worker_error", "error", error=type(e).__name__,
                       message="event worker error: " + type(e).__name__ + _store_status(e) + " " + clean_ref(eid, 80)[:8])
        finally:
            _EQ.task_done()


def retry_events(store):
    """Events whose background run failed, or was lost with a restart (claimed and stale): run them again, at
    most MAX_EVENT_TRIES times in total."""
    lo = getattr(store, "list_open", None)
    rows = lo("events/") if lo else [(p, store.get(p)[0]) for p in store.list_prefix("events/")]
    for path, rec in rows:
        if not isinstance(rec, dict) or not rec.get("data") or int(rec.get("tries", 1)) >= MAX_EVENT_TRIES:
            continue
        if rec.get("status") not in ("failed", "claimed"):
            continue
        eid = path[len("events/"):-len(".json")]
        if claim_event(store, eid, rec.get("type", "")):
            run_event(store, rec["data"], eid, rec.get("type", ""))


def handle_polar(headers, body, secret=None):
    """-> (http status, json). Verifies, claims the webhook id, answers 200 at once and does the work in the
    background worker (inline when delivery.SYNC, for tests)."""
    global _eworker
    if not verify_polar(os.environ.get("POLAR_WEBHOOK_SECRET", "") if secret is None else secret, headers, body):
        return 401, {"error": "bad signature"}
    store, eid = Store(), clean_ref(headers.get("webhook-id", ""), 80)
    if not eid:
        return 400, {"error": "missing id"}
    ev = json.loads(body or b"{}")
    d = ev.get("data") or {}
    if isinstance(d, dict) and not d.get("metadata") and isinstance(ev.get("metadata"), dict):
        d = dict(d, metadata=ev["metadata"])      # tolerate metadata on the envelope; Polar itself sends data.metadata
    etype = str(ev.get("type", ""))
    if not claim_event(store, eid, etype, d if etype in ("order.paid", "order.refunded") or (etype in monthly.EVENTS and isinstance(d, dict) and (products.monthly_on() or monthly.known(store, d.get("id")))) else None):
        return 200, {"status": "duplicate"}
    if delivery.SYNC:
        return 200, run_event(store, d, eid, etype, reraise=True)
    _EQ.put((store, d, eid, etype))
    with _ewlock:
        if _eworker is None or not _eworker.is_alive():
            _eworker = threading.Thread(target=_event_loop, daemon=True)
            _eworker.start()
    return 200, {"status": "accepted"}


def new_order(d, req, accuracy=None):
    """accuracy: the validated R1 record (Facts.to_record()) for POST /api/intake-accuracy; None for the base order."""
    store = Store()
    oid = "ORD-" + now().strftime("%y%m%d") + "-" + uuid.uuid4().hex[:6]
    token = delivery.new_token()
    typed = clean_ref(d.get("paid_ref", ""))
    intake = {"order_id": oid, "business_name": req["business"], "city": req["city"],
              "niche": req["niche"], "email": req["email"], "website": req["website"],
              "token": token, "plan": "check", "order_type": "base", "ref": refs.clean_ref(d.get("ref")), "paid_ref": str(d.get("paid_ref", ""))[:60],
              "paid": False, "created_at": now().isoformat(timespec="seconds"),
              "competitors": [c.strip()[:120] for c in str(d.get("competitors", "")).split(",") if c.strip()][:5]}
    if accuracy is not None:
        intake.pop("competitors")
        intake.update(accuracy, plan="accuracy", order_type="accuracy")
    store.put(f"orders/{oid}.json", intake)
    delivery.register_token(store, oid, token)
    manual, run, note = [], False, ""
    with IDX_LOCK:
        if typed:
            store.put(f"intake_refs/{typed}.json", {"order_id": oid})
        recs = []
        if req["email"]:
            ek = email_key(req["email"])
            store.put(f"index/{ek}.json", {"order_id": oid, "order_ids": intake_orders(store, ek) + [oid]}, overwrite=True)
            for ref in (store.get(f"payments/{ek}.json")[0] or {}).get("refs", []):
                r, _ = store.get(f"purchases/{clean_ref(ref)}.json")
                if r and r.get("status", "ok") == "ok" and r.get("type") in products.known_types() \
                        and not monthly.cycle_payment(r) and (r.get("type") == "accuracy") == (accuracy is not None):
                    recs.append(r)
        typed_rec = None
        if typed:
            typed_rec = next((r for r in recs if r["ref"] == typed), None) or store.get(f"purchases/{typed}.json")[0]
            if typed_rec and not (typed_rec.get("status", "ok") == "ok" and typed_rec.get("type") in products.known_types()) \
                    or (typed_rec and monthly.cycle_payment(typed_rec)) \
                    or (typed_rec and (typed_rec.get("type") == "accuracy") != (accuracy is not None)):
                typed_rec = None
        free = [r for r in recs if not consumer(store, r["ref"])]
        picked = {}
        if typed_rec and not consumer(store, typed):
            picked[typed] = typed_rec
        report = lambda r: r["type"] in products.autorun_types()
        if not any(report(r) for r in picked.values()):
            free_reports = [r for r in free if report(r)]
            if len(free_reports) == 1:
                picked[free_reports[0]["ref"]] = free_reports[0]
            elif len(free_reports) > 1:
                note = "several unused payments share this email and none matches a typed payment reference"
            elif any(report(r) for r in recs):
                note = "the payment for this email was already used by another order"
        for r in free:                  # add-on purchases only hand over the business details
            if not report(r):
                picked[r["ref"]] = r
        for ref, r in picked.items():
            if not consume(store, ref, oid):
                continue
            r["order_id"] = oid
            for mid in r.get("manual_orders", []):
                if link_manual(store, mid, oid, intake):
                    manual.append(mid)
            if report(r):
                if r["type"] == "monthly":      # the late match of a first payment: lean plan, subscription id, cycle 1
                    monthly.attach_late(store, oid, r)
                o, _ = store.get(f"orders/{oid}.json")
                if r["type"] == "bundle":
                    o["order_type"] = "bundle"; store.put(f"orders/{oid}.json", o, overwrite=True)
                if pay_order(store, oid, r["ref"]):
                    run = True
            store.put(f"purchases/{r['ref']}.json", r, overwrite=True)
    if run:
        start_delivery(store, oid)
    alert(f"New order {oid}" + (f": awaiting payment, {note}. Match it by hand." if note else ""))
    cur = store.get(f"orders/{oid}.json")[0] or {}
    notify_event("new", oid=oid, status=cur.get("status") or ("queued" if cur.get("paid") else "awaiting payment"),
                 ptype=cur.get("order_type", "base"))
    if manual:
        alert("Intake received for manual delivery: " + manual_summary(store, manual))
    return oid, token


def slug(niche, city):
    return f"{niche}__{city.lower().replace(',', '').replace(' ', '-')}"


def lead_path():
    return f"leads/{now().strftime('%y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}.json"


def save_lead(obj, path=None):
    """A saved request goes to the private orders store (one file per request)."""
    return Store().put(path or lead_path(), obj)


def free_report_path(fid):
    return f"free/{fid}/report.html"


def save_line(path, obj):
    """Append one JSON line to a local file under DATA. Only the page-hit log uses it (no requests, no leads)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with LOCK, open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj) + "\n")


STATE_NAMES = {n.lower(): c for n, c in (
    ("Alabama", "AL"), ("Alaska", "AK"), ("Arizona", "AZ"), ("Arkansas", "AR"), ("California", "CA"), ("Colorado", "CO"),
    ("Connecticut", "CT"), ("Delaware", "DE"), ("Florida", "FL"), ("Georgia", "GA"), ("Hawaii", "HI"), ("Idaho", "ID"),
    ("Illinois", "IL"), ("Indiana", "IN"), ("Iowa", "IA"), ("Kansas", "KS"), ("Kentucky", "KY"), ("Louisiana", "LA"),
    ("Maine", "ME"), ("Maryland", "MD"), ("Massachusetts", "MA"), ("Michigan", "MI"), ("Minnesota", "MN"),
    ("Mississippi", "MS"), ("Missouri", "MO"), ("Montana", "MT"), ("Nebraska", "NE"), ("Nevada", "NV"),
    ("New Hampshire", "NH"), ("New Jersey", "NJ"), ("New Mexico", "NM"), ("New York", "NY"), ("North Carolina", "NC"),
    ("North Dakota", "ND"), ("Ohio", "OH"), ("Oklahoma", "OK"), ("Oregon", "OR"), ("Pennsylvania", "PA"),
    ("Rhode Island", "RI"), ("South Carolina", "SC"), ("South Dakota", "SD"), ("Tennessee", "TN"), ("Texas", "TX"),
    ("Utah", "UT"), ("Vermont", "VT"), ("Virginia", "VA"), ("Washington", "WA"), ("West Virginia", "WV"),
    ("Wisconsin", "WI"), ("Wyoming", "WY"), ("District of Columbia", "DC"))}
CITY_FORMAT_MSG = "Please enter a city and state, like Austin, TX. This check covers US businesses only."


def _state_code(text):
    """'TX', 'tx', 'Texas', 'district of columbia' -> the 2-letter code; None if it is not a US state or DC."""
    t = " ".join(text.replace(".", " ").split()).lower()
    if t.upper() in US_STATES:
        return t.upper()
    return STATE_NAMES.get(t)


def parse_city(raw):
    """'Austin, TX' | 'austin tx' | 'Austin Texas' | 'Salt Lake City Utah' | 'Washington DC' -> 'City, ST'.
    Raises ValueError with a plain message when it is not a US city and state. The one parser for the free check and intake."""
    s = " ".join(str(raw or "").split())
    if "," in s:
        city, _, st = s.rpartition(",")
        city = city.strip(" ,")
        code = _state_code(st)
        if not city or not st.strip():
            raise ValueError(CITY_FORMAT_MSG)
        if code is None:
            raise ValueError(US_ONLY_MSG)           # 'Toronto, ON', 'London, UK'
    else:
        words = s.split(" ")
        code, city = None, ""
        for n in (3, 2, 1):                          # longest state name first: 'District of Columbia', 'New York'
            if len(words) > n and _state_code(" ".join(words[-n:])):
                code, city = _state_code(" ".join(words[-n:])), " ".join(words[:-n])
                break
        if code is None:
            raise ValueError(CITY_FORMAT_MSG)
    if not 2 <= len(city) <= 40 or not re.fullmatch(r"[^<>{}\[\]\\|@$%^*=+~`;:\"?!#_0-9]+", city):
        raise ValueError(CITY_FORMAT_MSG)
    if not is_us_place(city, code):
        raise ValueError(US_ONLY_MSG)
    return city.title() + ", " + code


def clean(d):
    if not isinstance(d, dict):
        raise ValueError(BAD_FORM_MSG)
    biz = str(d.get("business", "")).strip()
    city = str(d.get("city", "")).strip()[:60]
    niche = str(d.get("niche", "")).strip()
    email = str(d.get("email", "")).strip()[:160]
    if not biz or niche not in NICHES:
        raise ValueError("Please enter a business name, a city and state like Austin, TX, and a business type.")
    if not NAME_MIN <= len(biz) <= NAME_MAX:
        raise ValueError(NAME_LENGTH_MSG)
    city = parse_city(city)
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("That email doesn't look right.")
    return {"business": biz, "city": city, "niche": niche, "email": email, "consent": d.get("consent") is True,
            "website": intake_website(d.get("website", ""))}


def instant(req):
    p = os.path.join(DATA, "markets", slug(req["niche"], req["city"]) + ".json")
    if not os.path.exists(p):
        return None
    m = json.load(open(p, encoding="utf-8"))
    hits = 0
    for a in m["answers"]:
        if any(match_name(req["business"], [n], city=req["city"]) for n in a["names"] + a["raw"]):
            hits += 1
    register = "ok" if get_niche(req["niche"]).npi_taxonomy else "none"
    per_answer = []
    for a in m["answers"]:
        flags = a.get("matched")
        items = []
        for i, nm in enumerate(a["names"]):
            raw = a["raw"][i] if i < len(a["raw"]) else nm
            if flags is not None and i < len(flags):
                ok = bool(flags[i])
            else:       # older stored files: a name changed to the register's spelling matched; others are unconfirmed
                ok = True if nm != raw else None
            items.append((nm, ok))
        per_answer.append(items)
    summary = names_mod.aggregate(per_answer, req["business"], req["city"], register)
    summary["named_in"] = hits
    return {"status": "instant", "named_in": hits, "answers": len(m["answers"]),
            "competitors": max(0, m["competitors"] - (1 if hits else 0)),
            "unverified_pct": m["unverified_pct"], "niche_label": m["niche_label"], "city": m["city"],
            "source_note": m["source_note"], "names": summary, "method": "model-memory"}


def fetch_roster(niche, city):
    """-> (register status, RosterEntry list, de-duplicated by name). Cached in memory for ROSTER_TTL. Never raises: any failure is 'unavailable'."""
    if not niche.npi_taxonomy:
        return "none", []
    key = (niche.key if hasattr(niche, "key") else niche.label, city)
    hit = ROSTER_CACHE.get(key)
    if hit and clock() - hit[0] < ROSTER_TTL:
        return "ok", hit[1]
    try:
        from aivis import roster as _roster
        town, st = [x.strip() for x in city.split(",")]
        op = ROSTER_OPENER or (lambda url, timeout=ROSTER_TIMEOUT: urllib.request.urlopen(url, timeout=ROSTER_TIMEOUT))
        entries, failed = [], 0
        for spelling in _roster.city_spellings(town):      # NPPES files a city under the registrant's spelling
            try:
                entries += _roster.from_nppes(niche.npi_taxonomy, spelling, st, opener=op, individuals=True)
            except Exception as e:
                failed += 1
                opslog.log("roster_fetch_failed", "error", error=type(e).__name__, message="roster fetch failed: " + type(e).__name__)
        if failed and not entries:
            return "unavailable", []
        keep = set(_roster.dedupe_names(e.name for e in entries))
        names, seen = [], set()
        for e in entries:
            if e.name in keep and e.name not in seen:
                seen.add(e.name)
                names.append(e)
    except Exception as e:
        opslog.log("roster_fetch_failed", "error", error=type(e).__name__, message="roster fetch failed: " + type(e).__name__)
        return "unavailable", []
    if not names:
        return "unavailable", []
    ROSTER_CACHE[key] = (clock(), names)
    return "ok", names


def free_summary_line(answers, expected, reasons, masked=None):
    """One line for the logs: counts and reason codes only, no user text. `masked` = failures a fallback hid."""
    bad = "".join(f" {k}={v}" for k, v in sorted(reasons.items()) if k != "ok")
    hid = "".join(f" {k}={v}" for k, v in sorted((masked or {}).items()))
    return f"free_job answers={answers}/{expected}{bad}{hid}"


def free_alert(status):
    """One alert per hour for partial or failed free runs (deduped by the create-only alert key)."""
    notify_event("free_check", ref="free-check", status=status, unique=now().strftime("%y%m%d%H"), webhook=True)


def free_cap_alert(provider, month, spent, cap):
    """First cap_reached of a provider in a month: one alert through the existing path (deduped by provider+month)."""
    provider = re.sub(r"[^a-z]", "", str(provider))[:20]
    month = re.sub(r"[^0-9-]", "", str(month))[:7]
    notify_event("free_cap", ref=f"free-cap-{provider}", unique=month, webhook=True,
                 detail=f"Provider {provider}; month {month}; estimated spend ${spent:.2f} of ${cap:.2f} cap")


def _cap_load(provider, month):
    return Store().get(f"caps/{provider}-{month}.json")[0]


def _cap_save(provider, month, rec):
    Store().put(f"caps/{provider}-{month}.json", rec, overwrite=True)    # counts and estimated USD only


def _day_load(day):
    return Store().get(f"caps/daily-{day}.json")[0]


def _day_save(day, rec):
    Store().put(f"caps/daily-{day}.json", rec, overwrite=True)    # check count and estimated USD only


free_caps.install(free_caps.CapLedger(clock=lambda: clock(), load=_cap_load, save=_cap_save, on_cap=free_cap_alert,
                                      load_day=_day_load, save_day=_day_save))


def free_refusal():
    """The reason code when no free provider can take a new check, else None. Calls no vendor."""
    try:
        if free_caps.LEDGER.daily_checks_full():
            free_caps.LEDGER.daily_refused("max_checks")
            return "daily_cap_reached"
        from aivis import order
        pre = getattr(order.build_free_provider(), "preflight", None)
        return pre() if pre else None
    except Exception as e:
        opslog.log("free_preflight_failed", "error", error=type(e).__name__, message="free preflight failed: " + type(e).__name__)
        return None


def free_method(records):
    """'web-search' only when every returned answer ran with web search; anything else is memory wording."""
    modes = [getattr(a, "mode", None) for a, _, _ in records or []]
    return "web-search" if modes and all(m == "web-search" for m in modes) else "model-memory"


FREE_NOTES = {"web-search": "Free quick check: AI output with web search.",
              "model-memory": "Free quick check: AI output from the model's memory (no web search)."}


def free_page(answers, expected, named_in, note, partial):
    """The stored free result: our own derived numbers only. No names, grounded text, Suggestions or citations."""
    E = _html.escape
    h = ["<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
         "<title>Your free check</title><body style='font-family:system-ui,sans-serif;max-width:640px;margin:2em auto;padding:0 1em'>"
         "<h1>Your free check</h1>", f"<p>{E(note)}</p>"]
    if partial:
        h.append(f"<p><b>{E(partial)}</b> Do not rely on these numbers.</p>")
    else:
        named = ("named in the AI's list" if answers == 1 else 'named in %d of %d answers' % (named_in, answers)) if named_in else "not named"
        h.append(f"<p>Your business: {named}.</p>")
    h.append("<p><small>AI output, not verified. The names the AI gave, with their sources, are shown once on the page "
             "where you ran the check and are not saved. Run the check again to see them again.</small></p>")
    return "".join(h)


def collect_live(records):
    """Live-only extras from the answers: unique Suggestions snippets (unmodified) and citation links."""
    sugg, cites, seen = [], [], set()
    for ans, _, _ in records:
        live = getattr(ans, "live", None) or {}
        s_ = live.get("suggestions")
        if isinstance(s_, str) and s_ and s_ not in sugg:
            sugg.append(s_)
        for c in live.get("citations") or []:
            if c.get("url") not in seen:
                seen.add(c["url"]); cites.append(dict(c))
    return sugg[:8], cites[:12]


def track_done(ref, has_email, internal=False, origin=None):
    """A finished free check: one check_done, and check_done_email when the request carried an address (not kept).
    `internal` and `origin` were worked out at POST /api/check (CR-AVC-TRACK-INTERNAL) and are carried in memory."""
    track.record("check_done", ref, internal, origin)
    if has_email:
        track.record("check_done_email", ref, internal, origin)


def asked_on():
    d = now()
    return f"{d.day} {d.strftime('%b %Y')}"


def free_job(job_id, req):
    """req["_test"] (test instance only): the stored-answer scenario provider and no register lookup, so no network call."""
    from aivis.order import Order, run_order, AnswerShortfall, FreeUnavailable
    tmp = tempfile.mkdtemp(prefix="free-")
    reasons, masked, answers, expected = {}, {}, 0, FREE_QUESTIONS
    test = bool(req.get("_test")) and testmode.instance()
    try:
        o = Order(order_id=free_id(job_id), business_name=req["business"], city=req["city"],
                  niche=req["niche"], plan="free")
        register, roster = ("none", []) if test else fetch_roster(get_niche(req["niche"]), req["city"])

        def paint(r):
            note = FREE_NOTES[free_method(getattr(r, "records", None))]
            got = r.score.total_answers
            part = "Partial result: no usable answer" if got < FREE_MIN_ANSWERS else ""
            return free_page(got, expected, sum(p.target_hits for p in r.score.providers), note, part)
        res, lg = run_order(o, mode="free", out_dir=tmp, render=paint, **({"roster": roster} if roster else {}),
                            **({"providers": testmode.free_providers(req)} if test else {}))
        answers = res.score.total_answers
        masked = (lg or {}).get("provider_failures") or {}
        reasons = (lg or {}).get("reasons") or (res.reason_counts() if hasattr(res, "reason_counts") else {})
        with open(os.path.join(tmp, o.order_id, "report.html"), encoding="utf-8") as fh:
            Store().put_text(free_report_path(o.order_id), fh.read())
        out = {"report": f"/free/{o.order_id}", "answers": answers, "expected": expected,
               "reasons": {k: v for k, v in reasons.items() if k != "ok"}}
        records = getattr(res, "records", None)
        out["method"] = free_method(records)
        if records is not None:
            out["names"] = names_mod.from_records(records, req["business"], req["city"], register,
                                                 asked=expected, min_answers=FREE_MIN_ANSWERS)
            out["suggestions"], out["citations"] = collect_live(records)
        if test:
            out["test"] = True
        if answers < FREE_MIN_ANSWERS:
            out.update({"status": "partial", "message": "Partial result: no usable answer"})
        elif test:
            out.update({"status": "done", "named_in": sum(p.target_hits for p in res.score.providers)})
        else:
            out.update({"status": "done", "named_in": sum(p.target_hits for p in res.score.providers)})
            share.remember(job_id, req["business"], req["city"], get_niche(req["niche"]).label, out["named_in"],
                           answers, out["method"], asked_on(), share.sources(records))     # CR-dist-2: switch off = nothing kept
            if freemium.on() and "names" in out:    # AVC_FREEMIUM_UI=1: the teaser is published, the rest stays in memory
                out = freemium.gate_job(job_id, out, req, asked_on(), clock() + JOB_KEEP_SECONDS)
        finish_job(job_id, out)
        if not test:
            track_done(*(req.get("_track") or ("", False)), *(req.get("_mark") or (False, None)))        # status done or partial only; failures skip this line
    except Exception as e:  # never leak internals to the browser
        if isinstance(e, FreeUnavailable):
            reasons = {e.reason: 1}
            free_caps.LEDGER.release_check()        # no vendor was called: give the daily slot back
            msg = DAILY_MSG if e.reason == "daily_cap_reached" else UNAVAILABLE_MSG
            finish_job(job_id, {"status": "unavailable", "message": msg, "answers": 0, "expected": expected})
        else:
            if isinstance(e, AnswerShortfall):
                reasons = dict(e.reasons)
            else:
                reasons = {"error": 1}
            finish_job(job_id, {"status": "failed", "message": FAIL_MSG, "answers": 0, "expected": expected,
                                "reasons": {k: v for k, v in reasons.items() if k != "ok"}, **({"test": True} if test else {})})
        opslog.log("free_job_failed", "error", error=type(e).__name__, message="free job failed: " + type(e).__name__)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(free_summary_line(answers, expected, reasons, masked), file=sys.stderr)
    if answers < FREE_MIN_ANSWERS and not test:
        free_alert("failed" if answers == 0 else "partial")


def go_page(dest):
    """The /go/<key> page: one plain link to the checkout and one back home. No refresh, no script, no Location."""
    href = _html.escape(dest, quote=True)
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            'initial-scale=1"><meta name="robots" content="noindex, nofollow"><title>Checkout — AI Visibility Check</title>'
            '<link rel="stylesheet" href="/assets/style.css"></head>\n<body><main><section><div class="wrap">'
            '<h1 class="h2like">Secure checkout</h1><p>Payment is handled by Polar.</p>'
            f'<p><a class="btn" href="{href}" rel="nofollow noopener">Continue to secure checkout</a></p>'
            '<p class="small"><a href="/">Back to the home page</a></p></div></section></main></body></html>\n').encode()


HEALTH_FULL_PATH = "/health/full"


def resolve_git_sha():
    """The deployed commit for /health/full (CR-avc-predeploy-cleanup part C): env GIT_SHA (the Docker build arg) or
    AVC_GIT_SHA, else a baked .git-sha file next to site/, else "unknown". Hex only, 7 to 40 characters. Read once."""
    vals = [os.environ.get("GIT_SHA"), os.environ.get("AVC_GIT_SHA")]
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".git-sha"), encoding="ascii") as f:
            vals.append(f.read(64))
    except (OSError, ValueError):
        pass
    for v in vals:
        v = (v or "").strip().lower()
        if 7 <= len(v) <= 40 and all(c in "0123456789abcdef" for c in v):
            return v
    return "unknown"


GIT_SHA = resolve_git_sha()
PROXY_HEADERS = ("X-Forwarded-For", "Forwarded", "X-Real-IP", "X-Forwarded-Host", "X-Forwarded-Proto")


def operator_local(headers, peer):
    """The operator view (GET /health/full) is for a request made on the host itself: the socket peer is loopback and
    the request carries no proxy header. Caddy always adds X-Forwarded-For, so nothing that came through the proxy
    passes, even when the proxy itself connects from loopback. No token: nothing to leak or rotate."""
    try:
        if not ipaddress.ip_address(str(peer).split("%", 1)[0]).is_loopback:
            return False
    except ValueError:
        return False
    return not any(headers.get(h) is not None for h in PROXY_HEADERS)


def health():
    """The operator view (HEALTH_FULL_PATH, loopback only). Booleans and fixed words only: never a value, key or id.
    The public /health and /healthz answer {"ok": true} and nothing else."""
    try:
        autorun = delivery.autorun_state()
    except Exception:
        autorun = "blocked"
    from aivis import config
    try:
        cap = float(config.order_cap_usd())
        hold = float(config.hold_at(cap))
    except Exception:           # an invalid env value must not break /health, and is never echoed
        cap = float(config.DEFAULT_ORDER_CAP_USD)
        hold = round(cap * config.DEFAULT_HOLD_RATIO, 6)
    st = Store()
    kind = getattr(st, "kind", None) or ("remote" if st.remote else "local")
    return {"ok": True, "git_sha": GIT_SHA, "autorun": autorun, "allow_paid": os.environ.get("AIVIS_ALLOW_PAID") == "1",
            "alerts": alerts_configured(), "test_mode": testmode.on(), "orders_store": kind,
            "cap_usd": cap, "hold_at": hold, **config.cost_switches(), "tracking": track.enabled(),
            "contact_configured": bool(SUPPORT_EMAIL and BUSINESS_ADDRESS),
            "freemium_ui": freemium.on(),
            "monthly": monthly.on(), "monthly_ready": monthly.ready(), "monthly_public": monthly.public_on(),
            **({"last_backup_at": store_sqlite.last_backup_at(st.path), "db_bytes": st.db_bytes()} if kind == "sqlite" else {}),
            **({"agency": True, "agency_packs_on_sale": sum(1 for e in products.on_sale() if e["type"] == "agency_bundle")}
               if products.agency_on() else {}),        # off: no key (the flag-off health pin stays)
            **({"share": True} if share.on() else {}),       # CR-dist-2: off = no key (the flag-off health pin stays)
            **({"attrib": True} if attrib.on() else {}),     # CR-dist-1: the key exists only when AVC_ATTRIB is on
            **({"accuracy": accuracy_ready()} if products.accuracy_on() else {}),
            **({} if run_dir_writable() else {"run_dir_writable": False})}


def accuracy_ready():
    """R1 is ready: a valid product id, a valid checkout link and a valid cap. True or False, never a value."""
    from aivis import config
    try:
        config.accuracy_cap_usd()
    except ValueError:
        return False
    return bool(products.accuracy_product_id()) and products.accuracy_link_valid()


def test_order_endpoint(headers, body, origin):
    """POST /api/test/order: the same walk as scripts/testmode_order.py, inside the running server. -> (code, json)."""
    if not testmode.token_ok(headers):
        return 404, {"error": "not found"}
    if not testmode.inbox():
        return 409, {"error": "AVC_TEST_INBOX is not set"}
    try:
        req = json.loads(body.decode("utf-8")) if body.strip() else {}
        case = str(req.get("case") or testmode.DEFAULT_CASE) if isinstance(req, dict) else ""
        testmode.get_case(case)
    except ValueError as e:
        return 400, {"error": str(e)[:100] if str(e).startswith("unknown case") else BAD_FORM_MSG}
    store, secret = Store(), testmode.new_secret()
    delivery.LOCAL_ORIGIN = origin

    def post_intake(d):
        oid, token = new_order(d, clean(d))
        return {"order_id": oid, "status_url": "/status/" + token}

    def fetch(path):
        token = path[len("/r/"):]
        return (delivery.report_pdf(store, token[:-4]) if token.endswith(".pdf")
                else (delivery.report_html(store, token) or "").encode()) or None
    res = testmode.run_flow(store, case, origin, post_intake, lambda b, h: handle_polar(h, b, secret=secret), fetch,
                            secret, os.path.join(testmode.outbox_dir(), "reports", uuid.uuid4().hex[:12]))
    return 200, res


_BACKUP_ALERT_AT = [0.0]


def _backup_alert(text):
    """One backup alert per 6 hours, so a failing backup does not alert on every 10-minute tick."""
    if clock() - _BACKUP_ALERT_AT[0] >= 6 * 3600:
        _BACKUP_ALERT_AT[0] = clock()
        alert(text)


def backup_step(store):
    """SQLite store only: take the 6-hourly backup when one is due (scripts/backup_db.py; encrypted push to the private repo when
    AVC_BACKUP_KEY is set), and alert when the last good one is older than 13 hours."""
    if getattr(store, "kind", "") != "sqlite" or freeze_on():
        return
    nowu = datetime.datetime.now(datetime.timezone.utc)
    last = store_sqlite.last_backup_at(store.path)
    if store_sqlite.backup_due(nowu, last):
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
        import backup_db
        try:
            backup_db.run_backup(store.path, do_push=bool(os.environ.get(store_sqlite.BACKUP_KEY_ENV)), now=nowu, alert=_backup_alert)
        except backup_db.BackupError:
            pass                    # run_backup has alerted
    try:
        old = (nowu - datetime.datetime.fromisoformat(store_sqlite.last_backup_at(store.path) or "")).total_seconds() > store_sqlite.BACKUP_STALE_SECONDS
    except ValueError:
        old = True
    if old:
        _backup_alert("[AVC] database backup is older than 13 hours or has never run")


def agency_heal(store):
    if products.agency_on():
        agency.heal(store)


def maintenance_tick():
    """Resume lost runs, retry failed events and alerts, sweep stuck orders. One step failing never stops the rest."""
    if freeze_on():             # cutover window: nothing is resumed, retried or swept
        return
    store = Store()
    for step in (lambda: retry_events(store), lambda: delivery.resume_orders(store, alert),
                 lambda: monthly.overdue(store, alert),
                 lambda: delivery.sweep_orders(store, notify_event), lambda: retry_pending_alerts(store),
                 lambda: agency_heal(store),
                 lambda: backup_step(store),
                 lambda: track.snapshot(store),
                 lambda: accuracy_purge.purge(store), lambda: share.purge(store)):
        try:
            step()
        except Exception as e:
            opslog.log("maintenance_step_failed", "error", error=type(e).__name__, message="maintenance step failed: " + type(e).__name__)


MAINTENANCE_SECONDS = 600


def start_maintenance():
    track.start_flusher()

    def loop():
        while True:
            maintenance_tick()
            time.sleep(MAINTENANCE_SECONDS)
    threading.Thread(target=loop, daemon=True).start()


_REDIRECT_RE = re.compile(r"https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*(?::[0-9]{1,5})?/?")
_redirect_bad_seen = set()


def redirect_base():
    """AIVIS_REDIRECT_TO as an https origin without a trailing slash, or "" (unset or invalid: no redirect).
    Read per request; an invalid value is logged to stderr once and ignored."""
    raw = (os.environ.get("AIVIS_REDIRECT_TO") or "").strip()
    if not raw:
        return ""
    if _REDIRECT_RE.fullmatch(raw.lower()):
        return raw.rstrip("/")
    if raw not in _redirect_bad_seen:
        _redirect_bad_seen.add(raw)
        print("AIVIS_REDIRECT_TO ignored: need an https origin with no path, query or userinfo "
              "(e.g. https://check.example.com)", file=sys.stderr, flush=True)
    return ""


class H(http.server.BaseHTTPRequestHandler):
    timeout = 15        # seconds a connection may stall on a read (slowloris); every body read is length-capped

    def _json(self, code, obj, no_store=False, extra=()):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        if no_store:
            self.send_header("Cache-Control", "no-store")
        for k, v in extra:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(b))); self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(b)

    def send_error(self, code, message=None, explain=None):
        """Every stdlib error (501 unsupported method such as TRACE or PUT, 400 bad request line, 414) gets the JSON
        error shape, never Python's HTML page (QA 13 Dec 2026)."""
        self.close_connection = True
        short = self.responses.get(code, ("Error", ""))[0]
        self._json(code, {"error": message or short}, no_store=True, extra=(("Connection", "close"),))

    def end_headers(self):      # every response, whatever route or error produced it
        for k, v in (("Strict-Transport-Security", "max-age=31536000"), ("X-Content-Type-Options", "nosniff"),
                     ("X-Frame-Options", "DENY")):
            self.send_header(k, v)
        if testmode.on() and not any(b.lower().startswith(b"x-robots-tag:") for b in getattr(self, "_headers_buffer", [])):
            self.send_header("X-Robots-Tag", "noindex, nofollow")      # the test host: every response, whatever the route
        super().end_headers()

    def _page_ref(self):
        """The valid ref of this request for a generated page (AVC_TRACK=1 only), else "". With one, the page is never cached."""
        return refs.ref_from_target(self.path) if track.enabled() else ""

    def _origin(self):
        return discovery.public_origin(self.headers.get("Host"), self.headers.get("X-Forwarded-Proto"))

    def _redirect(self, base):
        """301 to the same path and query on `base` (host and scheme from the env var only)."""
        parts = urllib.parse.urlsplit(self.path)
        tail = urllib.parse.quote(parts.path or "/", safe="/%:@!$&'()*+,;=-._~")
        if not tail.startswith("/"):
            tail = "/" + tail
        if "?" in self.path.split("#", 1)[0]:
            tail += "?" + urllib.parse.quote(parts.query, safe="%:@!$&'()*+,;=-._~/?[]")
        self.send_response(301); self.send_header("Location", base + tail)
        self.send_header("Content-Length", "0"); self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()

    def _send(self, code, ctype, body, private=False, robots="noindex, nofollow", no_store=False, cache=False):
        self.send_response(code); self.send_header("Content-Type", ctype)
        if no_store and not private:
            self.send_header("Cache-Control", "no-store")
        elif cache:
            self.send_header("Cache-Control", "public, max-age=3600")
        if private:
            for k, v in (("X-Robots-Tag", "noindex, nofollow" if testmode.on() else robots), ("Cache-Control", "no-store"),
                         ("Referrer-Policy", "no-referrer")):
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)
        self._pv(code, ctype, private)

    def _pv(self, code, ctype, private):
        """One 'PV ...' stdout line per successful public HTML GET. Never raises, never changes the response."""
        try:
            if (code == 200 and self.command == "GET" and ctype.startswith("text/html") and not private
                    and not urllib.parse.urlsplit(self.path).path.endswith("/agency-thanks.html")):
                line = refs.pv_line(self.path)
                if line:
                    print(line, flush=True)
                try:                        # AVC_TRACK=1: the raw view count (counts only; record never raises)
                    mk = track.mark(self.headers, self.client_address[0])
                    track.record("view_raw", refs.ref_from_target(self.path), *mk)
                    funnel.hit(mk[1])       # A5, AVC_FUNNEL=1 and origins on: the burst window only (memory)
                except Exception:
                    pass
        except Exception:
            pass

    def _body(self, limit=MAX_BODY):
        raw = self.headers.get("Content-Length")
        if raw is None or not re.fullmatch(r"[0-9]{1,9}", raw.strip()):
            raise ValueError(BAD_FORM_MSG)     # missing, negative or non-numeric
        n = int(raw)
        if n > limit:
            raise ValueError("Request too large.")
        return self.rfile.read(n)

    def _bounded(self, limit):
        """Body of a route with its own limit, read in bounded chunks. An oversize body is drained (never held in
        memory) up to 8 MB so the client gets the answer, then refused."""
        raw = self.headers.get("Content-Length")
        if raw is None or not re.fullmatch(r"[0-9]{1,9}", raw.strip()):
            raise ValueError(BAD_FORM_MSG)
        n = int(raw)
        if n > limit:
            left = min(n, 8 * 1024 * 1024)
            while left > 0:
                chunk = self.rfile.read(min(65536, left))
                if not chunk:
                    break
                left -= len(chunk)
            self.close_connection = True
            raise ValueError("Request too large.")
        return self.rfile.read(n)

    def _agency(self, method):
        """Agency routes; False (nothing sent) while AIVIS_AGENCY is off or the path is not one of theirs."""
        u = urllib.parse.urlsplit(self.path)
        if not (u.path.startswith("/agency/") or (u.path.startswith("/r/") and u.path.endswith(".pdf"))):
            return False
        try:
            res = agency_web.handle(method, u.path, u.query, client_ip(self.headers, self.client_address[0]),
                                    self._bounded, Store())
        except Exception as e:
            opslog.log("agency_route_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
            res = (500, "application/json", b'{"error": "Something went wrong."}')
        if res is None:
            return False
        self._send(res[0], res[1], res[2], private=True)
        return True

    def _tool(self, method):
        """/tools/ai-crawler-check (crawler_check.py); False (nothing sent) while AVC_TOOLS_CRAWLER_CHECK is off or the path is
        not the tool's. The result page is noindex, no-store and no-referrer."""
        path = urllib.parse.urlsplit(self.path).path
        res = crawler_check.handle(method, path, client_ip(self.headers, self.client_address[0]), self._bounded,
                                   self._own_hosts())
        if res is None:
            return False
        code, body, view = res
        if view == "page":
            refs.record_page(self.path, path, run_dir(), save_line)
            ref = self._page_ref()
            self._send(code, "text/html; charset=utf-8", render_page(body, self._origin(), ref=ref), cache=not ref,
                       no_store=bool(ref))
        else:
            self._send(code, "text/html; charset=utf-8", render_page(body, self._origin(), counted=view == "result"),
                       private=True, robots="noindex, nofollow")
        return True

    def _token_gate(self, kind, token, remember=True):
        """True (and the answer sent) when this address is over the token-route limit, or the token was found unknown
        a short while ago. Known tokens pass."""
        if token_route_limited(client_ip(self.headers, self.client_address[0])):
            self._json(429, {"error": "Too many requests, try again in a minute."})
            return True
        if remember and is_unknown(kind, token):
            self._json(404, {"error": "not found"})
            return True
        return False

    def _sub(self, method):
        """The subscriber page and its unsubscribe (AVC_MONTHLY=1 only). False (nothing sent) when the flag is off or the
        path is not one of theirs, so the answer is then the same as on main. 30 requests a minute per address."""
        path = urllib.parse.urlsplit(self.path).path
        if not path.startswith("/sub/"):
            return False
        if not products.monthly_on():    # flag off: only a valid plan token is served; every other path is main's 404
            if self._token_gate("sub", path):
                return True
            if not monthly.token_known(Store(), path):
                remember_unknown("sub", path)
                return False
        if not monthly.limit_ok(client_ip(self.headers, self.client_address[0])):
            self._json(429, {"error": "Too many requests, try again in a minute."})
            return True
        try:
            res = monthly.route(method, path, Store(), lambda: self._bounded(MAX_BODY))
        except ValueError:
            raise
        except Exception as e:
            opslog.log("request_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
            res = (500, "application/json", b'{"error": "Something went wrong."}')
        if res is None:
            return False
        self._send(res[0], res[1], res[2], private=True)
        return True

    def _form(self):
        """The request body as a JSON object; anything else is a plain 400 that never quotes the parser."""
        raw = self._body()
        try:
            d = json.loads(raw.decode("utf-8"))
        except ValueError:
            raise ValueError(BAD_FORM_MSG) from None
        if not isinstance(d, dict):
            raise ValueError(BAD_FORM_MSG)
        return d

    def log_message(self, fmt, *args):   # request lines can carry data; log nothing
        pass

    def do_HEAD(self):
        self.do_GET()

    def _reserve_admin(self):
        """True when the request is allowed to go on; otherwise the refusal has been sent."""
        r = reserve_admin(self.headers, self.client_address[0])
        if r is None:
            return True
        self._json(r[0], {"ok": False, "error": r[1]} if r[0] != 404 else {"error": "not found"}, no_store=True)
        return False

    def _reserve_post(self):
        """POST /api/reserve: JSON or urlencoded. Stores one private record; no payment, no IP kept."""
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        html = ctype == "application/x-www-form-urlencoded" and "text/html" in (self.headers.get("Accept") or "")
        try:
            raw = self._body()
        except ValueError as e:
            return self._json(400, {"ok": False, "errors": {"form": str(e)}}, no_store=True)
        if ctype == "application/x-www-form-urlencoded":
            d = {k: v[0] for k, v in urllib.parse.parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True).items()}
        else:
            try:
                d = json.loads(raw.decode("utf-8"))
            except ValueError:
                d = None
            if not isinstance(d, dict):
                return self._json(400, {"ok": False, "errors": {"form": BAD_FORM_MSG}}, no_store=True)
        ip = client_ip(self.headers, self.client_address[0])
        if ratelimit.limited("reserve", ip, RESERVE_PER_HOUR, 3600):
            return self._json(429, {"ok": False, "errors": {"form": "Too many requests, try again later."}}, no_store=True)
        if str(d.get("website") or "").strip():         # honeypot: look successful, keep nothing
            ratelimit.note("reserve", ip)
            return self._reserve_reply(html, 200, {"ok": True, "id": uuid.uuid4().hex})
        rec, err = reserve_check(d)
        if err:                                         # nothing is stored, so a typo does not use up the hour's allowance
            return self._reserve_reply(html, 400, {"ok": False, "errors": err})
        ratelimit.note("reserve", ip)
        now = datetime.datetime.now(datetime.timezone.utc)
        rid = now.strftime("%Y%m%d") + "-" + uuid.uuid4().hex
        rec = {"id": rid, "at": now.isoformat(timespec="seconds"), **rec, "ref": refs.clean_ref(d.get("ref"))}   # no price: none is approved (CR-avc-copy-gaps A4)
        try:
            Store().put(f"reservations/{rid}.json", rec)
        except Exception as e:
            opslog.log("request_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
            return self._json(500, {"ok": False, "errors": {"form": "Something went wrong. Please try again."}}, no_store=True)
        notify_event("reservation", oid=rid, webhook=True)
        return self._reserve_reply(html, 200, {"ok": True, "id": rid})

    def _intake_accuracy(self):
        """POST /api/intake-accuracy (AVC_ACCURACY=1): JSON or urlencoded; its own body limit; D1 validation before payment.
        Stores an unpaid R1 intake and returns {order_id, status_url}. Nothing typed is echoed."""
        ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        raw = self._bounded(ACCURACY_MAX_BODY)
        if ctype == "application/x-www-form-urlencoded":
            q = urllib.parse.parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True)
            d = {k: (v if k in ("services", "hours") else v[0]) for k, v in q.items()}
        else:
            try:
                d = json.loads(raw.decode("utf-8"))
            except ValueError:
                d = None
            if not isinstance(d, dict):
                raise ValueError(BAD_FORM_MSG)
        for k, limit in ACCURACY_FIELD_MAX.items():
            if len(str(d.get(k) or "")) > limit:
                raise ValueError("One of the fields is too long.")
        try:
            facts = accuracy_facts(d)
        except _OrderError as e:
            raise ValueError(str(e)) from None
        oid, token = new_order(d, {"business": facts.business_name, "city": facts.city, "niche": facts.niche,
                                   "email": facts.email, "website": facts.website}, accuracy=facts.to_record())
        return self._json(200, {"order_id": oid, "status_url": "/status/" + token}, no_store=True)

    def _reserve_reply(self, html, code, obj):
        if not html:
            return self._json(code, obj, no_store=True)
        if obj.get("ok"):
            msg = _html.escape(RESERVE_OK)
            body = f"<h1>Thank you</h1><p>{msg}</p><p><a href=\"reserve.html\">Back</a></p>"
        else:
            items = "".join(f"<li>{_html.escape(m)}</li>" for m in obj["errors"].values())
            body = f"<h1>Please check the form</h1><ul>{items}</ul><p><a href=\"reserve.html\">Back</a></p>"
        page = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                '<title>Reserve</title><link rel="stylesheet" href="assets/style.css"></head><body><section><div class="wrap">'
                + body + "</div></section></body></html>")
        return self._send(code, "text/html; charset=utf-8", page.encode(), private=True)

    def _stats(self):
        """GET /api/stats: counts for the operator. 404 for everything but the flag on and the right token."""
        if not track.enabled() or not track.token_ok(self.headers):
            return self._json(404, {"error": "not found"})
        q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query, keep_blank_values=True,
                                                       max_num_fields=50).items()}
        if q.get("by") == "share" and share.on():      # CR-dist-2: share and badge counts
            code, obj = share.stats(q)
        elif "by" in q:               # CR-dist-1: the channel summary; AVC_ATTRIB off = the 404 of any unknown query
            if not attrib.on():
                return self._json(404, {"error": "not found"})
            code, obj = attrib.stats(q)
        else:
            code, obj = track.stats(q)
        return self._json(code, obj, no_store=True, extra=(("X-Robots-Tag", "noindex"),))

    def _own_hosts(self):
        """Our own host names for the attrib self-referrer rule: the Host header and AIVIS_PUBLIC_BASE_URL. Read only."""
        out = set()
        for o in (discovery.public_origin(self.headers.get("Host"), None, {}), discovery.public_origin()):
            h = urllib.parse.urlsplit(o).hostname if o else None
            if h:
                out.add(h)
        return out

    def _attrib(self, kind, ft, ref, internal=False, limited=False):
        """CR-dist-1: one event for the attribution rows (or once under excluded). Off: nothing is read. Never raises."""
        if not attrib.on():
            return
        try:
            internal = internal or self.headers.get(track.MARKER_HEADER) is not None
            attrib.event(kind, self.headers.get("User-Agent"), ft, ref, internal, limited, self._own_hosts())
        except Exception:
            pass

    def _share_get(self, path):
        """CR-dist-2: GET /s/<id> and /s/<id>/badge.svg. True when this request was answered."""
        m = re.fullmatch(r"/s/([^/]{1,64})(/badge\.svg)?", path)
        if not m:
            return False
        try:
            code, rec = share.load(Store(), m.group(1))
        except Exception as e:
            opslog.log("request_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
            code, rec = 500, None
        if code != 200:
            self._json(code, {"error": "gone" if code == 410 else "not found" if code == 404 else "Something went wrong."})
            return True
        ua = self.headers.get("User-Agent")
        if m.group(2):
            body, ctype, extra = share.badge(rec["named_in"], rec["answers"]), "image/svg+xml", share.BADGE_HEADERS
            if self.command == "GET":
                share.count("badge_load", ua, share.host_of(self.headers.get("Referer"), self._own_hosts()))
        else:
            body, ctype, extra = share.page(rec, SUPPORT_EMAIL), "text/html; charset=utf-8", share.PAGE_HEADERS
            if self.command == "GET":
                share.count("share_view", ua)
        self.send_response(200); self.send_header("Content-Type", ctype)
        for k, v in extra:
            if k != "X-Content-Type-Options":       # end_headers adds nosniff to every response
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)
        return True

    def _share_post(self):
        """CR-dist-2: POST /api/share {id, confirm: true} -> the link, the badge snippets and the removal code (once)."""
        d = self._form()
        job = d.get("id") if isinstance(d.get("id"), str) else ""

        def status(j):
            prune_jobs()
            with LOCK:
                return JOBS.get(j, {}).get("status") if re.fullmatch(r"[a-f0-9-]{36}", j or "") else None
        code, obj = share.create(job, d, client_ip(self.headers, self.client_address[0]), Store(), status)
        if code == 200:
            share.count("share_create", self.headers.get("User-Agent"))
        return self._json(code, obj, no_store=True)

    def _agent_get(self, path):
        """AVC_AGENT_CONNECT=1: poppy.json, its task list, the filled-in order page; /mcp takes POST only."""
        if path == agent_connect.MCP_PATH:
            self._json(405, {"error": "Use POST."}, extra=(("Allow", "POST"),))
        elif path in (agent_connect.POPPY_PATH, agent_connect.TASKS_PATH) and self._origin().startswith("https://"):
            fn = agent_connect.poppy if path == agent_connect.POPPY_PATH else agent_connect.tasks
            self._json(200, fn(self._origin()), extra=(("Cache-Control", "public, max-age=300"),))
        elif path == agent_connect.ORDER_PATH:      # the address holds the business details: private, never counted
            page = agent_connect.order_page(urllib.parse.urlsplit(self.path).query)
            self._send(200, "text/html; charset=utf-8", render_page(page, self._origin(), counted=False), private=True)
        else:
            return False
        return True

    def _agent_post(self):
        code, obj = agent_connect.post(self, client_ip(self.headers, self.client_address[0]), self._origin(), clean)
        if obj is not None:
            return self._json(code, obj, no_store=True)
        self.send_response(code); self.send_header("Content-Length", "0"); self.end_headers()

    def _go(self, key):
        """GET /go/<key>: a 200 page with one plain link to that Polar checkout (only a key the site shows right now),
        reference_id added when the request has a valid ref. Never a redirect, so a crawler, link checker or `curl -L`
        can not open a Polar checkout session (INC-2026-12-13-01). Nothing of the destination comes from the request.
        One checkout_click per GET from a non-bot with the flag on."""
        url = products.go_links().get(key)        # the on-sale registry: a key not in it is a 404
        if not url or not products.checkout_url_ok(url):     # buy.polar.sh; on the test instance the Polar sandbox only
            return self._json(404, {"error": "not found"})
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query, keep_blank_values=True, max_num_fields=50)
        ref = ""
        for name in ("ref", "reference_id"):       # app.js appends reference_id to its link; the ref= form is the main one
            ref = refs.clean_ref((q.get(name) or [""])[0])
            if ref:
                break
        dest = url + ("?" if "?" not in url else "&") + "reference_id=" + urllib.parse.quote(ref, safe="") if ref else url
        if self.command == "GET" and not track.is_bot(self.headers.get("User-Agent")):
            track.record("checkout_click", ref, *track.mark(self.headers, self.client_address[0]))
        if self.command == "GET":       # CR-dist-1: reads only ft= of the query (off: nothing)
            self._attrib("checkout_click", (q.get("ft") or [""])[0], ref, track.mark(self.headers, self.client_address[0])[0])
        if funnel.on():                 # A5: the filtered count beside the raw one (GET and HEAD; raw above unchanged)
            funnel.click(self.command, self.headers, ref, track.mark(self.headers, self.client_address[0]))
        self._send(200, "text/html; charset=utf-8", go_page(dest), private=True)

    def _beacon(self):
        """POST /api/t: one page view from track.js. Flag off: 404. Flag on: always 204 and an empty body."""
        if not track.enabled():
            return self._json(404, {"error": "not found"})
        try:
            raw = self.headers.get("Content-Length") or ""
            n = int(raw) if re.fullmatch(r"[0-9]{1,9}", raw.strip()) else -1
            if not 0 <= n <= 512:
                self.close_connection = True        # an oversize or unreadable body is not read
            else:
                body = self.rfile.read(n)
                if not track.beacon_limited(client_ip(self.headers, self.client_address[0])):   # address: this limit only
                    d = json.loads(body.decode("utf-8"))
                    if (isinstance(d, dict) and d.get("k") == "view" and beacon_path_ok(d.get("p"))
                            and not track.is_bot(self.headers.get("User-Agent"))):
                        track.record("view", d.get("ref"), *track.mark(self.headers, self.client_address[0]))
                        if funnel.on():     # A5: the same view under its fixed page bucket
                            funnel.page(d.get("p"), d.get("ref"), track.mark(self.headers, self.client_address[0]))
                    if isinstance(d, dict) and d.get("k") == "view" and beacon_path_ok(d.get("p")):
                        self._attrib("view", d.get("ft"), d.get("ref"), track.mark(self.headers, self.client_address[0])[0])
                else:
                    self._attrib("view", "", "", limited=True)
        except Exception:
            pass
        self.send_response(204); self.send_header("Cache-Control", "no-store"); self.end_headers()

    def do_DELETE(self):
        path = urllib.parse.urlsplit(self.path).path
        m = re.fullmatch(r"/api/share/([^/]{1,64})", path)
        if m and share.on():                # CR-dist-2: the removal code, or the operator's stats bearer
            try:
                code, obj = share.delete(Store(), m.group(1), self.headers, track.token_ok(self.headers))
            except Exception as e:
                opslog.log("request_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
                code, obj = 500, {"error": "Something went wrong."}
            return self._json(code, obj, no_store=True)
        m = re.fullmatch(r"/api/reservations/(.*)", path)
        if not m:
            return self._json(404, {"error": "not found"})
        if not self._reserve_admin():
            return
        rid = m.group(1)
        if not RESERVE_ID.fullmatch(rid):
            return self._json(400, {"ok": False, "error": "bad id"}, no_store=True)
        try:
            gone = Store().delete(f"reservations/{rid}.json")
        except Exception as e:
            opslog.log("request_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
            return self._json(500, {"ok": False, "error": "Something went wrong."}, no_store=True)
        return self._json(200 if gone else 404, {"ok": gone} if gone else {"ok": False, "error": "not found"}, no_store=True)

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        if path in ("/health", "/healthz"):     # public: liveness only, no setting (Polar compliance CR, 12 Dec 2026)
            try:
                attrib.exclude("health")        # CR-dist-1: counted once as excluded, never a visitor (off: nothing)
            except Exception:
                pass
            return self._json(200, {"ok": True})
        if path == HEALTH_FULL_PATH:
            if not operator_local(self.headers, self.client_address[0]):
                return self._json(404, {"error": "not found"})
            return self._json(200, health(), no_store=True)
        base = redirect_base()
        if base:                    # before any page render, so a redirected hit never logs a PV line
            return self._redirect(base)
        if path == "/api/stats":
            return self._stats()
        m = re.fullmatch(r"/go/([A-Za-z0-9]{1,40})", path)
        if m:
            return self._go(m.group(1))
        loc = legal_links.location(self.path)
        if loc:
            return legal_links.send(self, loc)
        if path == "/robots.txt":
            if testmode.on():       # the test host is never crawled
                return self._send(200, "text/plain; charset=utf-8", testmode.ROBOTS_TXT.encode())
            return self._send(200, "text/plain; charset=utf-8", discovery.robots_txt(self._origin()).encode(), cache=True)
        if path == "/sitemap.xml":
            return self._send(200, "application/xml; charset=utf-8", discovery.sitemap_xml(self._origin()).encode(), cache=True)
        if path == "/llms.txt":
            return self._send(200, "text/plain; charset=utf-8", discovery.muse_words(discovery.llms_txt(self._origin())).encode(), cache=True)
        if agent_connect.on() and self._agent_get(path):       # off = the 404 of any unknown path
            return
        if path == "/api/reservations":
            if not self._reserve_admin():
                return
            try:
                rows = reservation_list(Store())
            except Exception as e:
                opslog.log("request_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
                return self._json(500, {"ok": False, "error": "Something went wrong."}, no_store=True)
            return self._json(200, {"ok": True, "count": len(rows), "reservations": rows}, no_store=True)
        if path == "/for" or path.startswith("/for/"):     # trade pages: allow-listed slugs only
            m = re.fullmatch(r"/for/([a-z0-9-]{1,80})", path)
            page = discovery.trade_page(m.group(1), self._origin()) if m else None
            if page is None:
                return self._json(404, {"error": "not found"})
            refs.record_page(self.path, path, run_dir(), save_line)
            ref = self._page_ref()
            return self._send(200, "text/html; charset=utf-8", render_page(page, self._origin(), ref=ref),
                              cache=not ref, no_store=bool(ref))
        r = answer_index.route(path, self.headers)
        if r:
            st, ctype, body = r
            if st != 200:
                return self._json(404, {"error": "not found"})
            refs.record_page(self.path, path, run_dir(), save_line)
            ref = self._page_ref()
            return self._send(200, ctype, render_page(body, self._origin(), ref=ref), no_store=bool(ref))
        r = cities.route(path, self.headers)
        if r:
            st, ctype, body = r
            if st != 200:
                return self._json(404, {"error": "not found"})
            if ctype.startswith("text/html"):          # /city and /city/<slug>, not card.svg
                refs.record_page(self.path, path, run_dir(), save_line)
                ref = self._page_ref()
                return self._send(200, ctype, render_page(body, self._origin(), ref=ref), no_store=bool(ref))
            return self._send(200, ctype, body)
        m = re.fullmatch(r"/api/check/([a-f0-9-]{36})", path)
        if m:
            prune_jobs()
            with LOCK:
                j = JOBS.get(m.group(1))
                out = dict(j) if j is not None else {"status": "unknown"}
                for k in LIVE_KEYS:         # the visitor who asked gets them once; nothing keeps them after that
                    (j or {}).pop(k, None)
            if freemium.on():       # the teaser again while the job is in memory; never the gated part
                out = freemium.poll_view(m.group(1), out)
            return self._json(200, out)
        m = re.fullmatch(r"/r/([A-Za-z0-9_-]{22,100})\.pdf", path)
        if m:
            if self._token_gate("pdf", m.group(1), remember=False):     # an agency pdf may be served below: no unknown cache
                return
            try:
                data = delivery.report_pdf(Store(), m.group(1))
            except Exception as e:
                opslog.log("pdf_error", "error", error=type(e).__name__, message="pdf error: " + type(e).__name__)
                data = None
            if data:
                return self._send(200, "application/pdf", data, private=True)
        if self._agency("GET"):
            return
        if self._tool(self.command):
            return
        if self._sub(self.command):
            return
        m = re.fullmatch(r"/(r|status)/(.*)", path)
        if m:
            if self._token_gate(m.group(1), m.group(2)):
                return
            try:
                st = Store()
                page = (delivery.report_html if m.group(1) == "r" else delivery.status_page)(st, m.group(2))
            except Exception as e:
                opslog.log("request_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
                page = None
            if page is None:
                remember_unknown(m.group(1), m.group(2))
                return self._json(404, {"error": "not found"})
            return self._send(200, "text/html; charset=utf-8", page.encode(), private=True)
        m = re.fullmatch(r"/free/(FREE-[a-f0-9]{8,32})", path)
        if m:
            if self._token_gate("free", m.group(1)):
                return
            try:
                text = Store().get_text(free_report_path(m.group(1)))
            except Exception as e:
                opslog.log("request_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
                text = None
            if text is None:        # links made before the reports moved to the private store
                p = os.path.join(run_dir(), "free-checks", m.group(1), "report.html")
                if not os.path.isfile(p):
                    p = os.path.join(DATA, "free-checks", m.group(1), "report.html")
                if os.path.isfile(p):
                    with open(p, encoding="utf-8") as fh:
                        text = fh.read()
            if text is None:
                remember_unknown("free", m.group(1))
                return self._json(404, {"error": "not found"})
            return self._send(200, "text/html; charset=utf-8", text.encode(), private=True, robots="noindex")
        if share.on() and self._share_get(path):       # CR-dist-2: off = the 404 of any unknown path
            return
        if normalize_path(self.path) in ("assets/agent.js", "assets/order.js") and not agent_connect.on():
            return self._json(404, {"error": "not found"})
        if normalize_path(self.path) == "assets/share.js":     # CR-dist-2: only inside app.js, and only when on
            return self._json(404, {"error": "not found"})
        if normalize_path(self.path) == "assets/track.js" and not track.enabled():
            return self._json(404, {"error": "not found"})
        if normalize_path(self.path) == "assets/attrib.js":    # CR-dist-1: only inside track.js, and only when on
            return self._json(404, {"error": "not found"})
        if normalize_path(self.path) == "assets/track.js" and attrib.on():
            with open(os.path.join(HERE, "assets", "attrib.js"), "rb") as a, open(os.path.join(HERE, "assets", "track.js"), "rb") as t:
                return self._send(200, "text/javascript; charset=utf-8", a.read() + b"\n" + t.read())
        if normalize_path(self.path) == "assets/accuracy.js" and not products.accuracy_on():     # R1: off = unknown path
            return self._json(404, {"error": "not found"})
        if normalize_path(self.path) == "assets/config.js":
            return self._send(200, "application/javascript; charset=utf-8", config_js(), private=False, no_store=True)
        if normalize_path(self.path) == "assets/app.js" and (freemium.on() or share.on()):
            parts = ["app.js"] + (["freemium-gate.js"] if freemium.on() else []) + (["share.js"] if share.on() else [])
            js = []         # AVC_FREEMIUM_UI=1: the gate; AVC_SHARE=1: the share box (CR-dist-2)
            for name in parts:
                with open(os.path.join(HERE, "assets", name), "rb") as fh:
                    js.append(fh.read())
            return self._send(200, "text/javascript; charset=utf-8", b"\n".join(js))
        f = public_file(self.path)
        if f is None:
            return self._json(404, {"error": "not found"})
        ctype = mimetypes.guess_type(f)[0] or "application/octet-stream"
        if ctype.startswith("text/"):
            ctype += "; charset=utf-8"
        with open(f, "rb") as fh:
            body = fh.read()
        if f.endswith(".html"):
            name = os.path.basename(f)
            if name == "agency.html":       # served only with AIVIS_AGENCY=1 (public_file): the pack table and Buy buttons
                body = agency_web.bundle_page(body)
            private = name == "agency-thanks.html"      # the pack checkout success page: no ref, no count, no hit log
            ref = refs.ref_from_target(self.path) if track.enabled() and not private else ""
            body = render_page(body, self._origin(), counted=not private, ref=ref)
            if name == "index.html" and not discovery.preview_on():     # CR-dist-1 C: `/` only
                body = attrib.gsc_meta(body)
            if not private:
                refs.record_hit(self.path, f, HERE, run_dir(), save_line)
            if ref:                 # this body carries one visitor's ref: it must never be cached for another
                return self._send(200, ctype, body, no_store=True)
        return self._send(200, ctype, body)

    def _unlock(self, job_id):
        """POST /api/check/<id>/unlock (AVC_FREEMIUM_UI=1): email + consent give the gated part of that check, from memory.
        Flag off: 404. The stored lead gets email, consent and time only; nothing gated is written anywhere."""
        if not freemium.on():
            return self._json(404, {"error": "not found"})
        d = self._form()                                    # body limit MAX_BODY; a plain 400 otherwise
        t = clock()
        if not freemium.unlock_allowed(client_ip(self.headers, self.client_address[0]), t):
            return self._json(429, {"error": BUSY_MSG}, no_store=True)
        email, err, trap = freemium.validate(d)
        if err:
            return self._json(400, {"error": err}, no_store=True)
        if trap:                                            # honeypot: the shape of a success, nothing stored or returned
            return self._json(200, freemium.EMPTY, no_store=True)
        h = freemium.take(job_id, t)
        if h is None:
            return self._json(404, {"error": freemium.EXPIRED_MSG, "status": "expired"}, no_store=True)
        store = Store()
        fields = {"email": email, "consent": True, "consent_at": datetime.datetime.now(datetime.timezone.utc)
                  .strftime("%Y-%m-%dT%H:%M:%SZ"), "ref": h["ref"]}
        lead = store.get(h["lead"])[0] if h["lead"] else None
        if isinstance(lead, dict):
            store.put(h["lead"], {**lead, **fields}, overwrite=True)
        else:                                               # no lead file for this check: write one with the same fields
            store.put(lead_path(), {**h["req"], **fields, "at": datetime.datetime.now().isoformat(timespec="seconds"),
                                    "result": "unlock"})
        if freemium.mark_counted(job_id):                   # once per job; not when the check form already had an email
            marked, _ = track.mark(self.headers, self.client_address[0])
            track.record("check_done_email", h["ref"], bool(h.get("internal")) or marked, h.get("origin"))
        return self._json(200, freemium.unlocked(h), no_store=True)

    def do_POST(self):
        try:
            if self._agency("POST") or self._sub("POST"):
                return
            if self._tool("POST"):
                return
            if self.path == "/api/t":
                return self._beacon()
            if freeze_on() and self.path in ("/api/polar/webhook", "/api/intake", "/api/intake-accuracy", "/api/test/order"):
                return frozen_json(self)
            if self.path == "/api/polar/webhook":
                hdr = {k.lower(): v for k, v in self.headers.items()}
                code, obj = handle_polar(hdr, self._body(MAX_HOOK_BODY))
                return self._json(code, obj)
            if self.path == "/api/test/order":
                if not testmode.token_ok(self.headers):      # before the body is read: nothing is learned without the token
                    return self._json(404, {"error": "not found"})
                code, obj = test_order_endpoint(self.headers, self._body(), self._origin())
                return self._json(code, obj, no_store=True)
            if paid_only.on() and self.path == "/api/check":       # before the body is read: no provider is called
                return self._json(410, {"error": paid_only.API_MESSAGE})
            m = re.fullmatch(r"/api/check/([a-f0-9-]{36})/unlock", self.path)
            if m:
                return self._unlock(m.group(1))
            if self.path == "/api/check" and testmode.instance():     # the test host: stored-answer scenarios, nothing counted or kept
                req = clean(self._form())
                if not admit_check(client_ip(self.headers, self.client_address[0]), False):
                    return self._json(429, {"error": BUSY_MSG})
                job = str(uuid.uuid4())
                with LOCK:
                    JOBS[job] = {"status": "running"}; JOB_META[job] = {"ip": "test", "started": clock()}
                threading.Thread(target=free_job, args=(job, {**req, "_test": True}), daemon=True).start()
                return self._json(200, {"status": "queued", "id": job, "prompts": FREE_QUESTIONS, "eta_min": 1,
                                        "niche_label": get_niche(req["niche"]).plural, "test": True})
            if self.path == "/api/check":
                body = self._form()
                req = clean(body)
                ip = client_ip(self.headers, self.client_address[0])
                r = instant(req)
                if FREE_RUN and not r:      # the test token does not skip these
                    why = free_refusal()
                    if why == "daily_cap_reached":
                        return self._json(503, {"error": DAILY_MSG, "reason": why})
                    if why == "cap_reached":
                        return self._json(503, {"error": UNAVAILABLE_MSG})
                bypass = bypass_ok(self.headers)
                dkey = None
                if freemium.on() and FREE_RUN and not r and not bypass:
                    # one free check per business + city + category per address per UTC day: the same one again gets
                    # today's result while it is still in memory, else the busy message (nothing is stored across visitors)
                    dkey = freemium.check_key(ip, req, clock())
                    again = freemium.repeat_job(dkey, job_alive)
                    if again:
                        return self._json(200, {"status": "queued", "id": again, "prompts": FREE_QUESTIONS, "eta_min": 1,
                                                "niche_label": get_niche(req["niche"]).plural})
                    prev = freemium.DAILY.get(dkey)
                    if prev and JOBS.get(prev, {}).get("status") not in ("failed", "unavailable", "partial"):
                        return self._json(429, {"error": BUSY_MSG})
                mark = track.mark(self.headers, self.client_address[0], bypass)      # (internal, origin); off: (False, None)
                if bypass:
                    ip = "bypass"               # never counted against a real visitor's address
                elif not admit_check(ip, FREE_RUN and not r):
                    return self._json(429, {"error": BUSY_MSG})
                rec = {**req, "at": datetime.datetime.now().isoformat(timespec="seconds"), "ip": ip,
                       "ref": refs.clean_ref(body.get("ref"))}
                if not req["consent"]:
                    rec["email"] = ""   # QA 13 Dec 2026: no email is stored without an explicit consent: true
                if bypass:
                    rec["bypass"] = True
                    _res = "instant" if r else "free-run" if FREE_RUN else "saved"
                    opslog.log("bypass_used", "info", at=rec["at"], route="/api/check", result=_res,
                               message=f"bypass_used at={rec['at']} route=/api/check result={_res}")
                lp = lead_path()
                if r:
                    track.record("check_start", rec["ref"], *mark)
                    self._attrib("check_start", body.get("ft"), rec["ref"], mark[0] or bypass)
                    track_done(rec["ref"], bool(req["email"]), *mark)
                    try:
                        save_lead({**rec, "result": "instant"}, lp)
                    except Exception as e:
                        opslog.log("lead_save_failed", "error", error=type(e).__name__, message="lead save failed: " + type(e).__name__)
                    if freemium.on():           # the same teaser and gate; the rest of the summary stays in memory
                        r = freemium.gate_instant(str(uuid.uuid4()), r, {**req, "_lead": lp}, rec["ref"], asked_on(), clock(),
                                                  bool(req["email"]), lp, *mark)
                    return self._json(200, r)
                if FREE_RUN:
                    if not free_caps.LEDGER.claim_check():      # one daily slot per real free-run job
                        return self._json(503, {"error": DAILY_MSG, "reason": "daily_cap_reached"})
                    track.record("check_start", rec["ref"], *mark)
                    self._attrib("check_start", body.get("ft"), rec["ref"], mark[0] or bypass)
                    job = str(uuid.uuid4())
                    with LOCK:
                        JOBS[job] = {"status": "running"}; JOB_META[job] = {"ip": ip, "started": clock()}
                    if dkey is not None:
                        freemium.remember_check(dkey, job)
                    threading.Thread(target=free_job, args=(job, {**req, "_track": (rec["ref"], bool(req["email"])), "_mark": mark, "_lead": lp}),
                                     daemon=True).start()
                    try:
                        save_lead({**rec, "result": "free-run", "job": job}, lp)
                    except Exception as e:
                        opslog.log("lead_save_failed", "error", error=type(e).__name__, message="lead save failed: " + type(e).__name__)
                    return self._json(200, {"status": "queued", "id": job, "prompts": FREE_QUESTIONS, "eta_min": 1,
                                            "niche_label": get_niche(req["niche"]).plural})
                track.record("check_start", rec["ref"], *mark)
                self._attrib("check_start", body.get("ft"), rec["ref"], mark[0] or bypass)
                save_lead({**rec, "result": "saved"})
                return self._json(200, {"status": "saved"})
            if self.path == "/api/share" and share.on():       # CR-dist-2: off = the 404 of any unknown path
                return self._share_post()
            if self.path == agent_connect.MCP_PATH and agent_connect.on():
                return self._agent_post()
            if self.path == "/api/reserve":
                return self._reserve_post()
            if self.path == "/api/intake-accuracy" and products.accuracy_on():     # off: the 404 of any unknown path
                return self._intake_accuracy()
            if self.path == "/api/intake":
                d = self._form()
                oid, token = new_order(d, clean(d))
                return self._json(200, {"status": "received", "order_id": oid, "status_url": "/status/" + token})
            return self._json(404, {"error": "not found"})
        except ValueError as e:
            return self._json(400, {"error": str(e)})
        except Exception as e:
            opslog.log("request_error", "error", error=type(e).__name__, message="error: " + type(e).__name__)
            return self._json(500, {"error": "Something went wrong."})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")))
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--free-run", action="store_true"); a = ap.parse_args()
    # On Render (PORT is set by the platform) listen on all interfaces.
    if os.environ.get("PORT") and a.host == "127.0.0.1":
        a.host = "0.0.0.0"
    FREE_RUN = a.free_run or os.environ.get("AIVIS_FREE_RUN") == "1"
    _refused = testmode.startup_problems()      # test instance vs production settings: names only, never a value
    if _refused:
        print("refusing to start: " + "; ".join(_refused), file=sys.stderr)
        sys.exit(2)
    print(f"listening on http://{a.host}:{a.port}  (free-run={'on' if FREE_RUN else 'off'})")
    check_run_dir()
    start_maintenance()
    import atexit, signal
    atexit.register(track.flush)                            # clean shutdown: the last counts reach the disk
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))   # sys.exit runs atexit
    http.server.ThreadingHTTPServer((a.host, a.port), H).serve_forever()
