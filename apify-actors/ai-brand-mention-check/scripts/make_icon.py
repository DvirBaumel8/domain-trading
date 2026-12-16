#!/usr/bin/env python3
"""Draws .actor/icon.png (512x512, flat colours: a speech bubble with a check mark) and its SVG source .actor/icon.svg.

Our own art, no third-party logo. Standard library only, same pattern as ../tools/make_podcast_logo.py. The results are
committed, so nothing runs at build time; tests/test_icon.py checks that this script reproduces both files byte for byte.
Run: python3 scripts/make_icon.py
"""
from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path

SIZE = 512
BG, BUBBLE, CHECK = (17, 24, 39), (99, 102, 241), (248, 250, 252)
BOX = (96, 104, 416, 352, 56)                     # bubble body: x0, y0, x1, y1, corner radius
TAIL = ((150, 330), (250, 330), (128, 428))       # bubble tail, a triangle under the body's left side
TICK = ((180, 232), (236, 288), (336, 184))        # check mark centre line
TICK_HALF = 22                                     # half the stroke width (round caps and joins)
SS = 3                                             # 3x3 samples per pixel for smooth edges


def _hex(c: tuple[int, int, int]) -> str:
    return "#%02x%02x%02x" % c


def svg() -> str:
    x0, y0, x1, y1, r = BOX
    tail = " ".join(f"{x},{y}" for x, y in TAIL)
    tick = " ".join(f"{x},{y}" for x, y in TICK)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 {SIZE} {SIZE}">\n'
            f'  <rect width="{SIZE}" height="{SIZE}" fill="{_hex(BG)}"/>\n'
            f'  <rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="{r}" fill="{_hex(BUBBLE)}"/>\n'
            f'  <polygon points="{tail}" fill="{_hex(BUBBLE)}"/>\n'
            f'  <polyline points="{tick}" fill="none" stroke="{_hex(CHECK)}" stroke-width="{2 * TICK_HALF}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>\n'
            '</svg>\n')


def _in_box(x: float, y: float) -> bool:
    x0, y0, x1, y1, r = BOX
    cx, cy = min(max(x, x0 + r), x1 - r), min(max(y, y0 + r), y1 - r)
    return x0 <= x <= x1 and y0 <= y <= y1 and (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def _in_tail(x: float, y: float) -> bool:
    (ax, ay), (bx, by), (cx, cy) = TAIL
    d1 = (x - bx) * (ay - by) - (ax - bx) * (y - by)
    d2 = (x - cx) * (by - cy) - (bx - cx) * (y - cy)
    d3 = (x - ax) * (cy - ay) - (cx - ax) * (y - ay)
    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))


def _near_tick(x: float, y: float) -> bool:
    for (ax, ay), (bx, by) in zip(TICK, TICK[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        if (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2 <= TICK_HALF * TICK_HALF:
            return True
    return False


def colour(x: float, y: float) -> tuple[int, int, int]:
    if _near_tick(x, y):
        return CHECK
    if _in_box(x, y) or _in_tail(x, y):
        return BUBBLE
    return BG


def render() -> bytes:
    rows = []
    bg = bytes(BG)
    for y in range(SIZE):
        row = bytearray([0])
        for x in range(SIZE):
            if not (95 <= x <= 417 and 103 <= y <= 429):  # outside every shape's box: plain background, same bytes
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
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / ".actor"
    (out / "icon.png").write_bytes(png(render()))
    (out / "icon.svg").write_text(svg())
    print(f"wrote {out / 'icon.png'} and {out / 'icon.svg'}")
