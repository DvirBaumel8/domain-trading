"""OpenAPI 3 specs of the RapidAPI availability and DNS/email-auth APIs (CR-rapidapi-latency-and-docs-2026-12-14).

openapi-spec-validator is not in any requirements file, so this is a structural check of the OpenAPI 3.0 rules the
specs use, plus: every example validates against its schema, and every route in code is in the spec (and nothing else).
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APIS = ["rapidapi-bulk-domain-availability-checker", "rapidapi-bulk-dns-email-auth-checker"]
PUBLIC_APIS = APIS + ["rapidapi-sitemap-url-extractor"]  # sitemap: NOTE-rapidapi-sitemap-hub-host-and-vm-recheck-2026-12-22
METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}
TYPES = {"string", "number", "integer", "boolean", "array", "object"}
SCHEMA_KEYS = {"type", "properties", "items", "required", "description", "default", "enum", "nullable", "minimum", "maximum",
               "maxItems", "minItems", "additionalProperties", "$ref", "example", "format", "oneOf", "anyOf", "allOf"}


def spec(name):
    return json.loads((ROOT / name / "openapi.json").read_text())


def resolve(doc, node):
    while isinstance(node, dict) and "$ref" in node:
        ref = node["$ref"]
        assert ref.startswith("#/"), ref
        cur = doc
        for part in ref[2:].split("/"):
            assert part in cur, f"unresolved $ref {ref}"
            cur = cur[part]
        node = cur
    return node


def check_schema(doc, s, where):
    s = resolve(doc, s)
    assert isinstance(s, dict), where
    assert set(s) <= SCHEMA_KEYS, (where, set(s) - SCHEMA_KEYS)
    if "type" in s:
        assert s["type"] in TYPES, where
    if s.get("type") == "array":
        assert "items" in s, f"{where}: OpenAPI 3.0 arrays need items"
    if "items" in s:
        check_schema(doc, s["items"], where + "[]")
    for k, v in (s.get("properties") or {}).items():
        check_schema(doc, v, f"{where}.{k}")
    for r in s.get("required") or []:
        assert r in (s.get("properties") or {}), (where, r)


def conforms(doc, value, s, where="$"):
    """Small validator for the keywords these specs use."""
    s = resolve(doc, s)
    if value is None:
        assert s.get("nullable") or "type" not in s, f"{where}: null not allowed"
        return
    t = s.get("type")
    py = {"string": str, "boolean": bool, "array": list, "object": dict, "integer": int, "number": (int, float)}
    if t:
        assert isinstance(value, py[t]) and not (t in ("integer", "number") and isinstance(value, bool)), f"{where}: not {t}"
    if "enum" in s:
        assert value in s["enum"], where
    if "maximum" in s:
        assert value <= s["maximum"], where
    if "minimum" in s:
        assert value >= s["minimum"], where
    if "maxItems" in s:
        assert len(value) <= s["maxItems"], where
    if t == "array" and "items" in s:
        for i, v in enumerate(value):
            conforms(doc, v, s["items"], f"{where}[{i}]")
    if t == "object":
        props = s.get("properties") or {}
        for r in s.get("required") or []:
            assert r in value, f"{where}: missing {r}"
        if s.get("additionalProperties") is False:
            assert set(value) <= set(props), f"{where}: extra {set(value) - set(props)}"
        for k, v in value.items():
            if k in props:
                conforms(doc, v, props[k], f"{where}.{k}")


@pytest.mark.parametrize("name", APIS)
def test_spec_is_structurally_valid_openapi_3(name):
    doc = spec(name)
    assert re.fullmatch(r"3\.0\.\d+", doc["openapi"])
    assert isinstance(doc["info"]["title"], str) and isinstance(doc["info"]["version"], str)
    assert doc["servers"] and all(s["url"].startswith("https://") for s in doc["servers"])
    assert set(doc) <= {"openapi", "info", "servers", "paths", "components", "security", "tags", "externalDocs"}
    op_ids = []
    for path, item in doc["paths"].items():
        assert path.startswith("/")
        for method, op in item.items():
            assert method in METHODS, method
            op_ids.append(op["operationId"])
            for p in op.get("parameters", []):
                p = resolve(doc, p)
                assert p["in"] in {"query", "header", "path", "cookie"} and p["name"] and "schema" in p
                if p["in"] == "path":
                    assert p["required"] is True and "{" + p["name"] + "}" in path
                check_schema(doc, p["schema"], f"{path} param {p['name']}")
            body = op["requestBody"]["content"]["application/json"]
            check_schema(doc, body["schema"], f"{path} body")
            assert op["responses"]
            for code, resp in op["responses"].items():
                assert code == "default" or re.fullmatch(r"[1-5]\d\d", code), code
                resp = resolve(doc, resp)
                assert resp["description"], code
                for media, content in (resp.get("content") or {}).items():
                    assert media == "application/json"
                    check_schema(doc, content["schema"], f"{path} {code}")
            for req in op.get("security", []):
                assert set(req) <= set(doc["components"]["securitySchemes"])
    assert len(op_ids) == len(set(op_ids))
    for k, v in doc["components"]["schemas"].items():
        check_schema(doc, v, k)


@pytest.mark.parametrize("name", APIS)
def test_examples_match_their_schemas_and_error_shapes(name):
    doc = spec(name)
    (path, item), = doc["paths"].items()
    op = item["post"]
    body = op["requestBody"]["content"]["application/json"]
    assert {"single", "batch"} <= set(body["examples"])
    assert body["examples"]["single"]["value"]["domains"] and len(body["examples"]["single"]["value"]["domains"]) == 1
    for ex in body["examples"].values():
        conforms(doc, ex["value"], body["schema"])
    fields = json.loads((ROOT / name / ".actor" / "dataset_schema.json").read_text())["fields"]["properties"]
    for code, resp in op["responses"].items():
        content = resp["content"]["application/json"]
        assert content.get("examples"), code
        for ex in content["examples"].values():
            conforms(doc, ex["value"], content["schema"], code)
            if code == "201":
                assert all(set(row) == set(fields) for row in ex["value"]), "example rows carry every dataset field"
            else:
                err = ex["value"]["error"]
                assert err["message"] and ({"code", "details"} <= set(err) or "type" in err), code
    assert {"400", "403", "408", "413", "429", "502", "504"} <= set(op["responses"])


def load_relay():
    sys.path.insert(0, str(ROOT / "shared"))
    try:
        spec_ = importlib.util.spec_from_file_location("rapidapi_relay_routes", ROOT / "shared" / "rapidapi_relay.py")
        m = importlib.util.module_from_spec(spec_)
        spec_.loader.exec_module(m)
        return m
    finally:
        sys.path.remove(str(ROOT / "shared"))


def test_every_route_in_code_is_in_the_spec():
    """Routes in code: the relay's tools, the live script's run-sync URL and the mapping notes' target URLs."""
    relay = load_relay()
    script = (ROOT / "rapidapi-proxy" / "scripts" / "live_run_sync_test.py").read_text()
    assert "/v2/actors/{USERNAME}~{name}/run-sync-get-dataset-items?timeout={TIMEOUT_SECS}" in script
    user = re.search(r"USERNAME = '([^']+)'", script).group(1)
    assert set(APIS) <= set(relay.TOOLS)
    for name in APIS:
        doc = spec(name)
        want = f"/v2/actors/{user}~{name}/run-sync-get-dataset-items"
        assert list(doc["paths"]) == [want] and list(doc["paths"][want]) == ["post"]
        timeout, = [p for p in doc["paths"][want]["post"]["parameters"] if p["name"] == "timeout"]
        assert timeout["in"] == "query" and timeout["schema"]["enum"] == [180]
        note = (ROOT / "rapidapi-proxy" / "mapping" / f"{name}.md").read_text()
        url = re.search(r"`https://api\.apify\.com(/v2/actors/[^`?]+)\?timeout=180`", note).group(1)
        assert url == want
        assert f"../{name}/openapi.json" in note
    relay_codes = set(re.findall(r"error\(\d+, '(\w+)'", (ROOT / "shared" / "rapidapi_relay.py").read_text()))
    relay_codes.add(relay.breaker.CODE)
    for name in APIS:
        doc = spec(name)
        listed = doc["components"]["schemas"]["Error"]["properties"]["error"]["properties"]["code"]["description"]
        for code in relay_codes:
            assert code in listed, (name, code)
        for code in relay_codes - {"not_found"}:  # not_found = unknown tool, not a route of this API
            assert f'"code": "{code}"' in json.dumps(doc), (name, code)


