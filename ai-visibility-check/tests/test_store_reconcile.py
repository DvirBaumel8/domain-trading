"""scripts/store_reconcile.py: every Polar order of the last 30 days is in purchases/, events/ or orders/. A fake Polar list, no network."""
import datetime
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import store_reconcile as rc  # noqa: E402
import store_sqlite  # noqa: E402

NOW = datetime.datetime(2026, 12, 20, 12, 0, tzinfo=datetime.timezone.utc)


def polar(ref, days_ago=1, status="paid"):
    return {"id": ref, "created_at": (NOW - datetime.timedelta(days=days_ago)).isoformat(), "status": status}


@pytest.fixture
def st(tmp_path):
    s = store_sqlite.SqliteStore(str(tmp_path / "avc.sqlite"))
    s.put("purchases/pol_a.json", {"ref": "pol_a", "done": True})
    s.put("purchases/pol_held.json", {"ref": "pol_held", "status": "held", "done": True})
    s.put("events/evt1.json", {"status": "done", "data": {"id": "pol_ev"}})
    s.put("events/evt2.json", {"status": "done"})
    s.put("orders/ORD-1.json", {"order_id": "ORD-1", "paid_ref": "pol_ord", "paid": True})
    yield s
    store_sqlite.close_all()


def test_every_order_accounted_for(st):
    res = rc.reconcile(st, [polar("pol_a"), polar("pol_held")], NOW)
    assert res == {"checked": 2, "ok": 2, "missing": [], "partial": []}


def test_missing_and_partial_are_reported(st):
    res = rc.reconcile(st, [polar("pol_a"), polar("pol_gone"), polar("pol_ev"), polar("pol_ord")], NOW)
    assert res["missing"] == ["pol_gone"]
    assert res["partial"] == [("pol_ev", "events"), ("pol_ord", "orders")]
    text = "\n".join(rc.lines(res))
    assert "MISSING pol_gone" in text and "PARTIAL pol_ev" in text and "1 missing, 2 partial" in text


def test_old_and_unpaid_orders_are_not_checked(st):
    res = rc.reconcile(st, [polar("pol_old", days_ago=31), polar("pol_pending", status="pending"), polar("pol_in", days_ago=29)], NOW)
    assert res["checked"] == 1 and res["missing"] == ["pol_in"]


def write(tmp_path, data):
    p = tmp_path / "polar.json"
    p.write_text(json.dumps(data))
    return str(p)


def test_cli_exit_codes_and_one_alert(st, tmp_path, capsys):
    sent = []
    ok = write(tmp_path, {"items": [polar("pol_a")]})
    assert rc.main(["--db", st.path, "--polar-file", ok, "--alert"], sent.append, NOW) == 0 and sent == []
    bad = write(tmp_path, [polar("pol_a"), polar("pol_gone"), polar("pol_gone2")])
    assert rc.main(["--db", st.path, "--polar-file", bad, "--alert"], sent.append, NOW) == 1
    assert len(sent) == 1 and "pol_gone" in sent[0] and "pol_gone2" in sent[0] and "@" not in sent[0]
    assert "RESULT: 2 missing" in capsys.readouterr().out
    assert rc.main(["--db", st.path, "--polar-file", bad], sent.append, NOW) == 1 and len(sent) == 1      # no --alert, no alert


def test_needs_exactly_one_source(st):
    with pytest.raises(SystemExit):
        rc.main(["--db", st.path], lambda t: None, NOW)


def test_live_list_pages_until_the_window_ends(monkeypatch):
    pages = {1: {"items": [polar("p1"), polar("p2", 10)], "pagination": {"max_page": 3}},
             2: {"items": [polar("p3", 20), polar("p4", 40)], "pagination": {"max_page": 3}},
             3: {"items": [polar("never")], "pagination": {"max_page": 3}}}
    seen = []

    def call(req, timeout=30):
        n = int(req.full_url.split("page=")[1].split("&")[0])
        seen.append((n, req.get_method(), req.full_url.startswith("https://api.polar.sh/v1/orders/")))
        return 200, json.dumps(pages[n]).encode()
    out = rc.fetch_live("tok", 30, NOW, call)
    assert [o["id"] for o in out] == ["p1", "p2", "p3", "p4"]
    assert seen == [(1, "GET", True), (2, "GET", True)]
