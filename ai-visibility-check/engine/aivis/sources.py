"""Where AI got its picks: the hosts the engines cited in this run, what the top other businesses were praised for,
and the evidence the fixes are tied to. No AI call. The only HTTP is the optional resolution of Gemini redirect URLs
(HEAD, no redirect followed, no cookies, a hard limit of lookups) through an injectable opener; with no opener
nothing is fetched and a redirect stays an unresolved source."""
import re
import urllib.parse
from collections import Counter

from .parse import PHONE, STREET, normalize
from .score import is_blank, other_businesses

REDIRECT_HOSTS = ("vertexaisearch.cloud.google.com",)
MAX_LOOKUPS = 25
DIRECTORIES = ("healthgrades.com", "zocdoc.com", "yellowpages.com", "mapquest.com", "ratemds.com", "vitals.com",
               "webmd.com", "1800dentist.com", "opencare.com", "angi.com", "homeadvisor.com", "thumbtack.com",
               "superpages.com", "manta.com", "chamberofcommerce.com", "porch.com", "houzz.com", "avvo.com",
               "justia.com", "findlaw.com", "lawyers.com", "martindale.com", "doximity.com", "healthline.com",
               "dentistry.com", "yext.com", "foursquare.com", "nextdoor.com", "angieslist.com", "expertise.com",
               "dentistsranked.com", "threebestrated.com")      # ranking and listing aggregators
REVIEWS = ("yelp.com", "trustpilot.com", "google.com", "bbb.org", "facebook.com", "tripadvisor.com", "reddit.com")
NOT_CLAIMABLE = ("reddit.com",)      # cited, but a forum: never "claim your listing" there; listed only as "also cited"
UNRESOLVED_SHARE = 0.25              # above this share of citations unread, the report says so
GOV_SUFFIX = (".gov", ".gov.uk", ".mil", ".edu")
GOV_HOSTS = ("nih.gov", "npiregistry.cms.hhs.gov", "ada.org", "mouthhealthy.org", "cdc.gov")
TYPE_LABEL = {"practice": "practice website", "directory": "directory", "review": "review site", "government": "government"}


def host_of(url: str) -> str:
    try:
        h = urllib.parse.urlsplit(url if "//" in url else "//" + url).hostname or ""
    except ValueError:
        return ""
    h = h.lower().strip(".")
    return h[4:] if h.startswith("www.") else h


def _under(host, domains):
    return any(host == d or host.endswith("." + d) for d in domains)


def host_type(host: str) -> str:
    if _under(host, GOV_HOSTS) or host.endswith(GOV_SUFFIX):
        return "government"
    if _under(host, REVIEWS):
        return "review"
    if _under(host, DIRECTORIES):
        return "directory"
    return "practice"


def default_opener(url, timeout=5):
    """Real HEAD request that does NOT follow the redirect; -> the Location header or "". Free, no key."""
    import http.client
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or u.hostname not in REDIRECT_HOSTS:
        return ""
    conn = http.client.HTTPSConnection(u.hostname, timeout=timeout)
    try:
        conn.request("HEAD", u.path + ("?" + u.query if u.query else ""), headers={"User-Agent": "aivis-source-check"})
        return conn.getresponse().getheader("Location") or ""
    finally:
        conn.close()


def resolve(url: str, opener, cache: dict, budget: list) -> str:
    """-> final host of a redirect URL ('' when it cannot be resolved). opener(url) -> the final URL or Location."""
    if url in cache:
        return cache[url]
    out = ""
    if opener is not None and budget[0] > 0:
        budget[0] -= 1
        try:
            out = host_of(opener(url) or "")
        except Exception:
            out = ""
        if out in REDIRECT_HOSTS:
            out = ""
    cache[url] = out
    return out


def cited_hosts(records, opener=None) -> tuple:
    """-> (Counter of host -> citations, unresolved count). Blank answers cite nothing."""
    cnt, unresolved, cache, budget = Counter(), 0, {}, [MAX_LOOKUPS]
    for ans, _, _ in records:
        if is_blank(ans):
            continue
        for c in ans.citations or []:
            h = host_of(str(c))
            if not h:
                continue
            if h in REDIRECT_HOSTS:
                h = resolve(str(c), opener, cache, budget)
                if not h:
                    unresolved += 1
                    continue
            cnt[h] += 1
    return cnt, unresolved


