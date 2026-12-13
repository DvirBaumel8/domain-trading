"""Local free-tier limits: 20 tool calls an hour, 3 AI-visibility calls a day, per install.

A counter file (timestamps only, no identity) in the user's cache dir. Without a cache dir the limits still hold
for the life of the process. A refused call is not counted.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

CALLS_PER_HOUR = 20
AI_PER_DAY = 3
HOUR, DAY = 3600, 86400
MSG_HOUR = f'free limit reached: {CALLS_PER_HOUR} checks an hour on this install. Try again later.'
MSG_AI = f'free limit reached: {AI_PER_DAY} AI visibility checks a day on this install. Try again tomorrow.'


class Limiter:
    def __init__(self, cache_dir: Path | None, clock=time.time):
        self.path = Path(cache_dir) / 'limits.json' if cache_dir else None
        self.clock = clock
        self._mem = {'calls': [], 'ai': []}

    def _load(self) -> dict:
        if self.path is None:
            return self._mem
        try:
            with open(self.path, encoding='utf-8') as f:
                d = json.load(f)
            return {k: [float(t) for t in d.get(k, []) if isinstance(t, (int, float))] for k in ('calls', 'ai')}
        except (OSError, ValueError, AttributeError):
            return self._mem

    def _save(self, d: dict) -> None:
        self._mem = d
        if self.path is None:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix('.tmp')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(d, f)
            os.replace(tmp, self.path)
        except OSError:
            pass

    def admit(self, ai: bool = False) -> str | None:
        """None when the call may run (and it is counted), else the refusal message."""
        now = self.clock()
        d = self._load()
        d = {'calls': [t for t in d['calls'] if now - t < HOUR], 'ai': [t for t in d['ai'] if now - t < DAY]}
        if len(d['calls']) >= CALLS_PER_HOUR:
            return MSG_HOUR
        if ai and len(d['ai']) >= AI_PER_DAY:
            return MSG_AI
        d['calls'].append(now)
        if ai:
            d['ai'].append(now)
        self._save(d)
        return None
