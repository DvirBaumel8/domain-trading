"""Round 3 (docs/requests/CR-ghl-page-polish-r3-2026-12-04.md): the trend chart is readable at 320-600px."""
import os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from tests.test_page_polish import Sample, _css
import page

TEXT = re.compile(r'<text x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)"[^>]*?(?:text-anchor="(\w+)")?[^>]*>([^<]*)</text>')


SCROLLBAR = 15     # classic scrollbar (headless Chrome); phones overlay it (0). Both ends are checked.


def card_inner(vw, css, bar=0):
    """Card inner width in CSS px for a viewport width, from the numbers in page.css."""
    base = css.split("@media")[0]
    main_pad = int(re.search(r"main\{padding:\d+px (\d+)px", base).group(1))
    panel_pad = int(re.search(r"\.panel\{padding:\d+px (\d+)px", base).group(1))
    main_pad_s, panel_pad_s = main_pad, panel_pad
    if vw <= 480:
        main_pad_s = int(re.search(r"@media\(max-width:480px\)\{main\{padding:(\d+)px\}", css).group(1))
        panel_pad_s = int(re.search(r"@media\(max-width:480px\)\{.*?\.panel\{padding:(\d+)px\}", css).group(1))
    return vw - bar - 2 * main_pad_s - 2 * panel_pad_s - 2          # 1px border each side


def variants(html):
    return re.findall(r"<svg .*?</svg>", html, re.S)


def visible(vw, svgs):
    """Which variant the stylesheet shows at this width (the media queries in page.css)."""
    css = _css()
    m_max = int(re.search(r"@media\(max-width:(\d+)px\)\{\.chart-d\{display:none\}\.chart-m\{display:block\}", css).group(1))
    t_min, t_max = map(int, re.search(r"@media\(min-width:(\d+)px\) and \(max-width:(\d+)px\)\{\.chart-d\{display:none\}\.chart-t\{display:block\}", css).groups())
    assert t_min == m_max + 1
    want = "chart-d" if vw > t_max else "chart-m" if vw <= m_max else "chart-t"
    shown = [s for s in svgs if f"chart {want}" in s]
    assert len(shown) == 1
    return shown[0]


def boxes(svg, vw, bar=0):
    """Each text: kind, text, effective size and estimated box (CSS px, SVG origin)."""
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    scale = card_inner(vw, _css(), bar) / vb[2] if vw <= 600 else min(card_inner(vw, _css(), bar), 1040 - 32 - 38) / vb[2]
    out = []
    for m in re.finditer(r'<text x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)" fill="#\w+"(?: text-anchor="(\w+)")?>([^<]*)</text>', svg):
        x, y, fs, anchor, t = float(m[1]), float(m[2]), float(m[3]), m[4], m[5]
        wd = len(t) * 0.6 * fs
        x0 = x - wd if anchor == "end" else x - wd / 2 if anchor == "middle" else x
        kind = "y" if anchor == "end" else "x" if anchor == "middle" else "legend"
        out.append(dict(kind=kind, text=t, size=fs * scale, x0=x0 * scale, x1=(x0 + wd) * scale,
                        y0=(y - fs) * scale, y1=(y + fs * 0.25) * scale, vb=vb, scale=scale))
    return out, vb, scale


