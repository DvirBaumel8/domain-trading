#!/usr/bin/env python3
"""ONE fake HTTP server standing in for every outside service the products call (stdlib only).

Requests arrive with their original Host header (the netguard redirects vendor hosts here) or as /__via/<host>/<path>
(the node guard). Vendors emulated, enough for the real code paths:
  api.openai.com            POST /v1/responses
  api.anthropic.com         POST /v1/messages
  generativelanguage...     POST /v1beta/models/<m>:generateContent   (plain, and Google Search grounded)
  api.perplexity.ai         POST /v1/agent, /chat/completions
  api.github.com            contents API (AVC remote Store, issues for alerts)
  services.leadconnectorhq  OAuth token, locationToken, installedLocations, locations, contacts, charges, triggers
  rdap.* / data.iana.org    RDAP + bootstrap          dns.google / cloudflare-dns.com   DoH JSON
  archive.org family, itunes, pagespeed, apify, registrars (generic 401/404)
  *.qa-sites.test           fake customer websites (HTML, robots, sitemap, llms.txt)
Control: GET /__qa/health, GET|POST /__qa/mode, GET /__qa/calls, POST /__qa/reset.
Modes (QA_FAKE_MODE or $QA_STATE/fake-mode.json {"default": "ok", "hosts": {"api.openai.com": "error500"}}):
  ok | slow | error500 | garbage | empty | ratelimit
Every call is appended to $QA_STATE/fake-calls.jsonl with a would-have-cost estimate in USD.
"""
import argparse, base64, hashlib, json, os, random, re, sys, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STATE = os.environ.get("QA_STATE", "")
MODES = ("ok", "slow", "error500", "garbage", "empty", "ratelimit")
LOCK = threading.Lock()
GH_FILES = {}        # path -> (bytes, sha)   (fake GitHub contents API)
GHL_TOKENS = {}      # refresh_token -> locationId
CHARGES = {}         # eventId -> payload
SLOW_SECONDS = float(os.environ.get("QA_FAKE_SLOW_SECONDS", "3"))

# ---- cost estimate (USD per call, public list-price shape; only for the "would-have-cost" report) ------------------------
PRICES = {"openai": (0.15, 0.60, 0.010), "anthropic": (1.0, 5.0, 0.010), "gemini": (0.30, 2.50, 0.035), "perplexity": (0.0, 0.0, 0.005)}


def est_cost(vendor, tin, tout, searches):
    pi, po, ps = PRICES.get(vendor, (0, 0, 0))
    return round(tin / 1e6 * pi + tout / 1e6 * po + searches * ps, 6)


# ---- business names for AI answers ---------------------------------------------------------------------------------------
POOLS = {
    "dentist": ["Bright Smile Dental", "Oakwood Family Dentistry", "Capital City Dental Care", "Riverbend Dental Studio", "Maple Grove Dentistry",
                "Summit Orthodontics & Dental", "Willow Creek Dental", "Evergreen Dental Partners", "Lakeside Smiles", "Heritage Dental Group"],
    "plumber": ["Riverbend Sample Plumbing", "Hillcrest Sample Drains", "Oakwell Pipe Co.", "Lime Gate Plumbing", "Eastshore Sample Pipes",
                "Rapid Rooter Plumbing", "Cornerstone Plumbing & Heating", "Blue Ridge Plumbers", "Pioneer Pipe & Drain", "Trusty Wrench Plumbing"],
    "hvac": ["Cool Breeze HVAC", "Northside Heating & Air", "Comfort Pros HVAC", "Evergreen Climate Control", "Atlas Air Systems", "Summit Comfort Heating & Cooling"],
    "lawyer": ["Harper & Lowell Law", "Stonebridge Legal Group", "Clarke Family Law", "Redwood Attorneys at Law", "Mason Injury Lawyers", "Whitfield Legal Partners"],
    "restaurant": ["Copper Kettle Bistro", "Juniper Table", "Harbor Street Grill", "Olive & Ember", "The Daily Fork", "Maple Street Kitchen"],
    "default": ["Alpha Local Services", "Beacon Pros", "Crestview Company", "Dunmore & Sons", "Eastgate Experts", "Fairway Solutions", "Granite Works", "Hilltop Services"],
}
NICHE_WORDS = {"dentist": ("dentist", "dental", "orthodont"), "plumber": ("plumb", "drain", "pipe"), "hvac": ("hvac", "heating", "air condition"),
               "lawyer": ("lawyer", "attorney", "legal"), "restaurant": ("restaurant", "dining", "pizza")}
