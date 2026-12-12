"""Paid providers: DISABLED unless an API key is present AND the caller passes
allow_paid=True with a BudgetGuard. Model ids, thinking level and cost
estimates live in aivis/config.py (with dated source comments). Nothing here
has been run against the live APIs.
"""
import json
import http.client
import os
import socket
import urllib.error
import urllib.request

from .. import USER_AGENT

from .. import config
from .base import Answer, BudgetGuard, Provider, ProviderError

PAID_COST_PER_CALL = config.PAID_COST_PER_CALL


class _PaidBase(Provider):
    paid = True
    mode = "web-search"
    env_key = ""

    def __init__(self, budget: BudgetGuard = None, allow_paid: bool = False, model: str = "", opener=None):
        if not allow_paid:
            raise ProviderError(f"{self.name}: paid provider disabled (needs Dvir's yes + allow_paid=True)")
        if budget is None:
            raise ProviderError(f"{self.name}: a BudgetGuard is required")
        if not os.environ.get(self.env_key):
            raise ProviderError(f"{self.name}: env {self.env_key} not set")
        self.budget = budget
        self.model = model or config.model_for(self.name)
        self._open = opener or urllib.request.urlopen
        self.est_cost_per_call = config.cost_per_call(self.name)
        budget.set_estimate(self.name, self.est_cost_per_call)

    def _answer(self, prompt, text, cites, run, input_tokens, output_tokens, searches, shape=None):
        """Build the Answer with real usage from the vendor response (counts only, never headers/keys).
        shape: names of the response (stop reason, block types), never text."""
        usage = {"input_tokens": int(input_tokens or 0), "output_tokens": int(output_tokens or 0),
                 "searches": int(searches or 0)}
        usage.update({k: v for k, v in (shape or {}).items() if v not in (None, "", [])})
        if usage["input_tokens"] == 0 and usage["output_tokens"] == 0:
            # no usable usage: the cost cannot be measured; the guard counts the engine's largest call so the cap holds
            usage["cost_usd"] = round(self.budget.projected(self.name), 6)
            usage["measured"] = False
            self.budget.settle(self.name, usage["cost_usd"], measured=False)
        else:
            usage["cost_usd"] = config.usage_cost(self.name, usage["input_tokens"], usage["output_tokens"],
                                                  usage["searches"], self.model)
            usage["measured"] = True
            self.budget.settle(self.name, usage["cost_usd"], measured=True)
        return Answer(self.name, self.model, prompt, text, cites, self.mode, self.est_cost_per_call, run, usage)

    def _post(self, url, payload, headers):
        self.budget.reserve(self.name)       # refuses BEFORE the call when the next call could pass the cap
        req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"User-Agent": USER_AGENT, **headers}, method="POST")
        try:
            with self._open(req, timeout=90) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            # A vendor error answer (HTTPError) or a request that never left (refused, DNS) was not billed: nothing to
            # settle. A timeout, a reset or an unreadable 200 after the send may have been billed: count the projected cost.
            if _maybe_billed(e):
                self.budget.settle(self.name, round(self.budget.projected(self.name), 6), measured=False)
            code = getattr(e, "code", None)
            raise ProviderError(f"{self.name} call failed: {type(e).__name__}"
                                + (f" HTTP {code}" if isinstance(code, int) else "")) from None  # never echo headers


class OpenAIWebSearchProvider(_PaidBase):
    name, env_key = "openai", "OPENAI_API_KEY"

    def ask(self, prompt, city="", run=0):
        data = self._post("https://api.openai.com/v1/responses", {
            "model": self.model, "input": prompt,
            "tools": [{"type": "web_search", "user_location": {"type": "approximate", "country": "US", "city": city}}],
        }, {"Authorization": "Bearer " + os.environ[self.env_key], "Content-Type": "application/json"})
        text, cites, searches = "", [], 0
        for item in data.get("output", []):
            if item.get("type") == "web_search_call":
                searches += 1
            for c in item.get("content", []) or []:
                if c.get("type") == "output_text":
                    text += c.get("text", "")
                    cites += [a.get("url") for a in c.get("annotations", []) if a.get("url")]
        u = data.get("usage") or {}
        return self._answer(prompt, text, cites, run, u.get("input_tokens"), u.get("output_tokens"), searches,
                            {"finish_reason": _word(data.get("status"))})


