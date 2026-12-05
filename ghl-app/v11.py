"""Pro v1.1 wiring: routes, the in-app panel and the scheduler hook. All of it sits behind GHL_PRO_V11_ENABLED.

With the flag off (the default) every route here answers 404 not_found exactly like an unknown route (app.py checks
PATHS first), render_body adds nothing and tick() adds nothing, so v1.0.0 behavior is unchanged.

Routes (all modules register here; app.py needs no other change):
  POST /page/brand        installer saves brand name, logo, recipient, send day, opt-in, watched competitors (Pro)
  POST /page/sitecheck    runs the free site check on the stored website (every plan)
  GET  /report            signed link: the client report page      GET /report/static/report.css
  GET|POST /report/unsubscribe   signed link: stop the monthly email (GET asks, POST stops; one-click POST works too).
                          Not flag-gated: the stop link in an email already sent keeps working (it needs a brand row).
  GET  /result            signed link: the full answers of one workflow action run
  POST /workflow/action/check          workflow action "Check AI visibility" (header X-Workflow-Secret)
  POST /workflow/trigger/subscribe | /workflow/trigger/unsubscribe   workflow trigger subscriptions (same header)
"""
import hmac, html, json, os, time

import action
import config
import events
import page
import report
import sitecheck
import store
import tiers

HERE = os.path.dirname(os.path.abspath(__file__))
PATHS = {"/page/brand", "/page/sitecheck", "/report", "/report/static/report.css", "/result",
         "/workflow/action/check", "/workflow/trigger/subscribe", "/workflow/trigger/unsubscribe"}
SITECHECK_GAP_S = 20
_last_check = {}


def enabled():
    return tiers.v11_enabled()


def _json(status, obj):
    return status, page.Html(json.dumps(obj), "application/json")


def _err(code, message, status):
    return _json(status, {"error": {"code": code, "message": message, "details": {}}})


def _public(body, status=200):
    """A page opened from a signed link: no frames, logo images allowed from https."""
    return status, page.Html(body, headers={
        "Content-Security-Policy": "default-src 'none'; style-src 'self'; img-src https: data:; base-uri 'none'; "
                                   "form-action 'self'; frame-ancestors 'none'",
        "X-Robots-Tag": "noindex"})


def _plain(title, text, status=200):
    return _public('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
                   'content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/report/static/report.css">'
                   f'<title>{html.escape(title)}</title></head><body><main><h1>{html.escape(title)}</h1>'
                   f'<p>{html.escape(text)}</p></main></body></html>', status)


def _q(req, name):
    return (req.query.get(name) or [""])[0]


def _location(req_body):
    """(location id, location dict, plan) from the signed in-app context, or (None, None, None)."""
    lid = page.location_of(req_body.get("context"))
    loc = lid and store.get_store().get_location(lid)
    if not loc or not loc["active"]:
        return None, None, None
    return lid, loc, tiers.effective_plan(loc, page._utc_now())


# ---------------------------------------------------------------- installer side (in-app)
def handle_brand(req):
    b = page._json_body(req)
    lid, loc, plan = _location(b)
    if not lid:
        return _err("not_embedded", page.NOT_IN_HL, 401)
    if not tiers.v11_features(plan)["branded_report"]:
        return _err("pro_required", "The branded monthly report is part of the Pro plan.", 403)
    fields, error = report.clean_brand(b)
    if error:
        return _err("invalid_brand", error, 400)
    st, old = store.get_store(), store.get_store().get_brand(lid) or {}
    if fields["send_opt_in"]:
        fields["unsubscribed_at"] = None
        now = page._utc_now()
        if not old.get("send_opt_in") and now.day >= fields["send_day"]:
            fields["last_sent_period"] = now.strftime("%Y-%m")      # the first email is next month's, never a surprise
    st.save_brand(lid, **fields)
    return _json(200, {"ok": True, "report_link": report.report_link(lid) if report.build(lid) else ""})


def handle_sitecheck(req):
    lid, loc, plan = _location(page._json_body(req))
    if not lid:
        return _err("not_embedded", page.NOT_IN_HL, 401)
    t = time.time()
    if t - _last_check.get(lid, 0) < SITECHECK_GAP_S:
        return _err("too_soon", "Please wait a moment before checking again.", 429)
    _last_check[lid] = t
    return 200, page.Html(sitecheck.render(sitecheck.run_check(loc["website"], loc["name"])), "text/html; charset=utf-8")


