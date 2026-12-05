"""Free AI-readiness site check (Pro v1.1, every plan). Deterministic: no AI call, ever.

run_check(website, fetch=None) -> {"website", "checks": [{id, label, passed, detail, hint}], "passed", "total", "ai_calls": 0}
Three checks, each pass or fail:
  llms_txt  /llms.txt answers 200 with non-empty text that is not an HTML page.
  schema    the home page carries JSON-LD with an @type, or schema.org microdata.
  crawlers  /robots.txt does not block the common AI crawlers (a missing robots.txt, or a 4xx, blocks nothing; a 5xx
            counts as blocked, as crawlers treat it) and the home page is not noindex (meta robots or X-Robots-Tag).

fetch(url) -> (status:int, headers:dict(lower-case keys), text:str). Tests pass a fixture fetch; the default is
safe_fetch, which allows only http(s) to public addresses, pins the connection to the address it checked, follows at
most 3 redirects (each re-checked), reads at most 256 KB and times out after 8 s. Output text never uses vendor words.
"""
import html, http.client, ipaddress, json, re, socket, ssl, threading, time, urllib.parse

import config

MAX_BYTES = 256 * 1024
TIMEOUT = 8
TOTAL_TIMEOUT = 20          # one limit for the whole check, however slowly a server sends
CHUNK = 8192
_ctx = threading.local()    # the deadline of the check running on this thread
MAX_REDIRECTS = 3
AI_CRAWLERS = ("GPTBot", "ChatGPT-User", "OAI-SearchBot", "ClaudeBot", "anthropic-ai", "PerplexityBot",
               "Google-Extended", "CCBot")


class FetchError(Exception):
    pass


# ---------------------------------------------------------------- safe fetch
def _public_addresses(host):
    """Every address the host resolves to; FetchError unless all are public (a mix refuses the host)."""
    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError:
        raise FetchError("host not found")
    addrs = []
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if getattr(ip, "ipv4_mapped", None):
            ip = ip.ipv4_mapped
        if not ip.is_global or ip.is_multicast:
            raise FetchError("address not allowed")
        addrs.append(str(ip))
    if not addrs:
        raise FetchError("host not found")
    return addrs


class _Job:
    """The sockets one check has open, so the check can close them all the moment its total limit is reached."""
    def __init__(self):
        self.lock = threading.Lock()
        self.cancelled = False
        self.socks = []

    def add(self, sock):
        with self.lock:
            if not self.cancelled:
                self.socks.append(sock)
                return
        self._kill(sock)                    # cancelled already: never let a new socket run

    def cancel(self):
        with self.lock:
            self.cancelled = True
            socks, self.socks = self.socks, []
        for s in socks:
            self._kill(s)

    @staticmethod
    def _kill(sock):
        try:
            sock.shutdown(socket.SHUT_RDWR)  # wakes a read blocked in another thread; close() alone does not
        except OSError:
            pass


class _Pinned:
    """Mixin: connect to the address already checked, keep the original host for Host and TLS."""
    def connect(self):
        job = getattr(_ctx, "job", None)
        sock = socket.create_connection((self._pin, self.port), self.timeout)
        if job:
            job.add(sock)                   # registered before the TLS handshake, which can drip too
        self.sock = self._wrap(sock)
        if job and self.sock is not sock:
            job.add(self.sock)              # the TLS wrapper took over the descriptor


class _HTTP(_Pinned, http.client.HTTPConnection):
    def _wrap(self, sock):
        return sock


class _HTTPS(_Pinned, http.client.HTTPSConnection):
    def _wrap(self, sock):
        return ssl.create_default_context().wrap_socket(sock, server_hostname=self.host)


def _left(deadline):
    job = getattr(_ctx, "job", None)
    if job and job.cancelled:
        raise FetchError("time limit reached")
    left = deadline - time.monotonic() if deadline else TIMEOUT
    if left <= 0:
        raise FetchError("time limit reached")
    return min(TIMEOUT, left)


