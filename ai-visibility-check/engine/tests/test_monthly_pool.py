"""CR-AVC-FREEMIUM-B2, pool guard: a `lean` (monthly) order never reuses an answer older than LEAN_POOL_MAX_DAYS, so a
re-check is a measurement and not last month's own stored answer. Every other plan keeps the configured window.
Fake providers only; no paid call, no network."""
import os

from aivis import order as order_mod
from test_answer_pool import Base, Forbidden, days, T0
from test_cost_control import _order


class LeanPoolWindow(Base):
    def fill(self, plan):
        self.on(AIVIS_POOL_DAYS=365)
        e = self.engine()
        self.go(_order("ORD-FILL-" + plan, plan=plan), [e], clock=T0)
        self.assertGreater(len(self.entries()), 0)
        return len(e.calls)

    def test_the_constant(self):
        self.assertEqual(order_mod.LEAN_POOL_MAX_DAYS, 14)

    def test_a_30_day_old_entry_is_asked_again_by_a_lean_order_but_reused_by_a_check_order(self):
        self.fill("lean")
        e = self.engine()
        _, log = self.go(_order("ORD-L2", plan="lean"), [e], clock=days(30))
        self.assertGreater(len(e.calls), 0)
        self.assertEqual(log["pool_hits"], 0)
        self.tmp.cleanup(); self.setUp()
        self.fill("check")
        _, log = self.go(_order("ORD-C2", plan="check"), [Forbidden("openai")], clock=days(30))
        self.assertGreater(log["pool_hits"], 0)
        self.assertEqual(log["pool_misses"], 0)

    def test_a_10_day_old_entry_is_reused_by_both(self):
        for plan in ("lean", "check"):
            self.tmp.cleanup(); self.setUp()
            self.fill(plan)
            f = Forbidden("openai")
            _, log = self.go(_order("ORD-X-" + plan, plan=plan), [f], clock=days(10))
            self.assertEqual((f.asked, log["pool_misses"]), (0, 0), plan)
            self.assertGreater(log["pool_hits"], 0)

    def test_a_smaller_configured_window_still_wins_for_a_lean_order(self):
        self.fill("lean")
        self.on(AIVIS_POOL_DAYS=3)
        e = self.engine()
        _, log = self.go(_order("ORD-S", plan="lean"), [e], clock=days(5))
        self.assertEqual(log["pool_hits"], 0)

    def test_pool_off_or_zero_days_is_off_for_a_lean_order(self):
        e = self.engine()
        self.go(_order("ORD-OFF", plan="lean"), [e], clock=T0)
        self.assertFalse(os.path.exists(self.pool_dir))
        self.on(AIVIS_POOL_DAYS=0)
        self.go(_order("ORD-OFF2", plan="lean"), [self.engine()], clock=T0)
        self.assertFalse(os.path.exists(self.pool_dir))
