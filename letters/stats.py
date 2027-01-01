"""The numbers of `insight.py` as one page for Dvir, in Hebrew, and as JSON for DOM. Behind a password: only its SHA-256 is in the code (`config.STATS_SHA256`)."""
import base64, hashlib, hmac
from html import escape as e

STEP = {"visited": "נכנסו לאתר", "opened_a_letter_page": "פתחו עמוד של מכתב", "started_the_form": "התחילו למלא", "read_the_finished_letter": "ראו את המכתב המוכן",
        "clicked_pay": "לחצו על תשלום", "paid": "שילמו"}
FIELD = {"name": "שם", "line1": "רחוב", "line2": "דירה", "zip": "מיקוד", "city": "עיר", "state": "מדינה", "account": "מספר חשבון", "note": "הערה", "body": "גוף המכתב", "when": "תאריך",
         "amount": "סכום", "email": "מייל", "service": "סוג משלוח", "file": "קובץ", "extra": "פרטים", "signed": "יום חתימה"}
CSS = """body{font:16px/1.5 system-ui,sans-serif;background:#fbf8f1;color:#16302f;margin:0}main{max-width:1100px;margin:0 auto;padding:20px 16px 60px}h1{font-size:26px;margin:0}h2{font-size:19px;margin:0 0 10px}
nav a{display:inline-block;padding:6px 14px;border:1px solid #dfe0d6;border-radius:99px;margin:12px 0 0 6px;color:#0f5f59;text-decoration:none;background:#fff}nav .on{background:#133f3d;color:#fff}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:18px 0}.tile,section{background:#fff;border:1px solid #dfe0d6;border-radius:12px;padding:16px}.tile b{display:block;font-size:30px;line-height:1.2}.soft{color:#506362;font-size:14px}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(460px,100%),1fr));gap:14px}section{overflow-x:auto;margin-top:14px}.two section{margin:0}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:start;padding:6px 8px;border-top:1px solid #eee;vertical-align:middle}th{color:#506362;font-weight:400;font-size:13px;border:0}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap}bdi{unicode-bidi:isolate}.bar{width:40%}.bar i{display:block;height:14px;background:#2f8f83;border-radius:4px 0 0 4px;min-width:2px}
.days{display:flex;align-items:flex-end;gap:2px;height:120px;direction:ltr}.days i{flex:1;background:#2f8f83;border-radius:4px 4px 0 0;min-height:1px}.ends{display:flex;justify-content:space-between;direction:ltr}
@media(max-width:600px){.wide-only .bar{display:none}}"""


def digest(header):
    """SHA-256 of the password in an Authorization header (Bearer, or Basic with any user name), or '' when there is none or it is too short to be safe."""
    scheme, _, word = (header or "").partition(" ")
    if scheme.lower() == "basic":
        try:
            word = base64.b64decode(word, validate=True).decode().partition(":")[2]
        except ValueError:
            return ""
    elif scheme.lower() != "bearer":
        return ""
    word = word.strip()
    return hashlib.sha256(word.encode()).hexdigest() if len(word) >= 20 else ""


def allowed(header, wanted):
    return bool(wanted) and hmac.compare_digest(digest(header), wanted)


class Link(tuple):
    """(address, words): a cell of a table that leads somewhere."""


def _cell(c):
    return f'<a href="{e(c[0])}"><bdi>{e(c[1])}</bdi></a>' if isinstance(c, Link) else f"<bdi>{e(str(c))}</bdi>"


def _table(title, heads, rows, bar=None, note="", narrow=True):
    """Rows of cells; `bar` is the column whose size is also drawn."""
    if not rows:
        return f'<section><h2>{title}</h2><p class="soft">עוד אין נתונים.</p></section>'
    top = max((r[bar] for r in rows), default=0) if bar is not None else 0
    head = "".join(f"<th>{h}</th>" for h in heads) + ("<th></th>" if bar is not None else "")
    body = ""
    for r in rows:
        cells = "".join(f'<td{" class=n" if isinstance(c, int) else ""}>{_cell(c)}</td>' for c in r)
        body += f"<tr>{cells}" + (f'<td class="bar"><i style="width:{round(r[bar] / top * 100) if top else 0}%"></i></td>' if bar is not None else "") + "</tr>"
    return f'<section{"" if narrow else " class=wide-only"}><h2>{title}</h2>{f"<p class=soft>{note}</p>" if note else ""}<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></section>'


def field(name):
    side, _, rest = name.partition("_")
    return f"{FIELD[rest]} ({'שולח' if side == 'from' else 'נמען'})" if rest in FIELD else FIELD.get(name, name)


def _counts(d):
    return ", ".join(f"{field(k)} {n}" for k, n in d.items()) or "-"


