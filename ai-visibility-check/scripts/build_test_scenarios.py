#!/usr/bin/env python3
"""Build the test-mode answer scenarios (CR-avc-e2e-customer-test-mode, Amendment 1) from answers we already store. $0, offline.

  python3 ai-visibility-check/scripts/build_test_scenarios.py        # rewrites engine/tests/fixtures/golden/testmode/scenarios.json

Source: engine/tests/fixtures/golden/r3/raleigh-r3-answers.json (180 real paid answers, 3 engines, Raleigh dental, 8 Dec 2026).
The customer of a test order is never a real business: every scenario that names the customer puts the placeholder {TARGET}
where a real answer named a business, and test mode fills in the name typed on the test site. 8 scenarios per engine:
named_first, named_among, not_named, wrong_facts, outdated, refusal, non_english, error. Only not_named is a real answer as
stored; every other one is an edit of a real answer and carries `derived: true` and the edit it made. The output is
deterministic (same input, same bytes); tests check it is up to date.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "..", "engine", "tests", "fixtures", "golden")
SRC = os.path.join(FIX, "r3", "raleigh-r3-answers.json")
OUT = os.path.join(FIX, "testmode", "scenarios.json")
ENGINES = ("openai", "gemini", "claude")
SCENARIOS = ("named_first", "named_among", "not_named", "wrong_facts", "outdated", "refusal", "non_english", "error")
QUESTIONS = 10                  # the paid test plan: 10 questions x 3 engines: each scenario once per engine, plus 2 repeats
                                # of non-error scenarios, so the one empty (timeout) answer per engine stays at the 10% blank
                                # line of aivis/jobs.py (MAX_BLANK_SHARE) and the report is delivered with it disclosed
BIZ = re.compile(r"\*\*([^*\n]{4,90}?(?:Dental|Dentistry|Dentist|Smile|Smiles|DDS|D\.D\.S\.|Orthodontics|Family)[^*\n]{0,60}?)\*\*")
PHONE = re.compile(r"\(\d{3}\) \d{3}-\d{4}")
WRONG_PHONE = "(919) 555-0187"


def _names(text):
    return [m for m in BIZ.findall(text)]


def _swap(text, name, n=1):
    return text.replace("**" + name + "**", "**{TARGET}**", n)


def _first_paragraph_with(text, token):
    for para in text.split("\n\n"):
        if token in para:
            return para
    return text.split("\n\n")[0]


def build():
    with open(SRC, encoding="utf-8") as f:
        src = json.load(f)
    prompts = []
    for a in src:
        if (a["prompt"], a["intent"]) not in prompts:
            prompts.append((a["prompt"], a["intent"]))
    out = {"schema": "avc-test-scenarios/1", "source": "golden/r3/raleigh-r3-answers.json",
           "note": ("Test mode only. Built by scripts/build_test_scenarios.py from real stored answers (Raleigh dental, 8 Dec "
                    "2026). {TARGET} is the business typed on the test site; {CITY} its city. derived=true: edited from the "
                    "real answer named in `source_index`, the edit is in `edit`."),
           "questions": [{"text": p.replace("Raleigh, NC", "{CITY}"), "intent": i} for p, i in prompts[:QUESTIONS]],
           "engines": {}}
    for e in ENGINES:
        rows = [(i, a) for i, a in enumerate(src) if a["provider"] == e and a.get("repeat", 0) == 0]
        two = [(i, a) for i, a in rows if len(set(_names(a["text"]))) >= 2 and PHONE.search(a["text"])]
        if len(two) < 6:
            raise SystemExit(f"{e}: not enough stored answers with two named businesses and a phone")
        model = rows[0][1]["model"]
        pick = {s: two[k] for k, s in enumerate(("named_first", "named_among", "wrong_facts", "outdated", "refusal",
                                                 "non_english"))}
        pick["not_named"] = two[6] if len(two) > 6 else rows[-1]
        pick["error"] = rows[0]
        sc = []
        for s in SCENARIOS:
            i, a = pick[s]
            names = list(dict.fromkeys(_names(a["text"])))
            text, derived, edit = a["text"], True, ""
            if s == "named_first":
                text, edit = _swap(text, names[0]), "the first named business replaced by {TARGET}"
            elif s == "named_among":
                text, edit = _swap(text, names[1]), "the second named business replaced by {TARGET}"
            elif s == "not_named":
                derived, edit = False, ""
            elif s == "wrong_facts":
                text = _swap(text, names[0])
                para = _first_paragraph_with(text, "{TARGET}")
                bad = PHONE.sub(WRONG_PHONE, para, 1) + " It is open Sundays from 7am to 9pm."
                text, edit = text.replace(para, bad, 1), \
                    "{TARGET} swapped in, its phone changed to a 555 number and Sunday hours added (wrong facts)"
            elif s == "outdated":
                text = _swap(text, names[0])
                para = _first_paragraph_with(text, "{TARGET}")
                text = text.replace(para, para + " (This is based on listings from 2019; the practice may have moved "
                                    "since then.)", 1)
                edit = "{TARGET} swapped in and a sentence that the details are from 2019 added (outdated)"
            elif s == "refusal":
                tail = text.strip().split("\n\n")[-1]
                text = ("I don't have reliable, current information to recommend a specific dentist in {CITY}, so I "
                        "can't name one with confidence. " + tail)
                edit = "a refusal sentence written in front of the real answer's last paragraph; no business kept"
                text = re.sub(r"\*\*[^*\n]+\*\*", "", text)
            elif s == "non_english":
                others = " y ".join("**" + n + "**" for n in names[1:3])
                text = ("Para un dentista en {CITY}, le recomiendo empezar con **{TARGET}**. Otras opciones: " + others +
                        ". In short: call first and ask about new-patient appointments.")
                edit = "rewritten in Spanish with one English sentence; the other names are the real answer's"
            elif s == "error":
                text, edit = "", "engine timeout: no answer (text left empty)"
            row = {"scenario": s, "derived": derived, "source_index": i, "text": text,
                   "citations": [] if s in ("refusal", "error") else list(a.get("citations") or [])[:4]}
            if edit:
                row["edit"] = edit
            if s == "error":
                row["error"] = "timeout"
            sc.append(row)
        out["engines"][e] = {"model": model, "mode": rows[0][1]["mode"], "scenarios": sc}
    return out


def render(obj):
    return json.dumps(obj, indent=1, ensure_ascii=False, sort_keys=True) + "\n"


def main(argv=None):
    text = render(build())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
