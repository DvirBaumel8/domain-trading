"""Public pages for the Marketplace listing: GET /privacy, /terms, /support (static HTML, no data, no login).

Same Html response and security headers as page.py, minus frame-ancestors (these pages are normal web pages).
Facts on the privacy page mirror store.py (schema, KEEP_RUNS, delete_location), runs.py (engines called) and
oauth.py (UNINSTALL webhook). Change them together. Wording rule: no internal words, see listing/LISTING.md."""
import html

import config
import page
import tiers
APP_NAME = "AI Visibility Tracker"
DISCLAIMER = "This app is not affiliated with or endorsed by OpenAI, Google, Anthropic or Perplexity."
UPDATED = "19 December 2026"


def _shell(title, body, publisher):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)} - {APP_NAME}</title>'
            f'<link rel="stylesheet" href="/page/static/page.css"></head><body><main>'
            f'<h1>{html.escape(title)}</h1><p class="muted small">{APP_NAME}, published by {html.escape(publisher)}. '
            f'Last updated {UPDATED}.</p>{body}'
            f'<hr><p class="muted small">{DISCLAIMER}</p>'
            f'<p class="small"><a href="/privacy">Privacy</a> | <a href="/terms">Terms</a> | '
            f'<a href="/support">Support</a></p></main></body></html>')


def _identity():
    """(publisher, email_html) HTML-escaped, or None when not configured (never a placeholder)."""
    c = config.get()
    if not config.legal_usable(c["GHL_PUBLISHER_NAME"], config.SUPPORT_EMAIL):
        return None
    e = html.escape(config.SUPPORT_EMAIL)
    return html.escape(c["GHL_PUBLISHER_NAME"]), f'<b><a href="mailto:{e}">{e}</a></b>'


def _html(title, body):
    ident = _identity()
    if ident is None:
        h = page.Html("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Unavailable</title></head>"
                      "<body><main><h1>Temporarily unavailable</h1><p>This page is not available yet.</p></main></body></html>")
        h.headers["Content-Security-Policy"] = "default-src 'none'; base-uri 'none'; form-action 'none'"
        h.headers["Cache-Control"] = "no-store"
        return 503, h
    publisher, email = ident
    body = (body.replace("{APP_NAME}", APP_NAME).replace("{publisher}", publisher).replace("{email}", email)
            .replace("{trial_cap}", html.escape(trial_cap())).replace("{trial_accounts}", html.escape(_accounts()))
            .replace("{pro_engines}", html.escape(tiers.words(tiers.listed_engines())))
            .replace("{providers}", html.escape(providers())).replace("{after_install}", after_install()))
    h = page.Html(_shell(title, body, publisher))
    h.headers["Content-Security-Policy"] = ("default-src 'none'; style-src 'self'; img-src 'self' data:; "
                                            "base-uri 'none'; form-action 'none'")
    h.headers["Cache-Control"] = "public, max-age=300"
    return 200, h


PRIVACY = """
<h2>What this app does</h2>
<p>{APP_NAME} asks AI answer engines the questions your customers might ask, and shows whether your business is
named in the answers. It works inside your CRM account and is installed per business account.</p>

<h2>What we store</h2>
<ul>
<li>Business details read from your CRM account: business name, website, category and city.</li>
<li>Your prompts: the questions you save in the app. If you save none, default questions are built from your
category and city and are not stored.</li>
<li>Results of each run: short answer excerpts (at most 300 characters), whether and where your business was
mentioned, competitor names found in the answer, and source links.</li>
<li>Run records and spend: which engine ran, when, its status and its cost in US dollars.</li>
<li>Install data: the identifiers the platform gives us for your business account and company, the granted
access scope, the plan (free, pro or trial) and the install date.</li>
<li>Install access tokens (access and refresh), stored encrypted with a key kept only as a server secret.</li>
</ul>
<p>We do not store payment card details (billing runs through the platform you subscribed on), your contacts, conversations,
calendars or opportunities, and we do not request access to them.</p>

<h2>Who receives data</h2>
<p>To run a check we send each prompt (and the city of the business, to localise the search) to the AI engines
that are switched on: {providers}. Which of them run depends on your plan. They return the answer, which we read to
find mentions. Your business name is used on our side to find mentions and is not part of the default prompts;
do not put personal data into your own prompts. These providers handle prompts under their own terms. We also
call the platform's API to read your business details and to keep the install valid. We do not sell data and we
use no advertising or tracking cookies.</p>

<h2>How long we keep it</h2>
<ul>
<li>Run results: the latest 12 runs per engine for each business account are kept; older ones are deleted
automatically when a new run is saved.</li>
<li>Everything else stays while the app is installed.</li>
</ul>

<h2>Uninstall and deletion</h2>
<p>When you uninstall the app, the platform sends us an uninstall notice. We then delete the stored tokens, business
details, prompts and run results (answer excerpts, mentions, competitors, sources) and run records for that
business account. Cost figures are kept without any link to your business account, for our own accounting.
Billing is handled by the platform you subscribed on and is cancelled separately where you subscribed. To ask for deletion in another case, write
to {email}.</p>

<h2>Security</h2>
<p>Pages and API calls use HTTPS. Tokens and keys are never shown in the app or written to logs. The app page
only opens inside your CRM account and checks the identity the platform passes to it.</p>

<h2>Contact</h2>
<p>Questions about privacy: {email}. We answer within 24 hours.</p>
"""

