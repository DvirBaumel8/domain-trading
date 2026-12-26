"""Turn evidence into 'likely reasons' and a fix list.

Each item carries an evidence grade so we never promise what the research
does not support (Martinez 2026 survey of 45 GEO studies: no technique has a
proven stable, cross-platform causal effect on being discovered).
"""
import json
import re
from dataclasses import dataclass, field

from .niches import niche_label


@dataclass
class Finding:
    reason: str
    fix: str
    evidence: str      # what we observed
    grade: str         # 'strong-correlation' | 'some-evidence' | 'hygiene' | 'weak/none'
    effort: str        # 'low' | 'medium' | 'high'
    steps: list = field(default_factory=list)    # what to do, one line each, from this run: a question, a page AI cited, text to paste


MAX_FIXES = 5
MAX_QUESTIONS, MAX_PAGES = 5, 3
# the question types a page can answer first; "the best dentist" is an opinion no page of your own can settle
PAGE_INTENTS = ("service", "need", "cost", "near", "attribute", "comparison", "best")
TYPE_PLURAL = {"practice": "practice websites", "directory": "directory sites", "review": "review sites", "government": "government sites"}


def _hosts(domains, kinds, n=3):
    return [d for d in domains if d["type"] in kinds][:n]


def _times(n):
    return f"cited in {n} answer" + ("" if n == 1 else "s")


def _listing_steps(records, listing) -> list:
    """The exact directory and review pages AI cited on the sites of this fix."""
    from .sources import _under, host_of, pages_in
    hosts = [d["host"] for d in listing]
    pages = [(p, n) for p, n in pages_in(records) if _under(host_of(p), hosts)]
    first = {}
    for p, _ in pages:                      # one page of every site first, then the next most cited ones
        first.setdefault(host_of(p), p)
    pages = sorted(sorted(pages, key=lambda x: x[0] not in first.values())[:MAX_PAGES], key=lambda x: -x[1])
    return [f"Open {p} ({_times(n)}). Look for your listing there; if it is missing or wrong, add or claim it." for p, n in pages]


def _source_fixes(evidence, niche, records=None) -> list:
    """Fixes justified by the hosts this run's engines cited. A site is named only if the run cited it."""
    from .sources import NOT_CLAIMABLE
    doms = (evidence or {}).get("domains") or []
    total = sum(d["count"] for d in doms)
    if not total:
        return []
    out = []
    by_type = {}
    for d in doms:
        by_type[d["type"]] = by_type.get(d["type"], 0) + d["count"]
    top_type = max(by_type, key=lambda t: (by_type[t], t == "practice"))
    if top_type == "practice":
        top = ", ".join(d["host"] for d in _hosts(doms, {"practice"}, 2))
        out.append(Finding(
            "AI engines mostly read practice websites and service pages for the questions your customers ask.",
            "Give each service you offer its own page on your site, with the city, who it is for, what it involves and how "
            "to book; keep the name, address, phone and hours identical everywhere.",
            f"Observed: {by_type['practice']} of {total} cited pages ({by_type['practice'] / total:.0%}) were practice "
            f"websites or service pages (for example {top}).",
            "some-evidence", "medium"))
    also = [d for d in _hosts(doms, {"directory", "review", "government"}, 6) if d["host"] in NOT_CLAIMABLE]
    listing = [d for d in _hosts(doms, {"directory", "review", "government"}, 6) if d["host"] not in NOT_CLAIMABLE][:3]
    if listing:
        names = ", ".join(f"{d['host']} ({d['count']}x)" for d in listing)
        out.append(Finding(
            "Directory and review sites were among the pages AI cited.",
            "Claim and complete your listing on " + ", ".join(d["host"] for d in listing) +
            "; same name, address, phone and hours as your site.",
            f"Observed: cited in this run: {names}."
            + (" Also cited, not a listing you can claim: " + ", ".join(f"{d['host']} ({d['count']}x)" for d in also) + "."
               if also else ""), "some-evidence", "low", _listing_steps(records, listing)))
    return out


def named_share_pct(score) -> int:
    """The share stated in a fix line: answers that named the business over the answers counted, the same
    denominator as the "X of Y answers" line (2 of 13 is 15%). Not the 0-100 score, which averages the engines."""
    total = getattr(score, "total_answers", 0) or 0
    hits = sum(p.target_hits for p in getattr(score, "providers", []))
    return round(100 * hits / total) if total else 0


def _who_instead(others, records, target):
    """Finding: the top 3 other businesses (after the name filter) with their share of answers, and the one source type AI
    cited most in the answers that named them. None when no other business was named."""
    top = [o for o in (others or [])[:3] if o[0]]
    if not top:
        return None
    names = [f"{n} ({sh:.0%})" for n, _, sh, _ in top]
    listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    seen = f"Observed: across the answers counted, AI named {listed}; {len(others)} other businesses were named in total."
    if records:
        from .sources import types_in_answers
        t = types_in_answers(records, [n for n, _, _, _ in top])
        if t:
            kind, cnt = max(t.items(), key=lambda kv: (kv[1], kv[0] == "practice"))
            seen += f" In the answers that named them AI cited {TYPE_PLURAL.get(kind, kind)} most ({cnt} of {sum(t.values())} readable citations)."
    return Finding(
        "AI named other businesses instead of you: " + listed + ".",
        "Open the pages AI cites for these businesses and check that your own site and listings answer the same questions "
        "(services, city, who you treat, hours, how to book) in plain words. Do not copy their text.",
        seen, "some-evidence", "medium", _rival_steps(records, [n for n, _, _, _ in top]))


