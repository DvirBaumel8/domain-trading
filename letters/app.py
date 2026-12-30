"""Letters by mail. HTTP routes only.
    python3 app.py                 serve (demo unless LETTERS_LIVE=1)
    python3 app.py --tick          finish stuck orders and erase old details, once
    python3 app.py --tick-every 300    serve, and do that every 300 seconds (the server image)"""
import argparse, json, pathlib, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl

import _libpath  # noqa: F401
import opslog

import addresses
import config
import info
import letter
import look
import pages
import upload
import vendors
from service import Busy, Service
from store import Store

opslog.configure("letters")
HERE = pathlib.Path(__file__).parent
FONT, FORM_JS, CARD = ((HERE / name).read_bytes() for name in ("young-serif.woff2", "form.js", "card.png"))
MAX_BODY, MAX_UPLOAD, DRAIN = 20_000, 30_000_000, 60_000_000
_UPLOADS = threading.BoundedSemaphore(4)       # files held in memory at the same time; more wait outside
_ORDER = re.compile(r"/order/([A-Za-z0-9_-]{32})(/letter\.pdf|/record\.pdf|/again|/edit|/pay|/paid)?")


def build(cfg):
    if cfg.live:
        pay, printer = vendors.PayPal(cfg.paypal_id, cfg.paypal_secret, cfg.brand), vendors.Lob(cfg.lob_key)
    else:
        pay, printer = vendors.DemoPayments(), vendors.DemoPrinter()
        if all(cfg.sandbox):
            pay = vendors.PayPal(*cfg.sandbox, cfg.brand, api=vendors.PayPal.SANDBOX)
    mail = vendors.Resend(cfg.mail_key, cfg.brand, cfg.contact) if cfg.mail_key else vendors.DemoMail()
    return Service(cfg, Store(cfg.db), pay, printer, mail, addresses.census if cfg.address_check else None)


