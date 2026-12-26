"""CR-avc-free-tool-ai-crawler-check-2026-12-19: the one free tool page, /tools/ai-crawler-check. Switch AVC_TOOLS_CRAWLER_CHECK
(exact '1', read at request time), off: every path here is the normal 404 and nothing is in sitemap.xml or llms.txt.

It reads ONE file, https://<domain>/robots.txt (http only when typed), through safe_fetch.fetch_robots (every R2-SSRF
check, unchanged) and says, per known AI crawler (signals.AI_BOTS), whether robots.txt allows or blocks the site root,
with the deciding rule (robots_rules.py, RFC 9309). No AI call, no score, nothing about whether assistants name anyone.

Layers: handle() is the controller (route, form, limits, HTML), check() the service, the in-memory cache the repository.
Privacy: the typed domain is never logged or stored with an address; the cache holds domain -> result only, in memory,
for CACHE_SECONDS. Rate limits (site/ratelimit.py) key on the client address only, in memory. No cookie.
Counting: the page and the result page carry the usual track.js beacon (server.render_page), so a tool view and a tool
check are page views of PATH and CHECK_PATH (funnel buckets `tool` and `tool_check`, attrib landing path), with the same
outside-visitor rules as every page."""
import os, re, sys, threading, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
sys.path.insert(0, HERE)
import _libpath                         # noqa: E402,F401
import opslog                           # noqa: E402
import cities                           # noqa: E402  (shared head and footer of the generated pages)
import discovery                        # noqa: E402  (nav, the $149 link, the price)
import paid_only                        # noqa: E402
import ratelimit                        # noqa: E402
import share                            # noqa: E402  (ORIGIN: the public site)
from aivis import robots_rules, safe_fetch      # noqa: E402

PATH = "/tools/ai-crawler-check"
CHECK_PATH = PATH + "/check"            # the form's POST target; its page is the result (noindex, never cached)
CANONICAL = share.ORIGIN + PATH
PER_IP, PER_IP_WINDOW = 10, 600         # checks per client address per 10 minutes
GLOBAL_PER_MINUTE = 30                  # robots.txt fetches per minute, all visitors together (cache hits not counted)
CACHE_SECONDS, CACHE_MAX = 600, 1000
MAX_INPUT, MAX_BODY = 300, 2048
UTM = "utm_source=ai-crawler-check&utm_medium=tool"
OWN_DOMAINS = ("answertrackerai.com",)  # our own sites and every subdomain: never fetched
NET = {}                                # tests only: resolver, connector, tls_wrapper, clock for safe_fetch
mono = time.monotonic                   # tests replace this

TITLE = "AI crawler check: does your robots.txt block GPTBot, ClaudeBot and other AI crawlers?"
DESC = ("Free check of one site's public robots.txt: does it allow or block GPTBot, OAI-SearchBot, ChatGPT-User, "
        "PerplexityBot, ClaudeBot and Google-Extended? robots.txt only.")
LIMITS = ("This checks robots.txt only.",
          "robots.txt is a voluntary rule that crawlers choose to follow, and it is one piece of the picture.",
          "It does not tell you whether AI assistants mention or recommend your business.",
          "Some sites block AI crawlers at the firewall or CDN; this check cannot see that.",
          "It is not legal, security or SEO advice.")
ABOUT = {"GPTBot": "OpenAI, collects content for model training",
         "OAI-SearchBot": "OpenAI, builds the ChatGPT search index",
         "ChatGPT-User": "OpenAI, fetches a page when a ChatGPT user asks; because a user starts it, robots.txt rules may not apply",
         "PerplexityBot": "Perplexity, builds its search index",
         "ClaudeBot": "Anthropic, collects content for model training",
         "Google-Extended": "Google, a robots.txt token for Gemini training and grounding, not Google Search"}
_REASONS = {"error:dns": "the domain name did not resolve", "error:timeout": "the site took too long to answer",
            "error:tls": "the secure connection failed", "error:connect": "the site could not be reached",
            "error:http": "the site sent a response we could not read", "blocked:redirect_limit":
            "it redirected more than 3 times", "error:unexpected": "something went wrong on our side"}
