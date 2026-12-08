#!/usr/bin/env python3
"""No-breakage guard and proposal checker for Apify actors. Offline: reads files in this repo only.

  apify_compat.py snapshot <actor>...   write compat/<actor>.json from the actor folder (the only command that writes)
  apify_compat.py check [<actor>...]    fail (exit 1) if the folder breaks its baseline; no argument = every actor
  apify_compat.py proposal [<actor>...] validate proposals/<actor>.json and <actor>.README.md; no argument = every file there
"""
from __future__ import annotations

import ast
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPAT = ROOT / "compat"
PROPOSALS = ROOT / "proposals"

ALLOWED_KEYS = {"title", "description", "seoTitle", "seoDescription", "categories", "why", "source_urls", "price_note"}
CLAIM_WORDS = ["guaranteed", "#1", "best", "unlimited", "100%", "official", "real-time"]
REQUIRED_HEADINGS = ("Input", "Output", "Pricing")


def actors() -> list[str]:
    return sorted(p.parent.parent.name for p in ROOT.glob("*/.actor/actor.json"))


def _load(path: Path):
    return json.loads(path.read_text()) if path.is_file() else None


def _norm_type(t):
    return sorted(t) if isinstance(t, list) else t


def charge_events(folder: Path) -> list[str]:
    """Pay-per-event names the actor's src/ charges: charged_event_name='x' literals, plus the EVENTS constants of src/billing.py."""
    names: set[str] = set()
    for f in sorted((folder / "src").glob("*.py")):
        text = f.read_text()
        names.update(re.findall(r"charged_event_name\s*=\s*['\"]([^'\"]+)['\"]", text))
        if f.name == "billing.py":
            tree = ast.parse(text)
            consts = {}
            for n in tree.body:
                if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                    consts[n.targets[0].id] = n.value
            ev = consts.get("EVENTS")
            if isinstance(ev, (ast.Tuple, ast.List)):
                for e in ev.elts:
                    if isinstance(e, ast.Name) and isinstance(consts.get(e.id), ast.Constant):
                        names.add(consts[e.id].value)
                    elif isinstance(e, ast.Constant):
                        names.add(e.value)
    return sorted(names)


def snapshot_data(name: str) -> dict:
    folder = ROOT / name
    a = folder / ".actor"
    schema = _load(a / "input_schema.json") or {}
    props = {}
    for k, v in (schema.get("properties") or {}).items():
        p = {"type": _norm_type(v.get("type"))}
        if "default" in v:
            p["default"] = v["default"]
        if "enum" in v:
            p["enum"] = v["enum"]
        props[k] = p
    fields = {}
    ds = _load(a / "dataset_schema.json") or {}
    for k, v in ((ds.get("fields") or {}).get("properties") or {}).items():
        fields[k] = {"type": _norm_type(v.get("type"))}
    out = _load(a / "output_schema.json") or {}
    return {
        "actor": name,
        "version": (_load(a / "actor.json") or {}).get("version"),
        "input": {"properties": props, "required": sorted(schema.get("required") or [])},
        "output": {"dataset_fields": fields, "output_keys": sorted((out.get("properties") or {}).keys())},
        "charge_events": charge_events(folder),
    }


def snapshot(name: str) -> Path:
    COMPAT.mkdir(exist_ok=True)
    path = COMPAT / f"{name}.json"
    path.write_text(json.dumps(snapshot_data(name), indent=2, sort_keys=True) + "\n")
    return path


def check_actor(name: str) -> list[str]:
    base = _load(COMPAT / f"{name}.json")
    if base is None:
        return [f"{name}: no baseline compat/{name}.json (run snapshot)"]
    cur = snapshot_data(name)
    errs: list[str] = []
    bp, cp = base["input"]["properties"], cur["input"]["properties"]
    for k, b in bp.items():
        c = cp.get(k)
        if c is None:
            errs.append(f"{name}: input '{k}' removed or renamed")
            continue
        if c["type"] != b["type"]:
            errs.append(f"{name}: input '{k}' type changed")
        if c.get("default") != b.get("default") or ("default" in c) != ("default" in b):
            errs.append(f"{name}: input '{k}' default changed")
        for v in b.get("enum", []):
            if v not in c.get("enum", []) and "enum" in c:
                errs.append(f"{name}: input '{k}' enum lost a value")
                break
    old_req = set(base["input"]["required"])
    for k in cur["input"]["required"]:
        if k not in old_req:
            errs.append(f"{name}: input '{k}' added to required")
    bf, cf = base["output"]["dataset_fields"], cur["output"]["dataset_fields"]
    for k, b in bf.items():
        if k not in cf:
            errs.append(f"{name}: dataset field '{k}' removed")
        elif cf[k]["type"] != b["type"]:
            errs.append(f"{name}: dataset field '{k}' type changed")
    for k in base["output"]["output_keys"]:
        if k not in cur["output"]["output_keys"]:
            errs.append(f"{name}: output key '{k}' removed")
    for e in base["charge_events"]:
        if e not in cur["charge_events"]:
            errs.append(f"{name}: charge event '{e}' removed or renamed")
    return errs


