"""CR-dist-3 acceptance 6: no network outside the fixtures, no file outside the cache dir, documented env vars only."""
from __future__ import annotations

import builtins
import os
import re
import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests import ROOT
from tests import fixtures as fx

from looped_kite_mcp import config

SRC = ROOT / 'src' / 'looped_kite_mcp'


class EnvRecorder(dict):
    def __init__(self, base):
        super().__init__(base)
        self.read = set()

    def get(self, k, default=None):
        self.read.add(k)
        return super().get(k, default)

    def __getitem__(self, k):
        self.read.add(k)
        return super().__getitem__(k)

    def __contains__(self, k):
        self.read.add(k)
        return super().__contains__(k)


def run_all_tools(server):
    fx.call(server, 'check_email_auth', {'domain': 'good.example'})
    fx.call(server, 'check_url_links', {'url': fx.SITE + '/'})


class Offline(unittest.TestCase):
    def test_socket_guard_is_on(self):
        # our guard raises NetworkBlocked; under CI's pytest --disable-socket, pytest-socket's error comes first.
        # Both are RuntimeError subclasses.
        with self.assertRaises(RuntimeError):
            socket.create_connection(('example.com', 443))
        with self.assertRaises(RuntimeError):
            socket.getaddrinfo('example.com', 443)

    def test_writes_only_in_cache_dir(self):
        with tempfile.TemporaryDirectory() as home:
            cache = Path(home) / 'cache'
            written, real_open, real_replace = [], builtins.open, os.replace

            def rec_open(file, mode='r', *a, **k):
                if any(c in mode for c in 'wax+'):
                    written.append(Path(file).resolve())
                return real_open(file, mode, *a, **k)

            def rec_replace(src, dst, *a, **k):
                written.append(Path(dst).resolve())
                return real_replace(src, dst, *a, **k)
            env = {'XDG_CACHE_HOME': str(cache), 'MCP_ENABLE_AI_VISIBILITY': '0'}
            with mock.patch.dict(os.environ, env), mock.patch('builtins.open', rec_open), mock.patch('os.replace', rec_replace):
                from looped_kite_mcp.server import Server
                run_all_tools(Server(net=fx.fake_net()))
            self.assertTrue(written)
            for p in written:
                self.assertTrue(str(p).startswith(str(cache.resolve() / config.NAME)), p)

    def test_only_documented_env_vars(self):
        rec = EnvRecorder(os.environ)
        with tempfile.TemporaryDirectory() as tmp:
            rec['XDG_CACHE_HOME'] = tmp
            with mock.patch.object(os, 'environ', rec):
                from looped_kite_mcp.server import Server
                server = Server(net=fx.fake_net())
                run_all_tools(server)
                server.handle({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'})
        self.assertTrue(rec.read)
        self.assertLessEqual(rec.read, set(config.DOCUMENTED_ENV))

    def test_env_read_only_in_config(self):
        for path in SRC.rglob('*.py'):
            if path.name != 'config.py':
                self.assertIsNone(re.search(r'os\.environ|getenv|environ\[', path.read_text(encoding='utf-8')), path)

    def test_no_telemetry_hosts_in_source(self):
        hosts = set()
        for path in SRC.rglob('*.py'):
            if '_vendored' in path.parts:
                continue                    # actor code: checked for drift, not edited here
            hosts.update(re.findall(r'https?://([a-z0-9.-]+)', path.read_text(encoding='utf-8')))
        self.assertLessEqual(hosts, {'cloudflare-dns.com', 'dns.google', 'check.answertrackerai.com', 'pypi.org', 'example.com'})

    def test_documented_env_list_is_in_readme(self):
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        for name in config.DOCUMENTED_ENV:
            self.assertIn(f'`{name}`', readme)


if __name__ == '__main__':
    unittest.main()
