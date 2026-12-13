import threading, unittest

from aicore.meter import BudgetExceeded, SpendMeter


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


if __name__ == "__main__":
    unittest.main()
