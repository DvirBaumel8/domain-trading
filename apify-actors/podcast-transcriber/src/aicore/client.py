"""One AI client for every product: request builders, response parsers, prices, and a blocking `ask()` (stdlib, raw REST,
no vendor SDK). The product keeps its prompts, its model choice, its caps and the parsing of an answer into its own objects.

Three layers, each usable alone (the async actors use the first two over their own httpx transport):
  build_request(provider, model, prompt, key=..., ...) -> Request(url, headers, body)
  parse_response(provider, model, data)                -> Reply(text, parts, sources, usage, cost, ...)
  ask(provider, model, prompt, key=..., opener=...)    -> Reply   (sends, retries 429/5xx, raises typed errors)

Providers: "openai" (Responses API), "openai_chat" (Chat Completions, JSON mode; only podcast-transcriber add-ons),
"meta" (Meta Model API, the same Responses wire as "openai"), "anthropic" (Messages API, web search tool), "gemini" (generateContent, optional Google Search grounding), "perplexity"
(Agent API). Prices come from models.json only (see `cost`); a model with no row is refused BEFORE the call.

Safety: the key goes only into a request header. An error carries a provider name, a short code and an HTTP status, never a
header, a key, a URL query or a response body.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

ANTHROPIC_VERSION = "2023-06-01"          # the ONE anthropic-version header value
DEFAULT_ANTHROPIC_MAX_TOKENS = 1024       # the Messages API requires max_tokens
MAX_RETRY_WAIT_S = 30.0                   # a Retry-After above this is capped
MAX_RETRIES = 3                           # whatever the caller asks for

URLS = {
    "openai": "https://api.openai.com/v1/responses",
    "openai_chat": "https://api.openai.com/v1/chat/completions",
    "meta": "https://api.meta.ai/v1/responses",
    "anthropic": "https://api.anthropic.com/v1/messages",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
    "perplexity": "https://api.perplexity.ai/v1/agent",
}
PROVIDERS = tuple(URLS)


# ---------------------------------------------------------------- errors
class AiError(Exception):
    """Base. `provider`, `code` ("http_500", "network", "unparseable", "unknown_model", ...), `status` (HTTP or None),
    `maybe_billed`: the request was sent and the outcome is unknown, so the vendor may have billed it (see _maybe_billed)."""

    def __init__(self, provider: str, code: str, status: int | None = None, maybe_billed: bool = False, kind: str = ""):
        super().__init__(f"{provider}:{code}")
        self.provider, self.code, self.status, self.maybe_billed = provider, code, status, maybe_billed
        self.kind = kind                 # class name of the exception behind a "network" error (TimeoutError); never its text


class TransientError(AiError):
    """Worth trying again later: 429, 5xx, a timeout or a network failure."""


class PermanentError(AiError):
    """Trying again will not help: another 4xx, an unreadable answer, an unknown provider or a model with no price row."""


class UnknownModel(PermanentError):
    """The model has no row in models.json: refused before any call so no spend can go unpriced."""


# ---------------------------------------------------------------- prices (models.json)
_TABLE: dict | None = None


def table() -> dict:
    global _TABLE
    if _TABLE is None:
        _TABLE = json.loads((Path(__file__).with_name("models.json")).read_text(encoding="utf-8"))
    return _TABLE


def _canon(provider: str) -> str:
    return table().get("aliases", {}).get(provider, provider)


def rates(provider: str, model: str) -> dict:
    """{"in", "out", "search", ...} USD per 1M input tokens, 1M output tokens, 1,000 searches. Raises UnknownModel."""
    row = (table()["providers"].get(_canon(provider)) or {}).get("models", {}).get(model)
    if row is None:
        raise UnknownModel(provider, "unknown_model")
    return dict(row)


def is_priced(provider: str, model: str) -> bool:
    try:
        rates(provider, model)
        return True
    except UnknownModel:
        return False


def price(r: dict, input_tokens: int, output_tokens: int, searches: int = 0) -> float:
    """USD of a call at rate row `r` ({"in", "out", "search"}), rounded to 6 decimals. The one formula; a product that
    overrides a rate (AVC's AIVIS_RATE_* env) passes its own row."""
    return round(input_tokens * r["in"] / 1e6 + output_tokens * r["out"] / 1e6 + searches * r["search"] / 1000, 6)


def cost(provider: str, model: str, usage: "Usage", reported: float | None = None) -> float | None:
    """USD of one call. A cost the vendor reported (Perplexity) wins. None when the usage was not measured: the caller then
    settles its meter's projected cost (meter.settle_projected), never zero."""
    r = rates(provider, model)
    if reported is not None:
        return round(float(reported), 6)
    if not usage.measured:
        return None
    return price(r, usage.input_tokens, usage.output_tokens, usage.searches)


# ---------------------------------------------------------------- request
@dataclass
class Request:
    url: str
    headers: dict
    body: dict


def _loc(search: dict) -> dict | None:
    loc = search.get("location")
    return {"type": "approximate", **loc} if loc else None


def build_request(provider: str, model: str, prompt: str, *, key: str, max_tokens: int | None = None, search=None,
                  system: str | None = None, json_mode: bool = False, thinking: str | None = None,
                  extra: dict | None = None, gemini_role: bool = True) -> Request:
    """The URL, headers and JSON body for one call. `search`: falsy = no tool; True or a dict turns web search on, with
    optional keys max_uses (calls per answer), location ({"city", "country"}) and context_size (OpenAI). `thinking`: Gemini
    thinkingLevel. `extra`: top-level body keys merged last (for example a structured-output format). `gemini_role` False leaves
    "role": "user" out of the Gemini contents (the API's default; a product that pins its wire body byte for byte)."""
    if provider not in URLS:
        raise PermanentError(str(provider), "unknown_provider")
    opts = search if isinstance(search, dict) else {}
    if provider in ("openai", "openai_chat", "meta", "perplexity"):
        headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    elif provider == "anthropic":
        headers = {"x-api-key": key, "anthropic-version": ANTHROPIC_VERSION, "content-type": "application/json"}
    else:
        headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    url = URLS[provider]

    if provider in ("openai", "meta"):
        body: dict = {"model": model, "input": prompt}
        if system:
            body["instructions"] = system
        if max_tokens:
            body["max_output_tokens"] = max_tokens
        if json_mode:
            body["text"] = {"format": {"type": "json_object"}}
        if search:
            tool: dict = {"type": "web_search"}
            if opts.get("context_size"):
                tool["search_context_size"] = opts["context_size"]
            if _loc(opts):
                tool["user_location"] = _loc(opts)
            body["tools"] = [tool]
            if opts.get("max_uses"):
                body["max_tool_calls"] = opts["max_uses"]
    elif provider == "openai_chat":
        msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        body = {"model": model, "messages": msgs}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        if max_tokens:
            body["max_completion_tokens"] = max_tokens
    elif provider == "anthropic":
        body = {"model": model, "max_tokens": max_tokens or DEFAULT_ANTHROPIC_MAX_TOKENS,
                "messages": [{"role": "user", "content": prompt}]}
        if system:
            body["system"] = system
        if search:
            tool = {"type": "web_search_20250305", "name": "web_search", "max_uses": opts.get("max_uses", 1)}
            if _loc(opts):
                tool["user_location"] = _loc(opts)
            body["tools"] = [tool]
    elif provider == "gemini":
        url = url.format(model=urllib.parse.quote(model, safe="-._"))
        body = {"contents": [({"role": "user", "parts": [{"text": prompt}]} if gemini_role else {"parts": [{"text": prompt}]})]}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        if search:
            body["tools"] = [{"google_search": {}}]
        gen: dict = {}
        if max_tokens:
            gen["maxOutputTokens"] = max_tokens
        if thinking:
            gen["thinkingConfig"] = {"thinkingLevel": thinking}
        if json_mode:
            gen["responseMimeType"] = "application/json"
        if gen:
            body["generationConfig"] = gen
    else:  # perplexity: `model` is the Agent API effort level; web search is on by default; store=false keeps the answer off their servers
        body = {"effort": model, "input": prompt, "store": False}
        if max_tokens:
            body["max_output_tokens"] = max_tokens
    if extra:
        body.update(extra)
    return Request(url, headers, body)


# ---------------------------------------------------------------- response
@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0          # Gemini thinking tokens included: they bill as output
    searches: int = 0
    measured: bool = False          # the vendor reported both token counts (else the counts are what it did report, 0 for the rest)


@dataclass
class Reply:
    provider: str
    model: str
    text: str                       # all text parts joined with ""
    parts: list = field(default_factory=list)      # the text parts, for a product that joins them differently
    sources: list = field(default_factory=list)    # cited URLs, in order, without duplicates
    cited: list = field(default_factory=list)      # the same URLs as the vendor listed them, repeats kept (a product that counts per host)
    usage: Usage = field(default_factory=Usage)
    cost: float | None = None       # USD from models.json (or the vendor's reported cost); None when not measured
    stop_reason: str | None = None  # openai status, anthropic stop_reason, gemini finishReason, chat finish_reason
    search_used: bool = False
    grounded: bool = False          # gemini: groundingMetadata with chunks or queries came back
    grounding_chunks: list = field(default_factory=list)
    grounding_queries: list = field(default_factory=list)
    reported_cost: float | None = None


def _count(v):
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else None


def _dicts(v):
    return [x for x in (v if isinstance(v, list) else []) if isinstance(x, dict)]


def _uniq(urls):
    return list(dict.fromkeys(u for u in urls if isinstance(u, str) and u))


def _usage(tin, tout, searches=0, extra_out=None) -> Usage:
    """`extra_out`: more output-billed tokens (Gemini thinking), added to the output count. Counts the vendor did report are
    kept even when the other is missing, but `measured` needs both token counts."""
    tin, tout, extra_out = _count(tin), _count(tout), _count(extra_out)
    n_in, n_out = tin or 0, (tout or 0) + (extra_out or 0)
    return Usage(n_in, n_out, searches or 0, tin is not None and tout is not None)


def parse_response(provider: str, model: str, data: dict, *, search_ordered: bool = True) -> Reply:
    """A vendor JSON answer -> Reply. Lenient: a missing or odd field gives empty text or unmeasured usage, never a crash.
    `search_ordered` False (a Gemini call sent without the search tool) bills no grounding fee even if grounding metadata came
    back: the answer is flagged `grounded` so the product can discard it, but no search was ordered."""
    if not isinstance(data, dict):
        raise PermanentError(provider, "unparseable", maybe_billed=True)
    r = Reply(provider, model, "")
    reported = None
    if provider in ("openai", "meta"):
        searches = 0
        for item in _dicts(data.get("output")):
            if item.get("type") == "web_search_call":
                searches += 1
            for c in _dicts(item.get("content")):
                if c.get("type") == "output_text" and isinstance(c.get("text"), str):
                    r.parts.append(c["text"])
                    r.cited += [a.get("url") for a in _dicts(c.get("annotations")) if a.get("url")]
        u = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        r.usage = _usage(u.get("input_tokens"), u.get("output_tokens"), searches)
        r.stop_reason, r.search_used = data.get("status"), searches > 0
    elif provider == "openai_chat":
        ch = (_dicts(data.get("choices")) or [{}])[0]
        msg = ch.get("message") if isinstance(ch.get("message"), dict) else {}
        if isinstance(msg.get("content"), str):
            r.parts.append(msg["content"])
        u = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        r.usage = _usage(u.get("prompt_tokens"), u.get("completion_tokens"))
        r.stop_reason = ch.get("finish_reason")
    elif provider == "anthropic":
        used_tool = False
        for b in _dicts(data.get("content")):
            if b.get("type") == "text" and isinstance(b.get("text"), str):
                r.parts.append(b["text"])
                r.cited += [c.get("url") for c in _dicts(b.get("citations")) if c.get("url")]
            elif b.get("type") == "server_tool_use":
                used_tool = True
        u = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        stu = u.get("server_tool_use") if isinstance(u.get("server_tool_use"), dict) else {}
        searches = _count(stu.get("web_search_requests")) or 0
        r.usage = _usage(u.get("input_tokens"), u.get("output_tokens"), searches)
        r.stop_reason, r.search_used = data.get("stop_reason"), bool(searches) or used_tool
    elif provider == "gemini":
        cand = (_dicts(data.get("candidates")) or [{}])[0]
        content = cand.get("content") if isinstance(cand.get("content"), dict) else {}
        for p in _dicts(content.get("parts")):
            if isinstance(p.get("text"), str) and not p.get("thought"):
                r.parts.append(p["text"])
        g = cand.get("groundingMetadata") or data.get("groundingMetadata") or {}
        g = g if isinstance(g, dict) else {}
        r.grounding_chunks, r.grounding_queries = _dicts(g.get("groundingChunks")), g.get("webSearchQueries") or []
        r.grounded = bool(r.grounding_chunks or r.grounding_queries)
        r.cited += [(c.get("web") or {}).get("uri") for c in r.grounding_chunks if isinstance(c.get("web"), dict)]
        um = data.get("usageMetadata") if isinstance(data.get("usageMetadata"), dict) else {}
        searches = (len(r.grounding_queries) or (1 if r.grounding_chunks else 0)) if r.grounded and search_ordered else 0
        r.usage = _usage(um.get("promptTokenCount"), um.get("candidatesTokenCount"), searches, um.get("thoughtsTokenCount"))
        r.stop_reason, r.search_used = cand.get("finishReason"), bool(r.grounding_queries)
    elif provider == "perplexity":
        for item in _dicts(data.get("output")):
            if item.get("type") == "message":
                for c in _dicts(item.get("content")):
                    if c.get("type") == "output_text" and isinstance(c.get("text"), str):
                        r.parts.append(c["text"])
                        r.cited += [a["url"] for a in _dicts(c.get("annotations")) if a.get("type") == "url_citation" and a.get("url")]
            elif item.get("type") == "search_results":
                r.cited += [x["url"] for x in _dicts(item.get("results")) if x.get("url")]
        u = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        total = (u.get("cost") or {}).get("total_cost") if isinstance(u.get("cost"), dict) else None
        if isinstance(total, (int, float)) and not isinstance(total, bool) and total >= 0:
            reported = round(float(total), 6)
        r.usage = _usage(u.get("input_tokens"), u.get("output_tokens"))
        if reported is not None:
            r.usage.measured = True
    else:
        raise PermanentError(str(provider), "unknown_provider")
    r.text = "".join(r.parts)
    r.sources = _uniq(r.cited)
    r.reported_cost = reported
    try:
        r.cost = cost(provider, model, r.usage, reported)
    except UnknownModel:                         # parsing never fails on an unpriced model; ask() refuses one before the call
        r.cost = None
    return r


# ---------------------------------------------------------------- send
def _maybe_billed(e) -> bool:
    """True when the request was sent and the outcome is unknown, so the vendor may have billed it: a timeout, a reset or cut
    connection, or an unreadable reply. A vendor error status (HTTPError) or a connection that was never made is not billed.
    (The rule fixed in AVC on 12 Dec; ai-visibility-check/engine/aivis/providers/paid.py `_maybe_billed`.)"""
    import http.client
    import socket
    if isinstance(e, urllib.error.HTTPError):
        return False
    if isinstance(e, urllib.error.URLError):
        e = e.reason
    return isinstance(e, (TimeoutError, socket.timeout, ConnectionResetError, ConnectionAbortedError, BrokenPipeError,
                          http.client.HTTPException, ValueError))


def _retry_wait(ex, attempt: int) -> float:
    raw = None
    try:
        raw = ex.headers.get("Retry-After")
    except Exception:
        pass
    try:
        return max(0.0, min(float(raw), MAX_RETRY_WAIT_S))
    except (TypeError, ValueError):
        return min(float(2 ** attempt), MAX_RETRY_WAIT_S)


def send(provider: str, req: Request, *, opener=None, timeout: float = 60, retries: int = 2, sleep=time.sleep,
         headers: dict | None = None) -> dict:
    """POST once (plus up to `retries` more on 429 or 5xx, waiting Retry-After, capped) and return the parsed JSON object.
    Raises TransientError or PermanentError; never anything that holds a header, key or body."""
    opener = opener or urllib.request.urlopen
    data = json.dumps(req.body).encode()
    hdrs = {**req.headers, **(headers or {})}
    retries = max(0, min(int(retries), MAX_RETRIES))
    for attempt in range(retries + 1):
        err, raw, wait = None, None, 0.0
        try:
            http_req = urllib.request.Request(req.url, data=data, headers=hdrs, method="POST")
            resp = opener(http_req, timeout=timeout)
            try:
                raw = resp.read()
            finally:
                close = getattr(resp, "close", None)
                if close:
                    close()
        except urllib.error.HTTPError as ex:
            status = ex.code
            if (status == 429 or status >= 500) and attempt < retries:
                wait = _retry_wait(ex, attempt)
            else:
                cls = TransientError if status == 429 or status >= 500 else PermanentError
                err = cls(provider, f"http_{status}", status)
        except Exception as ex:                  # timeout, connection error, anything else
            err = TransientError(provider, "network", None, _maybe_billed(ex), type(ex).__name__)
        # raised outside the except block, so no exception that may hold a URL, header or body is chained to ours
        if err is not None:
            raise err
        if raw is None:
            sleep(wait)
            continue
        try:
            out = json.loads(raw)
            if not isinstance(out, dict):
                raise ValueError
        except (ValueError, TypeError):
            err = PermanentError(provider, "unparseable", None, True)
        if err is not None:
            raise err
        return out
    raise TransientError(provider, "network")    # not reached


def ask(provider: str, model: str, prompt: str, *, key: str, opener=None, timeout: float = 60, max_tokens: int | None = None,
        search=None, system: str | None = None, json_mode: bool = False, thinking: str | None = None,
        extra: dict | None = None, headers: dict | None = None, retries: int = 2, sleep=time.sleep,
        require_price: bool = True, gemini_role: bool = True) -> Reply:
    """Build, send, parse and price one call. The model must have a row in models.json (checked before sending).
    `opener(request, timeout=)` defaults to urllib.request.urlopen; tests pass a fake. `retries` is bounded (MAX_RETRIES).
    `require_price=False` is for a product that books its own flat price per call and never reads Reply.cost."""
    if require_price and provider in URLS:
        rates(provider, model)                   # UnknownModel before any money can move
    req = build_request(provider, model, prompt, key=key, max_tokens=max_tokens, search=search, system=system,
                        json_mode=json_mode, thinking=thinking, extra=extra, gemini_role=gemini_role)
    return parse_response(provider, model, send(provider, req, opener=opener, timeout=timeout, retries=retries,
                                                 sleep=sleep, headers=headers), search_ordered=bool(search))