class Handler(BaseHTTPRequestHandler):
    svc = None
    timeout = 30
    server_version, sys_version = "letters", ""

    def log_message(self, *a):          # the request line holds the private order link
        pass

    def reply(self, status, body, kind="text/html; charset=utf-8", location="", keep=False):
        raw = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(raw))), ("Referrer-Policy", "no-referrer"),
                     ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"), ("Cache-Control", "public, max-age=3600" if keep else "no-store"),
                     ("Content-Security-Policy", "default-src 'none'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self'; script-src 'self'; connect-src 'self'; form-action 'self' https://www.paypal.com" + (" https://www.sandbox.paypal.com" if all(self.svc.cfg.sandbox) else "") + "; base-uri 'none'; frame-ancestors 'none'")):
            self.send_header(k, v)
        if location:
            self.send_header("Location", location)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)

    def go(self, location):
        self.reply(303, "", location=location)

    def say(self, status, title, text):
        self.reply(status, pages.message(self.svc.cfg, title, text))

    def handle_one(self, method):
        try:
            self.route(method, self.path.split("?", 1)[0])
        except Busy:
            self.say(503, "Too many letters right now", "Please try again in an hour. Nothing was charged.")
        except (vendors.Unclear, vendors.Refused) as e:
            opslog.log("payment_not_started", "error", reason=str(e))
            self.say(502, "The payment page did not open", "Nothing was charged. Please go back and try again in a minute.")
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            self.close_connection = True
        except Exception as e:
            opslog.log("request_failed", "error", kind=type(e).__name__)
            self.say(500, "Something went wrong", "Please try again in a minute.")

    def do_GET(self):
        self.handle_one("GET")

    do_HEAD = do_GET

    def do_POST(self):
        self.handle_one("POST")

    def upload(self):
        """(fields, files) or None. A file that is too big is still read to the end, so the browser can show our answer."""
        size, kind = self.headers.get("Content-Length", ""), self.headers.get("Content-Type", "")
        if not size.isdigit() or not kind.startswith("multipart/form-data") or int(size) > DRAIN:
            self.close_connection = True
            return None
        left = int(size)
        if left > MAX_UPLOAD:
            while left > 0 and (got := self.rfile.read(min(left, 65536))):
                left -= len(got)
            return None
        fields = upload.parts(kind, self.rfile.read(left))
        files = fields.pop("file", [])
        return {k: v[:MAX_BODY].decode("utf-8", "replace") for k, v in fields.items()}, files

    def with_file(self, use):
        """Few uploads at a time: `use(fields, files)` answers the customer."""
        if not _UPLOADS.acquire(timeout=20):
            self.close_connection = True
            raise Busy()
        try:
            got = self.upload()
            if got is None:
                return self.say(413, "That file is too big", "A PDF or a Word file can be up to 5 MB, and photos up to 30 MB together. Please go back and choose a smaller one.")
            return use(*got)
        finally:
            _UPLOADS.release()

    def form(self):
        size = self.headers.get("Content-Length", "")
        if not size.isdigit() or int(size) > MAX_BODY:
            self.close_connection = True
            return None
        return dict(parse_qsl(self.rfile.read(int(size)).decode("utf-8", "replace"), max_num_fields=40))

    def route(self, method, path):
        cfg, get = self.svc.cfg, method == "GET"
        simple = {"/": pages.home, "/cancel": pages.cancel, "/prices": info.prices, "/help": info.help_page, "/contact": info.contact_page, "/terms": info.terms, "/privacy": info.privacy}
        if get and path in simple:
            return self.reply(200, simple[path](cfg))
        if get and path == "/style.css":
            return self.reply(200, look.CSS, "text/css; charset=utf-8", keep=True)
        if get and path == "/form.js":
            return self.reply(200, FORM_JS, "text/javascript; charset=utf-8", keep=True)
        if get and (z := re.fullmatch(r"/zip/(\d{5})", path)):
            found = addresses.place(z[1])
            return self.reply(200 if found else 404, json.dumps(dict(zip(("city", "state"), found)) if found else {}), "application/json", keep=True)
        if get and path == "/icon.svg":
            return self.reply(200, look.ICON, "image/svg+xml", keep=True)
        if get and path == "/card.png":
            return self.reply(200, CARD, "image/png", keep=True)
        if get and path == "/young-serif.woff2":
            return self.reply(200, FONT, "font/woff2", keep=True)
        if get and path == "/health":
            return self.reply(200, json.dumps({"ok": True, "commit": cfg.commit, "attention": self.svc.attention()}), "application/json")
        if get and path == "/robots.txt":
            return self.reply(200, pages.robots(cfg), "text/plain; charset=utf-8")
        if get and path == "/sitemap.xml":
            return self.reply(200, pages.sitemap(cfg), "application/xml; charset=utf-8")
        if letter.PATHS.get(path) in letter.open_kinds(cfg):
            kind = letter.PATHS[path]
            if get:
                return self.reply(200, pages.form(cfg, kind, {}, {}))
            if not letter.takes_file(kind):
                return self.draft(kind, self.form(), None)
            return self.with_file(lambda fields, files: self.draft(kind, fields, files))
        m = _ORDER.fullmatch(path)
        order = self.svc.store.by_link(m[1]) if m else None
        if not order:
            return self.say(404, "We cannot find that page", "Unpaid letters are erased after about a day.")
        return self.order(get, order, m[2] or "")

    def draft(self, kind, raw, files):
        if raw is None:
            return self.say(413, "That is too long", "Please shorten your note.")
        link, values, errors = self.svc.draft(kind, raw, files)
        if errors:
            return self.reply(422, pages.form(self.svc.cfg, kind, {**values, "service": raw.get("service", "")}, errors))
        return self.go("/order/" + link)

    def order(self, get, order, part):
        here = "/order/" + order["link"]
        if get and not part:
            return self.reply(200, pages.order(self.svc.cfg, order, self.svc.late(order), self.svc.second(order)))
        if get and part == "/letter.pdf" and order["values"]:
            pdf = self.svc.pdf(order, preview=True)
            if not pdf:
                return self.say(404, "Your file was erased", "We erase a file a day after it is mailed. The order page keeps the rest.")
            return self.reply(200, pdf, "application/pdf")
        if get and part == "/record.pdf" and order["values"] and order["status"] == "mailed":
            return self.reply(200, self.svc.record(order), "application/pdf")
        if get and part == "/edit" and order["status"] == "draft":
            return self.reply(200, pages.form(self.svc.cfg, order["kind"], {**order["values"], "service": order["service"]}, {}))
        if not get and part == "/again":
            def ask(_, files):
                problem = self.svc.again(order, files)
                return self.reply(422, pages.order(self.svc.cfg, order, False, "open", problem)) if problem else self.go(here)
            return self.with_file(ask) if letter.takes_file(order["kind"]) and self.svc.second(order) == "open" else ask({}, None)
        if not get and part == "/pay":
            return self.go(self.svc.pay(order) or here)
        if get and part == "/paid":
            self.svc.paid(order)
        return self.go(here)


def keep_ticking(svc, seconds):
    while True:
        try:
            svc.tick()
        except Exception as e:
            opslog.log("tick_failed", "error", kind=type(e).__name__)
        time.sleep(seconds)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tick", action="store_true")
    p.add_argument("--tick-every", type=int, default=0)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8095)
    a = p.parse_args()
    svc = build(config.Config())
    if a.tick:
        opslog.log("tick_done", erased=svc.tick())
        return
    Handler.svc = svc
    if a.tick_every:
        threading.Thread(target=keep_ticking, args=(svc, a.tick_every), daemon=True).start()
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
