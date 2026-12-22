"""Contract tests for the private RapidAPI proxy actors. Offline: no call to api.apify.com or any other site."""
import fnmatch
import importlib.util
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PROXY = ROOT / "rapidapi-proxy"
PUBLIC = ["bulk-domain-availability-checker", "bulk-dns-email-auth-checker", "sitemap-url-extractor"]
PRIVATE = ["rapidapi-" + n for n in PUBLIC]
PLACEHOLDER = "RAPIDAPI_SECRET_APIFY_TOKEN"
PRICE = re.compile(r"(?<!\\)\$\s?\d|eventTieredPricingUsd|pricePerUnit|pricingPerEvent|pay[- ]per[- ]result|USD")


def load_script():
    spec = importlib.util.spec_from_file_location("live_run_sync_test", PROXY / "scripts" / "live_run_sync_test.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def new_files():
    out = [ROOT / "shared" / "rapidapi_caps.py"] + sorted((ROOT / "tests").glob("test_rapidapi_*.py"))
    for d in [PROXY] + [ROOT / n for n in PRIVATE]:
        out += [p for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".png"]
    return out


# ---- vendored caps -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", PRIVATE)
def test_vendored_caps_identical_to_shared(name):
    assert (ROOT / name / "src" / "rapidapi_caps.py").read_bytes() == (ROOT / "shared" / "rapidapi_caps.py").read_bytes()


def test_no_runtime_import_from_shared():
    for n in PRIVATE:
        for p in (ROOT / n / "src").glob("*.py"):
            assert "../shared" not in p.read_text() and "from shared" not in p.read_text(), p


# ---- actor.json ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", PRIVATE)
def test_actor_json_private_unpriced_180s_256mb(name):
    a = json.loads((ROOT / name / ".actor" / "actor.json").read_text())
    assert a["name"] == name
    assert a["defaultRunOptions"]["timeoutSecs"] == 180 and a["defaultRunOptions"]["memoryMbytes"] == 256
    assert a["minMemoryMbytes"] == 256
    assert not any("pric" in k.lower() or "pay" in k.lower() for k in a)
    assert "apify push" in a["_comment"] and "PUT" in a["_comment"]


@pytest.mark.parametrize("name", PRIVATE)
def test_no_prices_and_no_charging(name):
    d = ROOT / name
    for p in list((d / ".actor").glob("*.json")) + [d / "README.md", d / "CHANGELOG.md"]:
        assert not PRICE.search(p.read_text()), p
    for p in (d / "src").glob("*.py"):
        assert "charged_event_name" not in p.read_text(), p
    readme = (d / "README.md").read_text()
    assert "Private RapidAPI proxy copy" in readme and "Unpublished and unpriced" in readme and "256 KiB" in readme


def test_allow_lists_and_public_actors_untouched_by_name():
    """Only apify-push.yml may name a RapidAPI backend (manual private push, CR-apify-push-rapidapi-manual-dispatch)."""
    for f in (ROOT.parent / ".github" / "workflows").rglob("*"):
        if f.is_file() and f.name != "apify-push.yml":
            assert "rapidapi-" not in f.read_text(errors="ignore"), f


# ---- OpenAPI -------------------------------------------------------------------------------------------------------

def spec_path(name):
    """Every upstream spec lives in its actor folder as openapi.json (sitemap moved there 22 Dec 2026)."""
    return ROOT / name / "openapi.json"


@pytest.mark.parametrize("name", PRIVATE)
def test_openapi(name):
    doc = yaml.safe_load(spec_path(name).read_text())
    assert doc["openapi"].startswith("3.") and doc["servers"] == [{"url": "https://api.apify.com"}]
    (path, item), = doc["paths"].items()
    assert path == f"/v2/actors/looped_kite~{name}/run-sync-get-dataset-items" and list(item) == ["post"]
    op = item["post"]
    q, = [p for p in op["parameters"] if p["name"] == "timeout"]
    assert q["in"] == "query" and q["required"] is True and q["schema"]["enum"] == [180]
    sch = json.loads((ROOT / name / ".actor" / "input_schema.json").read_text())
    body = op["requestBody"]["content"]["application/json"]["schema"]
    assert set(body["properties"]) == set(sch["properties"])
    for k, v in sch["properties"].items():
        for lim in ("maximum", "maxItems"):
            assert body["properties"][k].get(lim) == v.get(lim), (k, lim)
    ok = op["responses"]["201"]["content"]["application/json"]["schema"]
    assert ok["type"] == "array"
    fields = json.loads((ROOT / name / ".actor" / "dataset_schema.json").read_text())["fields"]["properties"]
    assert set(ok["items"]["properties"]) == set(fields)
    assert {"400", "408", "413", "504"} <= set(op["responses"])
    assert "UNVERIFIED" in doc["info"]["description"]


def test_openapi_lowered_maxima():
    def props(n):
        return json.loads((ROOT / n / ".actor" / "input_schema.json").read_text())["properties"]
    a, d, s = (props(n) for n in PRIVATE)
    assert (a["maxDomains"]["maximum"], a["concurrency"]["maximum"]) == (150, 20)
    assert [a[k]["maxItems"] for k in ("keywords", "tlds", "prefixes", "suffixes")] == [80, 15, 8, 8]
    assert (d["maxDomains"]["maximum"], d["concurrency"]["maximum"], d["dkimSelectors"]["maxItems"]) == (100, 10, 17)
    assert (s["startUrls"]["maxItems"], s["maxUrlsPerSite"]["maximum"], s["maxSitemaps"]["maximum"]) == (3, 400, 10)


@pytest.mark.parametrize("name", PRIVATE)
def test_mapping_note(name):
    text = (PROXY / "mapping" / f"{name}.md").read_text()
    assert f"`https://api.apify.com/v2/actors/looped_kite~{name}/run-sync-get-dataset-items?timeout=180`" in text
    assert "POST" in text and "`Authorization`" in text and f"`Bearer {PLACEHOLDER}`" in text
    assert not PRICE.search(text)


# ---- no secrets ----------------------------------------------------------------------------------------------------

def test_no_token_values_or_real_bearer_in_new_files():
    token = re.compile("apify" + r"_api_[A-Za-z0-9]{10,}")
    bearer = re.compile("Bear" + r"er\s+([^\s`'\"),]+)")
    files = new_files()
    assert len(files) > 30
    for p in files:
        text = p.read_text(errors="ignore")
        assert not token.search(text), p
        for m in bearer.finditer(text):
            v = m.group(1)
            assert v == PLACEHOLDER or v[0] in "{$<" or v in ("token", "<token>"), f"{p}: Bearer {v!r}"


def test_bearer_scan_catches_a_real_looking_value():
    bearer = re.compile("Bear" + r"er\s+([^\s`'\"),]+)")
    sample = "Authorization: Bear" + "er abc123SECRET"
    assert bearer.search(sample).group(1) == "abc123SECRET"


# ---- live script guards (fake HTTP server, never api.apify.com) ----------------------------------------------------

class Fake:
    def __init__(self, status=201, payload=None):
        self.requests = []
        outer = self

        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                outer.requests.append((self.path, self.headers.get("Authorization"), json.loads(self.rfile.read(n))))
                data = json.dumps(payload if payload is not None else []).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *a):
                pass
        self.srv = HTTPServer(("127.0.0.1", 0), H)
        self.base = f"http://127.0.0.1:{self.srv.server_port}"
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


