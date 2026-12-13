"""Provider interface. A provider answers one customer prompt."""
from dataclasses import dataclass, field

from aicore import meter as _meter
from aicore.meter import micros


class ProviderError(RuntimeError):
    """A question could not be answered. `reason` is a short code (never user text or a response body)."""

    def __init__(self, message="", reason="error", category=None, permanent=False):
        super().__init__(message)
        self.reason = reason
        self.category = category or reason     # family, e.g. http_error for http_403
        self.permanent = permanent             # no retry would help (counts toward fail-fast)


@dataclass
class Answer:
    provider: str
    model: str
    prompt: str
    text: str
    citations: list = field(default_factory=list)   # URLs or site names
    mode: str = "unknown"      # 'web-search' | 'model-memory' | 'simulated'
    cost_usd: float = 0.0
    run: int = 0
    usage: dict = field(default_factory=dict)   # real vendor usage: input_tokens, output_tokens, searches, cost_usd
    live: dict = field(default_factory=dict)    # live-display only (Suggestions HTML, citation links); never stored


class Provider:
    name = "base"
    mode = "unknown"
    paid = False
    est_cost_per_call = 0.0

    def ask(self, prompt: str, city: str = "", run: int = 0) -> Answer:  # pragma: no cover
        raise NotImplementedError


class BudgetGuard:
    """Hard stop on spend: AVC's face of aicore's SpendMeter (libs/py/aicore/meter.py), the one meter. `spent` is MEASURED spend
    only (settle); `reserve` refuses a call before it is made when spent + the engine's projected cost would pass the cap.
    Holds are not kept: an order asks, calls and settles per call (the dollar numbers are USD floats at this edge)."""

    def __init__(self, max_usd: float, estimates: dict = None):
        self._m = _meter.SpendMeter(max_usd, estimates)

    max_usd = property(lambda self: self._m.ceiling)
    spent = property(lambda self: self._m.spent)
    estimates = property(lambda self: self._m.estimates)     # engine -> USD per call (used until a call was measured)
    max_call = property(lambda self: self._m.max_call)       # engine -> largest measured cost of one call so far
    by_engine = property(lambda self: self._m.by_key)        # engine -> measured spend

    def set_estimate(self, engine: str, usd: float, replace: bool = False):
        self._m.set_estimate(engine, usd, replace)

    def projected(self, engine: str) -> float:
        return self._m.projected(engine)

    def projected_micros(self, engine: str) -> int:
        return self._m.projected_micros(engine)

    spent_micros = property(lambda self: self._m.spent_micros)
    max_micros = property(lambda self: self._m.ceiling_micros)
    room_micros = property(lambda self: self._m.ceiling_micros - self._m.spent_micros)      # what the cap still allows

    def reserve(self, engine: str):
        try:
            self._m.check(engine)
        except _meter.BudgetExceeded as e:
            err = ProviderError(f"{engine}: spend cap ${e.ceiling:.2f} would be passed by the next call "
                                f"(spent ${e.spent:.4f}, next ~${e.projected:.4f}); not called",
                                reason="spend_cap", permanent=True)
            err.details = {"spent": round(e.spent, 6), "cap": e.ceiling, "next": round(e.projected, 6)}
            raise err from None

    def settle(self, engine: str, usd: float, measured: bool = True):
        """Add the cost of a finished call. A failed call is never settled."""
        self._m.settle(None, usd, measured, key=engine)

    def charge(self, usd: float):
        if self._m.spent_micros + micros(usd) > self._m.ceiling_micros:
            raise ProviderError(f"budget cap ${self.max_usd:.2f} would be exceeded "
                                f"(spent ${self.spent:.4f}, next ${usd:.4f})")
        self._m.settle(None, usd, False)

    def refund(self, usd: float):
        """Give back a charge for a call that failed."""
        self._m.refund(usd)
