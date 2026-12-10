"""Hard caps: over-cap input is rejected with Actor.fail and zero network (no client, no DoH, no RDAP)."""
import asyncio
import json
import pathlib
import socket
import sys

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from src import main as m  # noqa: E402
from test_checker import FakeActor, run_main  # noqa: E402


def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError('network used for an over-cap input')
    monkeypatch.setattr(socket.socket, 'connect', boom)
    monkeypatch.setattr(m.httpx, 'AsyncClient', boom)
    monkeypatch.setattr(httpx, 'AsyncClient', boom)


def run_rejected(monkeypatch, inp):
    no_network(monkeypatch)
    fake = FakeActor(inp)
    monkeypatch.setattr(m, 'Actor', fake)
    asyncio.run(m.main())
    assert fake.failed, 'Actor.fail must be used'
    assert fake.pushed == [] and 'STATUS' not in fake.values
    return fake.failed


def names(n):
    return [f'name{i}.com' for i in range(n)]


def test_150_names_ok_151_rejected(monkeypatch):
    f = run_main(monkeypatch, {'domains': names(150)})
    assert f.failed is None and len(f.pushed) == 150
    assert '151' in run_rejected(monkeypatch, {'domains': names(151)})


def counted_generator(monkeypatch):
    """Wrap generate_candidates; returns a dict with calls and the number of names the actor consumed."""
    stats = {'calls': 0, 'yielded': 0}
    real = m.generate_candidates

    def wrapped(*a, **k):
        stats['calls'] += 1
        for item in real(*a, **k):
            stats['yielded'] += 1
            yield item
    monkeypatch.setattr(m, 'generate_candidates', wrapped)
    return stats


def test_over_cap_lists_rejected_before_generating(monkeypatch):
    inp = {'keywords': [f'kw{i}' for i in range(200)], 'tlds': ['com', 'net', 'org', 'io', 'ai'],
           'prefixes': [f'p{i}' for i in range(10)], 'suffixes': [f's{i}' for i in range(10)]}
    assert len(json.dumps(inp).encode()) < 256 * 1024
    stats = counted_generator(monkeypatch)
    msg = run_rejected(monkeypatch, inp)
    assert msg == 'keywords has 200 entries; the limit is 80.'
    assert stats == {'calls': 0, 'yielded': 0}


def test_generator_product_over_150_rejected_though_each_list_under_cap(monkeypatch):
    inp = {'keywords': [f'kw{i}' for i in range(10)], 'tlds': ['com', 'net', 'org', 'io', 'ai', 'co'],
           'prefixes': ['get'], 'suffixes': ['hq']}  # 10 x 6 x 2 x 2 = 240 if fully generated
    stats = counted_generator(monkeypatch)
    assert run_rejected(monkeypatch, inp) == '151 unique names; the limit is 150.'
    assert stats['yielded'] == 151


def test_lists_at_caps_stop_early(monkeypatch):
    inp = {'keywords': [f'kw{i}' for i in range(80)], 'tlds': [f't{chr(97 + i)}' for i in range(15)],
           'prefixes': [f'p{i}' for i in range(8)], 'suffixes': [f's{i}' for i in range(8)]}  # 97,200 if generated
    stats = counted_generator(monkeypatch)
    assert run_rejected(monkeypatch, inp) == '151 unique names; the limit is 150.'
    assert stats['yielded'] == 151


def test_domains_plus_generator_combined(monkeypatch):
    inp = {'domains': names(100), 'keywords': [f'kw{i}' for i in range(26)], 'tlds': ['com', 'net']}  # 100 + 52
    stats = counted_generator(monkeypatch)
    assert run_rejected(monkeypatch, inp) == '151 unique names; the limit is 150.'
    assert stats['yielded'] == 51


def test_max_domains_lower_stops_at_max_plus_one(monkeypatch):
    inp = {'keywords': [f'kw{i}' for i in range(50)], 'tlds': ['com', 'net'], 'maxDomains': 10}
    stats = counted_generator(monkeypatch)
    assert '11 unique names is over maxDomains (10)' in run_rejected(monkeypatch, inp)
    assert stats['yielded'] == 11


def test_domains_over_cap_never_calls_generator(monkeypatch):
    stats = counted_generator(monkeypatch)
    assert run_rejected(monkeypatch, {'domains': names(500), 'keywords': ['a']}).startswith('151 unique')
    assert stats['calls'] == 0


def test_more_unique_than_max_domains_rejected_not_truncated(monkeypatch):
    assert 'maxDomains' in run_rejected(monkeypatch, {'domains': names(11), 'maxDomains': 10})


@pytest.mark.parametrize('key,n', [('keywords', 81), ('tlds', 16), ('prefixes', 9), ('suffixes', 9)])
def test_list_caps(monkeypatch, key, n):
    assert key in run_rejected(monkeypatch, {'domains': ['a.com'], key: [f'x{i}' for i in range(n)]})


@pytest.mark.parametrize('key,val', [('maxDomains', 151), ('maxDomains', 0), ('concurrency', 21), ('concurrency', -1)])
def test_numeric_caps(monkeypatch, key, val):
    assert key in run_rejected(monkeypatch, {'domains': ['a.com'], key: val})


def test_body_over_256_kib_rejected(monkeypatch):
    assert '256 KiB' in run_rejected(monkeypatch, {'domains': ['a.com'], 'note': 'x' * (256 * 1024)})


def test_at_cap_values_accepted(monkeypatch):
    inp = {'domains': ['a-free.com'], 'keywords': ['k'], 'tlds': ['com'] * 15, 'prefixes': ['p'] * 8,
           'suffixes': ['s'] * 8, 'maxDomains': 150, 'concurrency': 20}
    f = run_main(monkeypatch, inp)
    assert f.failed is None and f.pushed


def test_never_charges(monkeypatch):
    f = run_main(monkeypatch, {'domains': names(5)})  # FakeActor.push_data asserts no charging kwargs
    assert len(f.pushed) == 5 and all(ev is None for _, ev in f.pushed)
