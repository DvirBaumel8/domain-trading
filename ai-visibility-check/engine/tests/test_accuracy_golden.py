"""R1 accuracy audit, part 1: 20 synthetic hand-written answer sets (fixtures/accuracy/golden/) replayed through
score.evaluate with ScriptedAccuracyProvider. No provider call reaches a network; spent $0. Fictional data only."""
import glob
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_accuracy_plan import FIX, NoNetworkMixin
from aivis.accuracy import matcher as M
from aivis.accuracy import score as S
from aivis.accuracy import texts
from aivis.accuracy.facts import validate_facts
from aivis.accuracy.scripted import ScriptedAccuracyProvider

GOLDEN = sorted(glob.glob(os.path.join(FIX, "golden", "*.json")))


def sets():
    return [json.load(open(p, encoding="utf-8")) for p in GOLDEN]


def replay(g):
    providers = {e: ScriptedAccuracyProvider(e, g["answers"][e], g["citations"].get(e)) for e in ("openai", "claude", "gemini")}
    ev = S.evaluate(validate_facts(g["facts"]), g["order_id"], providers, g["asked_at"])
    return ev, providers


class Golden(NoNetworkMixin, unittest.TestCase):
    def test_twenty_sets_with_the_required_mix(self):
        gs = sets()
        self.assertEqual(len(gs), 20)
        cats = {}
        for g in gs:
            cats[g["category"]] = cats.get(g["category"], 0) + 1
        self.assertGreaterEqual(cats["entity"], 6)
        self.assertGreaterEqual(cats["hours"], 6)
        self.assertGreaterEqual(cats["no-block"], 4)
        self.assertGreaterEqual(cats["clean"], 4)
        self.assertEqual(len({g["id"] for g in gs}), 20)

    def test_replay_matches_the_expected_table_counts_and_reasks(self):
        for g in sets():
            ev, providers = replay(g)
            self.assertEqual(ev.table(), g["expected"]["table"], g["id"])
            self.assertEqual(ev.counts, g["expected"]["counts"], g["id"])
            self.assertEqual([list(r) for r in ev.reasks], g["expected"]["reasks"], g["id"])
            self.assertLessEqual(len(ev.reasks), 6)
            self.assertTrue(all(e != "gemini" for e, _ in ev.reasks), g["id"])

    def test_every_differs_has_a_quote_and_gemini_is_never_counted(self):
        total = 0
        for g in sets():
            ev, _ = replay(g)
            for r in ev.results.values():
                if r.cell.status == M.DIFFERS:
                    total += 1
                    self.assertTrue(r.cell.quote.strip(), (g["id"], r.engine, r.fact))
                    self.assertIn(r.confirmation, ("confirmed", "asked_once"))
            self.assertEqual(ev.counts, S.count_results({k: v for k, v in ev.results.items() if k[0] != "gemini"}), g["id"])
        self.assertGreater(total, 0)

    def test_entity_confusion_and_no_block_never_make_a_differs(self):
        for g in sets():
            if g["category"] in ("entity", "no-block"):
                ev, _ = replay(g)
                self.assertEqual(ev.counts["D"], 0, g["id"])
                self.assertEqual(ev.reasks, [], g["id"])

    def test_calls_spent_and_no_network(self):
        for g in sets():
            ev, providers = replay(g)
            n = sum(len(p.calls) for p in providers.values())
            self.assertEqual(n, ev.calls)
            self.assertEqual(n, 12 + len(ev.reasks))
            self.assertTrue(all(not p.paid for p in providers.values()))
        ev, providers = replay(sets()[0])
        self.assertEqual(sum(1 for p in providers.values() for _ in p.calls), 12)

    def test_headline_texts_per_scenario(self):
        by_id = {g["id"]: g for g in sets()}
        ev, _ = replay(by_id["cln-01"])
        self.assertEqual(ev.headline[1][:44], "No assistant gave an answer that differs fro")
        self.assertEqual(ev.counts, {"R": 26, "D": 0, "N": 0, "T": 0, "C": 26})
        ev, _ = replay(by_id["cln-03"])
        self.assertTrue(ev.headline[1].startswith("No answer differed from what you typed, but 14 of 26"))
        ev, _ = replay(by_id["cln-04"])
        self.assertEqual(ev.counts["D"], 0)
        self.assertEqual(ev.corrections, [])
        self.assertEqual(ev.table()["gemini"]["phone"], M.DIFFERS)
        ev, _ = replay(by_id["hrs-03"])
        self.assertEqual(len(ev.headline), 1)
        self.assertEqual([c["fact"] for c in ev.corrections], ["hours_tue"])
        self.assertIn("confirmed", ev.results[("openai", "hours_tue")].cell.note)
        self.assertTrue(ev.notice.startswith("What you are looking at"))

    def test_confirmation_rules_in_the_golden_sets(self):
        by_id = {g["id"]: g for g in sets()}
        ev, _ = replay(by_id["hrs-05"])
        self.assertEqual(ev.results[("claude", "hours_sat")].confirmation, "confirmed")
        self.assertEqual(ev.results[("gemini", "hours_sat")].confirmation, "asked_once")
        ev, _ = replay(by_id["hrs-06"])
        c = ev.results[("openai", "hours_thu")].cell
        self.assertEqual((c.status, c.note), (M.COULD_NOT_TELL, "answers disagree"))
        self.assertIn("8:00 AM - 5:00 PM", c.quote)
        self.assertIn("9:00 AM - 5:00 PM", c.quote)

    def test_a_failed_ask_is_could_not_tell_not_not_stated(self):
        g = sets()[0]
        g = json.loads(json.dumps(g))
        del g["answers"]["claude"]["q2"]
        ev, _ = replay(g)
        for d in ("mon", "tue", "wed", "fri", "sat", "sun"):
            c = ev.results[("claude", "hours_" + d)].cell
            self.assertEqual((c.status, c.note), (M.COULD_NOT_TELL, texts.NOTE_NO_ANSWER))

    def test_citations_are_kept_for_counted_engines_and_dropped_for_gemini(self):
        g = json.loads(json.dumps({x["id"]: x for x in sets()}["cln-01"]))
        g["citations"] = {"openai": {"q1": ["https://www.example.com/a", "javascript:alert(1)"]},
                          "gemini": {"q1": ["https://www.example.com/g"]}}
        ev, _ = replay(g)
        self.assertEqual(ev.answers[("openai", "q1", 1)].citations, ["https://www.example.com/a"])
        self.assertEqual(ev.answers[("gemini", "q1", 1)].citations, [])


