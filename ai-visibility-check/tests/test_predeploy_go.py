"""CR-avc-predeploy-cleanup and CR-avc-go-interstitial (13 Dec 2026): /go/ is disallowed in robots.txt, every /go/ link
carries rel="nofollow noopener", the operator view shows git_sha and public /health does not. Offline."""
import json, os, re
import track_base as tb
import discovery, server

class RobotsAndLinks(tb.TrackCase):
    def test_robots_disallows_go_and_keeps_the_rest(self):
        t = discovery.robots_txt("https://example.org")
        for d in ("go", "free", "data", "api", "r", "status"):
            self.assertIn(f"Disallow: /{d}/\n", t + "\n")

    def test_every_go_link_on_a_served_page_is_nofollow(self):
        for path in ("/", "/more.html", "/for/plumbers", "/?ref=abc"):
            body = self.raw("GET", path)[1].decode()
            links = re.findall(r'<a [^>]*href="/go/[^"]*"[^>]*>', body)
            self.assertTrue(links, path)
            for a in links:
                self.assertIn('rel="nofollow noopener"', a, (path, a))


class GitSha(tb.TrackCase):
    def test_resolve_reads_env_hex_only(self):
        for k in ("GIT_SHA", "AVC_GIT_SHA"):
            os.environ.pop(k, None)
        os.environ["GIT_SHA"] = "ABC1234"
        self.assertEqual(server.resolve_git_sha(), "abc1234")
        os.environ["GIT_SHA"] = "not-a-sha"; os.environ["AVC_GIT_SHA"] = "0123456789abcdef"
        self.assertEqual(server.resolve_git_sha(), "0123456789abcdef")
        os.environ.pop("GIT_SHA"); os.environ["AVC_GIT_SHA"] = "abc; rm -rf /"
        self.assertEqual(server.resolve_git_sha(), "unknown")            # no .git-sha file in the repo

    def test_only_the_operator_view_shows_it(self):
        self.addCleanup(setattr, server, "GIT_SHA", server.GIT_SHA)
        server.GIT_SHA = "abc1234"
        for p in ("/health", "/healthz"):
            st, body, _ = self.raw("GET", p)
            self.assertEqual((st, json.loads(body)), (200, {"ok": True}))
        self.assertEqual(server.health()["git_sha"], "abc1234")
        st, body, _ = self.raw("GET", "/health/full", headers={"X-Forwarded-For": "203.0.113.9"})
        self.assertEqual(st, 404)