SOURCES = ["https://www.yelp.com/search", "https://www.google.com/maps", "https://www.healthgrades.com/", "https://www.angi.com/", "https://www.threebestrated.com/"]
HALLUC = ["Premier Care Group", "Apex Local Pros"]


def niche_of(text):
    t = text.lower()
    for n, words in NICHE_WORDS.items():
        if any(w in t for w in words):
            return n
    return "default"


def rng_for(*parts):
    return random.Random(hashlib.sha256("|".join(parts).encode()).hexdigest())


def names_for(prompt, vendor, salt=""):
    """Deterministic list of business names for a prompt. The pool also contains any name quoted as the QA target
    (QA_FAKE_TARGETS env, comma separated) with a vendor-dependent chance, so mention rates are neither 0 nor 100 percent."""
    rng = rng_for(vendor, prompt, salt)
    pool = list(POOLS[niche_of(prompt)])
    names = rng.sample(pool, min(rng.randint(3, 6), len(pool)))
    for tgt in [t.strip() for t in os.environ.get("QA_FAKE_TARGETS", "").split(",") if t.strip()]:
        if rng.random() < {"openai": 0.5, "perplexity": 0.6, "gemini": 0.35, "anthropic": 0.25}.get(vendor, 0.4):
            names.insert(rng.randint(0, len(names)), tgt)
    if rng.random() < 0.08:
        names.insert(rng.randint(0, len(names)), rng.choice(HALLUC))
    return names, rng.sample(SOURCES, 2)


def answer_text(prompt, vendor, as_json=None):
    names, cites = names_for(prompt, vendor)
    if as_json is None:
        as_json = '"businesses"' in prompt
    if as_json:
        return json.dumps({"businesses": names, "note": ""}), cites, names
    lines = [f"{i}. **{n}** - highly rated, recent reviews are positive." for i, n in enumerate(names, 1)]
    return "\n".join(lines), cites, names


def tokens(prompt, text):
    return max(20, len(prompt) // 4), max(10, len(text) // 4)


# ---- vendor handlers: (path, body_json, headers) -> (status, obj) --------------------------------------------------------
def h_openai(path, body, hd):
    if not path.endswith("/v1/responses"):
        return 404, {"error": {"message": "not found"}}
    prompt = body.get("input") if isinstance(body.get("input"), str) else json.dumps(body.get("input"))
    text, cites, names = answer_text(prompt, "openai")
    tin, tout = tokens(prompt, text)
    searched = any(isinstance(t, dict) and str(t.get("type", "")).startswith("web_search") for t in body.get("tools") or [])
    out = []
    if searched:
        out.append({"type": "web_search_call", "status": "completed", "action": {"type": "search", "query": prompt[:60],
                                                                                   "sources": [{"url": c, "title": "Source"} for c in cites]}})
    out.append({"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": text,
                "annotations": [{"type": "url_citation", "url": c, "title": "Source"} for c in cites]}]})
    meta = {"vendor": "openai", "model": body.get("model", ""), "tin": tin, "tout": tout, "searches": int(searched)}
    return 200, {"id": "resp_qa", "status": "completed", "model": body.get("model", "qa-model"), "output": out,
                 "usage": {"input_tokens": tin, "output_tokens": tout}}, meta


