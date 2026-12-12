"""CR-AVC-TRACK: page views, the beacon, flag off byte-for-byte, track.js. Acceptance 1, 2, 3, 11."""
import json, os, shutil, subprocess, unittest
import track_base as tb
import server, track

SITE = os.path.join(os.path.dirname(tb.HERE), "site")
PAGES = ("/", "/more.html", "/faq.html", "/agency.html", "/privacy.html", "/for/plumbers", "/city")


class FlagOff(tb.TrackCase):
    def setUp(self):
        super().setUp()
        os.environ.pop("AVC_TRACK")

    def test_pages_config_and_hrefs_are_the_plain_ones(self):
        for p in PAGES:
            st, body, _ = self.raw("GET", p)
            if st != 200:
                continue
            t = body.decode()
            self.assertNotIn("track.js", t, p); self.assertNotIn("/go/", t, p)
            self.assertNotIn("Usage counts", t, p)
        st, body, _ = self.raw("GET", "/more.html")
        for key, url in server.products.visible_pay_links().items():
            self.assertIn(f'data-pay="{key}" href="#pricing"', body.decode())
        st, cfg, _ = self.raw("GET", "/assets/config.js")
        self.assertEqual(cfg, server.config_js())
        for key, url in server.products.visible_pay_links().items():
            self.assertIn(f'"{key}": "{url}"', cfg.decode())
        self.assertEqual(self.raw("GET", "/assets/track.js")[0], 404)

    def test_index_matches_the_untouched_pipeline(self):
        with open(os.path.join(SITE, "index.html"), "rb") as f:
            raw = f.read()
        self.assertEqual(self.raw("GET", "/")[1], server.render_page(raw, server.discovery.public_origin("127.0.0.1:%d" % self.port, None)))
        self.assertNotIn(b"track", self.raw("GET", "/")[1].lower().replace(b"tracking", b""))

    def test_endpoints_are_404_and_nothing_is_written(self):
        self.assertEqual(self.beacon()[0], 404)
        self.assertEqual(self.stats()[0], 404)
        self.raw("GET", "/?ref=x"); self.raw("GET", "/")
        track.flush()
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "track.sqlite3")))
        self.assertFalse(json.loads(self.raw("GET", "/health/full")[1])["tracking"])


class Views(tb.TrackCase):
    def test_browser_load_and_beacon_add_one_view_and_one_raw(self):
        st, body, _ = self.raw("GET", "/")
        self.assertEqual(st, 200)
        self.assertEqual(self.count("view_raw"), 1); self.assertEqual(self.count("view"), 0)
        st, data, hd = self.beacon("/")
        self.assertEqual((st, data), (204, b""))
        self.assertEqual((self.count("view_raw"), self.count("view")), (1, 1))
        self.assertTrue(json.loads(self.raw("GET", "/health/full")[1])["tracking"])

    def test_bot_load_adds_raw_only(self):
        self.raw("GET", "/", headers={"User-Agent": "Googlebot/2.1"})
        self.assertEqual(self.beacon("/", ua="Googlebot/2.1")[0], 204)
        self.assertEqual((self.count("view_raw"), self.count("view")), (1, 0))

    def test_head_and_non_page_responses_add_nothing(self):
        self.raw("HEAD", "/")
        self.raw("GET", "/assets/app.js"); self.raw("GET", "/nope"); self.raw("GET", "/privacy.html?ref=x")
        self.assertEqual(self.count("view_raw"), 1)         # only the privacy page
        self.raw("GET", "/agency-thanks.html")              # private page and 404 with the agency flag off
        self.assertEqual(self.count("view_raw"), 1)

    def test_ref_becomes_the_source(self):
        self.raw("GET", "/?ref=email-k3m9x2q7ab"); self.beacon("/", ref="email-k3m9x2q7ab")
        self.raw("GET", "/?ref=bogus"); self.beacon("/", ref="Bogus")
        self.raw("GET", "/"); self.beacon("/")
        got = {s: (r["view_raw"], r["view"]) for (d, s), r in track.merged(tb.DAY, tb.DAY).items()}
        self.assertEqual(got, {"email-k3m9x2q7ab": (1, 1), "other": (1, 1), "direct": (1, 1)})

    def test_every_beacon_outcome_is_an_empty_204(self):
        good = {"k": "view", "p": "/"}
        cases = [json.dumps({**good, "k": "click"}), json.dumps({**good, "p": "/admin"}), json.dumps({**good, "p": "/agency-thanks.html"}),
                 json.dumps({**good, "p": "/r/abc"}), json.dumps({**good, "p": "//evil.example"}), json.dumps({**good, "p": 5}),
                 "{bad", "[1]", "null", "", "x" * 600, json.dumps({**good, "pad": "y" * 600})]
        for body in cases:
            st, data, hd = self.raw("POST", "/api/t", body.encode())
            self.assertEqual((st, data), (204, b""), body[:40])
        self.assertEqual(self.raw("POST", "/api/t", b"{}", {"Content-Length": "abc"})[:2], (204, b""))
        self.assertEqual(self.count("view"), 0)

    def test_public_paths(self):
        for p in ("/", "/more.html", "/faq.html", "/privacy.html", "/for/plumbers", "/city"):
            self.assertEqual(self.beacon(p)[0], 204)
        ok = self.count("view")
        self.assertGreaterEqual(ok, 5)
        for p in ("/for/not-a-trade", "/city/nowhere", "/ai-answers/nope", "/index.html", "/agency-terms.html", "/health", "/api/stats"):
            self.beacon(p)
        self.assertEqual(self.count("view"), ok)
        self.assertEqual(self.beacon("/agency-terms.html")[0], 204)
        os.environ["AIVIS_AGENCY"] = "1"
        self.beacon("/agency-terms.html"); self.beacon("/agency-thanks.html")
        self.assertEqual(self.count("view"), ok + 1)

    def test_30_a_minute_per_address_then_the_window_moves(self):
        for _ in range(35):
            self.beacon("/", ip="203.0.113.9")
        self.assertEqual(self.count("view"), 30)
        self.beacon("/", ip="203.0.113.10")
        self.assertEqual(self.count("view"), 31)
        self.now += 61
        self.beacon("/", ip="203.0.113.9")
        self.assertEqual(self.count("view"), 32)

    def test_bot_words(self):
        for ua in ("", "curl/8", "Python-urllib/3", "Mozilla/5.0 HeadlessChrome", "Slackbot-LinkExpanding", "Mozilla Safelinks",
                   "Go-http-client/1.1", "WhatsApp/2", "GPTBot/1.0", "Mozilla (Barracuda)"):
            self.assertTrue(track.is_bot(ua), ua)
        self.assertFalse(track.is_bot(tb.BROWSER))
        self.assertTrue(track.is_bot(None))


