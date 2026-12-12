"""order-log spent_usd includes calls that were sent and then failed with an unknown outcome (timeouts)."""
import os
import socket
import sys
import unittest
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_apis
import test_paid_pipeline as tp
from aivis import signals
from aivis.order import run_order
from aivis.report_pro import render


class TimeoutsAreSpent(tp.VendorHarness):
    def test_timed_out_calls_are_in_spent_usd(self):
        n = {"k": 0}
        real = fake_apis.fake_urlopen

        def flaky(req, timeout=None, *a, **k):
            if "api.openai.com" in req.full_url:
                n["k"] += 1
                if n["k"] % 10 == 0:                      # 10% of openai calls time out after the send
                    raise socket.timeout("timed out")
            return real(req, timeout, *a, **k)

        with mock.patch.object(urllib.request, "urlopen", flaky), mock.patch.object(signals, "fetch_and_analyze"):
            _, log = run_order(tp._order("F-TO"), mode="paid", cap_usd=20.0, approved_fresh_paid=True,
                               out_dir=self.tmp.name, render=render)
        self.assertGreater(n["k"] // 10, 0)
        self.assertGreater(log["spent_usd"], round(log["usage"]["total"]["cost_usd"], 4))


if __name__ == "__main__":
    unittest.main()
