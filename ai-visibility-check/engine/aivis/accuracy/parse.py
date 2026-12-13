"""D3: split an answer into prose and the FACTS block, run the entity check, keep safe citations. Pure, no I/O."""
import html
import re
from dataclasses import dataclass, field

STOP = frozenset("llc inc co corp ltd the and of".split())
EMPTY = frozenset(("", "none", "unknown", "n/a", "na", "not sure", "not stated", "-", "null", "unsure"))
MAX_CITATIONS = 8
_FACTS_LINE = re.compile(r"^[\s>*_#`\-]*facts[\s:*_`]*$", re.I)
_LABEL_LINE = re.compile(r"^[\s>*_`\-•]*([A-Za-z_]+)[\s*_`]*:\s*(.*?)\s*$")


@dataclass
class Parsed:
    prose: str = ""
    facts: dict = field(default_factory=dict)   # label (lower case) -> value text; labels with an empty value are absent
    has_block: bool = False
    entity_ok: bool = True
    entity_reason: str = ""
    citations: list = field(default_factory=list)

    @property
    def sure(self) -> bool:
        """A parse the re-ask round may rely on: a FACTS block and the right business."""
        return self.has_block and self.entity_ok

    @property
    def prose_html(self) -> str:
        return html.escape(self.prose)


def tokens(s: str) -> list:
    return [t for t in re.findall(r"[a-z0-9]+", str(s).lower().replace("&", " and ")) if t not in STOP]


def split_answer(text: str):
    """(prose, {label: value}, has_block). The block starts at a line holding only FACTS (any letter case)."""
    lines = str(text or "").splitlines()
    for i, ln in enumerate(lines):
        if _FACTS_LINE.match(ln):
            facts = {}
            for raw in lines[i + 1:]:
                m = _LABEL_LINE.match(raw)
                if m:
                    val = m.group(2).strip().strip("*_`").strip()
                    if val.lower().strip(".") not in EMPTY:
                        facts[m.group(1).lower()] = val
            return "\n".join(lines[:i]).strip(), facts, True
    return str(text or "").strip(), {}, False


def clean_citations(urls) -> list:
    """Only http and https URLs, at most 8, duplicates removed (order kept)."""
    out = []
    for u in urls or []:
        u = str(u or "").strip()
        if re.match(r"https?://[^\s<>\"']+$", u, re.I) and u not in out:
            out.append(u)
        if len(out) == MAX_CITATIONS:
            break
    return out


def _city_ok(said_city: str, typed_city: str) -> bool:
    return " ".join(tokens(typed_city)) in " ".join(tokens(said_city))


def entity_check(name: str, city: str, prose: str, facts: dict, has_block: bool):
    """(ok, reason). The `business` line (or, with no block, the prose) must contain at least 50% of the typed name's
    significant tokens; a `city` line, if present, must match the typed city."""
    typed = tokens(name)
    haystack = facts.get("business", "") if has_block and facts.get("business") else (prose if not has_block else "")
    if has_block and not facts.get("business"):
        haystack = prose            # block without a business line: the prose has to carry the name
    said = set(tokens(haystack))
    if typed and sum(t in said for t in typed) / len(typed) < 0.5:
        return False, "business"
    if has_block and facts.get("city") and not _city_ok(facts["city"], city):
        return False, "city"
    return True, ""


def parse_answer(text: str, citations, name: str, city_name: str) -> Parsed:
    prose, facts, has_block = split_answer(text)
    ok, why = entity_check(name, city_name, prose, facts, has_block)
    return Parsed(prose=prose, facts=facts, has_block=has_block, entity_ok=ok, entity_reason=why,
                  citations=clean_citations(citations))
