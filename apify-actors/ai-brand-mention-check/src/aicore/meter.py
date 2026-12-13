"""A thread-safe spend meter with reservations: the rules fixed in AVC on 12 Dec 2026 (BudgetGuard in
ai-visibility-check/engine/aivis/providers/base.py).

  hold = meter.reserve(key)          BEFORE a call: refuses (BudgetExceeded) when spent + other holds + projected would pass
                                     the ceiling. projected = max(largest measured call of that key, its estimate), or the
                                     `projected` you pass.
  meter.settle(hold, usd)            AFTER a call: swap the hold for the measured cost; it raises the key's largest call.
  meter.settle_projected(hold)       when the outcome is unknown (a timeout after the request was sent, an unreadable reply,
                                     usage missing): count the hold's projected cost, unmeasured, so the cap still holds.
  meter.release(hold)                the call was never sent, or the vendor refused it (a 4xx): counts 0.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass


class BudgetExceeded(Exception):
    """Raised by reserve(): the next call could pass the ceiling, so it is not made."""

    def __init__(self, key: str, spent: float, ceiling: float, projected: float):
        super().__init__(f"{key}: ceiling ${ceiling:.2f} would be passed by the next call (spent ${spent:.4f}, next ~${projected:.4f})")
        self.key, self.spent, self.ceiling, self.projected = key, spent, ceiling, projected


@dataclass
class Hold:
    key: str
    projected: float
    open: bool = True


class SpendMeter:
    def __init__(self, ceiling: float, estimates: dict | None = None):
        self.ceiling = float(ceiling)
        self.estimates = {k: float(v) for k, v in (estimates or {}).items()}   # key -> USD per call, used until a call was measured
        self.spent = 0.0                    # settled spend only
        self.max_call: dict = {}            # key -> largest measured cost of one call
        self.by_key: dict = {}              # key -> settled spend
        self._holds: list = []
        self._lock = threading.Lock()

    def projected(self, key: str) -> float:
        return max(self.max_call.get(key, 0.0), self.estimates.get(key, 0.0))

    def held(self) -> float:
        with self._lock:
            return sum(h.projected for h in self._holds)

    def reserve(self, key: str, projected: float | None = None) -> Hold:
        with self._lock:
            p = self.projected(key) if projected is None else max(float(projected), 0.0)
            if self.spent + sum(h.projected for h in self._holds) + p > self.ceiling + 1e-9:
                raise BudgetExceeded(key, self.spent, self.ceiling, p)
            hold = Hold(key, p)
            self._holds.append(hold)
            return hold

    def _close(self, hold: Hold | None):
        if hold is not None and hold.open:
            hold.open = False
            self._holds.remove(hold)

    def settle(self, hold: Hold | None, usd: float, measured: bool = True, key: str | None = None):
        """Swap `hold` (or nothing; then name the `key`) for the real cost. `measured` False keeps the number out of the
        key's largest call."""
        usd = float(usd)
        with self._lock:
            self._close(hold)
            key = hold.key if hold is not None else key
            self.spent += usd
            if key is not None:
                self.by_key[key] = round(self.by_key.get(key, 0.0) + usd, 6)
                if measured:
                    self.max_call[key] = max(self.max_call.get(key, 0.0), usd)

    def settle_projected(self, hold: Hold):
        self.settle(hold, round(hold.projected, 6), measured=False)

    def release(self, hold: Hold | None):
        self.settle(hold, 0.0, measured=False)
