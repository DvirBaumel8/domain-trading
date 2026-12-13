"""D6: what one R1 order costs. R1 has its own price rule: Gemini is always priced at its memory row (whatever
AIVIS_GEMINI_MODE says), and its own cap and re-ask allowance. The cost constants themselves live in config.py (untouched)."""
from .. import config
from ..money import micros, usd

ENGINES = config.PAID_ENGINES                  # openai, gemini, claude
COUNTED = ("openai", "claude")
QUESTIONS = 4


def accuracy_cost_per_call(engine: str) -> float:
    """ChatGPT and Claude: config.cost_per_call. Gemini: AIVIS_COST_GEMINI if set, else the memory row (0.0183)."""
    if engine == "gemini":
        return config._num("AIVIS_COST_GEMINI", config.GEMINI_MEMORY_COST_PER_CALL)
    return config.cost_per_call(engine)


def base_cost(engines=ENGINES, questions: int = QUESTIONS) -> float:
    """questions x the sum of the per-call prices (12 calls = 0.578 with the repo constants)."""
    return round(usd(questions * sum(micros(accuracy_cost_per_call(e)) for e in engines)), 4)


def confirm_allowance(engines=ENGINES) -> float:
    """ACCURACY_CONFIRM_MAX re-asks priced at the dearest counted engine (0.4506 with the repo constants)."""
    return round(usd(config.ACCURACY_CONFIRM_MAX * max((micros(accuracy_cost_per_call(e)) for e in engines if e in COUNTED), default=0)), 4)


def project_accuracy(engines=ENGINES, questions: int = QUESTIONS) -> float:
    """The hold projection: base cost plus the re-ask allowance (1.0286 with the repo constants)."""
    return round(usd(micros(base_cost(engines, questions)) + micros(confirm_allowance(engines))), 4)


def hold_line(cap_usd=None) -> float:
    """config.hold_at of the R1 cap (0.85 x 2.50 = 2.125 at a cap of 2.50)."""
    return config.hold_at(config.accuracy_cap_usd() if cap_usd is None else cap_usd)
