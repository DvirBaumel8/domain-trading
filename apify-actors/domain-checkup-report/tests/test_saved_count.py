import asyncio
import pathlib
import sys
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src.saving import save_row  # noqa: E402


def test_reported_count_equals_rows_saved_when_cap_stops_saving():
    dataset = []

    async def push_data(row):
        if len(dataset) >= 1:  # cap allows one row only
            return SimpleNamespace(charged_count=0, event_charge_limit_reached=True)
        dataset.append(row)
        return SimpleNamespace(charged_count=1, event_charge_limit_reached=True)

    async def go():
        return [await save_row(push_data, {'domain': d}) for d in ('a.com', 'b.com')]

    results = asyncio.run(go())
    assert sum(1 for saved, _ in results if saved) == len(dataset) == 1


def test_free_run_counts_every_row():
    async def push_data(row):
        return None

    assert asyncio.run(save_row(push_data, {})) == (True, False)
