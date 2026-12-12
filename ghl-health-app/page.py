"""The Custom Page: a shell in an iframe, then the account view from the signed user context.
Identity only from the signed context (context.location_of); a forged or missing context shows no account data.
Stored sample results are labelled "Sample mode". Wording is neutral: no platform or vendor names in anything a user reads."""
import html, json, os

import config, context, domains, install

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors https:"
NOT_EMBEDDED = "Open this page from inside the app to see your email domain health."
SAMPLE_LABEL = "Sample mode"
RECORDS = (("mx", "MX"), ("spf", "SPF"), ("dkim", "DKIM"), ("dmarc", "DMARC"))
LABEL = {"pass": "Pass", "warn": "Warning", "fail": "Fail", "not_found": "Not found", "could_not_check": "Could not check"}
STATIC = {"page.css": "text/css; charset=utf-8", "page.js": "application/javascript; charset=utf-8"}


def _e(v):
    return html.escape(str(v), quote=True)


def shell():
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{_e(config.APP_NAME)}</title><link rel="stylesheet" href="/page/static/page.css"></head><body><main>'
            f'<h1>{_e(config.APP_NAME)}</h1><div id="view"><p class="card" id="notice">{_e(NOT_EMBEDDED)}</p></div></main>'
            '<script src="/page/static/page.js"></script></body></html>')


def static(name):
    """-> (bytes, content type) or None. Only the two known files."""
    if name not in STATIC:
        return None
    with open(os.path.join(HERE, name), "rb") as f:
        return f.read(), STATIC[name]


def _sample():
    with open(os.path.join(os.path.dirname(HERE), "fixtures", "sample_result.json"), encoding="utf-8") as f:
        return json.load(f)


def _card(result, sample):
    rows = "".join(f'<li><b>{label}</b> <span class="badge {_e(result["records"][k]["status"])}">{_e(LABEL.get(result["records"][k]["status"], "Not found"))}</span>'
                   f' <span class="muted small">{_e(result["records"][k]["detail"])}</span></li>' for k, label in RECORDS)
    issues = "".join(f"<li>{_e(i)}</li>" for i in result.get("issues", []))
    tag = f'<p><span class="badge sample">{SAMPLE_LABEL}</span> <span class="muted small">Example results for an example domain, not your domain.</span></p>' if sample else ""
    return f'<div class="card">{tag}<h2>{_e(result["domain"])}</h2><ul>{rows}</ul>{("<h3>Issues</h3><ul>" + issues + "</ul>") if issues else ""}</div>'


def render_view(location_id, message=""):
    """The account view. Phase 1a has no live check, so the stored sample is shown, labelled."""
    store = _store()
    d = store.domain_of(location_id)
    plan = store.plan_kind(location_id)
    note = f'<p class="card">{_e(message)}</p>' if message else ""
    form = ('<form id="domain-form" class="card"><label for="domain"><b>Sending domain</b></label><br>'
            f'<input type="text" id="domain" name="domain" maxlength="253" value="{_e(d["domain"] if d else "")}" placeholder="mail.example.com"> '
            '<button type="submit">Save</button><p class="muted small">Use the domain your emails are sent from. '
            'A subdomain such as mail.example.com is fine.</p></form>')
    feats = install.features(plan)
    extra = "" if feats == "all" else '<p class="muted small">The paid plan adds the workflow trigger and the change history.</p>'
    return note + form + _card(_sample(), True) + extra


def _store():
    import app
    return app.get_store()


def view(ctx_token):
    """-> (status, html). 401 and no data without a valid signed context."""
    loc = context.location_of(ctx_token)
    if not loc:
        return 401, f'<p class="card" id="notice">{_e(NOT_EMBEDDED)}</p>'
    return 200, render_view(loc)


def save_domain(ctx_token, raw):
    loc = context.location_of(ctx_token)
    if not loc:
        return 401, f'<p class="card" id="notice">{_e(NOT_EMBEDDED)}</p>'
    dom = domains.normalize(raw)
    if not dom:
        return 422, render_view(loc, "That does not look like a domain name. Example: mail.example.com")
    _store().put_domain(loc, dom)
    return 200, render_view(loc, "Saved.")
