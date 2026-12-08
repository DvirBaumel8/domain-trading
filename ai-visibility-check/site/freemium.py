"""CR-AVC-FREEMIUM part A (flag AVC_FREEMIUM_UI, off): a short free result (teaser), then an email field to see the
full result on the same page. Nothing is emailed: AVC has no mailer.

The gated part (the other names beyond the top 3, the sources) lives only in memory (`HELD`), for the visitor who ran
the check, and is dropped with its job after JOB_KEEP_SECONDS. It is never written to disk or to the private store.
The stored lead gets email, consent and time only. Stdlib only; `server.py` wires the routes.
"""
import os
import re
import threading

FLAG = "AVC_FREEMIUM_UI"
TEASER_NAMES = 3                # other businesses shown before the gate
UNLOCK_PER_HOUR = 10            # unlock attempts per client address per hour
HOLD_SECONDS = 3600             # an instant result's gated part is kept this long
EXPIRED_MSG = "This check expired. Run it again."
EMAIL_MSG = "That email doesn't look right."
CONSENT_MSG = "Please tick the box to agree, then try again."
EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")      # the same pattern as server.clean()
EMPTY = {"status": "unlocked", "names": [], "citations": [], "suggestions": []}

PRIVACY_ANCHOR = b"<li><b>Free check:</b>"
PRIVACY_ITEM = ("<li><b>Email gate:</b> if you enter your email to see the full free result, we store that email with your "
                "check request and the time you agreed to be contacted. We do not send anything automatically.</li>\n").encode()

LOCK = threading.Lock()
HELD = {}           # job id -> {"rest", "citations", "suggestions", "public", "req", "ref", "lead", "expires", "counted", "internal", "origin"}
UNLOCK_LOG = {}     # client address -> times of recent unlock attempts (the address is not stored anywhere else)
DAILY = {}          # (client address, business, city, niche, UTC day) -> job id


def on():
    """Exactly '1' turns the feature on; read at request time."""
    return os.environ.get(FLAG) == "1"


def reset():
    with LOCK:
        HELD.clear(); UNLOCK_LOG.clear(); DAILY.clear()


def privacy_page(raw):
    """Flag on: one more item at the end of 'What we collect' on privacy.html (other pages have no anchor)."""
    i = raw.find(PRIVACY_ANCHOR)
    j = raw.find(b"</ul>", i) if i >= 0 else -1
    return raw[:j] + PRIVACY_ITEM + raw[j:] if j >= 0 else raw


def split_names(summary):
    """-> (teaser summary with the top 3 names, the rest). The input is not changed."""
    rows = list((summary or {}).get("names") or [])
    return {**(summary or {}), "names": rows[:TEASER_NAMES]}, rows[TEASER_NAMES:]


def hold(job_id, rest, citations, suggestions, public, req, ref, lead, expires, counted, internal=False, origin=None):
    with LOCK:
        HELD[job_id] = {"rest": list(rest), "citations": [dict(c) for c in citations or []],
                        "suggestions": list(suggestions or []), "public": public,
                        "req": {k: req.get(k, "") for k in ("business", "city", "niche")},
                        "ref": ref, "lead": lead, "expires": expires, "counted": bool(counted),
                        "internal": bool(internal), "origin": origin}      # the two last: CR-AVC-TRACK-INTERNAL, memory only


def gate_job(job_id, out, req, asked_on, expires):
    """A finished free job (status done): the public result is trimmed to the teaser and the rest is held in memory.
    -> the result to publish. `out` is not changed."""
    teaser, rest = split_names(out.get("names"))
    track_ref, has_email = req.get("_track") or ("", False)
    public = {k: v for k, v in out.items() if k not in ("names", "citations")}
    public.update({"names": teaser, "gate": True, "asked_on": asked_on})
    hold(job_id, rest, out.get("citations"), out.get("suggestions"), dict(public), req, track_ref, req.get("_lead", ""),
         expires, has_email, *(req.get("_mark") or (False, None)))
    return public


def gate_instant(job_id, result, req, ref, asked_on, now, has_email, lead, internal=False, origin=None):
    """An instant result: the rest of the names summary is held under a new in-memory id. -> the result to send."""
    teaser, rest = split_names(result.get("names"))
    public = {**result, "names": teaser, "id": job_id, "gate": True, "asked_on": asked_on}
    hold(job_id, rest, [], [], dict(public), req, ref, lead, now + HOLD_SECONDS, has_email, internal, origin)
    return public


def poll_view(job_id, out):
    """Flag on, the poll of a finished check: the teaser is served again while the job is in memory, never the gated part."""
    with LOCK:
        h = HELD.get(job_id)
    if h is not None and out.get("status") == "done":
        return dict(h["public"])
    return out


def prune(t):
    with LOCK:
        for j, h in list(HELD.items()):
            if t >= h["expires"]:
                HELD.pop(j, None)
        for ip, ts in list(UNLOCK_LOG.items()):
            ts[:] = [x for x in ts if t - x < 3600]
            if not ts:
                UNLOCK_LOG.pop(ip, None)
        for k in [k for k in DAILY if k[4] != day_of(t)]:
            DAILY.pop(k, None)


def day_of(t):
    import datetime
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d")


def unlock_allowed(ip, t):
    """Counts this attempt. False when the address has used its UNLOCK_PER_HOUR in the last hour."""
    with LOCK:
        ts = UNLOCK_LOG.setdefault(ip, [])
        ts[:] = [x for x in ts if t - x < 3600]
        if len(ts) >= UNLOCK_PER_HOUR:
            return False
        ts.append(t)
        return True


def check_key(ip, req, t):
    norm = lambda s: " ".join(re.sub(r"[^a-z0-9]+", " ", str(s).casefold()).split())      # noqa: E731
    return (ip, norm(req["business"]), norm(req["city"]), req["niche"], day_of(t))


def repeat_job(key, job_alive):
    """The job id of today's check for this business + city + category from this address, if `job_alive(id)`."""
    with LOCK:
        j = DAILY.get(key)
    return j if j and job_alive(j) else None


def remember_check(key, job_id):
    with LOCK:
        DAILY[key] = job_id


def validate(body):
    """-> (email, error, honeypot). The order of the contract: email, consent, honeypot."""
    email = str(body.get("email", "")).strip()[:160]
    if not EMAIL_RE.fullmatch(email):
        return "", EMAIL_MSG, False
    if body.get("consent") is not True:
        return "", CONSENT_MSG, False
    return email.lower(), "", bool(str(body.get("website", "") or "").strip())


def take(job_id, t):
    """The held entry of a job still in memory (a copy of its gated part), else None."""
    with LOCK:
        h = HELD.get(job_id)
        if h is None or t >= h["expires"]:
            return None
        return dict(h)


def mark_counted(job_id):
    """True once per job: the caller counts check_done_email only when this returns True."""
    with LOCK:
        h = HELD.get(job_id)
        if h is None or h["counted"]:
            return False
        h["counted"] = True
        return True


def unlocked(h):
    return {"status": "unlocked", "names": h["rest"], "citations": h["citations"], "suggestions": h["suggestions"]}
