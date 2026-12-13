"""Scenarios that spend one of AVC's few free-check slots per sandbox day. Named to run last so the older scenarios keep their budget."""
import os, uuid
import qa
from s_avc import BODY, _free_check


def test_avc_15_email_without_consent_is_not_stored():
    """QA 2026-12-13: a free check with an email and consent false still writes the email to the lead file.
    Related: server.py clean() uses bool(d.get("consent")), so the string "false" counts as consent."""
    em = "qa-noconsent-%s@example.com" % uuid.uuid4().hex[:8]
    _free_check({**BODY, "email": em, "consent": False})
    root = os.path.join(os.environ["QA_STATE"], "avc")
    hits = [os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs if f.endswith(".json")
            and em in open(os.path.join(d, f), encoding="utf-8", errors="ignore").read()]
    assert not hits, "email stored although consent was false"