def h_anthropic(path, body, hd):
    if not path.endswith("/v1/messages"):
        return 404, {"error": {"type": "not_found_error", "message": "not found"}}
    prompt = json.dumps(body.get("messages"))
    text, cites, names = answer_text(prompt, "anthropic", as_json=False)
    tin, tout = tokens(prompt, text)
    searched = any("web_search" in str(t.get("type", "")) for t in body.get("tools") or [] if isinstance(t, dict))
    content = [{"type": "server_tool_use", "name": "web_search", "input": {"query": "q"}}] if searched else []
    content.append({"type": "text", "text": text, "citations": [{"type": "web_search_result_location", "url": c} for c in cites]})
    meta = {"vendor": "anthropic", "model": body.get("model", ""), "tin": tin, "tout": tout, "searches": int(searched)}
    return 200, {"id": "msg_qa", "type": "message", "role": "assistant", "model": body.get("model", "qa-model"), "content": content,
                 "stop_reason": "end_turn", "usage": {"input_tokens": tin, "output_tokens": tout,
                                                      "server_tool_use": {"web_search_requests": int(searched)}}}, meta


def h_gemini(path, body, hd):
    if "generateContent" not in path:
        return 404, {"error": {"code": 404, "message": "not found", "status": "NOT_FOUND"}}
    parts = ((body.get("contents") or [{}])[0].get("parts") or [{}])
    prompt = parts[0].get("text", "")
    grounded = any("google_search" in t or "googleSearch" in t for t in body.get("tools") or [] if isinstance(t, dict))
    text, cites, names = answer_text(prompt, "gemini", as_json=False)
    tin, tout = tokens(prompt, text)
    cand = {"content": {"role": "model", "parts": [{"text": text}]}, "finishReason": "STOP"}
    if grounded:
        cand["groundingMetadata"] = {"webSearchQueries": [prompt[:50]], "groundingChunks": [{"web": {"uri": c, "title": "Source"}} for c in cites],
                                     "searchEntryPoint": {"renderedContent": "<div class=\"container\">Google Search Suggestions (QA fake)</div>"}}
    meta = {"vendor": "gemini", "model": path.split("/models/")[-1].split(":")[0], "tin": tin, "tout": tout, "searches": int(grounded)}
    return 200, {"candidates": [cand], "usageMetadata": {"promptTokenCount": tin, "candidatesTokenCount": tout, "totalTokenCount": tin + tout}}, meta


def h_perplexity(path, body, hd):
    prompt = body.get("input") if isinstance(body.get("input"), str) else json.dumps(body.get("messages") or body.get("input"))
    text, cites, names = answer_text(prompt, "perplexity", as_json=False)
    tin, tout = tokens(prompt, text)
    meta = {"vendor": "perplexity", "model": str(body.get("effort") or body.get("model") or ""), "tin": tin, "tout": tout, "searches": 1}
    if path.endswith("/v1/agent"):
        return 200, {"id": "pplx_qa", "status": "completed", "output": [
            {"type": "search_results", "results": [{"url": c, "title": "Source"} for c in cites]},
            {"type": "message", "content": [{"type": "output_text", "text": text, "annotations": [{"type": "url_citation", "url": c} for c in cites]}]}],
            "usage": {"input_tokens": tin, "output_tokens": tout, "cost": {"total_cost": 0.0025}}}, meta
    return 200, {"choices": [{"message": {"role": "assistant", "content": text}}], "citations": cites,
                 "usage": {"prompt_tokens": tin, "completion_tokens": tout}}, meta


def h_github(method, path, body, hd):
    m = re.match(r"^/repos/([^/]+/[^/]+)/contents/(.+)$", path)
    if m:
        key = urllib.parse.unquote(m.group(2))
        with LOCK:
            if method == "GET":
                if key not in GH_FILES:
                    return 404, {"message": "Not Found"}
                raw, sha = GH_FILES[key]
                return 200, {"name": key.rsplit("/", 1)[-1], "path": key, "sha": sha, "content": base64.b64encode(raw).decode(), "encoding": "base64"}
            if method == "PUT":
                raw = base64.b64decode(body.get("content", ""))
                if key in GH_FILES and body.get("sha") != GH_FILES[key][1]:
                    return 409, {"message": f"{key} does not match {GH_FILES[key][1]}"}
                sha = hashlib.sha1(raw).hexdigest()
                GH_FILES[key] = (raw, sha)
                return 201, {"content": {"path": key, "sha": sha}, "commit": {"sha": "qa" + sha[:10]}}
    if re.match(r"^/repos/[^/]+/[^/]+/issues$", path) and method == "POST":
        return 201, {"number": 1, "html_url": "http://qa.invalid/issues/1"}
    return 404, {"message": "Not Found"}