@pytest.fixture
def fake():
    made = []

    def make(**kw):
        f = Fake(**kw)
        made.append(f)
        return f
    yield make
    for f in made:
        f.close()


TOKEN = "tok-fake-unit-test-value"


def env(base, actor):
    return {"APIFY_TOKEN": TOKEN, "APIFY_ACTOR_ID": actor, "APIFY_API_BASE": base}


PUBLIC_TARGETS = ["mKqSGmlx8krmtqgpU", "VnrYq91nbRYrRMmS1", "HcsxPAYrb95rOsOrQ"] + PUBLIC + ["looped_kite~" + n for n in PUBLIC] + \
    ["looped_kite/" + n for n in PUBLIC] + ["someone~" + PUBLIC[0]]


@pytest.mark.parametrize("target", PUBLIC_TARGETS)
def test_live_script_refuses_public_targets_without_any_request(fake, capsys, target):
    f = fake()
    assert load_script().main(env(f.base, target)) == 2
    assert f.requests == []
    out = capsys.readouterr()
    assert TOKEN not in out.out + out.err


@pytest.mark.parametrize("target", ["", "some-other-actor", "abc123XYZ", "looped_kite~broken-link-auditor", "other~rapidapi-sitemap-url-extractor"])
def test_live_script_refuses_unknown_targets(fake, target):
    f = fake()
    assert load_script().main(env(f.base, target)) == 2 and f.requests == []


