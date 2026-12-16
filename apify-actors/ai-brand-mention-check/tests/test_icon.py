"""CR-apify-brand-mention-output-and-listing A1.2: the Actor icon, 512x512 PNG plus its SVG source, made by scripts/make_icon.py."""
import importlib.util
import struct
import zlib

from helpers import ROOT

ICON = ROOT / ".actor" / "icon.png"


def _gen():
    spec = importlib.util.spec_from_file_location("make_icon", ROOT / "scripts" / "make_icon.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_icon_is_a_valid_512_square_png():
    data = ICON.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, size, idat = 8, None, b""
    while pos < len(data):
        n, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        assert struct.unpack(">I", data[pos + 8 + n:pos + 12 + n])[0] == zlib.crc32(tag + body) & 0xFFFFFFFF
        if tag == b"IHDR":
            size = struct.unpack(">II", body[:8])
        elif tag == b"IDAT":
            idat += body
        pos += 12 + n
    assert size == (512, 512) and len(zlib.decompress(idat)) == 512 * (1 + 512 * 3)


def test_generator_reproduces_the_committed_png_and_svg():
    m = _gen()
    assert m.png(m.render()) == ICON.read_bytes()
    svg = (ROOT / ".actor" / "icon.svg").read_text()
    assert svg == m.svg() and 'viewBox="0 0 512 512"' in svg and "<image" not in svg and "<text" not in svg
