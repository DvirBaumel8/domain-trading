"""Bug 4 (2 Dec 2026): ?ref= is not carried to the Polar checkout, so a paid order cannot be tied to its ref;
landing hits go to a file that is lost when Render's free instance sleeps or redeploys. No network."""
import contextlib, io, json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_addons as ta
server = ta.server
SITE = os.path.join(os.path.dirname(HERE), "site")


class CheckoutAttribution(ta.Base):
    def test_polar_metadata_reference_id_is_stored_on_the_purchase(self):
        d = ta.event("base", "pol_ref1")
        d = json.loads(d) if isinstance(d, (str, bytes)) else d
        d["metadata"] = {"reference_id": "agency-x"}
        self.hook(json.dumps(d).encode(), "evt-ref1")
        self.assertEqual(server.Store().get("purchases/pol_ref1.json")[0].get("attr_ref"), "agency-x")

    def test_invalid_reference_id_is_dropped(self):
        d = ta.event("base", "pol_ref2")
        d = json.loads(d) if isinstance(d, (str, bytes)) else d
        d["metadata"] = {"reference_id": "../../x y"}
        self.hook(json.dumps(d).encode(), "evt-ref2")
        self.assertEqual(server.Store().get("purchases/pol_ref2.json")[0].get("attr_ref", ""), "")

    def test_buy_buttons_append_the_ref(self):
        js = open(os.path.join(SITE, "assets", "app.js"), encoding="utf-8").read()
        self.assertIn("reference_id", js)
        self.assertIn("aivis_ref", js)


class LandingHitSurvivesRestart(ta.Base):
    def test_ref_hit_is_logged_to_stderr_as_well_as_the_local_file(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.get("/?ref=agency-x")
        self.assertIn("ref_hit ref=agency-x path=/", err.getvalue())
        self.assertNotIn("127.0.0.1", err.getvalue())                    # no IP, no user agent


if __name__ == "__main__":
    unittest.main()
