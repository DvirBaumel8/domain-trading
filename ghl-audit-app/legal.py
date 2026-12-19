"""Public pages: /privacy, /terms, /support and /oauth/success from static/, with {{SUPPORT_EMAIL}} filled with the public company
address (ghl_common.legal.SUPPORT_EMAIL, CR-pass2 H9), / -> 302 /support, and the site files /robots.txt, /sitemap.xml, /llms.txt
(CR-distribution-attribution-seo-basics Part B; bodies from ghl_common.public). Stdlib only."""
import os

import _libpath  # noqa: F401
from ghl_common import legal as _legal, public as _public

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
PAGES = _legal.PAGES
CSP = _legal.CSP
SUPPORT_EMAIL = _legal.SUPPORT_EMAIL
PRODUCT = "AI Visibility Prospect Audit"
# Non-public route prefixes (CR Part B2).
DISALLOW = ("/oauth/", "/setup/", "/f/", "/r/", "/action/", "/cron/", "/trigger/", "/usage/", "/webhooks/", "/api/", "/health")
# Public pages that answer 200 HTML (/ is a 302, so it is not listed; tests/test_site.py proves each one).
SITEMAP = ("/support", "/privacy", "/terms")
LLMS_SUMMARY = ("AI Visibility Prospect Audit is an app a company installs in its CRM account to run a one-time AI visibility "
                "check for a prospect or a new lead, from a form on its own page or from a workflow. It asks two AI assistants "
                "(Gemini and Claude) a few questions a customer might ask about that kind of business in that city, and reports "
                "whether the business was named and who was named instead, with a score and a report link saved to the contact. "
                "AI answers vary; a check is a snapshot, not a guarantee. Each completed check is charged; a failed check is not.")
LLMS_LINKS = (("Support", "/support", "how to get help and common questions"),
              ("Privacy policy", "/privacy", "what is stored, who receives data, your rights"),
              ("Terms of service", "/terms", "pricing per check, limits, liability"))


def serve(parts):
    """-> (status, body bytes, headers) for [] or [one of PAGES]."""
    return _legal.serve(parts, DIR, None, PAGES, email=SUPPORT_EMAIL)


def installed():
    """GET /oauth/success (where install.callback sends a location install when no setup secret is set): static, noindex,
    reads no query string (CR-pass1-sweep B2 = CR-pass2 G2)."""
    return _legal.serve(["installed"], DIR, None, ("installed",), email=SUPPORT_EMAIL)


def robots(base):
    return _public.robots(base, DISALLOW)


def sitemap(base):
    return _public.sitemap(base, SITEMAP)


def llms(base):
    return _public.llms(PRODUCT, LLMS_SUMMARY, base, LLMS_LINKS)


def not_found():
    return _public.not_found(PRODUCT, home="/support", home_label="Go to Support")
