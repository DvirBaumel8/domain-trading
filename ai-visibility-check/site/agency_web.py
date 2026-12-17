"""HTTP side of the agency feature: /agency/claim, /agency/p/<token>[/...], /r/<token>.pdf.
Every function answers None (the caller sends the normal 404) while products.agency_on() is false.
No log line here carries a token, an email or a request body."""
import html as _html, json, re, sys, urllib.parse

import agency
import ratelimit
import products

E = _html.escape
NOT_FOUND = (404, "application/json", b'{"error": "not found"}')
TOO_BIG = "Request too large."


def _json(code, obj):
    return code, "application/json", json.dumps(obj).encode()


def _err(msg, code=400):
    return _json(code, {"error": msg})


def _obj(raw):
    try:
        d = json.loads(raw.decode("utf-8"))
    except ValueError:
        raise agency.AgencyError("Please send the form again.") from None
    if not isinstance(d, dict):
        raise agency.AgencyError("Please send the form again.")
    return d


def handle(method, path, query, ip, read, store):
    """-> (status, content type, body bytes) or None when this is not an agency path (or the feature is off).
    read(limit) returns the request body or raises ValueError('Request too large.')."""
    if not products.agency_on():
        return None
    if path == "/agency/claim" and method == "POST":
        return _claim(ip, read, store)
    m = re.fullmatch(r"/agency/p/([^/]+)(?:/([a-z]+))?", path)
    if m:
        return _portal(method, m.group(1), m.group(2) or "", query, ip, read, store)
    m = re.fullmatch(r"/r/([^/]+)\.pdf", path)
    if m and method in ("GET", "HEAD"):
        return _pdf(m.group(1), store)
    return None


def _claim(ip, read, store):
    if ratelimit.limited("claim", ip, agency.CLAIM_PER_MINUTE):
        return _err("Too many attempts, try again in a minute.", 429)
    ratelimit.note("claim", ip)
    try:
        d = _obj(read(agency.MAX_JSON_BODY))
    except ValueError:
        return _err("Please check the details and try again.")
    email = str(d.get("email", ""))
    ek = agency.email_key(email)
    if ratelimit.limited("claim_email", ek, agency.CLAIM_PER_HOUR_EMAIL, 3600):   # same answer for known and unknown emails
        return _err("Too many attempts, try again later.", 429)
    ratelimit.note("claim_email", ek)
    found = agency.claim(store, email, str(d.get("order_id", "")))
    if not found:
        return _json(404, {"error": "We could not match those details."})
    if len(found) == 1:
        return _json(200, {"portal": "/agency/p/" + found[0]["token"]})
    return _json(200, {"portals": [{"reports": e["reports"], "left": e["left"], "portal": "/agency/p/" + e["token"]}
                                   for e in found]})


def _pdf(token, store):
    try:
        data = agency.pdf_for_token(store, token)
    except Exception as e:
        print("pdf error:", type(e).__name__, file=sys.stderr)
        data = None
    return (200, "application/pdf", data) if data else NOT_FOUND


