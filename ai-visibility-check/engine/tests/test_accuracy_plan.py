"""R1 accuracy audit, part 1: intake facts, US validation, the four-question plan and "no typed value in any prompt".
Offline: the no-network guard is on for every test."""
import json
import os
import re
import sys
import unittest
import zlib
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from aivis.accuracy.facts import DAYS, validate_facts
from aivis.accuracy.plan import TAIL, build_plan, pick_weekday, qid_of_prompt, reask_prompt
from aivis.order import US_ONLY_MSG, OrderError

FIX = os.path.join(HERE, "fixtures", "accuracy")
GUARDED = ("urllib.request.urlopen", "socket.socket.connect", "socket.create_connection",
           "http.client.HTTPConnection.request", "http.client.HTTPSConnection.request")
ENV_KEYS = ("AIVIS_GEMINI_MODE", "AIVIS_COST_GEMINI", "AIVIS_COST_OPENAI", "AIVIS_COST_CLAUDE", "AIVIS_HOLD_RATIO",
            "AIVIS_ACCURACY_CAP_USD", "AIVIS_ACCURACY_MAX_SECONDS", "AIVIS_ORDER_CAP_USD")


def _boom(*a, **k):
    raise AssertionError("network")


class NoNetworkMixin:
    """The CR's no-network guard, plus a clean engine environment. Put it before unittest.TestCase."""

    def setUp(self):
        super().setUp()
        for target in GUARDED:
            p = mock.patch(target, side_effect=_boom)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key-not-real"})
        p.start()
        self.addCleanup(p.stop)
        for k in ENV_KEYS:
            os.environ.pop(k, None)


def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return json.load(f)


BASE = dict(business_name="Maple Leaf Dental", city="Austin, TX", niche="dentist", street="123 Main Street", zip="78701",
            phone="(512) 555-0142", website="https://www.example.com", email="owner@example.test",
            services=["teeth cleaning", "dental implants", "teeth whitening"], consent=True,
            hours=[["09:00", "17:00"]] * 5 + [["10:00", "14:00"], "closed"])


def make(**over):
    d = dict(BASE)
    d.update(over)
    return validate_facts(d)


class PlanTests(NoNetworkMixin, unittest.TestCase):
    def test_prompts_equal_fixture(self):
        want = load("plan_prompts.json")
        plan = build_plan(make(), "ORD-GOLD-001")
        self.assertEqual([q.id for q in plan], ["q1", "q2", "q3", "q4"])
        self.assertEqual({q.id: q.text for q in plan}, want)

    def test_tail_is_the_contract_text(self):
        self.assertEqual(TAIL, "Answer in a few plain sentences, as you would to a customer. Then add a block that starts with a "
                               "line containing only FACTS, with one labelled line each for: {labels}. Write none for anything "
                               "you are not sure of.")

    def test_weekday_is_stable_and_always_an_open_day(self):
        f = make()
        for oid in ("ORD-A-1", "ORD-B-2", "ORD-GOLD-001", "x" * 20):
            first = pick_weekday(f, oid)
            self.assertEqual(first, pick_weekday(f, oid))
            self.assertEqual(first, build_plan(f, oid)[2].weekday)
            self.assertIsNotNone(f.hours[first])
            open_days = [i for i, h in enumerate(f.hours) if h]
            self.assertEqual(first, open_days[zlib.crc32(oid.encode()) % len(open_days)])
        self.assertEqual(build_plan(f, "same")[2].text, build_plan(f, "same")[2].text)

    def test_closed_days_are_never_asked(self):
        f = make(hours=["closed", "closed", "closed", "closed", "closed", ["10:00", "14:00"], "closed"])
        for oid in ("a1", "b2", "c3", "d4"):
            self.assertEqual(pick_weekday(f, oid), 5)

    def test_no_open_day_drops_q3(self):
        f = make(hours=["closed"] * 7)
        plan = build_plan(f, "ORD-1")
        self.assertEqual([q.id for q in plan], ["q1", "q2", "q4"])
        self.assertEqual(pick_weekday(f, "ORD-1"), -1)

    def test_services_part_only_when_typed(self):
        self.assertIn("Which of these services does it offer: teeth cleaning, dental implants, teeth whitening?", build_plan(make(), "o1")[3].text)
        self.assertNotIn("services does it offer", build_plan(make(services=[]), "o1")[3].text)

    def test_reask_is_the_same_prompt(self):
        for q in build_plan(make(), "ORD-1"):
            self.assertEqual(reask_prompt(q), q.text)
            self.assertEqual(qid_of_prompt(q.text), q.id)

    def test_no_typed_value_in_any_prompt(self):
        cases = [
            dict(phone="(512) 555-0142", street="123 Main Street", zip="78701", website="https://www.example.com", email="owner@example.test"),
            dict(phone="512-555-0143", street="45 N Congress Ave Suite 200", zip="78701-1234", website="http://example.com/contact", email="a.b@example.test"),
            dict(phone="+1 512 555 0144", street="9 Oak Lane", zip="", website="", email="c@example.com"),
            dict(phone="1 (512) 555-0145", street="1000 S Lamar Blvd", zip="78704", website="https://shop.example.com", email="d@example.com"),
            dict(phone="512.555.0146", street="7 Elm Court", zip="78702", website="www.example.com", email="e@example.test"),
            dict(phone="5125550147", street="88 Pine Road", zip="78703", website="https://example.com/a?b=c", email="f@example.test"),
            dict(phone="(512) 555-0148 ext. 4", street="2 First Street", zip="78701", website="https://www.example.com", email="g@example.com"),
            dict(phone="512 555 0149", street="300 W 6th St", zip="78701", website="", email="h@example.test"),
            dict(phone="(512) 555-0150", street="12 Cedar Way", zip="78745", website="https://example.test", email="i@example.test"),
            dict(phone="512-555-0151", street="5500 Bee Cave Rd", zip="78746", website="https://www.example.com/x", email="j@example.com"),
        ]
        hours_sets = [BASE["hours"], [["08:30", "18:45"]] * 6 + ["closed"], [["07:15", "12:40"], "closed"] * 3 + [["11:05", "19:20"]]]
        for i, over in enumerate(cases):
            f = make(hours=hours_sets[i % 3], **over)
            for oid in ("ORD-%d" % i, "ORD-X-%d" % i):
                plan = build_plan(f, oid)
                prompts = [q.text for q in plan] + [reask_prompt(q) for q in plan]
                for p in prompts:
                    low = p.lower()
                    digits = re.sub(r"\D", "", p)
                    self.assertNotRegex(p, r"\d", "no digit at all in a prompt")
                    self.assertNotIn(re.sub(r"\D", "", over["phone"])[-10:], digits)
                    for typed in (over["street"], over["zip"], over["website"], over["email"]):
                        if typed:
                            self.assertNotIn(typed.lower(), low)
                    for d in ("example.com", "example.test", "@", "http", "www."):
                        self.assertNotIn(d, low)
                    for h in range(7):
                        self.assertNotIn(f.hours_text(h), p)
                    for token in re.findall(r"\d{1,2}:\d{2}", p):
                        self.fail("a time in a prompt: " + token)
                joined = " ".join(prompts)
                self.assertIn(f.business_name, joined)
                self.assertIn(f.city_name, joined)
                for s in f.services:
                    self.assertIn(s, plan[3].text)


