"""Paid only (Dvir, 26 Dec 2026: "cancel everything of ours that is free, only paid"). On by default; AVC_FREE_CHECK=1 brings the free
quick check, the free crawler tool and the agencies' free sample back. The sample report stays: it is an example, not a service.
Results made before the change keep their links. server.py asks `on()` and passes every public page through `page()`."""
import os
import re

API_MESSAGE = "The free check has ended. The full AI Visibility Check is a paid report."
_CHECK_SECTION = re.compile(rb'\n?<section id="check">.*?</section>\n?', re.S)
_AGENCY_SECTION = re.compile(rb'\n?<section id="contact">.*?</section>', re.S)
_CHECK_LINK = re.compile(rb'<a\b[^>]*href="(?:https?://[^"/]+)?/?(?:index\.html)?(?:\?[^"#]*)?#check"[^>]*>.*?</a>', re.S)
_AGENCY_MAIL = re.compile(rb"<script>const c=window\.AIVIS_CONFIG\.contactEmail;[^<]*</script>")
_TERMS_FREE = re.compile(rb"<h2>The free quick check is different</h2>\n?<p>.*?</p>\n?", re.S)
_PRIVACY_TOOL = re.compile(rb"<li><b>AI crawler check:</b>.*?</li>\n?", re.S)


def on():
    """Read at request time; only exactly '1' in AVC_FREE_CHECK turns paid-only off."""
    return os.environ.get("AVC_FREE_CHECK") != "1"


def page(raw):
    if not on():
        return raw
    raw = raw.replace(b" Free quick check.\"", b"\"")
    raw = raw.replace(b'<a class="btn" href="#check">Try the free quick check</a>', b'<a class="btn" href="#buy">Get the full report</a>')
    raw = _CHECK_SECTION.sub(b"\n", raw)
    raw = _AGENCY_SECTION.sub(b"", raw)
    raw = raw.replace(b'<a class="btn" href="#contact">Free sample on one of your clients</a> &nbsp; ', b"")
    raw = raw.replace(b'&nbsp; <a href="/#check">or run the free', b'<a href="/#check">or run the free')
    raw = _CHECK_LINK.sub(b"", raw)
    raw = raw.replace(b'<a class="btn" href="#contact">Get a free sample on your client</a>', b"")
    raw = _AGENCY_MAIL.sub(b"", raw)
    raw = raw.replace(b"reserve a founding spot free on", b"reserve a founding spot on")
    raw = _TERMS_FREE.sub(b"", raw)
    raw = _PRIVACY_TOOL.sub(b"", raw)
    raw = raw.replace(b"a paid report or a free quick check we send", b"a paid report we send")
    raw = raw.replace(b"if you run the free quick check, we store the details you entered so we can show or send the result.",
                      b"it has ended; for checks run before that, we stored the details you entered so we could show the result.")
    return raw
