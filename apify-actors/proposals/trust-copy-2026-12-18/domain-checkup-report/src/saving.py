"""Store one report row and say whether it was really saved (kept free of the Apify import so tests run offline)."""
from __future__ import annotations


def is_failed(row: dict) -> bool:
    """A report that could not be produced (unknown status with an error): returned, never charged."""
    return bool(row.get('error')) and row.get('status') == 'unknown'


async def save_row(push_data, row: dict) -> tuple[bool, bool]:
    """Return (saved, limit_reached). A row counts as saved only when the charge result says it was stored."""
    res = await push_data(row)
    if res is None:  # free run / no pay-per-event: the row was stored
        return True, False
    limit = bool(getattr(res, 'event_charge_limit_reached', False))
    charged = getattr(res, 'charged_count', None)
    saved = True if charged is None else charged > 0
    return saved, limit
