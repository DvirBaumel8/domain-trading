#!/usr/bin/env python3
"""One icon system for the 8 public Store actors (CR-pass2-customer-eye-fixes-2026-12-19, P1-Apify; Growth 3.1). $0, offline.

512x512 PNG, a rounded square (radius 96 px) in navy #0F1E3D, a white line icon and one accent in #3B82F6; no check badges.
Drawn at 4x and scaled down for smooth edges. Each icon is written at its actor's live icon path inside this stage folder
(`<actor>/logo.png`, or `.actor/icon.png` for ai-brand-mention-check), never into a live actor folder. Upload is by hand in
Apify Console after Dvir's yes. Needs Pillow (a dev tool here, never an actor dependency):

    python3 apify-actors/proposals/pass2-customer-eye-2026-12-19/make_icons.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SIZE, RADIUS, SCALE = 512, 96, 4
NAVY, WHITE, ACCENT = (15, 30, 61, 255), (255, 255, 255, 255), (59, 130, 246, 255)
LINE = 22  # stroke width at 512 px
ICON_PATHS = {
    "bulk-dns-email-auth-checker": "logo.png",
    "bulk-domain-availability-checker": "logo.png",
    "domain-checkup-report": "logo.png",
    "sitemap-url-extractor": "logo.png",
    "broken-link-auditor": "logo.png",
    "bulk-pagespeed-checker": "logo.png",
    "ai-brand-mention-check": ".actor/icon.png",
    "podcast-transcriber": "logo.png",
}


class Pen:
    """Coordinates in 512-px units; draws at SCALE."""

    def __init__(self, d: ImageDraw.ImageDraw):
        self.d = d

    def _p(self, pts):
        return [(x * SCALE, y * SCALE) for x, y in pts]

    def line(self, pts, color=WHITE, w=LINE):
        self.d.line(self._p(pts), fill=color, width=w * SCALE, joint="curve")
        for x, y in (pts[0], pts[-1]):  # round caps
            self.dot(x, y, w / 2, color)

    def dot(self, x, y, r, color=WHITE):
        self.d.ellipse([(x - r) * SCALE, (y - r) * SCALE, (x + r) * SCALE, (y + r) * SCALE], fill=color)

    def ring(self, x, y, r, color=WHITE, w=LINE):
        self.d.ellipse([(x - r) * SCALE, (y - r) * SCALE, (x + r) * SCALE, (y + r) * SCALE], outline=color, width=w * SCALE)

    def rect(self, box, color=WHITE, w=LINE, radius=18):
        x0, y0, x1, y1 = box
        self.d.rounded_rectangle([x0 * SCALE, y0 * SCALE, x1 * SCALE, y1 * SCALE], radius=radius * SCALE, outline=color, width=w * SCALE)

    def arc(self, box, start, end, color=WHITE, w=LINE):
        self.d.arc([v * SCALE for v in box], start, end, fill=color, width=w * SCALE)


def envelope(p: Pen):  # bulk-dns-email-auth-checker: an envelope and a shield
    p.rect((112, 160, 360, 336))
    p.line([(120, 172), (236, 262), (352, 172)])
    p.d.polygon(p._p([(330, 250), (410, 278), (402, 352), (370, 392), (338, 352), (330, 278)]), fill=ACCENT)


def globe(p: Pen):  # bulk-domain-availability-checker: a globe and a search dot
    p.ring(240, 256, 128)
    p.d.ellipse(p._p([(184, 128), (296, 384)]), outline=WHITE, width=LINE * SCALE)
    p.line([(116, 256), (364, 256)])
    p.line([(136, 196), (344, 196)], w=16)
    p.line([(136, 316), (344, 316)], w=16)
    p.ring(368, 360, 44, ACCENT)
    p.line([(398, 392), (424, 418)], ACCENT)


def report(p: Pen):  # domain-checkup-report: a page with lines and a score bar
    p.rect((140, 104, 372, 408))
    for y in (172, 220, 268):
        p.line([(188, y), (324, y)], w=18)
    p.line([(188, 340), (300, 340)], ACCENT, w=30)


def sitemap(p: Pen):  # sitemap-url-extractor: a tree of pages
    p.rect((216, 112, 296, 176), radius=12)
    p.line([(256, 176), (256, 232)])
    p.line([(152, 232), (360, 232)])
    for x in (152, 256, 360):
        p.line([(x, 232), (x, 288)])
        p.rect((x - 40, 288, x + 40, 352), ACCENT if x == 360 else WHITE, radius=12)


def broken_link(p: Pen):  # broken-link-auditor: a chain with a gap
    p.d.rounded_rectangle(p._p([(104, 216), (244, 296)]), radius=40 * SCALE, outline=WHITE, width=LINE * SCALE)
    p.d.rounded_rectangle(p._p([(268, 216), (408, 296)]), radius=40 * SCALE, outline=WHITE, width=LINE * SCALE)
    p.line([(256, 150), (256, 186)], ACCENT, w=18)
    p.line([(256, 326), (256, 362)], ACCENT, w=18)
    p.line([(206, 164), (222, 190)], ACCENT, w=14)
    p.line([(306, 348), (290, 322)], ACCENT, w=14)


def gauge(p: Pen):  # bulk-pagespeed-checker: a speed gauge
    p.arc((120, 140, 392, 412), 180, 360)
    for a in range(180, 361, 45):
        r = math.radians(a)
        p.line([(256 + 112 * math.cos(r), 276 + 112 * math.sin(r)), (256 + 96 * math.cos(r), 276 + 96 * math.sin(r))], w=12)
    r = math.radians(305)
    p.line([(256, 276), (256 + 92 * math.cos(r), 276 + 92 * math.sin(r))], ACCENT, w=20)
    p.dot(256, 276, 22, ACCENT)
    p.line([(160, 352), (352, 352)], w=18)


def bubble(p: Pen):  # ai-brand-mention-check: a speech bubble and a spark
    p.d.rounded_rectangle(p._p([(104, 128), (376, 320)]), radius=48 * SCALE, outline=WHITE, width=LINE * SCALE)
    p.line([(168, 320), (152, 384), (232, 320)])
    for y, x1 in ((196, 312), (252, 264)):
        p.line([(168, y), (x1, y)], w=18)
    cx, cy, r = 384, 332, 58
    star = [(cx + (r if i % 2 == 0 else r * 0.38) * math.cos(math.radians(-90 + 45 * i)),
             cy + (r if i % 2 == 0 else r * 0.38) * math.sin(math.radians(-90 + 45 * i))) for i in range(8)]
    p.d.polygon(p._p(star), fill=ACCENT)


def mic(p: Pen):  # podcast-transcriber: a microphone and text lines
    p.d.rounded_rectangle(p._p([(152, 104), (248, 272)]), radius=48 * SCALE, outline=WHITE, width=LINE * SCALE)
    p.arc((116, 168, 284, 330), 0, 180)
    p.line([(200, 330), (200, 392)])
    p.line([(152, 400), (248, 400)])
    for y, x1 in ((180, 408), (236, 392), (292, 408)):
        p.line([(304, y), (x1, y)], ACCENT if y == 236 else WHITE, w=18)


DRAW = {"bulk-dns-email-auth-checker": envelope, "bulk-domain-availability-checker": globe, "domain-checkup-report": report,
        "sitemap-url-extractor": sitemap, "broken-link-auditor": broken_link, "bulk-pagespeed-checker": gauge,
        "ai-brand-mention-check": bubble, "podcast-transcriber": mic}


def icon(name: str) -> Image.Image:
    big = SIZE * SCALE
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, big - 1, big - 1], radius=RADIUS * SCALE, fill=NAVY)
    DRAW[name](Pen(d))
    return img.resize((SIZE, SIZE), Image.LANCZOS)


def main(out: Path = HERE) -> int:
    for name, rel in ICON_PATHS.items():
        dst = out / name / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        icon(name).save(dst, "PNG", optimize=True)
        print(f"wrote {dst.relative_to(out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