def safe_fetch(url, _redirects=0):
    deadline = getattr(_ctx, "deadline", None)
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port or (443 if parts.scheme == "https" else 80)
        host = parts.hostname
    except ValueError:
        raise FetchError("address not allowed")
    if parts.scheme not in ("http", "https") or not host or parts.username or parts.password:
        raise FetchError("address not allowed")
    conn = (_HTTPS if parts.scheme == "https" else _HTTP)(host, port, timeout=_left(deadline))
    try:
        conn._pin = _public_addresses(host)[0]
    except UnicodeError:
        raise FetchError("address not allowed")
    try:
        conn.request("GET", (parts.path or "/") + ("?" + parts.query if parts.query else ""),
                     headers={"User-Agent": config.USER_AGENT, "Accept": "text/html,text/plain,*/*;q=0.5",
                              "Accept-Encoding": "identity"})
        sock = conn.sock                                  # http.client sets conn.sock to None on a close-type response
        r = conn.getresponse()
        headers = {k.lower(): v for k, v in r.getheaders()}
        if r.status in (301, 302, 303, 307, 308) and headers.get("location"):
            if _redirects >= MAX_REDIRECTS:
                raise FetchError("too many redirects")
            return safe_fetch(urllib.parse.urljoin(url, headers["location"]), _redirects + 1)
        buf = b""
        while len(buf) < MAX_BYTES:                       # chunked, so a server that drips bytes hits the overall limit
            if r.isclosed():                              # a Content-Length body ends by closing its socket: nothing more to read
                break
            sock.settimeout(_left(deadline))
            chunk = r.read(min(CHUNK, MAX_BYTES - len(buf)))
            if not chunk:
                break
            buf += chunk
        return r.status, headers, buf.decode("utf-8", "replace")
    except (OSError, http.client.HTTPException, ValueError) as e:
        raise FetchError(type(e).__name__)
    finally:
        conn.close()


# ---------------------------------------------------------------- the checks
def _origin(website):
    """-> (origin, home, reason). reason is None, "no_website" (empty or unusable text) or "bad_scheme" (file:, ftp: ...)."""
    w = " ".join(str(website or "").split())
    if not w:
        return None, None, "no_website"
    low = w.lower()
    if "://" in low:
        if not low.startswith(("http://", "https://")):
            return None, None, "bad_scheme"
    elif low.startswith(("file:", "ftp:", "ftps:", "sftp:")):
        return None, None, "bad_scheme"
    else:
        w = "https://" + w
    try:
        p = urllib.parse.urlsplit(w)
        host, _port = p.hostname, p.port
    except ValueError:
        return None, None, "no_website"
    if p.scheme not in ("http", "https") or not host or p.username or p.password:
        return None, None, "no_website"
    origin = f"{p.scheme}://{p.netloc}"
    return origin, origin + (p.path if p.path else "/"), None


def _looks_html(text):
    head = text.lstrip()[:200].lower()
    return head.startswith(("<!doctype", "<html", "<head", "<body"))


def check_llms(origin, name, fetch):
    hint = (f"# {name or 'Your business'}\n> One sentence on what the business does and where.\n\n## Key pages\n"
            f"- [Home]({origin}/): what the business offers\n- [Services]({origin}/services): the main services\n"
            f"- [Contact]({origin}/contact): how to reach the business\n\nSave it as {origin}/llms.txt")
    try:
        status, _h, text = fetch(origin + "/llms.txt")
    except FetchError as e:
        return {"id": "llms_txt", "label": "llms.txt file", "passed": False,
                "detail": f"Could not check the file ({e}).", "hint": hint}
    ok = status == 200 and bool(text.strip()) and not _looks_html(text)
    detail = (f"Found llms.txt ({len(text.strip())} characters)." if ok else
              "No llms.txt was found at the root of the website." if status in (404, 410) else
              "The address answers with a web page, not a text file." if status == 200 and text.strip() else
              f"llms.txt is not reachable (status {status})." if status != 200 else "llms.txt is empty.")
    return {"id": "llms_txt", "label": "llms.txt file", "passed": ok, "detail": detail, "hint": None if ok else hint}


