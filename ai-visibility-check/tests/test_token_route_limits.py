"""Unauthenticated token routes (/r/, /status/, /free/) are rate limited per address, remember unknown tokens for a while,
and new free report ids are the full uuid (old 8-hex ids still resolve)."""
import http.client, os, sys, unittest, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_server as ts  # noqa: E402

server = ts.server


class TokenRoutes(ts.Base):
    def setUp(self):
        server.reset_token_limits()
        self.reads = []
        self.orig_get = server.Store.get

        def counting(store, path):
            self.reads.append(path)
            return self.orig_get(store, path)
        server.Store.get = counting
        self.addCleanup(lambda: setattr(server.Store, "get", self.orig_get))
        self.addCleanup(server.reset_token_limits)

    def get(self, path, ip="198.51.100.1"):
        c = http.client.HTTPConnection("127.0.0.1", self.port)
        c.request("GET", path, headers={"X-Forwarded-For": ip})
        r = c.getresponse(); r.read(); c.close()
        return r.status

    def test_one_address_is_limited(self):
        codes = [self.get("/status/%s" % uuid.uuid4().hex) for _ in range(server.TOKEN_ROUTE_PER_MINUTE + 5)]
        self.assertEqual(codes[:server.TOKEN_ROUTE_PER_MINUTE], [404] * server.TOKEN_ROUTE_PER_MINUTE)
        self.assertEqual(set(codes[server.TOKEN_ROUTE_PER_MINUTE:]), {429})
        self.assertEqual(self.get("/r/%s" % uuid.uuid4().hex, ip="198.51.100.2"), 404)     # another address is not affected

    def test_an_unknown_token_costs_one_read_for_ten_minutes(self):
        tok = "u" * 30
        self.assertEqual(self.get("/r/" + tok), 404)
        first = len(self.reads)
        self.assertGreater(first, 0)
        for _ in range(3):
            self.assertEqual(self.get("/r/" + tok), 404)
        self.assertEqual(len(self.reads), first)
        # after the time to live the token is looked up again
        for k in list(server._UNKNOWN):
            server._UNKNOWN[k] -= server.UNKNOWN_TTL + 1
        self.assertEqual(self.get("/r/" + tok), 404)
        self.assertGreater(len(self.reads), first)

    def test_the_unknown_cache_is_bounded(self):
        for i in range(server.UNKNOWN_MAX + 50):
            server.remember_unknown("r", "tok%d" % i)
        self.assertLessEqual(len(server._UNKNOWN), server.UNKNOWN_MAX)

    def test_new_free_ids_are_the_full_uuid_and_old_ones_still_resolve(self):
        job = str(uuid.uuid4())
        self.assertEqual(server.free_id(job), "FREE-" + job.replace("-", ""))
        server.Store().put_text(server.free_report_path(server.free_id(job)), "<p>new</p>")
        self.assertEqual(self.get("/free/" + server.free_id(job)), 200)
        server.Store().put_text(server.free_report_path("FREE-abcdef12"), "<p>old</p>")
        self.assertEqual(self.get("/free/FREE-abcdef12"), 200)


if __name__ == "__main__":
    unittest.main()
