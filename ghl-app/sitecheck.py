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
import html, http.client, ipaddress, json, re, socket, ssl, urllib.parse

import config

MAX_BYTES = 256 * 1024
TIMEOUT = 8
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


class _Pinned:
    """Mixin: connect to the address already checked, keep the original host for Host and TLS."""
    def connect(self):
        sock = socket.create_connection((self._pin, self.port), self.timeout)
        self.sock = self._wrap(sock)


class _HTTP(_Pinned, http.client.HTTPConnection):
    def _wrap(self, sock):
        return sock


class _HTTPS(_Pinned, http.client.HTTPSConnection):
    def _wrap(self, sock):
        return ssl.create_default_context().wrap_socket(sock, server_hostname=self.host)


def safe_fetch(url, _redirects=0):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
        raise FetchError("address not allowed")
    port = parts.port or (443 if parts.scheme == "https" else 80)
    conn = (_HTTPS if parts.scheme == "https" else _HTTP)(parts.hostname, port, timeout=TIMEOUT)
    conn._pin = _public_addresses(parts.hostname)[0]
    try:
        conn.request("GET", (parts.path or "/") + ("?" + parts.query if parts.query else ""),
                     headers={"User-Agent": config.USER_AGENT, "Accept": "text/html,text/plain,*/*;q=0.5",
                              "Accept-Encoding": "identity"})
        r = conn.getresponse()
        headers = {k.lower(): v for k, v in r.getheaders()}
        if r.status in (301, 302, 303, 307, 308) and headers.get("location"):
            if _redirects >= MAX_REDIRECTS:
                raise FetchError("too many redirects")
            return safe_fetch(urllib.parse.urljoin(url, headers["location"]), _redirects + 1)
        body = r.read(MAX_BYTES).decode("utf-8", "replace")
        return r.status, headers, body
    except (OSError, http.client.HTTPException) as e:
        raise FetchError(type(e).__name__)
    finally:
        conn.close()


# ---------------------------------------------------------------- the checks
def _origin(website):
    w = (website or "").strip()
    if not w:
        return None, None
    if "://" not in w:
        w = "https://" + w
    p = urllib.parse.urlsplit(w)
    if p.scheme not in ("http", "https") or not p.hostname:
        return None, None
    origin = f"{p.scheme}://{p.netloc}"
    return origin, origin + (p.path if p.path else "/")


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


def run_check(website, name="", fetch=None):
    fetch = fetch or safe_fetch
    origin, home = _origin(website)
    if not origin:
        return {"website": "", "checks": [], "passed": 0, "total": 3, "ai_calls": 0, "error": "no_website"}
    try:
        _s, page_headers, page = fetch(home)
    except FetchError:
        page_headers, page = {}, None
    checks = [check_llms(origin, name, fetch), check_schema(origin, name, page),
              check_crawlers(origin, page_headers, page, fetch)]
    return {"website": origin, "checks": checks, "passed": sum(1 for c in checks if c["passed"]), "total": len(checks),
            "ai_calls": 0}


def render(result):
    """HTML fragment for the in-app page: one row per check, PASS or FAIL, with the paste-ready hint on a fail."""
    if result.get("error") == "no_website":
        return '<p class="muted">No website is set on this business account, so there is nothing to check yet.</p>'
    h = [f'<p class="muted">Checked {html.escape(result["website"])}: {result["passed"]} of {result["total"]} passed. '
         'No AI was used for this check.</p><ul class="checks">']
    for c in result["checks"]:
        h.append(f'<li class="check {"pass" if c["passed"] else "fail"}"><b>{"Pass" if c["passed"] else "Fail"}</b> '
                 f'{html.escape(c["label"])}: {html.escape(c["detail"])}'
                 + (f'<pre class="hint">{html.escape(c["hint"])}</pre>' if c.get("hint") else "") + "</li>")
    return "".join(h) + "</ul>"
