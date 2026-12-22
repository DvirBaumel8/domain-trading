"""Customer-facing OpenAPI 3 specs for the three public RapidAPI listings (NOTE-rapidapi-openapi-public-docs-2026-12-16;
sitemap from NOTE-rapidapi-sitemap-hub-host-and-vm-recheck-2026-12-22).

`<api>/openapi.json` is the upstream contract RapidAPI Studio uses to call the backend. A RapidAPI customer calls the
listing's own host instead, so this script derives `<api>/openapi.public.json` from it: the same request body, row
schema, path and fixed `timeout=180` query parameter (the path the Hub code snippet shows customers, Gavriel's NOTE of
16 Dec ~10:12 IST), the public host, RapidAPI key headers, and the errors a customer can see. It names no backend host,
Studio secret or plan; outside the path itself it names no backend word. Gavriel uploads the public file in RapidAPI
Studio (a listing change: Dvir's yes).

Usage: python3 tools/rapidapi_public_openapi.py [--check]   (--check exits 1 when a committed file is out of date)
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Public host per listing (12 Dec RapidAPI launch pack, Gavriel's NOTEs of 16 and 22 Dec). The path is the upstream one: the Hub
# snippet sends customers to it on the RapidAPI host (Studio endpoint names are labels, not paths).
LISTINGS = {
    'rapidapi-bulk-domain-availability-checker': {
        'title': 'Bulk Domain Availability Checker',
        'host': 'bulk-domain-availability-checker4.p.rapidapi.com',
        'operationId': 'checkDomainAvailability',
        'summary': 'Check whether domain names are available to register',
        'cap_field': 'maxDomains',
        'cap_text': 'Optional cap on names in one request, 1 to {max}.',
        'item_word': 'name',
    },
    'rapidapi-bulk-dns-email-auth-checker': {
        'title': 'Bulk DNS & Email Auth Checker',
        'host': 'bulk-dns-email-auth-checker.p.rapidapi.com',
        'operationId': 'checkDnsEmailAuth',
        'summary': 'Check DNS, SPF, DKIM and DMARC records of domains',
        'cap_field': 'maxDomains',
        'cap_text': 'Optional cap on domains in one request, 1 to {max}.',
        'item_word': 'domain',
    },
    'rapidapi-sitemap-url-extractor': {
        'title': 'Sitemap URL Extractor',
        'host': 'sitemap-url-extractor3.p.rapidapi.com',
        'operationId': 'extractSitemapUrls',
        'summary': 'List the page URLs in the sitemaps of websites',
        'cap_field': 'maxUrlsPerSite',
        'cap_text': ('Optional. Stop after this many page URLs per start entry, and in total, 1 to {max} (at most 80 when '
                     'Check HTTP status is on, and lower on some plans). A larger value is rejected with 400, not clamped.'),
        'item_word': 'URL',
        'rows': ('One row per page URL found in the sitemaps, after the filters. statusCode and finalUrl are null unless '
                 'checkStatus is on.'),
        'about': ('Sitemaps are found in robots.txt and at common paths such as /sitemap.xml; sitemap indexes and .xml.gz '
                  'files are read too. Only public http and https addresses are fetched.'),
    },
}

ABOUT = ('Every lookup has a hard time limit, so a slow or dead upstream server gives a row with `error` set instead of a '
         'hanging request.')

# Words a customer-facing spec never contains outside its path (backend, secrets, plans).
FORBIDDEN = re.compile(r'apify|looped_kite|run-sync|RAPIDAPI_SECRET|INVALID_INPUTS|\bdataset\b|\bfree\b|\bbasic\b|'
                       r'proxy-secret|relay|\bactors?\b', re.I)

GATEWAY_ERROR = {
    'type': 'object',
    'required': ['message'],
    'properties': {'message': {'type': 'string', 'description': 'Text from the RapidAPI gateway'}},
}
API_ERROR = {
    'type': 'object',
    'required': ['error'],
    'properties': {'error': {
        'type': 'object',
        'required': ['message'],
        'properties': {
            'message': {'type': 'string'},
            'type': {'type': 'string', 'description': 'Machine-readable error type'},
            'code': {'type': 'string', 'description': 'Machine-readable error code'},
            'details': {'type': 'object', 'description': 'Extra facts, may be empty'},
        },
    }},
}


def _clean(text: str) -> str:
    text = text.replace(' and saved to INVALID_INPUTS', '')
    text = text.replace('are written to the dataset', 'are returned')
    text = text.replace('for a lighter run', 'for a faster request')
    text = text.replace('stops the run with a message', 'is rejected with 400')
    text = text.replace('fails the run at once with', 'is rejected with 400 and')
    return text


def _clean_schema(node):
    if isinstance(node, dict):
        return {k: (_clean(v) if k == 'description' and isinstance(v, str) else _clean_schema(v)) for k, v in node.items()}
    if isinstance(node, list):
        return [_clean_schema(v) for v in node]
    return node


def _resp(desc, schema_ref, example):
    return {'description': desc, 'content': {'application/json': {
        'schema': {'$ref': f'#/components/schemas/{schema_ref}'}, 'examples': {'example': {'value': example}}}}}


def build(name: str) -> dict:
    meta = LISTINGS[name]
    up = json.loads((ROOT / name / 'openapi.json').read_text())
    (path, item), = up['paths'].items()
    op = item['post']
    timeout, = copy.deepcopy([p for p in op['parameters'] if p['name'] == 'timeout'])
    timeout['description'] = 'Required, always 180 (seconds), as in the code snippet.'
    body = copy.deepcopy(op['requestBody'])
    schema = _clean_schema(body['content']['application/json']['schema'])
    cap = schema['properties'][meta['cap_field']]
    cap['description'] = meta['cap_text'].format(max=cap['maximum'])
    if 'rows' not in meta:
        cap['description'] += (f" A request with more unique {meta['item_word']}s than this value, or than the limit of "
                               "your plan, is rejected with 400; nothing is truncated.")
    body['content']['application/json']['schema'] = schema
    rows = copy.deepcopy(op['responses']['201']['content']['application/json'])
    rows['schema'] = _clean_schema(rows['schema'])
    ok_desc = meta.get('rows') or (f"One row per checked {meta['item_word']}, in input order. A {meta['item_word']} whose "
                                   "lookups did not finish in time is still a row, with `error` set.")
    doc = {
        'openapi': '3.0.3',
        'info': {
            'title': meta['title'],
            'version': up['info']['version'],
            'description': (
                f"{meta['summary']}. Send a JSON body to POST {path}?timeout=180 with your RapidAPI key; the answer is a JSON "
                f"array with one row per {meta['item_word']}. {meta.get('about', ABOUT)} Limits per request depend "
                "on your plan; see the Pricing tab."),
        },
        'servers': [{'url': f"https://{meta['host']}"}],
        'security': [{'RapidAPIKey': [], 'RapidAPIHost': []}],
        'paths': {path: {'post': {
            'operationId': meta['operationId'],
            'summary': meta['summary'],
            'description': 'Request body at most 256 KiB.',
            'parameters': [timeout],
            'requestBody': body,
            'responses': {
                '201': {'description': ok_desc, 'content': {'application/json': rows}},
                '400': _resp('Invalid or over-limit input (for example more items than your plan allows, or no valid '
                             'item). Nothing is checked and nothing is truncated.', 'ApiError',
                             {'error': {'type': 'invalid-input', 'message': 'The request could not be processed. '
                                        'Check the input and the limits of your plan.'}}),
                '401': _resp('Missing or invalid RapidAPI key.', 'GatewayError',
                             {'message': 'Invalid API key. Go to https://docs.rapidapi.com/docs/keys for more info.'}),
                '403': _resp('Not subscribed to this API.', 'GatewayError',
                             {'message': 'You are not subscribed to this API.'}),
                '408': _resp('The request ran out of time upstream. Send fewer items and try again.', 'ApiError',
                             {'error': {'type': 'timeout', 'message': 'The request took too long. Send fewer items.'}}),
                '429': _resp('Your plan\'s request quota or rate limit is used up.', 'GatewayError',
                             {'message': 'You have exceeded the rate limit per second for your plan.'}),
                '504': _resp('Gateway timeout (180 s). Send fewer items and try again.', 'GatewayError',
                             {'message': 'The request to the API has timed out. Please try again later.'}),
            },
        }}},
        'components': {
            'securitySchemes': {
                'RapidAPIKey': {'type': 'apiKey', 'in': 'header', 'name': 'X-RapidAPI-Key',
                                'description': 'Your RapidAPI application key'},
                'RapidAPIHost': {'type': 'apiKey', 'in': 'header', 'name': 'X-RapidAPI-Host',
                                 'description': f"Always {meta['host']}"},
            },
            'schemas': {'ApiError': API_ERROR, 'GatewayError': GATEWAY_ERROR},
        },
    }
    leaks = sorted({m.group(0).lower() for m in FORBIDDEN.finditer(json.dumps(doc).replace(path, '<path>'))})
    if leaks:
        raise ValueError(f'{name}: public spec would contain {leaks}')
    return doc


def render(name: str) -> str:
    return json.dumps(build(name), indent=2, ensure_ascii=False) + '\n'


def main(argv) -> int:
    stale = []
    for name in LISTINGS:
        out = ROOT / name / 'openapi.public.json'
        text = render(name)
        if '--check' in argv:
            if not out.exists() or out.read_text() != text:
                stale.append(str(out.relative_to(ROOT)))
        else:
            out.write_text(text)
    for s in stale:
        print(f'out of date: {s} (run python3 tools/rapidapi_public_openapi.py)')
    return 1 if stale else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
