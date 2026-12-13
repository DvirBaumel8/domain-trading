"""Monthly spend counters and hard caps for the free check (per provider).

One small record per provider per calendar month (UTC): counts and estimated USD only, plus a flag that the
cap alert went out. Never keys, prompts, answers, Suggestions, citations or names.

Spend is held in memory under a lock (race-safe across server threads) and written once per check by
`flush()` through the injected `save` callback. A crash can lose at most the checks in flight.
`try_reserve` is the only way to start a provider call: it refuses (cap_reached) when the estimated remaining
budget cannot cover the conservative cost. Nothing here bypasses for a test token.

Daily limits (UTC calendar day, same clock as the monthly counters) sit on top of the monthly caps: a per-provider
USD slice (monthly cap / days in the month, or AVC_FREE_DAILY_CAP_USD as a global ceiling over both providers) and a
maximum number of free-run checks (AVC_FREE_DAILY_MAX_CHECKS). One small record per day: check count, estimated USD
per provider and an alert flag. Never keys, prompts, answers, Suggestions, citations or names.

Money is held in whole micro-dollars (1 USD = 1_000_000) in memory, so sums and cap comparisons are exact; the stored
records, the alert hooks and every number this class takes or returns stay in USD (`spent_usd`), converted at the edge.
"""
import calendar
import datetime as _dt
import json
import os
import threading
import time

import opslog
from aicore.meter import micros, usd as _usd

from . import free_config as fc


def month_key(ts: float) -> str:
    return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc).strftime("%Y-%m")


def day_key(ts: float) -> str:
    return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc).strftime("%Y-%m-%d")


def days_in_month(ts: float) -> int:
    d = _dt.datetime.fromtimestamp(ts, _dt.timezone.utc)
    return calendar.monthrange(d.year, d.month)[1]


def _month_out(rec) -> dict:
    """The stored record of one provider and month: the same fields as always, money in USD."""
    return {("spent_usd" if k == "spent_micros" else k): (_usd(v) if k == "spent_micros" else v) for k, v in rec.items()}


def _day_out(rec) -> dict:
    return {("spent_usd" if k == "spent_micros" else k): ({p: _usd(m) for p, m in v.items()} if k == "spent_micros" else v)
            for k, v in rec.items()}


