"""Copy the named pure functions from the Apify actors into src/looped_kite_mcp/_vendored/ (CR-dist-3 part A).

    python scripts/sync_core.py          # write the copies and _vendored/MANIFEST.json
    python scripts/sync_core.py --check  # exit 1 when an actor source or a copy drifted

Each named top-level definition is cut out of the actor file by its exact source lines (ast), so a change to any
other part of the actor file is not drift. MANIFEST.json records the sha256 of every copied block and of every
written file; the drift test re-runs the cut and compares both. Stdlib only, no network.
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent              # mcp-server/
REPO = HERE.parent                                          # the monorepo root
OUT = HERE / 'src' / 'looped_kite_mcp' / '_vendored'

# (vendored module, header imports, [(actor source relative to REPO, [top-level names])])
PLAN = [
    ('email_core.py', 'from __future__ import annotations\nimport re\n', [
        ('apify-actors/bulk-dns-email-auth-checker/src/core.py',
         ['LABEL_RE', 'normalize_domain']),
        ('apify-actors/shared/dns.py', ['unquote_txt', 'parse_mx', 'is_null_mx']),
        ('apify-actors/bulk-dns-email-auth-checker/src/core.py',
         ['analyse_spf', 'analyse_dmarc', 'email_score', 'dkim_has_key']),
        ('apify-actors/bulk-dns-email-auth-checker/src/doh.py', ['DOH_ENDPOINTS']),
    ]),
    ('link_core.py', 'from __future__ import annotations\n\nimport re\nfrom html.parser import HTMLParser\n'
                     'from urllib.parse import urldefrag, urljoin, urlsplit, urlunsplit\n'
                     'from urllib.robotparser import RobotFileParser\n', [
        ('apify-actors/broken-link-auditor/src/core.py',
         ['MAX_REDIRECTS', 'normalize_url', 'parse_robots', 'robots_sitemaps', '_Links', 'extract_links', 'categorize']),
    ]),
    ('ssrf.py', 'from __future__ import annotations\n\nimport ipaddress\n', [
        ('apify-actors/shared/ssrf_guard.py', ['MESSAGE', '_UNIQUE_LOCAL', 'ip_blocked']),
    ]),
]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _names(node: ast.stmt) -> list[str]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [t.id for t in node.targets if isinstance(t, ast.Name)]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []


def extract(source: str, names: list[str]) -> dict[str, str]:
    """{name: exact source block} for each top-level name; KeyError when a name is missing."""
    lines = source.splitlines(keepends=True)
    found = {}
    for node in ast.parse(source).body:
        for n in _names(node):
            if n in names:
                start = min([node.lineno] + [d.lineno for d in getattr(node, 'decorator_list', [])])
                found[n] = ''.join(lines[start - 1:node.end_lineno])
    missing = [n for n in names if n not in found]
    if missing:
        raise KeyError(f'not found in source: {missing}')
    return found


def render(repo: Path = REPO) -> tuple[dict[str, str], dict]:
    """({file name: text}, manifest) built from the actor sources under `repo`."""
    files, manifest = {}, {'files': {}}
    for out_name, header, sources in PLAN:
        parts, blocks = [], []
        for rel, names in sources:
            found = extract((repo / rel).read_text(encoding='utf-8'), names)
            for n in names:
                parts.append(found[n].rstrip('\n') + '\n')
                blocks.append({'source': rel, 'name': n, 'sha256': sha(found[n])})
        text = ('"""Vendored by scripts/sync_core.py. Do not edit: change the actor source and re-run the script."""\n'
                + header + '\n\n' + '\n\n'.join(parts))
        files[out_name] = text
        manifest['files'][out_name] = {'sha256': sha(text), 'blocks': blocks}
    return files, manifest


def drift(repo: Path = REPO, out: Path = OUT) -> list[str]:
    """Human-readable drift list; empty means the copies match the actor sources and the manifest."""
    problems = []
    try:
        manifest = json.loads((out / 'MANIFEST.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return ['MANIFEST.json missing or unreadable']
    try:
        files, fresh = render(repo)
    except (OSError, KeyError, SyntaxError) as e:
        return [f'actor source unreadable: {e}']
    for name, text in files.items():
        rec = manifest['files'].get(name, {})
        if rec.get('blocks') != fresh['files'][name]['blocks']:
            problems.append(f'{name}: actor source changed since the last sync')
        try:
            current = (out / name).read_text(encoding='utf-8')
        except OSError:
            problems.append(f'{name}: vendored copy missing')
            continue
        if sha(current) != rec.get('sha256'):
            problems.append(f'{name}: vendored copy edited by hand')
        elif current != text:
            problems.append(f'{name}: vendored copy differs from the actor source')
    return problems


def write(repo: Path = REPO, out: Path = OUT) -> None:
    files, manifest = render(repo)
    out.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (out / name).write_text(text, encoding='utf-8')
    (out / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    if '--check' in sys.argv[1:]:
        p = drift()
        print('\n'.join(p) or 'vendored copies match the actor sources')
        sys.exit(1 if p else 0)
    write()
    print(f'wrote {OUT}')
