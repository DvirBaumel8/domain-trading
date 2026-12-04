"""The three designs. Every drawn number comes from a value object via Canvas.use()."""

import math

from canvas import GREEN, GRID, MUTED, SERIES, WHITE, Canvas
from sources import AFTERNIC_PATTERN, BOT_ORDER, week_id


def money0(cents):
    return f"${cents / 100:,.0f}"


def money2(cents):
    return f"${cents / 100:,.2f}"


def nice_max(v):
    if v <= 0:
        return 1
    e = 10 ** math.floor(math.log10(v))
    for m in (1, 2, 5, 10):
        if v <= m * e:
            return m * e
    return 10 * e


def wlabel(w):
    return f"{w.strftime('%b')} {w.day}"


def pick_labels(n, k=5):
    """Indexes of at most k evenly spread x labels, always first and last."""
    if n <= k:
        return list(range(n))
    return sorted({round(i * (n - 1) / (k - 1)) for i in range(k)})


def vmap(*lists):
    out = {}
    for lst in lists:
        for v in lst or []:
            out[v["id"]] = v
    return out


def tick(t):
    if t >= 1_000_000:
        return f"{t / 1_000_000:g}M"
    if t >= 1000:
        return f"{t / 1000:g}k"
    return f"{t:g}"


def grid(c, x0, y0, x1, y1, top):
    """Three light gridlines (0, half, max) with scale tick labels."""
    fs = c.fs(0.024)
    for f in (0, 0.5, 1):
        y = y1 - (y1 - y0) * f
        c.line([(x0, y), (x1, y)], GRID, 1.5)
        c.text((x0 - 8, y), tick(top * f), fs, MUTED, "rm")


def panel_title(c, x, y, s):
    c.text((x, y), s, c.fs(0.03), WHITE, "la", True)
    return y + c.fs(0.03) * 1.5


def bar_chart(c, box, title, labels, vals, ids, V, color, top=None, label_all=True):
    """Simple vertical bars. vals/ids parallel lists of value objects."""
    x0, y0, x1, y1 = box
    y = panel_title(c, x0, y0, title)
    lab_h = c.fs(0.024) * 1.8
    px0, py0, px1, py1 = x0 + c.fs(0.06), y + c.fs(0.03), x1, y1 - lab_h
    nums = [c.use(v) for v in vals]
    top = top or nice_max(max(nums + [1]))
    grid(c, px0, py0, px1, py1, top)
    n = len(nums)
    slot = (px1 - px0) / max(n, 1)
    bw = slot * 0.62
    for i, (v, lb) in enumerate(zip(nums, labels)):
        cx = px0 + slot * (i + 0.5)
        h = (py1 - py0) * v / top
        c.rect(cx - bw / 2, py1 - h, cx + bw / 2, py1, color)
        if label_all or i == n - 1:
            c.text((cx, py1 - h - 6), f"{v:,}", c.fs(0.026), WHITE, "ms", True)
    for i in pick_labels(n):
        c.text((px0 + slot * (i + 0.5), y1), labels[i], c.fs(0.024), MUTED, "ms")


def line_chart(c, box, title, labels, vals, fmt):
    x0, y0, x1, y1 = box
    y = panel_title(c, x0, y0, title)
    lab_h = c.fs(0.024) * 1.8
    px0, py0, px1, py1 = x0 + c.fs(0.09), y + c.fs(0.04), x1 - c.fs(0.02), y1 - lab_h
    nums = [c.use(v) for v in vals]
    top = nice_max(max(nums + [1]))
    grid_c = c
    fs = c.fs(0.024)
    for f in (0, 0.5, 1):
        yy = py1 - (py1 - py0) * f
        grid_c.line([(px0, yy), (px1, yy)], GRID, 1.5)
        grid_c.text((px0 - 8, yy), f"${top * f / 100:,.0f}", fs, MUTED, "rm")
    n = len(nums)
    pts = [(px0 + (px1 - px0) * (i + 0.5) / n, py1 - (py1 - py0) * v / top) for i, v in enumerate(nums)]
    c.line(pts, GREEN, 5)
    for p in pts:
        c.dot(p[0], p[1], 6, GREEN)
    c.text((pts[-1][0], pts[-1][1] - 14), fmt(nums[-1]), c.fs(0.026), WHITE, "rs", True)
    for i in pick_labels(n):
        c.text((px0 + (px1 - px0) * (i + 0.5) / n, y1), labels[i], fs, MUTED, "ms")


def header_tiles(c, y0, specs, cols, h):
    """specs: list of (big, small, color). Laid out in a grid of `cols` columns. Returns the bottom y."""
    m, gap = c.margin, 16
    tw = (c.w - 2 * m - gap * (cols - 1)) / cols
    for i, (big, small, col) in enumerate(specs):
        r, k = divmod(i, cols)
        x = m + k * (tw + gap)
        y = y0 + r * (h + gap)
        c.tile(x, y, x + tw, y + h, big, small, col, 0.055)
    rows = math.ceil(len(specs) / cols)
    return y0 + rows * h + (rows - 1) * gap + gap


