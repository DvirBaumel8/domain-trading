"""AI Visibility Check site: static pages, free check end to end (fake AI), test-mode paid order, signed Polar webhooks, abuse."""
import json, os, time, uuid
import pytest
import qa
from conftest import fake_calls, fake_count, set_fake_mode

BODY = {"business": "Bright Smile Dental", "city": "Raleigh, NC", "niche": "dentist", "email": "", "consent": True}


def A(path):
    return qa.url("avc") + path


def _poll(job, secs=60):
    end = time.time() + secs
    while time.time() < end:
        r = qa.call("GET", A("/api/check/" + job))
        j = r.json()
        if j.get("status") not in ("running", "queued"):
            return j
        time.sleep(0.5)
    raise AssertionError("free check did not finish in %ss" % secs)


def _free_check(body=None):
    r = qa.call("POST", A("/api/check"), json_body=body or BODY)
    if r.status == 503 and r.json().get("reason") in ("daily_cap_reached", "cap_reached"):
        pytest.skip("AVC's own daily free-check cap reached in this sandbox day (product behaviour, not configurable by env): " + r.text[:60])
    assert r.status == 200, r.text
    return r.json()


def test_avc_01_health():
    r = qa.call("GET", A("/health"))
    assert r.status == 200 and r.json() == {"ok": True}         # public: liveness only
    r = qa.call("GET", A("/health/full"))                        # operator view: loopback peer, no proxy header
    j = r.json()
    assert r.status == 200 and j.get("ok") is True
    assert j.get("allow_paid") is False, "AIVIS_ALLOW_PAID must be off in the sandbox"


@pytest.mark.parametrize("path", ["/", "/faq.html", "/terms.html", "/privacy.html", "/refunds.html", "/more.html", "/sample-report.html",
                                  "/robots.txt", "/sitemap.xml", "/llms.txt", "/assets/style.css", "/assets/app.js", "/favicon.ico"])
def test_avc_02_static_pages(path):
    r = qa.call("GET", A(path))
    assert r.status == 200 and len(r.body) > 20, path


def test_avc_03_unknown_and_traversal_404():
    for p in ("/nope", "/assets/nope.js", "/assets/../server.py", "/..%2f..%2fserver.py", "/r/" + "A" * 43, "/status/" + "B" * 43, "/free/FREE-00000000"):
        r = qa.call("GET", A(p))
        assert r.status in (404, 400), (p, r.status)
        assert b"import " not in r.body[:200], p


def test_avc_03b_unknown_job_id_says_unknown():
    r = qa.call("GET", A("/api/check/" + str(uuid.uuid4())))
    assert r.status == 200 and r.json()["status"] == "unknown"


def test_avc_04_free_check_end_to_end():
    n0 = fake_count()
    j = _free_check()
    assert j["status"] == "queued" and j["id"]
    done = _poll(j["id"])
    assert done["status"] in ("done", "partial"), done
    assert done.get("answers", 0) >= 1
    if done.get("report"):
        assert qa.call("GET", A(done["report"])).status == 200
    vendors = {c["vendor"] for c in fake_calls(n0)}
    assert vendors & {"gemini", "openai"}, "free check never reached the fake AI: %s" % vendors


def test_avc_05_free_check_bad_input():
    for bad in ({}, {"business": "", "city": "Raleigh, NC", "niche": "dentist"}, {"business": "x" * 400, "city": "Raleigh, NC", "niche": "dentist"},
                {"business": "A Biz", "city": "Raleigh, NC", "niche": "not-a-niche"}, {"business": "A Biz", "city": "nowhere", "niche": "dentist"},
                {"business": "A Biz", "city": "Raleigh, NC", "niche": "dentist", "email": "not-an-email"}):
        r = qa.call("POST", A("/api/check"), json_body=bad)
        assert r.status == 400 and "error" in r.json(), (bad, r.status, r.text[:100])
    r = qa.call("POST", A("/api/check"), body=b"{not json", headers={"Content-Type": "application/json"})
    assert r.status in (400, 413), r.status


def test_avc_06_free_check_vendor_failures_degrade_cleanly():
    for mode in ("error500", "ratelimit"):      # modes that are never billed: AVC's own daily USD slice allows only ~4 billed checks a day
        set_fake_mode(mode)
        j = _free_check({**BODY, "business": "Mode Test Dental " + mode})
        done = _poll(j["id"])
        assert done["status"] in ("failed", "partial", "unavailable", "done"), (mode, done)
        assert "Traceback" not in json.dumps(done)
    set_fake_mode("ok")


def test_avc_07_test_mode_paid_order_to_report():
    n0 = fake_count()
    r = qa.call("POST", A("/api/test/order"), json_body={}, headers={"Authorization": "Bearer " + qa.read_env("avc")["AVC_TEST_TOKEN"]}, timeout=150)
    assert r.status == 200, r.text
    j = r.json()
    assert j["status"] == "ready" and j["delivery_status"] in ("outbox", "sent"), j
    assert j["engine_calls"] == 0 and j["spent_usd"] == 0
    rep = qa.call("GET", j["report_url"].replace("http://127.0.0.1:8902", A("")))
    assert rep.status == 200 and b"<html" in rep.body.lower()
    pdf = qa.call("GET", j["report_url"].replace("http://127.0.0.1:8902", A("")) + ".pdf")
    assert pdf.status == 200 and pdf.body[:4] == b"%PDF"
    assert not [c for c in fake_calls(n0) if c["vendor"] in ("openai", "gemini", "anthropic", "perplexity")], "test-mode order called a (fake) AI vendor"


