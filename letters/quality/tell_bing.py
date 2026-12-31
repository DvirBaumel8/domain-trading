"""Tells Bing, and the others that share this news (IndexNow), which of our pages are new or changed. Free. Dvir's yes: 1 Jan 2027. Runs in `.github/workflows/letters-bing.yml`.
    python3 letters/quality/tell_bing.py          pages with a day of today or yesterday in the live site map
    python3 letters/quality/tell_bing.py all      every page: once, and after a big change"""
import datetime
import json
import pathlib
import re
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import _libpath  # noqa: E402,F401
import config  # noqa: E402

SITE, NEWS = "https://letterheron.com", "https://api.indexnow.org/indexnow"


def fresh(sitemap, today, everything=False):
    since = (today - datetime.timedelta(days=1)).isoformat()
    return [url for url, day in re.findall(r"<loc>(.*?)</loc>(?:<lastmod>(.*?)</lastmod>)?", sitemap) if everything or since <= day <= today.isoformat()]


def main(everything):
    def read(path):
        return urllib.request.urlopen(urllib.request.Request(SITE + path, headers={"User-Agent": "letterheron-check"}), timeout=20).read().decode()
    urls = fresh(read("/sitemap.xml"), datetime.datetime.now(datetime.timezone.utc).date(), everything)
    if not urls:
        print("nothing new")
        return
    if read(f"/{config.INDEXNOW}.txt") != config.INDEXNOW:
        sys.exit("our name is not on the site")
    body = json.dumps({"host": SITE[8:], "key": config.INDEXNOW, "keyLocation": f"{SITE}/{config.INDEXNOW}.txt", "urlList": urls}).encode()
    with urllib.request.urlopen(urllib.request.Request(NEWS, data=body, headers={"Content-Type": "application/json; charset=utf-8"}), timeout=30) as r:
        print(f"{len(urls)} pages told, answer {r.status}")          # 200: taken. 202: taken, our name is still being checked


if __name__ == "__main__":
    main("all" in sys.argv[1:])