class CapLedger:
    def __init__(self, caps=None, clock=None, load=None, save=None, on_cap=None,
                 load_day=None, save_day=None, on_daily=None, daily_caps=None, daily_global=None, daily_max=None):
        self.caps = dict(caps or fc.CAP_USD)                  # USD
        self._caps_m = {p: micros(v) for p, v in self.caps.items()}
        self._load_day, self._save_day, self._on_daily = load_day, save_day, on_daily
        self._daily_caps, self._daily_global, self._daily_max = daily_caps, daily_global, daily_max
        self._days = {}         # day -> record
        self._dirty_days = set()
        self._clock = clock or time.time
        self._load, self._save, self._on_cap = load, save, on_cap
        self._lock = threading.RLock()
        self._rec = {}          # (provider, month) -> record
        self._dirty = set()

    # -- records ---------------------------------------------------------------------------------
    def month(self) -> str:
        return month_key(self._clock())

    def _get(self, provider, month):
        key = (provider, month)
        if key not in self._rec:
            rec = None
            unreadable = False
            if self._load:
                try:
                    rec = self._load(provider, month)
                except Exception as e:      # an unreadable counter must never stop the check or leak anything
                    opslog.log("free_cap_load_failed", "error", error=type(e).__name__, message="free cap load failed: " + type(e).__name__)
                    unreadable = True
            base = {"provider": provider, "month": month, "calls": 0, "searches": 0,
                    "input_tokens": 0, "output_tokens": 0, "spent_micros": 0, "alerted": False}
            if isinstance(rec, dict):
                for k in base:
                    if k == "spent_micros":
                        v = rec.get("spent_usd")
                        if type(v) in (float, int):
                            base[k] = micros(v)
                    elif k in rec and type(rec[k]) in (type(base[k]), int, float):
                        base[k] = rec[k]
            if unreadable:      # fail closed: look capped, alerted, never cached and never written back
                base["spent_micros"], base["alerted"] = self._caps_m.get(provider, 0) + 1_000_000, True
                return base
            self._rec[key] = base
        return self._rec[key]

    def spent_micros(self, provider) -> int:
        with self._lock:
            return self._get(provider, self.month())["spent_micros"]

    def spent(self, provider) -> float:
        return _usd(self.spent_micros(provider))

    def remaining(self, provider) -> float:
        return _usd(self._caps_m[provider] - self.spent_micros(provider))

    # -- spending --------------------------------------------------------------------------------
    def can_afford(self, provider, usd) -> bool:
        return self._caps_m[provider] - self.spent_micros(provider) >= micros(usd)

    def try_reserve(self, provider, usd) -> bool:
        """Hold `usd` for one call. False means a cap refused it (see reserve_reason)."""
        return self.reserve_reason(provider, usd) is None

    def reserve_reason(self, provider, usd):
        """Hold `usd` for one call. None = held; else 'cap_reached' (monthly; the first refusal of the month
        fires the alert) or 'daily_cap_reached'."""
        fire = None
        um = micros(usd)
        with self._lock:
            m = self.month()
            rec = self._get(provider, m)
            if rec["spent_micros"] + um <= self._caps_m[provider]:
                if not self._daily_room(provider, um):
                    self._daily_refused(provider)
                    return "daily_cap_reached"
                rec["spent_micros"] += um
                self._dirty.add((provider, m))
                self._daily_add(provider, um)
                return None
            if not rec["alerted"]:
                rec["alerted"] = True
                self._dirty.add((provider, m))
                fire = (provider, m, _usd(rec["spent_micros"]), self.caps[provider])
        if fire:
            self.refused(*fire)
        return "cap_reached"

    def refuse_check(self, provider) -> None:
        """A whole check was refused up front for this provider; first time in a month it alerts."""
        fire = None
        with self._lock:
            m = self.month()
            rec = self._get(provider, m)
            if not rec["alerted"]:
                rec["alerted"] = True
                self._dirty.add((provider, m))
                fire = (provider, m, _usd(rec["spent_micros"]), self.caps[provider])
        if fire:
            self.refused(*fire)

    def refused(self, provider, month, spent, cap):
        opslog.alert("free_cap_reached", f"free_cap provider={provider} reason=cap_reached spent_usd={spent:.4f} cap_usd={cap:.2f} month={month}",
                     provider=provider, month=month, spent_usd=round(spent, 4), cap_usd=cap)
        if self._on_cap:
            try:
                self._on_cap(provider, month, spent, cap)
            except Exception as e:
                opslog.log("free_cap_alert_failed", "error", error=type(e).__name__, message="free cap alert failed: " + type(e).__name__)

    def settle(self, provider, reserved, actual, calls=1, searches=0, input_tokens=0, output_tokens=0):
        """Replace the reservation with the estimated real cost (actual=None keeps the reservation)."""
        with self._lock:
            m = self.month()
            rec = self._get(provider, m)
            if actual is not None:
                rec["spent_micros"] = max(0, rec["spent_micros"] - micros(reserved) + micros(actual))
            rec["calls"] += calls
            rec["searches"] += searches
            rec["input_tokens"] += input_tokens
            rec["output_tokens"] += output_tokens
            self._dirty.add((provider, m))
            if actual is not None:
                self._daily_add(provider, micros(actual) - micros(reserved))

    def release(self, provider, reserved):
        """The call never reached the vendor (or was refused): give the reservation back."""
        with self._lock:
            m = self.month()
            rec = self._get(provider, m)
            rec["spent_micros"] = max(0, rec["spent_micros"] - micros(reserved))
            self._dirty.add((provider, m))
            self._daily_add(provider, -micros(reserved))

    # -- daily limits ----------------------------------------------------------------------------
    def day(self) -> str:
        return day_key(self._clock())

    def _day_rec(self):
        d = self.day()
        if d not in self._days:
            rec = None
            unreadable = False
            if self._load_day:
                try:
                    rec = self._load_day(d)
                except Exception as e:
                    opslog.log("free_daily_load_failed", "error", error=type(e).__name__, message="free daily load failed: " + type(e).__name__)
                    unreadable = True
            base = {"day": d, "checks": 0, "spent_micros": {p: 0 for p in self.caps}, "alerted": False}
            if isinstance(rec, dict):
                if type(rec.get("checks")) is int and rec["checks"] >= 0:
                    base["checks"] = rec["checks"]
                if isinstance(rec.get("spent_usd"), dict):
                    for p in base["spent_micros"]:
                        v = rec["spent_usd"].get(p)
                        if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0:
                            base["spent_micros"][p] = micros(v)
                base["alerted"] = bool(rec.get("alerted"))
            if unreadable:      # fail closed: no slots, no money today; never cached, never written back
                return {"day": d, "checks": 10 ** 9, "spent_micros": {p: 10 ** 15 for p in self.caps}, "alerted": True}
            self._days[d] = base
        return self._days[d]

    def daily_cap(self, provider) -> float:
        if self._daily_caps is not None:
            return self._daily_caps[provider]
        return self.caps[provider] / days_in_month(self._clock())

    def daily_global(self):
        return self._daily_global if self._daily_global is not None else fc.daily_global_cap_usd()

    def daily_max(self) -> int:
        return self._daily_max if self._daily_max is not None else fc.daily_max_checks()

    def _daily_room(self, provider, um) -> bool:
        """Would `um` micros more fit today? The per-provider slice is the monthly cap / days in the month: compared
        without dividing (spent * days <= monthly cap), so the boundary is exact."""
        rec = self._day_rec()
        spent = rec["spent_micros"]
        total = spent.get(provider, 0) + um
        if self._daily_caps is not None:
            if total > micros(self._daily_caps[provider]):
                return False
        elif total * days_in_month(self._clock()) > self._caps_m[provider]:
            return False
        g = self.daily_global()
        return g is None or sum(spent.values()) + um <= micros(g)

    def _daily_add(self, provider, um):
        rec = self._day_rec()
        rec["spent_micros"][provider] = max(0, rec["spent_micros"].get(provider, 0) + um)
        self._dirty_days.add(rec["day"])

    def daily_room(self, provider, usd) -> bool:
        """Peek: would one call of `usd` fit in today's USD limits?"""
        with self._lock:
            return self._daily_room(provider, micros(usd))

    def daily_checks_full(self) -> bool:
        """Peek: today's check slots are used up."""
        with self._lock:
            return self._day_rec()["checks"] >= self.daily_max()

    def claim_check(self) -> bool:
        """Take one of today's free-run slots. False = the daily limit is reached (logged)."""
        with self._lock:
            rec = self._day_rec()
            if rec["checks"] >= self.daily_max():
                refused = True
            else:
                refused = False
                rec["checks"] += 1
                self._dirty_days.add(rec["day"])
        if refused:
            self.daily_refused("max_checks")
        return not refused

    def release_check(self):
        """The check never reached a vendor: give its slot back."""
        with self._lock:
            rec = self._day_rec()
            rec["checks"] = max(0, rec["checks"] - 1)
            self._dirty_days.add(rec["day"])

    def _daily_refused(self, what):
        self.daily_refused(what)

    def daily_refused(self, what):
        """Structured log line (and the once-a-day alert hook) when a daily limit refuses a check."""
        with self._lock:
            rec = self._day_rec()
            first = not rec["alerted"]
            rec["alerted"] = True
            self._dirty_days.add(rec["day"])
            day, checks = rec["day"], rec["checks"]
            spent = round(_usd(sum(rec["spent_micros"].values())), 4)
        opslog.alert("free_daily_cap_reached", f"free_cap reason=daily_cap_reached limit={what} checks={checks} spent_usd={spent:.4f} day={day}",
                     limit=what, checks=checks, spent_usd=spent, day=day)
        if first and self._on_daily:
            try:
                self._on_daily(day, checks, spent)
            except Exception as e:
                opslog.log("free_daily_alert_failed", "error", error=type(e).__name__, message="free daily alert failed: " + type(e).__name__)

    # -- persistence -----------------------------------------------------------------------------
    def flush(self):
        """Write the changed records, once per check. Never raises."""
        with self._lock:
            todo = [(k, dict(self._rec[k])) for k in sorted(self._dirty) if k in self._rec]
            self._dirty.clear()
            days = [(d, _day_out(self._days[d])) for d in sorted(self._dirty_days) if d in self._days]
            self._dirty_days.clear()
        for (provider, m), rec in todo:
            if self._save:
                try:
                    if self._load:      # never lower what is stored (another process may have added to it)
                        try:
                            stored = self._load(provider, m)
                        except Exception:       # cannot compare: keep the record for the next flush, write nothing
                            with self._lock:
                                self._dirty.add((provider, m))
                            raise
                        if isinstance(stored, dict):
                            for f in ("calls", "searches", "input_tokens", "output_tokens"):
                                v = stored.get(f)
                                if isinstance(v, (int, float)) and not isinstance(v, bool) and v > rec[f]:
                                    rec[f] = v
                            v = stored.get("spent_usd")
                            if isinstance(v, (int, float)) and not isinstance(v, bool) and micros(v) > rec["spent_micros"]:
                                rec["spent_micros"] = micros(v)
                            rec["alerted"] = bool(rec["alerted"] or stored.get("alerted"))
                    self._save(provider, m, _month_out(rec))
                except Exception as e:
                    opslog.log("free_cap_save_failed", "error", error=type(e).__name__, message="free cap save failed: " + type(e).__name__)
        for d, rec in days:
            if self._save_day:
                try:
                    self._save_day(d, rec)
                except Exception as e:
                    opslog.log("free_daily_save_failed", "error", error=type(e).__name__, message="free daily save failed: " + type(e).__name__)


class LocalFileStore:
    """Default persistence for the CLI and tests: one JSON file per provider and month."""
    def __init__(self, folder):
        self.folder = folder

    def _path(self, provider, month):
        return os.path.join(self.folder, f"{provider}-{month}.json")

    def load(self, provider, month):
        try:
            with open(self._path(provider, month), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def load_day(self, day):
        try:
            with open(os.path.join(self.folder, f"daily-{day}.json"), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def save_day(self, day, rec):
        os.makedirs(self.folder, exist_ok=True)
        path = os.path.join(self.folder, f"daily-{day}.json")
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(rec, f)
        os.replace(path + ".tmp", path)

    def save(self, provider, month, rec):
        os.makedirs(self.folder, exist_ok=True)
        tmp = self._path(provider, month) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(rec, f)
        os.replace(tmp, self._path(provider, month))


# The process-wide ledger. The server installs persistence and the alert hook at start-up; tests replace it.
LEDGER = CapLedger()


def install(ledger):
    global LEDGER
    LEDGER = ledger
    return ledger