def _rival_steps(records, names) -> list:
    """For each of these businesses, the page of its own site that AI cited most in the answers that named it."""
    from .parse import normalize
    from .sources import _own_site, host_of, host_type, pages_in
    out = []
    for name in names:
        key = normalize(name)
        for page, n in pages_in(records, lambda a, ms, key=key: any(normalize(m.roster_name or m.raw) == key for m in ms)):
            if host_type(host_of(page)) == "practice" and _own_site(host_of(page), name):
                out.append(f"{name}: AI cited {page} ({_times(n)}). Compare it with your page on the same subject.")
                break
    return out


def missed_questions(records, target) -> list:
    """The questions whose answers named other businesses and never this one: [(question, intent, [top 2 others], [top page])].
    Questions a page can answer come first, one of each type in turn, so the list is not five versions of one question."""
    from .score import is_blank, question_rows
    from .sources import host_of, host_type, pages_in
    rows = [r for r in question_rows([x for x in records or [] if not is_blank(x[0])], target)
            if r["others"] and not any(named for named, _ in r["engines"].values())]
    by = {}
    for r in rows:
        by.setdefault(r["intent"], []).append(r)
    kinds = sorted(by, key=lambda i: PAGE_INTENTS.index(i) if i in PAGE_INTENTS else len(PAGE_INTENTS))
    turn = [by[i][n] for n in range(max(map(len, by.values()), default=0)) for i in kinds if n < len(by[i])]
    out = []
    for r in turn:
        pages = [(p, n) for p, n in pages_in(records, lambda a, _m, q=r["prompt"]: a.prompt == q) if host_type(host_of(p)) == "practice"]
        out.append((r["prompt"], r["intent"], r["others"], pages[:1]))
    return out


def _question_steps(missed) -> list:
    return [f"“{q}” AI named " + " and ".join(others) + " here"
            + (f" and cited {pages[0][0]}" if pages else "") + "." for q, _i, others, pages in missed[:MAX_QUESTIONS]]


def _where_missing(records, target):
    """Finding: the (at most) 2 question types where answers named other businesses and none named this one, with one
    real question of each. None when there is no such type."""
    from .score import QUESTION_LABEL, is_blank
    per, example = {}, {}
    for ans, mentions, intent in records or []:
        if is_blank(ans):
            continue
        named_you = any(m.roster_name == target for m in mentions)
        others = any(m.roster_name != target for m in mentions)
        row = per.setdefault(intent, [0, 0])           # [answers naming others, answers naming you]
        row[1] += named_you
        if others and not named_you:
            row[0] += 1
            example.setdefault(intent, ans.prompt)
    miss = sorted(((c, i) for i, (c, y) in per.items() if c and not y), key=lambda t: (-t[0], t[1]))[:2]
    missed = missed_questions(records, target)
    fix = ("Answer each question below on your own site: one page or section for each, with the question's own words in the heading, "
           "the city, who it is for, the price or price range if it is public, and how to book.")
    if not miss:
        if not missed:
            return None
        total = len({a.prompt for a, _, _ in records if not is_blank(a)})
        return Finding(
            f"AI never named you for {len(missed)} of the {total} questions.", fix,
            f"Observed: the answers to {len(missed)} of {total} questions named other businesses and never you.",
            "some-evidence", "medium", _question_steps(missed))
    lab = lambda i: QUESTION_LABEL.get(i, i.title() or "Question")
    kinds = " and ".join(f"'{lab(i)}'" for _, i in miss)
    seen = "Observed: " + "; ".join(
        f"{lab(i)} questions: {c} answers named other businesses and none named you (for example “{example[i]}”)" for c, i in miss) + "."
    return Finding(
        f"AI named other businesses but never you for {kinds} questions.",
        fix, seen, "some-evidence", "medium", _question_steps(missed))


GENERAL = ("AI engines mostly read practice websites", "Few independent mentions")      # true for most businesses, no step of their own
NO_WEBSITE = Finding(
    "Your website was not part of this check.",
    "Add your website on the order, or reply to the report email with it; the next check will include the website checks "
    "(robots.txt, schema markup, city text).",
    "Observed: no website was given for this order, so none of the website checks ran and this report says nothing about your site.",
    "hygiene", "low")


SCHEMA_TYPE = {"dentist": "Dentist", "cosmetic_dentist": "Dentist", "orthodontist": "Dentist", "hvac": "HVACBusiness", "plumber": "Plumber",
               "roofing": "RoofingContractor", "electrician": "Electrician", "personal_injury_lawyer": "LegalService",
               "criminal_defense_lawyer": "LegalService", "family_law_attorney": "LegalService", "veterinarian": "VeterinaryCare",
               "real_estate_agent": "RealEstateAgent", "med_spa": "DaySpa"}      # schema.org types; any other trade: LocalBusiness


