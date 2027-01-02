"""Once a day: how often each of our posts was watched. Runs in `.github/workflows/post-views.yml`, no key.
    python3 letters/quality/post_views.py HANDED_IN KEPT      adds to KEPT (views.csv on the branch post-views) what was handed in and what YouTube's public feed of our channel says now.
HANDED_IN: `docs/requests/post-views.csv`, the numbers of Instagram and TikTok (and YouTube's when the feed has none), one row a day for each post on each network."""
import datetime
import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import posts  # noqa: E402

FEED = "https://www.youtube.com/feeds/videos.xml?channel_id="
NS = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/", "y": "http://www.youtube.com/xml/schemas/2015"}


def get(url):
    with urllib.request.urlopen(url, timeout=20) as r:
        return r.read(3_000_000).decode()


def youtube(xml, day, known):
    """({(day, youtube, post): numbers}, videos that are none of our posts). A video is known by the short address in its title or description, or by a link that was handed in. The feed holds the last 15."""
    rows, strange = {}, []
    for v in ET.fromstring(xml).findall("a:entry", NS):
        number, group = v.findtext("y:videoId", "", NS), v.find("m:group", NS)
        words = f"{v.findtext('a:title', '', NS)} {group.findtext('m:description', '', NS) if group is not None else ''}"
        post = next((p["id"] for p in posts.POSTS.values() if re.search(rf"letterheron\.com/{p['code']}{posts.NETWORKS['youtube']}\b", words, re.I)), None) or known.get(number)
        seen = group.find("m:community/m:statistics", NS) if group is not None else None
        if not post:
            strange.append(number)
        elif seen is not None:
            liked = group.find("m:community/m:starRating", NS)
            rows[day, "youtube", post] = (int(seen.get("views", 0)), int(liked.get("count", 0)) if liked is not None else 0, 0, f"https://www.youtube.com/watch?v={number}")
    return rows, strange


def main(handed_in, kept, ask=get, today=None):
    kept, day = pathlib.Path(kept), (today or datetime.datetime.now(datetime.timezone.utc).date()).isoformat()
    given = posts.read(pathlib.Path(handed_in).read_text())
    rows = (posts.read(kept.read_text()) if kept.exists() else {}) | given
    known = {re.split(r"v=|/", r[3])[-1]: post for (_, net, post), r in rows.items() if net == "youtube" and r[3]}
    if posts.CHANNEL:
        try:
            found, strange = youtube(ask(FEED + posts.CHANNEL), day, known)
            rows |= found
            print(f"YouTube: {len(found)} posts counted" + (f"\n::warning::videos on our channel without a short address: {', '.join(strange)}" if strange else ""))
        except (OSError, ET.ParseError) as err:
            print(f"::warning::YouTube's feed gave no numbers today ({type(err).__name__})")
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(posts.write(rows))
    print(f"{len(rows)} rows kept, {len(given)} of them handed in")


if __name__ == "__main__":
    main(*sys.argv[1:])
