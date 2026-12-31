"""One visit as a story and as a replay, and all clicks of a page as a map (`/stats?visit=`, `/stats?map=`), from the paths that `seen.js` sends and `insight.py` keeps for 30 days.
The page itself is shown in a frame, as it is today, empty: nothing a visitor typed is known here."""
import datetime, json
from html import escape as e
from zoneinfo import ZoneInfo

import stats

CSS = """.stage{position:relative;overflow:auto;height:75vh;border:1px solid #dfe0d6;border-radius:12px;background:#fff;direction:ltr}.stage .in{position:relative;transform-origin:0 0}.stage iframe{border:0;pointer-events:none;display:block}
.stage svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}.play{padding:8px 18px;border:0;border-radius:99px;background:#133f3d;color:#fff;font:inherit;cursor:pointer;margin:0 0 10px 8px}
.story{margin:0;padding:0;list-style:none;max-height:75vh;overflow:auto}.story li{padding:5px 0;border-top:1px solid #eee}.story b{display:inline-block;min-width:52px;color:#506362;font-weight:400}.story .dead{color:#b3261e}.story .now{background:#ffe9dc}
.side{display:grid;grid-template-columns:minmax(0,2fr) minmax(260px,1fr);gap:16px}@media(max-width:800px){.side{grid-template-columns:1fr}}"""


def _shown(trail):
    """The trail without the mouse, and with a long scroll as one step."""
    out = []
    for s in (s for s in trail if s[1] != "m"):
        if out and s[1] == out[-1][1] == "s":
            out.pop()
        out.append(s)
    return out


def story(view):
    """[(second, what, words in Hebrew)] of one page view."""
    tall, window, out = view.get("height") or 1, view.get("window") or 0, []
    for s in _shown(view["trail"]):
        words = s[4] if len(s) == 5 else ""
        text = {"k": f'לחץ: {"בתוך הטופס" if words == "form" else words}', "x": f"לחץ על משהו שלא מגיב ({words})", "s": f"גלל עד {min(100, round((s[3] + window) / tall * 100))}% מהעמוד",
                "f": f"נכנס לשדה: {stats.field(words)}", "o": f'יצא מהשדה {stats.field(words)}: {"מילא" if s[2] else "השאיר ריק"}', "a": "עזב, או עבר לחלון אחר", "b": "חזר לעמוד"}[s[1]]
        if not (s[1] == "s" and s[3] == 0 and not out):           # every page opens at its top
            out.append((round(s[0] / 10), s[1], text))
    return out


def facts(views):
    """The same visit for DOM, as JSON."""
    return [{"page": v["page"], "seconds": v["seconds"], "scroll": v["scroll"], "device": v["system"], "source": v["source"] or v["referrer"], "steps": [f"{t}s {text}" for t, _, text in story(v)]} for v in views]


def _frame(title, days, body):
    return (f'<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{e(title)}</title>'
            f'<style>{stats.CSS}{CSS}</style></head><body><main><h1>{e(title)}</h1><nav><a href="/stats?days={days}">חזרה לנתונים</a></nav>{body}</main><script src="/replay.js" defer></script></body></html>')


def _stage(view, trails, n, pages, map=False):
    """The page in a frame as wide as the visitor's window, with the drawing on top. A private page (an order) is never shown: only the drawing."""
    data = {"width": view["width"] or 390, "height": view.get("height") or 2000, "window": view.get("window") or 800, "page": view["page"] if view["page"] in pages else "", "trails": trails, "map": map}
    return f'<div class="stage" id="s{n}" data-replay="{e(json.dumps(data, separators=(",", ":")), quote=True)}"></div>'


def visit(views, days, pages):
    first = views[0]
    when = datetime.datetime.fromtimestamp(first["t"], ZoneInfo("Asia/Jerusalem")).strftime("%d.%m.%Y %H:%M")
    top = f'<p class="soft">{when} (ישראל). מכשיר: <bdi>{e(first["system"])}, {e(first["browser"])}</bdi>. שעון: <bdi>{e(first["zone"])}</bdi>. הגיע מ: <bdi>{e(first["source"] or first["referrer"] or "לא ידוע")}</bdi>. עמודים: {len(views)}.</p>'
    parts = ""
    for n, v in enumerate(views):
        lines = "".join(f'<li data-at="{t * 10}"{" class=dead" if what == "x" else ""}><b>{t} שנ\'</b> <bdi>{e(text)}</bdi></li>' for t, what, text in story(v)) or '<li class="soft">לא עשה כלום, או שהביקור נמדד לפני שהתחלנו להקליט.</li>'
        parts += (f'<section><h2>{n + 1}. <bdi>{e(v["page"])}</bdi> <span class="soft">({v["seconds"]} שניות, גלל {v["scroll"]}%)</span></h2><div class="side"><div>'
                  + (f'<button class="play" type="button" data-play="s{n}">הפעל</button>' if v["trail"] else "") + f'{_stage(v, [v["trail"]], n, pages)}</div><ol class="story">{lines}</ol></div></section>')
    return _frame("ביקור אחד, צעד אחר צעד", days, top + parts)


def click_map(page, phone, views, days, pages):
    links = "".join(f'<a href="/stats?map={e(page)}&amp;phone={int(p)}&amp;days={days}"{" class=on" if p == phone else ""}>{name}</a>' for p, name in ((True, "טלפון"), (False, "מחשב")))
    if not views:
        return _frame("מפת לחיצות", days, f'<nav>{links}</nav><p class="soft">עוד אין לחיצות בעמוד <bdi>{e(page)}</bdi> במכשיר הזה.</p>')
    middle = sorted(views, key=lambda v: v["width"])[len(views) // 2]
    clicks = [[s for s in v["trail"] if s[1] in "kx"] for v in views]
    reach = "".join(f"<li>{part}% מהעמוד: הגיעו {round(sum(v['scroll'] >= part for v in views) / len(views) * 100)}%</li>" for part in (25, 50, 75, 100))
    return _frame("מפת לחיצות", days, f'<nav>{links}</nav><section><h2><bdi>{e(page)}</bdi>: {len(views)} צפיות</h2><p class="soft">ירוק: לחיצה שעשתה משהו. אדום: לחיצה על דבר שלא מגיב.</p><div class="side"><div>{_stage(middle, clicks, 0, pages, True)}</div>'
                  f'<ol class="story">{reach}</ol></div></section>')
