"""CR-apify-cold-start-pack-2026-12-16 Part B (offline, $0): the staged pack under proposals/cold-start-2026-12-16/.

Listing limits (test_listing.py rules), examples valid against each actor's current input schema (a broken one fails),
README lint (banned claims, dollar amounts, "not charged" wording, vendor names beyond the current listing, link hosts,
Permissions last, H1 = title), sample rows use real dataset fields, the prepared domain-checkup snapshot, and no pack file
can select a live actor for a rebuild.
"""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "proposals" / "cold-start-2026-12-16"
sys.path.insert(0, str(ROOT / "tools"))
import apify_attribution as attribution  # noqa: E402
import apify_changed as changed  # noqa: E402
import apify_guard as guard  # noqa: E402

STORE8 = ["bulk-dns-email-auth-checker", "bulk-domain-availability-checker", "domain-checkup-report", "sitemap-url-extractor",
          "broken-link-auditor", "bulk-pagespeed-checker", "ai-brand-mention-check", "podcast-transcriber"]
PAID_AI = {"ai-brand-mention-check", "podcast-transcriber"}
LISTING_KEYS = {"actor", "title", "description", "seoTitle", "seoDescription", "categories", "keywords"}
CATEGORIES = {"AI", "AGENTS", "AUTOMATION", "BUSINESS", "DEVELOPER_TOOLS", "ECOMMERCE", "INTEGRATIONS", "JOBS", "LEAD_GENERATION",
              "MARKETING", "NEWS", "OPEN_SOURCE", "OTHER", "REAL_ESTATE", "SEO_TOOLS", "SOCIAL_MEDIA", "TRAVEL", "VIDEOS"}
PERMISSION_SENTENCE = "This Actor needs only limited permissions: it reads its input and writes to its own default dataset."
ALLOWED_HOSTS = {"docs.apify.com", "api.apify.com"}
RESERVED = re.compile(r"(^|\.)(example\.(com|net|org)|[a-z0-9-]+\.(example|test|invalid|localhost))$")
CLAIMS = re.compile(r"(?i)n8n|zapier|fastest|#1\b|\bbest\b(?!-)|guaranteed|\bunlimited\b|100%|\b\d[\d,]*\+? (?:users|customers|installs)\b")
NOT_CHARGED = re.compile(r"(?i)not charged|never charged|no charge|free of charge|charges nothing|nothing is charged|failed rows? (?:are )?free")
DOLLAR = re.compile(r"\$\s?\d")
# Provider and vendor names a README must not add beyond what the actor's current README and actor.json already say.
VENDORS = ["Google", "Cloudflare", "OpenAI", "ChatGPT", "GPT", "Gemini", "Claude", "Anthropic", "Groq", "AssemblyAI", "Perplexity",
           "Microsoft", "Zoho", "Proofpoint", "Lighthouse", "Chrome", "Verisign", "GoDaddy", "Namecheap", "Sedo", "Afternic", "Dan.com",
           "HugeDomains", "Route 53", "AWS", "Whisper", "Deepgram", "LibriVox", "Internet Archive", "archive.org", "iTunes"]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def schema(name, rel="input_schema.json"):
    return load(ROOT / name / ".actor" / rel)


def live_text(name):
    return ((ROOT / name / "README.md").read_text() + (ROOT / name / ".actor" / "actor.json").read_text()).lower()


# ---- input validation (the subset of JSON schema the actors' input schemas use)
TYPES = {"array": list, "string": str, "boolean": bool, "integer": int, "object": dict}


def _is(value, t):
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, TYPES[t])


def input_problems(inp, sch):
    """Reasons an input is not valid for an actor input schema (empty = valid)."""
    if not isinstance(inp, dict):
        return ["input is not an object"]
    props = sch["properties"]
    out = [f"unknown key {k}" for k in inp if k not in props]
    out += [f"missing required {k}" for k in sch.get("required", []) if k not in inp]
    for k, v in inp.items():
        p = props.get(k)
        if p is None:
            continue
        if not _is(v, p["type"]):
            out.append(f"{k}: not {p['type']}")
            continue
        if "enum" in p and v not in p["enum"]:
            out.append(f"{k}: not in enum")
        if p["type"] == "integer" and not (p.get("minimum", v) <= v <= p.get("maximum", v)):
            out.append(f"{k}: out of range")
        if p["type"] == "string" and not (p.get("minLength", 0) <= len(v) <= p.get("maxLength", len(v))):
            out.append(f"{k}: bad length")
        if p["type"] == "array":
            if not (p.get("minItems", 0) <= len(v) <= p.get("maxItems", len(v))):
                out.append(f"{k}: bad item count")
            items = p.get("items") or {}
            for item in v:
                if "type" in items and not _is(item, items["type"]):
                    out.append(f"{k}: item not {items['type']}")
                if "enum" in items and item not in items["enum"]:
                    out.append(f"{k}: item not in enum")
    return out