_INPUT_MSG = {"blocked:scheme": "Only http and https addresses can be checked.",
              "blocked:port": "Only the standard web ports can be checked.",
              "blocked:userinfo": "Remove the user name or password from the address.",
              "blocked:host": "That does not look like a public domain name. Type one like example.com."}


def on():
    return os.environ.get("AVC_TOOLS_CRAWLER_CHECK") == "1" and not paid_only.on()


def public_paths():
    """sitemap.xml / llms.txt: the tool page only while the switch is on (never the result path)."""
    return [PATH] if on() else []


def beacon_path(p):
    """The beacon may count these paths (the view and the result) only while the switch is on."""
    return on() and p in (PATH, CHECK_PATH)


class InputError(ValueError):
    pass


# ---------------------------------------------------------------- input
def _own(host, own_hosts=()):
    return any(host == d or host.endswith("." + d) for d in (*OWN_DOMAINS, *own_hosts))


def normalise(text, own_hosts=()):
    """Typed domain or URL -> (scheme://host, host). Raises InputError with a plain message. Only the host is kept."""
    t = text.strip() if isinstance(text, str) else ""
    if not t:
        raise InputError("Type a domain, for example example.com.")
    if len(t) > MAX_INPUT:
        raise InputError("That is too long. Type just the domain, for example example.com.")
    if re.search(r"[\s\x00-\x1f\x7f\\<>\"'`{}|^]", t):
        raise InputError("That has characters a domain cannot have. Type one like example.com.")
    if "://" in t:
        scheme = t.split("://", 1)[0].lower()
        if scheme not in ("http", "https"):
            raise InputError(_INPUT_MSG["blocked:scheme"])
    elif re.match(r"[a-z][a-z0-9+.-]*:(?!\d)", t, re.I):          # mailto:, ftp: and the like (host:port is not one)
        raise InputError(_INPUT_MSG["blocked:scheme"])
    else:
        scheme, t = "https", "https://" + t
    netloc = urllib.parse.urlsplit(t).netloc
    if "@" in netloc:
        raise InputError(_INPUT_MSG["blocked:userinfo"])
    try:
        scheme, host, _port, _path = safe_fetch.parse_url(f"{scheme}://{netloc}/")
    except safe_fetch.FetchError as e:
        raise InputError(_INPUT_MSG.get(e.code, _INPUT_MSG["blocked:host"])) from None
    if _own(host, own_hosts):
        raise InputError("This tool checks other sites, not this one.")
    return f"{scheme}://{host}", host


# ---------------------------------------------------------------- repository: the short in-memory cache
_CACHE, _CLOCK = {}, threading.Lock()


def _cache_get(key):
    with _CLOCK:
        got = _CACHE.get(key)
        if got and mono() - got[0] < CACHE_SECONDS:
            return got[1]
        _CACHE.pop(key, None)
        return None