ASSISTANT = {"read_for_a_person": "קראו עמוד שלנו כי מישהו שאל", "asked": "עוזרים שהשתמשו בכלים שלנו", "prepared": "מכתבים שהכינו", "opened": "אנשים שפתחו את המכתב", "pay_clicked": "לחצו על תשלום", "paid": "שילמו"}
WHY = {"price": "יקר מדי", "wanted_free": "רצה בחינם", "no_letter_needed": "יש דרך פשוטה יותר", "missing_letter": "אין לנו את המכתב", "missing_information": "חסר מידע", "outside_us": "כתובת מחוץ לארצות הברית", "needs_faster": "צריך מהר יותר",
       "trust": "לא סמך עלינו", "pay_in_chat": "רצה לשלם בתוך השיחה", "technical": "תקלה", "changed_mind": "התחרט", "other": "אחר"}


def _assistants(a):
    two = lambda *tables: f'<div class="two" style="margin-top:14px">{"".join(tables)}</div>'      # noqa: E731
    return (two(_table("עוזרי AI: מהשאלה ועד התשלום", ("שלב", "כמה"), [(ASSISTANT[s["step"]], s["count"]) for s in a["funnel"]], 1),
                _table("למה לא שלחו", ("סיבה", "מכתב", "פעמים"), [(WHY.get(x["words"], x["words"]), x["letter"] or "-", x["times"]) for x in a["why_not"]], 2, "העוזר מסמן סיבה אחת מרשימה, אם הוא רוצה."),
                _table("מה עוזרים חיפשו", ("מילים", "המכתב שמצאו", "פעמים"), [(x["words"], x["found"] or "לא נמצא", x["times"]) for x in a["searches"]], 2),
                _table("איפה עוזרים נתקעו", ("פעולה", "מה היה חסר", "פעמים"), [(x["what"].removesuffix("_problem"), x["words"], x["times"]) for x in a["problems"]], 2),
                _table("אילו תוכנות", ("תוכנה", "פעולות"), list(a["programs"].items()), 1),
                _table("מדריכים וסורקים שרק התחברו", ("שם", "פעמים"), list(a["only_connected"].items()), 1, "רשימות של שירותים לעוזרי AI, שמצאו אותנו לבד."),
                _table("אילו עמודים תוכנות AI קראו", ("תוכנה", "למה", "עמוד", "פעמים"), [(x["who"], "מישהו שאל" if x["what"] == "read_for_a_person" else "ללמוד את האתר", x["letter"], x["times"]) for x in a["reads"]], 3))
            + _table("השיחות האחרונות של עוזרים", ("מתי (ישראל)", "תוכנה", "מה עשה, לפי הסדר"), [(x["time"], x["who"], " > ".join(x["steps"])) for x in a["talks"]]))


NET = {"youtube": "YouTube", "instagram": "Instagram", "tiktok": "TikTok", "video": "סרטון, רשת לא ידועה"}


def _posts(r):
    """Watched, came, bought: first each network, then each post (Dvir, 1 Jan 2027: this and nothing more)."""
    seen = lambda x: x["views"] if x["counted"] else "לא נספר"      # noqa: E731
    heads = ("צפיות", "נכנסו לאתר", "קנו")
    last = max((x["counted"] for x in r["networks"]), default="")
    return (_table("הרשתות: צפו, נכנסו, קנו", ("רשת", *heads), [(NET[x["network"]], seen(x), x["visitors"], x["paid"]) for x in r["networks"]], None,
                   f"צפיות בתקופה הזאת, לפי הספירה של הרשת עצמה{f' (נספר לאחרונה ב-{last})' if last else ''}. כניסות: מי שהקליד את הכתובת שבסרטון או לחץ על הקישור בפרופיל. מי שהקליד רק letterheron.com נספר בלי רשת.", narrow=False)
            + _table("כל פוסט בנפרד", ("פוסט", "רשת", *heads), [(Link((x["link"], x["title"])) if x["link"] else x["title"], NET[x["network"]], seen(x), x["visitors"], x["paid"]) for x in r["posts"]], None, narrow=False))


