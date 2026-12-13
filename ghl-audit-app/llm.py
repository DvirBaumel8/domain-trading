"""Two small engine clients and the cost meter, on the shared `aicore` library (requests, answers, prices and spend rules live
there; this file keeps the engine choice, the caps and the audit's own error codes). A deliberate copy of the engine's numbers:
ai-visibility-check/engine/aivis/config.py; tests/test_livescan.py fails if they drift.
Keys are passed in by the caller (read from env on every scan) and never appear in an exception, log or return value."""
import threading

import _libpath  # noqa: F401  (puts libs/py on sys.path)
from aicore import client as ai, meter as ai_meter

DEFAULT_MODELS = {"gemini": "gemini-4-hydrogen", "claude": "claude-sonnet-5-5"}       # config.DEFAULT_MODELS
PROVIDER = {"gemini": "gemini", "claude": "anthropic"}                                   # engine name here -> aicore provider
RATES = {e: {k: ai.rates(PROVIDER[e], m)[k] for k in ("in", "out", "search")} for e, m in DEFAULT_MODELS.items()}   # USD per 1M in, 1M out, 1,000 searches (aicore/models.json)
CALL_ESTIMATE = {"gemini": 0.0183, "claude": 0.058}   # gemini: config.GEMINI_MEMORY_COST_PER_CALL; claude: measured 0.0511 plus the r3 token raise
CLAUDE_MAX_TOKENS = 2048                              # config.CLAUDE_MAX_TOKENS
CLAUDE_RETRY_MAX_TOKENS = 4096
CLAUDE_WEB_SEARCH_MAX_USES = 2                        # config.CLAUDE_WEB_SEARCH_MAX_USES
GEMINI_THINKING = "medium"                            # config.DEFAULT_GEMINI_THINKING
CALL_TIMEOUT_S = 25


class EngineError(Exception):
    """Only a short code and the engine name, e.g. "claude:http_500". Never a header, key, URL query or body."""


def usage_cost(engine, in_tokens, out_tokens, searches):
    return ai.cost(PROVIDER[engine], DEFAULT_MODELS[engine], ai.Usage(in_tokens, out_tokens, searches, True))


class Meter:
    """One scan's spend, per engine name, on aicore's SpendMeter. allow() RESERVES the projected cost of a call under the lock,
    so two engine threads cannot both pass the check and overshoot by two calls; settle() swaps the reservation for the real
    cost (0 when the vendor refused the call)."""
    def __init__(self, ceiling):
        self._m = ai_meter.SpendMeter(ceiling, CALL_ESTIMATE)
        self._hold = {}                       # engine -> its open Hold
        self._hold_lock = threading.Lock()

    ceiling = property(lambda self: self._m.ceiling)
    spent = property(lambda self: self._m.spent)
    max_call = property(lambda self: self._m.max_call)

    def projected(self, engine):
        return self._m.projected(engine)

    def allow(self, engine):
        with self._hold_lock:
            self._m.release(self._hold.pop(engine, None))      # a new call replaces the engine's old hold
            try:
                self._hold[engine] = self._m.reserve(engine)
            except ai_meter.BudgetExceeded:
                return False
            return True

    def settle(self, engine, usd, measured):
        with self._hold_lock:
            hold = self._hold.pop(engine, None)
        self._m.settle(hold, usd, measured, key=engine)

    def release(self, engine):
        self.settle(engine, 0.0, False)


class _Client:
    engine = ""

    def __init__(self, key, model, meter, opener=None, left=None):
        self._key, self.model, self.meter = key, model, meter
        self.opener = opener
        self.left = left or (lambda: None)           # seconds left in the whole scan, or None

    def _call(self, prompt, reserved=False, **kw):
        """One aicore call, no retries. Returns the Reply; its cost is settled by the caller from the usage, except on failure."""
        e, est = self.engine, CALL_ESTIMATE[self.engine]
        left = self.left()
        timeout = CALL_TIMEOUT_S if left is None else min(CALL_TIMEOUT_S, left)
        if timeout <= 0:
            if reserved:
                self.meter.release(e)
            raise EngineError(f"{e}:deadline")
        if not reserved and not self.meter.allow(e):
            raise EngineError(f"{e}:budget")
        try:
            return ai.ask(PROVIDER[e], self.model or DEFAULT_MODELS[e], prompt, key=self._key, opener=self.opener,
                          timeout=timeout, retries=0, **kw)
        except ai.UnknownModel:
            self.meter.release(e)                    # nothing was sent
            raise EngineError(f"{e}:unpriced_model") from None
        except ai.AiError as ex:
            free = ex.status is not None and 400 <= ex.status < 500          # a refusal is free; a 5xx may have been billed
            self.meter.settle(e, 0.0 if free else est, False)
            raise EngineError(f"{e}:{ex.code}") from None

    def _settle(self, reply):
        if reply.usage.measured and reply.cost is not None:
            self.meter.settle(self.engine, reply.cost, True)
        else:
            self.meter.settle(self.engine, CALL_ESTIMATE[self.engine], False)


class GeminiMemory(_Client):
    """Gemini from its own knowledge: NO tools key, ever (grounded results may not be stored)."""
    engine = "gemini"

    def ask(self, prompt):
        reply = self._call(prompt, thinking=GEMINI_THINKING)
        self._settle(reply)                                 # a discarded grounded answer still cost money
        if reply.grounded:
            raise EngineError("gemini:grounding_unexpected")
        return reply.text


class ClaudeSearch(_Client):
    """Claude with web search (at most 2 searches a call). One retry with a bigger budget when the answer ran out of tokens."""
    engine = "claude"

    def _once(self, prompt, max_tokens, reserved=False):
        reply = self._call(prompt, reserved, max_tokens=max_tokens, search={"max_uses": CLAUDE_WEB_SEARCH_MAX_USES})
        self._settle(reply)
        return reply.text, reply.stop_reason

    def ask(self, prompt):
        text, stop = self._once(prompt, CLAUDE_MAX_TOKENS)
        if text.strip() or stop not in ("max_tokens", None) or not self.meter.allow("claude"):
            return text
        return self._once(prompt, CLAUDE_RETRY_MAX_TOKENS, reserved=True)[0]