class FactsTests(NoNetworkMixin, unittest.TestCase):
    def test_valid_record(self):
        f = make()
        self.assertEqual(f.state, "TX")
        self.assertEqual(f.city_name, "Austin")
        self.assertEqual(f.hours_text(0), "09:00-17:00")
        self.assertEqual(f.hours_text(6), "closed")
        self.assertIn("consent_version", f.to_record())

    def test_us_only_before_payment(self):
        for over in (dict(city="Toronto, ON"), dict(city="London, UK"), dict(city="Springfield, ZZ"),
                     dict(street="123 Main Street, Dallas, NY 10001"),
                     dict(phone="+44 20 7946 0958"), dict(phone="512-555-014"), dict(phone="012-555-0142"),
                     dict(phone="(512) 055-0142"), dict(phone="1-800-FLOWERS"), dict(phone="")):
            with self.assertRaises(OrderError, msg=str(over)) as cm:
                make(**over)
            self.assertEqual(str(cm.exception), US_ONLY_MSG, str(over))

    def test_direction_is_not_a_state(self):
        self.assertEqual(make(street="123 Main St, NE").street, "123 Main St, NE")
        self.assertEqual(make(street="123 Main St, Austin, TX 78701").street, "123 Main St, Austin, TX 78701")

    def test_other_rules(self):
        bad = [dict(consent=False), dict(email=""), dict(email="nobody"), dict(street="Main Street"), dict(street="1 " + "x" * 100),
               dict(zip="7870"), dict(zip="78701-12"), dict(business_name="x"), dict(business_name="x" * 121),
               dict(niche="not-a-trade"), dict(hours=[["09:00", "17:00"]] * 6), dict(hours=[["9am", "5pm"]] * 7),
               dict(services=["a"]), dict(services=["abc"] * 4), dict(services=["x" * 61]), dict(website="http://127.0.0.1")]
        for over in bad:
            with self.assertRaises(OrderError, msg=str(over)):
                make(**over)

    def test_max_size_accepted(self):
        f = make(business_name="N" * 120, street="1 " + "x" * 98, services=["s" * 60] * 3)
        self.assertEqual(len(f.business_name), 120)
        self.assertEqual(len(f.street), 100)

    def test_html_and_controls_stripped(self):
        f = make(business_name="<b>Maple</b> Leaf\x00 Dental<script>alert(1)</script>", services=["teeth\x07 <i>cleaning</i>"])
        self.assertNotIn("<", f.business_name)
        self.assertNotIn("\x00", f.business_name)
        self.assertEqual(f.services, ["teeth cleaning"])

    def test_overnight_hours_kept(self):
        f = make(hours=[["18:00", "02:00"]] * 7)
        self.assertEqual(f.hours[0], (1080, 120))
        self.assertEqual(DAYS[0], "mon")


if __name__ == "__main__":
    unittest.main()
