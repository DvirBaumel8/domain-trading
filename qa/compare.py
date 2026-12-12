#!/usr/bin/env python3
"""Diff $QA_STATE/results.json against qa/baseline.json. Prints regressions; exit 1 if any.

  regression = baseline pass -> now fail | scenario missing from this run | NEW scenario that fails | slowdown > 2x (and > 1 s absolute)
  a baseline entry with status "known_fail" (+ "reason") is expected to fail: not a regression; if it passes now it is reported as FIXED.
  --update  rewrite baseline.json from the current results (keeps existing known_fail reasons for scenarios that still fail)
"""
import json, os, sys

QA = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(QA, "baseline.json")


def state_dir():
    return os.path.realpath(os.environ.get("QA_STATE") or os.path.join(QA, ".state", "current"))


def load_results():
    with open(os.path.join(state_dir(), "results.json")) as f:
        d = json.load(f)
    return {r["id"]: r for r in d["results"]}, d.get("summary", {})


def main(argv):
    try:
        cur, summary = load_results()
    except OSError:
        print("REGRESSIONS: no results.json (scenarios did not run)")
        return 1
    if not cur:
        print("REGRESSIONS: zero scenarios ran")
        return 1
    base = json.load(open(BASE))["scenarios"] if os.path.exists(BASE) else {}
    if "--update" in argv:
        out = {}
        for i, r in sorted(cur.items()):
            old = base.get(i, {})
            if r["status"] == "fail":
                out[i] = {"status": "known_fail", "duration": r["duration"], "reason": old.get("reason") or "TODO: " + r["notes"][:160]}
            else:
                out[i] = {"status": r["status"], "duration": r["duration"]}
        json.dump({"note": "qa baseline; regenerate with: python3 qa/compare.py --update", "scenarios": out}, open(BASE, "w"), indent=1)
        print("baseline updated:", len(out), "scenarios")
        return 0
    reg, fixed, notes = [], [], []
    for i, b in base.items():
        r = cur.get(i)
        if r is None:
            reg.append(f"MISSING   {i}: in baseline, not run now")
            continue
        if b["status"] == "pass" and r["status"] == "fail":
            reg.append(f"PASS->FAIL {i}: {r['notes'][:200]}")
        elif b["status"] == "pass" and r["status"] == "skip":
            notes.append(f"skipped   {i}: {r['notes'][:120]}")
        elif b["status"] == "known_fail" and r["status"] == "pass":
            fixed.append(f"FIXED     {i} (was: {b.get('reason', '')[:100]})")
        if r["status"] == "pass" and b.get("duration", 0) > 0 and r["duration"] > 2 * b["duration"] and r["duration"] - b["duration"] > 1.0:
            reg.append(f"SLOWER    {i}: {b['duration']}s -> {r['duration']}s (>2x)")
    for i, r in cur.items():
        if i not in base:
            (reg if r["status"] == "fail" else notes).append(f"NEW       {i}: {r['status']} {r['notes'][:150]}")
    print("scenarios: %s total, %s pass, %s fail, %s skip; fake AI calls %s; would-have-cost $%s" % (
        summary.get("total"), summary.get("pass"), summary.get("fail"), summary.get("skip"), summary.get("fake_calls"), summary.get("would_have_cost_usd")))
    for l in notes + fixed:
        print("  " + l)
    known = [i for i, b in base.items() if b["status"] == "known_fail" and cur.get(i, {}).get("status") == "fail"]
    for i in known:
        print(f"  known-fail {i}: {base[i].get('reason', '')[:140]}")
    if reg:
        print("REGRESSIONS (%d):" % len(reg))
        for l in reg:
            print("  " + l)
        return 1
    print("no regressions")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
