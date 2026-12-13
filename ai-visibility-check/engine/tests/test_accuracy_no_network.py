"""R1 accuracy audit, part 2: no network anywhere. The CR's guard (urlopen, socket connect, create_connection, HTTP(S)Connection.request
all raise AssertionError("network")) is on for the runner and the report, the new files import no network module, and no R1 code
path reaches a provider without a paid order that is an accuracy order."""
import os
import re
import sys
import unittest
import urllib.request
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_accuracy_job import Base, fakes, golden, order_of
from aivis.accuracy import job
from aivis.jobs import JobFailed
from aivis.providers.base import ProviderError

PKG = os.path.join(HERE, "..", "aivis", "accuracy")
SITE = os.path.join(HERE, "..", "..", "site")
NET = re.compile(r"^\s*(?:import|from)\s+(urllib|socket|http|subprocess|requests|ssl|smtplib)\b", re.M)


class Guard(Base):
    def test_every_guarded_call_raises(self):
        import http.client
        import socket
        for call in (lambda: urllib.request.urlopen("http://127.0.0.1:9/"), lambda: socket.create_connection(("127.0.0.1", 9)),
                     lambda: socket.socket().connect(("127.0.0.1", 9)),
                     lambda: http.client.HTTPConnection("127.0.0.1").request("GET", "/"),
                     lambda: http.client.HTTPSConnection("127.0.0.1").request("GET", "/")):
            with self.assertRaises(AssertionError) as cm:
                call()
            self.assertEqual(str(cm.exception), "network")

    def test_the_runner_and_the_report_run_under_the_guard(self):
        g = golden("hrs-03")
        provs = fakes(g)
        out = job.build_accuracy_report(order_of(g), None, provs)
        self.assertTrue(out["report.html"])
        self.assertEqual(sum(p.n for p in provs.values()), 13)

    def test_a_real_provider_object_would_hit_the_guard_not_the_network(self):
        os.environ.update({"AIVIS_ALLOW_PAID": "1", "OPENAI_API_KEY": "test-key-not-real", "ANTHROPIC_API_KEY": "test-key-not-real",
                           "GEMINI_API_KEY": "test-key-not-real"})
        provs, guard = job.build_real_providers(2.5)
        seen = []
        with mock.patch("urllib.request.urlopen", side_effect=lambda *a, **k: seen.append(1) or (_ for _ in ()).throw(AssertionError("network"))):
            provs2, guard2 = job.build_real_providers(2.5)
            with self.assertRaises(ProviderError):
                provs2["openai"].ask("What is the phone number and the street address of X, a dentist in Austin, TX?")
        self.assertEqual(seen, [1])
        self.assertEqual(guard2.spent, 0.0)                    # a failed call settles nothing


class NoLeaks(unittest.TestCase):
    def test_the_new_engine_files_import_no_network_module(self):
        for name in ("job.py", "report.py"):
            src = open(os.path.join(PKG, name), encoding="utf-8").read()
            self.assertEqual(NET.findall(src), [], name)
            for word in ("urlopen", "create_connection", "Popen", "os.system", "os.environ"):
                self.assertNotIn(word, src, (name, word))

    def test_the_new_site_file_imports_no_network_module(self):
        src = open(os.path.join(SITE, "accuracy_purge.py"), encoding="utf-8").read()
        self.assertEqual(NET.findall(src), [])

    def test_no_provider_is_reachable_without_a_paid_accuracy_order(self):
        g = golden()
        provs = fakes(g)
        for bad in (order_of(g, paid=False), order_of(g, paid=None), order_of(g, order_type="base"), order_of(g, order_type="bundle")):
            with self.assertRaises(JobFailed):
                job.build_accuracy_report(bad, None, provs)
        self.assertEqual(sum(p.n for p in provs.values()), 0)
        for k in ("AIVIS_ALLOW_PAID", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
            os.environ.pop(k, None)
        with self.assertRaises(JobFailed):
            job.build_real_providers(2.5)
        os.environ["AIVIS_ALLOW_PAID"] = "1"
        with self.assertRaises(JobFailed) as cm:
            job.build_real_providers(2.5)
        self.assertIn("missing keys", str(cm.exception))
        self.assertNotIn("test-key", str(cm.exception))

    def test_the_fixtures_hold_fictional_data_only(self):
        pat = re.compile(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")
        pins = os.path.join(HERE, "..", "..", "tests", "fixtures", "page_pins.json")          # the one page snapshot (was accuracy/job/)
        for name, path in (("page_pins.json", pins),):
            text = open(path, encoding="utf-8").read()
            for m in pat.findall(text):
                self.assertRegex(m, r"555[ .-]01\d\d", (name, m))
            self.assertNotRegex(text, r"@(?!example\.(test|com))[\w-]+\.\w+")


if __name__ == "__main__":
    unittest.main()
