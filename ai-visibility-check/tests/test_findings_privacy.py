"""CR-AVC-FINDING acceptance 9, 10: no contact data stored; the public free check is unchanged. Offline."""
import re
import findings_base as fb
from findings_base import lead
import findings
from aivis import free_caps

EMAIL = re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
IP = re.compile(rb"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")


class Privacy(fb.FindingsCase):
    def test_no_email_name_phone_or_ip_is_stored(self):
        leads = [lead(i, email="owner@example.com", contact="Jane Owner", phone="+1 512 555 0100", website="https://z.example.com/a?utm=1#x")
                 for i in range(3)]
        leads.append(lead(9, website="https://z.example.com/?e=owner@example.com"))
        st, res = self.jcall("POST", "/api/leads", {"leads": leads}, headers={"X-Forwarded-For": "203.0.113.9"})
        self.assertEqual(st, 200)
        self.assertEqual([r.get("status") for r in res], ["queued"] * 3 + ["rejected"])      # an address in a field is refused
        while self.work() == "processed":
            pass
        self.call("POST", f"/u/{findings.record_for(self.store, res[0]['lead_id'])['token']}", b"x", token=None,
                  headers={"X-Forwarded-For": "203.0.113.9"})
        self.jcall("POST", f"/api/leads/{res[1]['lead_id']}/suppress", {"reason": "bounced"})
        data = self.files_text()
        self.assertGreater(len(data), 500)
        self.assertIsNone(EMAIL.search(data))
        self.assertIsNone(IP.search(data))
        for needle in (b"Jane Owner", b"555 0100", b"owner", b"203.0.113", b"User-Agent", b"Mozilla"):
            self.assertNotIn(needle, data)
        rec = findings.record_for(self.store, res[0]["lead_id"])
        self.assertEqual(rec["website"], "https://z.example.com/a")
        self.assertEqual(set(rec), {"lead_id", "token", "business", "city", "niche", "website", "external_id", "status", "reason",
                                    "type", "competitors", "citations", "checked_on", "found_at", "provider", "cost_usd",
                                    "created_at", "unsubscribed_at", "suppressed_at", "suppressed_reason", "last_activity"})

    def test_public_check_caps_and_counts_are_untouched_by_the_flag(self):
        led = free_caps.CapLedger(clock=lambda: self.now)
        snap = (led.caps, led.daily_cap("openai"), led.daily_cap("gemini"), led.daily_max())
        self.assertEqual(snap, ({"gemini": 10.0, "openai": 5.0}, 5.0 / 31, 10.0 / 31, 8))
        self.assertTrue(led.claim_check())
        self.assertTrue(led.try_reserve("openai", 0.03))
        self.assertEqual(led.spent("openai"), 0.03)

    def test_findings_api_returns_only_the_listed_fields(self):
        self.make_ready(0)
        text = self.call("GET", "/api/findings")[1].decode()
        for field in ("website", "external_id", "token", "unsubscribed_at", "competitors", "citations"):
            self.assertNotIn(field, text)
