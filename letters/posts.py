"""Our posts on the networks (`posts.json`) and the way from a post to a sale. Every post has a short address of its own on every network, because nobody can press a link in a short video:
letterheron.com/planet1 is the Planet Fitness post on YouTube, planet2 on Instagram, planet3 on TikTok. How often a post was watched is counted by the network; `quality/post_views.py` collects that once a day."""
import csv, io, json, pathlib, re, threading, time, urllib.request

_ALL = json.loads((pathlib.Path(__file__).resolve().parent / "posts.json").read_text())
CHANNEL, NETWORKS, POSTS = _ALL["youtube_channel"], _ALL["networks"], {p["id"]: p for p in _ALL["posts"]}
COLUMNS = ("day", "network", "post", "views", "likes", "comments", "link")
_HOSTS = {"youtube.com": "youtube", "m.youtube.com": "youtube", "youtu.be": "youtube", "instagram.com": "instagram", "l.instagram.com": "instagram", "tiktok.com": "tiktok", "m.tiktok.com": "tiktok"}
_APPS = {"Instagram app": "instagram", "TikTok app": "tiktok"}


def _way(post, network):
    """`at` in the list: the place on the page where the letter starts, so a person from a video lands on it and not above it."""
    return f"{post['page']}?utm_source={network}&utm_medium=post&utm_campaign={post['id']}" + (f"#{post['at']}" if "at" in post else "")


# Without the number too: then we know the post and not the network.
WAYS = {f"/{p['code']}{n}": _way(p, name) for p in POSTS.values() for name, n in [*NETWORKS.items(), ("video", "")]}


def network(source, referrer, browser):
    """Which network a visit came from, also when somebody pressed the link in our profile or opened it inside the app. "" when none."""
    return source if source in NETWORKS else _HOSTS.get(referrer) or _APPS.get(browser, "") if not source else ""


def read(text):
    """The rows of a views file: (day, network, post): (views, likes, comments, link). Says which row is wrong."""
    rows = {}
    for n, r in enumerate(csv.DictReader(io.StringIO(text)), 2):
        good = (set(r) == set(COLUMNS) and re.fullmatch(r"20\d\d-[01]\d-[0-3]\d", r["day"] or "") and r["network"] in NETWORKS and r["post"] in POSTS
                and all(re.fullmatch(r"\d{1,10}", r[k] or "") for k in ("views", "likes", "comments")) and re.fullmatch(r"(https://[\w./?=@&%-]{5,200})?", r["link"] or ""))
        if not good:
            raise ValueError(f"line {n} of the views file is not right")
        rows[r["day"], r["network"], r["post"]] = (int(r["views"]), int(r["likes"]), int(r["comments"]), r["link"] or "")
    return rows


def write(rows):
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(COLUMNS)
    w.writerows((*k, *rows[k]) for k in sorted(rows))
    return out.getvalue()


class Views:
    """The newest views file, read again at most every ten minutes, and only when somebody opens `/stats`. A fault keeps the last numbers."""
    def __init__(self, address, clock=time.time):
        self._address, self._clock, self._lock, self._at, self._rows = address, clock, threading.Lock(), 0, {}

    def rows(self):
        with self._lock:
            if self._address and self._clock() - self._at > 600:
                self._at = self._clock()
                try:
                    with urllib.request.urlopen(self._address, timeout=4) as r:
                        self._rows = read(r.read(2_000_000).decode())
                except (OSError, ValueError):
                    pass
            return self._rows


def watched(rows, since):
    """{(network, post): views in the period, views in all, likes, the day of the last count, link}. `since`: the first day of the period."""
    out = {}
    for (day, net, post), (views, likes, _, link) in sorted(rows.items()):
        x = out.setdefault((net, post), {"views": 0, "before": 0})
        x["before"] = views if day < since else x["before"]
        x |= {"views": max(0, views - x["before"]), "views_in_all": views, "likes": likes, "counted": day, "link": link or x.get("link", "")}
    return out