def hosts_in(value):
    text = json.dumps(value) if not isinstance(value, str) else value
    return {h.lower() for h in re.findall(r"https?://([^/\s\"'`)<>\]]+)", text)} | {h.lower() for h in re.findall(r"\b(www\.[a-z0-9.-]+)", text)}


def host_ok(host, extra=()):
    host = host.split(":")[0].split("@")[-1]
    return host in ALLOWED_HOSTS or bool(RESERVED.search(host)) or host in extra


# ---- README lint
def readme_problems(name, text, title):
    out = []
    lines = text.splitlines()
    if not lines or lines[0] != f"# {title}":
        out.append("H1 is not '# ' + title")
    if len(re.findall(r"(?m)^# ", text)) != 1:
        out.append("exactly one H1")
    last = text.strip().split("\n## ")[-1]
    if not (last.startswith("Permissions") and PERMISSION_SENTENCE in last):
        out.append("does not end with the Permissions section")
    if CLAIMS.search(text):
        out.append(f"banned claim: {CLAIMS.search(text).group(0)}")
    if NOT_CHARGED.search(text):
        out.append(f"'not charged' wording: {NOT_CHARGED.search(text).group(0)}")
    if DOLLAR.search(text):
        out.append("dollar amount")
    live = live_text(name)
    out += [f"vendor not in the current listing: {v}" for v in VENDORS
            if re.search(rf"(?<![\w.-]){re.escape(v)}(?![\w-])", text) and v.lower() not in live]
    out += [f"link host not allowed: {h}" for h in sorted(hosts_in(text)) if not host_ok(h)]
    return out


def first_screen_problems(name, text):
    out = []
    first = text.split("\n## ", 1)[0]
    if len(first.strip().splitlines()) > 16:
        out.append("first screen longer than 16 lines")
    if not ("**Returns**" in first and "**Cost:**" in first and "Pricing tab" in first):
        out.append("first screen needs Returns, Cost and the Pricing tab")
    block = re.search(r"```json\n(.*?)\n```", first, re.S)
    if not block:
        return out + ["no JSON input example on the first screen"]
    example = json.loads(block.group(1))
    out += input_problems(example, schema(name))
    returns = re.search(r"\*\*Returns\*\*(.*)", first).group(1)
    named = set(re.findall(r"`(\w+)`", returns))
    props = set(schema(name, "dataset_schema.json")["fields"]["properties"])
    if not named or not named <= props:
        out.append(f"Returns names unknown fields {sorted(named - props)}")
    return out


# ---- listing.json
@pytest.mark.parametrize("name", STORE8)
def test_pack_files_exist(name):
    for f in ("README.md", "listing.json", "examples.json", "sample-output.json"):
        assert (PACK / name / f).is_file(), f"{name}/{f}"
    assert not (PACK / name / ".actor").exists()  # never mistaken for an actor folder


