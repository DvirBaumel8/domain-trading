"""robots.txt parser and evaluator (RFC 9309), stdlib only, deterministic. No fetch here (safe_fetch.fetch_robots).

Groups: consecutive User-agent lines open a group; the Allow/Disallow lines after them are its rules. A crawler uses
every group that names its product token (merged), else every `*` group, else nothing applies (allowed). Among the
rules that match a path, the longest pattern wins; on a tie Allow wins. `*` matches any run of characters and a final
`$` anchors the end. An empty Disallow allows everything; an empty Allow is ignored. A byte-order mark, comments,
Crawl-delay, Sitemap and unknown lines are ignored. The same rules as chrome-ext/src/robots.js."""
import re
from dataclasses import dataclass

from .signals import AI_BOTS            # the crawler list: one source (signals.py)

_TOKEN = re.compile(r"\*|[a-z0-9_-]+")


@dataclass(frozen=True)
class Verdict:
    bot: str
    allowed: bool
    rule: tuple = None                  # ("allow"|"disallow", pattern) that decided, or None
    group: str = "none"                 # "named" (a group for this bot), "any" (the * group) or "none"


def parse(text, truncated=False):
    """-> [(agents frozenset, [(type, pattern)])]. `truncated`: the text was cut at the size cap, so a last line without
    its line end is dropped whole (never read half a rule)."""
    if isinstance(text, bytes):
        text = text.decode("utf-8", "replace")
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = re.split(r"\r\n|\r|\n", text)
    if truncated and lines and not re.search(r"[\r\n]$", text):
        lines = lines[:-1]
    groups, agents, rules, open_ = [], None, None, False
    for raw in lines:
        line = raw.split("#", 1)[0]
        if ":" not in line:
            continue
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if agents is None or not open_:
                agents, rules = set(), []
                groups.append((agents, rules))
                open_ = True
            m = _TOKEN.match(value.lower())
            if m:
                agents.add(m.group(0))
        elif key in ("allow", "disallow"):
            open_ = False
            if rules is not None:
                rules.append((key, value))
    return [(frozenset(a), r) for a, r in groups]


def _matches(pattern, path):
    anchored = pattern.endswith("$")
    p = pattern[:-1] if anchored else pattern
    rx = "^" + ".*".join(re.escape(x) for x in p.split("*")) + ("$" if anchored else "")
    return re.match(rx, path, re.S) is not None


def evaluate(groups, bot, path="/"):
    """-> Verdict for one crawler token and one path (default: the site root)."""
    t = bot.lower()
    use = [r for a, r in groups if t in a]
    kind = "named"
    if not use:
        use = [r for a, r in groups if "*" in a]
        kind = "any"
    if not use:
        return Verdict(bot, True, None, "none")
    best = None
    for rules in use:
        for typ, pattern in rules:
            if not pattern or not _matches(pattern, path):
                continue
            n = len(pattern.encode("utf-8"))           # RFC 9309: the most octets wins
            if best is None or n > best[2] or (n == best[2] and typ == "allow" and best[0] != "allow"):
                best = (typ, pattern, n)
    if best is None:
        return Verdict(bot, True, None, kind)
    return Verdict(bot, best[0] == "allow", best[:2], kind)


def check_root(text, truncated=False, bots=AI_BOTS):
    """-> [Verdict] for each known AI crawler at the site root '/'."""
    groups = parse(text, truncated)
    return [evaluate(groups, b, "/") for b in bots]
