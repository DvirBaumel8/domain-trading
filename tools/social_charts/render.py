#!/usr/bin/env python3
"""Render branded PNG charts (and one MP4) from real repo data, each with a provenance sidecar.

    python3 tools/social_charts/render.py --out <dir> [--asof YYYY-MM-DD] [--repo .] [--no-video]
"""

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import charts  # noqa: E402
import sources as S  # noqa: E402
import video  # noqa: E402

SIZES = [(1080, 1080), (1600, 900)]


def today_jerusalem():
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo("Asia/Jerusalem")).date()
    except Exception:
        return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)).date()


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n")


def emit(out, rel, canvas, V, missing, dropped, asof, save=True, extra=None):
    """Save the PNG (unless save=False) and its sidecar `<file>.json` next to it."""
    path = Path(out) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if save:
        canvas.save(path)
    side = {"image": path.name, "size": [canvas.w, canvas.h], "asof": asof.isoformat(),
            "generated_by": "tools/social_charts/render.py",
            "values": [V[i] for i in canvas.drawn], "missing": missing, "dropped": dropped}
    side.update(extra or {})
    write_json(str(path) + ".json", side)


def load(repo, asof):
    D, st = {"asof": asof.isoformat()}, {}
    state, st["data/state.json"] = S.load_state(repo)
    D["state"] = state
    D["weeks"], D["port_vals"] = S.portfolio_series(state, asof) if state else ([], [])
    prices, st["docs/internal/pricing.md"] = S.load_pricing(repo)
    D["prices"] = prices
    D["listed"] = S.listed_total(prices, state) if prices else None
    D["views"], st["data/afternic-views.json"] = S.load_views(repo)
    D["bot_weeks"], D["bot_vals"], st["git log (commits per week)"] = S.commits_by_week(repo, asof)
    D["requests"], st["docs/requests (files filed)"] = S.requests_filed(repo)
    D["shadow_days"], D["shadow_vals"], st["shadow-log (origin/shadow-log runs)"] = S.load_shadow(repo, asof)
    D["avc_vals"], st["AVC sample run (raleigh-run-anon.json)"] = S.load_avc(repo)
    return D, st


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--asof", default=None, help="YYYY-MM-DD, default today (Asia/Jerusalem)")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--no-video", action="store_true")
    a = ap.parse_args(argv)
    asof = dt.date.fromisoformat(a.asof) if a.asof else today_jerusalem()
    out, repo = Path(a.out), Path(a.repo)
    out.mkdir(parents=True, exist_ok=True)
    D, sources = load(repo, asof)
    results = []

    def done(name, status, reason=""):
        results.append({"name": name, "status": status, "reason": reason})

    for w, h in SIZES:
        name = f"portfolio-weekly-{w}x{h}.png"
        if not D["weeks"]:
            done(name, "skipped", "no purchase rows joined to domains in data/state.json")
            continue
        c, V, miss, drop = charts.portfolio(w, h, D)
        emit(out, name, c, V, miss, drop, asof)
        done(name, "written")

    bots_ok = bool(D["bot_weeks"])
    bots_final = None
    for w, h in SIZES:
        name = f"bots-at-work-{w}x{h}.png"
        if not bots_ok:
            done(name, "skipped", "no git history readable for commits per week")
            continue
        c, V, miss, drop = charts.bots(w, h, D)
        emit(out, name, c, V, miss, drop, asof)
        done(name, "written")
        if (w, h) == (1600, 900):
            bots_final = (V, miss, drop)

    skipped_cards = []
    for d in (D["state"]["domains"] if D["state"] else []):
        dom = d["domain"]
        if dom not in D["prices"]:
            skipped_cards.append({"domain": dom, "reason": "no price in docs/internal/pricing.md"})
            continue
        dollars, line = D["prices"][dom]
        pv = S.file_value(f"price_{dom}", f"Listed price, {dom}", dollars, "dollars",
                          "docs/internal/pricing.md", f"line {line} (Today table)")
        for w, h in SIZES:
            name = f"cards/domain-card-{dom}-{w}x{h}.png"
            c, V, miss, drop = charts.card(w, h, D, dom, d.get("display_name", dom), pv, dollars)
            emit(out, name, c, V, miss, drop, asof)
            done(name, "written")
    for s in skipped_cards:
        done(f"cards/domain-card-{s['domain']}", "skipped", s["reason"])

    vname = "bots-at-work-1600x900.mp4"
    if a.no_video:
        done(vname, "skipped", "--no-video")
    elif not bots_ok:
        done(vname, "skipped", "bots-at-work chart skipped")
    elif not video.have_ffmpeg():
        done(vname, "skipped", "ffmpeg not found on PATH")
    else:
        ok, note, fc = video.render_video(out / vname, lambda r: charts.bots(1600, 900, D, r)[0],
                                          len(D["bot_weeks"]))
        if ok:
            V, miss, drop = bots_final
            extra = {"video": {"fps": video.FPS, "seconds": video.GROW_S + video.HOLD_S,
                               "note": "last frame equals bots-at-work-1600x900.png"}}
            emit(out, vname, fc, V, miss, drop, asof, save=False, extra=extra)
            done(vname, "written")
        else:
            done(vname, "skipped", note)

    write_json(out / "summary.json", {"asof": asof.isoformat(), "charts": results, "sources": sources,
                                      "skipped_cards": skipped_cards})
    print(f"social_charts, asof {asof.isoformat()}, out {out}")
    for r in results:
        print(f"  {r['status']:8} {r['name']}" + (f"  ({r['reason']})" if r["reason"] else ""))
    for k, v in sources.items():
        print(f"  source {v:8} {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