def _portal(method, token, action, query, ip, read, store):
    if ratelimit.limited("badtoken", ip, ratelimit.BAD_TOKEN_PER_MINUTE):
        return _err("Too many attempts, try again in a minute.", 429)
    b = agency.bundle_for_token(store, token)
    if b is None:
        ratelimit.note("badtoken", ip)
        return NOT_FOUND
    tkey = agency._tkey(token)
    if method == "GET" and action == "":
        return 200, "text/html; charset=utf-8", page(token, agency.portal_state(store, b)).encode()
    if method == "GET" and action == "state":
        return _json(200, agency.portal_state(store, b))
    if method == "GET" and action == "preview":
        mode = urllib.parse.parse_qs(query).get("mode", ["branded"])[0]
        uri = agency.logo_data_uri(store, b["bundle_id"]) if b.get("logo") else None
        return 200, "text/html; charset=utf-8", agency.sample_html(
            "unbranded" if mode == "unbranded" else "branded", b.get("brand") or {}, uri).encode()
    if method != "POST":
        return NOT_FOUND
    if action in ("run", "bulk", "rebrand"):
        if ratelimit.limited("run", tkey, agency.RUN_PER_MINUTE):      # nothing is consumed on a 429
            return _err("Too many requests, try again in a minute.", 429)
        ratelimit.note("run", tkey)
    try:
        if action == "logo":
            agency.save_logo(store, b, read(agency.MAX_LOGO_BODY))
            return _json(200, {"status": "saved"})
        if action == "bulk":
            d = _obj(read(agency.MAX_CSV_BODY + 2048))
            made = agency.submit_many(store, b, d.get("csv", ""), bool(d.get("confirm_rerun")),
                                      "unbranded" if d.get("mode") == "unbranded" else "branded")
            return _json(200, {"status": "accepted", "started": len(made), **_counts(store, b)})
        d = _obj(read(agency.MAX_JSON_BODY))
        if action == "run":
            # only the client fields are read: a bundle id, a slot number or branding in the body is ignored
            agency.submit(store, b, d, bool(d.get("confirm_rerun")))
            return _json(200, {"status": "accepted", **_counts(store, b)})
        if action == "brand":
            return _json(200, {"status": "saved", "brand": agency.save_brand(store, b, d)})
        if action == "rebrand":
            n = agency.rebrand(store, b, str(d.get("order_id", "")), d)
            return _json(200, {"status": "rebranded", "rebrands": n})
    except agency.NoReportsLeft as e:
        return _err(str(e), 409)
    except ValueError as e:                  # AgencyError and the size limit: plain messages, never internals
        return _err(str(e) if isinstance(e, agency.AgencyError) or str(e) == TOO_BIG else "Please send the form again.")
    except Exception as e:
        print("agency error:", type(e).__name__, file=sys.stderr)
        return _err("Something went wrong.", 500)
    return NOT_FOUND


def _counts(store, b):
    c = agency.counts(store, agency.get_bundle(store, b["bundle_id"]))
    return {"used": c["used"], "left": c["left"], "total": c["total"]}


def page(token, st):
    """The portal page. Every agency-supplied string is escaped."""
    rows = "".join(
        f"<tr><td>{r['n']}</td><td>{E(r['business'])}</td><td>{E(r['city'])}</td><td>{E(r['status'])}</td><td>"
        + (f"<a href='/r/{E(r['token'])}'>Open</a> · <a href='/r/{E(r['token'])}.pdf'>PDF</a>" if r["ready"] else "")
        + "</td></tr>" for r in st["reports"])
    br = st["brand"]
    niches = "".join(f"<option value='{E(k)}'>{E(agency_label(k))}</option>" for k in agency.NICHES)
    note = "This pack is closed: reports not yet started were returned." if st["frozen"] else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex,nofollow">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Your reports</title>
