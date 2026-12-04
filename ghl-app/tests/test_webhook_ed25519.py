"""Ed25519 webhook signatures (X-GHL-Signature) and precedence over the legacy RSA header. Test keys only."""
import base64, json, os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402

import config, oauth, store  # noqa: E402
from test_oauth import NOW, OAuthCase, Req, sign as rsa_sign  # noqa: E402

NEW_KEY = "MCowBQYDK2VwAyEAzhX2Zu2n99HuGVhwjXS13e9gkypdaI/p6YN8XLpFLOY="
CURRENT_KEY = "MCowBQYDK2VwAyEAi2HR1srL4o18O8BRa7gVJY7G7bupbN3H9AwJrHCDiOg="


def keypair():
    k = Ed25519PrivateKey.generate()
    spki = base64.b64encode(k.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)).decode()
    return k, spki


def esign(k, body):
    return base64.b64encode(k.sign(body)).decode()


class EdCase(OAuthCase):
    def setUp(self):
        super().setUp()
        self.ka, self.pa = keypair()
        self.kb, self.pb = keypair()
        os.environ["GHL_WEBHOOK_ED25519_KEYS"] = f"{self.pa},{self.pb}"
        self.store.save_company_token("co1", "CO-AT", "CO-RT", NOW + 3600)
        self.responses = [("locationToken", 200, {"access_token": "LT", "refresh_token": "LR", "expires_in": 3600})]
        self.payload = {"type": "INSTALL", "webhookId": "e1", "locationId": "loc9", "companyId": "co1"}
        self.body = json.dumps(self.payload).encode()

    def post(self, headers, body=None):
        return oauth.handle_webhook(Req("POST", headers=headers, body=self.body if body is None else body))

    def installed(self):
        return self.store.list_locations()


class TestEd25519(EdCase):
    def test_either_listed_key_accepted(self):
        for i, k in enumerate((self.ka, self.kb)):
            self.payload["webhookId"] = f"ok{i}"
            self.payload["locationId"] = f"loc{i}"
            body = json.dumps(self.payload).encode()
            self.assertEqual(self.post({"X-GHL-Signature": esign(k, body)}, body)[0], 200)
        self.assertEqual(len(self.installed()), 2)

    def test_header_case_insensitive(self):
        self.assertEqual(self.post({"x-ghl-signature": esign(self.ka, self.body)})[0], 200)

    def test_tampered_body_rejected_no_side_effects(self):
        sig = esign(self.ka, self.body)
        self.assertEqual(self.post({"X-GHL-Signature": sig}, self.body + b" ")[0], 401)
        self.assertEqual(self.post({"X-GHL-Signature": esign(self.ka, b"other")})[0], 401)
        self.assertEqual(self.installed(), [])

    def test_missing_and_garbage(self):
        self.assertEqual(self.post({})[0], 401)
        for bad in ("AAAA", "not base64 !!", "N/A", "n/a", "", "   "):
            self.assertEqual(self.post({"X-GHL-Signature": bad})[0], 401, bad)
        self.assertEqual(self.installed(), [])

    def test_only_key_a_listed_rejects_b(self):
        os.environ["GHL_WEBHOOK_ED25519_KEYS"] = self.pa
        self.assertEqual(self.post({"X-GHL-Signature": esign(self.kb, self.body)})[0], 401)
        self.assertEqual(self.post({"X-GHL-Signature": esign(self.ka, self.body)})[0], 200)

    def test_works_without_rsa_key(self):
        os.environ["GHL_WEBHOOK_PUBLIC_KEY"] = ""
        self.assertEqual(self.post({"X-GHL-Signature": esign(self.ka, self.body)})[0], 200)

    def test_pem_entry_and_invalid_entry_skipped(self):
        pem = "-----BEGIN PUBLIC KEY-----\n" + self.pb + "\n-----END PUBLIC KEY-----"
        os.environ["GHL_WEBHOOK_ED25519_KEYS"] = f"garbage,{pem},AAAA"
        self.assertEqual(len(config.get()["GHL_WEBHOOK_ED25519_KEYS"]), 1)
        self.assertEqual(self.post({"X-GHL-Signature": esign(self.kb, self.body)})[0], 200)

    def test_no_usable_key_is_401(self):
        os.environ["GHL_WEBHOOK_ED25519_KEYS"] = "garbage"
        self.assertEqual(self.post({"X-GHL-Signature": esign(self.ka, self.body)})[0], 401)

    def test_replay(self):
        h = {"X-GHL-Signature": esign(self.ka, self.body)}
        self.assertEqual(self.post(h), (200, {"ok": True}))
        with mock.patch.object(oauth, "_on_install") as m:
            self.assertEqual(self.post(h), (200, {"ok": True, "duplicate": True}))
            m.assert_not_called()
        self.assertEqual(len(self.installed()), 1)


class TestDefaultsAndPrecedence(EdCase):
    def test_defaults_are_both_published_keys(self):
        del os.environ["GHL_WEBHOOK_ED25519_KEYS"]
        got = [base64.b64encode(k.public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)).decode()
               for k in config.get()["GHL_WEBHOOK_ED25519_KEYS"]]
        self.assertEqual(got, [NEW_KEY, CURRENT_KEY])
        os.environ["GHL_WEBHOOK_ED25519_KEYS"] = "  "
        self.assertEqual(len(config.get()["GHL_WEBHOOK_ED25519_KEYS"]), 2)

    def test_unpublished_key_rejected_by_defaults(self):
        del os.environ["GHL_WEBHOOK_ED25519_KEYS"]
        self.assertEqual(self.post({"X-GHL-Signature": esign(self.ka, self.body)})[0], 401)
        self.assertEqual(self.installed(), [])

    def test_rsa_fallback_when_ed_header_absent(self):
        self.assertEqual(self.post({"X-WH-Signature": rsa_sign(self.body)})[0], 200)

    def test_bad_ed_header_never_falls_to_rsa(self):
        h = {"X-WH-Signature": rsa_sign(self.body), "X-GHL-Signature": "AAAA"}
        self.assertEqual(self.post(h)[0], 401)
        h["X-GHL-Signature"] = esign(self.kb, b"other")
        self.assertEqual(self.post(h)[0], 401)
        self.assertEqual(self.installed(), [])

    def test_ed_wins_when_both_valid_and_rsa_key_unneeded(self):
        h = {"X-WH-Signature": "AAAA", "X-GHL-Signature": esign(self.ka, self.body)}
        self.assertEqual(self.post(h)[0], 200)

    def test_ed_na_header_falls_back_to_rsa(self):
        self.assertEqual(self.post({"X-GHL-Signature": "N/A", "X-WH-Signature": rsa_sign(self.body)})[0], 200)

    def test_rsa_signature_not_checked_as_ed25519(self):
        self.assertEqual(self.post({"X-GHL-Signature": rsa_sign(self.body)})[0], 401)

    def test_ed_signature_not_accepted_in_rsa_header(self):
        self.assertEqual(self.post({"X-WH-Signature": esign(self.ka, self.body)})[0], 401)

    def test_webhooks_status(self):
        self.assertEqual(config.status("webhooks"), "configured")
        os.environ["GHL_WEBHOOK_ED25519_KEYS"] = "garbage"
        os.environ["GHL_WEBHOOK_PUBLIC_KEY"] = ""
        self.assertEqual(config.status("webhooks"), "not_configured")


if __name__ == "__main__":
    unittest.main()