_LD = re.compile(r"<script[^>]+type\s*=\s*[\"']application/ld\+json[\"'][^>]*>(.*?)</script>", re.I | re.S)
_MICRO = re.compile(r"itemtype\s*=\s*[\"']https?://schema\.org/([A-Za-z]+)", re.I)


def _ld_types(node, out):
    if isinstance(node, list):
        for n in node:
            _ld_types(n, out)
    elif isinstance(node, dict):
        t = node.get("@type")
        for x in ([t] if isinstance(t, str) else t if isinstance(t, list) else []):
            if isinstance(x, str):
                out.append(x)
        _ld_types(node.get("@graph"), out)


def structured_types(page_html):
    types = []
    for m in _LD.finditer(page_html or ""):
        try:
            _ld_types(json.loads(html.unescape(m.group(1)).strip()), types)
        except ValueError:
            continue
    types += _MICRO.findall(page_html or "")
    return list(dict.fromkeys(types))


def check_schema(origin, name, page):
    hint = json.dumps({"@context": "https://schema.org", "@type": "LocalBusiness", "name": name or "Your business",
                       "url": origin + "/", "telephone": "+1-555-000-0000",
                       "address": {"@type": "PostalAddress", "streetAddress": "Street", "addressLocality": "City",
                                  "addressRegion": "State", "postalCode": "00000"}}, indent=2)
    hint = "<script type=\"application/ld+json\">\n" + hint + "\n</script>\nPaste it inside <head> on the home page and replace the sample values."
    if page is None:
        return {"id": "schema", "label": "Structured data (schema)", "passed": False,
                "detail": "The home page could not be read, so structured data could not be checked.", "hint": hint}
    types = structured_types(page)
    ok = bool(types)
    return {"id": "schema", "label": "Structured data (schema)", "passed": ok,
            "detail": ("Found structured data: " + ", ".join(types[:5]) + ".") if ok else "No structured data was found on the home page.",
            "hint": None if ok else hint}


def parse_robots(text):
    """-> {lower-case agent: [(directive, path)]} (consecutive User-agent lines share one group)."""
    groups, agents, in_rules = {}, [], False
    for raw in (text or "").splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = (x.strip() for x in line.split(":", 1))
        k = k.lower()
        if k == "user-agent":
            if in_rules:
                agents, in_rules = [], False
            agents.append(v.lower())
            groups.setdefault(v.lower(), [])
        elif k in ("allow", "disallow") and agents:
            in_rules = True
            for a in agents:
                groups[a].append((k, v))
    return groups


def blocked_crawlers(robots_text):
    groups = parse_robots(robots_text)
    out = []
    for bot in AI_CRAWLERS:
        rules = groups.get(bot.lower(), groups.get("*", []))
        if ("disallow", "/") in rules and ("allow", "/") not in rules:
            out.append(bot)
    return out