def _own_site(host: str, target: str) -> bool:
    """Does this host look like the customer's own site: a distinctive word of the business name is the site's name."""
    from .parse import GENERIC_WORDS
    base = host.split(".")[0] if host.count(".") else host
    if base.startswith("www"):
        base = base[3:]
    base = re.sub(r"[^a-z0-9]", "", base)
    toks = [t for t in normalize(target).split() if t not in GENERIC_WORDS and len(t) > 3]
    return bool(base) and any(t.replace("'", "") in base for t in toks)


# --- pages ------------------------------------------------------------------------------------------------------
_TRACKING = re.compile(r"^(?:utm_|gclid|fbclid|srsltid)", re.I)
MAX_URL = 160


def page_of(url) -> str:
    """A cited address as it can be printed: https, without tracking words and fragment. "" when it is not a page a reader can
    open (a redirect link, no host, or longer than MAX_URL)."""
    try:
        u = urllib.parse.urlsplit(str(url))
        host = u.hostname or ""
    except ValueError:
        return ""
    if u.scheme not in ("http", "https") or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", host) or host in REDIRECT_HOSTS:
        return ""
    query = "&".join(x for x in u.query.split("&") if x and not _TRACKING.match(x))
    page = f"https://{host}{u.path or '/'}" + (f"?{query}" if query else "")
    return page if len(page) <= MAX_URL and page.isascii() and not re.search(r"[\s<>\"']", page) else ""


def pages_in(records, want=lambda ans, mentions: True) -> list:
    """[(page, answers that cited it)], most cited first, over the answers `want` accepts; one answer counts a page once."""
    cnt = Counter()
    for ans, mentions, _ in records or []:
        if not is_blank(ans) and want(ans, mentions):
            cnt.update({p for p in map(page_of, ans.citations or []) if p})
    return sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))


# --- quotes -----------------------------------------------------------------------------------------------------
# One documented light clean, applied to a whole stored answer (clean_text) and to the line a quote comes from:
# `**`, `*`, `__` and backticks removed; list and heading markers removed from the start of a line; markdown links
# removed together with the label inside them and the bracket round them (a source label); runs of spaces made one.
# It never adds a word and never touches a digit. A published quote is a contiguous piece of clean_text(answer).
# Beyond the clean, a quote is never patched: a sentence that carries a phone, street, link, host name or an
# unbalanced bracket, or that does not end in . ! or ?, is dropped, not cut. The line then says no reason was given.
_LINK = re.compile(r"\(\s*\[[^\]]*\]\([^)]*\)\s*\)|\[[^\]]*\]\([^)]*\)")
_MARKER = re.compile(r"^\s*(?:\d+[.)]|[-*•–]|#{1,4})\s+")
_HOSTLIKE = re.compile(r"\b[\w-]+\.(?:com|org|net|gov|edu|io|co|us|example)\b", re.I)
_ABBREV = frozenset("dr mr mrs ms st jr sr vs inc co ltd no ste rd ave blvd dds dmd md ph".split())
_SOURCE_LABEL = re.compile(r"^\s*(?:sources?|via|according to|phone|tel|address|hours|website|located at)\b", re.I)
MAX_QUOTE = 260


def _clean_line(line: str) -> str:
    t = _LINK.sub("", line)
    t = re.sub(r"\*+|__|`", "", t)
    t = _MARKER.sub("", t, count=1)
    return re.sub(r"[ \t]+", " ", t).strip()


def clean_text(text: str) -> str:
    """The light clean of a whole answer, line by line. A quote must be a contiguous piece of this."""
    return "\n".join(_clean_line(l) for l in (text or "").splitlines())


def _sentences(t: str) -> list:
    """Split at . ! ? followed by a space or the end; not after a known abbreviation (Dr. Ste. Rd.); not inside 5.0."""
    out, start = [], 0
    for m in re.finditer(r"[.!?]+(?=\s|$)", t):
        word = re.search(r"([A-Za-z]+)$", t[:m.start()])
        if word and word.group(1).lower() in _ABBREV and m.group(0) == ".":
            continue
        out.append(t[start:m.end()].strip())
        start = m.end()
    if t[start:].strip():
        out.append(t[start:].strip())
    return out


def _balanced(q: str) -> bool:
    for o, c in ("()", "[]"):
        depth = 0
        for ch in q:
            depth += ch == o
            depth -= ch == c
            if depth < 0:
                return False
        if depth:
            return False
    return True


def _whole(q: str) -> str:
    """The sentence as a quote, or "" when it cannot be published whole."""
    q = q.strip(" :;,·–—-|")
    if not q or len(q) > MAX_QUOTE or q[-1] not in ".!?" or not _balanced(q):
        return ""
    if PHONE.search(q) or STREET.search(q) or "|" in q or "@" in q or re.search(r"https?://|\bwww\.", q, re.I) \
            or _HOSTLIKE.search(q) or _SOURCE_LABEL.match(q):
        return ""
    return q if len(re.findall(r"[A-Za-z]{3,}", q)) >= 3 else ""