TERMS = """
<h2>Using the app</h2>
<p>By installing {APP_NAME} you agree to these terms on behalf of your company. The app is provided by
{publisher} ("we").</p>

<h2>Your responsibilities</h2>
<ul>
<li>You have the right to install the app for the business account and to enter the business details and
prompts you use.</li>
<li>You keep your CRM account secure and you are responsible for activity in it.</li>
<li>You check the results before relying on them. AI answers change over time and may be incomplete or
wrong.</li>
</ul>

<h2>Acceptable use</h2>
<ul>
<li>No unlawful, deceptive or abusive prompts, and no personal data in prompts.</li>
<li>No attempts to bypass the run limits, to overload the service or to access other customers' data.</li>
<li>No reselling of the service without our written agreement.</li>
</ul>
<p>We may suspend access that breaks these rules.</p>

<h2>Subscription and cancellation</h2>
<p>The app has a Free plan (one business account per company, ChatGPT and Gemini, a few prompts, checked every 2
weeks) and a Pro plan ({pro_engines}, up to 10 prompts, checked weekly).</p>
<p>Every new install gets a 14-day trial of Pro features, for up to {trial_accounts} per company. When the trial ends,
the account moves to the Free plan unless Pro is chosen. You are not charged unless Pro is chosen. {trial_cap}</p>
<p>The Pro price is shown where you subscribe. Plans are billed per business account, through the platform you installed the app from.
To stop Pro, change this app's plan in your account's app settings. Uninstalling removes the app and deletes stored data,
but does not by itself stop a subscription charge made by the platform. See the <a href="/privacy">privacy page</a> for
what happens to your data.</p>

<h2>Intellectual property</h2>
<p>The app, its design and its code belong to {publisher}. Your business details and prompts remain yours, and
you give us the right to process them only to provide the service. Names of other companies belong to their
owners and are used only to describe facts.</p>

<h2>Liability</h2>
<p>The app is provided "as is". We do not promise any ranking, traffic or sales result. To the extent the law
allows, we are not liable for indirect or lost-profit damages, and our total liability is limited to the
fees you paid for the app in the 3 months before the claim. Nothing here limits liability that cannot be
limited by law.</p>

<h2>Billing and refunds</h2>
<p>Payments for the app are handled by the platform you subscribed on. For a billing question or refund request, email {email}.</p>

<h2>Changes and contact</h2>
<p>We may update these terms and will change the date above. Questions: {email}.</p>
"""

SUPPORT = """
<h2>Get help</h2>
<p>Email {email}. The publisher, {publisher}, answers every message, and the first
response comes within 24 hours.</p>
<p>Please include your business name and what you saw on the screen. Never send passwords or access keys.</p>

<h2>Common questions</h2>
<ul>
<li><b>Setup:</b> install the app from the marketplace, open it from your business account menu,
check your prompts and press Run now.</li>
<li><b>How often does it run?</b> Pro: weekly. Free: every 2 weeks. {after_install} Run now is available once per day (UTC)
while usage is within limits.</li>
<li><b>What happens after the 14-day trial?</b> On day 15 the account moves to the Free plan unless Pro is chosen.</li>
<li><b>Uninstall:</b> remove the app from your CRM account. Access is removed and your stored data is deleted; see the
<a href="/privacy">privacy page</a>. Billing is cancelled separately where you subscribed.</li>
</ul>
"""


def privacy(req):
    return _html("Privacy policy", PRIVACY)


def terms(req):
    return _html("Terms of service", TERMS)


def support(req):
    return _html("Support", SUPPORT)


INSTALLED = """
<p class="business">If you just installed {APP_NAME}, it is now in your CRM account.</p>
<p>If you installed it for several business accounts at once, it is in each of them.</p>
<section class="panel"><h2>Next steps</h2><ol>
<li>Open the app from the menu of your business account. The app page opens inside your CRM account.</li>
<li>Review the business name and city shown at the top of the app page.</li>
<li>Check the questions the app tracks. You can edit them (one per line, up to your plan's limit) and press
<b>Save prompts</b>. If the list is empty, add at least one question and save it.</li>
{run_steps}
</ol></section>
<p class="muted">Every new install gets a 14-day trial of Pro features, then moves to the Free plan unless Pro is
chosen. {trial_cap}</p>
<p>You can close this window now. Questions? See <a href="/support">Support</a>.</p>
"""


