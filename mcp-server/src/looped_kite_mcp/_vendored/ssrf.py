"""Vendored by scripts/sync_core.py. Do not edit: change the actor source and re-run the script."""
from __future__ import annotations

import ipaddress


MESSAGE = 'blocked: not a public address'


_UNIQUE_LOCAL = ipaddress.ip_network('fc00::/7')


def ip_blocked(ip: str) -> bool:
    a = ipaddress.ip_address(ip)
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        a = a.ipv4_mapped
    return (a.is_private or a.is_loopback or a.is_link_local or a.is_multicast or a.is_reserved or a.is_unspecified
            or (isinstance(a, ipaddress.IPv6Address) and a in _UNIQUE_LOCAL))
