"""Repository layer: every byte the package sends or receives over the network goes through Net.

Http.fetch does one request and never follows redirects (callers follow them hop by hop and call Net.check on each).
Tests and the smoke script pass a fake Http and resolver; no other module opens a socket.
"""
from __future__ import annotations

import ipaddress
import json
import socket
import unicodedata
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urlencode, urlsplit

from . import config
from ._vendored.email_core import DOH_ENDPOINTS
from ._vendored.ssrf import MESSAGE, ip_blocked

TIMEOUT = 10
REDIRECTS = (301, 302, 303, 307, 308)


class FetchError(Exception):
    """No HTTP answer (timeout, refused, TLS, DNS). The message is a short fixed reason, never remote text."""


class Blocked(Exception):
    """Not a public address. The message is the same for every case and names no address."""

    def __init__(self, reason: str = 'private_address'):
        super().__init__(MESSAGE)
        self.reason = reason


@dataclass
class Resp:
    status: int
    headers: dict = field(default_factory=dict)      # lower-case names
    body: bytes = b''


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Http:
    """urllib, no proxy from the environment, no redirect following, body cut at max_bytes."""

    def __init__(self):
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())

    def fetch(self, method: str, url: str, headers: dict, body: bytes | None = None, max_bytes: int = 65536) -> Resp:
        req = urllib.request.Request(url, data=body, method=method, headers=headers)
        try:
            r = self._opener.open(req, timeout=TIMEOUT)
        except urllib.error.HTTPError as e:     # 3xx (not followed), 4xx, 5xx
            r = e
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise FetchError('timeout' if isinstance(getattr(e, 'reason', e), TimeoutError) else 'connection failed') from None
        try:
            data = r.read(max_bytes)
        except (OSError, ValueError, AttributeError):
            data = b''
        finally:
            r.close()
        return Resp(r.code, {k.lower(): v for k, v in (r.headers or {}).items()}, data)


def system_resolve(host: str) -> list[str]:
    return sorted({i[4][0] for i in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)})


def clean(s, limit: int = 300) -> str:
    """Strip control and format characters and cap the length: remote strings never reach the client raw."""
    s = '' if s is None else str(s)
    return ''.join(ch for ch in s if unicodedata.category(ch)[0] != 'C')[:limit]


class Net:
    def __init__(self, http=None, resolve=None):
        self.http = http or Http()
        self.resolve = resolve or system_resolve

    # --- SSRF (same rules as apify-actors/shared/ssrf_guard.check, synchronous) ---
    def check(self, url: str) -> None:
        p = urlsplit(url)
        if p.scheme not in ('http', 'https') or not p.hostname:
            raise Blocked('scheme')
        host = p.hostname.strip('[]').lower().rstrip('.')
        try:
            ips = [str(ipaddress.ip_address(host))]
        except ValueError:
            if host == 'localhost' or host.endswith('.localhost'):
                raise Blocked() from None
            try:
                ips = self.resolve(host)
            except OSError:
                raise Blocked('dns') from None
        if not ips or any(ip_blocked(ip) for ip in ips):
            raise Blocked()

    def get(self, url: str, max_bytes: int) -> Resp:
        """One guarded GET (no redirect following). Raises Blocked or FetchError."""
        self.check(url)
        return self.http.fetch('GET', url, {'User-Agent': config.USER_AGENT, 'Accept': '*/*'}, max_bytes=max_bytes)

    # --- DNS over HTTPS (fixed public resolvers, the actor's list) ---
    def doh(self, name: str, rtype: str, type_code: int) -> tuple[int | None, list[str]]:
        """(rcode, data strings of that type); rcode None when every resolver failed."""
        for ep in DOH_ENDPOINTS:
            try:
                r = self.http.fetch('GET', ep + '?' + urlencode({'name': name, 'type': rtype}),
                                    {'accept': 'application/dns-json', 'User-Agent': config.USER_AGENT}, max_bytes=65536)
                if r.status == 200:
                    j = json.loads(r.body.decode('utf-8', 'replace'))
                    return j.get('Status'), [a.get('data', '') for a in (j.get('Answer') or []) if a.get('type') == type_code]
            except (FetchError, ValueError, AttributeError):
                pass
        return None, []

    # --- AVC free check (fixed endpoint) ---
    def avc(self, method: str, url: str, payload: dict | None = None) -> tuple[int, dict]:
        body = json.dumps(payload).encode() if payload is not None else None
        r = self.http.fetch(method, url, {'Content-Type': 'application/json', 'User-Agent': config.USER_AGENT},
                            body=body, max_bytes=65536)
        try:
            data = json.loads(r.body.decode('utf-8', 'replace') or '{}')
        except ValueError:
            data = {}
        return r.status, data if isinstance(data, dict) else {}
