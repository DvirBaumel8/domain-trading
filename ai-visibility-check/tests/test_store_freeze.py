"""AVC_FREEZE=1 (the storage cutover window): intake and webhooks answer 503 + Retry-After, pages stay up, the maintenance loop does
nothing. Default off. Also the maintenance backup step."""
import http.client
import json
import os
import sys
from unittest import mock

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import server_base  # noqa: E402
import server  # noqa: E402
import delivery  # noqa: E402
import store_sqlite  # noqa: E402

FROZEN = ("/api/polar/webhook", "/api/intake", "/api/intake-accuracy", "/api/test/order")


@pytest.fixture
def port(monkeypatch, tmp_path):
    monkeypatch.setattr(server, "LOCAL_ORDERS", str(tmp_path / "orders"))
    for k in ("AVC_FREEZE", "ORDERS_REPO", "ORDERS_GITHUB_TOKEN", "AVC_STORE"):
        monkeypatch.delenv(k, raising=False)
    httpd, p, th = server_base.start_server()
    yield p
    server_base.stop_server(httpd, th)


def call(port, method, path, body=b"{}"):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request(method, path, body=body if method == "POST" else None, headers={"Content-Length": str(len(body))} if method == "POST" else {})
    r = c.getresponse()
    return r.status, r.read(), dict(r.getheaders())


@pytest.mark.parametrize("path", FROZEN)
def test_frozen_routes_answer_503_with_retry_after(port, monkeypatch, path):
    monkeypatch.setenv("AVC_FREEZE", "1")
    st, body, h = call(port, "POST", path)
    assert st == 503 and h["Retry-After"] == "60" and "Cache-Control" in h
    assert "error" in json.loads(body)


def test_default_is_off_and_the_same_routes_answer_as_before(port, monkeypatch):
    assert call(port, "POST", "/api/polar/webhook")[0] == 401          # no signature
    assert call(port, "POST", "/api/intake")[0] == 400                 # empty form
    for v in ("0", "true", "yes", ""):
        monkeypatch.setenv("AVC_FREEZE", v)
        assert call(port, "POST", "/api/polar/webhook")[0] == 401


def test_pages_and_tokens_stay_readable_while_frozen(port, monkeypatch):
    monkeypatch.setenv("AVC_FREEZE", "1")
    assert call(port, "GET", "/")[0] == 200
    assert call(port, "GET", "/health")[0] == 200
    assert call(port, "GET", "/r/" + "x" * 43)[0] in (404, 429)         # a token route answers, it is not frozen
    assert call(port, "POST", "/api/polar/webhook")[0] == 503
    monkeypatch.delenv("AVC_FREEZE")
    assert call(port, "POST", "/api/polar/webhook")[0] == 401           # the replay after the window reaches the handler


def test_maintenance_does_nothing_while_frozen(monkeypatch):
    with mock.patch.object(delivery, "resume_orders") as resume, mock.patch.object(server, "retry_events") as retry:
        monkeypatch.setenv("AVC_FREEZE", "1")
        server.maintenance_tick()
        assert resume.call_count == 0 and retry.call_count == 0
        monkeypatch.delenv("AVC_FREEZE")
        server.maintenance_tick()
        assert resume.call_count == 1 and retry.call_count == 1


def test_backup_step_runs_once_per_slot_on_sqlite_only(monkeypatch, tmp_path):
    monkeypatch.setenv("AVC_STORE", "sqlite")
    monkeypatch.setenv("AVC_DB_PATH", str(tmp_path / "data" / "avc.sqlite"))
    monkeypatch.delenv("AVC_BACKUP_KEY", raising=False)
    sent = []
    monkeypatch.setattr(server, "alert", sent.append)
    s = server.Store()
    s.put("orders/o.json", {"order_id": "o"})
    try:
        server.backup_step(s)
        marker = store_sqlite.last_backup_at(s.path)
        assert marker and sent == []
        files = sorted(os.listdir(store_sqlite.backup_dir(s.path)))
        assert any(f.endswith(".sqlite.gz") for f in files)
        server.backup_step(s)                                           # not due again until the next slot
        assert store_sqlite.last_backup_at(s.path) == marker
        monkeypatch.setenv("AVC_FREEZE", "1")
        monkeypatch.setattr(store_sqlite, "backup_due", lambda *a: True)
        server.backup_step(s)
        assert store_sqlite.last_backup_at(s.path) == marker             # frozen: no backup
    finally:
        store_sqlite.close_all()
    monkeypatch.delenv("AVC_FREEZE")
    monkeypatch.delenv("AVC_STORE")
    monkeypatch.setattr(server, "LOCAL_ORDERS", str(tmp_path / "plain"))
    server.backup_step(server.Store())                                   # the local store: nothing happens, nothing raises