def _wide(c):
    return c.w > c.h


# ---------------- 1. portfolio ----------------

def portfolio(w, h, D):
    c = Canvas(w, h)
    V = vmap(D["port_vals"], [D["listed"]] if D["listed"] else [], [D["views"]] if D["views"] else [])
    missing, weeks = [], D["weeks"]
    y = c.header("Portfolio, week by week", f"domains held and dollars spent, to {D['asof']}")
    held_last = V[f"held_{week_id(weeks[-1])}"]
    spent_last = V[f"spent_{week_id(weeks[-1])}"]
    specs = [(f"{c.use(held_last)}", "Domains held", WHITE),
             (money2(c.use(spent_last)), "Spent so far", WHITE)]
    if D["listed"]:
        specs.append((f"${c.use(D['listed']):,}", "Listed value (Afternic, checked 27 Oct)", GREEN))
    else:
        specs.append(("not stored", "Listed value", MUTED))
        missing.append({"what": "listed value", "reason": "not stored (no priced table in pricing.md)"})
    if D["views"]:
        specs.append((f"{c.use(D['views']):,}", D["views"]["label"], WHITE))
    else:
        specs.append(("not stored in repo", "Afternic views", MUTED))
        missing.append({"what": "views", "reason": "not stored in repo"})
    th = round(h * (0.11 if _wide(c) else 0.115))
    y = header_tiles(c, y, specs, 4 if _wide(c) else 2, th)
    end = c.footer()
    m = c.margin
    labels = [wlabel(x) for x in weeks]
    held = [V[f"held_{week_id(x)}"] for x in weeks]
    spent = [V[f"spent_{week_id(x)}"] for x in weeks]
    if _wide(c):
        mid = c.w / 2
        bar_chart(c, (m + 10, y, mid - 20, end), "Domains held", labels, held, None, V, GREEN)
        line_chart(c, (mid + 20, y, c.w - m, end), "Spent, dollars", labels, spent, money2)
    else:
        half = (end - y) / 2
        bar_chart(c, (m + 10, y, c.w - m, y + half - 20), "Domains held", labels, held, None, V, GREEN)
        line_chart(c, (m + 10, y + half + 10, c.w - m, end), "Spent, dollars", labels, spent, money2)
    return c, V, missing, []


# ---------------- 2. bots at work ----------------

def stacked(c, box, title, weeks, V, groups, reveal):
    x0, y0, x1, y1 = box
    y = panel_title(c, x0, y0, title)
    # legend, wrapped
    fs = c.fs(0.026)
    lx, ly = x0, y
    for g in groups:
        v = V[f"commits_8w_{g}"]
        s = f"{g} {c.use(v)}"
        wd = c.width(s, fs) + fs * 1.7
        if lx + wd > x1 and lx > x0:
            lx, ly = x0, ly + fs * 1.5
        c.rect(lx, ly + fs * 0.15, lx + fs * 0.8, ly + fs * 0.95, SERIES[g], radius=3)
        c.text((lx + fs * 1.1, ly), s, fs, WHITE)
        lx += wd + fs * 0.6
    y = ly + fs * 1.7
    lab_h = c.fs(0.024) * 1.8
    px0, py0, px1, py1 = x0 + c.fs(0.06), y + c.fs(0.04), x1, y1 - lab_h
    totals = [V[f"commits_{week_id(w)}_total"] for w in weeks]
    top = nice_max(max([t["value"] for t in totals] + [1]))
    grid(c, px0, py0, px1, py1, top)
    n = len(weeks)
    slot = (px1 - px0) / n
    bw = slot * 0.62
    for i, w in enumerate(weeks):
        frac = max(0.0, min(1.0, reveal - i))
        cx = px0 + slot * (i + 0.5)
        base = py1
        if frac > 0:
            for g in BOT_ORDER:
                v = V.get(f"commits_{week_id(w)}_{g}")
                if not v:
                    continue
                hh = (py1 - py0) * c.use(v) / top * frac
                c.rect(cx - bw / 2, base - hh, cx + bw / 2, base, SERIES[g])
                base -= hh
        if frac >= 1:
            c.text((cx, base - 6), f"{c.use(totals[i])}", c.fs(0.026), WHITE, "ms", True)
    for i in pick_labels(n, 4):
        c.text((px0 + slot * (i + 0.5), y1), wlabel(weeks[i]), c.fs(0.024), MUTED, "ms")


