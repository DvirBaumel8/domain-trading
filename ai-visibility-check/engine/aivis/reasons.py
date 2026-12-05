"""Turn evidence into 'likely reasons' and a fix list.

Each item carries an evidence grade so we never promise what the research
does not support (Martinez 2026 survey of 45 GEO studies: no technique has a
proven stable, cross-platform causal effect on being discovered).
"""
from dataclasses import dataclass

from .niches import niche_label


@dataclass
class Finding:
    reason: str
    fix: str
    evidence: str      # what we observed
    grade: str         # 'strong-correlation' | 'some-evidence' | 'hygiene' | 'weak/none'
    effort: str        # 'low' | 'medium' | 'high'


MAX_FIXES = 5


def _hosts(domains, kinds, n=3):
    return [d for d in domains if d["type"] in kinds][:n]


def _source_fixes(evidence, niche) -> list:
    """Fixes justified by the hosts this run's engines cited. A site is named only if the run cited it."""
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
            f"websites or service pages (for example {top}).", "some-evidence", "medium"))
    listing = _hosts(doms, {"directory", "review", "government"})
    if listing:
        names = ", ".join(f"{d['host']} ({d['count']}x)" for d in listing)
        out.append(Finding(
            "Directory and review sites were among the pages AI cited.",
            "Claim and complete your listing on " + ", ".join(d["host"] for d in listing) +
            "; same name, address, phone and hours as your site.",
            f"Observed: cited in this run: {names}.", "some-evidence", "low"))
    return out


def named_share_pct(score) -> int:
    """The share stated in a fix line: answers that named the business over the answers counted, the same
    denominator as the "X of Y answers" line (2 of 13 is 15%). Not the 0-100 score, which averages the engines."""
    total = getattr(score, "total_answers", 0) or 0
    hits = sum(p.target_hits for p in getattr(score, "providers", []))
    return round(100 * hits / total) if total else 0


def build_findings(score, niche, signals=None, target_reviews=None, competitor_reviews=None, others=None,
                   evidence=None) -> list:
    """At most MAX_FIXES, ranked; every one has an "Observed:" line taken from this run. Nothing names a site this run
    did not cite. others: score.other_businesses(records, target), the one list of other businesses; without it the
    competitors of `score` are used. evidence: sources.build_evidence(...). The low-visibility symptom itself is
    part of the summary, not a fix."""
    f = []
    if others is None:
        others = [(n, c, sh, True) for n, c, sh in score.competitors]
    top = others
    if score.score < 50:
        f.extend(_source_fixes(evidence, niche))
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
                "hygiene", "low"))
        if not signals.mentions_city:
            f.append(Finding(
                "Homepage does not clearly say which city you serve.",
                "State the city/neighborhoods and main services in plain text near the top of the page.",
                "Observed: your homepage text does not mention the city. Topical relevance is the most reproducible lever "
                "in the GEO literature (Martinez 2026 survey).",
                "some-evidence", "low"))
    if score.score < 20 and top:
        f.append(Finding(
            "Few independent mentions (local news, 'best of' lists, community sites).",
            "Earn real mentions: local press, sponsorships, association listings. No paid fake lists.",
            f"Observed: you were named in {named_share_pct(score)}% of answers while {len(top)} other businesses were named. "
            "Vendor study: brand web mentions correlate 0.664 with AI Overview visibility vs 0.218 for backlinks "
            "(Ahrefs, 75k brands).",
            "strong-correlation", "high"))
    return f[:MAX_FIXES]
