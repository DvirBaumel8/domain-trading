"""Scenario plumbing: results.json writer, net.log assertion after every scenario, fake-mode helper, shared fixtures."""
import json, os, sys, time
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import qa  # noqa: E402

RESULTS = {}
HOSTS = None


def _allowed_hosts():
    exact, suffix = set(), []
    for line in open(os.path.join(qa.QA, "netguard", "hosts.txt")):
        line = line.split("#")[0].strip().lower()
        if line:
            (suffix.append(line[1:]) if line.startswith("*.") else exact.add(line))
    return exact, suffix


def net_lines(offset=0):
    p = os.path.join(qa.state_dir(), "net.log")
    try:
        with open(p) as f:
            lines = f.read().splitlines()
    except OSError:
        return []
    out = []
    for l in lines[offset:]:
        try:
            out.append(json.loads(l))
        except ValueError:
            out.append({"action": "unparseable", "host": l[:80]})
    return out


def net_count():
    p = os.path.join(qa.state_dir(), "net.log")
    try:
        return len(open(p).read().splitlines())
    except OSError:
        return 0


def fake_calls(since=0):
    p = os.path.join(qa.state_dir(), "fake-calls.jsonl")
    try:
        rows = [json.loads(l) for l in open(p).read().splitlines() if l.strip()]
    except OSError:
        rows = []
    return rows[since:]


def fake_count():
    return len(fake_calls())


def set_fake_mode(default="ok", hosts=None):
    json.dump({"default": default, "hosts": hosts or {}}, open(os.path.join(qa.state_dir(), "fake-mode.json"), "w"))


@pytest.fixture(autouse=True)
def _net_clean(request):
    """After EVERY scenario: net.log has no refused attempt and no host outside the redirect list; fake mode is back to ok."""
    global HOSTS
    HOSTS = HOSTS or _allowed_hosts()
    start = net_count()
    set_fake_mode("ok")
    yield
    set_fake_mode("ok")
    if request.node.get_closest_marker("netguard_probe"):
        return
    bad = []
    exact, suffix = HOSTS
    for r in net_lines(start):
        h = str(r.get("host", "")).lower()
        if r.get("action") == "refused":
            bad.append(f"refused {h}")
        elif h and not (h in exact or any(h.endswith(s) for s in suffix)):
            bad.append(f"unlisted host {h} ({r.get('action')})")
    assert not bad, "net.log violation: " + "; ".join(sorted(set(bad))[:8])


@pytest.fixture(scope="session")
def svc():
    return qa.services()["urls"]


@pytest.fixture(scope="session")
def shots():
    d = os.path.join(qa.state_dir(), "shots")
    os.makedirs(d, exist_ok=True)
    return d


def pytest_configure(config):
    config.addinivalue_line("markers", "netguard_probe: scenario that deliberately triggers a refusal in a separate state dir")
    config.addinivalue_line("markers", "slow: long scenario")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    out = yield
    rep = out.get_result()
    rid = item.name
    r = RESULTS.setdefault(rid, {"id": rid, "file": os.path.basename(str(item.fspath)), "status": "pass", "duration": 0.0, "notes": ""})
    r["duration"] = round(r["duration"] + rep.duration, 3)
    if rep.failed:
        r["status"] = "fail"
        msg = rep.longreprtext.strip().splitlines()
        r["notes"] = (r["notes"] + " | " if r["notes"] else "") + " ".join(l.strip() for l in msg[-3:])[:400]
    elif rep.skipped and r["status"] == "pass":
        r["status"] = "skip"
        r["notes"] = str(rep.longrepr[-1])[:200] if isinstance(rep.longrepr, tuple) else ""
    for k, v in item.user_properties:
        if k == "note":
            r["notes"] = (r["notes"] + " " if r["notes"] else "") + str(v)


def pytest_sessionfinish(session, exitstatus):
    path = os.path.join(qa.state_dir(), "results.json")
    rows = sorted(RESULTS.values(), key=lambda r: r["id"])
    calls = fake_calls()
    cost = round(sum(c.get("est_cost_usd", 0) for c in calls), 6)
    json.dump({"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "results": rows,
               "summary": {"total": len(rows), "pass": sum(r["status"] == "pass" for r in rows), "fail": sum(r["status"] == "fail" for r in rows),
                           "skip": sum(r["status"] == "skip" for r in rows), "fake_calls": len(calls), "would_have_cost_usd": cost}}, open(path, "w"), indent=1)
