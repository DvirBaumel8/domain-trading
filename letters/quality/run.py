"""The automatic half of the quality list (`letters/quality/README.md`): one line per check, exit 1 when one fails. $0, about a minute.
    python3 letters/quality/run.py            everything
    python3 letters/quality/run.py code|live  only our files, or only the live site (it only reads public pages, and says who it is)"""
import collections
import concurrent.futures as futures
import datetime as dt
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
SITE, WHO = "https://letterheron.com", {"User-Agent": "letterheron-check"}      # this name is not counted as a visitor
BANNED = re.compile(r"\bIsrael|lorem ipsum|\bTODO\b|\{[a-z_]+\}|\bundefined\b|>None<", re.I)      # words that must never reach a page
rows = []


def say(number, name, problems):
    rows.append((number, name, list(problems)))


def run(*command, folder=HERE):
    env = {**os.environ, "NODE_PATH": subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()} if command[0] == "node" else None
    done = subprocess.run(command, cwd=folder, capture_output=True, text=True, timeout=240, env=env)
    return [] if done.returncode == 0 else (done.stdout + done.stderr).strip().splitlines()[-12:]


def read(path, data=None, base=SITE):
    began = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers={**WHO, **({"Content-Type": "application/json", "Accept": "application/json, text/event-stream"} if data else {})}), timeout=20) as r:
            return r.status, r.read().decode("utf-8", "replace"), r.headers, time.monotonic() - began, r.url
    except urllib.error.HTTPError as e:
        return e.code, "", e.headers, time.monotonic() - began, base + path
    except OSError as e:
        return 0, str(e), {}, time.monotonic() - began, base + path


def old_facts(today):
    """A price, an address or a rule that nobody has read again for half a year."""
    import articles
    import companies
    import compare
    long_ago = today - dt.timedelta(days=183)
    late = [f"{c['name']}: read {c['read']}" for c in companies.COMPANIES.values() if dt.date.fromisoformat(c["read"]) < long_ago]
    late += [f"{n[0]}: read {n[3]}" for n in companies.NO_LETTER if dt.date.fromisoformat(n[3]) < long_ago]
    late += [f"prices of other services: read {compare.READ}, again every two months"] if dt.date.fromisoformat(compare.READ) < today - dt.timedelta(days=62) else []
    return late + ([f"USPS prices: read {articles.READ}"] if dt.datetime.strptime(articles.READ, "%B %d, %Y").date() < long_ago else [])


def code():
    with futures.ThreadPoolExecutor(5) as pool:
        jobs = [("A1", "Unit tests: letters, orders, money, uploads", pool.submit(run, "python3", "-W", "ignore", "-m", "unittest", "tests.test_letters")),
                ("A2", "Unit tests: assistants, visitors, load and limits", pool.submit(run, "python3", "-W", "ignore", "-m", "unittest", "tests.test_agents", "tests.test_insight", "tests.test_posts", "tests.test_storm", "tests.test_limits")),
                ("A3", "Code style", pool.submit(run, "ruff", "check", ".")),
                ("A4", "13 screens, every kind of page, one whole order", pool.submit(run, "node", "quality/devices.mjs")),
                ("A6", "Whole journeys of a customer in a browser", pool.submit(run, "node", "quality/journeys.mjs"))]
        for number, name, job in jobs:
            say(number, name, job.result())
    say("A7", "40 visitors at once: nothing fails, nothing is slow", run("python3", "quality/load.py"))        # alone, so that the others do not slow it
    say("A5", "No fact older than half a year", old_facts(dt.date.today()))


