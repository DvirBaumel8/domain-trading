"""Career Site Jobs Monitor: the Apify adapter."""
from __future__ import annotations

import os

import httpx
from apify import Actor

from .runner import UA, run, store_name


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        store = None

        async def push(row: dict, charge: bool) -> tuple[bool, bool]:
            if not charge:
                await Actor.push_data(row)
                return True, False
            res = await Actor.push_data(row, charged_event_name='result')
            limit = bool(res is not None and res.event_charge_limit_reached)
            return not limit or res.charged_count > 0, limit

        async def memory():
            nonlocal store
            if store is None:
                store = await Actor.open_key_value_store(name=store_name(inp.get('monitorName')))
            return store

        async def load(key: str):
            return await (await memory()).get_value(key)

        async def save(key: str, value) -> None:
            await (await memory()).set_value(key, value)

        async def set_invalid(lines: list[str]) -> None:
            await Actor.set_value('INVALID_INPUTS', lines[:5000])

        async with httpx.AsyncClient(headers={'User-Agent': UA}, follow_redirects=False) as client:
            ok, msg = await run(inp, client=client, push=push, set_status=Actor.set_status_message, load=load, save=save,
                                set_invalid=set_invalid, paying=os.environ.get('APIFY_USER_IS_PAYING', '').strip() == '1')
        if not ok:
            await Actor.fail(status_message=msg)
            return
        await Actor.set_status_message(msg)