class Pages(tb.TrackCase):
    def test_flag_on_adds_the_script_and_go_links(self):
        t = self.raw("GET", "/")[1].decode()
        self.assertEqual(t.count('<script src="/assets/track.js" defer></script>'), 1)
        self.assertLess(t.index("assets/ref.js"), t.index("track.js"))
        self.assertIn('data-pay="payLinkCheck" href="/go/payLinkCheck"', t)
        self.assertNotIn("buy.polar.sh", t)
        m = self.raw("GET", "/more.html")[1].decode()
        for key in server.products.visible_pay_links():
            self.assertIn(f'data-pay="{key}" href="/go/{key}"', m)
        cfg = self.raw("GET", "/assets/config.js")[1].decode()
        self.assertNotIn("polar.sh", cfg); self.assertIn('"payLinkCheck": "/go/payLinkCheck"', cfg)
        self.assertEqual(self.raw("GET", "/assets/track.js")[0], 200)

    def test_trade_and_city_pages_and_private_pages(self):
        t = self.raw("GET", "/for/plumbers")[1].decode()
        self.assertIn("/assets/track.js", t); self.assertIn("/go/payLinkCheck", t); self.assertNotIn("buy.polar.sh", t)
        self.assertNotIn("track.js", self.raw("GET", "/agency-thanks.html")[1].decode())
        os.environ["AIVIS_AGENCY"] = "1"
        self.assertNotIn("track.js", self.raw("GET", "/agency-thanks.html")[1].decode())

    def test_addons_off_keeps_waitlist_buttons(self):
        os.environ["ADDONS_CHECKOUT"] = "off"
        m = self.raw("GET", "/more.html")[1].decode()
        self.assertNotIn("/go/payLinkMaps", m); self.assertIn("mailto:", m)
        self.assertIn("/go/payLinkCheck", m)

    def test_privacy_item_only_with_the_flag(self):
        t = self.raw("GET", "/privacy.html")[1].decode()
        self.assertEqual(t.count("Usage counts: when our") + t.count("<b>Usage counts:</b> when our"), 1)
        for part in ("we count page views, free-check starts and completions, clicks on our buy buttons and paid orders, by campaign tag and by day.",
                     "We use no cookies for this and store no IP address and no browser information in these counts.",
                     "that tag is passed to Polar at checkout."):
            self.assertIn(part, t)
        self.assertLess(t.index("Usage counts"), t.index("How we use it"))

    def test_ref_hit_file_and_pv_line_do_not_change_with_the_flag(self):
        saved = server.DATA
        out = {}
        try:
            for flag in ("1", "0"):
                os.environ["AVC_TRACK"] = flag
                server.DATA = os.path.join(self.tmp, "d" + flag); os.makedirs(server.DATA)
                self.raw("GET", "/?ref=e01"); self.raw("GET", "/more.html?ref=x"); self.raw("GET", "/")
                with open(os.path.join(server.DATA, "ref-hits.jsonl")) as f:
                    out[flag] = [(j["ref"], j["path"]) for j in map(json.loads, f)]
        finally:
            server.DATA = saved
        self.assertEqual(out["1"], out["0"]); self.assertEqual(out["1"], [("e01", "/"), ("x", "/more.html")])
        import refs
        self.assertEqual(refs.pv_line("/?ref=e01", now=None)[-7:], "ref=e01")


