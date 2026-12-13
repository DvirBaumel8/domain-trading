"""The paid-order path (delivery, monthly plan, webhooks, payments) run a second time on the SQLite store: the same test files in a
child pytest with AVC_STORE=sqlite (tests/conftest.py gives each test its own database). Files that test the GitHub store itself
(test_store_*, test_durability, test_server StoreTests) or read the order folder directly are not in the list."""
import glob
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("test_delivery", "test_cost_c1_delivery", "test_round1_delivery", "test_round2_customer_path", "test_round2_report_intake",
         "test_round2_minor_fixes", "test_payments", "test_accuracy_intake", "test_accuracy_payment", "test_accuracy_purge",
         "test_accuracy_health", "test_addons", "test_addons_flag", "test_avc_copy_leftovers")


class SqliteRerun(unittest.TestCase):
    @unittest.skipIf(os.environ.get("AVC_STORE") == "sqlite", "already the child run")
    def test_paid_order_tests_pass_on_sqlite(self):
        files = [os.path.join(HERE, f + ".py") for f in FILES] + sorted(glob.glob(os.path.join(HERE, "test_monthly_*.py")))
        for f in files:
            self.assertTrue(os.path.isfile(f), f)
        env = dict(os.environ, AVC_STORE="sqlite")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--disable-socket",
                            "--allow-hosts=127.0.0.1,localhost", *files], env=env, capture_output=True, text=True, timeout=600)
        self.assertEqual(r.returncode, 0, "\n".join((r.stdout + r.stderr).splitlines()[-40:]))
        self.assertRegex(r.stdout, r"\d+ passed")


if __name__ == "__main__":
    unittest.main()
