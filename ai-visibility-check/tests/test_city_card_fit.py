"""CR-avc-city-card-svg-headline-clip-2026-12-17: every share-card line ends by x = 1130 in the widest common
fallback font, the headline keeps every word, and the wrapped blocks do not overlap. Runs over every market
file in site/data/markets/ plus short, long and longest-allowed label/city cases."""
import os, sys, unittest
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "site"))
import cities, card_text  # noqa: E402

BASE = {"slug": "x", "label": "dentists", "city": "Testville, TX", "date": "2026-12-01", "questions": 6, "distinct": 12}
CASES = {
    "short": {"label": "vets", "city": "Ada, OK"},
    "live-like": {"label": "dentists", "city": "Austin, TX"},
    "medium": {"label": "cosmetic dentists", "city": "San Francisco, CA"},
    "long": {"label": "criminal defense lawyers", "city": "Rancho Santa Margarita, CA"},
    "longest-words": {"label": "Mmmmmmmm mmmmmmmm mmmmmmmm mmmmmm mmmmmmm", "city": "Mmmmmmmmm Mmmmmmmmm Mmmmmmmmm Mmmmmmmmmm, CA"},
    "longest-one-word": {"label": "W" * 41, "city": "W" * 40 + ", CA"},
}
FONTS = {"bold": ("truetype/dejavu/DejaVuSans-Bold.ttf", "truetype/liberation/LiberationSans-Bold.ttf", "opentype/inter/Inter-ExtraBold.otf"),
         "regular": ("truetype/dejavu/DejaVuSans.ttf", "truetype/liberation/LiberationSans-Regular.ttf", "opentype/inter/Inter-Regular.otf")}


def lines_of(m):
    root = ET.fromstring(cities.card_svg(m))
    out = []
    for t in root.iter():
        if t.tag.endswith("}text"):
            size, wt, y = float(t.get("font-size")), t.get("font-weight"), float(t.get("y"))
            text = "".join(t.itertext())
            tl = t.get("textLength")
            w = float(tl) if tl else card_text.width(text, size, wt)
            out.append({"x": float(t.get("x")), "end": float(t.get("x")) + w, "y": y, "size": size, "weight": wt,
                        "text": text, "top": y - card_text.ASCENT * size, "bottom": y + card_text.DESCENT * size,
                        "squeezed": bool(tl)})
    return out


def markets():
    yield from (("file:" + s, m) for s, m in cities.load_markets().items())
    yield from ((k, dict(BASE, **v)) for k, v in CASES.items())


class CardFit(unittest.TestCase):
    def test_inputs_are_within_the_limits(self):
        for k, v in CASES.items():
            self.assertTrue(cities._NICHE_LABEL.fullmatch(v["label"]), k)
            self.assertTrue(cities._CITY.fullmatch(v["city"]), k)
        self.assertEqual(len(CASES["longest-one-word"]["label"]), 41)
        self.assertEqual(len(CASES["longest-words"]["city"]), 44)

    def test_every_line_inside_the_card(self):
        for name, m in markets():
            for ln in lines_of(m):
                self.assertGreaterEqual(ln["x"], 70, (name, ln["text"]))
                self.assertLessEqual(ln["end"], 1130, (name, ln["text"]))
                self.assertGreaterEqual(ln["top"], 14, (name, ln["text"]))     # below the top bar
                self.assertLessEqual(ln["bottom"], 630, (name, ln["text"]))

    def test_headline_whole_and_in_its_band(self):
        for name, m in markets():
            ls = lines_of(m)
            head = [ln for ln in ls if ln["weight"] == "800"]
            self.assertEqual(" ".join(ln["text"] for ln in head), cities.headline(m), name)
            for ln in head:
                self.assertGreaterEqual(ln["top"], 30, name)
                self.assertLessEqual(ln["bottom"], 240, name)
            sub = [ln for ln in ls if ln["weight"] == "400" and ln["size"] <= 30][:-1]   # minus the fixed caveat line
            want = f"{m['label'].capitalize()} · {m['city']} · data date {m['date']}"
            self.assertEqual(" ".join(ln["text"] for ln in sub), want, name)

    def test_blocks_do_not_overlap(self):
        for name, m in markets():
            ls = sorted(lines_of(m), key=lambda ln: ln["y"])
            n_head = sum(ln["weight"] == "800" for ln in ls)
            n_sub = len(ls) - n_head - 4                       # the 4 fixed lines follow
            blocks = [ls[:n_head], ls[n_head:n_head + n_sub]] + [[ln] for ln in ls[n_head + n_sub:]]
            for a, b in zip(blocks, blocks[1:]):
                self.assertLessEqual(a[-1]["bottom"], b[0]["top"] + 0.5, (name, a[-1]["text"], b[0]["text"]))

    def test_squeeze_only_when_a_single_word_cannot_fit(self):
        for name, m in markets():
            squeezed = [ln for ln in lines_of(m) if ln["squeezed"]]
            if name != "longest-one-word":
                self.assertEqual(squeezed, [], name)
            for ln in squeezed:
                self.assertNotIn(" ", ln["text"].strip(), name)

    def test_live_card_keeps_the_full_size(self):
        head = [ln for ln in lines_of(dict(BASE, **CASES["live-like"])) if ln["weight"] == "800"]
        self.assertEqual({ln["size"] for ln in head}, {54.0})
        self.assertEqual(len(head), 2)

    def test_width_table_matches_the_fonts(self):
        try:
            from PIL import ImageFont
            fonts = {k: [ImageFont.truetype("/usr/share/fonts/" + p, 1000) for p in v] for k, v in FONTS.items()}
        except (ImportError, OSError):
            self.skipTest("PIL or the measured fonts are not installed here")
        for k, fs in fonts.items():
            for c, w in card_text.WIDTHS[k].items():
                self.assertGreaterEqual(w, max(f.getlength(c) for f in fs) - 0.5, (k, c))


if __name__ == "__main__":
    unittest.main()
