"""Price and wording consistency: the site must show exactly the Polar prices held in products.py."""
import glob, os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
sys.path.insert(0, os.path.join(HERE, "..", "site"))
import products  # noqa: E402

RETIRED = ("Listings Audit", "Fix-It Bundle", "Content Fix Pack", "Google Maps Audit", "Maps Audit")


def read(*p):
    return open(os.path.join(SITE, *p), encoding="utf-8").read()


def by_type():
    return {p["type"]: p for p in products.PRODUCTS.values()}


def table_rows(html):
    """Rows of the one-time pricing table: (name, description, amount cell text)."""
    table = html.split('<table class="sheet">')[1].split("</table>")[0]
    return [tuple(re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S))
            for r in re.findall(r"<tr>(.*?)</tr>", table, re.S) if "<td" in r]


class PriceTests(unittest.TestCase):
    def test_every_product_has_integer_price(self):
        for p in products.PRODUCTS.values():
            self.assertIsInstance(p["price_usd"], int)
        self.assertEqual({t: p["price_usd"] for t, p in by_type().items()},
                         {"base": 149, "maps": 149, "listings_check": 99, "listings": 249, "content": 249, "bundle": 397})

    def test_table_has_each_product_with_exact_price(self):
        rows = {r[0]: r for r in table_rows(read("more.html"))}
        sold = [products.TYPES["base"]]             # /more.html sells only the check (CR-avc-go-interstitial part C)
        self.assertEqual(set(rows), {products.site_name(p) for p in sold})
        for p in sold:
            amount = rows[products.site_name(p)][2]
            self.assertEqual(re.findall(r"\$([\d,]+)", amount)[0], str(p["price_usd"]), p["name"])

    def test_bundle_math_from_the_map(self):
        t = by_type()
        parts = sum(t[k]["price_usd"] for k in ("base", "maps", "listings", "content"))
        saving = parts - t["bundle"]["price_usd"]
        self.assertEqual((parts, saving), (796, 399))      # paid bundle orders already recorded; no longer on the page
        self.assertNotIn(products.site_name(t["bundle"]), read("more.html"))

    def test_buttons_and_ctas_carry_mapped_price(self):
        html, js = read("index.html") + read("more.html"), read("assets", "app.js")
        t = by_type()
        for key, typ in products.PAY_KEYS.items():
            for m in re.finditer(r'<a[^>]*data-pay="%s"[^>]*>(.*?)</a>' % key, html, re.S):
                text = re.sub(r"<[^>]+>", "", m.group(1))
                self.assertEqual(re.findall(r"\$([\d,]+)", text), [str(t[typ]["price_usd"])], text)
        # the free-check result text in app.js sells only the base check
        for amt in re.findall(r"\$([\d,]+)", js):
            self.assertEqual(amt, str(t["base"]["price_usd"]))

    def test_any_price_next_to_a_product_name_matches_map(self):
        for page in ("index.html", "more.html", "faq.html", "thanks.html", "refunds.html", "terms.html", "sample-report.html"):
            text = re.sub(r"\(the four would be[^)]*\)", "", re.sub(r"<[^>]+>", " ", read(page)))
            for p in products.PRODUCTS.values():
                for m in re.finditer(re.escape(products.site_name(p)) + r"[^$.;|<]{0,40}\$([\d,]+)", text):
                    self.assertEqual(m.group(1), str(p["price_usd"]), "%s: %s" % (page, m.group(0)))

    def test_no_retired_name_on_any_served_page(self):
        for f in glob.glob(os.path.join(SITE, "*.html")) + glob.glob(os.path.join(SITE, "assets", "*")):
            if f.endswith((".png", ".pdf")):
                continue
            body = open(f, encoding="utf-8", errors="ignore").read()
            for name in RETIRED:
                self.assertNotIn(name, body, "%s in %s" % (name, f))


class MonthlyTests(unittest.TestCase):
    """Monthly plans are one plain 'not open yet' line on /more.html that links the free /reserve list (DEC-050): no prices,
    no buttons, no checkout."""

    def test_one_plain_line_with_the_reserve_link(self):
        html = read("more.html")
        self.assertEqual(html.count("Monthly plans are not open yet; reserve a founding spot free on "), 1)
        self.assertIn('reserve a founding spot free on <a href="/reserve">the reserve page</a>.', html)
        self.assertNotIn("coming soon", html)
        self.assertNotIn("/ month", html)
        self.assertNotIn("join waitlist", html)

    def test_no_monthly_prices_on_home_or_more(self):
        for page in ("index.html", "more.html", "faq.html"):
            text = read(page)
            for amt in ("$249 <span>/ month</span>", "$449", "$699", "/ month"):
                self.assertNotIn(amt, text, page)

    def test_no_monthly_checkout_key_or_link(self):
        self.assertNotIn("payLinkMonthly", read("assets", "app.js") + read("index.html") + read("more.html"))

    def test_thanks_full_stop(self):
        self.assertIn("your private status page</a>. Bookmark it.", read("thanks.html"))


if __name__ == "__main__":
    unittest.main()
