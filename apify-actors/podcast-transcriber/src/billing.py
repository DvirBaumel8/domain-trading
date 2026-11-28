"""The only place that charges. Event names only; prices live in Apify Console (spec §4.7)."""
from __future__ import annotations

import hashlib
from decimal import Decimal

from apify import Actor

AUDIO_MINUTE = "audio-minute"
SPEAKER_MINUTE = "speaker-minute"
SUMMARY = "summary"
PUBLISHER_TRANSCRIPT = "publisher-transcript"
EVENTS = (AUDIO_MINUTE, SPEAKER_MINUTE, SUMMARY, PUBLISHER_TRANSCRIPT)


def idempotency_key(episode_id: str, event: str) -> str:
    return hashlib.sha1(f"{episode_id}|{event}".encode()).hexdigest()


async def _apify_charge(event: str, count: int, key: str):
    return await Actor.charge(event, count=count, idempotency_key=key)


def _apify_limits():
    """(remaining max charge in USD, event prices), or None when the run has no pay-per-event pricing (no limit)."""
    try:
        cm = Actor.get_charging_manager()
        info = cm.get_pricing_info()
        if not info.is_pay_per_event or not info.per_event_prices:
            return None
        return Decimal(info.max_total_charge_usd) - Decimal(cm.calculate_total_charged_amount()), dict(info.per_event_prices)
    except Exception:  # noqa: BLE001 - no charging information (local run): no limit
        return None


class Billing:
    def __init__(self, charge_fn=_apify_charge, limits_fn=_apify_limits, log=print):
        self.charge_fn, self.limits_fn, self.log = charge_fn, limits_fn, log
        self.reserved_usd = Decimal(0)
        self.done: set[str] = set()
        self.stopped = False
        self.charged: list[tuple[str, int]] = []

    def cost(self, needs: dict[str, int], prices: dict) -> Decimal:
        """Combined price of the events in `needs`; an event with no price costs nothing."""
        return sum((Decimal(prices[e]) * n for e, n in needs.items() if n and prices.get(e) is not None), Decimal(0))

    def reserve(self, needs: dict[str, int]) -> bool:
        """Hold the combined USD cost of every event an episode can trigger, against the remaining max charge."""
        if self.stopped:
            return False
        lim = self.limits_fn()
        if lim is None:
            return True
        remaining, prices = lim
        c = self.cost(needs, prices)
        if c > remaining - self.reserved_usd:
            return False
        self.reserved_usd += c
        return True

    def release(self, needs: dict[str, int]) -> None:
        lim = self.limits_fn()
        if lim is not None:
            self.reserved_usd = max(Decimal(0), self.reserved_usd - self.cost(needs, lim[1]))

    def priced(self, event: str) -> bool:
        """False when the run has no pricing, or this event has no price: then nothing limits it."""
        lim = self.limits_fn()
        return lim is not None and lim[1].get(event) is not None

    async def charge(self, episode_id: str, event: str, count: int) -> bool:
        """Charge once per (episode, event). Returns False (and stops the run gracefully) when fewer were charged."""
        if event not in EVENTS:
            raise ValueError(event)
        if count <= 0:
            return True
        if self.stopped:
            return False
        key = idempotency_key(episode_id, event)
        if key in self.done:
            return True
        res = await self.charge_fn(event, count, key)
        self.done.add(key)
        got = getattr(res, "charged_count", count) if res is not None else count
        self.charged.append((event, got))
        if got < count and self.priced(event):
            self.log(f"charge limit reached: {event} {got} of {count}; stopping")
            self.stopped = True
            return False
        return True