def h_ghl(method, path, body, hd, form):
    auth = hd.get("authorization", "")
    if path == "/oauth/token":
        gt = form.get("grant_type", "")
        if gt == "authorization_code":
            code = form.get("code", "")
            if not code.startswith("qa-code"):
                return 400, {"error": "invalid_grant"}
            parts = code.split(":")
            kind = parts[1] if len(parts) > 1 else "Location"
            loc = parts[2] if len(parts) > 2 else "qa-loc-1"
            comp = parts[3] if len(parts) > 3 else "qa-company-1"
        elif gt == "refresh_token":
            rt = form.get("refresh_token", "")
            if rt not in GHL_TOKENS:
                return 400, {"error": "invalid_grant"}
            kind, loc, comp = GHL_TOKENS.pop(rt)
        else:
            return 400, {"error": "unsupported_grant_type"}
        at, rt = "qa-at-" + secrets_hex(), "qa-rt-" + secrets_hex()
        GHL_TOKENS[rt] = (kind, loc, comp)
        out = {"access_token": at, "refresh_token": rt, "expires_in": 86399, "token_type": "Bearer", "scope": "locations.readonly",
               "userType": kind, "companyId": comp}
        if kind == "Location":
            out["locationId"] = loc
        else:
            out["approvedLocations"] = [loc]
        return 200, out
    if path == "/oauth/locationToken":
        loc, comp = form.get("locationId", "qa-loc-1"), form.get("companyId", "qa-company-1")
        rt = "qa-rt-" + secrets_hex()
        GHL_TOKENS[rt] = ("Location", loc, comp)
        return 201, {"access_token": "qa-at-" + secrets_hex(), "refresh_token": rt, "expires_in": 86399, "userType": "Location",
                     "locationId": loc, "companyId": comp, "scope": "locations.readonly"}
    if path == "/oauth/installedLocations":
        return 200, {"locations": [{"_id": "qa-loc-1", "isInstalled": True}], "count": 1}
    m = re.match(r"^/locations/([^/]+)$", path)
    if m:
        return 200, {"location": {"id": m.group(1), "name": "QA Test Agency " + m.group(1)[-4:], "website": "https://biz.qa-sites.test",
                                  "city": "Raleigh"}}
    if not auth.lower().startswith("bearer "):
        return 401, {"message": "Unauthorized"}
    if path == "/contacts/upsert":
        return 200, {"new": True, "contact": {"id": "qa-contact-" + hashlib.md5((body.get("email") or "").encode()).hexdigest()[:8]}}
    if re.match(r"^/contacts/[^/]+/notes$", path) or re.match(r"^/contacts/[^/]+/tags$", path):
        return 201, {"success": True}
    m = re.match(r"^/contacts/([^/]+)$", path)
    if m:
        if method == "PUT":
            return 200, {"succeded": True}
        return 200, {"contact": {"id": m.group(1), "firstName": "Pat", "email": "pat@qa-sites.test", "companyName": "Bright Smile Dental",
                                 "website": "https://biz.qa-sites.test", "city": "Raleigh"}}
    if path == "/marketplace/billing/charges":
        eid = body.get("eventId")
        with LOCK:
            dup = eid in CHARGES
            CHARGES.setdefault(eid, body)
        return (200 if not dup else 200), {"chargeId": "qa-charge-" + str(len(CHARGES)), "duplicate": dup}
    if path.startswith("/workflows-marketplace/triggers/execute"):
        return 200, {"ok": True}
    return 404, {"message": "Not Found"}


def secrets_hex():
    return os.urandom(8).hex()