def prefilter_panel(c, box, D, V):
    x0, y0, x1, y1 = box
    y = panel_title(c, x0, y0, "Daily pre-filter, names per day")
    days = D["shadow_days"]
    if not days:
        c.text((x0, y + 10), "shadow-log not available", c.fs(0.03), MUTED)
        return
    half = (y1 - y) / 2
    for k, (title, key) in enumerate((("checked", "checked"), ("read", "read"))):
        by0 = y + k * half
        vals = [V[f"{key}_{d[0]}"] for d in days]
        labels = [d[0][5:] for d in days]
        bar_chart(c, (x0, by0, x1, by0 + half - 10), title.capitalize(), labels, vals, None, V,
                  GREEN if k == 0 else SERIES["DOM Architect"], label_all=False)


def bots(w, h, D, reveal=None):
    c = Canvas(w, h)
    weeks = D["bot_weeks"]
    V = vmap(D["bot_vals"], D["shadow_vals"], D["avc_vals"], [D["requests"]] if D["requests"] else [])
    missing, dropped = [], []
    reveal = len(weeks) if reveal is None else reveal
    y = c.header("Bots at work", f"commits per week, last 8 weeks, to {D['asof']}")
    specs = [(f"{c.use(V['commits_8w_total'])}", "Commits, last 8 weeks", WHITE)]
    if D["requests"]:
        specs.append((f"{c.use(D['requests'])}", "Requests filed", WHITE))
    else:
        specs.append(("not stored", "Requests filed", MUTED))
        missing.append({"what": "requests filed", "reason": "docs/requests not in repo"})
    use_shadow = _wide(c)
    if D["shadow_days"]:
        d = D["shadow_days"][-1]
        v = V[f"checked_{d[0]}"]
        specs.append((f"{c.use(v):,}", f"Names checked, {d[0][5:]}", GREEN))
        if not use_shadow:
            dropped.append({"what": "daily pre-filter panel", "reason": "does not fit 1080x1080"})
    else:
        specs.append(("not available", "Names checked (shadow-log)", MUTED))
        missing.append({"what": "daily pre-filter", "reason": "shadow-log not available"})
    y = header_tiles(c, y, specs, 3, round(h * 0.13))
    end = c.footer()
    m = c.margin
    avc = D["avc_vals"]
    if avc:
        s = f"AVC sample run: {c.use(avc[0])} answers, {c.use(avc[1])} AI engines"
        c.text((m, end), s, c.fs(0.026), MUTED, "ls")
    else:
        missing.append({"what": "AVC sample run", "reason": "source file not in repo"})
    end -= c.fs(0.026) * 1.8
    groups = [g for g in BOT_ORDER if f"commits_8w_{g}" in V]
    if use_shadow:
        mid = m + (c.w - 2 * m) * 0.54
        stacked(c, (m + 10, y, mid - 20, end), "Commits per week, by bot", weeks, V, groups, reveal)
        prefilter_panel(c, (mid + 20, y, c.w - m, end), D, V)
        if not D["shadow_days"]:
            missing.append({"what": "daily pre-filter panel", "reason": "shadow-log not available"})
    else:
        stacked(c, (m + 10, y, c.w - m, end), "Commits per week, by bot", weeks, V, groups, reveal)
    return c, V, _dedupe(missing), dropped


def _dedupe(items):
    out = []
    for i in items:
        if i not in out:
            out.append(i)
    return out


# ---------------- 3. domain card ----------------

def card(w, h, D, domain, display, price_v, price_dollars):
    c = Canvas(w, h)
    name_v = {"id": f"name_{domain}", "label": "Domain name", "value": display, "unit": "text",
              "source": {"kind": "file", "path": "data/state.json", "locator": f"domains[domain={domain}].display_name"}}
    link = AFTERNIC_PATTERN + domain
    link_v = {"id": f"link_{domain}", "label": "Afternic sale link text", "value": link, "unit": "text",
              "source": {"kind": "derived_pattern", "path": "tools/social_charts/sources.py",
                         "locator": "AFTERNIC_PATTERN + domain", "note": "not stored in repo"}}
    V = vmap([name_v, link_v, price_v])
    m = c.margin
    c.text((m, m), "For sale", c.fs(0.05), MUTED, "la", True)
    nm = c.use(name_v)
    ns = c.fit(nm, c.fs(0.11), c.w - 2 * m, True)
    c.text((c.w / 2, c.h * 0.36), nm, ns, WHITE, "mm", True)
    c.text((c.w / 2, c.h * 0.55), f"${c.use(price_v):,}", c.fs(0.12), GREEN, "mm", True)
    c.text((c.w / 2, c.h * 0.69), "Buy now on Afternic", c.fs(0.05), WHITE, "mm", True)
    lk = c.use(link_v)
    c.text((c.w / 2, c.h * 0.77), lk, c.fit(lk, c.fs(0.035), c.w - 2 * m), MUTED, "mm")
    c.footer()
    return c, V, [], []

