"""One place for the paid engines: model ids, thinking level, cost estimates, rates, order cap.

Env overrides (all optional, read at call time):
  AIVIS_MODEL_OPENAI / _GEMINI / _CLAUDE   model id
  AIVIS_CLAUDE_MAX_TOKENS                  Claude output limit per call, 1024 to 4096 (default CLAUDE_MAX_TOKENS = 2048)
  AIVIS_GEMINI_THINKING                    low | medium | high (default medium)
  AIVIS_GEMINI_MODE                        grounded (default, Google Search grounding) | memory (no tools, the model's own
                                           knowledge, labelled model-memory, no search fee); anything else is an error
  AIVIS_COST_OPENAI / _GEMINI / _CLAUDE    estimated USD per call
  AIVIS_RATE_<ENGINE>_IN / _OUT / _SEARCH  USD per 1M in / 1M out / 1,000 searches (overrides the model rate)
  AIVIS_ORDER_CAP_USD                      spend cap of a PAID CUSTOMER order (default DEFAULT_ORDER_CAP_USD)
  AIVIS_HOLD_RATIO                         an order whose projected cost is over this share of its cap is held (0 < r <= 1)
Every other run (samples, re-renders, tests, operator CLI, smoke) has a $0 cap unless that run is explicitly approved
(order.run_order approved_fresh_paid=True + an explicit cap); there is no env var that approves it.
Never put keys here.

Sources (official, checked 26 Nov 2026; docs/requests/avc-mock-run/model-plan.md):
- OpenAI gpt-6.2-sol: $2 / $10 per 1M tokens in/out, web search $10 per 1,000 calls.
  https://platform.openai.com/docs/pricing
- Gemini gemini-4-hydrogen: $1.50 / $7.50 per 1M (thinking tokens count as output); grounding
  $14 per 1,000 queries after the monthly free quota. https://ai.google.dev/gemini-api/docs/pricing
- Claude claude-sonnet-5-5: $2 / $10 per 1M, web search $10 per 1,000.
  https://platform.claude.com/docs/en/about-claude/pricing
- Gemini memory mode (no grounding tool): same token rates, no search fee; official pricing page, 8 Dec 2026.
  GEMINI_MEMORY_COST_PER_CALL is a CEILING (the grounded answer's tokens, no searches) until one memory order is measured.
- Estimates per call: MEASURED, see PAID_COST_PER_CALL.
"""
import os

# Engines in a paid report by default. Perplexity was dropped (owner decision, 26 Nov 2026).
PAID_ENGINES = ("openai", "gemini", "claude")
DISABLED_ENGINES = ("perplexity",)      # listed only so nobody re-adds it by accident

ENV_KEYS = {"openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY", "claude": "ANTHROPIC_API_KEY"}

DEFAULT_MODELS = {"openai": "gpt-6.2-sol", "gemini": "gemini-4-hydrogen", "claude": "claude-sonnet-5-5"}
DEFAULT_GEMINI_THINKING = "medium"
GEMINI_MODES = ("grounded", "memory")
DEFAULT_GEMINI_MODE = "grounded"
CLAUDE_WEB_SEARCH_MAX_USES = 2
CLAUDE_MAX_TOKENS = 2048         # output budget of one Claude call (search blocks count against it); env AIVIS_CLAUDE_MAX_TOKENS
CLAUDE_MAX_TOKENS_RANGE = (1024, 4096)
CLAUDE_RETRY_SHARE = 0.10        # at most this share of an engine's planned answers may be asked again after an empty max_tokens answer

# Measured USD per answer: 4 Dec 2026 Raleigh run, operator tally over 5 answers per engine (0.3185 / 0.6234 / 0.2514),
# not a vendor invoice. A 30 x 2 x 3-engine order projects to 60 x 0.2387 = $14.32. Re-measure when a model or a price
# changes; the pilot (order.run_pilot) enforces that: a call over 1.2 x this number aborts the order.
# AIVIS_COST_<ENGINE> overrides. Gemini made 7.6 grounded searches per answer and is 52% of the order's cost.
PAID_COST_PER_CALL = {"openai": 0.0637, "gemini": 0.1247, "claude": 0.0503}

# What one answer is made of (tokens in, tokens out, searches), priced by usage_cost() like a real call, so a dropped
# search or grounding fee shows up in the estimate. They must price back to PAID_COST_PER_CALL within 1% (tested).
# SOURCE: measured per-answer averages from the 4 Dec 2026 Raleigh run (usage fields of the answers); they price back
# to the three totals above within 0.1%.
COST_PROFILE = {
    "openai": {"in": 17374, "out": 496, "searches": 2.4},
    "gemini": {"in": 230, "out": 2392, "searches": 7.6},
    "claude": {"in": 14888, "out": 1050, "searches": 1.0},
}

# Gemini in memory mode (no tools, no search fee), official pricing page 8 Dec 2026. A CEILING: the same tokens as the
# measured grounded answer (4 Dec Raleigh run), 230 x 1.50/1M + 2392 x 7.50/1M = 0.000345 + 0.017940. A no-tool answer
# should use fewer output tokens; the first memory order's pilot measures the real number.
GEMINI_MEMORY_COST_PER_CALL = 0.0183
GEMINI_MEMORY_COST_PROFILE = {"in": 230, "out": 2392, "searches": 0}