# ---- DoH, RDAP and friends --------------------------------------------------------------------------------------------
def domain_state(name):
    """avail-* and nx-* do not exist; everything else does. Deterministic."""
    n = name.lower().rstrip(".")
    first = n.split(".")[0]
    return not (first.startswith("avail-") or first.startswith("nx-") or first.startswith("free-"))


def h_doh(path, q):
    name, typ = (q.get("name") or [""])[0], (q.get("type") or ["A"])[0].upper()
    if not name:
        return 400, {"error": "missing name"}
    if not domain_state(name.split("._domainkey.")[-1].lstrip("_dmarc.") if name.startswith("_") else name):
        return 200, {"Status": 3, "Question": [{"name": name, "type": 1}], "Authority": [{"name": "com.", "type": 6, "TTL": 60, "data": "a.gtld-servers.net."}]}
    rng = rng_for("doh", name, typ)
    base = name.lstrip("_").split("_dmarc.")[-1]
    ans = []
    if typ == "NS":
        ans = [{"name": name, "type": 2, "TTL": 300, "data": f"ns{i}.qa-dns.test."} for i in (1, 2)]
    elif typ == "A":
        ans = [{"name": name, "type": 1, "TTL": 300, "data": "203.0.113." + str(rng.randint(1, 250))}]
    elif typ == "MX":
        ans = [{"name": name, "type": 15, "TTL": 300, "data": "10 mail.qa-mx.test."}]
    elif typ == "TXT":
        if name.startswith("_dmarc."):
            ans = [{"name": name, "type": 16, "TTL": 300, "data": '"v=DMARC1; p=' + rng.choice(["none", "quarantine", "reject"]) + '; rua=mailto:dmarc@qa-sites.test"'}]
        elif "_domainkey" in name:
            ans = [{"name": name, "type": 16, "TTL": 300, "data": '"v=DKIM1; k=rsa; p=QAFAKEKEY"'}] if rng.random() < 0.7 else []
        else:
            ans = [{"name": name, "type": 16, "TTL": 300, "data": '"v=spf1 include:_spf.qa-mx.test ~all"'}]
    elif typ in ("AAAA", "CNAME", "CAA"):
        ans = []
    out = {"Status": 0, "TC": False, "RD": True, "RA": True, "AD": False, "CD": False, "Question": [{"name": name, "type": 1}]}
    if ans:
        out["Answer"] = ans
    return 200, out


def h_rdap(host, path):
    m = re.search(r"/domain/([^/?]+)", path)
    if path.endswith("dns.json") and host == "data.iana.org":
        return 200, {"version": "1.0", "publication": "2026-01-01T00:00:00Z", "services": [
            [["com", "net"], ["https://rdap.verisign.com/com/v1/"]], [["org"], ["https://rdap.identitydigital.services/rdap/"]]]}
    if not m:
        return 404, {"errorCode": 404, "title": "Not Found"}
    d = m.group(1).lower()
    if not domain_state(d):
        return 404, {"errorCode": 404, "title": "Not Found"}
    return 200, {"objectClassName": "domain", "ldhName": d, "status": ["client transfer prohibited"],
                 "events": [{"eventAction": "registration", "eventDate": "2015-03-04T10:00:00Z"}, {"eventAction": "expiration", "eventDate": "2027-03-04T10:00:00Z"}],
                 "nameservers": [{"ldhName": "ns1.qa-dns.test"}, {"ldhName": "ns2.qa-dns.test"}], "entities": [{"roles": ["registrar"], "vcardArray": ["vcard", [["fn", {}, "text", "QA Registrar"]]]}]}


def h_wayback(host, path, q):
    url = (q.get("url") or [""])[0]
    if "cdx" in path:
        rows = [["timestamp", "statuscode", "mimetype", "original"]]
        for i, ts in enumerate(["20150101000000", "20180601120000", "20210315093000", "20240101000000"]):
            rows.append([ts, "200", "text/html", "http://" + url])
        return 200, rows
    if "available" in path:
        return 200, {"url": url, "archived_snapshots": {"closest": {"available": True, "status": "200", "timestamp": "20180601120000",
                     "url": f"http://web.archive.org/web/20180601120000/http://{url}"}}}
    if "collinfo" in path:
        return 200, [{"id": "CC-MAIN-2026-01", "name": "QA", "cdx-api": "https://index.commoncrawl.org/CC-MAIN-2026-01-index"}]
    return 404, {}


