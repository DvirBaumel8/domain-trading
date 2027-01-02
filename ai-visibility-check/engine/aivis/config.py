"""One place for the paid engines: model ids, thinking level, cost estimates, rates, order cap.

Env overrides (all optional, read at call time):
  AIVIS_MODEL_OPENAI / _GEMINI / _CLAUDE   model id
  AIVIS_CLAUDE_MAX_TOKENS                  Claude output limit per call, 1024 to 4096 (default CLAUDE_MAX_TOKENS = 2048)
  AIVIS_GEMINI_THINKING                    low | medium | high (default medium)
  AIVIS_GEMINI_MODE                        grounded (default, Google Search grounding) | memory (no tools, the model's own
                                           knowledge, labelled model-memory, no search fee); anything else is an error
  AIVIS_COST_OPENAI / _GEMINI / _CLAUDE    estimated USD per call
  AIVIS_RATE_<ENGINE>_IN / _OUT / _SEARCH  USD per 1M in / 1M out / 1,000 searches (overrides the model rate)
  AIVIS_ROUNDS                             full (default: 2 rounds for the check tier) | single (1 round) | adaptive (round 1,
                                           then at most AIVIS_CONFIRM_MAX re-asks where the customer's business was named)
  AIVIS_CONFIRM_MAX                        re-asks of the adaptive confirmation round, whole number 0 to 30 (else 8)
  AIVIS_PROMPTS                            questions of the check tier, whole number 20 to 30 (else 30)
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
import math
import os

# Engines in a paid report by default. Perplexity was dropped (owner decision, 26 Nov 2026).
PAID_ENGINES = ("openai", "gemini", "claude")
DISABLED_ENGINES = ("perplexity",)      # listed only so nobody re-adds it by accident

# Muse (Meta), the fourth assistant (Dvir, 27 Dec 2026): in a full report only when AIVIS_MUSE is exactly 1. The lean plan (the
# monthly re-check) keeps the three engines, so one month stays comparable with the next.
MUSE = "muse"
KNOWN_ENGINES = PAID_ENGINES + (MUSE,)

ENV_KEYS = {"openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY", "claude": "ANTHROPIC_API_KEY",
            "muse": "META_MODEL_API_KEY"}

DEFAULT_MODELS = {"openai": "gpt-6.2-sol", "gemini": "gemini-4-hydrogen", "claude": "claude-sonnet-5-5",
                  "muse": "muse-spark-1.3"}
DEFAULT_GEMINI_THINKING = "medium"
GEMINI_MODES = ("grounded", "memory")
DEFAULT_GEMINI_MODE = "grounded"
CLAUDE_WEB_SEARCH_MAX_USES = 2
MUSE_WEB_SEARCH_MAX_USES = 6     # max_tool_calls of one Muse call
CLAUDE_MAX_TOKENS = 2048         # output budget of one Claude call (search blocks count against it); env AIVIS_CLAUDE_MAX_TOKENS
CLAUDE_MAX_TOKENS_RANGE = (1024, 4096)
CLAUDE_RETRY_SHARE = 0.10        # at most this share of an engine's planned answers may be asked again after an empty max_tokens answer

# Measured USD per answer: the 8 Dec 2026 Raleigh order ORD-261208-70d1ab (60 calls per engine, usage of every answer in
# its order-log.json; the engine totals 4.5069 / 7.3007 / 3.0664 are real usage priced at the rates below). A 30 x 2 x
# 3-engine order projects to 60 x 0.2479 = $14.87 (the 4 Dec operator tally of 5 answers per engine said 0.0637 / 0.1247 /
# 0.0503 = $14.32). Re-measure when a model or a price changes; the pilot (order.run_pilot) enforces that: a call over
# 1.2 x this number aborts the order. AIVIS_COST_<ENGINE> overrides. Gemini made 7.37 grounded searches per answer and
# is 49% of the order's cost.
PAID_COST_PER_CALL = {"openai": 0.0751, "gemini": 0.1217, "claude": 0.0511}

# What one answer is made of (tokens in, tokens out, searches), priced by usage_cost() like a real call, so a dropped
# search or grounding fee shows up in the estimate. They must price back to PAID_COST_PER_CALL within 1% (tested).
# SOURCE: measured per-answer averages from the 8 Dec 2026 Raleigh order (60 answers per engine).
COST_PROFILE = {
    "openai": {"in": 20691, "out": 573, "searches": 2.8},
    "gemini": {"in": 231, "out": 2426, "searches": 7.37},
    "claude": {"in": 15134, "out": 1017, "searches": 1.07},
}

# Gemini in memory mode (no tools, no search fee), official pricing page 8 Dec 2026. A CEILING: the same tokens as the
# measured grounded answer (4 Dec Raleigh run), 230 x 1.50/1M + 2392 x 7.50/1M = 0.000345 + 0.017940. A no-tool answer
# should use fewer output tokens; the first memory order's pilot measures the real number.
GEMINI_MEMORY_COST_PER_CALL = 0.0183
# Muse was never run: an ASSUMED ceiling (30,000 tokens in, 1,500 out, 6 searches at the models.json price), kept out of the
# measured table above. Measure one run and set the real number before AIVIS_MUSE goes on (the pilot aborts over 1.2 x it).
MUSE_COST_PER_CALL = 0.0589
GEMINI_MEMORY_COST_PROFILE = {"in": 230, "out": 2392, "searches": 0}

# Prices: ONE table, libs/py/aicore/models.json (USD per 1M input tokens, per 1M output tokens, per 1,000 searches; each row
# has its dated source). Candidate cheaper models (gpt-6.1-terra, gpt-6-luna, claude-haiku-5-5, gemini-3.5-flash-lite) are rows
# there too: DATA ONLY, nothing selects them by default (AIVIS_MODEL_<ENGINE> can). Not added on purpose: gemini-3.8-flash (its
# price doubles on 1 Jan 2027). A model with no row is priced at the engine's default model (rates_for), never at zero.
PROVIDER_OF = {"openai": "openai", "gemini": "gemini", "claude": "anthropic", "muse": "meta"}      # AVC engine name -> aicore provider

# Cap of a paid customer order (Dvir, 4 Dec 2026), and the share of it a projected cost may use (hold line = 15.30).
# Read at call time through order_cap_usd() / hold_ratio(); nothing else holds these numbers.
DEFAULT_ORDER_CAP_USD = 18.00
DEFAULT_HOLD_RATIO = 0.85


def muse_on() -> bool:
    """AIVIS_MUSE is exactly 1. Read at call time."""
    return os.environ.get("AIVIS_MUSE", "").strip() == "1"


def paid_engines(plan: str = "check") -> tuple:
    """The engines a new order of this plan asks, read now."""
    return KNOWN_ENGINES if plan == "check" and muse_on() else PAID_ENGINES


def claude_max_tokens():
    """AIVIS_CLAUDE_MAX_TOKENS: a whole number from 1024 to 4096, else CLAUDE_MAX_TOKENS. Read at call time."""
    raw = os.environ.get("AIVIS_CLAUDE_MAX_TOKENS", "").strip()
    lo, hi = CLAUDE_MAX_TOKENS_RANGE
    if raw.isdigit() and lo <= int(raw) <= hi:
        return int(raw)
    return CLAUDE_MAX_TOKENS


ROUNDS_MODES = ("full", "single", "adaptive")
DEFAULT_ROUNDS = "full"
PROMPTS_RANGE = (20, 30)
DEFAULT_PROMPTS = 30            # the check tier's question count today
CONFIRM_MAX_RANGE = (0, 30)
DEFAULT_CONFIRM_MAX = 8


def rounds_mode() -> str:
    """AIVIS_ROUNDS: full (default when unset or empty), single or adaptive; anything else is an error. Read at call time."""
    mode = os.environ.get("AIVIS_ROUNDS", "").strip().lower() or DEFAULT_ROUNDS
    if mode not in ROUNDS_MODES:
        raise ValueError("AIVIS_ROUNDS must be full, single or adaptive")
    return mode


def _whole(env_name, rng, default):
    raw = os.environ.get(env_name, "").strip()
    if raw.isdigit() and rng[0] <= int(raw) <= rng[1]:
        return int(raw)
    return default


def prompts_count() -> int:
    """AIVIS_PROMPTS: a whole number from 20 to 30, else 30. The smaller set is the first n questions of the 30."""
    return _whole("AIVIS_PROMPTS", PROMPTS_RANGE, DEFAULT_PROMPTS)


def prompts_override():
    """AIVIS_PROMPTS as a whole number 20 to 30, or None when unset or not accepted (the tier's own count applies)."""
    raw = os.environ.get("AIVIS_PROMPTS", "").strip()
    return int(raw) if raw.isdigit() and PROMPTS_RANGE[0] <= int(raw) <= PROMPTS_RANGE[1] else None


def confirm_max() -> int:
    """AIVIS_CONFIRM_MAX: a whole number from 0 to 30, else 8. The most re-asks of the adaptive confirmation round."""
    return _whole("AIVIS_CONFIRM_MAX", CONFIRM_MAX_RANGE, DEFAULT_CONFIRM_MAX)


def pool_dir() -> str:
    """AIVIS_ANSWER_POOL_DIR: where the shared answer pool lives. Empty or unset = the pool is off (the default)."""
    return os.environ.get("AIVIS_ANSWER_POOL_DIR", "").strip()


def cost_switches() -> dict:
    """The cost-cut switches as fixed words, whole numbers and one boolean (never a secret), for the loopback operator
    view: rounds, prompts, confirm_max, gemini_mode, answer_pool (on when AIVIS_ANSWER_POOL_DIR is set). An invalid word
    reads "invalid" and is never echoed."""
    def word(fn):
        try:
            return fn()
        except ValueError:
            return "invalid"
    return {"rounds": word(rounds_mode), "prompts": prompts_count(), "confirm_max": confirm_max(),
            "gemini_mode": word(gemini_mode), "answer_pool": bool(pool_dir())}


def pool_days() -> int:
    """AIVIS_POOL_DAYS: how many days a pooled answer may be reused. A whole number 0 to 365 (0 = pool off), else 7."""
    raw = os.environ.get("AIVIS_POOL_DAYS", "").strip()
    return int(raw) if raw.isdigit() and int(raw) <= 365 else 7


def _num(env_name, default):
    raw = os.environ.get(env_name, "").strip()
    if not raw:
        return default
    try:
        v = float(raw)
    except ValueError:
        raise ValueError(f"{env_name} must be a number")
    if not math.isfinite(v):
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
    default = MUSE_COST_PER_CALL if engine == MUSE else PAID_COST_PER_CALL[engine]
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
    from aicore.meter import micros, usd
    return round(usd(sum(micros(per_call.get(e, cost_per_call(e))) * max(0, prompts * repeats - reused.get(e, 0)) for e in engines)), 4)


def confirm_allowance(engines, per_call=None) -> float:
    """The adaptive confirmation round priced at its worst case: AIVIS_CONFIRM_MAX calls at the dearest engine's cost."""
    per_call = per_call or {}
    dearest = max((per_call.get(e, cost_per_call(e)) for e in engines), default=0.0)
    from aicore.meter import micros, usd
    return round(usd(confirm_max() * micros(dearest)), 4)


def rates_for(engine: str, model: str = "") -> dict:
    """Rates of one model from aicore's table (a model with no row: the engine's default model); AIVIS_RATE_<ENGINE>_IN / _OUT /
    _SEARCH override each number."""
    from aicore import client as ai
    prov = PROVIDER_OF[engine]
    r = ai.rates(prov, model if ai.is_priced(prov, model) else DEFAULT_MODELS[engine])
    r = {k: r[k] for k in ("in", "out", "search")}
    for k in ("in", "out", "search"):
        r[k] = _num(f"AIVIS_RATE_{engine.upper()}_{k.upper()}", r[k])
    return r


def usage_cost(engine: str, input_tokens: int, output_tokens: int, searches: int, model: str = "") -> float:
    from aicore import client as ai
    return ai.price(rates_for(engine, model), input_tokens, output_tokens, searches)


# ---- R1 AI Accuracy Audit (CR-R1-ACCURACY, part 1; switch AVC_ACCURACY is off and nothing imports this yet) ----
# The cap has NO default: ACCURACY_CAP_PROPOSED_USD is a proposal for tests and docs only. A new AI cap needs Dvir's own
# yes naming its value, so accuracy_cap_usd() fails closed (ValueError) until AIVIS_ACCURACY_CAP_USD is set.
ACCURACY_CAP_PROPOSED_USD = 2.50
ACCURACY_CONFIRM_MAX = 6            # re-asks of the R1 confirmation round (not AIVIS_CONFIRM_MAX)
ACCURACY_MAX_SECONDS_DEFAULT = 600
ACCURACY_MAX_SECONDS_RANGE = (60, 1200)


def accuracy_cap_usd() -> float:
    """AIVIS_ACCURACY_CAP_USD: the R1 per-order cap, read now. Unset, empty, not a number, NaN, infinity, 0 or negative
    raise ValueError (fail closed: the job calls nothing)."""
    raw = os.environ.get("AIVIS_ACCURACY_CAP_USD", "").strip()
    try:
        v = float(raw)
    except ValueError:
        raise ValueError("AIVIS_ACCURACY_CAP_USD must be set to a number above 0") from None
    if not (v == v and v not in (float("inf"), float("-inf")) and v > 0):
        raise ValueError("AIVIS_ACCURACY_CAP_USD must be a finite number above 0")
    return v


def accuracy_max_seconds() -> int:
    """AIVIS_ACCURACY_MAX_SECONDS: wall-clock stop of one R1 run, a whole number 60 to 1200, else 600."""
    return _whole("AIVIS_ACCURACY_MAX_SECONDS", ACCURACY_MAX_SECONDS_RANGE, ACCURACY_MAX_SECONDS_DEFAULT)
