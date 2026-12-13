"""Per-process rate limits (memory only): a bucket and a key map to the times of recent hits.
Used by the reservation route and the operator bearer check (bad tokens)."""
import threading, time

BAD_TOKEN_PER_MINUTE = 30
mono = time.time                      # tests replace this

_HITS = {}
_HLOCK = threading.Lock()


def limited(bucket, key, limit, window=60):
    t = mono()
    with _HLOCK:
        ts = [x for x in _HITS.get((bucket, key), []) if t - x < max(window, 60)]    # keep the longest window in use
        _HITS[(bucket, key)] = ts
        return len([x for x in ts if t - x < window]) >= limit


def note(bucket, key):
    with _HLOCK:
        _HITS.setdefault((bucket, key), []).append(mono())


def reset_limits():
    with _HLOCK:
        _HITS.clear()
