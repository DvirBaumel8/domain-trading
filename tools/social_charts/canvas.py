"""Brand canvas: Pillow only, drawn at 2x and downscaled. Records every text and every value used."""

import glob
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

NAVY = (15, 40, 90)
GREEN = (22, 163, 74)
WHITE = (255, 255, 255)
MUTED = (159, 179, 209)
HANDLE = "@DomainTrading8"
LOGO = Path(__file__).parent / "assets" / "logo-bars-512.png"
# Series colours (all readable on navy); Dvir is muted so bot shares stay honest.
SERIES = {"Gavriel": (22, 163, 74), "DOM Architect": (96, 165, 250), "Claude": (251, 191, 36),
          "Buyer": (244, 114, 182), "Other": (192, 132, 252), "Dvir": (112, 134, 170)}

_FONT_CACHE = {}


def mix(c, t, a):
    return tuple(round(c[i] * (1 - a) + t[i] * a) for i in range(3))


GRID = mix(NAVY, WHITE, 0.14)
PANEL = mix(NAVY, WHITE, 0.07)


def _font_path(bold):
    names = ["Inter-Bold", "Inter_18pt-Bold", "Inter"] if bold else ["Inter-Regular", "Inter_18pt-Regular", "Inter"]
    for n in names:
        hits = sorted(glob.glob(f"/usr/share/fonts/**/{n}*.ttf", recursive=True))
        if hits:
            return hits[0]
    for p in glob.glob("/usr/share/fonts/**/DejaVuSans" + ("-Bold" if bold else "") + ".ttf", recursive=True):
        return p
    return None


def font(px, bold=False):
    k = (px, bold)
    if k not in _FONT_CACHE:
        p = _font_path(bold)
        try:
            _FONT_CACHE[k] = ImageFont.truetype(p, px) if p else ImageFont.load_default(px)
        except OSError:
            _FONT_CACHE[k] = ImageFont.load_default(px)
    return _FONT_CACHE[k]


class Canvas:
    def __init__(self, w, h, ss=2):
        self.w, self.h, self.ss = w, h, ss
        self.img = Image.new("RGB", (w * ss, h * ss), NAVY)
        self.d = ImageDraw.Draw(self.img)
        self.short = min(w, h)
        self.margin = round(self.short * 0.06)
        self.texts, self.drawn = [], []

    # sizes in 1x pixels, never under 22
    def fs(self, frac):
        return max(22, round(self.short * frac))

    def use(self, v):
        """Mark a value object as drawn and return its value."""
        if v["id"] not in self.drawn:
            self.drawn.append(v["id"])
        return v["value"]

    def _s(self, *xs):
        return [round(x * self.ss) for x in xs]

    def rect(self, x0, y0, x1, y1, fill, radius=0):
        box = self._s(x0, y0, x1, y1)
        if radius:
            self.d.rounded_rectangle(box, radius=radius * self.ss, fill=fill)
        else:
            self.d.rectangle(box, fill=fill)

    def line(self, pts, fill, width=2):
        self.d.line([tuple(self._s(*p)) for p in pts], fill=fill, width=max(1, round(width * self.ss)), joint="curve")

    def dot(self, x, y, r, fill):
        self.d.ellipse(self._s(x - r, y - r, x + r, y + r), fill=fill)

    def text(self, xy, s, size, fill=WHITE, anchor="la", bold=False):
        self.texts.append(s)
        self.d.text(self._s(*xy), s, font=font(size * self.ss, bold), fill=fill, anchor=anchor)

    def width(self, s, size, bold=False):
        return font(size * self.ss, bold).getlength(s) / self.ss

    def fit(self, s, size, maxw, bold=False):
        """Shrink size (never under 22) until s fits maxw."""
        while size > 22 and self.width(s, size, bold) > maxw:
            size -= 1
        return size

    def header(self, title, subtitle):
        m = self.margin
        ts = self.fs(0.05)
        ts = self.fit(title, ts, self.w - 2 * m, True)
        self.text((m, m), title, ts, WHITE, "la", True)
        self.text((m, m + ts * 1.25), subtitle, self.fs(0.03), MUTED)
        return m + ts * 1.25 + self.fs(0.03) * 1.6

    def footer(self):
        """Logo and handle in the bottom-right corner; returns the y where content must end."""
        m = self.margin
        lg = round(self.short * 0.09)
        logo = Image.open(LOGO).convert("RGB").resize((lg * self.ss, lg * self.ss), Image.LANCZOS)
        y = self.h - m * 0.6 - lg
        self.img.paste(logo, (round((self.w - m) * self.ss) - logo.width, round(y * self.ss)))
        self.text((self.w - m - lg - 16, y + lg / 2), HANDLE, self.fs(0.03), MUTED, "rm")
        return y - 12

    def tile(self, x0, y0, x1, y1, big, small, big_color=WHITE, big_frac=0.07):
        self.rect(x0, y0, x1, y1, PANEL, radius=14)
        pad = 16
        bs = self.fit(big, self.fs(big_frac), x1 - x0 - 2 * pad, True)
        self.text(((x0 + x1) / 2, y0 + (y1 - y0) * 0.40), big, bs, big_color, "mm", True)
        ss_ = self.fit(small, self.fs(0.026), x1 - x0 - 2 * pad)
        self.text(((x0 + x1) / 2, y0 + (y1 - y0) * 0.80), small, ss_, MUTED, "mm")

    def final(self):
        return self.img.resize((self.w, self.h), Image.LANCZOS)

    def save(self, path):
        out = self.final()
        out.save(path, optimize=True)
        return out