def test_live_script_needs_token(fake):
    f = fake()
    e = env(f.base, "rapidapi-sitemap-url-extractor")
    e.pop("APIFY_TOKEN")
    assert load_script().main(e) == 2 and f.requests == []


GOOD = {
    "rapidapi-bulk-domain-availability-checker": [{"domain": "google.com", "status": "registered", "available": False},
                                                  {"domain": "example.com", "status": "registered", "available": False}],
    "rapidapi-bulk-dns-email-auth-checker": [{"domain": "google.com", "resolves": True, "mx": [{"host": "smtp.google.com"}], "dmarc": "v=DMARC1; p=reject"}],
    "rapidapi-sitemap-url-extractor": [{"url": "https://docs.apify.com/a"}],
}


@pytest.mark.parametrize("name", PRIVATE)
@pytest.mark.parametrize("prefix", ["", "looped_kite~", "looped_kite/"])
def test_live_script_runs_private_target_and_sends_expected_request(fake, capsys, name, prefix):
    f = fake(payload=GOOD[name])
    assert load_script().main(env(f.base, prefix + name)) == 0
    (path, auth, body), = f.requests
    assert path == f"/v2/actors/looped_kite~{name}/run-sync-get-dataset-items?timeout=180"
    assert auth == f"Bearer {TOKEN}"
    if "sitemap" in name:
        assert body["startUrls"] == ["https://docs.apify.com/sitemap.xml"] and body["maxUrlsPerSite"] <= 10 and body["checkStatus"] is False
    out = capsys.readouterr()
    assert TOKEN not in out.out + out.err


def test_live_script_sitemap_empty_array_is_a_failure(fake, capsys):
    f = fake(payload=[])
    assert load_script().main(env(f.base, "rapidapi-sitemap-url-extractor")) == 1
    out = capsys.readouterr()
    assert TOKEN not in out.out + out.err


@pytest.mark.parametrize("name", PRIVATE)
def test_live_script_wrong_results_and_bad_status_fail(fake, capsys, name):
    assert load_script().main(env(fake(payload=[{"domain": "x"}]).base, name)) == 1
    assert load_script().main(env(fake(status=400, payload={"error": {"message": "x " + TOKEN}}).base, name)) == 1
    assert load_script().main(env(fake(status=200, payload=GOOD[name]).base, name)) == 1  # run-sync success is 201
    out = capsys.readouterr()
    assert TOKEN not in out.out + out.err


def test_live_script_never_targets_apify_by_default_in_tests():
    src = (PROXY / "scripts" / "live_run_sync_test.py").read_text()
    assert 'DEFAULT_BASE = "https://api.apify.com"' in src.replace("'", '"')
    assert "APIFY_TOKEN" in src and "print(" in src and "print(token" not in src


def test_rapidapi_copies_never_auto_pushed():
    """Availability and DNS: manual private push only (CR-apify-push-rapidapi-manual-dispatch); sitemap: not in apify-push at all."""
    import sys

    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import apify_guard as guard
    finally:
        sys.path.remove(str(ROOT / "tools"))
    manual = {"rapidapi-bulk-domain-availability-checker", "rapidapi-bulk-dns-email-auth-checker"}
    for f in (ROOT.parent / ".github" / "workflows" / "apify-push.yml",):
        wf = yaml.safe_load(f.read_text())
        on = wf.get("on", wf.get(True))
        options = on["workflow_dispatch"]["inputs"]["actor"]["options"]
        paths = on["push"]["paths"]
        for n in PRIVATE:
            assert n not in guard.LIVE, n
            assert (n in guard.PRIVATE) == (n in manual) == (n in options), (f, n)
            assert not any(fnmatch.fnmatch(f"apify-actors/{n}/x", pat) for pat in paths), (f, n)
