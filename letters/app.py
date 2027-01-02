"""Letters by mail. HTTP routes only.
    python3 app.py                 serve (demo unless LETTERS_LIVE=1)
    python3 app.py --tick          finish stuck orders and erase old details, once
    python3 app.py --tick-every 300    serve, and do that every 300 seconds (the server image)"""
import argparse, collections, contextlib, json, os, pathlib, re, resource, shutil, signal, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl

import _libpath  # noqa: F401
import opslog

import addresses
import agents
import articles
import compare
import config
import info
import guides
import insight
import journey
import letter
import limits
import look
import mcp
import pages
import policies
import posts
import stats
import upload
import vendors
from service import Busy, Service
from store import Store

opslog.configure("letters")
HERE = pathlib.Path(__file__).parent
FONT, FORM_JS, DRIVE_JS, SEEN_JS, AGENT_JS, REPLAY_JS, CARD = ((HERE / name).read_bytes() for name in ("young-serif.woff2", "form.js", "drive.js", "seen.js", "agent.js", "replay.js", "card.png"))
MOVED = {"/faq": "/help"}
SIMPLE = {"/": pages.home, "/cancel": pages.cancel, "/cancel-policies": policies.show, compare.PATH: compare.show, "/prices": info.prices, "/certified-mail": info.certified, "/help": info.help_page, "/contact": info.contact_page, "/terms": info.terms, "/privacy": info.privacy, "/assistants": agents.people, **{path: show for path, (_, show) in articles.ARTICLES.items()}}
# For assistants: how to reach us, in each form one may look for.
FOUND = {"/.well-known/mcp.json": agents.manifest, "/.well-known/poppy.json": agents.poppy, "/.well-known/ai-catalog.json": agents.catalog, "/mcp/server-card": agents.card, "/agent/tasks": agents.tasks, "/openapi.json": agents.openapi}
MAX_BODY, MAX_UPLOAD, DRAIN = 20_000, 30_000_000, 60_000_000
_UPLOADS = threading.BoundedSemaphore(12)      # files coming in at the same time; more wait outside
_OPENING = threading.BoundedSemaphore(3)       # files being opened and checked at the same time
_TOOK = collections.deque(maxlen=500)          # milliseconds our own work took for the last pages
_FACTS = {"paypal_dollars": "not asked yet"}     # asked once, when the service starts
SLOWEST, PATIENCE = 16_000, 20                 # bytes a second after the first seconds: who sends slower holds a place that others need
# What the upload page may also load, for "Choose from Google Drive" and only there: Google's sign-in, its file window, and the file itself.
_DRIVE = (" https://ssl.gstatic.com; script-src 'self' https://accounts.google.com/gsi/client https://apis.google.com; connect-src 'self' https://accounts.google.com/gsi/ https://www.googleapis.com https://oauth2.googleapis.com/revoke"
          "; frame-src https://accounts.google.com/gsi/ https://docs.google.com https://content.googleapis.com")
_ORDER = re.compile(r"/order/([A-Za-z0-9_-]{32})(/letter\.pdf|/record\.pdf|/again|/edit|/pay|/paid|/also|/without)?")


def build(cfg):
    if cfg.live:
        pay, printer = vendors.PayPal(cfg.paypal_id, cfg.paypal_secret, cfg.brand), vendors.Lob(cfg.lob_key)
    else:
        pay, printer = vendors.DemoPayments(), vendors.DemoPrinter()
        if all(cfg.sandbox):
            pay = vendors.PayPal(*cfg.sandbox, cfg.brand, api=vendors.PayPal.SANDBOX)
    mail = vendors.Resend(cfg.mail_key, cfg.brand, cfg.contact) if cfg.mail_key else vendors.DemoMail()
    return Service(cfg, Store(cfg.db), pay, printer, mail, addresses.census if cfg.address_check else None)


def watch(cfg):
    return insight.Insight(cfg.insight_db, [*SIMPLE, *guides.SUBJECTS, *letter.PATHS], [*letter.FIELDS, "service", "file"], config.SERVICES)


