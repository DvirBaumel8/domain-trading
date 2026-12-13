"""Money in AVC: whole micro-dollars (1 USD = 1_000_000) wherever money is added up or held against a cap.

USD floats stay at the edges (env values, caps given as numbers, JSON the site and the reports read, display), and are turned into
micros with `micros()` at the 6th decimal (the precision every vendor cost here already has). Comparisons go through
`gt` / `ge` / `lt` / `le`, which compare at micro precision: there is no `+ 1e-9` fudge, and a value exactly at the cap is at the cap.
The meter and the free-check ledger keep micros inside (aicore/meter.py, free_caps.py)."""
from fractions import Fraction

from aicore.meter import MICROS, micros, usd

__all__ = ["MICROS", "micros", "usd", "gt", "ge", "lt", "le", "add", "total_micros", "over_ratio"]


def gt(a, b) -> bool:
    return micros(a) > micros(b)


def ge(a, b) -> bool:
    return micros(a) >= micros(b)


def lt(a, b) -> bool:
    return micros(a) < micros(b)


def le(a, b) -> bool:
    return micros(a) <= micros(b)


def add(a, b) -> float:
    """a + b in USD, exact at the micro (two spends of one order added up)."""
    return usd(micros(a) + micros(b))


def total_micros(values) -> int:
    """The exact sum of USD numbers (each taken to the nearest micro)."""
    return sum(micros(v) for v in values)


def over_ratio(measured, estimate, ratio) -> bool:
    """measured > ratio x estimate, exactly (the ratio is read as the decimal it was written as, 1.2 is 6/5)."""
    return micros(measured) * Fraction(1) > Fraction(str(ratio)) * micros(estimate)