@unittest.skipUnless(shutil.which("node"), "node not installed")
class TrackJs(unittest.TestCase):
    """The script's own logic under node with a fake browser: no network, no real timers."""
    HARNESS = r"""
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8"), scen = JSON.parse(process.argv[3]);
const store = {}, posts = [], timers = []; let vis = scen.visible !== false, now = 0, handlers = [];
function load(){
  global.sessionStorage = scen.noStorage ? {getItem(){throw 1}, setItem(){throw 1}} :
    {getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }};
  global.location = {pathname: scen.path || "/", search: scen.search || ""};
  global.document = {get visibilityState(){ return vis ? "visible" : "hidden"; }, addEventListener: (n, f) => handlers.push(f)};
  global.fetch = (u, o) => { posts.push({u, o}); return Promise.resolve({}); };
  global.setTimeout = (f, ms) => { timers.push({f, at: now + ms, on: true}); return timers.length - 1; };
  global.clearTimeout = i => { if (timers[i]) timers[i].on = false; };
  Date.now = () => now;
  timers.length = 0; handlers = [];
  new Function(src)();
}
function advance(ms){ now += ms; timers.forEach(t => { if (t.on && t.at <= now) { t.on = false; t.f(); } }); }
if (scen.store) Object.assign(store, scen.store);
load();
for (const step of scen.steps) {
  if (step[0] === "wait") advance(step[1]);
  if (step[0] === "hide") { vis = false; handlers.forEach(f => f()); }
  if (step[0] === "show") { vis = true; handlers.forEach(f => f()); }
  if (step[0] === "reload") load();
}
console.log(JSON.stringify({posts: posts.map(p => ({u: p.u, m: p.o.method, ka: p.o.keepalive, c: p.o.credentials, b: JSON.parse(p.o.body)})), store}));
"""

    def run_js(self, **scen):
        js = os.path.join(SITE, "assets", "track.js")
        r = subprocess.run(["node", "-e", self.HARNESS, "-", js, json.dumps(scen)], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_sends_once_after_two_visible_seconds(self):
        o = self.run_js(steps=[["wait", 1900]])
        self.assertEqual(o["posts"], [])
        o = self.run_js(steps=[["wait", 2000]], search="?ref=Email-k3m9x2q7ab")
        self.assertEqual(len(o["posts"]), 1)
        p = o["posts"][0]
        self.assertEqual((p["u"], p["m"], p["ka"], p["c"]), ("/api/t", "POST", True, "omit"))
        self.assertEqual(p["b"], {"k": "view", "p": "/", "ref": "email-k3m9x2q7ab"})
        self.assertEqual(o["store"], {"aivis_tv:/": "1"})            # the once-per-session flag only

    def test_second_load_in_the_same_session_sends_nothing(self):
        o = self.run_js(steps=[["wait", 2500], ["reload"], ["wait", 5000]], path="/more.html")
        self.assertEqual(len(o["posts"]), 1)
        o = self.run_js(steps=[["wait", 5000]], path="/more.html", store={"aivis_tv:/more.html": "1"})
        self.assertEqual(o["posts"], [])
        o = self.run_js(steps=[["wait", 2500]], path="/faq.html", store={"aivis_tv:/more.html": "1"})
        self.assertEqual(len(o["posts"]), 1)                         # another path still counts once

    def test_timer_pauses_while_hidden_and_prefers_the_session_ref(self):
        o = self.run_js(steps=[["wait", 1500], ["hide"], ["wait", 60000], ["show"], ["wait", 400]], store={"aivis_ref": "x-pin"}, search="?ref=ph")
        self.assertEqual(o["posts"], [])
        o = self.run_js(steps=[["wait", 1500], ["hide"], ["wait", 60000], ["show"], ["wait", 500]], store={"aivis_ref": "x-pin"}, search="?ref=ph")
        self.assertEqual([p["b"]["ref"] for p in o["posts"]], ["x-pin"])
        o = self.run_js(steps=[["wait", 60000]], visible=False)
        self.assertEqual(o["posts"], [])

    def test_storage_errors_are_ignored(self):
        o = self.run_js(steps=[["wait", 2000]], noStorage=True)
        self.assertEqual(len(o["posts"]), 1)

    def test_no_cookie_or_third_party_in_the_script(self):
        with open(os.path.join(SITE, "assets", "track.js")) as f:
            s = f.read()
        self.assertNotIn("document.cookie", s); self.assertNotIn("localStorage", s); self.assertNotIn("http", s)


if __name__ == "__main__":
    unittest.main()
