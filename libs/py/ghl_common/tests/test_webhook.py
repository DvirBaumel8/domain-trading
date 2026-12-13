import base64, datetime, json, unittest

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import hashes

from ghl_common import webhook as wh
from ghl_common.tests.base import NoNetwork

PRIV = Ed25519PrivateKey.generate()
SPKI = base64.b64encode(PRIV.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)).decode()
PEM = PRIV.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


def sign(body):
    return base64.b64encode(PRIV.sign(body)).decode()


class Keys(NoNetwork):
    def test_published_keys_when_blank(self):
        self.assertEqual(len(wh.load_ed25519_keys("")), 2)

    def test_base64_and_pem_and_junk(self):
        self.assertEqual(len(wh.load_ed25519_keys(f"{SPKI}, junk")), 1)
        self.assertEqual(len(wh.load_ed25519_keys(PEM + "," + SPKI)), 2)
        self.assertEqual(wh.load_ed25519_keys("not-a-key"), [])


class Verify(NoNetwork):
    def setUp(self):
        super().setUp()
        self.keys = wh.load_ed25519_keys(SPKI)
        self.body = b'{"type":"INSTALL"}'

    def test_ed25519_good_bad_and_garbage(self):
        self.assertTrue(wh.verify({"x-ghl-signature": sign(self.body)}, self.body, self.keys))
        self.assertFalse(wh.verify({"X-GHL-Signature": sign(b"other")}, self.body, self.keys))
        self.assertFalse(wh.verify({"X-GHL-Signature": "***"}, self.body, self.keys))
        self.assertFalse(wh.verify({}, self.body, self.keys))
        self.assertFalse(wh.verify(None, self.body, self.keys))

    def test_rsa_fallback_and_no_fallthrough(self):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pem = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        sig = base64.b64encode(key.sign(self.body, padding.PKCS1v15(), hashes.SHA256())).decode()
        self.assertTrue(wh.verify({"X-WH-Signature": sig}, self.body, self.keys, pem))
        self.assertFalse(wh.verify({"X-WH-Signature": sig}, self.body, self.keys, ""))       # no RSA key configured
        self.assertTrue(wh.verify({"X-WH-Signature": sig, "X-GHL-Signature": "N/A"}, self.body, self.keys, pem))     # N/A counts as absent
        self.assertFalse(wh.verify({"X-WH-Signature": sig, "X-GHL-Signature": "AAAA"}, self.body, self.keys, pem))   # a bad Ed25519 never falls to RSA


class Time(unittest.TestCase):
    def test_event_time_forms(self):
        self.assertEqual(wh.event_time(1700000000), 1700000000)
        self.assertEqual(wh.event_time(1700000000000), 1700000000)
        self.assertEqual(wh.event_time("1700000000"), 1700000000)
        self.assertEqual(wh.event_time("2023-11-14T22:13:20Z"), 1700000000)
        for bad in (None, True, "", "soon", 0, -5, float("nan"), float("inf"), [], {}):
            self.assertIsNone(wh.event_time(bad))


class Screen(unittest.TestCase):
    def setUp(self):
        self.seen = set()
        self.now = 1_800_000_000

    def claim(self, k):
        if k in self.seen:
            return False
        self.seen.add(k)
        return True

    def run_screen(self, payload, body=b"b"):
        return wh.screen(payload, body, self.now, 300, self.claim)

    def test_window(self):
        self.assertEqual(self.run_screen({"timestamp": self.now - 301}).status, "stale")
        self.assertEqual(self.run_screen({"timestamp": self.now + wh.FUTURE_SKEW + 1}).status, "stale")
        r = self.run_screen({"timestamp": self.now + wh.FUTURE_SKEW})
        self.assertEqual((r.status, r.fresh), ("ok", True))

    def test_id_claim_once(self):
        r = self.run_screen({"webhookId": "w1"})
        self.assertEqual((r.status, r.key, r.has_id, r.fresh), ("ok", "w1", True, False))
        self.assertEqual(self.run_screen({"webhookId": "w1"}).status, "duplicate")

    def test_body_hash_when_no_id(self):
        r = self.run_screen({}, b"one")
        self.assertTrue(r.key.startswith("wh:") and not r.has_id)
        self.assertEqual(self.run_screen({}, b"one").status, "duplicate")
        self.assertEqual(self.run_screen({}, b"two").status, "ok")

    def test_a_stale_payload_claims_nothing(self):
        self.run_screen({"timestamp": 5, "webhookId": "w9"})
        self.assertEqual(self.seen, set())
