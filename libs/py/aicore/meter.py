"""A thread-safe spend meter with reservations: the rules fixed in AVC on 12 Dec 2026 (BudgetGuard in
ai-visibility-check/engine/aivis/providers/base.py).

Money is held as whole micro-dollars (1 USD = 1_000_000): sums are exact and a cap comparison at the boundary is exact (spent +
held + next == ceiling is allowed, one micro more is refused). Dollar floats are accepted and shown at the edge only
(`micros()` rounds a USD number to the nearest micro; `usd()` turns micros back into USD).

  hold = meter.reserve(key)          BEFORE a call: refuses (BudgetExceeded) when spent + other holds + projected would pass
                                     the ceiling. projected = max(largest measured call of that key, its estimate), or the
                                     `projected` you pass.
  meter.settle(hold, usd)            AFTER a call: swap the hold for the measured cost; it raises the key's largest call.
  meter.settle_projected(hold)       when the outcome is unknown (a timeout after the request was sent, an unreadable reply,
                                     usage missing): count the hold's projected cost, unmeasured, so the cap still holds.
  meter.check(key)                   reserve() without keeping the hold (a caller that settles by key, no concurrency).
  meter.release(hold)                the call was never sent, or the vendor refused it (a 4xx): counts 0.
Every USD number the meter shows (`spent`, `ceiling`, `max_call`, `by_key`, `estimates`, `Hold.projected`) is a float view of
the micros kept in `spent_micros`, `ceiling_micros`, `max_call_micros`, `by_key_micros`, `estimates_micros`.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from decimal import Decimal

MICROS = 1_000_000


def micros(usd) -> int:
    """USD (a number or a decimal string) -> whole micro-dollars, rounded half up at the 6th decimal. Reads the number's own
    decimal form (0.0183 is 18300, not 18299.999...)."""
    return int((Decimal(repr(float(usd))) * MICROS).to_integral_value(rounding="ROUND_HALF_UP"))


def usd(m: int) -> float:
    """Micro-dollars -> USD float (at most 6 decimals, so it prints short)."""
    return m / MICROS


class BudgetExceeded(Exception):
    """Raised by reserve(): the next call could pass the ceiling, so it is not made."""

    def __init__(self, key: str, spent: float, ceiling: float, projected: float):
        super().__init__(f"{key}: ceiling ${ceiling:.2f} would be passed by the next call (spent ${spent:.4f}, next ~${projected:.4f})")
        self.key, self.spent, self.ceiling, self.projected = key, spent, ceiling, projected


@dataclass
class Hold:
    key: str
    projected_micros: int
    open: bool = True

    @property
    def projected(self) -> float:
        return usd(self.projected_micros)


class SpendMeter:
    def __init__(self, ceiling: float, estimates: dict | None = None):
        self.ceiling_micros = micros(ceiling)
        self.estimates_micros = {k: micros(v) for k, v in (estimates or {}).items()}   # key -> per call, used until measured
        self.spent_micros = 0               # settled spend only
        self.max_call_micros: dict = {}     # key -> largest measured cost of one call
        self.by_key_micros: dict = {}       # key -> settled spend
        self._holds: list = []
        self._lock = threading.Lock()

    # -- USD views (the edge) ---------------------------------------------------------------------
    ceiling = property(lambda self: usd(self.ceiling_micros))
    spent = property(lambda self: usd(self.spent_micros))
    max_call = property(lambda self: {k: usd(v) for k, v in self.max_call_micros.items()})
    by_key = property(lambda self: {k: usd(v) for k, v in self.by_key_micros.items()})
    estimates = property(lambda self: {k: usd(v) for k, v in self.estimates_micros.items()})

    def set_estimate(self, key: str, value: float, replace: bool = False):
        """The per-call estimate of `key` (kept if one is already set, unless `replace`)."""
        if replace:
            self.estimates_micros[key] = micros(value)
        else:
            self.estimates_micros.setdefault(key, micros(value))

    def projected_micros(self, key: str) -> int:
        return max(self.max_call_micros.get(key, 0), self.estimates_micros.get(key, 0))

    def projected(self, key: str) -> float:
        return usd(self.projected_micros(key))

    def held_micros(self) -> int:
        with self._lock:
            return sum(h.projected_micros for h in self._holds)

    def held(self) -> float:
        return usd(self.held_micros())

    def reserve(self, key: str, projected: float | None = None) -> Hold:
        with self._lock:
            p = self.projected_micros(key) if projected is None else max(micros(projected), 0)
            if self.spent_micros + sum(h.projected_micros for h in self._holds) + p > self.ceiling_micros:
                raise BudgetExceeded(key, self.spent, self.ceiling, usd(p))
            hold = Hold(key, p)
            self._holds.append(hold)
            return hold

    def check(self, key: str, projected: float | None = None) -> float:
        """Refuse like reserve() but hold nothing: for a product whose calls run one at a time and that settles itself.
        Returns the projected cost it checked."""
        hold = self.reserve(key, projected)
        with self._lock:
            self._close(hold)
        return hold.projected

    def _close(self, hold: Hold | None):
        if hold is not None and hold.open:
            hold.open = False
            self._holds.remove(hold)

    def settle_micros(self, hold: Hold | None, m: int, measured: bool = True, key: str | None = None):
        """Swap `hold` (or nothing; then name the `key`) for the real cost in micros. `measured` False keeps the number out
        of the key's largest call."""
        with self._lock:
            self._close(hold)
            key = hold.key if hold is not None else key
            self.spent_micros += m
            if key is not None:
                self.by_key_micros[key] = self.by_key_micros.get(key, 0) + m
                if measured:
                    self.max_call_micros[key] = max(self.max_call_micros.get(key, 0), m)

    def settle(self, hold: Hold | None, usd_: float, measured: bool = True, key: str | None = None):
        self.settle_micros(hold, micros(usd_), measured, key)

    def settle_projected(self, hold: Hold):
        self.settle_micros(hold, hold.projected_micros, measured=False)

    def refund(self, usd_: float):
        """Give back spend that was booked for a call that failed (never below zero). Touches no per-key number."""
        with self._lock:
            self.spent_micros = max(0, self.spent_micros - micros(usd_))

    def release(self, hold: Hold | None):
        self.settle_micros(hold, 0, measured=False)