<link rel="stylesheet" href="/assets/style.css"></head><body><section><div class="wrap" style="max-width:860px">
<h1>Your client reports</h1><p class="small">{BASE_TEXT.format(n=st['total'])}</p><p><b>{st['left']}</b> of {st['total']} reports left. {E(note)}</p>
<h2>Brand</h2><form id="brand">
<label>Name <input name="name" maxlength="80" value="{E(br.get('name', ''))}"></label>
<label>Colour <input name="accent" maxlength="7" placeholder="#1D4ED8" value="{E(br.get('accent', ''))}"></label>
<label>Contact line <input name="contact_line" maxlength="120" value="{E(br.get('contact_line', ''))}"></label>
<button>Save brand</button></form>
<form id="logo"><label>Logo (PNG or JPEG, up to 300 KB) <input type="file" name="f" accept="image/png,image/jpeg"></label><button>Upload logo</button></form>
<p><a href="/agency/p/{E(token)}/preview?mode=branded" target="_blank">SAMPLE preview, branded</a> ·
<a href="/agency/p/{E(token)}/preview?mode=unbranded" target="_blank">SAMPLE preview, unbranded</a></p>
<h2>Run one report</h2><form id="run">
<label>Business <input name="business" maxlength="120" required></label>
<label>City <input name="city" placeholder="Austin, TX" required></label>
<label>Type <select name="niche">{niches}</select></label>
<label>Website <input name="website"></label>
<label>Prepared for <input name="prepared_for" maxlength="120"></label>
<label>Output <select name="mode"><option value="branded">Your brand</option><option value="unbranded">Unbranded</option></select></label>
<label><input type="checkbox" name="confirm_rerun"> Run again for a client done in the last 30 days</label>
<button>Run report</button></form>
<h2>Run a list (CSV, up to 25 rows: business, city, type, website)</h2>
<form id="bulk"><textarea name="csv" rows="5" style="width:100%"></textarea><button>Run list</button></form>
<p id="msg" role="status"></p>
<h2>Reports</h2><table class="sheet"><tr><th>#</th><th>Business</th><th>City</th><th>Status</th><th></th></tr>{rows}</table>
</div></section><script>
const T={json.dumps(token)};const msg=document.getElementById('msg');
async function post(a,body,raw){{const r=await fetch('/agency/p/'+T+'/'+a,{{method:'POST',body:raw?body:JSON.stringify(body)}});
const j=await r.json();msg.textContent=j.error||'Done.';if(r.ok)location.reload();}}
function fd(f){{const o={{}};new FormData(f).forEach((v,k)=>o[k]=v);return o;}}
for(const id of ['brand','run','bulk'])document.getElementById(id).onsubmit=e=>{{e.preventDefault();const o=fd(e.target);
if(o.confirm_rerun)o.confirm_rerun=true;post(id,o);}};
document.getElementById('logo').onsubmit=e=>{{e.preventDefault();const f=e.target.f.files[0];if(f)post('logo',f,true);}};
</script></body></html>"""


def agency_label(key):
    from aivis.niches import NICHES, niche_label
    return niche_label(NICHES[key].label)


BASE_TEXT = ("{n} automated AI Visibility reports for your agency's own client work. Each report is generated from one "
             "business's details (name, trade, city). Delivered as a PDF you can put under your own logo. No cash value; "
             "unused reports cannot be exchanged for money. We never contact your clients.")
BANNED_WORDS = ("lead generation", "prospect", "pitch", "outreach", "cold email", "credits", "wallet", "balance")


def bundle_page(raw):
    """agency.html (served only while AIVIS_AGENCY=1): the pricing section is rewritten to the pack prices read from the
    product map. A Buy button is drawn only for a pack in the on-sale registry (products.on_sale(): flag, product id and
    link), and it is always the same-site /go/<key> page, never the Polar URL itself."""
    text = raw.decode("utf-8")
    rows = []
    sold = {e["key"] for e in products.on_sale() if e["type"] == "agency_bundle"}
    for key, n in products.AGENCY_PAY_KEYS.items():
        price = products.AGENCY_BUNDLE_PRICES_USD[n]
        buy = f'<a class="btn" href="/go/{key}" rel="nofollow noopener">Buy</a>' if key in sold else ""
        rows.append(f'<tr><td>{n} report{"s" if n != 1 else ""}</td><td class="amt">${price:,}</td><td>{buy}</td></tr>')
    closed = "" if sold else " Checkout is not connected yet."
    section = ('<section id="pricing"><div class="wrap"><h2>Agency Report Packs</h2>'
               f'<p class="sub">{BASE_TEXT.format(n="1, 5, 10 or 25")} US clients only.</p>'
               '<table class="sheet"><tr><th>Pack</th><th>You pay</th><th></th></tr>' + "".join(rows) + "</table>"
               f'<p class="small" style="margin-top:12px">Each report is used when it starts and is returned if the run fails.{closed}'
               ' See the <a href="agency-terms.html">pack terms</a>.</p></div></section>')
    text = re.sub(r'<section id="pricing">.*?</section>', lambda m: section, text, count=1, flags=re.S)
    return text.encode("utf-8")


# The site's links and legal words for the packs, added at render time only while AIVIS_AGENCY=1 (render_page), so every
# page is byte-identical to the flag-off site when the switch is off.
_FOOTER = b'<a href="faq.html">All questions</a></p>'
_RESERVE_NAV = b'<div class="links"><a href="index.html#faq">FAQ</a>'
TERMS_OFF = (b"<p>The report we deliver is for you to use in your business. You may not resell, sublicense or redistribute "
             b"reports, or offer them as a standalone product to third parties.</p>")
TERMS_ON = (b"<p>The report we deliver is for you (or, if an agency ordered it, for that agency and its client) to use in your "
            b"business. If you bought an Agency Report Pack, you may deliver each report to the one client business it was made "
            b"for, under your own brand. You may not resell, sublicense or redistribute reports otherwise, or offer them as a "
            b"standalone product to third parties.</p>")
PRIVACY_ANCHOR = b"only as needed to provide the service or as the law requires."
PRIVACY_ON = b" We may also share a report with an agency that ordered it for you, if you are their client."


# refunds.html (CR-avc-walkthrough-fixes-2026-12-14 A1.1): one sentence for the packs, only for the packs in the on-sale registry
# (products.on_sale()), so the policy never names a pack that is not on sale. It goes after the scope paragraph.
REFUNDS_ANCHOR = b"<h2>If we don't deliver</h2>"


def _or_list(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " or " + items[-1]


def refunds_sentence():
    """The pack sentence of the refund policy, or "" when no pack is on sale: the Check's 5-business-day promise and its
    "no refund because an AI answer does not name you" rule, per pack, with each pack's size and price."""
    packs = sorted((e["reports"], e["price_usd"]) for e in products.on_sale() if e["type"] == "agency_bundle")
    if not packs:
        return ""
    sizes = _or_list([f"the {n}-report pack for ${p:,}" for n, p in packs])
    return (f"An Agency Report Pack ({sizes}) is covered the same way, per pack: if we do not deliver a report from your pack "
            "within <b>5 business days</b> after we have both your payment and that report's completed request (business "
            "name, city and type of business), you get a <b>full refund</b> of that pack, and we do not refund a pack solely "
            "because an AI assistant still does not name a client business in a delivered report.")


