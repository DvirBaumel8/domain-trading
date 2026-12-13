"""Per-plan daily compute breaker for the private RapidAPI tools (CR-rapidapi-free-tier-caps 12 Dec 2026).

Source of truth. Each private actor ships an identical copy as src/rapidapi_cu_breaker.py; a test keeps the
copies byte-for-byte equal. The relay (shared/rapidapi_relay.py) uses this file too.

Off unless RAPIDAPI_CU_BREAKER_ENABLED is '1'. Usage is an estimate in Apify compute units (GB-hours), kept per
UTC day and per plan ('free' or 'paid'), so free-tier abuse never blocks a paying caller or the public Store
actors (they never import this). When a plan's usage for today reaches its limit, gate() blocks before any
DNS or HTTP work, and the first block of the day per plan is flagged for one alert. The store is any object
with async get_value(key) and set_value(key, value), such as an Apify key-value store. Concurrent runs may
read the same total, so a limit can be passed by a few runs: it is a safety net, not a meter.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

ENABLED_ENV = 'RAPIDAPI_CU_BREAKER_ENABLED'
FREE_LIMIT_ENV = 'RAPIDAPI_FREE_DAILY_CU_LIMIT'
PAID_LIMIT_ENV = 'RAPIDAPI_PAID_DAILY_CU_LIMIT'
DEFAULT_FREE_LIMIT = 1.0
DEFAULT_PAID_LIMIT = 20.0
STORE_NAME = 'rapidapi-cu-breaker'
RECORD_KEY = 'BREAKER'
MESSAGE = 'Daily capacity reached for this plan'
CODE = 'daily_capacity'
PAID_TIERS = ('pro', 'ultra', 'mega')


def enabled(environ) -> bool:
    return (environ or {}).get(ENABLED_ENV) == '1'


def plan_of(tier) -> str:
    return 'paid' if isinstance(tier, str) and tier.strip().lower() in PAID_TIERS else 'free'


def limit_for(plan: str, environ) -> float:
    name, default = (PAID_LIMIT_ENV, DEFAULT_PAID_LIMIT) if plan == 'paid' else (FREE_LIMIT_ENV, DEFAULT_FREE_LIMIT)
    try:
        v = float((environ or {}).get(name, default))
    except (TypeError, ValueError):
        return default
    return v if v >= 0 else default


def day_key(now: datetime, plan: str) -> str:
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return f'{now.astimezone(timezone.utc):%Y-%m-%d}:{plan}'


def estimate_cu(seconds: float, memory_mb: int = 256) -> float:
    """Apify compute units: memory in GB times hours."""
    return max(0.0, float(seconds)) * memory_mb / 1024 / 3600


def _today(record, now: datetime) -> dict:
    """The stored record with only today's keys kept (older days drop off at UTC rollover)."""
    day = day_key(now, '')
    rec = record if isinstance(record, dict) else {}
    used = {k: float(v) for k, v in (rec.get('used') or {}).items() if str(k).startswith(day) and isinstance(v, (int, float))}
    alerted = [k for k in (rec.get('alerted') or []) if str(k).startswith(day)]
    return {'used': used, 'alerted': alerted}


async def gate(store, tier, environ, now: datetime) -> tuple[bool, bool]:
    """(blocked, first_alert). Never blocks when the breaker is off."""
    if not enabled(environ):
        return False, False
    plan = plan_of(tier)
    key = day_key(now, plan)
    rec = _today(await store.get_value(RECORD_KEY), now)
    if rec['used'].get(key, 0.0) < limit_for(plan, environ):
        return False, False
    first = key not in rec['alerted']
    if first:
        rec['alerted'].append(key)
        await store.set_value(RECORD_KEY, rec)
    return True, first


async def record(store, tier, cu: float, environ, now: datetime) -> float:
    """Add `cu` to today's total for the tier's plan; returns the new total (0 when off)."""
    if not enabled(environ):
        return 0.0
    key = day_key(now, plan_of(tier))
    rec = _today(await store.get_value(RECORD_KEY), now)
    rec['used'][key] = rec['used'].get(key, 0.0) + max(0.0, float(cu))
    await store.set_value(RECORD_KEY, rec)
    return rec['used'][key]


class RunMeter:
    """One actor run: blocked() before any work, finish() after it. Does nothing while the breaker is off."""

    def __init__(self, actor, tier, environ, clock=None):
        self.actor, self.tier, self.environ = actor, tier, environ
        self.clock = clock or time.monotonic
        self.store, self.started = None, None

    async def blocked(self, now: datetime) -> bool:
        if not enabled(self.environ):
            return False
        self.store = await self.actor.open_key_value_store(name=STORE_NAME)
        stop, first = await gate(self.store, self.tier, self.environ, now)
        if stop:
            if first:
                self.actor.log.warning(f'RAPIDAPI_BREAKER_ALERT {day_key(now, plan_of(self.tier))}')
            await self.actor.fail(status_message=MESSAGE)
            return True
        self.started = self.clock()
        return False

    async def finish(self, now: datetime) -> None:
        if self.store is not None and self.started is not None:
            await record(self.store, self.tier, estimate_cu(self.clock() - self.started), self.environ, now)