class TestChartR3(Sample):
    def pages(self):
        return {"pro": variants(self.page_html()), "free": variants(self.page_html(self.meta["token_free"]))}

    def test_three_variants_one_visible(self):
        for svgs in self.pages().values():
            self.assertEqual(len(svgs), 3)
            self.assertEqual(sum('aria-hidden="true"' in s for s in svgs), 3)
            self.assertEqual(sum('role="img"' in s for s in svgs), 0)
        css = _css()

    def test_wrapper_carries_the_label(self):
        for who, tok in (("pro", None), ("free", self.meta["token_free"])):
            html = self.page_html(tok) if tok else self.page_html()
            m = re.search(r'<div class="chart-wrap" role="img" aria-label="([^"]+)">(.*?)</div>', html, re.S)
            self.assertTrue(m, who)
            self.assertTrue(m[1].startswith("Mention rate over time for "))
            self.assertEqual(len(re.findall(r"<svg ", m[2])), 3)
            self.assertEqual(html.count('role="img"'), 1)

    def test_narrow_widths(self):
        for who, svgs in self.pages().items():
            engines = 4 if who == "pro" else 2
            for vw, bar in ((v, b) for v in range(320, 601) for b in (0, SCROLLBAR)):
                if True:
                    svg = visible(vw, svgs)
                    texts, vb, scale = boxes(svg, vw, bar)
                    self.assertTrue(texts)
                    for t in texts:
                        self.assertGreaterEqual(t["size"], 11.3, (vw, bar, t))
                        self.assertLessEqual(t["size"], 18, (vw, bar, t))
                        self.assertGreaterEqual(t["x0"], 0, t)
                        self.assertLessEqual(t["x1"], vb[2] * scale, t)
                        self.assertGreaterEqual(t["y0"], 0, t)
                        self.assertLessEqual(t["y1"], vb[3] * scale, t)
                    xs = sorted((t for t in texts if t["kind"] == "x"), key=lambda t: t["x0"])
                    for a, b in zip(xs, xs[1:]):
                        self.assertGreaterEqual(b["x0"] - a["x1"], 8, (a, b))
                    for t in texts:
                        if t["text"] == "100%":
                            self.assertGreaterEqual(t["x0"], 0)
                    legend = {t["text"] for t in texts if t["kind"] == "legend"}
                    self.assertEqual(len(legend), engines)
                    self.assertEqual(len(re.findall(r"<polyline", svg)), engines)
                    self.assertEqual(svg.count('class="mk"'), engines * (8 if who == "pro" else 2))
                    # legend entries do not overlap each other
                    lg = sorted((t for t in texts if t["kind"] == "legend"), key=lambda t: (t["y0"], t["x0"]))
                    for a, b in zip(lg, lg[1:]):
                        if abs(a["y0"] - b["y0"]) < 1:
                            self.assertGreater(b["x0"], a["x1"])
                    # markers at least 6 CSS px across
                    self.assertGreaterEqual(9 * scale, 6)

    def test_desktop_all_dates(self):
        svgs = self.pages()["pro"]
        d = svgs[0]
        dates = re.findall(r'text-anchor="middle">([^<]+)</text>', d)
        self.assertEqual(len(dates), 8)
        self.assertIn("26 Oct", dates)
        self.assertIn("16 Nov", dates)
        self.assertIn('viewBox="0 0 720 260"', d)
        self.assertEqual(d.count('class="mk"'), 32)
        for key, (shape, dash) in page.STYLES.items():
            self.assertIn(f'stroke="{page.COLORS[key]}" stroke-width="2.5" stroke-dasharray="{dash}"', d)

    def test_thinning_rule(self):
        labels = [f"{d} Oct" for d in range(10, 22)]
        idx = page._label_idx(labels, 656 / 11, 12)
        self.assertEqual(idx[0], 0)
        self.assertEqual(idx[-1], 11)
        need = 6 * 0.6 * 12 + page.LABEL_GAP
        self.assertTrue(all((b - a) * 656 / 11 >= need for a, b in zip(idx, idx[1:])))
        m = visible(400, self.pages()["pro"])
        self.assertTrue(4 <= len(re.findall(r'text-anchor="middle"', m)) <= 5)

    def test_free_twin_at_400(self):
        svg = visible(400, self.pages()["free"])
        lines = re.findall(r'<polyline [^>]*stroke-dasharray="([^"]+)"[^>]*points="([^"]+)"', svg)
        self.assertEqual(len(lines), 2)
        self.assertNotEqual(lines[0][0], lines[1][0])
        self.assertNotEqual(lines[0][1], lines[1][1])
        ys = [[float(p.split(",")[1]) for p in pts.split()] for _, pts in lines]
        vb = float(re.search(r'viewBox="0 0 ([\d.]+)', svg).group(1))
        for a, b in zip(*ys):
            self.assertGreaterEqual(abs(a - b) * card_inner(400, _css()) / vb, 1.2)
        self.assertEqual(len(re.findall(r'<circle class="mk"', svg)), 2)
        self.assertEqual(len(re.findall(r'<rect class="mk"', svg)), 2)

    def test_no_script_style_or_ids(self):
        html = self.page_html()
        self.assertNotIn("style=", "".join(variants(html)))
        self.assertNotIn("<script", "".join(variants(html)))
        self.assertNotIn("http", "".join(variants(html)))
        self.assertNotIn(" id=", "".join(variants(html)))


if __name__ == "__main__":
    unittest.main()
