"""check_ai_visibility: the AVC free check for one business. OFF by default (MCP_ENABLE_AI_VISIBILITY=1 registers it).

Only numbers come back from the AVC server into the reply (named_in, answers); no server text is echoed.
"""
from __future__ import annotations

import re
import time

from .. import config
from ..net import FetchError, Net

NAME = 'check_ai_visibility'
TITLE = 'Check whether AI assistants name a local business'
DESCRIPTION = ('Free check of whether AI assistants name one local business when asked for its category in its city. '
               'Returns "named in X of Y" answers.')
INPUT_SCHEMA = {'type': 'object', 'properties': {
    'business': {'type': 'string', 'description': 'Business name'},
    'city': {'type': 'string', 'description': 'City'},
    'category': {'type': 'string', 'description': 'Business category, e.g. dentist'}},
    'required': ['business', 'city', 'category'], 'additionalProperties': False}
LIMIT_MSG = 'free limit reached: the free AI visibility check is busy or used up for today. Try again later.'
FREE_NOTE = 'This is the free result. The full report lists the answers, the names AI gives instead, and what to fix.'
POLLS, POLL_SECONDS = 12, 5


def _count(v) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 1000 else None


def _result(d: dict) -> dict | None:
    named, answers = _count(d.get('named_in')), _count(d.get('answers'))
    if named is None:
        return None
    return {'named_in': named, 'answers': answers,
            'summary': f'named in {named} of {answers} AI answers' if answers else f'named in {named} AI answers',
            'note': FREE_NOTE}


def run(args: dict, net: Net, sleep=time.sleep) -> dict:
    vals = {k: re.sub(r'\s+', ' ', str(args.get(k) or '')).strip()[:80] for k in ('business', 'city', 'category')}
    if not all(vals.values()):
        return {'error': 'business, city and category are required'}
    payload = {'business': vals['business'], 'city': vals['city'], 'niche': vals['category'].lower(), 'ref': config.ref()}
    try:
        status, d = net.avc('POST', config.AVC_CHECK_URL, payload)
        if status in (429, 503):
            return {'error': LIMIT_MSG}
        if status != 200:
            return {'error': 'the AI visibility check could not start (check the category and try again)'}
        if d.get('status') in ('instant', 'done'):
            return _result(d) or {'error': 'no result'}
        job = d.get('id') if isinstance(d.get('id'), str) and re.fullmatch(r'[a-f0-9-]{36}', d.get('id')) else None
        if d.get('status') != 'queued' or not job:
            return {'error': 'no result'}
        for _ in range(POLLS):
            sleep(POLL_SECONDS)
            status, d = net.avc('GET', f'{config.AVC_CHECK_URL}/{job}')
            if status in (429, 503):
                return {'error': LIMIT_MSG}
            if d.get('status') == 'done':
                return _result(d) or {'error': 'no result'}
            if d.get('status') in ('failed', 'unavailable', 'partial', 'unknown'):
                return {'error': 'the free check returned no usable answer this time'}
        return {'error': 'the free check is still running; try the website link below'}
    except FetchError:
        return {'error': 'the AI visibility service did not answer'}
