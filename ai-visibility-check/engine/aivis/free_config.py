"""Free-check provider settings: models, prices, monthly spend caps. Never put keys here.

Separate from config.py on purpose: the paid report pipeline (PAID_ENGINES, DEFAULT_MODELS, AIVIS_ALLOW_PAID)
is not touched. The free check only READS the two vendor keys that the host already has.

Env (all optional): AVC_GEMINI_MODEL (default gemini-3.5-flash-lite), AVC_OPENAI_MODEL (default gpt-6-luna).
Keys: GEMINI_API_KEY and OPENAI_API_KEY, set in the host dashboard only.

Prices, checked against the official pages on 27 Nov 2026 (the pages now redirect, 301, to
aistudio.google.com/docs/... and developers.openai.com/api/docs/...); re-verify before changing a number:
- Gemini 3.5 Flash-Lite, paid tier: $0.30 / 1M input, $2.50 / 1M output (thinking counts as output).
  Grounding with Google Search: 5,000 free requests a month shared by ALL Gemini 3+ models on the project
  (the paid report pipeline uses the same pool), then $14 per 1,000; 1,500 a day cap. One prompt can run
  several search queries and each is billed; webSearchQueries is "for attribution and debugging, not billing".
  https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite and /docs/pricing
- OpenAI gpt-6-luna (since 19 Dec 2026; gpt-4o-mini retires on 14 Jan 2027): $0.10 / 1M input, $0.50 / 1M output
  (libs/py/aicore/models.json row, 8 Dec 2026; same figures on public price lists 19 Dec 2026). Responses API web_search
  tool: $10.00 per 1,000 calls plus search content tokens. For gpt-4o-mini those were a fixed block of 8,000 input tokens;
  for newer models they are billed at the model's input rate and appear in the response's input token count. We still add
  the 8,000-token block per call on top (SEARCH_TOKENS), which can only overcount, so the $5 cap stays strict.
  https://platform.openai.com/docs/pricing and /docs/guides/tools-web-search

Conservative choice: every free-check Gemini search is counted at the paid $14 / 1,000 rate, even though the first
5,000 a month may be free, because that pool is shared with the paid pipeline and is not ours to assume.
"""
import math
import os

GEMINI_KEY_ENV = "GEMINI_API_KEY"
OPENAI_KEY_ENV = "OPENAI_API_KEY"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_OPENAI_MODEL = "gpt-6-luna"

# Hard monthly caps, free-check usage only (calendar month, UTC).
CAP_USD = {"gemini": 10.00, "openai": 5.00}

# Prices: libs/py/aicore/models.json (USD per 1M input tokens, per 1M output tokens, per 1,000 searches), always the row of
# the provider's DEFAULT model (a model chosen with AVC_*_MODEL is still priced at it, as before). Only the tokens billed per
# OpenAI search call are ours.
SEARCH_TOKENS = {"gemini": 0, "openai": 8000}


def rates(provider: str) -> dict:
    from aicore import client as ai
    default = {"gemini": DEFAULT_GEMINI_MODEL, "openai": DEFAULT_OPENAI_MODEL}[provider]
    r = ai.rates(provider, default)
    return {"in": r["in"], "out": r["out"], "search": r["search"], "search_tokens": SEARCH_TOKENS[provider]}


# Conservative stand-ins when a response lacks a count, and the pre-call reservation.
EST_INPUT_TOKENS = 1000
EST_OUTPUT_TOKENS = 3000        # Gemini output includes thinking tokens
EST_SEARCHES = {"gemini": 3, "openai": 3}
MIN_BILLED_SEARCHES = {"gemini": 2, "openai": 1}    # a grounded Gemini answer is billed at least this many

# One provider call per free check (one structured list of names), so a check costs one call.
QUESTIONS_PER_CHECK = 1

# Daily limits, UTC calendar day, on top of the monthly caps. Per-provider USD slice = monthly cap / days in the month.
DEFAULT_DAILY_MAX_CHECKS = 8
DAILY_CAP_ENV = "AVC_FREE_DAILY_CAP_USD"            # optional global USD ceiling over both providers
DAILY_MAX_ENV = "AVC_FREE_DAILY_MAX_CHECKS"


def daily_global_cap_usd():
    """Positive number from AVC_FREE_DAILY_CAP_USD, else None (use the per-provider slices only)."""
    try:
        v = float(os.environ.get(DAILY_CAP_ENV, "").strip())
    except ValueError:
        return None
    return v if v > 0 and math.isfinite(v) else None


def daily_max_checks() -> int:
    """Positive integer from AVC_FREE_DAILY_MAX_CHECKS, else the default (8)."""
    raw = os.environ.get(DAILY_MAX_ENV, "").strip()
    return int(raw) if raw.isdigit() and int(raw) > 0 else DEFAULT_DAILY_MAX_CHECKS


def gemini_model() -> str:
    return os.environ.get("AVC_GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL


def openai_model() -> str:
    return os.environ.get("AVC_OPENAI_MODEL", "").strip() or DEFAULT_OPENAI_MODEL


def cost_usd(provider: str, input_tokens: int, output_tokens: int, searches: int) -> float:
    from aicore import client as ai
    r = rates(provider)
    return ai.price(r, input_tokens + searches * r["search_tokens"], output_tokens, searches)


def reserve_usd(provider: str) -> float:
    """Worst-case-ish cost of one call, held back before the call is made."""
    return cost_usd(provider, EST_INPUT_TOKENS, EST_OUTPUT_TOKENS, EST_SEARCHES[provider])


def check_usd(provider: str) -> float:
    """Conservative cost of one whole free check on this provider (one call)."""
    return round(reserve_usd(provider) * QUESTIONS_PER_CHECK, 6)