def check(names: list[str] | None = None) -> list[str]:
    errs: list[str] = []
    for n in names or actors():
        if n not in actors():
            errs.append(f"{n}: not an actor folder")
        else:
            errs += check_actor(n)
    return errs


def _max_description() -> int:
    spec = importlib.util.spec_from_file_location("sync_store_meta", Path(__file__).with_name("sync-store-meta.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.MAX_DESCRIPTION


def _claim_hits(text: str, allow_realtime: bool) -> list[str]:
    hits = []
    for w in CLAIM_WORDS:
        if w == "real-time" and allow_realtime:
            continue
        if re.search(r"(?<![\w#%-])" + re.escape(w) + r"(?![\w-])", text, re.I):
            hits.append(w)
    if re.search(r"\b\d[\d,.]*\s*[kKmM]?\+?\s+(?:users|runs)\b", text, re.I):
        hits.append("user/run count")
    return hits


def _headings(md: str) -> set[str]:
    return {m.group(1).strip().lower() for m in re.finditer(r"^#{1,6}\s+(.+?)\s*#*\s*$", md, re.M)}


def _walk_strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, list):
        for i in v:
            yield from _walk_strings(i)
    elif isinstance(v, dict):
        for i in v.values():
            yield from _walk_strings(i)


def check_proposal(name: str) -> list[str]:
    errs: list[str] = []
    pj, pm = PROPOSALS / f"{name}.json", PROPOSALS / f"{name}.README.md"
    if name not in actors():
        return [f"{name}: not an actor folder"]
    if not pj.is_file() and not pm.is_file():
        return [f"{name}: no proposal file"]
    readme = ROOT / name / "README.md"
    cur_readme = readme.read_text() if readme.is_file() else ""
    allow_rt = bool(re.search(r"real-time", cur_readme, re.I))
    inputs = set((_load(ROOT / name / ".actor" / "input_schema.json") or {}).get("properties", {}))
    texts: list[tuple[str, str]] = []
    if pj.is_file():
        try:
            data = json.loads(pj.read_text())
        except ValueError:
            return [f"{name}.json: invalid JSON"]
        if not isinstance(data, dict):
            return [f"{name}.json: must be a JSON object"]
        for k in data:
            kl = k.lower()
            if k == "price_note":
                continue
            if "pric" in kl or "monetiz" in kl:
                errs.append(f"{name}.json: price key '{k}' not allowed (only price_note)")
            elif k not in ALLOWED_KEYS:
                errs.append(f"{name}.json: key '{k}' not allowed")
        d = data.get("description")
        if isinstance(d, str) and len(d) > _max_description():
            errs.append(f"{name}.json: description is {len(d)} chars, over {_max_description()}")
        for k, v in data.items():
            if k in ("why", "source_urls", "price_note"):
                continue
            texts += [(f"{name}.json {k}", s) for s in _walk_strings(v)]
        texts += [(f"{name}.json why", s) for s in _walk_strings(data.get("why"))]
    if pm.is_file():
        md = pm.read_text()
        texts.append((pm.name, md))
        have = _headings(md)
        for h in REQUIRED_HEADINGS:
            if h.lower() in _headings(cur_readme) and h.lower() not in have:
                errs.append(f"{pm.name}: heading '{h}' dropped")
    for label, t in texts:
        for tok in re.findall(r"`([^`\n]+)`", t):
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", tok) and tok not in inputs and _looks_like_input(tok):
                errs.append(f"{label}: `{tok}` is not an input of {name}")
        if not label.endswith(" why"):
            for w in _claim_hits(t, allow_rt):
                errs.append(f"{label}: claim '{w}' not allowed")
    return sorted(set(errs))


def _looks_like_input(tok: str) -> bool:
    """Backticked identifiers in camelCase or snake_case are taken as input names; plain words are not."""
    return bool(re.search(r"[a-z][A-Z]|_", tok))


def check_proposals(names: list[str] | None = None) -> list[str]:
    if names is None:
        names = sorted({p.name.split(".")[0] for p in PROPOSALS.glob("*") if p.suffix in (".json", ".md") and p.name != "README.md"}) if PROPOSALS.is_dir() else []
    errs: list[str] = []
    for n in names:
        errs += check_proposal(n)
    return errs


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("snapshot", "check", "proposal"):
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "snapshot":
        for n in rest or actors():
            if n not in actors():
                print(f"{n}: not an actor folder")
                return 1
            print(f"wrote {snapshot(n).relative_to(ROOT.parent)}")
        return 0
    errs = check(rest or None) if cmd == "check" else check_proposals(rest or None)
    for e in errs:
        print(e)
    if not errs:
        print(f"{cmd}: ok")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