class GeminiGroundedProvider(_PaidBase):
    name, env_key = "gemini", "GEMINI_API_KEY"

    def __init__(self, *a, mode=None, **k):
        # the mode is fixed at construction so the estimate, the label and the request agree for the whole order
        # mode=None: today's behaviour (AIVIS_GEMINI_MODE). mode="memory": pinned, whatever the env says (R1).
        if mode not in (None, "memory"):
            raise ProviderError("gemini: mode must be None or 'memory'")
        self.gemini_mode = config.gemini_mode() if mode is None else "memory"
        if self.gemini_mode == "memory":
            self.mode = "model-memory"
        super().__init__(*a, **k)
        if mode == "memory":
            self.est_cost_per_call = config._num("AIVIS_COST_GEMINI", config.GEMINI_MEMORY_COST_PER_CALL)
            self.budget.estimates[self.name] = self.est_cost_per_call

    def ask(self, prompt, city="", run=0):
        memory = self.gemini_mode == "memory"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        if not memory:
            body["tools"] = [{"google_search": {}}]
        body["generationConfig"] = {"thinkingConfig": {"thinkingLevel": config.gemini_thinking()}}
        data = self._post(url, body, {"x-goog-api-key": os.environ[self.env_key], "Content-Type": "application/json"})
        cand = (data.get("candidates") or [{}])[0]
        text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", []))
        meta = cand.get("groundingMetadata") or {}
        chunks = meta.get("groundingChunks", [])
        queries = meta.get("webSearchQueries", [])
        u = data.get("usageMetadata") or {}
        out_tok = (u.get("candidatesTokenCount") or 0) + (u.get("thoughtsTokenCount") or 0)   # thinking bills as output
        if memory:
            if chunks or queries:
                # safety net: grounded text is never returned or stored in memory mode. The call was billed: count it.
                self._settle_discarded(u, out_tok)
                raise ProviderError("gemini: the response carried grounding metadata in memory mode. Answer discarded.",
                                    reason="grounding_unexpected", permanent=True)
            return self._answer(prompt, text, [], run, u.get("promptTokenCount"), out_tok, 0,
                                {"finish_reason": _word(cand.get("finishReason"))})
        if not chunks and not queries:
            self._settle_discarded(u, out_tok)      # the call was billed even though the answer is thrown away
            raise ProviderError("gemini: Google Search grounding did not run (operator: the key is probably on the "
                                "free tier; use a paid AI Studio key). Answer discarded.",
                                reason="grounding_missing", permanent=True)
        cites = [c.get("web", {}).get("uri") for c in chunks if c.get("web")]
        return self._answer(prompt, text, cites, run, u.get("promptTokenCount"), out_tok, len(queries) or 1,
                            {"finish_reason": _word(cand.get("finishReason"))})

    def _settle_discarded(self, u, out_tok):
        """Count the measured cost of a billed answer that is thrown away (no search fee: none was ordered)."""
        in_tok = int(u.get("promptTokenCount") or 0)
        if in_tok == 0 and int(out_tok or 0) == 0:
            self.budget.settle(self.name, round(self.budget.projected(self.name), 6), measured=False)
        else:
            self.budget.settle(self.name, config.usage_cost(self.name, in_tok, int(out_tok or 0), 0, self.model), measured=True)


class ClaudeWebSearchProvider(_PaidBase):
    name, env_key = "claude", "ANTHROPIC_API_KEY"
    retry_budget = 0     # empty max_tokens answers this provider may ask again; run_order sets 10% of the planned answers

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.retries_used = 0

    def _call(self, prompt, max_tokens):
        data = self._post("https://api.anthropic.com/v1/messages", {
            "model": self.model, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}],
            "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": config.CLAUDE_WEB_SEARCH_MAX_USES}],
        }, {"x-api-key": os.environ[self.env_key], "anthropic-version": "2023-06-01",
            "content-type": "application/json"})
        text, cites, types = "", [], []
        for block in data.get("content", []):
            types.append(_word(block.get("type")))
            if block.get("type") == "text":
                text += block.get("text", "")
                cites += [c.get("url") for c in block.get("citations", []) or [] if c.get("url")]
        u = data.get("usage") or {}
        searches = (u.get("server_tool_use") or {}).get("web_search_requests", 0)
        shape = {"stop_reason": _word(data.get("stop_reason")), "block_types": types, "max_tokens": max_tokens}
        return text, cites, u, searches, shape

    def _may_retry(self, text, shape):
        """One more call only for an empty answer that stopped on max_tokens (or gave no stop reason), inside the retry
        budget, with cap room for two more calls."""
        if text.strip() or self.retries_used >= self.retry_budget:
            return False
        if shape.get("stop_reason") not in (None, "", "max_tokens"):
            return False
        return self.budget.max_usd - self.budget.spent >= 2 * self.budget.projected(self.name) - 1e-9

    def ask(self, prompt, city="", run=0):
        limit = config.claude_max_tokens()
        text, cites, u, searches, shape = self._call(prompt, limit)
        first = self._answer(prompt, text, cites, run, u.get("input_tokens"), u.get("output_tokens"), searches, shape)
        if not self._may_retry(text, shape):
            return first
        try:
            text2, cites2, u2, searches2, shape2 = self._call(prompt, min(2 * limit, config.CLAUDE_MAX_TOKENS_RANGE[1]))
        except ProviderError:       # the retry could not be made (cap, vendor): the first answer stands, its cost is settled
            return first
        self.retries_used += 1
        second = self._answer(prompt, text2, cites2, run, u2.get("input_tokens"), u2.get("output_tokens"), searches2, shape2)
        # one answer, both calls paid: totals are the sum, `prior` holds the first call's own numbers (usage_report lists both)
        prior = {k: v for k, v in first.usage.items() if k != "prior"}
        usage = dict(second.usage)
        for k in ("input_tokens", "output_tokens", "searches"):
            usage[k] = prior.get(k, 0) + second.usage.get(k, 0)
        usage["cost_usd"] = round(prior.get("cost_usd", 0.0) + second.usage.get("cost_usd", 0.0), 6)
        usage["measured"] = bool(prior.get("measured") and second.usage.get("measured"))
        usage["retry"] = True
        usage["prior"] = [prior]
        second.usage = usage
        return second


def _maybe_billed(e) -> bool:
    """True when the request was sent and the outcome is unknown, so the vendor may have billed it: a timeout, a reset or
    cut connection, or a reply that could not be read. A vendor error status (HTTPError) or a connection that was never
    made is not billed."""
    if isinstance(e, urllib.error.HTTPError):
        return False
    if isinstance(e, urllib.error.URLError):
        e = e.reason
    return isinstance(e, (TimeoutError, socket.timeout, ConnectionResetError, ConnectionAbortedError, BrokenPipeError,
                          http.client.HTTPException, ValueError))      # ValueError: an unreadable body (JSON, bytes)


def _word(v):
    """A short vendor code (stop reason, block type, status) kept as a plain lowercase word; anything else is dropped."""
    v = str(v or "")[:40]
    return v if v and all(c.isalnum() or c in "_-." for c in v) else ""