class Hygiene(NoNetworkMixin, unittest.TestCase):
    """Every fixture is fictional: phone numbers 555-0100..0199 only; e-mail and domains example.* only."""
    PHONE = re.compile(r"(?<!\d)(?:\+?1[\s.\-]*)?\(?\d{3}\)?[\s.\-/]*(\d{3})[\s.\-]*(\d{4})(?!\d)")
    SHORT = re.compile(r"(?<!\d)(\d{3})-(\d{4})(?!\d)")
    EMAIL = re.compile(r"[\w.+-]+@([\w.-]+)")
    DOMAIN = re.compile(r"(?i)\b(?:[a-z0-9-]+\.)+(?:com|net|org|io|co|us|uk|au|biz|info|test|dev|app|gov|edu)\b")
    OK_DOMAINS = ("example.com", "example.test", "example.org", "example.net", "examp1e.com")

    def files(self):
        out = []
        for root, _, names in os.walk(FIX):
            out += [os.path.join(root, n) for n in names if n.endswith(".json")]
        return out

    def test_fixtures_are_fictional(self):
        files = self.files()
        self.assertGreaterEqual(len(files), 27)
        for path in files:
            if path.endswith("provider_requests_main.json"):
                continue            # captured request pins: the vendor URLs are the point of that file
            text = open(path, encoding="utf-8").read()
            for m in self.PHONE.finditer(text):
                self.assertRegex(m.group(1) + m.group(2), r"^55501\d\d$", (path, m.group(0)))
            for m in self.SHORT.finditer(text):
                if m.group(1) == "555":
                    self.assertRegex(m.group(1) + m.group(2), r"^55501\d\d$", (path, m.group(0)))
            for m in self.EMAIL.finditer(text):
                self.assertIn(m.group(1).lower().rstrip("."), ("example.test", "example.com"), (path, m.group(0)))
            for m in self.DOMAIN.finditer(text):
                host = m.group(0).lower()
                self.assertTrue(host.endswith(self.OK_DOMAINS), (path, host))

    def test_golden_numbers_are_the_reserved_range(self):
        text = " ".join(open(p, encoding="utf-8").read() for p in GOLDEN)
        for m in re.finditer(r"\(\d{3}\) (\d{3})-(\d{4})", text):
            self.assertEqual(m.group(1), "555")
            self.assertTrue(100 <= int(m.group(2)) <= 199, m.group(0))


if __name__ == "__main__":
    unittest.main()
