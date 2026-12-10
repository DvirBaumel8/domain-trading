"""Extensionless legal paths: /terms, /privacy, /refunds, /faq answer 301 to /<name>.html (CR-LEGAL-LINKS-GHL).

Pure: `location()` takes the raw request target and returns the Location or None. `send()` writes the answer and
calls nothing else (no tracking, no hit log, no PV line)."""
import urllib.parse

NAMES = ("terms", "privacy", "refunds", "faq")
_SAFE = "%:@!$&'()*+,;=-._~/?[]"        # the same safe set as server._redirect


def location(raw):
    parts = urllib.parse.urlsplit(raw)
    path = parts.path
    if path.endswith("/"):
        path = path[:-1]
    name = path[1:]
    if not path.startswith("/") or name not in NAMES:
        return None
    loc = "/" + name + ".html"
    if "?" in raw.split("#", 1)[0]:
        loc += "?" + urllib.parse.quote(parts.query, safe=_SAFE)
    return loc


def send(h, loc):
    h.send_response(301)
    h.send_header("Location", loc)
    h.send_header("Content-Length", "0")
    h.send_header("Cache-Control", "public, max-age=3600")
    h.end_headers()