def live():
    status, body, *_ = read("/sitemap.xml")
    paths = [u.removeprefix(SITE) or "/" for u in re.findall(r"<loc>(.*?)</loc>", body)]
    say("B1", f"The site map answers ({len(paths)} pages)", [] if status == 200 and len(paths) > 80 else [f"{status}, {len(paths)} pages"])
    with futures.ThreadPoolExecutor(6) as pool:
        pages = dict(zip(paths, pool.map(read, paths)))
        links = {html.unescape(h).partition("#")[0].partition("?")[0] for p in pages.values() for h in re.findall(r'href="(/[^"]*)"', p[1])} - set(pages) - {""}
        others = dict(zip(sorted(links), pool.map(read, sorted(links))))
    say("B2", "Every page opens", [f"{p}: {r[0]}" for p, r in pages.items() if r[0] != 200])
    say("B3", "No broken link inside the site", [f"{p}: {r[0]}" for p, r in others.items() if r[0] != 200])
    wrong, seen = [], collections.defaultdict(list)
    for p, (_, text, *_) in pages.items():
        title, about = (re.search(x, text) for x in (r"<title>(.*?)</title>", r'name="description" content="(.*?)"'))
        title, about = (html.unescape(m[1]) if m else "" for m in (title, about))
        seen[title].append(p)
        seen[about].append(p)
        for bad, why in ((not 10 <= len(title) <= 70, f"title of {len(title)} letters"), (not 50 <= len(about) <= 170, f"description of {len(about)} letters"), (len(re.findall("<h1", text)) != 1, "not one main heading"),
                         (f'rel="canonical" href="{SITE}{p}"' not in text, "no address of its own"), ("noindex" in text, "hidden from Google")):
            if bad:
                wrong.append(f"{p}: {why}")
    say("B4", "Google basics: title, description, one heading, own address", wrong)
    say("B5", "No two pages with the same title or description", [f"{', '.join(ps[:4])}: {t[:60]}" for t, ps in seen.items() if len(ps) > 1])
    say("B6", "No word that must not be there", [f"{p}: {m[0]}" for p, r in pages.items() if (m := BANNED.search(re.sub(r"(?s)<(script|style).*?</\1>", "", r[1])))])
    short = {p: len(re.findall(r"\w+", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style|svg|form)\b.*?</\1>", " ", r[1].partition("<main>")[2].partition("</main>")[0]))))) for p, r in pages.items()}
    say("B11", "Every page we show Google says enough of its own", [f"{p}: {n} words" for p, n in short.items() if n < 200 and p not in ("/contact", "/upload", "/letter")])
    times = sorted(r[3] for r in pages.values())
    say("B7", f"Speed: usual {times[len(times) // 2]:.2f} s, slowest {times[-1]:.2f} s", [] if times[len(times) // 2] < 1 and times[-1] < 4 else ["slower than 1 s, or one page over 4 s"])
    head = pages["/"][2]
    say("B8", "Safety headers, and one address for the site", [h for h in ("Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options", "X-Frame-Options") if not head.get(h)]
        + [f"{b} leads to {u}" for b in ("http://letterheron.com", "https://www.letterheron.com") if (u := read("/", base=b)[4]) != SITE + "/"])
    health = json.loads(read("/health")[1] or "{}")
    say("B9", "The server is well and no order waits for a person", [] if health.get("ok") and not health.get("attention") else [json.dumps(health)[:300]])
    doors = [f"{p}: {r[0]}" for p in ("/llms.txt", "/skill.md", "/openapi.json", "/.well-known/mcp.json", "/.well-known/ai-catalog.json", "/mcp/server-card", "/.well-known/poppy.json", "/robots.txt") if (r := read(p))[0] != 200]
    tools = read("/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode())[1]
    say("B10", "An AI assistant finds every door and all the tools", doors + [t for t in ("find_letter", "create_letter", "get_prices_and_rules", "get_letter_status", "tell_us_why_not") if f'"{t}"' not in tools])


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    for name, part in (("code", code), ("live", live)):
        if only in ("", name):
            part()
    for number, name, problems in rows:
        print(f"{'FAIL' if problems else 'ok  '} {number:4} {name}")
        for p in problems[:15]:
            print(f"          {p}")
    failed = sum(bool(p) for _, _, p in rows)
    print(f"{len(rows)} checks, {failed} failed")
    sys.exit(1 if failed else 0)