def panel(lid, v):
    """HTML for the in-app page: the site check for every plan, the report settings for Pro."""
    e = html.escape
    feats = tiers.v11_features(v["plan"])
    h = ['<section class="panel" id="v11"><h2>AI-readiness check</h2><p class="muted">A free check of your website: '
         'llms.txt, structured data and AI crawler access. No AI is used.</p>'
         '<p class="actions"><button id="sitecheck" type="button" class="secondary">Check my website</button></p>'
         '<div id="sitecheck-out"></div></section>']
    if not feats["branded_report"]:
        h.append('<section class="panel"><h2>Client report</h2><p class="muted">A monthly report under your own name and '
                 'logo, and workflow events, are part of the Pro plan.</p></section>')
        return "".join(h)
    b = store.get_store().get_brand(lid) or {}
    link = report.report_link(lid) if report.build(lid) else ""
    h.append(
        '<section class="panel" id="brand"><h2>Client report</h2><p class="muted">A monthly report under your own name and '
        'logo. The email goes only to the address you enter here, once a month, on the day you choose, and only if you turn '
        'it on. Each email has a link to stop it.</p>'
        f'<label>Your name or company<input id="brand_name" maxlength="{report.MAX_BRAND}" value="{e(b.get("brand_name", ""))}"></label>'
        f'<label>Logo address (https)<input id="logo_url" maxlength="{report.MAX_LOGO}" value="{e(b.get("logo_url", ""))}"></label>'
        f'<label>Send the report to<input id="recipient" type="email" value="{e(b.get("recipient", ""))}"></label>'
        f'<label>Your postal address for the email footer (optional)<input id="postal_address" maxlength="{report.MAX_POSTAL}" value="{e(b.get("postal_address", ""))}"></label>'
        f'<label>Day of the month (1-28)<input id="send_day" type="number" min="1" max="28" value="{int(b.get("send_day") or 1)}"></label>'
        f'<label>Competitors to watch (comma separated)<input id="watch" value="{e(", ".join(b.get("watch") or []))}"></label>'
        f'<label class="inline"><input id="send_opt_in" type="checkbox"{" checked" if b.get("send_opt_in") else ""}> '
        'Email this report every month</label>'
        '<p class="actions"><button id="brand-save" type="button">Save report settings</button> <span id="brand-status" role="status"></span></p>'
        + (f'<p class="muted">Preview and share: <a href="{e(link)}" target="_blank" rel="noopener noreferrer">open the report</a></p>'
           if link else '<p class="muted">The report appears here after two completed checks.</p>')
        + ('<p class="muted">You stopped this email from a link; turn it on again to resume.</p>' if b.get("unsubscribed_at") else "")
        + '</section>')
    return "".join(h)


# ---------------------------------------------------------------- client side (signed links)
def _feature_loc(req, purpose, *extra, need_flag=True):
    lid, t = _q(req, "l"), _q(req, "t")
    st = store.get_store()
    loc = st.get_location(lid) if lid and len(lid) <= 64 else None
    if (need_flag and not enabled()) or not loc or not loc["active"] or not report.verify(purpose, t, lid, *extra):
        return None
    return lid, loc


def handle_report(req):
    got = _feature_loc(req, "report")
    if not got:
        return _plain("Report not found", "This link is not valid.", 404)
    lid, loc = got
    if not tiers.v11_features(tiers.effective_plan(loc, page._utc_now()))["branded_report"]:
        return _plain("Report not available", "This report is not available right now.", 404)
    data = report.build(lid)
    if data is None:
        return _plain("Report not ready", "The report needs at least two completed checks. Please check back soon.", 404)
    return _public(report.render_page(data, store.get_store().get_brand(lid)))


def handle_unsubscribe(req):
    # Works even with the flag off, so the stop link in an email already sent never dies; needs a brand row to exist.
    got = _feature_loc(req, "unsub", need_flag=False)
    if not got or not store.get_store().get_brand(got[0]):
        if not enabled():                                  # off: indistinguishable from a route that does not exist
            return _err("not_found", "No such route", 404)
        return _plain("Link not valid", "This link is not valid.", 404)
    lid, _loc = got
    if req.method == "POST":
        store.get_store().unsubscribe(lid)
        return _plain("Stopped", "You will not get this monthly report by email any more.")
    return _public('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
                   'content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/report/static/report.css">'
                   '<title>Stop the monthly email</title></head><body><main><h1>Stop the monthly email?</h1>'
                   f'<form method="post" action="/report/unsubscribe?l={html.escape(lid)}&amp;t={html.escape(_q(req, "t"))}">'
                   '<button type="submit">Stop these emails</button></form></main></body></html>')


