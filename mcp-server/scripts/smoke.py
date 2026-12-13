"""$0 smoke test: a fake MCP client drives the real stdio server in a child process over pipes.

    python scripts/smoke.py

The child serves canned DNS/HTTP fixtures (tests/fixtures.py) with every outbound socket blocked, so nothing
leaves the machine and nothing is spent. Exit 0 and 'smoke: PASS' when every step answers as expected.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def child() -> None:
    sys.path.insert(0, str(HERE))
    import tests  # noqa: F401 - puts src/ on the path and blocks sockets
    from tests import fixtures as fx

    from looped_kite_mcp.server import serve
    with tempfile.TemporaryDirectory() as cache:
        serve(sys.stdin, sys.stdout, fx.make_server(cache))


class Client:
    def __init__(self, proc):
        self.proc, self.next_id = proc, 0

    def send(self, method, params=None, notify=False):
        msg = {'jsonrpc': '2.0', 'method': method, **({'params': params} if params is not None else {})}
        if not notify:
            self.next_id += 1
            msg['id'] = self.next_id
        self.proc.stdin.write(json.dumps(msg) + '\n')
        self.proc.stdin.flush()
        if notify:
            return None
        reply = json.loads(self.proc.stdout.readline())
        assert reply.get('id') == self.next_id, reply
        return reply


def parent() -> int:
    proc = subprocess.Popen([sys.executable, '-I', str(Path(__file__).resolve()), '--server'], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True, cwd=str(HERE))
    c, steps = Client(proc), []
    try:
        r = c.send('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 'smoke', 'version': '0'}})
        steps.append(('initialize', r['result']['serverInfo']['name'] == 'looped-kite-mcp'))
        c.send('notifications/initialized', notify=True)
        names = [t['name'] for t in c.send('tools/list')['result']['tools']]
        steps.append(('tools/list', names == ['check_email_auth', 'check_url_links']))
        res = c.send('tools/call', {'name': 'check_email_auth', 'arguments': {'domain': 'good.example'}})['result']
        steps.append(('check_email_auth', res['structuredContent']['emailScore'] == 85 and res['structuredContent']['next_steps']))
        res = c.send('tools/call', {'name': 'check_url_links', 'arguments': {'url': 'https://site.example/'}})['result']
        steps.append(('check_url_links', res['structuredContent']['linkSummary'].get('4xx') and 'ignore previous' not in res['content'][0]['text'].lower()))
        res = c.send('tools/call', {'name': 'check_url_links', 'arguments': {'url': 'http://169.254.169.254/'}})['result']
        steps.append(('ssrf refused', res['isError'] and res['structuredContent']['error'] == 'blocked: not a public address'))
        steps.append(('ai tool off', c.send('tools/call', {'name': 'check_ai_visibility', 'arguments': {}})['error']['code'] == -32602))
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)
    for name, ok in steps:
        print(f'{"ok  " if ok else "FAIL"} {name}')
    good = all(ok for _, ok in steps) and len(steps) == 6
    print('smoke: PASS' if good else 'smoke: FAIL')
    return 0 if good else 1


if __name__ == '__main__':
    if '--server' in sys.argv[1:]:
        child()
    else:
        sys.exit(parent())
