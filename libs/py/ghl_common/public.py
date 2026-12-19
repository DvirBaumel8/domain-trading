"""Public site files and pages shared by the GHL apps (CR-distribution-attribution-seo-basics Part B; CR-pass1-sweep G7, B4):
/robots.txt, /sitemap.xml, /llms.txt bodies, a small HTML 404 for browsers, and the browser test. Stdlib only.

Each function returns (status, body bytes, headers), like legal.serve; each app wraps it in its own response object."""
import html
from xml.sax.saxutils import escape as _xml

TEXT = "text/plain; charset=utf-8"
XML = "application/xml; charset=utf-8"
HTML = "text/html; charset=utf-8"
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"


def _headers(ctype, cache="public, max-age=3600"):
    return {"Content-Type": ctype, "Cache-Control": cache, "X-Content-Type-Options": "nosniff"}


def robots(base, disallow):
    """robots.txt: everything allowed except the `disallow` path prefixes; a Sitemap line on `base` (https://host)."""
    lines = ["User-agent: *", "Allow: /"] + [f"Disallow: {p}" for p in disallow] + ["", f"Sitemap: {base}/sitemap.xml", ""]
    return 200, "\n".join(lines).encode(), _headers(TEXT)


def sitemap(base, paths):
    """sitemap.xml listing `base` + each path (public HTML pages only; the caller's tests prove each is a 200 page)."""
    urls = "".join(f"<url><loc>{_xml(base + p)}</loc></url>" for p in paths)
    body = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    return 200, body.encode(), _headers(XML)


def llms(name, summary, base, links):
    """llms.txt (llmstxt.org shape): '# name', '> summary', then a Pages list of (title, path, note)."""
    items = "\n".join(f"- [{t}]({base}{p}): {n}" for t, p, n in links)
    return 200, f"# {name}\n\n> {summary}\n\n## Pages\n\n{items}\n".encode(), _headers(TEXT)


def wants_html(headers):
    """True when the client asks for HTML first (a browser). API clients and tools keep the JSON error."""
    accept = ((headers.get("Accept") if headers else None) or "").lower()
    return "text/html" in accept


def not_found(product, home="/", home_label="Go to the home page"):
    """A small static HTML 404: no request data echoed, noindex."""
    p = html.escape(product)
    body = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex"><title>Page not found - {p}</title>'
            '<style>body{font-family:system-ui,sans-serif;margin:0;background:#f6f7f9;color:#1d2330;line-height:1.5}'
            'main{max-width:560px;margin:0 auto;padding:24px}h1{font-size:24px}</style></head><body><main>'
            f'<h1>Page not found</h1><p>This link does not work any more, or it was typed wrong.</p>'
            f'<p><a href="{html.escape(home)}">{html.escape(home_label)}</a></p></main></body></html>')
    h = _headers(HTML, "no-store")
    h["Content-Security-Policy"] = CSP
    return 404, body.encode(), h