def _cache_put(key, result):
    with _CLOCK:
        now = mono()
        if len(_CACHE) >= CACHE_MAX:
            for k in [k for k, v in _CACHE.items() if now - v[0] >= CACHE_SECONDS] or list(_CACHE)[:CACHE_MAX // 10]:
                del _CACHE[k]
        _CACHE[key] = (now, result)


def reset():
    """Tests only: forget the cache."""
    with _CLOCK:
        _CACHE.clear()


# ---------------------------------------------------------------- service
def _looks_html(body):
    head = body[:512].lstrip().lower()
    return head.startswith((b"<!doctype html", b"<html")) or b"<html" in head[:200]


def classify(status, body):
    """(status, body) of the robots.txt request -> result dict (no fetch here)."""
    if 200 <= status < 300:
        if _looks_html(body):
            return {"kind": "unread", "reason": "the address returned a web page, not a robots.txt file"}
        truncated = len(body) >= safe_fetch.ROBOTS_CAP
        v = robots_rules.check_root(body, truncated)
        return {"kind": "ok", "status": status, "empty": not body.strip(), "truncated": truncated,
                "verdicts": [(x.bot, x.allowed, x.rule, x.group) for x in v]}
    if status in (404, 410):
        return {"kind": "none", "status": status,
                "verdicts": [(b, True, None, "none") for b in robots_rules.AI_BOTS]}
    return {"kind": "unread", "reason": f"the site answered with status {status}"}


def check(url):
    """-> result dict for scheme://host; None when the global fetch cap is reached. Cached by URL only."""
    got = _cache_get(url)
    if got is not None:
        return got
    if ratelimit.limited("crawler_check_all", "all", GLOBAL_PER_MINUTE):
        return None
    ratelimit.note("crawler_check_all", "all")
    try:
        res = classify(*safe_fetch.fetch_robots(url, **NET))
    except safe_fetch.FetchError as e:
        if e.code == "blocked:address":
            res = {"kind": "refused", "reason": "the domain points to a private or reserved network address, "
                                                "so we do not fetch it"}
        elif e.code.startswith("blocked:") and e.code != "blocked:redirect_limit":
            res = {"kind": "refused", "reason": "a redirect pointed somewhere we do not fetch"}
        else:
            res = {"kind": "unread", "reason": _REASONS.get(e.code, _REASONS["error:unexpected"])}
    except Exception as e:                                      # noqa: BLE001 - never the domain in a log
        opslog.log("crawler_check_error", "error", error=type(e).__name__, message="crawler check error: " + type(e).__name__)
        res = {"kind": "unread", "reason": _REASONS["error:unexpected"]}
    _cache_put(url, res)
    return res


# ---------------------------------------------------------------- HTML
e = cities.e


def _cta():
    """The free quick check and the $149 check. Buy button: data-pay right before href (render_page makes it /go/ when
    tracking is on; never a raw checkout link then)."""
    return ('<div class="card"><h2>Want to know if AI assistants actually name your business?</h2>'
            '<p>This page cannot tell you that. The free quick check asks one AI model, once, which businesses it would '
            'name for your trade and city. The AI Visibility Check asks ChatGPT, Gemini and Claude many questions '
            'and gives you a fix list.</p>'
            f'<p><a class="btn ghost" href="/?{e(UTM)}#check">Run the free quick check</a></p>'
            f'<p><a class="btn" data-pay="payLinkCheck" href="{discovery.PAY_URL()}">Get the full report \u2014 '
            f'${discovery.CHECK_PRICE}</a></p>'
            f'<p class="small"><a href="/sample-report.html?{e(UTM)}">See a sample report</a> \u00b7 '
            '<a href="/refunds.html">Refund policy</a></p></div>')


def _form(value=""):
    return (f'<form method="post" action="{CHECK_PATH}" class="card">'
            '<label for="domain">Your website</label>'
            f'<input id="domain" name="domain" required maxlength="{MAX_INPUT}" autocomplete="url" inputmode="url" '
            f'placeholder="example.com" value="{e(value)}">'
            '<p><button class="btn" type="submit">Check robots.txt</button></p>'
            '<p class="small">We read only https://&lt;your domain&gt;/robots.txt. We keep the result in memory for 10 '
            'minutes so a repeat check is quick, with no record of who asked.</p></form>')


def _limits():
    return "<ul>" + "".join(f"<li>{e(x)}</li>" for x in LIMITS) + "</ul>"


def _rule_text(v):
    bot, allowed, rule, group = v
    who = f"User-agent: {bot}" if group == "named" else "User-agent: *"
    if rule is None:
        return "no rule for the site root" if group != "none" else "no group applies"
    return f"{who} \u2192 {rule[0].capitalize()}: {rule[1]}"


def _result(res, host):
    if res["kind"] in ("unread", "refused"):
        verb = "We could not read" if res["kind"] == "unread" else "We did not fetch"
        return (f'<div class="card"><h2>{verb} robots.txt for {e(host)}</h2><p>Reason: {e(res["reason"])}.</p>'
                '<p>So we cannot say whether AI crawlers are allowed or blocked. This is not the same as "allowed".</p></div>')
    rows = "".join(f"<tr><td>{e(v[0])}<br><span class='small'>{e(ABOUT.get(v[0], ''))}</span></td>"
                   f"<td><b>{'Allowed' if v[1] else 'Blocked'}</b></td><td><code>{e(_rule_text(v))}</code></td></tr>"
                   for v in res["verdicts"])
    if res["kind"] == "none":
        lead = (f"{e(host)} has no robots.txt (the site answered {res['status']}). With no file, robots.txt does not "
                "block any crawler.")
    else:
        blocked = sum(1 for v in res["verdicts"] if not v[1])
        lead = (f"robots.txt on {e(host)} blocks {blocked} of the {len(res['verdicts'])} AI crawlers below from the "
                "home page." if blocked else f"robots.txt on {e(host)} allows all {len(res['verdicts'])} AI crawlers "
                "below on the home page.")
        if res.get("empty"):
            lead += " The file is empty."
        if res.get("truncated"):
            lead += f" The file is larger than {safe_fetch.ROBOTS_CAP // 1000} KB; we read only the first part."
    return (f'<div class="card"><h2>Result for {e(host)}</h2><p>{lead}</p>'
            '<div class="tablewrap"><table class="sheet"><tr><th>Crawler</th><th>Home page</th><th>Deciding rule</th></tr>'
            f'{rows}</table></div><p class="small">We checked the site root (/) only. Rules for other pages are not shown.</p></div>')


def page(result_html="", value="", noindex=False):
    """The tool page (bytes, still holding the footer tokens for render_page). Result views get noindex."""
    extra = '<meta name="robots" content="noindex, nofollow">\n' if noindex else ""
    return (cities._head(TITLE, DESC, CANONICAL, extra) + "<body>\n" + discovery.nav_html() +
            '<main><section><div class="wrap">'
            '<h1>AI crawler check</h1>'
            '<p class="lead">Is your site blocking ChatGPT\'s, Claude\'s or Perplexity\'s crawlers in robots.txt? Type your '
            'domain. We read your public robots.txt and show, for each known AI crawler, whether it allows or blocks your '
            'home page, and the rule that decides it.</p>'
            + _form(value) + result_html +
            '<h2>What this check can and cannot tell you</h2>' + _limits() +
            _cta() +
            '</div></section></main>\n' + cities._FOOT).encode()


def _err(code, msg, value=""):
    return code, page(f'<div class="card" role="alert"><p><b>{e(msg)}</b></p></div>', value, noindex=True), "private"


# ---------------------------------------------------------------- controller
def handle(method, path, ip, read, own_hosts=()):
    """-> (status, body bytes, view) or None (switch off, or not this tool's path: the caller's 404).
    view: "page" (public, counted), "result" (noindex, not cached, counted), "private" (noindex, not counted)."""
    if not on() or path not in (PATH, CHECK_PATH):
        return None
    if method in ("GET", "HEAD"):
        return (200, page(), "page") if path == PATH else (200, page(noindex=True), "private")
    if method != "POST" or path != CHECK_PATH:
        return None
    if ratelimit.limited("crawler_check", ip, PER_IP, PER_IP_WINDOW):
        return _err(429, "Too many checks from your connection. Try again in a few minutes.")
    ratelimit.note("crawler_check", ip)
    try:
        q = urllib.parse.parse_qs(read(MAX_BODY).decode("utf-8", "replace"), max_num_fields=5)
    except ValueError:
        return _err(400, "Please type a domain and try again.")
    typed = (q.get("domain") or [""])[0]
    try:
        url, host = normalise(typed, own_hosts)
    except InputError as x:
        return _err(400, str(x), typed[:MAX_INPUT])
    res = check(url)
    if res is None:
        return _err(429, "The checker is busy. Try again in a minute.", host)
    return 200, page(_result(res, host), host, noindex=True), "result"
