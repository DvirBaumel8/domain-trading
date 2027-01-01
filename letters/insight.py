"""How people use the site: page views from `seen.js` and the steps of an order from `app.py`, in a file of their own, never in the orders' file.
Never stored: an IP address, a user agent, anything a person typed (except the words in the letter search box), an order's link or id. A visitor is a hash that nobody can compute again the
next day, because its key is thrown away. So a person who comes back tomorrow counts as new. Dvir and DOM read it on `/stats` (password)."""
import collections, datetime, hashlib, hmac, json, re, secrets, sqlite3, statistics, threading, time
from zoneinfo import ZoneInfo

import posts

KEEP, MAX_DAY, MAX_VISITOR = 400 * 86400, 20_000, 300        # days kept; rows a day; page views and steps of one visitor a day
MAX_BODY = 40_000
KEEP_TRAILS, MAX_TRAILS = 30 * 86400, 1000        # the path of the mouse and the clicks, for the replay (`journey.py`): days kept, and page views a day that have one
STEPS = ("bad_form", "letter_made", "address_added", "pay_clicked", "pay_full", "pay_not_opened", "paid", "card_declined", "came_back_unpaid")
_BOT = re.compile(r"bot|crawl|spider|slurp|preview|headless|lighthouse|python|curl|wget|monitor|scan|http", re.I)
# Programs of AI companies that read our pages: on behalf of a person who asked just now, or to learn the site.
_ASKED = re.compile(r"ChatGPT-User|Claude-User|Perplexity-User|MistralAI-User|DuckAssistBot|Meta-ExternalFetcher|Gemini-Deep-Research|Google-Agent|Amzn-User|Grok-User|xAI-User", re.I)
_LEARNS = re.compile(r"GPTBot|OAI-SearchBot|ClaudeBot|Claude-SearchBot|PerplexityBot|Google-CloudVertexBot|Meta-ExternalAgent|Applebot|Amazonbot|CCBot|bingbot|Googlebot|GrokBot|xAI", re.I)
_CHECK = "letterheron-check"                                 # our own checks of the live site call themselves this, and are not counted
_ID, _WORD, _HOST = re.compile(r"[0-9a-f-]{36}"), re.compile(r"[A-Za-z0-9_.-]{1,40}"), re.compile(r"[a-z0-9.-]{1,80}(:\d+)?")
_ZONE, _LANG = re.compile(r"[A-Za-z_]+(/[A-Za-z0-9_+-]+){1,2}|UTC"), re.compile(r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})*")
_US = re.compile(r"America/(New_York|Chicago|Denver|Los_Angeles|Phoenix|Detroit|Boise|Anchorage|Juneau|Sitka|Nome|Adak|Menominee|Indiana/.*|Kentucky/.*|North_Dakota/.*)|Pacific/Honolulu")
_OURS = ("Asia/Jerusalem", "Asia/Tel_Aviv", "Israel")        # the clock of the company's own people: a customer mails from the United States, so these are us, also when a browser forgot ?off=1
_SCHEMA = """CREATE TABLE IF NOT EXISTS views (id TEXT PRIMARY KEY, t INTEGER NOT NULL, visitor TEXT NOT NULL, page TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS steps (t INTEGER NOT NULL, visitor TEXT NOT NULL, name TEXT NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS salt (day TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trails (id TEXT PRIMARY KEY, t INTEGER NOT NULL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS assistants (t INTEGER NOT NULL, what TEXT NOT NULL, who TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS views_t ON views(t); CREATE INDEX IF NOT EXISTS steps_t ON steps(t);"""


def program(agent):
    """Who a program says it is, in one word."""
    a = agent or ""
    known = _ASKED.search(a) or _LEARNS.search(a)
    return known[0] if known else "in a browser" if a.startswith("Mozilla") else (re.match(r"[A-Za-z][\w.-]{0,39}", a) or ["unknown"])[0]