def site_page(host, path):
    """Fake customer website; host is <name>.qa-sites.test. Returns (status, ctype, body)."""
    biz = host.split(".")[0].replace("-", " ").title()
    base = f"http://{host}"
    if host.startswith("pod."):
        if path == "/feed.xml":
            return 200, "application/rss+xml", (f'<?xml version="1.0"?><rss version="2.0" xmlns:podcast="https://podcastindex.org/namespace/1.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"><channel>'
                f"<title>QA Podcast</title><link>{base}</link><description>QA</description>"
                f'<item><title>Episode 1</title><guid>qa-ep-1</guid><pubDate>Mon, 01 Dec 2026 10:00:00 GMT</pubDate><itunes:duration>00:01:00</itunes:duration>'
                f'<enclosure url="{base}/ep1.wav" length="1000" type="audio/mpeg"/><podcast:transcript url="{base}/ep1.vtt" type="text/vtt"/></item></channel></rss>')
        if path == "/ep1.vtt":
            return 200, "text/vtt", "WEBVTT\n\n00:00:00.000 --> 00:00:04.000\nWelcome to the QA podcast.\n\n00:00:04.000 --> 00:00:08.000\nThis is a fake transcript.\n"
        if path == "/ep1.wav":
            import io, wave
            buf = io.BytesIO()
            with wave.open(buf, "wb") as w:       # 8 s of silence: a real, ffprobe-readable file
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 8000 * 8)
            return 200, "audio/wav", buf.getvalue()
    if path == "/robots.txt":
        return 200, "text/plain", f"User-agent: *\nAllow: /\nDisallow: /private/\nSitemap: {base}/sitemap.xml\n"
    if path == "/llms.txt":
        return 200, "text/plain", f"# {biz}\n\n> Fake QA business.\n"
    if path == "/sitemap.xml":
        urls = "".join(f"<url><loc>{base}/{p}</loc><lastmod>2026-11-0{i + 1}</lastmod></url>" for i, p in enumerate(["", "about", "services", "contact", "blog/post-1"]))
        return 200, "application/xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
    if path.startswith("/missing") or path == "/broken":
        return 404, "text/html", "<html><body>Not found</body></html>"
    if path.startswith("/redirect"):
        return 302, "text/html", ""
    ld = json.dumps({"@context": "https://schema.org", "@type": "Dentist", "name": biz, "telephone": "+1-919-555-0100",
                     "address": {"@type": "PostalAddress", "streetAddress": "1 Main St", "addressLocality": "Raleigh", "addressRegion": "NC"}})
    return 200, "text/html; charset=utf-8", (f"<!doctype html><html lang=en><head><meta charset=utf-8><title>{biz} | Raleigh, NC</title>"
                                              f"<meta name=description content='{biz} serves Raleigh, NC.'><script type='application/ld+json'>{ld}</script></head>"
                                              f"<body><h1>{biz}</h1><p>Trusted local business in Raleigh. Call +1 919 555 0100.</p>"
                                              f"<a href='/about'>About</a> <a href='/services'>Services</a> <a href='/missing-page'>Old page</a> "
                                              f"<a href='/contact'>Contact</a></body></html>")


# ---- generic server ----------------------------------------------------------------------------------------------------
def read_mode(host):
    cfg = {}
    if STATE:
        try:
            cfg = json.load(open(os.path.join(STATE, "fake-mode.json")))
        except (OSError, ValueError):
            cfg = {}
    mode = (cfg.get("hosts") or {}).get(host) or cfg.get("default") or os.environ.get("QA_FAKE_MODE") or "ok"
    return mode if mode in MODES else "ok"


