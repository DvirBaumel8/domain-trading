"""Provider interface. A provider answers one customer prompt."""
from dataclasses import dataclass, field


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
    """Hard stop on spend: the one meter. `spent` is MEASURED spend only (settle); `reserve` refuses a call
    before it is made when spent + the engine's projected cost would pass the cap.
    charge/refund are the older estimate-based pair, kept for callers that still use them."""

    def __init__(self, max_usd: float, estimates: dict = None):
        self.max_usd = float(max_usd)
        self.spent = 0.0
        self.estimates = dict(estimates or {})   # engine -> USD per call (used until a call was measured)
        self.max_call = {}                       # engine -> largest measured cost of one call so far
        self.by_engine = {}                      # engine -> measured spend

    def set_estimate(self, engine: str, usd: float):
        self.estimates.setdefault(engine, float(usd))

    def projected(self, engine: str) -> float:
        return max(self.max_call.get(engine, 0.0), self.estimates.get(engine, 0.0))

    def reserve(self, engine: str):
        nxt = self.projected(engine)
        if self.spent + nxt > self.max_usd + 1e-9:
            err = ProviderError(f"{engine}: spend cap ${self.max_usd:.2f} would be passed by the next call "
                                f"(spent ${self.spent:.4f}, next ~${nxt:.4f}); not called",
                                reason="spend_cap", permanent=True)
            err.details = {"spent": round(self.spent, 6), "cap": self.max_usd, "next": round(nxt, 6)}
            raise err

    def settle(self, engine: str, usd: float, measured: bool = True):
        """Add the cost of a finished call. A failed call is never settled."""
        usd = float(usd)
        self.spent += usd
        self.by_engine[engine] = round(self.by_engine.get(engine, 0.0) + usd, 6)
        if measured:
            self.max_call[engine] = max(self.max_call.get(engine, 0.0), usd)

    def charge(self, usd: float):
        if self.spent + usd > self.max_usd + 1e-9:
            raise ProviderError(f"budget cap ${self.max_usd:.2f} would be exceeded "
                                f"(spent ${self.spent:.4f}, next ${usd:.4f})")
        self.spent += usd

    def refund(self, usd: float):
        """Give back a charge for a call that failed."""
        self.spent = max(0.0, self.spent - usd)
