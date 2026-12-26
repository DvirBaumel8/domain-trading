"""Paid providers: DISABLED unless an API key is present AND the caller passes
allow_paid=True with a BudgetGuard. Model ids, thinking level and cost
estimates live in aivis/config.py (with dated source comments); prices in
libs/py/aicore/models.json. The requests are built, sent and parsed by aicore
(libs/py/aicore/client.py); this file keeps the spend rules. Nothing here
has been run against the live APIs.
"""
import os
import urllib.request

from aicore import client as ai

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

    def _post(self, provider, req):
        """Send one aicore Request; -> the vendor's JSON object. No retry: a second send would be a second bill."""
        self.budget.reserve(self.name)       # refuses BEFORE the call when the next call could pass the cap
        try:
            return ai.send(provider, req, opener=self._open, timeout=90, retries=0, headers={"User-Agent": USER_AGENT})
        except ai.AiError as e:
            # A vendor error answer (HTTP status) or a request that never left (refused, DNS) was not billed: nothing to
            # settle. A timeout, a reset or an unreadable 200 after the send may have been billed: count the projected cost.
            if e.maybe_billed:
                self.budget.settle(self.name, round(self.budget.projected(self.name), 6), measured=False)
            what = "HTTPError" if e.status else (e.kind or e.code)       # a class name or a short code, never a header or a body
            raise ProviderError(f"{self.name} call failed: {what}" + (f" HTTP {e.status}" if e.status else "")) from None


class OpenAIWebSearchProvider(_PaidBase):
    name, env_key = "openai", "OPENAI_API_KEY"
    wire, search = "openai", {}          # aicore provider; extra search options

    def ask(self, prompt, city="", run=0):
        req = ai.build_request(self.wire, self.model, prompt, key=os.environ[self.env_key],
                               search={"location": {"country": "US", "city": city}, **self.search})
        r = ai.parse_response(self.wire, self.model, self._post(self.wire, req), search_ordered=True)
        return self._answer(prompt, r.text, r.cited, run, r.usage.input_tokens, r.usage.output_tokens, r.usage.searches,
                            {"finish_reason": _word(r.stop_reason)})


class MuseWebSearchProvider(OpenAIWebSearchProvider):
    """Meta Model API: the same Responses request at Meta's host, with a limit on searches per answer."""
    name, env_key = "muse", "META_MODEL_API_KEY"
    wire, search = "meta", {"max_uses": config.MUSE_WEB_SEARCH_MAX_USES}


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
            self.budget.set_estimate(self.name, self.est_cost_per_call, replace=True)

    def ask(self, prompt, city="", run=0):
        memory = self.gemini_mode == "memory"
        req = ai.build_request("gemini", self.model, prompt, key=os.environ[self.env_key], search=not memory,
                               thinking=config.gemini_thinking(), gemini_role=False)
        r = ai.parse_response("gemini", self.model, self._post("gemini", req), search_ordered=not memory)
        in_tok, out_tok = r.usage.input_tokens, r.usage.output_tokens       # thinking bills as output (aicore adds it)
        shape = {"finish_reason": _word(r.stop_reason)}
        if memory:
            if r.grounded:
                # safety net: grounded text is never returned or stored in memory mode. The call was billed: count it.
                self._settle_discarded(in_tok, out_tok)
                raise ProviderError("gemini: the response carried grounding metadata in memory mode. Answer discarded.",
                                    reason="grounding_unexpected", permanent=True)
            return self._answer(prompt, r.text, [], run, in_tok, out_tok, 0, shape)
        if not r.grounded:
            self._settle_discarded(in_tok, out_tok)      # the call was billed even though the answer is thrown away
            raise ProviderError("gemini: Google Search grounding did not run (operator: the key is probably on the "
                                "free tier; use a paid AI Studio key). Answer discarded.",
                                reason="grounding_missing", permanent=True)
        return self._answer(prompt, r.text, r.cited, run, in_tok, out_tok, r.usage.searches, shape)

    def _settle_discarded(self, in_tok, out_tok):
        """Count the measured cost of a billed answer that is thrown away (no search fee: none was ordered)."""
        if in_tok == 0 and out_tok == 0:
            self.budget.settle(self.name, round(self.budget.projected(self.name), 6), measured=False)
        else:
            self.budget.settle(self.name, config.usage_cost(self.name, in_tok, out_tok, 0, self.model), measured=True)


class ClaudeWebSearchProvider(_PaidBase):
    name, env_key = "claude", "ANTHROPIC_API_KEY"
    retry_budget = 0     # empty max_tokens answers this provider may ask again; run_order sets 10% of the planned answers

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.retries_used = 0

    def _call(self, prompt, max_tokens):
        req = ai.build_request("anthropic", self.model, prompt, key=os.environ[self.env_key], max_tokens=max_tokens,
                               search={"max_uses": config.CLAUDE_WEB_SEARCH_MAX_USES})
        data = self._post("anthropic", req)
        r = ai.parse_response("anthropic", self.model, data)
        types = [_word(b.get("type")) for b in data.get("content", []) if isinstance(b, dict)]
        shape = {"stop_reason": _word(r.stop_reason), "block_types": types, "max_tokens": max_tokens}
        return r.text, r.cited, r.usage, r.usage.searches, shape

    def _may_retry(self, text, shape):
        """One more call only for an empty answer that stopped on max_tokens (or gave no stop reason), inside the retry
        budget, with cap room for two more calls."""
        if text.strip() or self.retries_used >= self.retry_budget:
            return False
        if shape.get("stop_reason") not in (None, "", "max_tokens"):
            return False
        return self.budget.room_micros >= 2 * self.budget.projected_micros(self.name)

    def ask(self, prompt, city="", run=0):
        limit = config.claude_max_tokens()
        text, cites, u, searches, shape = self._call(prompt, limit)
        first = self._answer(prompt, text, cites, run, u.input_tokens, u.output_tokens, searches, shape)
        if not self._may_retry(text, shape):
            return first
        try:
            text2, cites2, u2, searches2, shape2 = self._call(prompt, min(2 * limit, config.CLAUDE_MAX_TOKENS_RANGE[1]))
        except ProviderError:       # the retry could not be made (cap, vendor): the first answer stands, its cost is settled
            return first
        self.retries_used += 1
        second = self._answer(prompt, text2, cites2, run, u2.input_tokens, u2.output_tokens, searches2, shape2)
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


def _word(v):
    """A short vendor code (stop reason, block type, status) kept as a plain lowercase word; anything else is dropped."""
    v = str(v or "")[:40]
    return v if v and all(c.isalnum() or c in "_-." for c in v) else ""
