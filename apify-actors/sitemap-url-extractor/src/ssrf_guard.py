"""SSRF guard for fetching untrusted URLs with httpx (CR-rapidapi-free-tier-caps part D, 12 Dec 2026).

Source of truth. sitemap-url-extractor and rapidapi-sitemap-url-extractor ship an identical copy as
src/ssrf_guard.py (`apify push` only uploads the actor folder); a test keeps the copies byte-for-byte equal.
Same rules as podcast-transcriber's src/net.py: http(s) only, every address the host resolves to must be public
(no private, loopback, link-local or cloud-metadata, unique-local, multicast, reserved or unspecified address),
and redirects are followed by hand with each hop checked again. With `site` set, every hop must also stay on that
site (the same host, or one of them a subdomain of the other once a leading 'www.' is dropped).

A blocked URL raises Blocked before any connection to it. Its message is uniform and names no address.
The check resolves the name and httpx resolves it again to connect, so a DNS answer that changes between the two
(rebinding) is not covered; Apify's container network is the outer wall for that case.
"""
from __future__ import annotations

import asyncio
import ipaddress
import socket
from contextlib import asynccontextmanager
from urllib.parse import urljoin, urlsplit

MAX_REDIRECTS = 5
REDIRECTS = (301, 302, 303, 307, 308)
MESSAGE = 'blocked: not a public address'
_UNIQUE_LOCAL = ipaddress.ip_network('fc00::/7')


class Blocked(Exception):
    """The URL (or a redirect hop) is not a public address on the allowed site."""

    def __init__(self, reason: str = 'private_address'):
        super().__init__(MESSAGE)
        self.reason = reason


def ip_blocked(ip: str) -> bool:
    a = ipaddress.ip_address(ip)
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        a = a.ipv4_mapped
    return (a.is_private or a.is_loopback or a.is_link_local or a.is_multicast or a.is_reserved or a.is_unspecified
            or (isinstance(a, ipaddress.IPv6Address) and a in _UNIQUE_LOCAL))


async def system_resolve(host: str) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM)
    return sorted({i[4][0] for i in infos})


resolve = system_resolve  # tests replace this module attribute; never set from input or environment


def _bare(host: str) -> str:
    h = (host or '').lower().rstrip('.')
    return h[4:] if h.startswith('www.') else h


def same_site(host: str, site: str) -> bool:
    a, b = _bare(host), _bare(site)
    return bool(a) and bool(b) and (a == b or a.endswith('.' + b) or b.endswith('.' + a))


async def check(url: str, site: str | None = None) -> None:
    p = urlsplit(url)
    if p.scheme not in ('http', 'https') or not p.hostname:
        raise Blocked('scheme')
    host = p.hostname.strip('[]').lower().rstrip('.')
    if site is not None and not same_site(host, site):
        raise Blocked('cross_host')
    try:
        ips = [str(ipaddress.ip_address(host))]
    except ValueError:
        if host == 'localhost' or host.endswith('.localhost'):
            raise Blocked() from None
        try:
            ips = await resolve(host)
        except OSError:
            raise Blocked('dns') from None
    if not ips or any(ip_blocked(ip) for ip in ips):
        raise Blocked()


@asynccontextmanager
async def stream(client, method: str, url: str, *, site: str | None = None):
    """One request with redirects followed by hand (each hop checked). Yields the final streaming response;
    `response.final_url` is the last URL asked for. The client must not follow redirects itself."""
    for _ in range(MAX_REDIRECTS + 1):
        await check(url, site)
        r = await client.send(client.build_request(method, url), stream=True, follow_redirects=False)
        if r.status_code in REDIRECTS and r.headers.get('location'):
            await r.aclose()
            url = urljoin(url, r.headers['location'])
            continue
        try:
            r.final_url = url
            yield r
        finally:
            await r.aclose()
        return
    raise Blocked('too_many_redirects')
