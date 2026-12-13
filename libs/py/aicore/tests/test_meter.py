import threading, unittest

from aicore.meter import BudgetExceeded, SpendMeter, micros, usd


class TestMeter(unittest.TestCase):
    def test_reserve_refuses_before_the_call_and_counts_holds(self):
        m = SpendMeter(0.10, {"a": 0.06, "b": 0.06})
        h = m.reserve("a")
        with self.assertRaises(BudgetExceeded) as cm:
            m.reserve("b")                                # 0.06 held + 0.06 > 0.10
        self.assertEqual(cm.exception.key, "b")
        m.release(h)
        m.reserve("b")

    def test_settle_swaps_hold_for_actual_and_tracks_largest_measured_call(self):
        m = SpendMeter(1.0, {"a": 0.01})
        h = m.reserve("a")
        m.settle(h, 0.05)
        self.assertAlmostEqual(m.spent, 0.05)
        self.assertEqual(m.held(), 0)
        self.assertEqual(m.projected("a"), 0.05)           # the largest call beats the estimate
        h2 = m.reserve("a")
        self.assertEqual(h2.projected, 0.05)
        m.settle(h2, 0.02)
        self.assertEqual(m.projected("a"), 0.05)

    def test_explicit_projected_is_used(self):
        m = SpendMeter(0.20, {"a": 0.01})
        with self.assertRaises(BudgetExceeded):
            m.reserve("a", 0.25)
        self.assertEqual(m.reserve("a", 0.15).projected, 0.15)

    def test_unknown_outcome_settles_projected_unmeasured(self):
        m = SpendMeter(1.0, {"a": 0.04})
        h = m.reserve("a")
        m.settle_projected(h)
        self.assertAlmostEqual(m.spent, 0.04)
        self.assertEqual(m.max_call, {})                   # an unmeasured number never becomes the "largest call"
        self.assertEqual(m.held(), 0)

    def test_release_counts_zero_and_is_idempotent(self):
        m = SpendMeter(1.0, {"a": 0.04})
        h = m.reserve("a")
        m.release(h)
        m.release(h)
        self.assertEqual((m.spent, m.held()), (0.0, 0))

    def test_settle_without_hold(self):
        m = SpendMeter(1.0)
        m.settle(None, 0.3)
        self.assertAlmostEqual(m.spent, 0.3)
        m.settle(None, 0.2, True, key="a")
        self.assertEqual((m.max_call, m.by_key), ({"a": 0.2}, {"a": 0.2}))

    def test_ceiling_is_exact_to_the_cent(self):
        m = SpendMeter(0.07, {"c": 0.058, "g": 0.0183})
        m.reserve("c")
        with self.assertRaises(BudgetExceeded):
            m.reserve("g")                                 # .058 + .0183 > .07

    def test_thread_safe(self):
        m = SpendMeter(1e9, {"a": 0.01})

        def work():
            for _ in range(1000):
                m.settle(m.reserve("a"), 0.01)
        ts = [threading.Thread(target=work) for _ in range(4)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertAlmostEqual(m.spent, 40.0, 6)
        self.assertEqual(m.held(), 0)

    def test_concurrent_reservations_cannot_overshoot(self):
        m = SpendMeter(0.10, {"a": 0.03})
        got, lock = [], threading.Lock()

        def work():
            try:
                h = m.reserve("a")
            except BudgetExceeded:
                return
            with lock:
                got.append(h)
        ts = [threading.Thread(target=work) for _ in range(20)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(len(got), 3)

    def test_check_refuses_like_reserve_but_holds_nothing(self):
        m = SpendMeter(0.10, {"a": 0.06, "b": 0.06})
        self.assertEqual(m.check("a"), 0.06)
        self.assertEqual(m.held(), 0)
        m.check("b")                                       # nothing is held, so b is not refused
        m.settle(None, 0.06, True, key="a")
        with self.assertRaises(BudgetExceeded):
            m.check("b")                                   # 0.06 spent + 0.06 > 0.10
        self.assertEqual((m.spent, m.by_key), (0.06, {"a": 0.06}))

    def test_refund_gives_back_but_never_goes_below_zero(self):
        m = SpendMeter(1.0)
        m.settle(None, 0.4)
        m.refund(0.1)
        self.assertAlmostEqual(m.spent, 0.3)
        m.refund(5)
        self.assertEqual(m.spent, 0.0)

    def test_micros_conversion_reads_the_decimal_form(self):
        self.assertEqual([micros(x) for x in (0.0183, 0.0751, 0.1, 1.5, 0.000001, 0, 2)], [18300, 75100, 100000, 1500000, 1, 0, 2000000])
        self.assertEqual(micros(0.0000005), 1)                  # half rounds up at the 6th decimal
        self.assertEqual(micros("0.30"), 300000)
        self.assertEqual((usd(18300), usd(0)), (0.0183, 0.0))

    def test_many_small_costs_sum_exactly(self):
        m = SpendMeter(1000.0)
        for _ in range(100000):
            m.settle(None, 0.0001, True, key="a")                # float addition of 0.0001 100000 times drifts; micros do not
        self.assertEqual((m.spent_micros, m.by_key_micros["a"]), (10_000_000, 10_000_000))
        self.assertEqual((m.spent, m.by_key), (10.0, {"a": 10.0}))
        f = 0.0
        for _ in range(100000):
            f += 0.0001
        self.assertNotEqual(f, 10.0)                              # the float way is off; the meter is not

    def test_cap_is_exact_at_the_boundary(self):
        m = SpendMeter(0.0300, {"a": 0.0100})
        m.settle(None, 0.0100, True, key="a")
        m.settle(None, 0.0100, True, key="a")
        m.check("a")                                               # 0.02 + 0.01 == 0.03: allowed, exactly at the cap
        m.settle(None, 0.0000001, True, key="b")                   # below a micro: rounds to 0, nothing moves
        self.assertEqual(m.spent_micros, 20000)
        m.settle(None, 0.000001, True, key="b")                    # one micro more
        with self.assertRaises(BudgetExceeded):
            m.check("a")                                           # 0.020001 + 0.01 > 0.03
        n = SpendMeter(0.30)
        n.settle(None, 0.1)
        n.settle(None, 0.2)                                        # 0.1 + 0.2 != 0.3 in floats
        n.reserve("x", 0.0)
        with self.assertRaises(BudgetExceeded):
            n.reserve("x", 0.000001)

    def test_holds_and_estimates_are_micros_too(self):
        m = SpendMeter(0.0301, {"a": 0.0183, "b": 0.0118})
        m.reserve("a")
        m.reserve("b")                                             # 0.0183 + 0.0118 == 0.0301 exactly
        self.assertEqual(m.held_micros(), 30100)
        with self.assertRaises(BudgetExceeded):
            m.reserve("a", 0.000001)


if __name__ == "__main__":
    unittest.main()
