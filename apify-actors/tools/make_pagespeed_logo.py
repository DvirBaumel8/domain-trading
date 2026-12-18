#!/usr/bin/env python3
"""Draws bulk-pagespeed-checker's logo.png (512x512, flat colours: a speed gauge with a needle in the fast zone). Standard library only.

Same dark navy style as tools/make_podcast_logo.py. No text and no third-party mark.
Run: python3 tools/make_pagespeed_logo.py [output.png]. The default output is the staged copy
(proposals/trust-copy-2026-12-18/bulk-pagespeed-checker/logo.png, CR-apify-risk-followups-and-icon-2026-12-18);
the result is committed, so nothing runs at build time.
"""
from __future__ import annotations

import math
import struct
import sys
import zlib
from pathlib import Path

SIZE = 512
BG, SLOW, MID, FAST, NEEDLE = (17, 24, 39), (248, 113, 113), (251, 191, 36), (52, 211, 153), (248, 250, 252)
CX, CY = 256, 316                       # gauge centre
R_OUT, R_IN = 190, 146                   # the arc ring
GAP = math.radians(3)                    # gap between the three zones
NEEDLE_DEG, NEEDLE_LEN, NEEDLE_W, HUB = 38, 158, 8, 26
SS = 3                                   # 3x3 samples per pixel for smooth edges
BOX = (CX - R_OUT - 2, CY - R_OUT - 2, CX + R_OUT + 2, CY + HUB + 2)  # every shape sits inside this box


def needle(x: float, y: float) -> bool:
    a = math.radians(NEEDLE_DEG)
    ex, ey = CX + NEEDLE_LEN * math.cos(a), CY - NEEDLE_LEN * math.sin(a)
    dx, dy = ex - CX, ey - CY
    t = max(0.0, min(1.0, ((x - CX) * dx + (y - CY) * dy) / (dx * dx + dy * dy)))
    return (x - CX - t * dx) ** 2 + (y - CY - t * dy) ** 2 <= NEEDLE_W ** 2


def colour(x: float, y: float) -> tuple[int, int, int]:
    d2 = (x - CX) ** 2 + (y - CY) ** 2
    if d2 <= HUB * HUB or needle(x, y):
        return NEEDLE
    if y <= CY and R_IN * R_IN <= d2 <= R_OUT * R_OUT:
        th = math.atan2(CY - y, x - CX)        # 0 = right (fast) .. pi = left (slow)
        third = math.pi / 3
        for k, c in enumerate((FAST, MID, SLOW)):
            if k * third + (GAP / 2 if k else 0) <= th <= (k + 1) * third - (GAP / 2 if k < 2 else 0):
                return c
    return BG


def render() -> bytes:
    rows = []
    bg = bytes(BG)
    x0, y0, x1, y1 = BOX
    for y in range(SIZE):
        row = bytearray([0])
        for x in range(SIZE):
            if not (x0 <= x <= x1 and y0 <= y <= y1):  # outside every shape's box: plain background, same bytes
                row += bg
                continue
            acc = [0, 0, 0]
            for i in range(SS):
                for j in range(SS):
                    c = colour(x + (i + 0.5) / SS, y + (j + 0.5) / SS)
                    for k in range(3):
                        acc[k] += c[k]
            row += bytes(a // (SS * SS) for a in acc)
        rows.append(bytes(row))
    return b"".join(rows)


def png(raw: bytes) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    default = Path(__file__).resolve().parents[1] / "proposals" / "trust-copy-2026-12-18" / "bulk-pagespeed-checker" / "logo.png"
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    out.write_bytes(png(render()))
    print(f"wrote {out}")
