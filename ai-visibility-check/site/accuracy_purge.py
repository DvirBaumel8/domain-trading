"""R1 retention (CR-R1-ACCURACY D9): the typed facts of an R1 order are kept only for the report.

- An UNPAID R1 intake older than 30 days is deleted: the record, its token mapping, its email index entry and its intake ref.
- A DELIVERED (ready) R1 order older than 12 months after delivery is deleted with its report files, its kept answers and its
  token mapping.
The purchase record (no typed facts) stays. One step of server.maintenance_tick, only with AVC_ACCURACY=1. A deletion on
request uses the same function (delete_order). The clock is injectable (`now`: a datetime or a function returning one).
Never reads or writes anything but order-store paths; sends nothing."""
import datetime
import hashlib
import re

import delivery
import products

UNPAID_DAYS = 30
DELIVERED_DAYS = 365            # 12 months
_OID = re.compile(r"[A-Za-z0-9_-]{3,40}")


def _email_key(email):
    return hashlib.sha256(str(email).strip().lower().encode()).hexdigest()[:32]


def _clean_ref(v, limit=60):
    return re.sub(r"[^A-Za-z0-9_-]", "", str(v or ""))[:limit]


def _when(iso):
    try:
        return datetime.datetime.fromisoformat(iso or "")
    except (TypeError, ValueError):
        return None


def _age_days(iso, now):
    t = _when(iso)
    if t is None:
        return None
    try:
        return (now - t).total_seconds() / 86400
    except TypeError:                   # naive vs aware: compare as naive local times
        return (now.replace(tzinfo=None) - t.replace(tzinfo=None)).total_seconds() / 86400


def delete_order(store, o):
    """Delete every store path that holds the typed facts of this R1 order (also used for a deletion on request).
    The purchase record and the refund task stay. Returns the number of files removed."""
    oid, n = str(o.get("order_id") or ""), 0
    if not _OID.fullmatch(oid) or o.get("order_type") != "accuracy":
        return 0

    def rm(path):
        nonlocal n
        try:
            n += bool(store.delete(path))
        except Exception:
            pass

    tok = o.get("token")
    if isinstance(tok, str) and tok:
        rm(f"tokens/{delivery._tkey(tok)}.json")
    email = str(o.get("email") or "")
    if email:
        ek = _email_key(email)
        idx = (store.get(f"index/{ek}.json")[0]) or {}
        left = [i for i in idx.get("order_ids", []) if isinstance(i, str) and i != oid]
        if left:
            store.put(f"index/{ek}.json", {"order_id": left[-1], "order_ids": left}, overwrite=True)
        else:
            rm(f"index/{ek}.json")
    ref = _clean_ref(o.get("paid_ref"))
    if ref and ((store.get(f"intake_refs/{ref}.json")[0] or {}).get("order_id") == oid):
        rm(f"intake_refs/{ref}.json")
    for path in list(store.list_prefix(f"reports/{oid}")):
        rm(path)
    rm(f"answers/{oid}.json")
    rm(f"orders/{oid}.json")
    return n


def purge(store, now=None):
    """-> the order ids deleted. Nothing with AVC_ACCURACY off. One bad record never stops the rest."""
    if not products.accuracy_on():
        return []
    t = now() if callable(now) else (now or datetime.datetime.now())
    gone = []
    for o in delivery.list_orders(store):
        if o.get("order_type") != "accuracy":
            continue
        try:
            if o.get("paid") is not True:
                age, limit = _age_days(o.get("created_at"), t), UNPAID_DAYS
            elif o.get("status") == "ready":
                age, limit = _age_days(o.get("status_at"), t), DELIVERED_DAYS
            else:
                continue
            if age is not None and age > limit and delete_order(store, o):
                gone.append(o["order_id"])
        except Exception:
            continue
    return gone