def test_input_fields_match_the_actor_input_schema():
    for name in APIS:
        (path, item), = spec(name)["paths"].items()
        body = item["post"]["requestBody"]["content"]["application/json"]["schema"]
        sch = json.loads((ROOT / name / ".actor" / "input_schema.json").read_text())
        assert set(body["properties"]) == set(sch["properties"])


# Customer-facing specs (NOTE-rapidapi-openapi-public-docs-2026-12-16): the listing's own host, the Hub snippet path
# (= the upstream path, Gavriel's NOTE of 16 Dec ~10:12 IST) with timeout=180, no backend word outside that path.
def load_public_tool():
    spec_ = importlib.util.spec_from_file_location("rapidapi_public_openapi", ROOT / "tools" / "rapidapi_public_openapi.py")
    m = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(m)
    return m


def public(name):
    return json.loads((ROOT / name / "openapi.public.json").read_text())


def test_public_specs_are_up_to_date():
    tool = load_public_tool()
    assert set(tool.LISTINGS) == set(PUBLIC_APIS)
    for name in PUBLIC_APIS:
        assert (ROOT / name / "openapi.public.json").read_text() == tool.render(name), f"rerun the tool for {name}"


@pytest.mark.parametrize("name", PUBLIC_APIS)
def test_public_spec_names_only_the_rapidapi_host_and_no_backend(name):
    tool = load_public_tool()
    doc = public(name)
    meta = tool.LISTINGS[name]
    assert doc["servers"] == [{"url": f"https://{meta['host']}"}] and meta["host"].endswith(".p.rapidapi.com")
    path, = spec(name)["paths"]
    assert path == f"/v2/actors/looped_kite~{name}/run-sync-get-dataset-items"
    assert list(doc["paths"]) == [path] and list(doc["paths"][path]) == ["post"]
    timeout, = doc["paths"][path]["post"]["parameters"]
    assert timeout["name"] == "timeout" and timeout["in"] == "query" and timeout["required"] is True
    assert timeout["schema"]["enum"] == [180]
    text = json.dumps(doc).replace(path, "<path>")
    for word in ["apify", "looped_kite", "RAPIDAPI_SECRET", "run-sync", "INVALID_INPUTS", "free plan", "Basic", "relay",
                 "Proxy-Secret"]:
        assert word.lower() not in text.lower(), word
    assert not re.search(r"\bactors?\b", text, re.I), "actor"
    names = {s["name"] for s in doc["components"]["securitySchemes"].values()}
    assert names == {"X-RapidAPI-Key", "X-RapidAPI-Host"}


