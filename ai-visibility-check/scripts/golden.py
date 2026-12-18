#!/usr/bin/env python3
"""AVC golden set: replay stored answers through the real report code, write HTML, PDF and numbers. $0, no network.

  python3 ai-visibility-check/scripts/golden.py --out DIR [--case ID ...] [--update-expected]
"""
import argparse
import copy
import csv
import datetime
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.normpath(os.path.join(HERE, "..", "engine"))
sys.path.insert(0, ENGINE)

FIX = os.path.join(ENGINE, "tests", "fixtures")
GOLDEN = os.path.join(FIX, "golden")
DATE = "2026-12-04"
SCHEMA = "avc-golden/1"
PIN_KEYS = ("kind", "niche", "city", "target", "has_register", "questions", "answers_total", "answers_blank",
            "answers_counted", "engines", "target_hits", "score", "other_businesses", "register", "findings", "status")


def load_cases():
    with open(os.path.join(GOLDEN, "cases.json"), encoding="utf-8") as f:
        return json.load(f)["cases"]


def load_answers(case):
    """-> (fixture dict, answers with the case's blanking applied, roster names)."""
    with open(os.path.join(FIX, case["fixture"]), encoding="utf-8") as f:
        fx = json.load(f)
    answers = copy.deepcopy(fx["answers"])
    blank = case.get("blank")
    if blank:
        for a in answers:
            if a["provider"] == blank["provider"]:
                a["text"] = ""
    roster = []
    if case.get("roster"):
        with open(os.path.join(FIX, case["roster"]), encoding="utf-8") as f:
            roster = [r["name"] for r in csv.DictReader(f)]
    return fx, answers, roster


def _fixed_pdf_date(when=datetime.datetime(2026, 12, 4, tzinfo=datetime.timezone.utc)):
    """Make fpdf2 stamp a fixed creation date so the PDF bytes repeat."""
    import fpdf
    orig = fpdf.FPDF.__init__

    def init(self, *a, **k):
        orig(self, *a, **k)
        self.creation_date = when
    fpdf.FPDF.__init__ = init
    return lambda: setattr(fpdf.FPDF, "__init__", orig)


def numbers(case, fx, answers, result):
    """The summary numbers, from the same result object the renderers get."""
    from aivis.score import other_businesses
    s = result.score
    engines = {}
    for a in answers:
        e = engines.setdefault(a["provider"], {"answers": 0, "blank": 0})
        e["answers"] += 1
        e["blank"] += not a["text"].strip()
    for p in s.providers:
        e = engines[p.provider]
        e["target_hits"], e["rate"] = p.target_hits, round(p.rate, 4)
    for e in engines.values():
        e["counted"] = e["answers"] - e["blank"]  # the denominator the report shows for this engine
    others = other_businesses(result.records, result.target)  # the report's own list (C5): target excluded
    return {
        "case": case["id"], "kind": case["kind"], "provenance": case["provenance"], "niche": case["niche"],
        "city": result.city, "target": result.target, "has_register": bool(result.has_register),
        "questions": len(result.prompts), "answers_total": len(answers),
        "answers_blank": sum(e["blank"] for e in engines.values()), "answers_counted": s.total_answers,
        "engines": dict(sorted(engines.items())), "target_hits": sum(p.target_hits for p in s.providers),
        "score": s.score, "other_businesses": len(others),
        "register": {"confirmed": sum(1 for o in others if o[3]), "named": len(others)} if result.has_register else None,
        "findings": len(result.findings),
    }


def run_case(case, out):
    from aivis import report_pdf, report_pro
    from aivis.audit import result_from_saved
    from aivis.niches import get_niche
    fx, answers, roster = load_answers(case)
    d = os.path.join(out, case["id"])
    os.makedirs(d, exist_ok=True)
    result = result_from_saved(get_niche(case["niche"]), fx["city"], case["target"], answers, roster)
    # score_audit builds competitors from a set, so equal counts come out in hash order (differs per process).
    # Sort ties by name here so the golden PDF repeats; production code is left alone (see the PR notes).
    result.score.competitors = sorted(result.score.competitors, key=lambda c: (-c[1], c[0]))
    summ = {"schema": SCHEMA, **numbers(case, fx, answers, result), "status": "rendered",
            "engine_calls": 0, "spent_usd": 0}
    html = report_pro.render(result, sample=False, date=DATE).encode("utf-8")
    pdf = report_pdf.build(result, DATE, "AI Visibility Check")
    files = {}
    for name, data in (("report.html", html), ("report.pdf", pdf)):
        with open(os.path.join(d, name), "wb") as f:
            f.write(data)
        files[name] = hashlib.sha256(data).hexdigest()
    summ["files"] = sorted(files)
    summ["sha256"] = files
    return summ, d


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True, timeout=10).stdout.strip() or None
    except Exception:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True)
    ap.add_argument("--case", action="append")
    ap.add_argument("--update-expected", action="store_true")
    args = ap.parse_args(argv)
    cases = load_cases()
    if args.case:
        unknown = set(args.case) - {c["id"] for c in cases}
        if unknown:
            print("unknown case: " + ", ".join(sorted(unknown)), file=sys.stderr)
            return 2
        cases = [c for c in cases if c["id"] in args.case]
    os.makedirs(args.out, exist_ok=True)
    undo = _fixed_pdf_date()
    rows, failed = [], False
    try:
        for c in cases:
            try:
                summ, d = run_case(c, args.out)
            except Exception as e:      # a case that cannot render is reported, the run goes on
                failed = True
                summ, d = {"schema": SCHEMA, "case": c["id"], "kind": c["kind"], "status": "failed",
                           "error": type(e).__name__ + ": " + str(e)[:200]}, os.path.join(args.out, c["id"])
                os.makedirs(d, exist_ok=True)
            write_json(os.path.join(d, "summary.json"), summ)
            rows.append(summ)
    finally:
        undo()
    keys = ("case", "kind", "score", "answers_total", "answers_blank", "target_hits", "other_businesses", "status")
    overall = {"schema": SCHEMA, "commit": commit(), "cases": [{k: r.get(k) for k in keys} for r in rows]}
    path = os.path.join(args.out, "golden-summary.json")
    write_json(path, overall)
    if args.update_expected:
        if failed or args.case:
            print("not updating expected.json: run all cases and fix failures first", file=sys.stderr)
            return 1
        exp = {r["case"]: {k: r[k] for k in PIN_KEYS} for r in rows}
        write_json(os.path.join(GOLDEN, "expected.json"), exp)
    print(path)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
