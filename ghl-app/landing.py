"""The public site around the app: GET / (landing page), /favicon.ico, /robots.txt, /sitemap.xml, /llms.txt.

CR-pass2-customer-eye-fixes R1/R2 (landing at /, favicon) and CR-distribution-attribution-seo-basics Part B (robots, sitemap,
llms.txt). Static, no data, no login, no query string read; renders without the publisher settings. Wording rule as in
legal.py (no platform words). Price, picture and install button only with offer(). Engines come from tiers.listed_engines(), so Perplexity is named only while it
can run (CR-pass2 G1; CR-ghl-app1-landing-dynamic-engines). Bodies of the text files come from
ghl_common.public."""
import html
import os
from urllib.parse import urlsplit

import config
import legal
import page
import tiers
from ghl_common import public

# Non-public route prefixes (CR Part B2), plus /store/ (an unbuilt placeholder route).
DISALLOW = ("/oauth/", "/page", "/api/", "/webhooks/", "/cron/", "/store/", "/health")
# Public pages that answer 200 HTML (tests/test_landing.py proves each one).
SITEMAP = ("/", "/support", "/privacy", "/terms")
CSP = "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'"
LOGO = "/page/static/logo-64.png"
SHOT_HEIGHT = 1872      # static/sample.png, 1608 wide: tools/render_sample.py, the Pro sample above "Edit prompts"


def engines():
    """The engines in words, e.g. "ChatGPT, Gemini and Claude" (same source as /terms and /privacy)."""
    return tiers.words(tiers.listed_engines())


def description():
    return (f"{legal.APP_NAME} checks whether {engines()} name your business when customers ask "
            "for a local recommendation, and shows who they name instead.")


def plans():
    """The plan line from the same settings the app applies (tiers, GHL_TRIAL_MAX_LOCATIONS). No price, no billing unit."""
    free = tiers.entitlements("free")
    n, w, locs = free["max_prompts"], free["every_weeks"], free["max_locations_per_agency"]
    return (f"Free: {locs} business account{'' if locs == 1 else 's'} per company, ChatGPT and Gemini, "
            f"{n} question{'' if n == 1 else 's'}, checked every {w} week{'' if w == 1 else 's'}. "
            f"Pro: {tiers.words([x for x in tiers.listed_engines() if x not in tiers.FREE_ENGINES])} added, up to {tiers.MAX_PROMPTS} questions, checked weekly. "
            f"{tiers.TRIAL_DAYS}-day Pro trial for up to {legal._accounts()} per company.")


def offer():
    """(install link, price text) once the app is public: both GHL_LISTING_URL (https) and GHL_PRO_PRICE_USD (above 0) are set.
    Otherwise None, and the page is the one without a price, picture or button (the state during the Marketplace review)."""
    url, raw = (os.environ.get("GHL_LISTING_URL") or "").strip(), (os.environ.get("GHL_PRO_PRICE_USD") or "").strip()
    try:
        parts, price = urlsplit(url), float(raw)
    except ValueError:
        return None
    if parts.scheme != "https" or not parts.hostname or not 0 < price < 10000:
        return None
    return url, f"${price:.0f}" if price == int(price) else f"${price:.2f}"


BULLETS = ("Results for each AI assistant: named or not, position, competitors, cited sources",
           "Mention-rate trend over time",
           "Edit the questions you track",
           "Runs inside your CRM account, with read-only access to business details")


def home(req):
    e = html.escape
    items = "".join(f"<li>{e(b)}</li>" for b in BULLETS)
    o = offer()
    button = f'<p><a class="btn" href="{e(o[0])}" rel="noopener">Install the app</a></p>' if o else ""
    price = f'<p class="big">{o[1]}</p><p>Pro, per business account per month.</p>' if o else ""
    picture = ('<section class="panel"><h2>What you see</h2><img class="shot" src="/page/static/sample.png" width="1608" '
               f'height="{SHOT_HEIGHT}" alt="Mention rate for each AI assistant, the trend, and the result of each question">'
               '<p class="muted small">Sample with a made-up business and made-up numbers.</p></section>') if o else ""
    body = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{legal.APP_NAME}: is your business named by AI assistants?</title>'
            f'<meta name="description" content="{e(description())}">'
            f'<link rel="canonical" href="{config.SITE_URL}/">'
            f'<link rel="icon" href="/favicon.ico">'
            f'<link rel="stylesheet" href="/page/static/page.css"></head><body><main>'
            f'<header class="top"><img class="logo" src="{LOGO}" width="40" height="40" alt="">'
            f'<div><p class="product">{legal.APP_NAME}</p>'
            f'<h1>See whether {e(engines())} recommend your business.</h1></div></header>'
            f'<section class="panel"><p>{legal.APP_NAME} asks the AI assistants your customers use the questions they '
            f'actually ask, like &quot;best plumber in Austin&quot;, and shows if you were named, where you ranked, and '
            f'which competitors were named instead.</p><ul>{items}</ul>{button}</section>{picture}'
            f'<section class="panel"><h2>Plans</h2>{price}<p>{e(plans())}</p>{button}</section>'
            f'<p>Questions? See <a href="/support">Support</a>.</p>'
            f'<hr><p class="muted small">{legal.DISCLAIMER}</p>'
            f'<p class="small"><a href="/privacy">Privacy</a> | <a href="/terms">Terms</a> | '
            f'<a href="/support">Support</a></p></main></body></html>')
    h = page.Html(body)
    h.headers["Content-Security-Policy"] = CSP
    h.headers["Cache-Control"] = "public, max-age=300"
    return 200, h


def _wrap(result):
    status, body, headers = result
    h = page.Html(body, headers.pop("Content-Type"))
    h.headers.update(headers)
    return status, h


def favicon(req):
    with open(f"{page.STATIC}/logo-64.png", "rb") as f:
        h = page.Html(f.read(), "image/png")
    h.headers["Cache-Control"] = "public, max-age=86400"
    return 200, h


def robots(req):
    return _wrap(public.robots(config.SITE_URL, DISALLOW))


def sitemap(req):
    return _wrap(public.sitemap(config.SITE_URL, SITEMAP))


def llms_summary():
    """The /llms.txt summary; engines from tiers.listed_engines(), like / and /terms."""
    pro = tiers.words([x for x in tiers.listed_engines() if x not in tiers.FREE_ENGINES])
    return (f"{legal.APP_NAME} is an app that runs inside a CRM account. It asks AI assistants "
            f"({tiers.words(tiers.FREE_ENGINES)}; {pro} on the Pro plan) the local questions customers ask, such as "
            "\"best plumber in Austin\", and shows whether the business was named, at which position, which competitors "
            "were named instead and which sources were cited. AI answers change over time; results are a sample, not a "
            "guarantee. It has a Free plan and a Pro plan with a 14-day trial.")


LLMS_LINKS = (("Home", "/", "what the app does and its plans"),
              ("Support", "/support", "how to get help and common questions"),
              ("Privacy policy", "/privacy", "what is stored, who receives data, deletion"),
              ("Terms of service", "/terms", "plans, trial, cancelling, liability"))


def llms(req):
    return _wrap(public.llms(legal.APP_NAME, llms_summary(), config.SITE_URL, LLMS_LINKS))


def register(routes):
    routes[("GET", "/")] = home
    routes[("GET", "/favicon.ico")] = favicon
    routes[("GET", "/robots.txt")] = robots
    routes[("GET", "/sitemap.xml")] = sitemap
    routes[("GET", "/llms.txt")] = llms