@pytest.mark.parametrize("name", PUBLIC_APIS)
def test_public_spec_is_valid_and_examples_match(name):
    doc = public(name)
    assert re.fullmatch(r"3\.0\.\d+", doc["openapi"])
    op = doc["paths"][next(iter(doc["paths"]))]["post"]
    body = op["requestBody"]["content"]["application/json"]
    check_schema(doc, body["schema"], "body")
    for ex in body["examples"].values():
        conforms(doc, ex["value"], body["schema"])
    up = spec(name)["paths"]
    up_body = next(iter(up.values()))["post"]["requestBody"]["content"]["application/json"]["schema"]
    assert set(body["schema"]["properties"]) == set(up_body["properties"])
    assert {"201", "400", "401", "403", "408", "429", "504"} == set(op["responses"])
    for code, resp in op["responses"].items():
        content = resp["content"]["application/json"]
        check_schema(doc, content["schema"], code)
        for ex in content["examples"].values():
            conforms(doc, ex["value"], content["schema"], code)
    for k, v in doc["components"]["schemas"].items():
        check_schema(doc, v, k)


# CR-rapidapi-public-openapi-cleanup-and-latency-qa-2026-12-22: no backend host, no old example keyword, caps from code.
def load_caps():
    spec_ = importlib.util.spec_from_file_location("rapidapi_caps_public", ROOT / "shared" / "rapidapi_caps.py")
    m = importlib.util.module_from_spec(spec_)
    spec_.loader.exec_module(m)
    return m


@pytest.mark.parametrize("name", PUBLIC_APIS)
def test_public_spec_has_no_backend_host_or_old_example(name):
    text = (ROOT / name / "openapi.public.json").read_text()
    for word in ["api.apify.com", "getrentguitar", "rentguitar"]:
        assert word not in text.lower(), (name, word)
    path, = public(name)["paths"]
    # The one place the backend name stays: the Hub snippet path customers are shown (Gavriel's NOTE of 16 Dec ~10:12 IST).
    assert "looped_kite" not in text.replace(path, "") and "/v2/actors/" not in text.replace(path, "")


def test_public_spec_caps_match_the_code():
    caps = load_caps()
    dns = public("rapidapi-bulk-dns-email-auth-checker")
    body = next(iter(dns["paths"].values()))["post"]["requestBody"]["content"]["application/json"]["schema"]
    assert body["properties"]["maxDomains"]["maximum"] == caps.DNS_MAX_DOMAINS == 100
    assert not re.search(r"(?<![\d.])200 (unique )?domains", json.dumps(dns))
    avail = public("rapidapi-bulk-domain-availability-checker")
    body = next(iter(avail["paths"].values()))["post"]["requestBody"]["content"]["application/json"]["schema"]
    assert body["properties"]["maxDomains"]["maximum"] == caps.AVAILABILITY_MAX_NAMES
    sm = public("rapidapi-sitemap-url-extractor")
    body = next(iter(sm["paths"].values()))["post"]["requestBody"]["content"]["application/json"]["schema"]
    assert body["properties"]["maxUrlsPerSite"]["maximum"] == caps.SITEMAP_MAX_URLS
    assert body["properties"]["startUrls"]["maxItems"] == caps.SITEMAP_MAX_START_URLS
    assert body["properties"]["maxSitemaps"]["maximum"] == caps.SITEMAP_MAX_SITEMAPS
    assert f"at most {caps.SITEMAP_MAX_URLS_CHECKED} when" in body["properties"]["maxUrlsPerSite"]["description"]