def _after_name(rest: str) -> str:
    """Drop the separators and one short bracketed aside (an address or area) that follow a name."""
    rest = rest.lstrip(" :;,·–—-|.")
    m = re.match(r"[(\[][^()\[\]]{0,80}[)\]]", rest)
    if m:
        rest = rest[m.end():].lstrip(" :;,·–—-|.")
    return rest


def _line_candidates(line: str, name: str) -> list:
    """Sentences that can carry a reason from one clean line that names `name`: what follows the name when the name
    leads the line (or a table cell), else the sentence the name is in. Always whole pieces of the line."""
    m = re.search(re.escape(name), line, re.I)
    if m is None:
        return _sentences(line)
    if not re.search(r"[A-Za-z]", line[:m.start()]):
        out = []
        for cell in line[m.end():].split("|"):
            out.extend(_sentences(_after_name(cell)))
        return out
    return [x for x in _sentences(line) if re.search(re.escape(name), x, re.I)]


def quotes_for(records, name: str, others=(), limit=2) -> list:
    """Short phrases the AI gave about `name`, each a whole sentence that is a contiguous piece of clean_text() of a
    stored answer naming `name`; at most one per answer. A sentence that names another business is a comparison, not a
    reason, and is skipped. Nothing is invented or cut: [] when no answer gave a whole reason."""
    key = normalize(name)
    rivals = [normalize(o) for o in others if normalize(o) and normalize(o) != key]
    out = []
    for ans, _, _ in records:
        if is_blank(ans):
            continue
        lines = clean_text(ans.text).splitlines()
        for i, line in enumerate(lines):
            if not key or key not in normalize(line):
                continue
            cands = _line_candidates(line, name)
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            raw_next = (ans.text or "").splitlines()[i + 1] if i + 1 < len(lines) else ""
            if nxt and not re.match(r"\s*(?:\d+[.)]|[-*•#]|\*\*)", raw_next):
                cands += _sentences(nxt)
            for c in cands:
                if any(r in normalize(c) for r in rivals):
                    continue
                q = _whole(c)
                if q and q not in out:
                    out.append(q)
                    break
            break
        if len(out) >= limit:
            break
    return out


def build_evidence(records, target, opener=None) -> dict:
    """JSON-safe evidence of this run: {"domains": [{host, count, type}], "cited": total citations, "unresolved": n,
    "you_cited": citations that look like your own site, "quotes": [[name, [phrases]]] for the top 3 other businesses}."""
    cnt, unresolved = cited_hosts(records, opener)
    doms = [{"host": h, "count": c, "type": host_type(h)} for h, c in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))]
    you = sum(c for h, c in cnt.items() if _own_site(h, target))
    oth = other_businesses(records, target)
    names = [n for n, _, _, _ in oth]
    return {"domains": doms, "cited": sum(cnt.values()), "unresolved": unresolved, "you_cited": you,
            "quotes": [[n, quotes_for(records, n, names)] for n in names[:3]]}


def type_totals(ev) -> Counter:
    t = Counter()
    for d in (ev or {}).get("domains", []):
        t[d["type"]] += d["count"]
    return t


def unresolved_line(ev) -> str:
    """"N of M cited sources could not be read (Gemini redirect links); this list covers the rest." when more than
    UNRESOLVED_SHARE of the citations could not be resolved, else "". M = resolved + unresolved citations."""
    ev = ev or {}
    n = int(ev.get("unresolved") or 0)
    m = int(ev.get("cited") or 0) + n
    if not n or n <= UNRESOLVED_SHARE * m:
        return ""
    return f"{n:,} of {m:,} cited sources could not be read (Gemini redirect links); this list covers the rest."


def types_in_answers(records, labels) -> Counter:
    """Source types cited by the answers that named any of `labels` (other businesses). Redirect links that cannot be
    read without a lookup are skipped: this adds no lookup."""
    want = {normalize(x) for x in labels}
    cnt = Counter()
    for ans, mentions, _ in records:
        if is_blank(ans):
            continue
        if not any((normalize(m.roster_name or m.raw) in want) for m in mentions):
            continue
        for c in ans.citations or []:
            h = host_of(str(c))
            if h and h not in REDIRECT_HOSTS:
                cnt[host_type(h)] += 1
    return cnt
