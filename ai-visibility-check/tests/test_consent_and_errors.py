"""QA 2026-12-13 blockers: no email is stored without an explicit consent: true; stdlib errors use the JSON shape. Offline."""
import http.client, json
import freemium_base as fb
import server


class Consent(fb.FreemiumCase):
    flag = None         # every switch off, as in production

    def lead_after(self, extra):
        self.run_check(extra)
        (lead,) = self.leads()
        return lead

    def test_consent_false_stores_no_email(self):
        lead = self.lead_after({"email": "noconsent@example.com", "consent": False})
        self.assertEqual(lead["email"], "")
        self.assertIs(lead["consent"], False)
        self.assertNotIn("noconsent@example.com", self.tree_text())

    def test_no_consent_field_stores_no_email(self):
        self.assertEqual(self.lead_after({"email": "typed@example.com"})["email"], "")

    def test_string_false_is_not_consent(self):
        for v in ("false", "true", 1, "yes"):
            self.assertIs(server.clean({**fb.FORM, "email": "a@b.co", "consent": v})["consent"], False, v)

    def test_consent_true_keeps_the_email(self):
        lead = self.lead_after({"email": "yes@example.com", "consent": True})
        self.assertEqual((lead["email"], lead["consent"]), ("yes@example.com", True))


class JsonErrors(fb.server_base.ServerCase):
    def test_unsupported_methods_get_json(self):
        for m in ("TRACE", "PUT", "PATCH", "OPTIONS", "CONNECT"):
            c = http.client.HTTPConnection("127.0.0.1", self.port)
            c.request(m, "/")
            r = c.getresponse(); body = r.read(); c.close()
            self.assertEqual(r.status, 501, m)
            self.assertEqual(r.getheader("Content-Type"), "application/json", m)
            self.assertIn("error", json.loads(body), m)

    def test_bad_request_line_gets_json(self):
        import socket
        s = socket.create_connection(("127.0.0.1", self.port))
        s.sendall(b"GARBAGE\r\n\r\n")
        data = b""
        while chunk := s.recv(4096):
            data += chunk
        s.close()
        head, _, body = data.partition(b"\r\n\r\n")
        self.assertIn(b"400", head.split(b"\r\n")[0])
        self.assertIn("error", json.loads(body))
