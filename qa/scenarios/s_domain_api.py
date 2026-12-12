"""Domain API (Node/Fastify): health, auth, read routes, error shape, no write routes. Runs with no registrar keys."""
import qa


def _get(path, token="qa-fake-domain-token-0123456789abcdef", **kw):
    h = {"Authorization": "Bearer " + token} if token else {}
    return qa.call("GET", qa.url("domain-api") + path, headers=h, **kw)


def test_dom_01_ping_public():
    r = _get("/health/ping", token=None)
    assert r.status == 200 and r.json()["status"] == "ok"


def test_dom_02_no_token_401():
    r = _get("/health", token=None)
    assert r.status == 401 and r.json()["error"]["code"] == "UNAUTHORIZED"


def test_dom_03_wrong_token_401():
    assert _get("/portfolio", token="not-a-real-token").status == 401


def test_dom_04_health_with_token_and_no_keys():
    r = _get("/health")
    assert r.status == 200
    j = r.json()
    assert j["status"] == "ok" and not any(j["keys_set"].values()), "QA sandbox must run with no registrar keys"


def test_dom_05_read_routes():
    for path, key in (("/portfolio", "domains"), ("/ledger", "entries"), ("/report", "spent_cents")):
        r = _get(path)
        assert r.status == 200 and key in r.json(), path


def test_dom_06_portfolio_one_domain_and_unknown():
    first = _get("/portfolio").json()["domains"][0]["domain"]
    assert _get("/portfolio/" + first).status == 200
    r = _get("/portfolio/not-owned-qa.com")
    assert r.status == 404 and "code" in r.json()["error"]


def test_dom_07_check_uses_fake_rdap():
    r = _get("/check?domain=example.com")
    assert r.status == 200
    j = r.json()
    assert j["domain"] == "example.com" and j["rdap"] == "registered"
    r = _get("/check?domain=avail-qa-name.com")
    assert r.status == 200 and r.json()["rdap"] != "registered"


def test_dom_08_keyless_sources_say_so():
    for path in ("/listings", "/sales", "/trademarks/12345678"):
        r = _get(path)
        assert r.status == 503 and r.json()["error"]["code"] == "SOURCE_KEY_MISSING", path
    assert _get("/registrar-status").status == 200


def test_dom_09_validation_errors_have_the_error_shape():
    for path in ("/budget?domain=example.com", "/auctions", "/check"):
        r = _get(path)
        assert r.status == 400, path
        e = r.json()["error"]
        assert set(e) >= {"code", "message", "details"}


def test_dom_10_no_write_routes():
    for m in ("POST", "PUT", "DELETE", "PATCH"):
        r = qa.call(m, qa.url("domain-api") + "/portfolio", headers={"Authorization": "Bearer qa-fake-domain-token-0123456789abcdef"}, body=b"{}")
        assert r.status in (404, 405), m
    assert _get("/nope").status == 404


def test_dom_11_rate_limit_after_failures():
    # 20 failed auths from one address in 10 minutes then 429 (the limiter is per process; this is the last auth scenario)
    codes = [_get("/portfolio", token="bad-%d" % i).status for i in range(25)]
    assert 429 in codes, "failed-auth limiter never kicked in: %s" % sorted(set(codes))
    # the good token still works (limiter is per failing address; 127.0.0.1 is blocked for failures only after the window)
