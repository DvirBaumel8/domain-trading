"""The live scanner: 3 generic questions, 2 engines (Gemini without search, Claude with search), same answer() interface as
StoredScanner. Prompts carry only the question text: never the business name, website, email, visitor name or contact id."""
import re, threading, time

import llm
from scan import NoAnswer, norm

SUFFIX = "\n\nAnswer with a short numbered list of business names only. If you do not know, say so."
MAX_NAMES = 12
# copied from ai-visibility-check/engine/aivis/parse.py NOT_SURE (not imported): a line where the model says it does not know
NOT_SURE = re.compile(r"\b(not sure|unsure|don'?t know|do not know|cannot (?:verify|confirm|provide|find)|can'?t "
                      r"(?:verify|confirm|provide|find)|unable to|no (?:specific |reliable |known )?(?:information|"
                      r"businesses|record)|as an ai|i(?: am|'m) not|i have no|no way to|say so instead|"
                      r"instead of guessing|not aware of|could not find|couldn'?t find|does not exist|may not exist|"
                      r"might not exist|i apologi[sz]e|sorry)\b", re.I)
LEAD = re.compile(r"^\s*(?:\d{1,3}[.)]|[-*•–])\s+")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
BLURB = re.compile(r"\s[-–—]\s|\s\(|:\s")
URL = re.compile(r"https?://|www\.|://", re.I)


def _key(n):
    return norm(n) or n.casefold()


def _tidy(s):
    s = re.sub(r"[*_`#]+", "", s)
    s = BLURB.split(s + " ", 1)[0]
    return s.strip(" \t.,;:!?\"'")


def extract_names(text):
    """Business names from a numbered, bulleted or bold list. Deterministic, at most 12, no URLs, 2 to 80 characters."""
    out, seen = [], set()
    for line in (text or "").splitlines():
        line = line[:600]
        b = BOLD.search(line)
        if b:
            cand = b.group(1).strip()
            if cand.endswith(":") or NOT_SURE.search(cand):
                continue
        elif LEAD.match(line) and not NOT_SURE.search(line):
            cand = LEAD.sub("", line, 1)
        else:
            continue
        name = _tidy(cand)
        if not 2 <= len(name) <= 80 or URL.search(name) or _key(name) in seen:
            continue
        seen.add(_key(name))
        out.append(name)
        if len(out) == MAX_NAMES:
            break
    return out


class LiveScanner:
    live = True

    def __init__(self, cfg, opener=None, clock=time.monotonic):
        self.clock, self.timeout = clock, cfg["SCAN_TIMEOUT_S"]
        self.meter = llm.Meter(cfg["COST_PER_SCAN_USD"])
        self._deadline = None
        left = lambda: None if self._deadline is None else self._deadline - self.clock()      # noqa: E731
        self.engines = []
        if cfg["GEMINI_KEY"]:
            self.engines.append(llm.GeminiMemory(cfg["GEMINI_KEY"], cfg["MODEL_GEMINI"], self.meter, opener, left))
        if cfg["ANTHROPIC_KEY"]:
            self.engines.append(llm.ClaudeSearch(cfg["ANTHROPIC_KEY"], cfg["MODEL_CLAUDE"], self.meter, opener, left))

    @property
    def cost_usd(self):
        return self.meter.spent

    def answer(self, question, category):
        if self._deadline is None:
            self._deadline = self.clock() + self.timeout
        if self.clock() >= self._deadline:
            raise NoAnswer("deadline")
        prompt = question + SUFFIX
        replies = {}

        def ask(client):
            try:
                replies[client.engine] = extract_names(client.ask(prompt))
            except Exception:                       # any failure is "no answer" for this engine, never a name
                replies[client.engine] = []
        threads = [threading.Thread(target=ask, args=(c,), daemon=True) for c in self.engines]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        pooled, seen = [], set()
        for engine in ("gemini", "claude"):
            for n in replies.get(engine, []):
                if _key(n) not in seen:
                    seen.add(_key(n))
                    pooled.append(n)
        if not pooled:
            raise NoAnswer("no_answer")
        return pooled[:MAX_NAMES]
