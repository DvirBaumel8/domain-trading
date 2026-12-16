"""The on-sale guard and the Polar drift check (CR-avc-agency-page-only-on-sale-2026-12-14, items 2 and 3). Read-only, $0.

`problems(server)` checks the one registry of what is on sale (products.on_sale()) against what the site really does, in the
current environment, through the server in memory (no socket, no network, nothing fetched from Polar):
  - every entry has a pay-link key that /go/<key> serves as the interstitial page with exactly its checkout link;
  - every entry has a Buy button (a link to /go/<key>, or data-pay="<key>") on its page;
  - every entry has an order.paid delivery mapping (products.paid_info) of the same type and price;
  - no page shows a Buy button for a key that is not in the registry, and every known key not in it is a 404 at /go/.
`drift(registry, catalog)` compares the registry with a Polar catalog given as data (a list of non-archived products, the
shape of Polar's read-only product list). Nothing here calls Polar: whoever has a catalog passes it in.

    python3 ai-visibility-check/site/onsale.py      # the self-check: the guard in fixed states (CI's tests and golive_check)

The self-check runs the guard twice from a cleared environment: every switch unset (only the base check is on sale) and
AIVIS_AGENCY=1 with test-only product ids and links (the four packs too). It prints fixed words only, never a value.
"""
import contextlib
import io
import os
import re
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "..", "engine"), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import products  # noqa: E402

# Test-only values for the self-check (not Polar's ids or links: the real ones live only in the server's environment).
SELF_CHECK_AGENCY = {"AIVIS_AGENCY": "1",
                     **{f"AIVIS_AGENCY_PRODUCT_{n}": f"00000000-0000-4000-8000-0000000000{n:02d}" for n in products.AGENCY_SIZES},
                     **{f"AIVIS_AGENCY_LINK_{n}": f"https://buy.polar.sh/polar_cl_TEST-agency-pack-{n:02d}"
                        for n in products.AGENCY_SIZES}}
SELF_CHECK_STATES = (("unset", {}), ("agency", SELF_CHECK_AGENCY))
_BUTTON = re.compile(r'(?:href="/go/|data-pay=")([A-Za-z0-9]{1,40})["?]')


# ---- the server in memory (shared with tests/page_pins.py) ----------------------------------------------------------------
class Conn:
    """A fake socket for server.H: the request is read from memory and the answer written to memory."""
    def __init__(self, raw):
        self.inp, self.out = io.BytesIO(raw), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.inp if "r" in mode else self.out

    def sendall(self, b):
        self.out.write(b)

    def settimeout(self, t):
        pass

    def setsockopt(self, *a):
        pass


def http(server, method, path, body=b"", headers=None):
    """-> (status, head text, body bytes) of one request served by server.H in memory."""
    h = {"Host": "127.0.0.1:1", "Content-Length": str(len(body)), **(headers or {})}
    raw = (f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in h.items()) + "\r\n").encode() + body
    c = Conn(raw)
    server.H(c, ("127.0.0.1", 1), None)
    head, _, rest = c.out.getvalue().partition(b"\r\n\r\n")
    return int(head.split(b" ", 2)[1]), head.decode("latin-1"), rest


def known_keys():
    """Every pay-link key the code knows, on sale or not."""
    return (set(products.PAY_LINKS) | set(products.AGENCY_PAY_KEYS)
            | {products.MONTHLY_PAY_KEY, products.ACCURACY_PAY_KEY})


def pages(server):
    """The public HTML pages the server serves right now (a page behind an off switch answers 404 and is skipped)."""
    return ["/"] + sorted("/" + n for n in server.PUBLIC_FILES if n.endswith(".html") and n != "index.html")