def handle_result(req):
    rid = _q(req, "id")
    got = _feature_loc(req, "result", rid)
    row = got and rid.isdigit() and store.get_store().get_action_result(rid, got[0])
    if not row:
        return _plain("Result not found", "This link is not valid.", 404)
    e = html.escape
    rows = "".join(f'<tr><td>{e(a["question"])}</td><td>{e(report.LABELS.get(a["engine"], a["engine"]))}</td>'
                   f'<td>{"Named" if a["named"] else "Not named"}'
                   f'{" (#%d of %d)" % (a["position"], a["list_size"]) if a["named"] and a["position"] and a["list_size"] else ""}</td>'
                   f'<td>{e(", ".join(a["competitors"]) or "-")}</td></tr>' for a in row["answers"])
    note = ("AI answers vary from one run to the next. These results come from the questions and engines we asked and "
            "describe what the assistants said at that time. They do not promise any result.")
    return _public('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
                   'content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/report/static/report.css">'
                   f'<title>AI visibility check for {e(row["business"])}</title></head><body><main>'
                   f'<h1>AI visibility check for {e(row["business"])}</h1><p class="muted">{e(row["created_at"][:10])}</p>'
                   f'<p class="big">{"Named" if row["named"] else "Not named"}</p>'
                   f'<p>Share of answers that named the business: {row["named_share"]}% '
                   f'({"average of several checks" if row["share_basis"] == "history_average" else "this check only"}).</p>'
                   '<table><thead><tr><th>Question</th><th>Engine</th><th>Result</th><th>Other names listed</th></tr></thead>'
                   f'<tbody>{rows}</tbody></table><section class="note"><p>{e(note)}</p></section></main></body></html>')


# ---------------------------------------------------------------- workflow side (header secret)
def _workflow_auth(req):
    secret = config.get()["GHL_WORKFLOW_SECRET"]
    given = (req.headers.get("X-Workflow-Secret", "") if req.headers else "")
    return bool(secret) and hmac.compare_digest(secret.encode(), given.encode())


def _wf_body(req):
    b = page._json_body(req)
    return b, (b.get("extras") or {}) if isinstance(b.get("extras"), dict) else {}


def handle_action(req):
    if not _workflow_auth(req):
        return _err("unauthorized", "Missing or wrong workflow secret", 401)
    b, extras = _wf_body(req)
    lid = extras.get("locationId")
    if not isinstance(lid, str) or not lid:
        return _err("invalid_request", "locationId is missing", 400)
    try:
        return _json(200, action.check(lid, b.get("data") or {}, page._utc_now()))
    except action.ActionError as e:
        return _err(e.code, str(e), e.status)


def handle_subscribe(req):
    if not _workflow_auth(req):
        return _err("unauthorized", "Missing or wrong workflow secret", 401)
    b, extras = _wf_body(req)
    td, meta = b.get("triggerData") or {}, b.get("meta") or {}
    lid, key, url = extras.get("locationId"), meta.get("key"), (td.get("targetUrl") if isinstance(td, dict) else None)
    if not (isinstance(lid, str) and lid and key in events.TRIGGER_KEYS.values()) or not events.target_allowed(url):
        return _err("invalid_request", "locationId, trigger key and a valid target are required", 400)
    if not store.get_store().get_location(lid):
        return _err("not_installed", "This business account is not set up.", 404)
    store.get_store().save_subscription(lid, key, url)
    return _json(200, {"ok": True})


def handle_unsubscribe_trigger(req):
    if not _workflow_auth(req):
        return _err("unauthorized", "Missing or wrong workflow secret", 401)
    b, extras = _wf_body(req)
    lid, key = extras.get("locationId"), (b.get("meta") or {}).get("key")
    if not (isinstance(lid, str) and lid and isinstance(key, str)):
        return _err("invalid_request", "locationId and trigger key are required", 400)
    store.get_store().delete_subscription(lid, key)
    return _json(200, {"ok": True})


def _css(req):
    with open(os.path.join(HERE, "static", "report.css"), "rb") as f:
        return 200, page.Html(f.read(), "text/css; charset=utf-8")


# ---------------------------------------------------------------- scheduler hook
def after_tick(now):
    """Called by runs.tick() after the weekly runs when the flag is on: store new events, deliver them, send due reports."""
    st = store.get_store()
    out = {"events": 0, "delivered": 0, "reports": []}
    plan_of = lambda l: tiers.effective_plan(l, now)  # noqa: E731
    for loc in st.list_locations():
        if loc["active"] and tiers.v11_features(plan_of(loc))["workflow"]:
            out["events"] += len(events.evaluate(loc["id"], now))
    out["delivered"] = events.deliver_pending(now)
    out["reports"] = report.send_due(now, plan_of)
    return out


def register(routes):
    routes[("POST", "/page/brand")] = handle_brand
    routes[("POST", "/page/sitecheck")] = handle_sitecheck
    routes[("GET", "/report")] = handle_report
    routes[("GET", "/report/static/report.css")] = _css
    routes[("GET", "/report/unsubscribe")] = handle_unsubscribe
    routes[("POST", "/report/unsubscribe")] = handle_unsubscribe
    routes[("GET", "/result")] = handle_result
    routes[("POST", "/workflow/action/check")] = handle_action
    routes[("POST", "/workflow/trigger/subscribe")] = handle_subscribe
    routes[("POST", "/workflow/trigger/unsubscribe")] = handle_unsubscribe_trigger
