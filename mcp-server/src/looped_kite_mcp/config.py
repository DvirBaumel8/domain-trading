"""The only place the package reads the environment. Every name it reads is in DOCUMENTED_ENV (README lists them)."""
from __future__ import annotations

import os
import re
from pathlib import Path

NAME = 'looped-kite-mcp'
VERSION = '0.1.0'
DOCUMENTED_ENV = ('MCP_ENABLE_AI_VISIBILITY', 'MCP_REF', 'XDG_CACHE_HOME', 'LOCALAPPDATA', 'HOME')
USER_AGENT = f'{NAME}/{VERSION} (read-only MCP check; +https://pypi.org/project/{NAME}/)'
ROBOT_TOKEN = NAME
AVC_CHECK_URL = 'https://check.answertrackerai.com/api/check'


def env(name: str) -> str:
    if name not in DOCUMENTED_ENV:
        raise KeyError(f'undocumented environment variable: {name}')
    return os.environ.get(name, '')


def ai_visibility_enabled() -> bool:
    """OFF unless MCP_ENABLE_AI_VISIBILITY is exactly '1'."""
    return env('MCP_ENABLE_AI_VISIBILITY') == '1'


def ref() -> str:
    """AVC referral tag dir-mcp-<listing>; MCP_REF names the listing the install came from (default 'pypi')."""
    v = env('MCP_REF').strip().lower()
    return 'dir-mcp-' + (v if re.fullmatch(r'[a-z0-9-]{1,20}', v) else 'pypi')


def cache_dir() -> Path | None:
    """<user cache>/looped-kite-mcp, or None when no cache location is known (limits then live in memory only)."""
    for name, sub in (('XDG_CACHE_HOME', ''), ('LOCALAPPDATA', ''), ('HOME', '.cache')):
        base = env(name)
        if base:
            return Path(base) / sub / NAME if sub else Path(base) / NAME
    return None