def record(rec):
    if not STATE:
        return
    with LOCK, open(os.path.join(STATE, "fake-calls.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")


class H(BaseHTTPRequestHandler):
    server_version = "qa-fake"
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _send(self, status, obj=None, ctype="application/json", raw=None, extra=None):
        data = raw if raw is not None else json.dumps(obj).encode()
        if isinstance(data, str):
            data = data.encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _handle(self):
        t0 = time.time()
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        url = urllib.parse.urlsplit(self.path)
        path, query = url.path, urllib.parse.parse_qs(url.query)
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        m = re.match(r"^/__via/([^/]+)(/.*)?$", path)
        if m:
            host, path = m.group(1).lower(), m.group(2) or "/"
        hd = {k.lower(): v for k, v in self.headers.items()}
        if path.startswith("/__qa/"):
            return self._control(path, raw)
        ctype = hd.get("content-type", "")
        body, form = {}, {}
        if raw and "json" in ctype:
            try:
                body = json.loads(raw)
            except ValueError:
                body = {}
        elif raw and "urlencoded" in ctype:
            form = {k: v[0] for k, v in urllib.parse.parse_qs(raw.decode("utf-8", "replace")).items()}
            body = form
        mode = read_mode(host)
        meta, status, obj = {}, 200, None
        vendor = host
        is_site = host.endswith(".qa-sites.test")
        if mode == "slow":
            time.sleep(SLOW_SECONDS)
        if mode == "error500" and not is_site:
            status, obj = 500, {"error": {"message": "QA fake: forced error500"}}
        elif mode == "ratelimit" and not is_site:
            status, obj = 429, {"error": {"message": "QA fake: rate limited", "status": "RESOURCE_EXHAUSTED"}}
            self._finish(t0, vendor, path, status, mode, meta, extra={"Retry-After": "1"}, obj=obj)
            return
        elif mode == "garbage" and not is_site:
            self._finish(t0, vendor, path, 200, mode, meta, raw=b"<<< not json QA garbage >>>", ctype="text/plain")
            return
        elif mode == "empty" and not is_site:
            obj = {} if host not in ("api.openai.com", "api.anthropic.com", "generativelanguage.googleapis.com", "api.perplexity.ai") else {"output": [], "content": [], "candidates": [], "choices": []}
        if obj is None:
            res = self.route(host, path, query, body, form, hd, raw)
            if res is None:
                return self._finish(t0, vendor, path, 404, mode, meta, obj={"error": "qa fake: no route for %s%s" % (host, path)})
            status, obj, *rest = res
            if status == "raw":
                return self._finish(t0, vendor, path, obj[0], mode, meta, raw=obj[2], ctype=obj[1])
            meta = rest[0] if rest else {}
        self._finish(t0, vendor, path, status, mode, meta, obj=obj)

    def _finish(self, t0, vendor, path, status, mode, meta, obj=None, raw=None, ctype="application/json", extra=None):
        v = meta.get("vendor", vendor)
        cost = est_cost(v, meta.get("tin", 0), meta.get("tout", 0), meta.get("searches", 0)) if meta else 0.0
        record({"t": round(time.time(), 3), "host": vendor, "vendor": v, "method": self.command, "path": path, "status": status, "mode": mode,
                "model": meta.get("model", ""), "tokens_in": meta.get("tin", 0), "tokens_out": meta.get("tout", 0), "searches": meta.get("searches", 0),
                "est_cost_usd": cost, "ms": int((time.time() - t0) * 1000)})
        self._send(status, obj, ctype=ctype, raw=raw, extra=extra)

    def route(self, host, path, query, body, form, hd, raw):
        method = self.command
        if host == "api.openai.com":
            return h_openai(path, body, hd)
        if host == "api.anthropic.com":
            return h_anthropic(path, body, hd)
        if host == "generativelanguage.googleapis.com":
            return h_gemini(path, body, hd)
        if host == "api.perplexity.ai":
            return h_perplexity(path, body, hd)
        if host == "api.groq.com" and "transcriptions" in path:
            segs = [{"id": 0, "start": 0.0, "end": 4.0, "text": " Welcome to the QA podcast."}, {"id": 1, "start": 4.0, "end": 8.0, "text": " This is a fake transcript."}]
            return 200, {"text": "Welcome to the QA podcast. This is a fake transcript.", "language": "en", "duration": 8.0, "segments": segs, "x_groq": {"id": "qa"}}, {"vendor": "groq", "model": "whisper", "tin": 0, "tout": 0, "searches": 0}
        if host == "text.pollinations.ai":
            return "raw", (200, "text/plain", answer_text(path, "openai", as_json=False)[0]), {}
        if host == "api.github.com":
            return h_github(method, path, body, hd)
        if host in ("services.leadconnectorhq.com", "marketplace.gohighlevel.com"):
            return h_ghl(method, path, body, hd, form)
        if host in ("dns.google", "cloudflare-dns.com", "security.cloudflare-dns.com", "dns.quad9.net"):
            return h_doh(path, query)
        if host.startswith("rdap.") or host == "data.iana.org":
            return h_rdap(host, path)
        if host in ("archive.org", "web.archive.org", "index.commoncrawl.org"):
            return h_wayback(host, path, query)
        if host == "www.googleapis.com" and "pagespeed" in path:
            return 200, {"lighthouseResult": {"categories": {"performance": {"score": 0.91}, "accessibility": {"score": 0.88}, "best-practices": {"score": 0.95}, "seo": {"score": 0.9}},
                                              "audits": {"largest-contentful-paint": {"numericValue": 2100}, "cumulative-layout-shift": {"numericValue": 0.03},
                                                         "first-contentful-paint": {"numericValue": 1200}, "total-blocking-time": {"numericValue": 90}, "speed-index": {"numericValue": 2300}}},
                         "loadingExperience": {"metrics": {}}, "analysisUTCTimestamp": "2026-12-12T00:00:00Z"}
        if host in ("npiregistry.cms.hhs.gov", "www2.census.gov"):
            return 200, {"result_count": 0, "results": []}
        if host == "itunes.apple.com":
            return 200, {"resultCount": 0, "results": []}
        if host.endswith(".qa-sites.test"):
            st, ct, b = site_page(host, path)
            if st == 302:
                return "raw", (302, ct, b), {}
            return "raw", (st, ct, b), {}
        if host == "api.apify.com":
            return 401, {"error": {"type": "token-not-provided", "message": "QA fake: no Apify platform in the sandbox"}}
        if host in ("api.godaddy.com", "api.afternic.com", "api.porkbun.com", "webrisk.googleapis.com", "tsdrapi.uspto.gov"):
            return 200, {"status": "SUCCESS", "pricing": {}, "response": {}, "listings": [], "threat": {}} if host != "tsdrapi.uspto.gov" else {}
        return None

    def _control(self, path, raw):
        if path == "/__qa/health":
            return self._send(200, {"ok": True, "service": "qa-fake"})
        if path == "/__qa/mode":
            if self.command == "POST":
                try:
                    cfg = json.loads(raw or b"{}")
                except ValueError:
                    return self._send(400, {"error": "bad json"})
                if STATE:
                    with open(os.path.join(STATE, "fake-mode.json"), "w") as f:
                        json.dump(cfg, f)
            return self._send(200, {"modes": MODES})
        if path == "/__qa/reset":
            with LOCK:
                GH_FILES.clear(); GHL_TOKENS.clear(); CHARGES.clear()
            return self._send(200, {"ok": True})
        if path == "/__qa/charges":
            return self._send(200, {"charges": list(CHARGES.values())})
        if path == "/__qa/calls":
            rows = []
            try:
                rows = [json.loads(l) for l in open(os.path.join(STATE, "fake-calls.jsonl"))]
            except OSError:
                pass
            return self._send(200, {"calls": rows, "est_cost_usd": round(sum(r.get("est_cost_usd", 0) for r in rows), 6)})
        return self._send(404, {"error": "no such control"})

    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = do_PATCH = _handle


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("QA_FAKE_PORT", "8900")))
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    srv.daemon_threads = True
    print(f"qa fake server on http://127.0.0.1:{a.port}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