def page(brand, r):
    t, b, days = r["totals"], r["before"], r["days"]
    share = lambda n: f"{round(n / t['visitors'] * 100)}%" if t["visitors"] else "0%"      # noqa: E731
    tiles = "".join(f'<div class="tile"><span class="soft">{name}</span><b>{now}</b><span class="soft">{note}</span></div>' for name, now, note in (
        ("מבקרים", t["visitors"], f"{t['in_us']} עם שעון של ארצות הברית. בתקופה הקודמת: {b['visitors']}"), ("התעניינו", share(t["engaged"]), "10 שניות, עמוד שני או טופס"),
        ("זמן באתר", f"{t['median_seconds']} שנ'", "חציון למבקר"), ("התחילו למלא", t["started_a_form"], f"{share(t['started_a_form'])} מהמבקרים"),
        ("הזמנות ששולמו", r["orders"]["paid"], f"${r['orders']['cents'] / 100:.2f}")))
    steps = r["funnel"]
    funnel = [(STEP[s["step"]], s["people"], f"{round(s['people'] / steps[i - 1]['people'] * 100)}%" if i and steps[i - 1]["people"] else "") for i, s in enumerate(steps)]
    top = max((d["visitors"] for d in r["by_day"]), default=0) or 1
    chart = "".join(f'<i style="height:{d["visitors"] / top * 100:.0f}%" title="{d["day"]}: {d["visitors"]}"></i>' for d in r["by_day"])
    group = lambda title, key: _table(title, ("", "מבקרים", "התעניינו", "מילאו", "שילמו"), [(g["name"], g["people"], g["engaged"], g["started"], g["paid"]) for g in r[key]], 1, narrow=False)       # noqa: E731
    menu = "".join(f'<a href="/stats?days={n}"{" class=on" if n == days else ""}>{name}</a>' for n, name in ((1, "יום"), (7, "שבוע"), (30, "חודש"), (90, "3 חודשים")))
    return (f'<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
            f'<title>נתונים</title><style>{CSS}</style></head><body><main><h1>{e(brand)}: מה אנשים עושים באתר</h1><nav>{menu}</nav><div class="tiles">{tiles}</div>{_posts(r)}'
            f'<div class="two" style="margin-top:14px">{_table("מהכניסה ועד התשלום", ("שלב", "אנשים", "מהשלב הקודם"), funnel, 1)}'
            f'<section><h2>מבקרים לפי יום</h2><p class="soft">הכי הרבה ביום: {max(d["visitors"] for d in r["by_day"])}</p><div class="days" role="img" aria-label="מבקרים לפי יום">{chart}</div>'
            f'<div class="ends soft"><span>{r["by_day"][0]["day"]}</span><span>{r["by_day"][-1]["day"]}</span></div></section></div>'
            + _table("הכניסות האחרונות: לחיצה על השעה מראה את כל הביקור", ("מתי (ישראל)", "שעון", "מאיפה", "מכשיר", "עמוד ראשון", "עמודים", "שניות", "טופס"),
                     [(Link((f"/stats?visit={x['visit']}&days={days}", x["time"])), x["place"], x["source"], x["device"], x["first_page"], x["pages"], x["seconds"], "כן" if x["form"] else "לא") for x in r["latest"]])
            + _table("המכתבים", ("עמוד", "ראו", "מילאו", "מכתב מוכן", "לחצו תשלום", "שילמו", "איפה עזבו", "שדות איטיים (שנ')"),
                     [(x["page"], x["people"], x["started"], x["letter_made"], x["pay_clicked"], x["paid"], _counts(x["left_at"]), _counts(x["slow_fields"])) for x in r["letters"]])
            + f'<div class="two" style="margin-top:14px">{group("מאיפה הגיעו", "sources")}{group("העמוד הראשון", "first_pages")}{group("מכשיר", "devices")}{group("דפדפן", "browsers")}{group("איפה הם (לפי שעון)", "places")}{group("שפה", "languages")}</div>'
            + _assistants(r["assistants"])
            + _table("לחצו על משהו שלא מגיב", ("עמוד", "איפה", "פעמים"), [(x["page"], x["where"], x["times"]) for x in r["dead_clicks"]], 2, "אנשים חשבו שזה כפתור או קישור.")
            + _table("עמודים: לחיצה על עמוד מראה את מפת הלחיצות", ("עמוד", "אנשים", "צפיות", "שניות", "גלילה %", "עזבו כאן"), [(Link((f"/stats?map={p['page']}&days={days}", p["page"])) if p["page"] not in ("/order", "other") else p["page"], p["people"], p["views"], p["median_seconds"], p["median_scroll"], p["ended_here"]) for p in r["pages"]], 1, narrow=False)
            + f'<div class="two" style="margin-top:14px">{_table("על מה לחצו", ("עמוד", "לחיצה", "צפיות"), [(c["page"], c["click"], c["views"]) for c in r["clicks"]])}'
            + _table("מה חיפשו", ("מילים", "נמצא?", "פעמים"), [(s["words"], "כן" if s["found"] else "לא", s["times"]) for s in r["searches"]])
            + _table("טעויות בטפסים", ("מכתב", "שדה", "פעמים"), [(f["letter"], field(f["field"]), f["times"]) for f in r["form_errors"]])
            + _table("מהירות (אלפיות שנייה)", ("מכשיר", "צפיות", "חציון", "העשירית האיטית"), [(s["system"], s["views"], s["median_ms"], s["slowest_tenth_ms"]) for s in r["speed"]]) + "</div>"
            f'<p class="soft">עודכן {r["until"]}. תקלות סקריפט: {r["script_errors"]}. <b>בלי שעון ישראל, כלומר בלעדינו: הורדנו {r["ours"]["visitors"]} מבקרים ו-{r["ours"]["views"]} צפיות. הורדנו גם {r["machines"]["visitors"]} כניסות שנראות כמו רובוטים.</b> בלי דפדפנים שביקשו לא להיספר ובלי בוטים מוכרים. מי שחוזר ביום אחר נספר שוב.</p></main></body></html>')