def test_avc_08_test_endpoint_needs_token():
    assert qa.call("POST", A("/api/test/order"), json_body={}).status == 404
    assert qa.call("POST", A("/api/test/order"), json_body={}, headers={"Authorization": "Bearer wrong-token-wrong-token-wrong"}).status == 404


def _paid_event(oid, product="5a9d5f7a-72a6-4ea4-8ae7-e9d4ac498fde", pid=None):
    return json.dumps({"type": "order.paid", "data": {"id": pid or "pol_qa_" + uuid.uuid4().hex[:10], "product_id": product, "billing_reason": "purchase",
                       "net_amount": 14900, "metadata": {"order_id": oid}, "customer": {"email": "buyer@example.com"}}}).encode()


def test_avc_09_signed_webhook_real_order_never_spends():
    """A validly signed order.paid for a NON-test order is accepted, but with AIVIS_ALLOW_PAID off no paid AI is called."""
    r = qa.call("POST", A("/api/intake"), json_body={"business": "Bright Smile Dental", "city": "Raleigh, NC", "niche": "dentist",
                                                      "email": "buyer@example.com", "consent": True})
    assert r.status == 200, r.text
    oid = r.json()["order_id"]
    n0 = fake_count()
    body = _paid_event(oid)
    h = qa.polar_headers(body)
    w = qa.call("POST", A("/api/polar/webhook"), body=body, headers=h)
    assert w.status == 200, w.text
    again = qa.call("POST", A("/api/polar/webhook"), body=body, headers=h)       # replay of the same webhook id
    assert again.status == 200 and again.json().get("status") == "duplicate"
    time.sleep(4)
    assert not [c for c in fake_calls(n0) if c["vendor"] in ("openai", "gemini", "anthropic", "perplexity")], "paid AI was called without AIVIS_ALLOW_PAID"


def test_avc_10_bad_signature_rejected():
    body = _paid_event("ORD-000000-aaaaaa")
    h = qa.polar_headers(body)
    h["webhook-signature"] = "v1,AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
    assert qa.call("POST", A("/api/polar/webhook"), body=body, headers=h).status == 401
    assert qa.call("POST", A("/api/polar/webhook"), body=body, headers={"Content-Type": "application/json"}).status == 401
    wrong = qa.polar_headers(body, secret="whsec_" + "QUJD" * 8)
    assert qa.call("POST", A("/api/polar/webhook"), body=body, headers=wrong).status == 401
    old = qa.polar_headers(body, ts=time.time() - 3600)
    assert qa.call("POST", A("/api/polar/webhook"), body=body, headers=old).status == 401


def test_avc_11_oversized_bodies():
    big = b"{" + b'"x":"' + b"a" * (3 * 1024 * 1024) + b'"}'
    for path in ("/api/polar/webhook", "/api/check", "/api/intake"):
        try:
            r = qa.call("POST", A(path), body=big, headers={"Content-Type": "application/json"})
            assert r.status in (400, 401, 413), (path, r.status)
        except (ConnectionError, OSError):
            pass                       # connection closed on an oversized body is acceptable
    assert qa.call("GET", A("/health")).status == 200


def test_avc_12_unknown_tokens_and_methods():
    for p in ("/r/" + "x" * 43, "/r/" + "x" * 43 + ".pdf", "/status/" + "y" * 43):
        assert qa.call("GET", A(p)).status == 404, p
    assert qa.call("POST", A("/nope"), json_body={}).status == 404
    assert qa.call("POST", A("/api/stats"), json_body={}).status in (404, 405)
    assert qa.call("GET", A("/api/stats")).status in (401, 403, 404)
    assert qa.call("GET", A("/api/reservations")).status in (401, 403, 404)


def test_avc_13_no_paid_engine_traffic_from_avc():
    """The AVC process itself never called a paid-only engine host (anthropic / perplexity) during the run: those are used by paid orders only."""
    from conftest import net_lines
    hits = [l for l in net_lines() if l.get("service") == "avc" and l["host"] in ("api.anthropic.com", "api.perplexity.ai") and l["action"] == "redirected"]
    assert not hits, "%d paid-engine calls from the AVC service" % len(hits)


def test_avc_14_unsupported_method_error_is_json():
    """QA 2026-12-13: TRACE gets Python's HTML error page, not the product's JSON error shape."""
    r = qa.call("TRACE", A("/"))
    assert r.text.lstrip().startswith("{"), r.text[:60]


def test_avc_20_probe_webhook_auth_and_dotfiles():
    # QA 2026-12-20 probes kept as guards (no /api/check calls: they count against the per-address limiter).
    hdr = {"Content-Type": "application/json", "webhook-id": "msg_1", "webhook-timestamp": "1000", "webhook-signature": "v1,AAAA"}
    assert qa.call("POST", A("/api/polar/webhook"), body=b'{"type":"order.paid"}', headers=hdr).status == 401
    assert qa.call("POST", A("/api/polar/webhook"), body=b'{"type":"order.paid"}', headers={"Content-Type": "application/json"}).status == 401
    for p in ("/.env", "/server.py", "/data/"):
        assert qa.call("GET", A(p)).status == 404, p


def test_avc_21_error_shape_matches_company_convention():
    """QA 2026-12-27 (low): CLAUDE.md says errors are {"error":{code,message,details}}; the domain API and both GHL apps do so, AVC returns {"error": "<string>"}."""
    r = qa.call("GET", A("/nope-qa-probe"))
    assert r.status == 404 and isinstance(r.json()["error"], dict) and "code" in r.json()["error"], r.text[:80]