# ---- the guard -------------------------------------------------------------------------------------------------------
def problems(server):
    """-> list of plain problems (empty = the registry, the /go/ keys, the Buy buttons and the delivery mapping agree)."""
    out = []
    reg = products.on_sale()
    keys = [e["key"] for e in reg]
    if len(set(keys)) != len(keys):
        out.append("a pay-link key is listed twice in the registry")
    if len({e["product_id"] for e in reg}) != len(reg):
        out.append("a product id is listed twice in the registry")
    shown = {}
    for p in pages(server):
        st, _, body = http(server, "GET", p)
        if st == 200:
            shown[p] = set(_BUTTON.findall(body.decode("utf-8", "replace")))
    for e in reg:
        k = e["key"]
        if not k or k not in known_keys():
            out.append(f"{e['name']}: no pay-link key")
            continue
        st, _, body = http(server, "GET", "/go/" + k)
        if st != 200 or server.go_page(e["link"]) != body:
            out.append(f"{k}: /go/{k} does not serve its checkout page")
        if k not in shown.get(e["page"], set()):
            out.append(f"{k}: no Buy button on {e['page']}")
        info = products.paid_info(e["product_id"])
        if info is None:
            out.append(f"{k}: no order.paid delivery mapping")
        elif info["type"] != e["type"] or info["price_usd"] != e["price_usd"] or info.get("reports") != e.get("reports"):
            out.append(f"{k}: the order.paid delivery mapping does not match the registry")
    for p, found in sorted(shown.items()):
        for k in sorted(found - set(keys)):
            out.append(f"{p}: Buy button for {k}, which is not on sale")
    for k in sorted(known_keys() - set(keys)):
        if http(server, "GET", "/go/" + k)[0] != 404:
            out.append(f"/go/{k} is served but {k} is not on sale")
    return out


# ---- the drift check (read-only; the catalog is data) -----------------------------------------------------------------
def drift(registry, catalog, ignore=()):
    """registry: products.on_sale() entries; catalog: Polar products as dicts ({"id", "is_archived", "prices": [...]} or a
    "price_usd"), archived ones allowed. -> list of problems: a registry product archived or missing in the catalog, a price
    that differs, and an active catalog product the registry does not sell (unless its id is in `ignore`: a product kept
    active in Polar on purpose while its switch is off)."""
    out = []
    active = {}
    for p in catalog or []:
        if isinstance(p, dict) and isinstance(p.get("id"), str):
            pid = p["id"].strip().lower()
            if p.get("is_archived"):
                active.setdefault(pid, None)
            else:
                active[pid] = p
    for e in registry:
        pid = e["product_id"].lower()
        if pid not in active:
            out.append(f"{e['key']}: on sale on the site but missing from the Polar catalog")
        elif active[pid] is None:
            out.append(f"{e['key']}: on sale on the site but archived in Polar")
        else:
            cents = catalog_cents(active[pid])
            if cents is not None and cents != e["price_usd"] * 100:
                out.append(f"{e['key']}: the site price differs from the Polar price")
    sold = {e["product_id"].lower() for e in registry} | {str(i).strip().lower() for i in ignore}
    for pid, p in sorted(active.items()):
        if p is not None and pid not in sold:
            out.append(f"Polar product {pid} is on sale with no Buy button on the site")
    return out


def catalog_cents(p):
    """The one-time price in cents of a catalog product: `price_usd`, or the first fixed price's price_amount; else None."""
    if isinstance(p.get("price_usd"), int) and not isinstance(p.get("price_usd"), bool):
        return p["price_usd"] * 100
    for pr in p.get("prices") or []:
        if isinstance(pr, dict) and isinstance(pr.get("price_amount"), int) and not pr.get("is_archived"):
            return pr["price_amount"]
    return None


# ---- the self-check (CI and golive_check) -----------------------------------------------------------------------------
def self_check():
    """-> {state name: problems} for SELF_CHECK_STATES, each from a cleared environment and a temp store."""
    import server
    import track
    res = {}
    for name, env in SELF_CHECK_STATES:
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(os.environ, {"AVC_RUN_DIR": tmp, **env}, clear=True), \
                mock.patch.object(server, "LOCAL_ORDERS", os.path.join(tmp, "orders")), \
                mock.patch.object(track, "data_dir", lambda: tmp), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            res[name] = problems(server)
    return res


def main():
    res = self_check()
    for name, found in res.items():
        print(f"on-sale guard ({name}): " + ("ok" if not found else "broken: " + "; ".join(found)))
    return 1 if any(res.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