def refunds_page(raw):
    """refunds.html: the pack sentence as its own paragraph before "If we don't deliver" (nothing when no pack is on sale)."""
    text = refunds_sentence()
    if not text or REFUNDS_ANCHOR not in raw:
        return raw
    return raw.replace(REFUNDS_ANCHOR, b"<p>" + text.encode("utf-8") + b"</p>\n\n" + REFUNDS_ANCHOR, 1)


def links_page(raw):
    """AIVIS_AGENCY=1: "For agencies" in the footer (home, FAQ, other services) and the reserve page's nav, the pack sentence
    in the terms and in the refund policy (packs on sale only), the agency-sharing sentence in the privacy notice. Any other
    page is returned unchanged."""
    raw = raw.replace(_FOOTER, b'<a href="faq.html">All questions</a> \xc2\xb7 <a href="agency.html">For agencies</a></p>')
    raw = raw.replace(_RESERVE_NAV, b'<div class="links"><a href="agency.html">For agencies</a><a href="index.html#faq">FAQ</a>')
    raw = raw.replace(TERMS_OFF, TERMS_ON)
    raw = refunds_page(raw)
    return raw.replace(PRIVACY_ANCHOR + b"</p>", PRIVACY_ANCHOR + PRIVACY_ON + b"</p>", 1)
