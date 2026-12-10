"""Two small engine clients (stdlib urllib) and the cost meter. A deliberate copy: this app deploys alone and does not import
`aivis`. Every number below is copied from ai-visibility-check/engine/aivis/config.py; tests/test_livescan.py fails if they drift.
Keys are passed in by the caller (read from env on every scan) and never appear in an exception, log or return value."""
import json, threading, urllib.error, urllib.parse, urllib.request

DEFAULT_MODELS = {"gemini": "gemini-4-hydrogen", "claude": "claude-sonnet-5-5"}       # config.DEFAULT_MODELS
RATES = {"gemini": {"in": 1.50, "out": 7.50, "search": 14.00},                          # config.RATES: USD per 1M in, 1M out, 1,000 searches
         "claude": {"in": 2.00, "out": 10.00, "search": 10.00}}
CALL_ESTIMATE = {"gemini": 0.0183, "claude": 0.058}   # gemini: config.GEMINI_MEMORY_COST_PER_CALL; claude: measured 0.0511 plus the r3 token raise
CLAUDE_MAX_TOKENS = 2048                              # config.CLAUDE_MAX_TOKENS
CLAUDE_RETRY_MAX_TOKENS = 4096
CLAUDE_WEB_SEARCH_MAX_USES = 2                        # config.CLAUDE_WEB_SEARCH_MAX_USES
GEMINI_THINKING = "medium"                            # config.DEFAULT_GEMINI_THINKING
CALL_TIMEOUT_S = 25
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
CLAUDE_URL = "https://api.anthropic.com/v1/messages"


class EngineError(Exception):
    """Only a short code and the engine name, e.g. "claude:http_500". Never a header, key, URL query or body."""


def usage_cost(engine, in_tokens, out_tokens, searches):
    r = RATES[engine]
    return round(in_tokens * r["in"] / 1e6 + out_tokens * r["out"] / 1e6 + searches * r["search"] / 1000, 6)


class Meter:
    """One scan's spend. allow() RESERVES the projected cost of a call under the lock, so two engine threads cannot both pass
    the check and overshoot by two calls; settle() swaps the reservation for the real cost (0 when the vendor refused the call)."""
    def __init__(self, ceiling):
        self.ceiling = float(ceiling)
        self.spent = 0.0
        self.max_call = {}
        self._hold = {}
        self._lock = threading.Lock()

    def projected(self, engine):
        return max(self.max_call.get(engine, 0.0), CALL_ESTIMATE[engine])

    def allow(self, engine):
        with self._lock:
            others = sum(v for e, v in self._hold.items() if e != engine)
            p = self.projected(engine)
            if self.spent + others + p > self.ceiling + 1e-9:
                return False
            self._hold[engine] = p
            return True

    def settle(self, engine, usd, measured):
        with self._lock:
            self._hold.pop(engine, None)
            self.spent += usd
            if measured:
                self.max_call[engine] = max(self.max_call.get(engine, 0.0), usd)

    def release(self, engine):
        self.settle(engine, 0.0, False)


def _count(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else None


class _Client:
    engine = ""

    def __init__(self, key, model, meter, opener=None, left=None):
        self._key, self.model, self.meter = key, model, meter
        self.opener = opener or urllib.request.urlopen
        self.left = left or (lambda: None)           # seconds left in the whole scan, or None

    def _call(self, url, headers, body, reserved=False):
        """POST once; returns the parsed JSON object. The call's cost is settled by the caller from the usage, except on failure."""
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
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
            resp = self.opener(req, timeout=timeout)
            try:
                raw = resp.read()
            finally:
                close = getattr(resp, "close", None)
                if close:
                    close()
        except urllib.error.HTTPError as ex:
            self.meter.settle(e, 0.0 if 400 <= ex.code < 500 else est, False)      # a refusal is free; a 5xx may have been billed
            raise EngineError(f"{e}:http_{ex.code}") from None
        except Exception:                                                           # timeout, connection error, anything else
            self.meter.settle(e, est, False)
            raise EngineError(f"{e}:network") from None
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, TypeError):
            self.meter.settle(e, est, False)
            raise EngineError(f"{e}:unparseable") from None
        return data


class GeminiMemory(_Client):
    """Gemini from its own knowledge: NO tools key, ever (grounded results may not be stored)."""
    engine = "gemini"

    def ask(self, prompt):
        url = GEMINI_URL.format(model=urllib.parse.quote(self.model or DEFAULT_MODELS["gemini"], safe=""))
        body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"thinkingConfig": {"thinkingLevel": GEMINI_THINKING}}}
        data = self._call(url, {"x-goog-api-key": self._key, "content-type": "application/json"}, body)
        text, grounded, usd, measured = "", False, CALL_ESTIMATE["gemini"], False
        try:
            cand = (data.get("candidates") or [{}])[0]
            text = "".join(p["text"] for p in (cand.get("content") or {}).get("parts") or [] if isinstance(p.get("text"), str) and not p.get("thought"))
            g = cand.get("groundingMetadata") or data.get("groundingMetadata") or {}
            grounded = bool(g.get("groundingChunks") or g.get("webSearchQueries"))
            um = data.get("usageMetadata") or {}
            tin, tout = _count(um.get("promptTokenCount")), _count(um.get("candidatesTokenCount"))
            if tin is not None and tout is not None:
                usd, measured = usage_cost("gemini", tin, tout + (_count(um.get("thoughtsTokenCount")) or 0), 0), True
        except (AttributeError, TypeError, KeyError, IndexError):
            text = ""
        self.meter.settle("gemini", usd, measured)          # a discarded grounded answer still cost money
        if grounded:
            raise EngineError("gemini:grounding_unexpected")
        return text


class ClaudeSearch(_Client):
    """Claude with web search (at most 2 searches a call). One retry with a bigger budget when the answer ran out of tokens."""
    engine = "claude"

    def _once(self, prompt, max_tokens, reserved=False):
        body = {"model": self.model or DEFAULT_MODELS["claude"], "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}],
                "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": CLAUDE_WEB_SEARCH_MAX_USES}]}
        data = self._call(CLAUDE_URL, {"x-api-key": self._key, "anthropic-version": "2023-06-01", "content-type": "application/json"}, body, reserved)
        text, stop, usd, measured = "", None, CALL_ESTIMATE["claude"], False
        try:
            text = "".join(b["text"] for b in data.get("content") or [] if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str))
            stop = data.get("stop_reason")
            u = data.get("usage") or {}
            tin, tout = _count(u.get("input_tokens")), _count(u.get("output_tokens"))
            if tin is not None and tout is not None:
                usd, measured = usage_cost("claude", tin, tout, _count((u.get("server_tool_use") or {}).get("web_search_requests")) or 0), True
        except (AttributeError, TypeError, KeyError):
            text = ""
        self.meter.settle("claude", usd, measured)
        return text, stop

    def ask(self, prompt):
        text, stop = self._once(prompt, CLAUDE_MAX_TOKENS)
        if text.strip() or stop not in ("max_tokens", None) or not self.meter.allow("claude"):
            return text
        return self._once(prompt, CLAUDE_RETRY_MAX_TOKENS, reserved=True)[0]
