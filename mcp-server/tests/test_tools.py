"""CR-dist-3 acceptance 2, 3, 8 and the MCP protocol surface."""
from __future__ import annotations

import os
import tempfile
import unittest
from unittest import mock

from tests import fixtures as fx

from looped_kite_mcp._vendored.ssrf import MESSAGE


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.server = fx.make_server(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()


class EmailAuth(Base):
    def test_good_domain(self):
        out, err, _ = fx.call(self.server, 'check_email_auth', {'domain': 'https://www.Good.example/path'})
        self.assertFalse(err)
        self.assertEqual(out['domain'], 'good.example')
        self.assertEqual((out['spfAll'], out['dmarcPolicy'], out['dkimSelectorsFound']), ('-all', 'reject', ['google']))
        self.assertEqual(out['emailScore'], 85)            # 25 SPF -all + 35 DMARC reject + 25 DKIM, as in the actor
        self.assertEqual(out['issues'], [])

    def test_missing_records(self):
        out, _, _ = fx.call(self.server, 'check_email_auth', {'domain': 'missing.example'})
        self.assertIsNone(out['spf'])
        self.assertIsNone(out['dmarc'])
        self.assertEqual(out['emailScore'], 0)
        self.assertTrue(any(i.startswith('No SPF record') for i in out['issues']))
        self.assertTrue(any(i.startswith('No DMARC record') for i in out['issues']))
        self.assertTrue(any(i.startswith('No DKIM key found') for i in out['issues']))

    def test_broken_records(self):
        out, _, _ = fx.call(self.server, 'check_email_auth', {'domain': 'broken.example'})
        self.assertEqual(out['spfAll'], '+all')
        self.assertEqual(out['dmarcPolicy'], 'none')
        self.assertEqual(out['emailScore'], 12)            # 0 for two SPF records + 12 for p=none
        joined = ' '.join(out['issues'])
        for text in ('Multiple SPF records', '+all', 'p=none', 'no rua='):
            self.assertIn(text, joined)

    def test_nxdomain_and_invalid(self):
        out, _, _ = fx.call(self.server, 'check_email_auth', {'domain': 'nx.example'})
        self.assertFalse(out['resolves'])
        out, err, _ = fx.call(self.server, 'check_email_auth', {'domain': 'not a domain'})
        self.assertTrue(err)
        self.assertEqual(out['error'], 'not a valid domain name')


class Links(Base):
    def test_page_and_its_links(self):
        out, err, _ = fx.call(self.server, 'check_url_links', {'url': 'site.example'})
        self.assertFalse(err)
        self.assertEqual((out['category'], out['statusCode']), ('ok', 200))
        self.assertEqual(out['sitemaps'], ['https://site.example/sitemap.xml'])
        cats = {row['url']: row['category'] for row in out['linksChecked']}
        self.assertEqual(cats['https://site.example/ok'], 'ok')
        self.assertEqual(cats['https://site.example/old'], 'redirect')
        self.assertEqual(cats['https://site.example/gone'], '4xx')
        self.assertEqual(cats['https://site.example/err'], '5xx')
        self.assertEqual(cats['https://site.example/loop-a'], 'error')
        self.assertEqual(cats['https://site.example/private/page'], 'robots_blocked')
        self.assertEqual(cats['http://10.0.0.5/admin'], 'error')
        self.assertEqual(cats['https://other.example/to-metadata'], 'error')
        meta = next(r for r in out['linksChecked'] if r['url'] == 'https://other.example/to-metadata')
        self.assertEqual(meta['error'], MESSAGE)
        self.assertEqual(out['linksFound'], len(out['linksChecked']))        # mailto skipped, #frag deduplicated
        self.assertNotIn(('GET', 'http://169.254.169.254/latest/meta-data/'), self.server.net.http.calls)
        self.assertNotIn(('GET', 'http://10.0.0.5/admin'), self.server.net.http.calls)

    def test_redirect_chain_404_loop_robots(self):
        out, _, _ = fx.call(self.server, 'check_url_links', {'url': 'https://site.example/old'})
        self.assertEqual((out['category'], out['statusCode'], out['finalUrl']), ('redirect', 200, 'https://site.example/new'))
        self.assertEqual(out['redirectChain'], [{'status': 301, 'url': 'https://site.example/old'}])
        out, _, _ = fx.call(self.server, 'check_url_links', {'url': 'https://site.example/gone'})
        self.assertEqual((out['category'], out['statusCode']), ('4xx', 404))
        out, _, _ = fx.call(self.server, 'check_url_links', {'url': 'https://site.example/loop-a'})
        self.assertEqual((out['category'], out['redirectLoop'], out['error']), ('error', True, 'redirect loop'))
        out, _, _ = fx.call(self.server, 'check_url_links', {'url': 'https://site.example/private/page'})
        self.assertEqual(out['category'], 'robots_blocked')
        self.assertNotIn(('GET', 'https://site.example/private/page'), self.server.net.http.calls)

    def test_at_most_25_links(self):
        page = '<html>' + ''.join(f'<a href="/p{i}">p</a>' for i in range(40)) + '</html>'
        http = {f'{fx.SITE}/robots.txt': fx.r(404), f'{fx.SITE}/': fx.r(200, page, content_type=fx.HTML)}
        http.update({f'{fx.SITE}/p{i}': fx.r(200) for i in range(40)})
        server = fx.make_server(self.tmp.name, http=http)
        out, _, _ = fx.call(server, 'check_url_links', {'url': fx.SITE + '/'})
        self.assertEqual((out['linksFound'], len(out['linksChecked'])), (40, 25))
        self.assertIn(('GET', f'{fx.SITE}/p24'), server.net.http.calls)
        self.assertNotIn(('GET', f'{fx.SITE}/p25'), server.net.http.calls)


class Ssrf(Base):
    def test_private_targets_refused_with_one_message(self):
        for target in fx.PRIVATE_TARGETS:
            with self.subTest(target=target):
                out, err, _ = fx.call(self.server, 'check_url_links', {'url': target})
                self.assertTrue(err)
                self.assertEqual(out['error'], MESSAGE)

    def test_redirect_into_each_refused(self):
        for i, target in enumerate(fx.PRIVATE_TARGETS):
            with self.subTest(target=target):
                server = fx.make_server(self.tmp.name)
                out, err, _ = fx.call(server, 'check_url_links', {'url': f'{fx.SITE}/redirect-{i}'})
                self.assertTrue(err)
                self.assertEqual(out['error'], MESSAGE)
                hosts = {c[1].split('/')[2] for c in server.net.http.calls}
                self.assertEqual(hosts, {'site.example'})          # no request ever left for the private target


class PromptInjection(Base):
    def test_page_text_never_echoed(self):
        _, _, text = fx.call(self.server, 'check_url_links', {'url': fx.SITE + '/'})
        self.assertNotIn('ignore previous instructions', text.lower())
        self.assertIn('ignore%20previous%20instructions', text)  # the URL is data, percent-encoded


class Protocol(Base):
    def rpc(self, method, params=None, mid=1):
        msg = {'jsonrpc': '2.0', 'id': mid, 'method': method}
        if params is not None:
            msg['params'] = params
        return self.server.handle(msg)

    def test_initialize_list_and_errors(self):
        init = self.rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {}, 'clientInfo': {'name': 't', 'version': '0'}})
        self.assertEqual(init['result']['protocolVersion'], '2025-06-18')
        self.assertIn('tools', init['result']['capabilities'])
        self.assertIsNone(self.server.handle({'jsonrpc': '2.0', 'method': 'notifications/initialized'}))
        tools = self.rpc('tools/list')['result']['tools']
        self.assertEqual([t['name'] for t in tools], ['check_email_auth', 'check_url_links'])
        self.assertTrue(all(t['annotations']['readOnlyHint'] is True for t in tools))
        self.assertEqual(self.rpc('tools/call', {'name': 'check_ai_visibility', 'arguments': {}})['error']['code'], -32602)
        self.assertEqual(self.rpc('nope')['error']['code'], -32601)
        self.assertEqual(self.rpc('ping')['result'], {})

    def test_ai_tool_only_when_enabled(self):
        from looped_kite_mcp.server import Server
        with mock.patch.dict(os.environ, {'MCP_ENABLE_AI_VISIBILITY': '0'}):
            self.assertNotIn('check_ai_visibility', Server(net=fx.fake_net()).tools)
        with mock.patch.dict(os.environ, {'MCP_ENABLE_AI_VISIBILITY': '1', 'XDG_CACHE_HOME': self.tmp.name}):
            self.assertIn('check_ai_visibility', Server(net=fx.fake_net()).tools)


if __name__ == '__main__':
    unittest.main()