# USD per 1M input tokens, per 1M output tokens, per 1,000 searches.
RATES = {
    "openai": {"in": 2.00, "out": 10.00, "search": 10.00},
    "gemini": {"in": 1.50, "out": 7.50, "search": 14.00},
    "claude": {"in": 2.00, "out": 10.00, "search": 10.00},
}

# Per model (same numbers as RATES today); a model not listed falls back to RATES[engine].
RATES_BY_MODEL = {
    ("openai", "gpt-6.2-sol"): {"in": 2.00, "out": 10.00, "search": 10.00},
    ("gemini", "gemini-4-hydrogen"): {"in": 1.50, "out": 7.50, "search": 14.00},
    ("claude", "claude-sonnet-5-5"): {"in": 2.00, "out": 10.00, "search": 10.00},
}

# Cap of a paid customer order (Dvir, 4 Dec 2026), and the share of it a projected cost may use (hold line = 15.30).
# Read at call time through order_cap_usd() / hold_ratio(); nothing else holds these numbers.
DEFAULT_ORDER_CAP_USD = 18.00
DEFAULT_HOLD_RATIO = 0.85


def claude_max_tokens():
    """AIVIS_CLAUDE_MAX_TOKENS: a whole number from 1024 to 4096, else CLAUDE_MAX_TOKENS. Read at call time."""
    raw = os.environ.get("AIVIS_CLAUDE_MAX_TOKENS", "").strip()
    lo, hi = CLAUDE_MAX_TOKENS_RANGE
    if raw.isdigit() and lo <= int(raw) <= hi:
        return int(raw)
    return CLAUDE_MAX_TOKENS


def _num(env_name, default):
    raw = os.environ.get(env_name, "").strip()
    if not raw:
        return default
    try:
        v = float(raw)
    except ValueError:
        raise ValueError(f"{env_name} must be a number")
    if v < 0:
        raise ValueError(f"{env_name} must not be negative")
    return v


def model_for(engine: str) -> str:
    return os.environ.get(f"AIVIS_MODEL_{engine.upper()}", "").strip() or DEFAULT_MODELS[engine]


def gemini_thinking() -> str:
    level = os.environ.get("AIVIS_GEMINI_THINKING", "").strip().lower() or DEFAULT_GEMINI_THINKING
    if level not in ("low", "medium", "high"):
        raise ValueError("AIVIS_GEMINI_THINKING must be low, medium or high")
    return level


def gemini_mode() -> str:
    """AIVIS_GEMINI_MODE: grounded (default when unset or empty) or memory. The one reader. Read at call time."""
    mode = os.environ.get("AIVIS_GEMINI_MODE", "").strip().lower() or DEFAULT_GEMINI_MODE
    if mode not in GEMINI_MODES:
        raise ValueError("AIVIS_GEMINI_MODE must be grounded or memory")
    return mode


def cost_per_call(engine: str) -> float:
    default = PAID_COST_PER_CALL[engine]
    if engine == "gemini" and gemini_mode() == "memory":
        default = GEMINI_MEMORY_COST_PER_CALL
    return _num(f"AIVIS_COST_{engine.upper()}", default)


def order_cap_usd() -> float:
    """Cap of a paid customer order, read now: AIVIS_ORDER_CAP_USD, else DEFAULT_ORDER_CAP_USD."""
    return _num("AIVIS_ORDER_CAP_USD", DEFAULT_ORDER_CAP_USD)


def hold_ratio() -> float:
    """An order is held when its projected cost is over this share of its cap. 0 < r <= 1."""
    r = _num("AIVIS_HOLD_RATIO", DEFAULT_HOLD_RATIO)
    if not 0 < r <= 1:
        raise ValueError("AIVIS_HOLD_RATIO must be above 0 and at most 1")
    return r


def hold_at(cap_usd: float) -> float:
    return round(float(cap_usd) * hold_ratio(), 6)


def project_cost(engines, prompts: int, repeats: int, reused=None, per_call=None) -> float:
    """The one projection: sum over the engines of the measured cost per call x the calls still to be made.
    reused = {engine: stored answers that will not be asked again}. per_call = {engine: USD} replaces the table for
    the engines it names (a provider that carries its own estimate)."""
    reused, per_call = reused or {}, per_call or {}
    return round(sum(per_call.get(e, cost_per_call(e)) * max(0, prompts * repeats - reused.get(e, 0)) for e in engines), 4)


def rates_for(engine: str, model: str = "") -> dict:
    """Rates of one model (else the engine's); AIVIS_RATE_<ENGINE>_IN / _OUT / _SEARCH override each number."""
    r = dict(RATES_BY_MODEL.get((engine, model)) or RATES[engine])
    for k in ("in", "out", "search"):
        r[k] = _num(f"AIVIS_RATE_{engine.upper()}_{k.upper()}", r[k])
    return r


def usage_cost(engine: str, input_tokens: int, output_tokens: int, searches: int, model: str = "") -> float:
    r = rates_for(engine, model)
    return round(input_tokens * r["in"] / 1e6 + output_tokens * r["out"] / 1e6 + searches * r["search"] / 1000, 6)