def device(agent):
    """(browser, system) in one word each."""
    a = agent or ""
    browser = next((n for k, n in (("Edg", "Edge"), ("OPR", "Opera"), ("SamsungBrowser", "Samsung"), ("FBA", "Facebook app"), ("Instagram", "Instagram app"), ("musical_ly", "TikTok app"), ("Bytedance", "TikTok app"), ("TikTok", "TikTok app"), ("CriOS", "Chrome"),
                                   ("FxiOS", "Firefox"), ("Firefox", "Firefox"), ("Chrome", "Chrome"), ("Safari", "Safari")) if k in a), "other")
    system = next((n for k, n in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"), ("Mac OS", "Mac"), ("CrOS", "Chromebook"), ("Linux", "Linux")) if k in a), "other")
    return browser, system


def _num(x, top):
    return max(0, min(top, int(x))) if isinstance(x, (int, float)) and x == x else 0


def _match(rule, x):
    return x if isinstance(x, str) and rule.fullmatch(x) else ""


def plain(x):
    """The words somebody searched with, a person in the search box or an assistant: letters only, so no number of any kind is kept, and no email."""
    return " ".join(re.sub(r"\S*@\S*|[^a-z]+", " ", x.lower()).split())[:40] if isinstance(x, str) else ""


def _trail(x, fields):
    """The path through a page (`seen.js`), only in the form we know: numbers, our own field names, and the words of our own buttons and headings."""
    out = []
    for step in x[:750] if isinstance(x, list) else ():
        if not isinstance(step, list) or not 4 <= len(step) <= 5 or step[1] not in tuple("mkxsfoab"):
            continue
        words = step[4] if len(step) == 5 and isinstance(step[4], str) else ""
        if step[1] in "fo" and words not in fields:
            continue
        out.append([_num(step[0], 72000), step[1], _num(step[2], 1000), _num(step[3], 60000), *([words[:90]] if words and step[1] in "kxfo" else [])])
    return out


class Insight:
    def __init__(self, path, paths, fields, services, clock=time.time):
        """`paths`, `fields`, `services`: the only page addresses, form fields and mail kinds that are ever stored."""
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.execute("PRAGMA journal_mode=WAL"); self._db.execute("PRAGMA secure_delete=ON")
        self._db.executescript(_SCHEMA)
        have = {r[1] for r in self._db.execute("PRAGMA table_info(assistants)")}
        for column in ("caller", "letter", "words"):                 # 1 Jan 2027
            if column not in have:
                self._db.execute(f"ALTER TABLE assistants ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
        self._lock, self._clock = threading.Lock(), clock
        self._paths, self._fields, self._services = set(paths), set(fields), set(services)

    def _run(self, sql, args=()):
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    def _visitor(self, address, agent):
        day = datetime.datetime.fromtimestamp(self._clock(), datetime.timezone.utc).date().isoformat()
        self._run("DELETE FROM salt WHERE day<>?", (day,))
        self._run("INSERT OR IGNORE INTO salt VALUES (?,?)", (day, secrets.token_hex(32)))
        key = self._run("SELECT value FROM salt WHERE day=?", (day,))[0][0]
        return hmac.new(key.encode(), f"{address}|{agent}".encode(), hashlib.sha256).hexdigest()[:16]

    def _room(self, visitor):
        since = int(self._clock()) - 86400
        every, own = (self._run(f"SELECT (SELECT COUNT(*) FROM views WHERE t>? {w}) + (SELECT COUNT(*) FROM steps WHERE t>? {w})", a)[0][0]
                      for w, a in (("", (since, since)), ("AND visitor=?", (since, visitor, since, visitor))))
        return every < MAX_DAY and own < MAX_VISITOR

    def view(self, raw, address, agent):
        """One page view, sent again with more in it when the visitor leaves the page. True when it was kept."""
        if _BOT.search(agent or "bot"):
            return False
        try:
            v = json.loads(raw)
        except ValueError:
            return False
        if not isinstance(v, dict) or not _match(_ID, v.get("id")):
            return False
        visitor = self._visitor(address, agent)
        if not self._run("SELECT 1 FROM views WHERE id=?", (v["id"],)) and not self._room(visitor):     # whoever knows the random id may add to it: a phone changes its address on the way
            return False
        page = v.get("p") if v.get("p") in self._paths else "/order" if str(v.get("p")).startswith("/order") else "other"
        browser, system = device(agent)
        fields = v.get("f") if isinstance(v.get("f"), dict) else {}
        clicks = v.get("c") if isinstance(v.get("c"), list) else []
        zone = _match(_ZONE, v.get("z"))
        data = {"source": _match(_WORD, v.get("us")).lower(), "medium": _match(_WORD, v.get("um")).lower(), "campaign": _match(_WORD, v.get("uc")).lower(),
                "referrer": _match(_HOST, v.get("r")).removeprefix("www."), "width": _num(v.get("w"), 10000), "touch": bool(v.get("t")), "language": _match(_LANG, v.get("l")), "zone": zone,
                "in_us": bool(_US.fullmatch(zone)), "browser": browser, "system": system, "seconds": _num(v.get("s"), 7200), "scroll": _num(v.get("d"), 100),
                "fields": {k: _num(s, 7200) for k, s in list(fields.items())[:40] if k in self._fields}, "last": v.get("last") if v.get("last") in self._fields else "",
                "clicks": [c[:90] for c in clicks[:40] if isinstance(c, str)], "service": v.get("sv") if v.get("sv") in self._services else "", "sent": bool(v.get("b")), "search": plain(v.get("q")), "hits": _num(v.get("n"), 99),
                "lcp": _num(v.get("lcp"), 60000), "ttfb": _num(v.get("tt"), 60000), "errors": _num(v.get("e"), 100), "marked": _num(v.get("bad"), 40)}
        trail = _trail(v.get("tr"), self._fields)
        data |= {"height": _num(v.get("ht"), 60000), "window": _num(v.get("h"), 10000), "dead": [s[4] for s in trail if s[1] == "x" and len(s) == 5][:20]}
        self._run("INSERT INTO views VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data", (v["id"], int(self._clock()), visitor, page, json.dumps(data)))
        if trail and self._run("SELECT COUNT(*) FROM trails WHERE t>? AND id<>?", (int(self._clock()) - 86400, v["id"]))[0][0] < MAX_TRAILS:
            self._run("INSERT INTO trails VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data", (v["id"], int(self._clock()), json.dumps(trail, separators=(",", ":"))))
        return True

    def visit(self, visitor):
        """Every page view of one visitor (a code that lives one day), in order, each with its path."""
        rows = self._run("SELECT v.t, v.page, v.data, r.data FROM views v LEFT JOIN trails r ON r.id=v.id WHERE v.visitor=? ORDER BY v.t, v.rowid", (visitor,))
        return [{"t": t, "page": p, **json.loads(d), "trail": json.loads(r or "[]")} for t, p, d, r in rows]

    def paths(self, page, phone, days):
        """The paths of everybody but us on one page, on phones or on computers, for the click map."""
        rows = self._run("SELECT v.data, r.data FROM views v JOIN trails r ON r.id=v.id WHERE v.page=? AND v.t>? ORDER BY v.t DESC LIMIT 500", (page, int(self._clock()) - days * 86400))
        return [{**v, "page": page, "trail": json.loads(r)} for d, r in rows if (v := json.loads(d))["zone"] not in _OURS and v["touch"] == phone]

    def step(self, name, kind, address, agent, **data):
        """One step of an order, seen by the server itself."""
        if name not in STEPS or _BOT.search(agent or "bot"):
            return
        visitor = self._visitor(address, agent)
        if self._room(visitor) and self._run("SELECT 1 FROM views WHERE visitor=? LIMIT 1", (visitor,)):     # a browser that is not counted has no view
            self._run("INSERT INTO steps VALUES (?,?,?,?,?)", (int(self._clock()), visitor, name, kind, json.dumps(data)))

    def came(self, address, agent):
        """The site or the post that sent this visitor today, for the order: youtube/planet-fitness, google.com, or nothing."""
        rows = self._run("SELECT page, data FROM views WHERE visitor=? ORDER BY t, rowid", (self._visitor(address, agent),))
        return self._origin([{"page": p, **json.loads(d)} for p, d in rows]) if rows else ""

    def assistant(self, what, address, agent, who="", letter="", words=""):
        """One thing an AI assistant did here, or a person with the letter it prepared (`opened`, `pay_clicked`, `paid`). `who`: the name a program gives itself. No name, no address, no word of a letter."""
        if (agent or "").startswith(_CHECK) or (what == "opened" and _BOT.search(agent or "bot")):
            return
        if self._run("SELECT COUNT(*) FROM assistants WHERE t>?", (int(self._clock()) - 86400,))[0][0] < MAX_DAY:
            self._run("INSERT INTO assistants (t, what, who, caller, letter, words) VALUES (?,?,?,?,?,?)",
                      (int(self._clock()), what[:40], re.sub(r"[^\w .-]", "", who or program(agent))[:40], self._visitor(address, agent), letter[:60], words[:200]))

    def read(self, page, address, agent):
        """An AI company's program read a page: because a person asked it now, or to learn the site."""
        if page in self._paths or page in ("/skill.md", "/llms.txt", "/openapi.json", "/.well-known/mcp.json", "/.well-known/poppy.json", "/.well-known/ai-catalog.json", "/mcp/server-card"):
            if what := "read_for_a_person" if _ASKED.search(agent or "") else "read_to_learn" if _LEARNS.search(agent or "") else "":
                self.assistant(what, address, agent, letter=page)

    def _assistants(self, since):
        """What AI assistants did, how far their letters came, what they looked for and did not find, and why it stopped."""
        rows = [dict(zip(("t", "what", "who", "caller", "letter", "words"), r)) for r in self._run("SELECT t, what, who, caller, letter, words FROM assistants WHERE t>? ORDER BY t", (since,))]
        count = lambda what, *keys: [{**dict(zip(keys, k)), "times": n} for k, n in collections.Counter(tuple(r[x] for x in keys) for r in rows if r["what"] in what).most_common(30)]      # noqa: E731
        reads, person, tools = ("read_for_a_person", "read_to_learn"), ("opened", "pay_clicked", "paid"), [r for r in rows if not r["what"].startswith("read_")]
        calls = [r for r in tools if r["what"] not in ("opened", "pay_clicked", "paid")]
        talks = collections.defaultdict(list)
        for r in calls:
            if r["caller"] and r["what"] != "connected":            # whoever only connects is a directory that lists us, or a scanner (since 1 Jan 2027, when we entered the official registry)
                talks[r["caller"]].append(r)
        return {"did": dict(collections.Counter(r["what"] for r in tools)), "programs": dict(collections.Counter(r["who"] for r in calls if r["caller"] in talks and r["who"])), "only_connected": dict(collections.Counter(r["who"] for r in calls if r["caller"] not in talks and r["who"]).most_common(40)),
                "funnel": [{"step": "read_for_a_person", "count": sum(r["what"] == "read_for_a_person" for r in rows)}, {"step": "asked", "count": len(talks)}, {"step": "prepared", "count": sum(r["what"] == "create_letter" for r in rows)},
                           *({"step": s, "count": len({(r["caller"], r["letter"]) for r in rows if r["what"] == s})} for s in person)],
                "searches": [{"words": x["words"], "found": x["letter"], "times": x["times"]} for x in count(("find_letter",), "words", "letter") if x["words"]], "problems": count({r["what"] for r in rows if r["what"].endswith("_problem")}, "what", "words"),
                "why_not": count(("tell_us_why_not",), "words", "letter"), "letters": count(("create_letter",), "letter"), "reads": count(reads, "what", "who", "letter"),
                "talks": [{"time": datetime.datetime.fromtimestamp(x[0]["t"], ZoneInfo("Asia/Jerusalem")).strftime("%d.%m %H:%M"), "who": x[0]["who"], "steps": [" ".join(filter(None, (r["what"], r["letter"], r["words"]))) for r in x[:20]]}
                          for x in sorted(talks.values(), key=lambda x: -x[0]["t"])[:20]]}

    def forget(self):
        old = int(self._clock()) - KEEP
        self._run("DELETE FROM views WHERE t<?", (old,)); self._run("DELETE FROM steps WHERE t<?", (old,)); self._run("DELETE FROM assistants WHERE t<?", (old,))
        self._run("DELETE FROM trails WHERE t<?", (int(self._clock()) - KEEP_TRAILS,))

    # ------------------------------------------------------------------ the report
    def report(self, days, kinds, orders=(), views_file=None):
        """`kinds`: {page address: letter}. `orders`: `Store.sold`, from the orders' own file: the truth about sales. `views_file`: how often our posts were watched (`posts.read`)."""
        now = int(self._clock())
        (old, _, _), (new, ours, machines) = (self._outside(*self._window(now - (n + 1) * days * 86400, now - n * days * 86400)) for n in (1, 0))
        out = {"days": days, "until": datetime.datetime.fromtimestamp(now, ZoneInfo("Asia/Jerusalem")).isoformat(timespec="minutes"),
               "totals": self._totals(*new, kinds), "before": self._totals(*old, kinds), "ours": ours, "machines": machines,
               "assistants": self._assistants(now - days * 86400)}
        views, steps = new
        people = collections.defaultdict(list)
        for v in views:
            people[v["visitor"]].append(v)
        done = collections.defaultdict(set)
        for s in steps:
            done[s["name"]].add(s["visitor"])
        first = {p: vs[0] for p, vs in people.items()}
        out["latest"] = self._latest(people)
        out["dead_clicks"] = [{"page": p, "where": w, "times": n} for (p, w), n in collections.Counter((v["page"], w) for v in views for w in v.get("dead", ())).most_common(30)]
        out["by_day"] = self._by_day(views, now, days)
        out["funnel"] = self._funnel(people, done, kinds)
        out["letters"] = self._letters(views, steps, kinds)
        out["sources"] = self._groups(first, people, done, kinds, self._source)
        out["first_pages"] = self._groups(first, people, done, kinds, lambda v: v["page"])
        out["devices"] = self._groups(first, people, done, kinds, lambda v: v["system"])
        out["browsers"] = self._groups(first, people, done, kinds, lambda v: v["browser"])
        out["places"] = self._groups(first, people, done, kinds, lambda v: "US" if v["in_us"] else v["zone"] or "unknown")
        out["languages"] = self._groups(first, people, done, kinds, lambda v: v["language"][:2] or "unknown")
        out["pages"] = self._pages(views, people)
        clicks = collections.Counter((v["page"], c) for v in views for c in set(v["clicks"]))
        out["clicks"] = [{"page": p, "click": c, "views": n} for (p, c), n in clicks.most_common(40)]
        asked = collections.Counter((v["search"], bool(v["hits"])) for v in views if v.get("search"))
        out["searches"] = [{"words": w, "found": found, "times": n} for (w, found), n in asked.most_common(40)]
        wrong = collections.Counter((s["kind"], f) for s in steps if s["name"] == "bad_form" for f in s["fields"])
        out["form_errors"] = [{"letter": k, "field": f, "times": n} for (k, f), n in wrong.most_common(30)]
        speeds = [(v["system"], v["lcp"]) for v in views if v["lcp"]]
        out["speed"] = [{"system": s, "views": len(x), "median_ms": round(statistics.median(x)), "slowest_tenth_ms": sorted(x)[int(len(x) * .9)]}
                        for s in dict.fromkeys(n for n, _ in speeds) if (x := [ms for n, ms in speeds if n == s])]
        out["script_errors"] = sum(v["errors"] for v in views)
        sold = [(*o, "", "")[:6] for o in orders if o[0] > now - days * 86400]
        out |= self._posts(people, sold, posts.watched(views_file or {}, datetime.datetime.fromtimestamp(now - days * 86400, datetime.timezone.utc).date().isoformat()))
        out["orders"] = {"paid": len(sold), "cents": sum(o[3] for o in sold), "by_letter": dict(collections.Counter(o[1] for o in sold)), "by_status": dict(collections.Counter(o[2] for o in sold))}
        return out

    def _posts(self, people, sold, watched):
        """From a post to the money. `networks`: everybody who came from a network, the link in our profile too. `posts`: whoever used the address of one post.
        Views are the network's own count. Payments are from the orders' file, also when somebody paid days later; several letters in one payment are one payment."""
        def row(who, match, seen):
            mine = [o for o in sold if match(o[4])]
            return {"views": sum(x["views"] for x in seen), "views_in_all": sum(x["views_in_all"] for x in seen), "likes": sum(x["likes"] for x in seen), "counted": max((x["counted"] for x in seen), default=""),
                    "visitors": len(who), "paid": sum(not o[5] for o in mine), "cents": sum(o[3] for o in mine)}
        from_ = {p: self._origin(vs) for p, vs in people.items()}
        each = []
        for net in (*posts.NETWORKS, "video"):
            for post in posts.POSTS.values():
                way = f"{net}/{post['id']}"
                x = row({p for p, c in from_.items() if c == way}, way.__eq__, [watched[net, post["id"]]] if (net, post["id"]) in watched else [])
                if x["views_in_all"] or x["visitors"] or x["paid"]:
                    each.append({"network": net, "post": post["id"], "title": post["title"], "link": watched.get((net, post["id"]), {}).get("link", ""), **x})
        return {"networks": [{"network": net, **row({p for p, c in from_.items() if c.partition("/")[0] == net}, lambda c, net=net: c.partition("/")[0] == net, [x for (n, _), x in watched.items() if n == net])} for net in posts.NETWORKS],
                "posts": sorted(each, key=lambda x: (-x["paid"], -x["visitors"], -x["views"])), "came": dict(collections.Counter(o[4] or "unknown" for o in sold if not o[5]))}

    @staticmethod
    def _origin(views):
        """Where this person came from today: the first view that says it. A post is written network/post."""
        for v in views:
            net = posts.network(v["source"], v["referrer"], v["browser"])
            if v["source"] in (net, "video") and v["campaign"] in posts.POSTS:
                return f"{v['source']}/{v['campaign']}"
            if net or v["source"] or (v["referrer"] and "paypal." not in v["referrer"]):
                return net or v["source"] or v["referrer"]
        return ""

    def _window(self, start, end):
        views = [{"t": t, "visitor": p, "page": page, **json.loads(d)} for t, p, page, d in self._run("SELECT t, visitor, page, data FROM views WHERE t>? AND t<=? ORDER BY t", (start, end))]
        steps = [{"t": t, "visitor": p, "name": n, "kind": k, **json.loads(d)} for t, p, n, k, d in self._run("SELECT t, visitor, name, kind, data FROM steps WHERE t>? AND t<=? ORDER BY t", (start, end))]
        return views, steps

    @staticmethod
    def _outside(views, steps):
        """Without us and without machines: ((views, steps) of everybody else, how much was ours, how much was machines). Every number in the report is of the others.
        A machine: the clock of a server (UTC or none), and no form touched. A person's phone or computer has the clock of a place."""
        us = {v["visitor"] for v in views if v["zone"] in _OURS}
        busy = {v["visitor"] for v in views if v["fields"]} | {s["visitor"] for s in steps}
        machines = {v["visitor"] for v in views if v["zone"] in ("", "UTC") or v["zone"].startswith("Etc/")} - us - busy
        out = us | machines
        count = lambda who: {"visitors": len(who), "views": sum(v["visitor"] in who for v in views)}      # noqa: E731
        return ([v for v in views if v["visitor"] not in out], [s for s in steps if s["visitor"] not in out]), count(us), count(machines)

    def _latest(self, people):
        """The last 40 visits one by one, while they are few: nothing here says who it was."""
        rows = sorted(people.values(), key=lambda vs: -vs[0]["t"])[:40]
        return [{"visit": vs[0]["visitor"], "time": datetime.datetime.fromtimestamp(vs[0]["t"], ZoneInfo("Asia/Jerusalem")).strftime("%d.%m %H:%M"), "place": vs[0]["zone"], "source": self._source(vs[0]), "device": vs[0]["system"],
                 "first_page": vs[0]["page"], "pages": len(vs), "seconds": sum(v["seconds"] for v in vs), "form": any(v["fields"] for v in vs)} for vs in rows]

    @staticmethod
    def _source(v):
        return posts.network(v["source"], v["referrer"], v["browser"]) or v["source"] or ("direct or unknown" if not v["referrer"] or "paypal." in v["referrer"] else v["referrer"])

    @staticmethod
    def _engaged(views):
        """More than one page, ten seconds of attention, or a form touched."""
        return len(views) > 1 or sum(v["seconds"] for v in views) >= 10 or any(v["fields"] for v in views)

    def _totals(self, views, steps, kinds):
        people = collections.defaultdict(list)
        for v in views:
            people[v["visitor"]].append(v)
        n = len(people)
        return {"visitors": n, "in_us": sum(any(v["in_us"] for v in x) for x in people.values()), "views": len(views), "engaged": sum(self._engaged(x) for x in people.values()),
                "median_seconds": round(statistics.median(sum(v["seconds"] for v in x) for x in people.values())) if n else 0,
                "started_a_form": sum(any(v["fields"] and v["page"] in kinds for v in x) for x in people.values()),
                "paid": len({s["visitor"] for s in steps if s["name"] == "paid"})}

    @staticmethod
    def _by_day(views, now, days):
        tz = ZoneInfo("America/New_York")
        seen = collections.defaultdict(set)
        for v in views:
            seen[datetime.datetime.fromtimestamp(v["t"], tz).date()].add(v["visitor"])
        last = datetime.datetime.fromtimestamp(now, tz).date()
        return [{"day": d.isoformat(), "visitors": len(seen[d])} for d in (last - datetime.timedelta(n) for n in range(days - 1, -1, -1))]

    @staticmethod
    def _funnel(people, done, kinds):
        """How many people got at least this far. Whoever did a later step also counts in the earlier ones, so a step never grows."""
        reached = [("visited", set(people)), ("opened_a_letter_page", {p for p, vs in people.items() if any(v["page"] in kinds for v in vs)}),
                   ("started_the_form", {p for p, vs in people.items() if any(v["page"] in kinds and v["fields"] for v in vs)}),
                   ("read_the_finished_letter", done["letter_made"]), ("clicked_pay", done["pay_clicked"]), ("paid", done["paid"])]
        for i in range(len(reached) - 2, -1, -1):
            reached[i] = (reached[i][0], reached[i][1] | reached[i + 1][1])
        return [{"step": name, "people": len(who)} for name, who in reached]

    @staticmethod
    def _letters(views, steps, kinds):
        """Each letter: how many saw it, started, finished and paid, and the last field touched by those who left without sending."""
        out = []
        for page, kind in kinds.items():
            seen = [v for v in views if v["page"] == page]
            if not seen:
                continue
            by = {n: {s["visitor"] for s in steps if s["kind"] == kind and s["name"] == n} for n in ("letter_made", "pay_clicked", "paid")}
            left = collections.Counter(v["last"] for v in seen if v["last"] and not v["sent"] and v["visitor"] not in by["letter_made"])
            times = collections.defaultdict(list)
            for v in seen:
                for f, s in v["fields"].items():
                    times[f].append(s)
            out.append({"page": page, "people": len({v["visitor"] for v in seen}), "started": len({v["visitor"] for v in seen if v["fields"]}),
                        **{n: len(who) for n, who in by.items()}, "left_at": dict(left.most_common(5)),
                        "slow_fields": dict(sorted(((f, round(statistics.median(x))) for f, x in times.items()), key=lambda p: -p[1])[:5]),
                        "service": dict(collections.Counter(s["service"] for s in steps if s["kind"] == kind and s["name"] == "letter_made"))})
        return sorted(out, key=lambda x: (-x["started"], -x["people"]))

    def _groups(self, first, people, done, kinds, name):
        rows = collections.defaultdict(lambda: {"people": 0, "engaged": 0, "started": 0, "paid": 0})
        for p, v in first.items():
            row = rows[name(v)]
            row["people"] += 1
            row["engaged"] += self._engaged(people[p])
            row["started"] += any(x["fields"] and x["page"] in kinds for x in people[p])
            row["paid"] += p in done["paid"]
        return [{"name": n, **r} for n, r in sorted(rows.items(), key=lambda x: -x[1]["people"])[:30]]

    @staticmethod
    def _pages(views, people):
        last = collections.Counter(vs[-1]["page"] for vs in people.values())
        by = collections.defaultdict(list)
        for v in views:
            by[v["page"]].append(v)
        return [{"page": p, "people": len({v["visitor"] for v in x}), "views": len(x), "median_seconds": round(statistics.median(v["seconds"] for v in x)),
                 "median_scroll": round(statistics.median(v["scroll"] for v in x)), "ended_here": last[p]} for p, x in sorted(by.items(), key=lambda y: -len(y[1]))[:60]]
