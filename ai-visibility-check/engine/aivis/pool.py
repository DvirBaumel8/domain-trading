"""The shared answer pool (CR-AVC-COST-CUT part 2, COST-2). Off unless AIVIS_ANSWER_POOL_DIR is set.

The 24 or 30 questions never name the customer, so a stored answer to one can serve another customer in the same
city and trade (the city and trade are inside the question text). One file per entry in the pool directory, named by
the hash of the key: engine, exact model id, mode, question text, round, schema version. An entry holds the answer
text, its citations, the usage of the original call and the time it was collected. No customer data, no business
name. A Google-grounded Gemini answer is never written and never read. This code deletes nothing: a newer entry
replaces an older one, a stale one is just not read. Time comes from an injected clock; no network."""
import datetime as _dt
import hashlib
import json
import os
import tempfile

from .audit import saved_answer

SCHEMA = 1
MODES = ("web-search", "model-memory")
DAY = 86400.0


def poolable(engine: str, mode: str) -> bool:
    """Never a Google-grounded Gemini answer, whatever the switches say; only the two known modes."""
    return mode in MODES and not (engine == "gemini" and mode == "web-search")


def _stamp(now) -> str:
    return now.astimezone(_dt.timezone.utc).isoformat(timespec="seconds")


class Pool:
    def __init__(self, folder: str, days: int, clock=None):
        self.folder, self.days = folder, days
        self.clock = clock or (lambda: _dt.datetime.now(_dt.timezone.utc))
        self.misses = 0         # poolable calls this run had to make

    @classmethod
    def from_env(cls, config, clock=None):
        """The pool of this run, or None when it is off (no directory, or AIVIS_POOL_DAYS=0)."""
        folder, days = config.pool_dir(), config.pool_days()
        return cls(folder, days, clock) if folder and days > 0 else None

    def now(self):
        t = self.clock()
        return t if t.tzinfo else t.replace(tzinfo=_dt.timezone.utc)

    @staticmethod
    def key(engine, model, mode, prompt, run) -> str:
        raw = json.dumps([SCHEMA, engine, model, mode, prompt, int(run) + 1], ensure_ascii=True)   # round = repeat + 1
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _path(self, *key):
        return os.path.join(self.folder, self.key(*key) + ".json")

    def get(self, engine, model, mode, prompt, run):
        """-> Answer marked reused (and .pool_at = when it was collected), or None: absent, stale, other key, unreadable."""
        if not poolable(engine, mode):
            return None
        try:
            with open(self._path(engine, model, mode, prompt, run), encoding="utf-8") as f:
                x = json.load(f)
            at = _dt.datetime.fromisoformat(x["collected_at"])
            if at.tzinfo is None:
                at = at.replace(tzinfo=_dt.timezone.utc)
            age = (self.now() - at).total_seconds()
            if (x["v"], x["provider"], x["model"], x["mode"], x["prompt"], x["round"]) != \
                    (SCHEMA, engine, model, mode, prompt, int(run) + 1) or not 0 <= age <= self.days * DAY \
                    or not str(x["text"]).strip():
                return None
            ans = saved_answer({"provider": engine, "prompt": prompt, "text": x["text"], "mode": mode,
                                "citations": x.get("citations", []), "repeat": run}, model,
                               {**(x.get("usage") or {}), "reused": True})
        except (OSError, ValueError, KeyError, TypeError):
            return None
        ans.pool_at = at
        return ans

    def put(self, engine, model, mode, prompt, run, ans) -> bool:
        """Write one paid answer. Best effort: a full disk never fails an order."""
        if not poolable(engine, mode) or not (ans.text or "").strip() or (ans.usage or {}).get("reused"):
            return False
        entry = {"v": SCHEMA, "provider": engine, "model": model, "mode": mode, "prompt": prompt,
                 "round": int(run) + 1, "text": ans.text, "citations": list(ans.citations or []),
                 "usage": {k: v for k, v in (ans.usage or {}).items() if k != "reused"},
                 "collected_at": _stamp(self.now())}
        try:
            os.makedirs(self.folder, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self.folder, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(entry, f)
            os.replace(tmp, self._path(engine, model, mode, prompt, run))
            return True
        except OSError:
            return False

    def watch(self, provider, model, mode):
        """Write every answer this provider makes, as it arrives (so a cap stop still pools what was paid for)."""
        if not poolable(provider.name, mode):
            return
        ask, engine = provider.ask, provider.name

        def asked(prompt, city="", run=0):
            ans = ask(prompt, city=city, run=run)
            self.misses += 1            # a call that was made (a refused or failed one is not a miss)
            self.put(engine, model, mode, prompt, run, ans)
            return ans
        provider.ask = asked


def summary(records, pool) -> dict:
    """pool_hits, pool_misses, pool_oldest_days of a finished run (records: (Answer, mentions, intent))."""
    ages = [(pool.now() - a.pool_at).total_seconds() / DAY for a, _, _ in records if getattr(a, "pool_at", None)]
    return {"pool_hits": len(ages), "pool_misses": pool.misses,
            "pool_oldest_days": round(max(ages), 2) if ages else 0}
