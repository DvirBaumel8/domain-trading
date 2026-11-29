"""Hard caps: over-cap input is rejected with Actor.fail and zero network (no client, no DoH, no RDAP)."""
import asyncio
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


def test_generator_product_over_150_rejected_though_each_list_under_cap(monkeypatch):
    inp = {'keywords': [f'kw{i}' for i in range(10)], 'tlds': ['com', 'net', 'org', 'io', 'ai', 'co'],
           'prefixes': ['get'], 'suffixes': ['hq']}  # 10 x 6 x 2 x 2 = 240
    assert '240' in run_rejected(monkeypatch, inp)


def test_domains_plus_generator_combined(monkeypatch):
    inp = {'domains': names(100), 'keywords': [f'kw{i}' for i in range(26)], 'tlds': ['com', 'net']}  # 100 + 52
    assert '152' in run_rejected(monkeypatch, inp)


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
