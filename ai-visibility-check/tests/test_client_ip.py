"""client_ip trusts forwarded headers only as far as AVC_TRUSTED_PROXY_HOPS says; CF-Connecting-IP only with AVC_TRUST_CF=1."""
import os, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_server as ts  # noqa: E402
import monthly  # noqa: E402

server = ts.server
PEER = "10.0.0.1"


def env(**kw):
    base = {k: v for k, v in os.environ.items() if k not in ("AVC_TRUSTED_PROXY_HOPS", "AVC_TRUST_CF")}
    base.update(kw)
    return mock.patch.dict(os.environ, base, clear=True)


class ClientIp(unittest.TestCase):
    def test_default_takes_the_entry_the_one_trusted_proxy_added(self):
        with env():
            self.assertEqual(server.client_ip({"X-Forwarded-For": "6.6.6.6, 203.0.113.5"}, PEER), "203.0.113.5")
            self.assertEqual(server.client_ip({"X-Forwarded-For": "203.0.113.5"}, PEER), "203.0.113.5")

    def test_a_spoofed_first_entry_is_ignored(self):
        with env():
            self.assertNotEqual(server.client_ip({"X-Forwarded-For": "1.2.3.4, 203.0.113.5"}, PEER), "1.2.3.4")

    def test_hops_two_and_zero(self):
        with env(AVC_TRUSTED_PROXY_HOPS="2"):
            self.assertEqual(server.client_ip({"X-Forwarded-For": "6.6.6.6, 198.51.100.7, 203.0.113.5"}, PEER), "198.51.100.7")
        with env(AVC_TRUSTED_PROXY_HOPS="0"):
            self.assertEqual(server.client_ip({"X-Forwarded-For": "203.0.113.5", "CF-Connecting-IP": "5.6.7.8"}, PEER), PEER)
        with env(AVC_TRUSTED_PROXY_HOPS="junk"):
            self.assertEqual(server.client_ip({"X-Forwarded-For": "6.6.6.6, 203.0.113.5"}, PEER), "203.0.113.5")

    def test_too_few_entries_or_junk_fall_back_to_the_socket(self):
        with env(AVC_TRUSTED_PROXY_HOPS="3"):
            self.assertEqual(server.client_ip({"X-Forwarded-For": "203.0.113.5"}, PEER), PEER)
        with env():
            self.assertEqual(server.client_ip({"X-Forwarded-For": "not an ip"}, PEER), PEER)

    def test_cf_header_needs_the_switch(self):
        with env():
            self.assertEqual(server.client_ip({"CF-Connecting-IP": "5.6.7.8"}, PEER), PEER)
        with env(AVC_TRUST_CF="1"):
            self.assertEqual(server.client_ip({"CF-Connecting-IP": "5.6.7.8", "X-Forwarded-For": "1.1.1.1"}, PEER), "5.6.7.8")
            self.assertEqual(server.client_ip({"CF-Connecting-IP": "bad", "X-Forwarded-For": "203.0.113.5"}, PEER), "203.0.113.5")


class SubLimiter(unittest.TestCase):
    def test_full_table_evicts_old_entries_not_everyone(self):
        monthly.reset_limits()
        try:
            for i in range(5001):
                monthly._HITS[f"old{i}"] = [monthly.mono() - 1000.0]          # expired entries
            monthly._HITS["busy"] = [monthly.mono()] * (monthly.RATE_PER_MINUTE)
            self.assertFalse(monthly.limit_ok("busy"))        # still limited after the table was trimmed
            self.assertIn("busy", monthly._HITS)
            self.assertLess(len(monthly._HITS), 5000)
        finally:
            monthly.reset_limits()


if __name__ == "__main__":
    unittest.main()
