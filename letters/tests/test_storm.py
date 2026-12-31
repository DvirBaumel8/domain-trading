"""Thousands of orders while PayPal, the printer and our own server fail at random. The two services remember what truly happened, and the rules are checked against that:
at most one payment kept, at most one letter for it, never a letter without money, never money without a letter, a refund, or a person who is told."""
import os, random, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app  # noqa: F401  (finds opslog)
import config
import opslog
import vendors
from service import Busy, Service
from store import Store
from tests.test_letters import GOOD, Clock

ORDERS = int(os.environ.get("STORM_ORDERS", "250"))


class Crash(BaseException):
    """Our server died here: nothing after this line ran."""


class World:
    """The truth about money and paper."""
    def __init__(self, seed):
        self.r, self.calm = random.Random(seed), False
        self.payments, self.printed = {}, {}         # payment id: {order, approved, captured, refunded, held}; printer key: [times]

    def weather(self, act):
        """Runs `act`, or fails before it, after it, or kills us before or after it."""
        luck = 1 if self.calm else self.r.random()
        if luck < .07:
            raise vendors.Unclear("before")
        if luck < .09:
            raise Crash
        out = act()
        if luck < .17:
            raise vendors.Unclear("after")
        if luck < .19:
            raise Crash
        return out


class PayPal:
    def __init__(self, world):
        self.w = world

    def create(self, order, back, cancel, card=True):
        def act():
            pid = f"P{len(self.w.payments)}"
            self.w.payments[pid] = {"order": order["id"], "approved": False, "captured": False, "refunded": False, "held": False}
            return pid, "https://www.paypal.com/x"
        return self.w.weather(act)

    def capture(self, order):
        def act():
            p = self.w.payments[order["payment_id"]]
            if not p["approved"]:
                return False
            if not p["captured"]:
                if self.w.r.random() < .05:
                    raise vendors.Declined("no")
                p["captured"], p["held"] = True, self.w.r.random() < .1
            if p["held"]:
                raise vendors.Held("x")
            return True
        return self.w.weather(act)

    def lookup(self, order):
        def act():
            p = self.w.payments[order["payment_id"]]
            if p["captured"] and p["held"]:
                raise vendors.Held("x")
            return p["captured"]
        return self.w.weather(act)

    def refund(self, order):
        def act():
            p = self.w.payments[order["payment_id"]]
            if not p["captured"]:
                raise vendors.Refused("no payment")
            p["refunded"] = True
        return self.w.weather(act)


class Printer:
    def __init__(self, world, clock):
        self.w, self.clock = world, clock

    def post(self, order, pdf):
        def act():
            made = self.w.printed.setdefault(order["id"], [])
            if not made or self.clock.t - made[-1] > 86400:          # the printer forgets an idempotency key after a day
                if not made and self.w.r.random() < .05:
                    raise vendors.Refused("bad address")
                made.append(self.clock.t)
            return {"letter_id": "ltr_1", "tracking": "", "expected": ""}
        return self.w.weather(act)

    def tracking(self, letter_id):
        return self.w.weather(lambda: "9407")

    def seen(self, letter_id):
        return {"in_transit"}


class Storm(unittest.TestCase):
    def setUp(self):
        for name in ("log", "alert"):
            was = getattr(opslog, name)
            setattr(opslog, name, lambda *a, **k: None)
            self.addCleanup(setattr, opslog, name, was)

    def test_no_money_and_no_letter_is_ever_lost(self):
        ends = {}
        for seed in range(ORDERS):
            with self.subTest(seed=seed):
                status = self.one(seed)
                ends[status] = ends.get(status, 0) + 1
        self.assertGreater(ends.get("mailed", 0), ORDERS // 5)
        self.assertGreater(ends.get("refunded", 0), 0)

    def test_one_broken_order_does_not_stop_the_others(self):
        clock, w = Clock(), World(1)
        w.calm = True
        store = Store(":memory:", clock)
        s = Service(config.Config({}), store, PayPal(w), Printer(w, clock))
        links = [s.draft("gym", GOOD)[0] for _ in range(3)]
        bad = store.by_link(links[0])["id"]

        def pdf(order, preview):
            if order["id"] == bad:
                raise KeyError("broken")
            return b"%PDF-"
        s.pdf = pdf
        for link in links:
            store.move(store.by_link(link)["id"], "draft", "paid")
        s.tick()
        self.assertEqual([store.by_link(x)["status"] for x in links], ["sending", "mailed", "mailed"])
        self.assertIn("order_work_failed", s.attention())

    def one(self, seed):
        """One order from the first page to the end; the status it ends in."""
        clock, w = Clock(), World(seed)
        store = Store(":memory:", clock)
        s = Service(config.Config({}), store, PayPal(w), Printer(w, clock))
        s.pdf = lambda order, preview: b"%PDF-"
        link, _, errors = s.draft("gym", GOOD)
        self.assertFalse(errors)

        def do(f, *args):
            try:
                f(*args)
            except (vendors.Unclear, vendors.Refused, Busy, Crash):
                pass
        for _ in range(w.r.randint(4, 40)):
            stale = store.by_link(link)
            if not stale:
                break
            what, open_ = w.r.random(), list(w.payments)
            if what < .3:
                do(s.pay, stale)
            elif what < .5 and open_:                # the customer says yes on any PayPal page still open
                w.payments[w.r.choice(open_)]["approved"] = True
            elif what < .7:
                do(s.paid, stale)
            elif what < .75 and open_:
                w.payments[w.r.choice(open_)]["held"] = False
            else:
                clock.t += w.r.choice((1, 300, 700, 4000))
                do(s.tick)
            if what < .35:                           # a double click: the same old page, once more
                do(s.paid, stale)
        w.calm = True
        for p in w.payments.values():
            p["held"] = False
        for _ in range(200):
            clock.t += 900
            s.tick()
        o = store.by_link(link)
        status = o["status"] if o else "gone"
        taken = [p for p in w.payments.values() if p["captured"]]
        kept = [p for p in taken if not p["refunded"]]
        letters = sum(len(x) for x in w.printed.values())
        self.assertLessEqual(len(taken), 1, f"paid twice, {status}")
        self.assertLessEqual(letters, 1, f"printed twice, {status}")
        if letters and status != "review":
            self.assertEqual(len(kept), 1, f"a letter without money, {status}")
        if kept:
            self.assertTrue(letters and status == "mailed" or status == "review", f"money without a letter, {status}")
        return status


if __name__ == "__main__":
    unittest.main()