@pytest.mark.parametrize("name", STORE8)
def test_listing_limits_and_keys(name):
    lst = load(PACK / name / "listing.json")
    assert set(lst) == LISTING_KEYS and lst["actor"] == name
    assert 0 < len(lst["title"]) < 60, lst["title"]
    assert 0 < len(lst["seoTitle"]) <= 60, lst["seoTitle"]
    assert 0 < len(lst["seoDescription"]) <= 160, len(lst["seoDescription"])
    spec = importlib.util.spec_from_file_location("ssm", ROOT / "tools" / "sync-store-meta.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert 1 <= len(lst["description"]) <= min(300, m.MAX_DESCRIPTION), len(lst["description"])
    assert 1 <= len(lst["categories"]) <= 3 and set(lst["categories"]) <= CATEGORIES
    for field in ("title", "description", "seoTitle", "seoDescription"):
        assert not CLAIMS.search(lst[field]) and not DOLLAR.search(lst[field]) and not NOT_CHARGED.search(lst[field]), field
        assert not hosts_in(lst[field]), field


@pytest.mark.parametrize("name", STORE8)
def test_keywords_have_a_source_or_say_estimate(name):
    kws = load(PACK / name / "listing.json")["keywords"]
    assert kws and len({k["term"] for k in kws}) == len(kws)
    for k in kws:
        assert k["term"].strip() and k["term"] == k["term"].lower()
        if k["source"] != "estimate":
            assert k["source"].strip() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", k.get("date", "")), k


@pytest.mark.parametrize("name", STORE8)
def test_target_queries_are_pack_keywords(name):
    terms = {k["term"] for k in load(PACK / name / "listing.json")["keywords"]}
    queries = attribution.TARGET_QUERIES[name]
    assert 1 <= len(queries) <= 3 and set(queries) <= terms


def test_target_queries_cover_exactly_the_store_eight():
    assert set(attribution.TARGET_QUERIES) == set(STORE8)


# ---- examples.json
@pytest.mark.parametrize("name", STORE8)
def test_examples_valid_against_current_input_schema(name):
    ex = load(PACK / name / "examples.json")
    assert ex["actor"] == name and 2 <= len(ex["examples"]) <= 3
    sch = schema(name)
    prefill_hosts = set().union(*(hosts_in(p["prefill"]) for p in sch["properties"].values() if "prefill" in p))
    for e in ex["examples"]:
        assert e["title"] and e["why"]
        assert input_problems(e["input"], sch) == [], (e["title"], input_problems(e["input"], sch))
        assert all(host_ok(h, prefill_hosts) for h in hosts_in(e["input"])), hosts_in(e["input"])


BROKEN = [
    ("bulk-dns-email-auth-checker", {"domains": ["example.com"], "noSuchKey": 1}, "unknown key"),
    ("bulk-dns-email-auth-checker", {"includeRecords": True}, "missing required"),
    ("bulk-dns-email-auth-checker", {"domains": "example.com"}, "not array"),
    ("bulk-dns-email-auth-checker", {"domains": ["example.com"], "concurrency": 99}, "out of range"),
    ("broken-link-auditor", {"startUrls": ["https://example.com/"], "mode": "spider"}, "not in enum"),
    ("bulk-pagespeed-checker", {"urls": ["https://example.com/"], "strategies": ["tablet"]}, "item not in enum"),
    ("ai-brand-mention-check", {"brand": "X"}, "bad length"),
    ("ai-brand-mention-check", {"brand": "Example Co", "promptCount": 9}, "out of range"),
    ("podcast-transcriber", {"sources": ["https://example.com/feed.xml"]}, "missing required"),
    ("podcast-transcriber", {"sources": ["https://example.com/feed.xml"], "confirmRights": "yes"}, "not boolean"),
]


@pytest.mark.parametrize("name,inp,why", BROKEN)
def test_broken_example_fails(name, inp, why):
    assert any(why in p for p in input_problems(inp, schema(name)))


def test_outside_host_in_an_example_is_caught():
    assert not host_ok("github.com") and not host_ok("www.archive.org") and host_ok("docs.apify.com")
    assert host_ok("example.com") and host_ok("lead-one.example") and host_ok("www.example.org") and not host_ok("example.co")


def _config_int(name, rel, const):
    return int(re.search(rf"^{const}\s*=\s*(\d+)", (ROOT / name / rel).read_text(), re.M).group(1))


def test_free_plan_caps_stated_for_paid_ai_actors_match_the_code():
    brand = load(PACK / "ai-brand-mention-check" / "examples.json")["freePlanCap"]
    assert _config_int("ai-brand-mention-check", "src/config.py", "DEFAULT_FREE_PLAN_MAX_ROWS") == 0 and "plan: 0 rows" not in brand
    sample = _config_int("ai-brand-mention-check", "src/config.py", "FREE_SAMPLE_QUESTIONS")
    assert f"a {sample}-question sample" in brand and f"FREE_SAMPLE_QUESTIONS = {sample}" in brand  # S5: the code gives a sample
    assert f"at most {_config_int('ai-brand-mention-check', 'src/config.py', 'PAID_MAX_ROWS')} rows" in brand
    pod = load(PACK / "podcast-transcriber" / "examples.json")["freePlanCap"]
    minutes = _config_int("podcast-transcriber", "src/config.py", "FREE_PLAN_MINUTES")
    assert f"at most {minutes} audio minutes per run" in pod
    index = (PACK / "README.md").read_text()
    assert "free Apify plan: 0 rows" not in index and f"free Apify plan: a {sample}-question sample" in index and f"free Apify plan: at most {minutes} audio minutes per run" in index
    for name in set(STORE8) - PAID_AI:
        assert "freePlanCap" not in load(PACK / name / "examples.json")


def test_paid_ai_demo_inputs_stay_small():
    for e in load(PACK / "ai-brand-mention-check" / "examples.json")["examples"]:
        rows = e["input"].get("promptCount", 3) * len(e["input"].get("engines", ["chatgpt", "gemini", "claude"]))
        assert rows <= 2
    for e in load(PACK / "podcast-transcriber" / "examples.json")["examples"]:
        assert e["input"]["maxEpisodesPerFeed"] == 1 and len(e["input"]["sources"]) == 1


# ---- README lint
@pytest.mark.parametrize("name", STORE8)
def test_pack_readme_passes_lint(name):
    title = load(PACK / name / "listing.json")["title"]
    text = (PACK / name / "README.md").read_text()
    assert readme_problems(name, text, title) == []
    assert first_screen_problems(name, text) == []
    assert len(text.split()) >= 300


@pytest.mark.parametrize("name", STORE8)
def test_readme_json_blocks_use_real_fields(name):
    text = (PACK / name / "README.md").read_text()
    known = set(schema(name)["properties"]) | set(schema(name, "dataset_schema.json")["fields"]["properties"])
    for block in re.findall(r"```json\n(.*?)\n```", text, re.S):
        data = json.loads(block)
        for row in data if isinstance(data, list) else [data]:
            assert set(row) <= known, set(row) - known
    assert "illustrative" in text.lower()


GOOD = "bulk-dns-email-auth-checker"


def _good():
    return (PACK / GOOD / "README.md").read_text(), load(PACK / GOOD / "listing.json")["title"]


@pytest.mark.parametrize("inject,why", [
    ("The #1 checker.", "banned claim"),
    ("The best checker.", "banned claim"),
    ("The fastest checker.", "banned claim"),
    ("Results guaranteed.", "banned claim"),
    ("Trusted by 1,200 users.", "banned claim"),
    ("Only $5 a run.", "dollar amount"),
    ("Failed rows are not charged.", "'not charged' wording"),
    ("Failed rows free.", "'not charged' wording"),
    ("Powered by OpenAI.", "vendor not in the current listing"),
    ("See https://github.com/someone/repo for more.", "link host not allowed"),
    ("Visit www.someshop.io today.", "link host not allowed"),
])
def test_lint_catches_each_problem(inject, why):
    text, title = _good()
    bad = text.replace("## Who it is for", f"{inject}\n\n## Who it is for", 1)
    assert any(why in p for p in readme_problems(GOOD, bad, title)), readme_problems(GOOD, bad, title)


def test_lint_allows_apify_docs_api_and_reserved_hosts():
    text, title = _good()
    ok = text.replace("## Who it is for", "See https://docs.apify.com/x, https://api.apify.com/v2 and https://shop.example/a.\n\n## Who it is for", 1)
    assert readme_problems(GOOD, ok, title) == []


def test_lint_catches_wrong_h1_and_missing_permissions_end():
    text, title = _good()
    assert any("H1" in p for p in readme_problems(GOOD, text, title + " X"))
    assert any("Permissions" in p for p in readme_problems(GOOD, text + "\n## FAQ\n\nMore.\n", title))


def test_vendor_rule_is_per_actor():
    # Cloudflare is in the current DNS listing, so it may stay there; the brand-mention listing never names it.
    assert "cloudflare" in live_text("bulk-dns-email-auth-checker")
    text = (PACK / "ai-brand-mention-check" / "README.md").read_text().replace("## Who it is for", "Uses Cloudflare.\n\n## Who it is for", 1)
    title = load(PACK / "ai-brand-mention-check" / "listing.json")["title"]
    assert any("Cloudflare" in p for p in readme_problems("ai-brand-mention-check", text, title))


# ---- sample output
@pytest.mark.parametrize("name", STORE8)
def test_sample_output_is_labelled_and_uses_dataset_fields(name):
    s = load(PACK / name / "sample-output.json")
    assert s["actor"] == name and s["rows"]
    assert s["label"] == "illustrative" or re.fullmatch(r"\d{4}-\d{2}-\d{2}", s.get("runDate", ""))
    props = set(schema(name, "dataset_schema.json")["fields"]["properties"])
    for row in s["rows"]:
        assert set(row) <= props, set(row) - props
    assert all(host_ok(h) for h in hosts_in(s["rows"]))


# ---- no real-looking domain in a README or sample output (Risk & Review, 16 Dec 2026; repeat of the 12 Dec fix)
IANA_TLDS = {line.strip().lower() for line in (ROOT / "bulk-domain-availability-checker" / "src" / "iana_tlds.txt").read_text().splitlines()
             if line.strip() and not line.startswith("#")}
DOMAIN_TOKEN = re.compile(r"(?<![\w.-])((?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+([a-z]{2,63}))(?![\w(\[-])", re.I)  # followed by ( or [ is code: client.actor(...)


def real_domains(text):
    """Domain-looking tokens whose last label is a real IANA TLD, minus reserved names, the Apify docs/API hosts and code calls."""
    out = set()
    for m in DOMAIN_TOKEN.finditer(text):
        name, tld = m.group(1).lower(), m.group(2).lower()
        if tld in IANA_TLDS and not host_ok(name):
            out.add(name)
    return sorted(out)


@pytest.mark.parametrize("name", STORE8)
@pytest.mark.parametrize("fname", ["README.md", "sample-output.json"])
def test_no_real_domain_in_readme_or_sample_output(name, fname):
    assert real_domains((PACK / name / fname).read_text(encoding="utf-8")) == []


def test_no_real_domain_in_brand_mention_readme():
    # Risk & Review FLAG on 7ae8e155 (17 Dec 2026): the output example cited asana.com.
    assert real_domains((ROOT / "ai-brand-mention-check" / "README.md").read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("text,found", [
    ('"domain": "getrentguitar.io"', ["getrentguitar.io"]),
    ("Mail sales@acme-widgets.com today.", ["acme-widgets.com"]),
    ("Check shop.co.uk and Example.COM.", ["shop.co.uk"]),
    ("getrentguitar.example, a.test, example.net, www.example.org, docs.apify.com", []),
    ("sitemap.xml, robots.txt, os.environ, client.dataset", []),
    ('run = client.actor("x").call()', []),
    ("See acme.actor for more.", ["acme.actor"]),
])
def test_real_domain_lint_catches_and_allows(text, found):
    assert real_domains(text) == found


# ---- domain-checkup-report: the pinned snapshot update is prepared, not applied
def test_domain_checkup_snapshot_prepared_in_pack_not_applied():
    d = PACK / "domain-checkup-report"
    snap, lst = load(d / "live_listing_snapshot.json"), load(d / "listing.json")
    live = load(ROOT / "domain-checkup-report" / "tests" / "live_listing_snapshot.json")
    assert set(snap) == set(live)
    assert all(snap[k] == lst[k] for k in ("title", "description", "seoTitle", "seoDescription", "categories"))
    assert snap["readme_sha256"] == hashlib.sha256((d / "README.md").read_bytes()).hexdigest()
    assert live["readme_sha256"] == hashlib.sha256((ROOT / "domain-checkup-report" / "README.md").read_bytes()).hexdigest()
    assert snap["readme_sha256"] != live["readme_sha256"]


# ---- no live actor folder is part of the proposals
def test_pack_files_never_select_a_live_actor():
    files = [str(p.relative_to(ROOT.parent)) for p in PACK.rglob("*") if p.is_file()]
    assert files and all(f.startswith("apify-actors/proposals/") for f in files)
    assert changed.select(files) == []
    assert changed.select(["apify-actors/proposals/README.md", "apify-actors/proposals/x/sitemap-url-extractor/README.md"]) == []


def test_push_workflow_paths_never_cover_proposals():
    wf = (ROOT.parent / ".github" / "workflows" / "apify-push.yml").read_text()
    on_block = wf.split("\non:")[1].split("\npermissions:")[0]
    paths = re.findall(r"- '([^']+)'", on_block)
    assert paths and not any(p.startswith("apify-actors/proposals") or p in ("apify-actors/**", "apify-actors/*") for p in paths)
    assert all(p == ".github/workflows/apify-push.yml" or p.split("/")[1] in guard.LIVE for p in paths)


def test_proposals_is_not_an_actor_and_compat_check_still_passes():
    assert "proposals" not in {p.parent.parent.name for p in ROOT.glob("*/.actor/actor.json")}
    assert "proposals" not in guard.LIVE + guard.PRIVATE
    spec = importlib.util.spec_from_file_location("apify_compat", ROOT / "tools" / "apify_compat.py")
    compat = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(compat)
    assert compat.check_proposals() == []


def test_links_go_to_apify_store_pages_only_with_utm_tags():
    text = (PACK / "links.md").read_text()
    urls = re.findall(r"https?://\S+", text)
    assert len(urls) == len(STORE8) * 4
    for u in urls:
        m = re.fullmatch(r"https://apify\.com/looped_kite/([a-z0-9-]+)\?utm_source=([a-z]+)&utm_medium=([a-z]+)&utm_campaign=coldstart-([a-z0-9-]+)", u)
        assert m and m.group(1) == m.group(4) and m.group(1) in STORE8, u