def check_crawlers(origin, page_headers, page, fetch):
    hint = ("User-agent: GPTBot\nAllow: /\n\nUser-agent: ClaudeBot\nAllow: /\n\nUser-agent: PerplexityBot\nAllow: /\n\n"
            "User-agent: Google-Extended\nAllow: /\n\nSave it as " + origin + "/robots.txt, and remove any noindex tag from the home page.")
    problems = []
    try:
        status, _h, text = fetch(origin + "/robots.txt")
    except FetchError as e:
        return {"id": "crawlers", "label": "AI crawler access", "passed": False,
                "detail": f"Could not check robots.txt ({e}).", "hint": hint}
    if status >= 500:
        problems.append(f"robots.txt returns a server error (status {status}), which crawlers treat as blocked")
    elif status == 200:
        blocked = blocked_crawlers(text)
        if blocked:
            problems.append("robots.txt blocks " + ", ".join(blocked))
    noindex = re.search(r"<meta[^>]+name\s*=\s*[\"']robots[\"'][^>]*content\s*=\s*[\"'][^\"']*(noindex|none)", page or "", re.I) \
        or re.search(r"<meta[^>]+content\s*=\s*[\"'][^\"']*(noindex|none)[^\"']*[\"'][^>]*name\s*=\s*[\"']robots[\"']", page or "", re.I)
    if noindex or re.search(r"\b(noindex|none)\b", (page_headers or {}).get("x-robots-tag", ""), re.I):
        problems.append("the home page asks crawlers not to index it (noindex)")
    ok = not problems
    return {"id": "crawlers", "label": "AI crawler access", "passed": ok,
            "detail": "AI crawlers are not blocked." if ok else ("; ".join(problems))[0].upper() + ("; ".join(problems))[1:] + ".",
            "hint": None if ok else hint}


def _could_not(cid, label):
    return {"id": cid, "label": label, "passed": False, "detail": "Could not check this in time, so it is not marked as passed.",
            "hint": None}


def run_check(website, name="", fetch=None):
    origin, home, reason = _origin(website)
    if not origin:
        return {"website": "", "checks": [], "passed": 0, "total": 3, "ai_calls": 0, "error": reason}
    deadline = time.monotonic() + TOTAL_TIMEOUT
    fetch = fetch or (lambda u: safe_fetch(u))
    done = {}
    job = _Job()

    def work():
        _ctx.deadline = deadline
        _ctx.job = job
        try:
            _s, page_headers, page = fetch(home)
        except FetchError:
            page_headers, page = {}, None
        for cid, fn in (("llms_txt", lambda: check_llms(origin, name, fetch)), ("schema", lambda: check_schema(origin, name, page)),
                        ("crawlers", lambda: check_crawlers(origin, page_headers, page, fetch))):
            done[cid] = fn()

    t = threading.Thread(target=work, daemon=True, name="sitecheck-worker")
    t.start()
    t.join(TOTAL_TIMEOUT)
    timed_out = t.is_alive()
    snapshot = dict(done)                   # what finished in time; the cancelled worker may add failures after this
    if timed_out:
        job.cancel()                        # close the connection so the worker ends now, not when the website stops sending
        t.join(0.5)
    labels = {"llms_txt": "llms.txt file", "schema": "Structured data (schema)", "crawlers": "AI crawler access"}
    checks = [dict(snapshot[c]) if c in snapshot else _could_not(c, labels[c]) for c in labels]
    out = {"website": origin, "checks": checks, "passed": sum(1 for c in checks if c["passed"]), "total": len(checks),
           "ai_calls": 0}
    if timed_out or len(snapshot) < 3:
        out["timed_out"] = True
    return out


def render(result):
    """HTML fragment for the in-app page: one row per check, PASS or FAIL, with the paste-ready hint on a fail."""
    if result.get("error") == "no_website":
        return '<p class="muted">No website is set on this business account, so there is nothing to check yet.</p>'
    if result.get("error") == "bad_scheme":
        return '<p class="muted">The website address on this account cannot be checked. Use an address that starts with http:// or https://.</p>'
    h = [f'<p class="muted">Checked {html.escape(result["website"])}: {result["passed"]} of {result["total"]} passed. '
         'No AI was used for this check.</p>'
         + ('<p class="muted">The website was too slow to answer, so part of the check could not be done.</p>'
            if result.get("timed_out") else "") + '<ul class="checks">']
    for c in result["checks"]:
        h.append(f'<li class="check {"pass" if c["passed"] else "fail"}"><b>{"Pass" if c["passed"] else "Fail"}</b> '
                 f'{html.escape(c["label"])}: {html.escape(c["detail"])}'
                 + (f'<pre class="hint">{html.escape(c["hint"])}</pre>' if c.get("hint") else "") + "</li>")
    return "".join(h) + "</ul>"
