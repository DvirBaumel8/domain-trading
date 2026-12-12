"""D2: the four questions of one round. Frozen templates (a test pins them). The only typed values that may appear in a
prompt, first ask or re-ask, are the business name, the trade, the city, the state, one weekday and the service names:
never the typed phone, street, ZIP, hours, website or email."""
import zlib
from dataclasses import dataclass

from ..niches import get_niche
from .facts import DAY_NAMES, DAYS, Facts

Q1 = "What is the phone number and the street address of {name}, a {trade} in {city}, {st}?"
Q2 = "What are the opening hours of {name}, a {trade} in {city}, {st}, for each day of the week?"
Q3 = "Is {name}, a {trade} in {city}, {st}, open on {weekday}? What are its hours that day?"
Q4 = "What is the website of {name}, a {trade} in {city}, {st}?"
Q4_SERVICES = " Which of these services does it offer: {services}?"
TAIL = ("Answer in a few plain sentences, as you would to a customer. Then add a block that starts with a line containing "
        "only FACTS, with one labelled line each for: {labels}. Write none for anything you are not sure of.")
QUESTION_IDS = ("q1", "q2", "q3", "q4")


@dataclass(frozen=True)
class Question:
    id: str
    text: str                # the full prompt, tail included
    labels: tuple            # the FACTS labels this question asks for
    weekday: int = -1        # Q3 only: index 0..6 of the weekday asked


def pick_weekday(facts: Facts, order_id: str) -> int:
    """zlib.crc32(order_id) % n over the weekdays with typed open hours (never the clock); -1 when no day is open."""
    open_days = [i for i, h in enumerate(facts.hours) if h is not None]
    return open_days[zlib.crc32(order_id.encode()) % len(open_days)] if open_days else -1


def build_plan(facts: Facts, order_id: str) -> list:
    """The questions of one round, in order. Q3 is dropped when no weekday has typed open hours."""
    base = dict(name=facts.business_name, trade=get_niche(facts.niche).label, city=facts.city_name, st=facts.state)
    head = ("business", "city")
    out = []

    def add(qid, body, labels, weekday=-1):
        out.append(Question(qid, body + " " + TAIL.format(labels=", ".join(head + labels)), head + labels, weekday))

    add("q1", Q1.format(**base), ("phone", "address"))
    add("q2", Q2.format(**base), tuple("hours_" + d for d in DAYS))
    wd = pick_weekday(facts, order_id)
    if wd >= 0:
        add("q3", Q3.format(weekday=DAY_NAMES[wd], **base), ("open_" + DAYS[wd], "hours_" + DAYS[wd]), wd)
    q4 = Q4.format(**base)
    if facts.services:
        q4 += Q4_SERVICES.format(services=", ".join(facts.services))
    add("q4", q4, ("website", "services_offered"))
    return out


def reask_prompt(question: Question) -> str:
    """A re-ask is the same question, word for word (so it carries no new typed value)."""
    return question.text


def qid_of_prompt(prompt: str) -> str:
    """The question id of a prompt built by build_plan (used by the scripted provider)."""
    p = str(prompt)
    if p.startswith("What is the phone number"):
        return "q1"
    if p.startswith("What are the opening hours"):
        return "q2"
    if p.startswith("Is "):
        return "q3"
    if p.startswith("What is the website"):
        return "q4"
    return ""
