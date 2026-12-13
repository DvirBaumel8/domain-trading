"""Add-on checkout: off in code (Polar compliance CR, 12 Dec 2026). ADDONS_CHECKOUT is no longer read: whatever its value,
no add-on checkout URL or buy button is served, and the webhook still delivers add-on orders already paid."""
import os, re, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_addons as ta  # noqa: E402  (Base, event, URLS; sets sys.path and env)
import server, products   # noqa: E402

CHECK_URL = "https://buy.polar.sh/polar_cl_y4lp8S18BldD0ZyWWdevI07SSgM4eXEwJ6zOI4Fw8mv"
PAGES = ["/", "/index.html", "/more.html", "/faq.html", "/agency.html", "/privacy.html", "/refunds.html", "/sample-report.html",
         "/terms.html", "/thanks.html", "/assets/config.js", "/assets/app.js", "/assets/style.css", "/assets/legal.css"]
NAMES = {"payLinkMaps": "Google Maps Visibility Check", "payLinkListingsCheck": "Listings Consistency Check",
         "payLinkListings": "Listings with fix pack",
         "payLinkContent": "AI Content Pack", "payLinkBundle": "AI Visibility Bundle"}


class FlagTests(ta.Base):
    def served(self, flag):
        if flag is None:
            os.environ.pop("ADDONS_CHECKOUT", None)
        else:
            os.environ["ADDONS_CHECKOUT"] = flag
        out = {}
        for p in PAGES:
            st, body = self.get(p)
            self.assertEqual(st, 200, p)
            out[p] = body
        return out

    def test_no_value_leaks_an_addon_url(self):
        for flag in (None, "", "on", "ON", "true", "1", "OFF", "off ", " off", "Off", "off"):
            pages = self.served(flag)
            everything = "\n".join(pages.values())
            for key, url in ta.URLS.items():
                self.assertNotIn(url, everything, (flag, key))
                self.assertNotIn(url.rsplit("/", 1)[1], everything, (flag, key))
            self.assertNotIn("payLinkMaps", pages["/assets/config.js"])
            self.assertIn(CHECK_URL, pages["/assets/config.js"], flag)
            self.assertIn("payLinkCheck", pages["/assets/config.js"])
            html = pages["/more.html"]
            self.assertIn('data-pay="payLinkCheck"', html)
            self.assertIn('data-pay="payLinkCheck"', pages["/"])
            for pk, name in NAMES.items():
                self.assertNotIn(f'data-pay="{pk}"', html, (flag, pk))
            # CR-avc-go-interstitial part C (13 Dec 2026): no fix pack or bundle; three reports are one "not on sale yet" line
            self.assertNotIn("Listings with fix pack", html); self.assertNotIn("AI Visibility Bundle", html)
            line = re.search(r"Not on sale yet: (.*?)</p>", html).group(1)
            for name in ("Google Maps Visibility Check", "Listings Consistency Check", "AI Content Pack"):
                self.assertIn(name, line)
            self.assertIn('href="mailto:' + server.SUPPORT_EMAIL + '?subject=AVC%20other%20reports"', line)
            self.assertNotIn("$", line)

    def test_config_is_generated_not_static(self):
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(server.__file__), "assets", "config.js")))
        self.assertEqual(set(products.PAY_LINKS), set(products.PAY_KEYS))
        self.assertEqual({k: products.PAY_LINKS[k] for k in ta.URLS}, ta.URLS)

    def test_webhook_unaffected_when_off(self):
        os.environ["ADDONS_CHECKOUT"] = "off"
        for t in ("maps", "listings_check", "listings", "content"):
            self.intake(f"{t}@x.co")
            self.sent.clear()
            code, res = self.hook(ta.event(t, "pol_f_" + t, f"{t}@x.co"), "evt-f-" + t)
            self.assertEqual((code, res["status"]), (200, "manual_delivery"))
            self.assertEqual(len(self.sent), 1)
            self.assertNotIn("@", self.texts()[0])
        self.assertEqual(len(self.manual_orders()), 4)
        self.assertEqual(self.runs(), 0)

    def test_always_off(self):
        for flag in (None, "", "on", "1", "off"):
            if flag is None:
                os.environ.pop("ADDONS_CHECKOUT", None)
            else:
                os.environ["ADDONS_CHECKOUT"] = flag
            self.assertFalse(products.addons_checkout_on(), flag)
            self.assertEqual(set(products.visible_pay_links()) & set(products.ADDON_PAY_KEYS), set(), flag)


if __name__ == "__main__":
    unittest.main()
