"""A provider that answers from a dict: no network, no key, no spend. Used by tests and by PART 2's test mode."""
from ..providers.base import Answer, Provider, ProviderError
from .cost import accuracy_cost_per_call
from .plan import qid_of_prompt


class ScriptedAccuracyProvider(Provider):
    """script: {question id: text | (text for ask 1, text for ask 2, ...)} for one engine. `citations`: {question id: [urls]} (or one URL list per ask), optional.
    A missing entry is a ProviderError (an unanswered question). `run` is the ask number minus one."""
    paid = False

    def __init__(self, engine: str, script: dict, citations: dict = None, mode: str = None):
        self.name = engine
        self.script, self.cites = dict(script), dict(citations or {})
        self.mode = mode or ("model-memory" if engine == "gemini" else "web-search")
        self.est_cost_per_call = accuracy_cost_per_call(engine)
        self.calls = []                         # (question id, ask number)

    @staticmethod
    def _pick(v, run):
        if isinstance(v, (list, tuple)):
            return v[run] if run < len(v) else (v[-1] if v else None)
        return v

    def ask(self, prompt, city="", run=0):
        qid = qid_of_prompt(prompt)
        self.calls.append((qid, run + 1))
        text = self._pick(self.script.get(qid), run)
        if text is None:
            raise ProviderError(f"{self.name}: no scripted answer for {qid}", reason="no_script")
        cites = self.cites.get(qid) or []
        if cites and isinstance(cites[0], (list, tuple)):       # one URL list per ask
            cites = self._pick(cites, run) or []
        usage = {"input_tokens": 0, "output_tokens": 0, "searches": 0, "cost_usd": 0.0, "measured": True, "scripted": True}
        return Answer(self.name, "scripted", prompt, text, list(cites), self.mode, 0.0, run, usage)
