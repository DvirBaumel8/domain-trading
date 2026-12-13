"""CR-dist-3 acceptance 4 (limits, AVC 429/503) and 5 (funnel links)."""
from __future__ import annotations

import json
import tempfile
import unittest
from urllib.parse import urlsplit

from tests import fixtures as fx

from looped_kite_mcp import funnel
from looped_kite_mcp.ratelimit import MSG_AI, MSG_HOUR
from looped_kite_mcp.tools.ai_visibility import LIMIT_MSG

UTM = 'utm_source=mcp&utm_medium=tool&utm_campaign='
ALLOWED = {'apify.com', 'rapidapi.com', 'check.answertrackerai.com'}
AI_ARGS = {'business': 'Acme Dental', 'city': 'Austin', 'category': 'dentist'}


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


def avc_answer(status: int, body: dict, seen: list):
    def handler(method, url, data):
        seen.append((method, url, json.loads(data) if data else None))
        return fx.Resp(status, {'content-type': 'application/json'}, json.dumps(body).encode())
    return handler


class Limits(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.clock = Clock()

    def tearDown(self):
        self.tmp.cleanup()

    def test_21st_call_in_an_hour_refused(self):
        server = fx.make_server(self.tmp.name, clock=self.clock)
        for _ in range(20):
            out, err, _ = fx.call(server, 'check_email_auth', {'domain': 'good.example'})
            self.assertFalse(err)
        out, err, _ = fx.call(server, 'check_email_auth', {'domain': 'good.example'})
        self.assertTrue(err)
        self.assertEqual(out['error'], MSG_HOUR)
        self.assertTrue(out['next_steps'])
        # persisted per install: a fresh server process on the same cache dir is still refused
        out, err, _ = fx.call(fx.make_server(self.tmp.name, clock=self.clock), 'check_url_links', {'url': fx.SITE})
        self.assertEqual(out['error'], MSG_HOUR)
        self.clock.t += 3601
        _, err, _ = fx.call(server, 'check_email_auth', {'domain': 'good.example'})
        self.assertFalse(err)

    def test_4th_ai_call_in_a_day_refused(self):
        seen = []
        server = fx.make_server(self.tmp.name, ai=True, clock=self.clock,
                                avc=avc_answer(200, {'status': 'instant', 'named_in': 2, 'answers': 5}, seen))
        for _ in range(3):
            out, err, _ = fx.call(server, 'check_ai_visibility', AI_ARGS)
            self.assertFalse(err)
            self.assertEqual(out['summary'], 'named in 2 of 5 AI answers')
            self.clock.t += 3601
        out, err, _ = fx.call(server, 'check_ai_visibility', AI_ARGS)
        self.assertEqual(out['error'], MSG_AI)
        self.assertEqual(len(seen), 3)
        self.assertEqual(seen[0][2]['ref'], 'dir-mcp-pypi')
        self.clock.t += 86400
        _, err, _ = fx.call(server, 'check_ai_visibility', AI_ARGS)
        self.assertFalse(err)

    def test_avc_429_and_503_friendly(self):
        for status in (429, 503):
            with self.subTest(status=status):
                server = fx.make_server(self.tmp.name, ai=True, clock=self.clock,
                                        avc=avc_answer(status, {'error': 'internal text that must not be echoed'}, []))
                out, err, text = fx.call(server, 'check_ai_visibility', AI_ARGS)
                self.assertTrue(err)
                self.assertEqual(out['error'], LIMIT_MSG)
                self.assertNotIn('internal text', text)
                self.assertEqual([urlsplit(s['url']).hostname for s in out['next_steps']], ['check.answertrackerai.com'])

    def test_queued_then_done(self):
        jid = '0' * 8 + '-0000-0000-0000-' + '0' * 12
        answers = iter([(200, {'status': 'queued', 'id': jid}), (200, {'status': 'running'}),
                        (200, {'status': 'done', 'named_in': 0, 'answers': 4})])

        def handler(method, url, data):
            st, body = next(answers)
            return fx.Resp(st, {}, json.dumps(body).encode())
        server = fx.make_server(self.tmp.name, ai=True, clock=self.clock, avc=handler)
        out, err, _ = fx.call(server, 'check_ai_visibility', AI_ARGS)
        self.assertEqual(out['summary'], 'named in 0 of 4 AI answers')


class Funnel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = funnel.load()

    def tearDown(self):
        self.tmp.cleanup()

    def expected(self, tool):
        return [e['url'] + '?' + UTM + tool for e in self.data['entries'] if e['enabled'] and tool in e['tools']]

    def test_every_reply_has_exactly_the_enabled_links(self):
        cases = [('check_email_auth', {'domain': 'good.example'}), ('check_email_auth', {'domain': '!!'}),
                 ('check_url_links', {'url': fx.SITE + '/'}), ('check_url_links', {'url': 'http://127.0.0.1/'}),
                 ('check_ai_visibility', AI_ARGS)]
        server = fx.make_server(self.tmp.name, ai=True,
                                avc=avc_answer(200, {'status': 'instant', 'named_in': 1, 'answers': 3}, []))
        for tool, args in cases:
            with self.subTest(tool=tool, args=args):
                out, _, text = fx.call(server, tool, args)
                urls = [s['url'] for s in out['next_steps']]
                self.assertTrue(urls)
                self.assertEqual(urls, self.expected(tool))
                self.assertEqual(list(out)[-1], 'next_steps')
                for u in urls:
                    self.assertIn(urlsplit(u).hostname, ALLOWED)
                    self.assertTrue(u.endswith('?' + UTM + tool))
                self.assertNotIn('rapidapi.com', text)        # every RapidAPI entry is disabled

    def test_disabled_and_foreign_entries_never_appear(self):
        data = {'allowed_hosts': sorted(ALLOWED), 'entries': [
            {'id': 'a', 'tools': ['t'], 'enabled': False, 'text': 'x', 'url': 'https://apify.com/a'},
            {'id': 'b', 'tools': ['t'], 'enabled': True, 'text': 'x', 'url': 'https://evil.example/b'},
            {'id': 'c', 'tools': ['t'], 'enabled': True, 'text': 'x', 'url': 'http://apify.com/c'},
            {'id': 'd', 'tools': ['t'], 'enabled': True, 'text': 'x', 'url': 'https://apify.com/d'}]}
        self.assertEqual([s['url'] for s in funnel.next_steps('t', data)], ['https://apify.com/d?' + UTM + 't'])

    def test_shipped_file(self):
        self.assertEqual(set(self.data['allowed_hosts']), ALLOWED)
        for e in self.data['entries']:
            self.assertIn(urlsplit(e['url']).hostname, ALLOWED)
            if urlsplit(e['url']).hostname == 'rapidapi.com':
                self.assertIs(e['enabled'], False)
            if urlsplit(e['url']).hostname == 'apify.com':
                self.assertTrue(e['url'].startswith('https://apify.com/looped_kite/'))


if __name__ == '__main__':
    unittest.main()
