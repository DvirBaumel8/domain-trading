"""next_steps links from funnel.json: enabled entries only, allowed hosts only, each with the tool's UTM string."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlsplit

FILE = Path(__file__).with_name('funnel.json')


def utm(tool: str) -> str:
    return f'utm_source=mcp&utm_medium=tool&utm_campaign={tool}'


def load(path: Path = FILE) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def next_steps(tool: str, data: dict | None = None) -> list[dict]:
    data = data or load()
    allowed = set(data['allowed_hosts'])
    out = []
    for e in data['entries']:
        p = urlsplit(e['url'])
        if e.get('enabled') is True and tool in e['tools'] and p.scheme == 'https' and p.hostname in allowed and not p.query:
            out.append({'text': e['text'], 'url': f"{e['url']}?{utm(tool)}"})
    return out
