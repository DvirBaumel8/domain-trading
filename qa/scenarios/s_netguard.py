"""The sandbox safety net itself: a vendor URL lands on the fake server, a real URL is refused. These scenarios use a throw-away
QA_STATE so their deliberate refusal does not appear in the main net.log."""
import json, os, subprocess, sys, tempfile
import pytest
import qa

PY = os.path.join(qa.QA, ".venv", "bin", "python")


def _run(code, env_extra=None):
    d = tempfile.mkdtemp(prefix="qa-ng-", dir=os.path.join(qa.state_dir(), "tmp"))
    env = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "QA_STATE": d, "QA_FAKE_PORT": "8900", "QA_FAKE_HOST": "127.0.0.1",
           "QA_SERVICE": "ng-probe", "PYTHONPATH": os.path.join(qa.QA, "netguard"), **(env_extra or {})}
    p = subprocess.run([PY, "-c", code], env=env, capture_output=True, text=True, timeout=60)
    log = [json.loads(l) for l in open(os.path.join(d, "net.log")).read().splitlines()] if os.path.exists(os.path.join(d, "net.log")) else []
    return p, log


@pytest.mark.netguard_probe
def test_ng_01_vendor_url_lands_on_fake_urllib():
    code = ("import urllib.request,json\n"
            "r=urllib.request.Request('https://api.openai.com/v1/responses',data=json.dumps({'model':'m','input':'best dentist in Raleigh'}).encode(),"
            "headers={'Authorization':'Bearer qa-fake','Content-Type':'application/json'})\n"
            "print(urllib.request.urlopen(r,timeout=10).read().decode()[:80])")
    n0 = len(qa_calls())
    p, log = _run(code)
    assert p.returncode == 0, p.stderr[-500:]
    assert '"output"' in p.stdout or "resp_qa" in p.stdout
    assert any(l["host"] == "api.openai.com" and l["action"] == "redirected" for l in log)
    assert len(qa_calls()) == n0 + 1


def qa_calls():
    p = os.path.join(qa.state_dir(), "fake-calls.jsonl")
    return open(p).read().splitlines() if os.path.exists(p) else []


@pytest.mark.netguard_probe
def test_ng_02_real_url_refused():
    code = "import urllib.request\nurllib.request.urlopen('https://example.com/',timeout=5)"
    p, log = _run(code)
    assert p.returncode != 0 and "QA netguard refused" in p.stderr
    assert any(l["host"] == "example.com" and l["action"] == "refused" for l in log)


@pytest.mark.netguard_probe
def test_ng_03_raw_ip_and_socket_refused():
    code = "import socket\ns=socket.create_connection(('93.184.216.34',80),timeout=3)"
    p, log = _run(code)
    assert p.returncode != 0 and "QA netguard refused" in p.stderr
    assert any(l["action"] == "refused" for l in log)


@pytest.mark.netguard_probe
def test_ng_04_httpx_sync_and_async_redirected_and_refused():
    code = ("import httpx, asyncio\n"
            "r=httpx.get('https://dns.google/resolve?name=example.com&type=NS',timeout=10); print(r.status_code, r.json()['Status'])\n"
            "async def m():\n"
            "    async with httpx.AsyncClient() as c:\n"
            "        r=await c.get('https://cloudflare-dns.com/dns-query?name=example.com&type=NS'); print(r.status_code)\n"
            "        try:\n"
            "            await c.get('https://example.org/')\n"
            "        except httpx.ConnectError as e: print('REFUSED', str(e)[:40])\n"
            "asyncio.run(m())")
    p, log = _run(code)
    assert p.returncode == 0, p.stderr[-500:]
    assert "200 0" in p.stdout and "REFUSED" in p.stdout
    assert {"redirected", "refused"} <= {l["action"] for l in log}


@pytest.mark.netguard_probe
def test_ng_05_node_guard_redirects_and_refuses():
    node = subprocess.run(["bash", "-lc", "command -v node"], capture_output=True, text=True).stdout.strip() or "node"
    d = tempfile.mkdtemp(prefix="qa-ngn-", dir=os.path.join(qa.state_dir(), "tmp"))
    js = ("const a=await fetch('https://rdap.verisign.com/com/v1/domain/example.com'); console.log('A',a.status);"
          "try{await fetch('https://example.com/');}catch(e){console.log('B',e.code||e.cause?.code||e.message.slice(0,30));}")
    p = subprocess.run([node, "--input-type=module", "-e", js], capture_output=True, text=True, timeout=60,
                       env={"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "QA_STATE": d, "QA_FAKE_PORT": "8900",
                            "NODE_OPTIONS": "--import=" + os.path.join(qa.QA, "netguard", "node-guard.mjs")})
    assert "A 200" in p.stdout and "B QA_GUARD_REFUSED" in p.stdout, p.stdout + p.stderr[-300:]
    log = [json.loads(l) for l in open(os.path.join(d, "net.log")).read().splitlines()]
    assert {"redirected", "refused"} <= {l["action"] for l in log}


def test_ng_06_services_run_with_clean_env():
    """No developer key reaches a service: the process environment of each running service holds only qa/env names."""
    for name, pid in qa.services()["pids"].items():
        if name == "fakes":
            continue
        out = subprocess.run(["ps", "eww", "-p", str(pid)], capture_output=True, text=True).stdout
        assert "ORDERS_GITHUB_TOKEN=" not in out and "PORKBUN_" not in out
        for bad in ("sk-", "AKIA", "ghp_"):
            assert bad not in out, f"{name}: secret-looking value in environment"
        assert "AIVIS_ALLOW_PAID" not in out, f"{name}: paid switch is set"