def _schema_step(niche, target, city, url) -> str:
    """Structured data ready to paste, with only what the order says; the owner adds the rest."""
    town, _, state = city.partition(",")
    data = {"@context": "https://schema.org", "@type": SCHEMA_TYPE.get(niche.key, "LocalBusiness"), "name": target, "url": url,
            "address": {"@type": "PostalAddress", "addressLocality": town.strip(), "addressRegion": state.strip()}}
    code = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return ("Add streetAddress, postalCode, telephone and openingHours to this text, and paste it in the head of your homepage in a script "
            f"tag of type application/ld+json: {code}")


def _title_step(niche, target, city, title) -> str:
    title = re.sub(r"\s+", " ", title or "").strip()[:120]
    now = f"The title of your homepage is now “{title}”. " if title else "Your homepage has no title. "
    return now + f"A title that says it: “{target} | {niche_label(niche.label)} in {city}”."


def build_findings(score, niche, signals=None, target_reviews=None, competitor_reviews=None, others=None,
                   evidence=None, records=None, target=None, site_note=True, city="") -> list:
    """At most MAX_FIXES, ranked; every one has an "Observed:" line taken from this run. Nothing names a site this run
    did not cite. others: score.other_businesses(records, target), the one list of other businesses; without it the
    competitors of `score` are used. evidence: sources.build_evidence(...). The low-visibility symptom itself is
    part of the summary, not a fix."""
    f = []
    if others is None:
        others = [(n, c, sh, True) for n, c, sh in score.competitors]
    top = others
    if records:       # run-specific first: where this business is missing (at any score), who AI names instead
        target = target or score.target
        f.extend(x for x in (_where_missing(records, target), _who_instead(others, records, target) if score.score < 50 else None) if x)
    if signals is None and score.score < 20 and site_note:
        f.append(NO_WEBSITE)
    if score.score < 50:
        f.extend(_source_fixes(evidence, niche, records))
    review_cites = sum(d["count"] for d in (evidence or {}).get("domains") or [] if d["type"] == "review")
    if target_reviews is not None and competitor_reviews and review_cites:
        # only with both counts supplied, a clear gap, and review sites cited in this run: never a claim from nothing
        med = sorted(competitor_reviews)[len(competitor_reviews) // 2]
        if target_reviews < 0.75 * med:
            f.append(Finding(
                "Fewer Google reviews than the businesses AI names.",
                "Ask every real customer for a review (no incentives, no fake reviews; FTC rule bans them).",
                f"Observed: you have {target_reviews} reviews; named competitors' median is {med}; "
                f"review sites were cited {review_cites} times in this run.",
                "strong-correlation", "medium"))
    if signals is not None and signals.fetched:
        if signals.blocked_bots:
            f.append(Finding(
                "Your robots.txt blocks AI crawlers: " + ", ".join(signals.blocked_bots) + ".",
                "Allow OAI-SearchBot/ChatGPT-User/PerplexityBot (search bots) unless you have a reason not to.",
                "Observed: your robots.txt blocks " + ", ".join(signals.blocked_bots) + ". Vendor study: sites blocking GPTBot "
                "were named 6.3% vs 15.2% (Cited Lens, 2,926 businesses).",
                "some-evidence", "low"))
        if not signals.has_local_schema:
            f.append(Finding(
                "No LocalBusiness-type structured data on your homepage.",
                f"Add {niche_label(niche.label).replace(' ', '')}/LocalBusiness JSON-LD with name, address, phone, hours.",
                "Observed: no LocalBusiness structured data on your homepage. Vendor study: correlated (17.2% vs 11.7% "
                "named, Cited Lens) but adding schema alone moved ChatGPT citations +2.2% (not significant) in Ahrefs' "
                "1,885-page controlled test.",
                "hygiene", "low", [_schema_step(niche, target, city, signals.url)] if city else []))
        if not signals.mentions_city:
            f.append(Finding(
                "Homepage does not clearly say which city you serve.",
                "State the city/neighborhoods and main services in plain text near the top of the page.",
                "Observed: your homepage text does not mention the city. Topical relevance is the most reproducible lever "
                "in the GEO literature (Martinez 2026 survey).",
                "some-evidence", "low", [_title_step(niche, target, city, signals.title)] if city else []))
    if score.score < 20 and top:
        f.append(Finding(
            "Few independent mentions (local news, 'best of' lists, community sites).",
            "Earn real mentions: local press, sponsorships, association listings. No paid fake lists.",
            f"Observed: you were named in {named_share_pct(score)}% of answers while {len(top)} other businesses were named. "
            "Vendor study: brand web mentions correlate 0.664 with AI Overview visibility vs 0.218 for backlinks "
            "(Ahrefs, 75k brands).",
            "strong-correlation", "high"))
    for general in GENERAL:     # over the limit: the general fixes go first, then the last ones
        if len(f) > MAX_FIXES:
            f = [x for x in f if not x.reason.startswith(general)]
    return f[:MAX_FIXES]
