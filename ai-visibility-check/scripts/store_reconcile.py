#!/usr/bin/env python3
"""After the SQLite cutover (DOM amendment 3): check every Polar order of the last 30 days against the order store.

  store_reconcile.py --polar-file orders.json [--db /data/avc.sqlite] [--days 30] [--alert]
  store_reconcile.py --polar-live [--db ...]        (reads the Polar order list; needs POLAR_API_TOKEN, read-only GET)

`--polar-file` is a JSON list of Polar orders (or the `items` of a Polar list response): each has `id`, `created_at`, optionally `status`.
For each paid order inside the window the script looks for it in `purchases/<id>.json` (the payment ledger), in `events/*.json` (the
webhook payload kept with the event) and in `orders/*.json` (`paid_ref`). Not in `purchases/` is a gap: MISSING when it is nowhere, PARTIAL
when only an event or an order has it. Prints one line per gap (opaque Polar ids only, never an email), sends one alert with --alert
(the same ORDER_ALERT_WEBHOOK_URL as the server), exits 1 on any gap, 0 when every order is accounted for. Reads the store only."""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "site")))
sys.path.insert(0, HERE)
import store_sqlite  # noqa: E402
import backup_db  # noqa: E402  (post_alert, http_call)

PAID = ("paid", "partially_refunded", "refunded")


def clean_ref(v, limit=60):
    return re.sub(r"[^A-Za-z0-9_-]", "", str(v or ""))[:limit]


def parse_time(s):
    d = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=datetime.timezone.utc)


def fetch_live(token, days, now, call=None):
    """Read-only walk of Polar's order list, newest first, until the window ends. -> list of order dicts."""
    call = call or backup_db.http_call
    out, page = [], 1
    while True:
        st, body = call(urllib.request.Request(f"https://api.polar.sh/v1/orders/?page={page}&limit=100&sorting=-created_at",
                                               headers={"Authorization": "Bearer " + token, "Accept": "application/json",
                                                        "User-Agent": "aivis-reconcile"}), 30)
        if st != 200:
            raise RuntimeError(f"Polar order list failed ({st})")
        j = json.loads(body)
        items = j.get("items", [])
        out += items
        last = items and parse_time(items[-1].get("created_at", now.isoformat())) < now - datetime.timedelta(days=days)
        if not items or last or page >= int((j.get("pagination") or {}).get("max_page", 1)):
            return out
        page += 1


def store_index(st):
    """-> (refs in purchases, refs in events, refs in orders)."""
    purchases = {p[len("purchases/"):-len(".json")] for p in st.list_prefix("purchases/") if p.endswith(".json")}
    events, orders = set(), set()
    for p in st.list_prefix("events/"):
        rec = st.get(p)[0]
        d = (rec or {}).get("data") if isinstance(rec, dict) else None
        if isinstance(d, dict) and d.get("id"):
            events.add(clean_ref(d["id"]))
    for p in st.list_prefix("orders/"):
        o = st.get(p)[0]
        if isinstance(o, dict) and o.get("paid_ref"):
            orders.add(clean_ref(o["paid_ref"]))
    return purchases, events, orders


def reconcile(st, polar_orders, now=None, days=30):
    """-> {"checked": n, "ok": n, "missing": [ids], "partial": [(id, where)]}."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    purchases, events, orders = store_index(st)
    res = {"checked": 0, "ok": 0, "missing": [], "partial": []}
    for o in polar_orders:
        ref = clean_ref(o.get("id"))
        if not ref or str(o.get("status", "paid")).lower() not in PAID:
            continue
        try:
            if parse_time(o["created_at"]) < now - datetime.timedelta(days=days):
                continue
        except (KeyError, ValueError):
            pass                   # no usable date: check it anyway
        res["checked"] += 1
        if ref in purchases:
            res["ok"] += 1
            continue
        where = [n for n, s in (("events", events), ("orders", orders)) if ref in s]
        if where:
            res["partial"].append((ref, "+".join(where)))
        else:
            res["missing"].append(ref)
    return res


def lines(res):
    out = [f"checked {res['checked']} Polar orders: {res['ok']} in purchases/"]
    out += [f"MISSING {r}: not in purchases/, events/ or orders/" for r in res["missing"]]
    out += [f"PARTIAL {r}: not in purchases/, found in {w}" for r, w in res["partial"]]
    out.append("RESULT: " + ("OK, every order is accounted for" if not (res["missing"] or res["partial"])
                             else f"{len(res['missing'])} missing, {len(res['partial'])} partial"))
    return out


def main(argv=None, alert=backup_db.post_alert, now=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db")
    ap.add_argument("--polar-file")
    ap.add_argument("--polar-live", action="store_true")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--alert", action="store_true", help="send one alert when there is a gap")
    a = ap.parse_args(argv)
    if bool(a.polar_file) == a.polar_live:
        ap.error("give exactly one of --polar-file and --polar-live")
    now = now or datetime.datetime.now(datetime.timezone.utc)
    if a.polar_file:
        with open(a.polar_file, encoding="utf-8") as f:
            data = json.load(f)
        orders = data.get("items", []) if isinstance(data, dict) else data
    else:
        token = os.environ.get("POLAR_API_TOKEN", "").strip()
        if not token:
            ap.error("POLAR_API_TOKEN is not set")
        orders = fetch_live(token, a.days, now)
    res = reconcile(store_sqlite.SqliteStore(a.db), orders, now, a.days)
    print("\n".join(lines(res)))
    gap = bool(res["missing"] or res["partial"])
    if gap and a.alert:
        alert("[AVC] store reconcile: " + "; ".join(lines(res)[1:-1])[:900])
    return 1 if gap else 0


if __name__ == "__main__":
    sys.exit(main())