RUN_STEPS_ON = """<li>The first check runs automatically soon after install; its results then appear on the app page.</li>
<li>Press <b>Run now</b> to start another check. Run now is available once per day (UTC) while usage is within limits.
Checks also run on a schedule: weekly on Pro and during the trial, every 2 weeks on Free.</li>"""

RUN_STEPS_PAUSED = """<li>Checks are paused right now, so no check runs yet and Run now does nothing. Once checks resume, the
first check runs automatically and its results appear on the app page.</li>"""


def after_install():
    """The /support line on the first check: it follows GHL_APP_ENABLED like run_steps(), so no public page promises a check that cannot run."""
    if config.get()["GHL_APP_ENABLED"]:
        return "Plus once right after install."
    return "Checks are paused right now, so no check runs yet; once they resume, the first check runs automatically."


def providers():
    """The AI providers named on the privacy page: Perplexity only while it can run (tiers.listed_engines)."""
    names = {"openai": "OpenAI (ChatGPT)", "gemini": "Google (Gemini)", "anthropic": "Anthropic (Claude)", "perplexity": "Perplexity"}
    return tiers.join([names[e] for e in tiers.listed_engines()])


def run_steps():
    """Steps 4-5 follow GHL_APP_ENABLED (runs.run_now and the scheduler obey it), so the page never promises a check that cannot run."""
    return RUN_STEPS_ON if config.get()["GHL_APP_ENABLED"] else RUN_STEPS_PAUSED


def _accounts():
    n = config.get()["GHL_TRIAL_MAX_LOCATIONS"]
    return "1 business account" if n == 1 else f"{n} business accounts"


def trial_cap():
    """The trial's per-company limit in words, from GHL_TRIAL_MAX_LOCATIONS (runs._trial_allowed applies it). LISTING.md states the default."""
    n = config.get()["GHL_TRIAL_MAX_LOCATIONS"]
    accounts = _accounts()
    first = "the first one installed" if n == 1 else f"the first {n} installed"
    return (f"The trial covers up to {accounts} per company ({first}). "
            "Further business accounts in the same company do not get the trial.")


def _static_page(title, h1, body):
    """A static page in the install flow (no data, no query string, noindex, not cached)."""
    h = page.Html(f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
                  f'<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">'
                  f'<title>{title} - {APP_NAME}</title>'
                  f'<link rel="stylesheet" href="/page/static/page.css"></head><body><main>'
                  f'<h1>{h1}</h1>{body}'
                  f'<hr><p class="muted small">{DISCLAIMER}</p>'
                  f'<p class="small"><a href="/privacy">Privacy</a> | <a href="/terms">Terms</a> | '
                  f'<a href="/support">Support</a></p></main></body></html>')
    h.headers["Content-Security-Policy"] = ("default-src 'none'; style-src 'self'; img-src 'self' data:; "
                                            "base-uri 'none'; form-action 'none'")
    h.headers["Cache-Control"] = "no-store"
    return h


def installed():
    """The page shown after install (GET /oauth/success): static, reads no query string, no data, no login.
    Facts mirror page.py (Save prompts, Run now, RUN_MESSAGES), runs.py and tiers.py (first run, cadence, kill switch) and
    listing/LISTING.md (trial). It renders without the publisher settings, so an install never ends on an error."""
    body = (INSTALLED.replace("{APP_NAME}", APP_NAME).replace("{trial_cap}", html.escape(trial_cap()))
            .replace("{run_steps}", run_steps()))
    return 200, _static_page("Installed", "Getting started", body)


# Install errors shown in the installer's browser (CR-pass1-sweep G4). Nothing from the request is echoed.
INSTALL_ERRORS = {
    "missing_code": "The install link was incomplete. Please start the install again.",
    "not_configured": "Installs are not open right now. Please try again later.",
    "bad_user_type": "This kind of install is not supported. Please install the app into a business account.",
    "oauth_failed": "The platform did not confirm the install. Please start the install again.",
}


def install_error(code):
    """The HTML page for an install error code (an unknown code gets the generic oauth_failed text)."""
    msg = html.escape(INSTALL_ERRORS.get(code, INSTALL_ERRORS["oauth_failed"]))
    return _static_page("Install did not finish", "The install did not finish",
                        f'<p>{msg}</p><p>If it happens again, see <a href="/support">Support</a>.</p>')


def register(routes):
    routes[("GET", "/privacy")] = privacy
    routes[("GET", "/terms")] = terms
    routes[("GET", "/support")] = support
