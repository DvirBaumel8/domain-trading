"""DNS record text helpers (DoH answer data): TXT unquoting, MX parsing, RFC 7505 null MX."""
from __future__ import annotations
import re


def unquote_txt(data: str) -> str:
    """DoH TXT data comes as '"part1" "part2"' - join the quoted chunks."""
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', data or '')
    return ''.join(parts) if parts else (data or '').strip('"')


def parse_mx(data_list):
    out = []
    for d in data_list:
        bits = d.split()
        if len(bits) >= 2 and bits[0].isdigit() and bits[1].rstrip('.') != '':
            out.append({'priority': int(bits[0]), 'host': bits[1].rstrip('.').lower()})
    return sorted(out, key=lambda m: m['priority'])


def is_null_mx(data_list) -> bool:
    """RFC 7505 null MX: '0 .' means the domain accepts no mail."""
    return any(d.split()[1:2] == ['.'] for d in data_list if len(d.split()) >= 2)