def room(cfg):
    """How full and how slow we are, for the weekly check (`scripts/weekly-check.ts`). Sizes only: `/health` is public."""
    def size(path):
        return round(sum(os.path.getsize(path + end) for end in ("", "-wal") if os.path.exists(path + end)) / 1e6, 1)
    disk, took = shutil.disk_usage(os.path.dirname(cfg.db) or "."), sorted(_TOOK)
    return {"disk_free_gb": round(disk.free / 1e9, 1), "disk_used_percent": round(100 * disk.used / disk.total), "orders_mb": size(cfg.db), "visits_mb": size(cfg.insight_db),
            "memory_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1000), "slow_page_ms": round(took[len(took) * 95 // 100]) if took else 0}


class Handler(BaseHTTPRequestHandler):
    svc = seen = views = None
    limits = limits.Limits()
    timeout = 30
    server_version, sys_version = "letters", ""

    def log_message(self, *a):          # the request line holds the private order link
        pass

    def reply(self, status, body, kind="text/html; charset=utf-8", location="", keep=False, ask=False, public=False, frames=False, anywhere=False, drive=False):
        raw = body if isinstance(body, bytes) else body.encode()
        self.send_response(status)
        if self.svc.cfg.base_url.startswith("https://"):
            self.send_header("Strict-Transport-Security", "max-age=31536000")
        for k, v in (("Content-Type", kind), ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"), ("Cross-Origin-Opener-Policy", "same-origin-allow-popups" if drive else "same-origin"), ("Content-Length", str(len(raw))), ("Referrer-Policy", "strict-origin-when-cross-origin" if drive else "no-referrer"),
                     ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "SAMEORIGIN" if public else "DENY"), ("Cache-Control", "public, max-age=3600" if keep else "no-cache" if public else "no-store"),
                     ("Content-Security-Policy", "default-src 'none'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' blob:" + (_DRIVE if drive else "; script-src 'self'; connect-src 'self'") + "; form-action 'self' https://www.paypal.com" + (" https://www.sandbox.paypal.com" if all(self.svc.cfg.sandbox) else "") + "; base-uri 'none'; frame-ancestors " + ("'self'" if public else "'none'") + ("; frame-src 'self'" if frames else ""))):
            self.send_header(k, v)
        if anywhere:         # what we publish for assistants may be read from any page; it holds nothing private
            self.send_header("Access-Control-Allow-Origin", "*")
        if location:
            self.send_header("Location", location)
        if ask:
            self.send_header("WWW-Authenticate", 'Basic realm="Numbers", charset="UTF-8"')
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
        start = time.perf_counter()
        self.handle_one("GET")
        _TOOK.append((time.perf_counter() - start) * 1000)
        try:
            if self.seen:
                self.seen.read(self.path.partition("?")[0], *self.who())
        except Exception as e:
            opslog.log("count_failed", "warning", kind=type(e).__name__)

    do_HEAD = do_GET

    def do_POST(self):
        if self.headers.get("Sec-Fetch-Site") == "cross-site":       # a form on another site; PayPal comes back by GET
            self.close_connection = True
            return self.reply(403, "")
        self.handle_one("POST")

    def body(self, size, keep=True):
        """The body, or b'' when it is only thrown away. A sender that drips is cut off."""
        parts, got, start = [], 0, time.monotonic()
        while got < size and (piece := self.rfile.read1(min(size - got, 65536))):
            got += len(piece)
            if keep:
                parts.append(piece)
            took = time.monotonic() - start
            if took > PATIENCE and got < took * SLOWEST:
                raise TimeoutError
        return b"".join(parts)

    def upload(self):
        """(fields, files) or None. A file that is too big is still read to the end, so the browser can show our answer."""
        size, kind = self.headers.get("Content-Length", ""), self.headers.get("Content-Type", "")
        if not size.isdigit() or not kind.startswith("multipart/form-data") or int(size) > DRAIN:
            self.close_connection = True
            return None
        left = int(size)
        if left > MAX_UPLOAD:
            self.body(left, keep=False)
            return None
        fields = upload.parts(kind, self.body(left))
        files = fields.pop("file", [])
        return {k: v[:MAX_BODY].decode("utf-8", "replace") for k, v in fields.items()}, files

    def with_file(self, use):
        """Few uploads at a time, and few of one address: `use(fields, files)` answers the customer."""
        address = self.who()[0]
        with self.limits.one_of(address) as free:
            if not free or not self.limits.ok("upload", address, limits.UPLOADS) or not _UPLOADS.acquire(timeout=20):
                self.close_connection = True
                raise Busy()
            try:
                got = self.upload()
            finally:
                _UPLOADS.release()
            if got is None:
                return self.say(413, "That file is too big", "A PDF or a Word file can be up to 5 MB, and photos up to 30 MB together. Please go back and choose a smaller one.")
            with _OPENING:
                return use(*got)

    def form(self):
        size = self.headers.get("Content-Length", "")
        if not size.isdigit() or int(size) > MAX_BODY:
            self.close_connection = True
            return None
        try:
            return dict(parse_qsl(self.body(int(size)).decode("utf-8", "replace"), max_num_fields=60))
        except ValueError:          # more fields than any form of ours has
            return None

    def route(self, method, path):
        cfg, get = self.svc.cfg, method == "GET"
        if get and path in SIMPLE:
            return self.reply(200, SIMPLE[path](cfg), public=True)
        if path == "/contact":
            return self.message()
        if get and path == "/contact/sent":
            return self.say(200, "Thank you, we have your message", "We read every message. If you left your email, we answer within 2 business days, Monday to Friday.")
        if get and path == f"/{config.INDEXNOW}.txt":
            return self.reply(200, config.INDEXNOW, "text/plain; charset=utf-8", keep=True)
        if get and path in guides.SUBJECTS and path in pages.subjects(cfg):
            return self.reply(200, pages.subject(cfg, path), public=True)
        if get and (way := posts.WAYS.get(path.lower().rstrip("/"))):            # typed on a phone, from a video
            return self.reply(302, "", location=way)
        if get and path in MOVED:
            return self.reply(301, "", location=MOVED[path])
        if path == "/seen":
            return self.look(get)
        if get and path == "/seen.js":
            return self.reply(200, SEEN_JS, "text/javascript; charset=utf-8", keep=True)
        if get and path == "/replay.js":
            return self.reply(200, REPLAY_JS, "text/javascript; charset=utf-8", keep=True)
        if get and path == "/stats":
            return self.stats()
        if get and path == "/style.css":
            return self.reply(200, look.CSS, "text/css; charset=utf-8", keep=True)
        if get and path == "/form.js":
            return self.reply(200, FORM_JS, "text/javascript; charset=utf-8", keep=True)
        if get and path == "/drive.js":
            return self.reply(200, DRIVE_JS, "text/javascript; charset=utf-8", keep=True)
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
            return self.reply(200, json.dumps({"ok": True, "commit": cfg.commit, "attention": self.svc.attention(), "room": room(cfg), "paypal_dollars": _FACTS["paypal_dollars"], **({"seller_details": "set"} if all(cfg.seller) else {})}), "application/json")
        if get and path == "/robots.txt":
            return self.reply(200, pages.robots(cfg), "text/plain; charset=utf-8")
        if get and path == "/agent.js":
            return self.reply(200, AGENT_JS, "text/javascript; charset=utf-8", keep=True)
        if get and path in FOUND:
            return self.reply(200, json.dumps(FOUND[path](cfg), indent=1), "application/json", public=True, anywhere=True)
        if get and path == "/.well-known/mcp-registry-auth":
            return self.reply(200, agents.REGISTRY_PROOF + "\n", "text/plain; charset=utf-8")
        if get and path == "/skill.md":
            return self.reply(200, agents.skill(cfg), "text/markdown; charset=utf-8", public=True)
        if path == "/mcp" or path.startswith("/api/"):
            return self.assistant(get, path)
        if get and path == "/llms.txt" and cfg.live:
            return self.reply(200, info.machines(cfg), "text/plain; charset=utf-8", public=True)
        if get and path == policies.FILE:
            return self.reply(200, policies.table(), "text/csv; charset=utf-8", public=True, anywhere=True)
        if get and path == "/sitemap.xml":
            return self.reply(200, pages.sitemap(cfg), "application/xml; charset=utf-8")
        if letter.PATHS.get(path) in letter.open_kinds(cfg):
            kind = letter.PATHS[path]
            if get:
                return self.reply(200, pages.form(cfg, kind, {}, {}), public=True, drive=bool(cfg.drive) and letter.takes_file(kind))          # not no-store: then a reload loses what was typed
            if not letter.takes_file(kind):
                return self.draft(kind, self.form(), None)
            return self.with_file(lambda fields, files: self.draft(kind, fields, files))
        m = _ORDER.fullmatch(path)
        order = self.svc.store.by_link(m[1]) if m else None
        if not order:
            return self.say(404, "We cannot find that page", "Unpaid letters are erased after about a day.")
        return self.order(get, order, m[2] or "")

    def assistant(self, get, path):
        """An AI assistant asks, over MCP or plain HTTP. It gets JSON for every answer, mistakes too."""
        svc, size = self.svc, self.headers.get("Content-Length", "0")
        def wrong(status, code, message, details=None):
            return self.reply(status, json.dumps({"error": {"code": code, "message": message, "details": details or {}}}), "application/json")
        if not size.isdigit() or int(size) > agents.MAX_BODY:
            self.close_connection = True
            return wrong(413, "too_big", "The request can be up to 8 MB.")
        if not self.limits.ok("assistant", self.who()[0], limits.ASSISTANT) or not self.limits.ok("assistants", "", limits.ASSISTANTS):
            self.close_connection = True
            return wrong(429, "too_many_tries", "Please try again in a minute.")
        large = int(size) > MAX_BODY
        if large and not _UPLOADS.acquire(timeout=20):
            self.close_connection = True
            return wrong(429, "too_many_tries", "Please try again in a minute.")
        try:
            raw = self.body(int(size))
        finally:
            if large:
                _UPLOADS.release()
        def use(name, args):
            if name == "create_letter" and (not self.limits.ok("draft-assistant", self.who()[0], limits.ASSISTANT_DRAFTS) or not self.limits.ok("drafts-assistants", "", limits.ASSISTANTS_DRAFTS)):
                raise mcp.Problem("Too many letters right now. Please try again in an hour. Nothing was charged.", code="try_later")
            try:
                with _OPENING if large else contextlib.nullcontext():
                    out = agents.call(svc, name, args)
            except mcp.Problem as e:
                self.note(name + "_problem", *agents.trace(name, args, problem=e))
                raise
            self.note(name, *agents.trace(name, args, out))
            return out
        if path == "/mcp":
            if get:
                return self.reply(405, "", "text/plain; charset=utf-8")
            status, out = mcp.answer(raw, agents.server(svc.cfg), agents.RULES, agents.tools(), use)
            if name := mcp.client(raw):
                self.note("connected", who=name)
            return self.reply(status, json.dumps(out) if out else "", "application/json")
        asked, code = dict(parse_qsl(self.path.partition("?")[2], max_num_fields=20)), re.fullmatch(r"/api/letters/([A-Za-z0-9_-]{32})", path)
        try:
            if get and path == "/api/info":
                out = use("get_prices_and_rules", {})
            elif get and path == "/api/letters":
                out = use("find_letter", asked)
            elif get and code:
                out = use("get_letter_status", {"letter_url": code[1]})
            elif not get and path in ("/api/letters", "/api/feedback"):
                args = json.loads(raw.decode("utf-8"))
                if not isinstance(args, dict):
                    raise ValueError
                out = use("create_letter" if path == "/api/letters" else "tell_us_why_not", args)
            else:
                return wrong(404, "not_found", "There is nothing here. See /openapi.json.")
        except mcp.Problem as e:
            return wrong({"not_found": 404, "try_later": 429}.get(e.code, 400), e.code, str(e), {"fields": e.fields})
        except (ValueError, RecursionError):
            return wrong(400, "not_json", "The body must be a JSON object.")
        return self.reply(200, json.dumps(out), "application/json")

    def note(self, what, letter="", words="", who=""):
        """Counting never stands in the way: what assistants do, what became of their letters, and the name a program gives itself."""
        try:
            if self.seen:
                self.seen.assistant(what, *self.who(), who=who, letter=letter, words=words)
        except Exception as e:
            opslog.log("count_failed", "warning", kind=type(e).__name__)

    def who(self):
        """(address, browser) of the visitor: Caddy adds the address it saw as the last one."""
        return self.headers.get("X-Forwarded-For", self.client_address[0]).rpartition(",")[2].strip(), self.headers.get("User-Agent", "")

    def step(self, name, kind, **data):
        """Counting never stands in the way of a customer."""
        try:
            if self.seen:
                self.seen.step(name, kind, *self.who(), **data)
        except Exception as e:
            opslog.log("count_failed", "warning", kind=type(e).__name__)

    def came(self):
        """The site or the post that sent this visitor. Counting never stands in the way of a customer."""
        try:
            return self.seen.came(*self.who()) if self.seen else ""
        except Exception as e:
            opslog.log("count_failed", "warning", kind=type(e).__name__)
            return ""

    def look(self, get):
        size, came_from = self.headers.get("Content-Length", ""), self.headers.get("Origin", "")
        if get or not size.isdigit() or int(size) > insight.MAX_BODY:
            self.close_connection = True
            return self.reply(404 if get else 413, "")
        raw = self.body(int(size))
        try:
            if self.seen and self.limits.ok("seen", self.who()[0], limits.VIEWS) and came_from.partition("://")[2] == self.headers.get("Host", "-"):
                self.seen.view(raw, *self.who())
        except Exception as e:
            opslog.log("count_failed", "warning", kind=type(e).__name__)
        return self.reply(204, "")

    def stats(self):
        cfg, asked = self.svc.cfg, dict(parse_qsl(self.path.partition("?")[2]))
        word = self.headers.get("Authorization", "")
        if not self.limits.ok("stats", self.who()[0], limits.STATS):
            return self.reply(429, json.dumps({"error": {"code": "too_many_tries", "message": "Please try again in an hour.", "details": {}}}), "application/json")
        if not self.seen or not stats.allowed(word, cfg.stats_sha256):
            # The hash of what the caller sent goes back, so that a new password can be set without anybody typing it into a chat.
            return self.reply(401, json.dumps({"error": {"code": "password_needed", "message": "At least 20 characters.", "details": {"sha256": stats.digest(word), "received": "nothing" if not word else "ok" if stats.digest(word) else "too short, or not a Bearer or Basic password"}}}), "application/json", ask=True)
        days = int(asked["days"]) if asked.get("days", "").isdigit() and 1 <= int(asked["days"]) <= 365 else 7
        kinds = {p: k for p, k in letter.PATHS.items() if k in letter.open_kinds(cfg)}
        shown = {*SIMPLE, *kinds, *pages.subjects(cfg)}
        if re.fullmatch(r"[0-9a-f]{16}", asked.get("visit", "")):
            views = self.seen.visit(asked["visit"])
            if not views:
                return self.say(404, "Not found", "This visit is not here any more.")
            return self.reply(200, json.dumps(journey.facts(views)), "application/json") if "json" in asked else self.reply(200, journey.visit(views, days, shown), frames=True)
        if asked.get("map") in shown:
            phone = asked.get("phone", "1") == "1"
            return self.reply(200, journey.click_map(asked["map"], phone, self.seen.paths(asked["map"], phone, days), days, shown), frames=True)
        report = self.seen.report(days, kinds, self.svc.store.sold(self.svc.store.now() - days * 86400), self.views.rows() if self.views else {})
        if "json" in asked:
            for x in report["latest"]:
                x["steps"] = journey.facts(self.seen.visit(x["visit"]))
            return self.reply(200, json.dumps(report), "application/json")
        return self.reply(200, stats.page(cfg.brand, report))

    def message(self):
        """Somebody wrote to us on the contact page. What they wrote is never logged."""
        raw, cfg = self.form(), self.svc.cfg
        if raw is None:
            return self.say(413, "That is too long", f"Please shorten your message, or write to {cfg.contact}.")
        if not cfg.mails or not self.limits.ok("message", self.who()[0], limits.MESSAGES) or not self.limits.ok("messages", "", limits.ALL_MESSAGES):
            return self.reply(429, info.contact_page(cfg, raw, {"all": f"We cannot take a message here right now. Please write to {cfg.contact}."}))
        try:
            errors = self.svc.message(raw)
        except (vendors.Unclear, vendors.Refused) as e:
            opslog.log("message_not_sent", "error", reason=str(e))
            errors = {"all": f"Your message did not leave. Your words are still here: please try again in a minute, or write to {cfg.contact}."}
        return self.reply(502 if "all" in errors else 422, info.contact_page(cfg, raw, errors)) if errors else self.go("/contact/sent")

    def draft(self, kind, raw, files):
        if raw is None:
            return self.say(413, "That is too long", "Please shorten your note.")
        if not self.limits.ok("draft", self.who()[0], limits.DRAFTS):
            raise Busy()
        link, values, errors = self.svc.draft(kind, raw, files, came=self.came())
        if errors:
            self.step("bad_form", kind, fields=list(errors))
            return self.reply(422, pages.form(self.svc.cfg, kind, {**values, "service": raw.get("service", ""), "with": raw.get("with", "")}, errors))
        self.step("letter_made", kind, service=raw.get("service", ""))
        return self.go("/order/" + link)

    def order(self, get, order, part):
        here = "/order/" + order["link"]
        there = self.svc.store.together(order)
        if order["status"] == "waiting" and part != "/letter.pdf":        # not paid yet: everything about it is on the page of the order that pays
            return self.go("/order/" + there[0]["link"])
        if get and not part:
            if order["status"] == "paying":
                self.step("came_back_unpaid", order["kind"])
            if order["status"] == "draft" and order["values"].get("assistant"):
                self.note("opened", order["kind"])
            return self.reply(200, pages.order(self.svc.cfg, order, self.svc.late(order), self.svc.second(order), there=there))
        if get and part == "/letter.pdf" and order["values"]:
            pdf = self.svc.pdf(order, preview=True)
            if not pdf:
                return self.say(404, "Your file was erased", "We erase a file a day after it is mailed. The order page keeps the rest.")
            return self.reply(200, pdf, "application/pdf")
        if get and part == "/record.pdf" and order["values"] and order["status"] == "mailed":
            return self.reply(200, self.svc.record(order), "application/pdf")
        if get and part == "/edit" and order["status"] == "draft":
            return self.reply(200, pages.form(self.svc.cfg, order["kind"], {**order["values"], "service": order["service"], "with": order["link"]}, {}))
        if not get and part in ("/also", "/without"):
            raw = self.form() or {}
            if part == "/without":
                self.svc.without(order, raw.get("letter", ""))
                return self.go(here + "#who")
            if not self.limits.ok("draft", self.who()[0], limits.DRAFTS):
                raise Busy()
            values, errors = self.svc.also(order, raw)
            if errors:
                return self.reply(422, pages.order(self.svc.cfg, order, there=there, more=(values, errors)))
            self.step("address_added", order["kind"], service=order["service"])
            return self.go(here + "#who")
        if not get and part == "/again":
            def ask(_, files):
                problem = self.svc.again(order, files)
                return self.reply(422, pages.order(self.svc.cfg, order, False, "open", problem, there)) if problem else self.go(here)
            return self.with_file(ask) if letter.takes_file(order["kind"]) and self.svc.second(order) == "open" else ask({}, None)
        if not get and part == "/pay":
            if not self.limits.ok("pay", self.who()[0], limits.PAYS):
                raise Busy()
            card = (self.form() or {}).get("way") != "paypal"
            self.step("pay_clicked", order["kind"], service=order["service"])
            if order["values"].get("assistant"):
                self.note("pay_clicked", order["kind"])
            try:
                return self.go(self.svc.pay(order, card) or here)
            except (Busy, vendors.Unclear, vendors.Refused) as e:
                self.step("pay_full" if isinstance(e, Busy) else "pay_not_opened", order["kind"])
                raise
        if get and part == "/paid":
            self.svc.paid(order)
            now = self.svc.store.by_link(order["link"])
            if order["status"] == "paying" and (now["status"] != "paying" or now["result"].get("declined")):
                self.step("card_declined" if now["status"] == "paying" else "paid", order["kind"], service=order["service"])
                if now["status"] != "paying" and order["values"].get("assistant"):
                    self.note("paid", order["kind"])
        return self.go(here)


class Server(ThreadingHTTPServer):
    request_queue_size = 256        # Python's own 5 drops visitors in a busy second
    daemon_threads = False          # `server_close` waits for customers who are in the middle of something

    def stop_gently(self, *_):
        """A new version is coming: take no new visitors, finish the open ones (`stop_grace_period` in compose.yml is the limit)."""
        threading.Thread(target=self.shutdown).start()


def keep_ticking(svc, seen, seconds):
    _FACTS["paypal_dollars"] = svc.payments.dollars()
    while True:
        try:
            svc.tick()
            seen.forget()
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
    Handler.svc, Handler.seen, Handler.views = svc, watch(svc.cfg), posts.Views(svc.cfg.post_views)
    if a.tick_every:
        threading.Thread(target=keep_ticking, args=(svc, Handler.seen, a.tick_every), daemon=True).start()
    server = Server((a.host, a.port), Handler)
    signal.signal(signal.SIGTERM, server.stop_gently)
    server.serve_forever()
    server.server_close()


if __name__ == "__main__":
    main()
