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
               "dentistry.com", "yext.com", "foursquare.com", "nextdoor.com", "angieslist.com", "expertise.com")
REVIEWS = ("yelp.com", "trustpilot.com", "google.com", "bbb.org", "facebook.com", "tripadvisor.com", "reddit.com")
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


def _clean_quote(text: str) -> str:
    """One readable phrase from a list item: links, phones, street addresses and table pipes removed."""
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", "", text)                 # markdown links
    t = re.sub(r"https?://\S+|\bwww\.\S+", "", t)
    t = PHONE.sub("", t)
    t = STREET.sub("", t)
    t = re.sub(r"\*\*|__|`", "", re.sub(r"^\s*(?:\d+[.)]|[-*•–]|#{1,4})\s+", "", t.strip()))
    cells = [c.strip(" :;,·–—-") for c in t.split("|")]
    t = max(cells, key=lambda c: len(re.findall(r"[A-Za-z]{3,}", c)), default="")
    t = re.sub(r"\s+", " ", t).strip(" :;,·–—-")
    m = re.match(r"(.{25,200}?[.!?])(?:\s|$)", t)
    return (m.group(1) if m else t[:200]).strip(" :;,·–—-*(")


def quotes_for(records, name: str, others=(), limit=2) -> list:
    """Short phrases the AI gave about `name`, from the line that names it (or the line after it). A line that
    names several businesses is a list, not a reason, and is skipped. Nothing is invented: [] when no answer
    gave anything beyond the name."""
    key = normalize(name)
    rivals = [normalize(o) for o in others if normalize(o) and normalize(o) != key]
    out = []
    for ans, _, _ in records:
        if is_blank(ans):
            continue
        lines = (ans.text or "").splitlines()
        for i, line in enumerate(lines):
            nl = normalize(line)
            if not key or key not in nl:
                continue
            cands = [line] + ([lines[i + 1]] if i + 1 < len(lines) and not re.match(r"\s*(?:\d+[.)]|[-*•#]|\*\*)", lines[i + 1]) else [])
            for c in cands:
                nc = normalize(c)
                if sum(1 for r in rivals if r in nc) >= 1 and c is not line:
                    continue
                if sum(1 for r in rivals if r in nc) >= 2:
                    continue
                q = _clean_quote(re.sub(re.escape(name), "", c, flags=re.I) if c is line else c)
                if len(re.findall(r"[A-Za-z]{3,}", q)) >= 4 and q not in out:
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
