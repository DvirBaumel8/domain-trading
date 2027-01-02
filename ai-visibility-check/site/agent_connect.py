"""The connection of this site to AI assistants (Dvir, 27 Dec 2026). Switch AVC_AGENT_CONNECT (exact '1', read at request
time), off: every path here is the normal 404 and no page changes.

One definition of the flow (tools, STEPS, tasks), published in each form an assistant can read:
- `/.well-known/poppy.json` and `/agent/tasks`: Personal Agent Protocol ("Poppy") 1.0, no sign-in.
- `POST /mcp`: an MCP server (Streamable HTTP, JSON answers, no session) for ChatGPT, Claude, Grok and others.
- `assets/agent.js`: the same tools inside our pages (WebMCP); it calls `/mcp`.
- `/order`: the page a person gets from the assistant, filled in. The person checks it, sends it and pays.

An assistant only reads: no tool stores, orders, charges or calls an AI. The order is made by the person's own click on
/order (the usual POST /api/intake); the checkout link then carries that order id (`paid_order_id`)."""
import html
import json
import os
import re
import urllib.parse

import _libpath                         # noqa: F401
import discovery
import opslog
import products
import ratelimit
from aivis.niches import niche_label    # noqa: E402  (discovery puts the engine on the path)

MCP_PATH, POPPY_PATH, TASKS_PATH, ORDER_PATH = "/mcp", "/.well-known/poppy.json", "/agent/tasks", "/order"
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")       # newest first; a newer client falls back to `initialize`
MAX_BODY = 16384
PER_IP_PER_MINUTE, GLOBAL_PER_MINUTE = 60, 600              # one assistant's users can share a few addresses
_ORDER = re.compile(r"ORD-\d{6}-[a-f0-9]{6}")
_HERE = os.path.dirname(os.path.abspath(__file__))

STEPS = ("Ask the person for the four details: business name, US city and state, type of business, and the business website "
         "if there is one. Do not guess any of them. Call prepare_order, show the person the summary and the price, and give "
         "them the order_url. The person checks the details there, adds an email and pays. Never pay or send the form for them.")


def on():
    return os.environ.get("AVC_AGENT_CONNECT") == "1"


def paid_order_id(ref):
    """The order id a checkout link carried as its reference_id (normalised to lower case on the way), else ""."""
    oid = "ORD-" + ref[4:] if ref.startswith("ord-") else ""
    return oid if _ORDER.fullmatch(oid) else ""


# ---- service: the two tools ----------------------------------------------------------------------
def _trades():
    return {k: niche_label(n.label) for k, n in discovery.NICHES.items()}


def report_info(origin):
    price = products.TYPES["base"]["price_usd"]
    return {
        "name": discovery.BASE_NAME, "price_usd": price, "payment": "one time, by the person, on the Polar checkout page",
        "what_it_is": discovery.muse_words(discovery.DESCRIPTIONS["base"]),
        "delivery": "Within 2 business days after payment and a completed form, on a private web page and as a PDF.",
        "refund": "Full refund if it is not delivered within 5 business days after payment and a completed form.",
        "limits": ["US businesses only.", "No one can promise that an assistant will name a business; the report measures and "
                   "says what to fix.", "Answers of AI assistants change from run to run."],
        "business_types": _trades(), "sample_report_url": origin + "/sample-report.html",
        "terms_url": origin + "/terms.html", "refunds_url": origin + "/refunds.html", "next_step": STEPS}


def prepare_order(args, origin, clean):
    """`clean` is server.clean, the check of the site's own form. ValueError carries a plain sentence for the person."""
    given = {k: args.get(k, "") for k in ("business", "city", "niche", "website")}
    if any(not isinstance(v, str) for v in given.values()):
        raise ValueError("Every detail must be text.")
    req = clean(given)
    q = {k: req[k] for k in ("business", "city", "niche", "website") if req[k]}
    return {"ready": True, "details": {**q, "niche": _trades()[req["niche"]]},
            "price_usd": products.TYPES["base"]["price_usd"], "order_url": origin + ORDER_PATH + "?" + urllib.parse.urlencode(q),
            "next_step": "Nothing is ordered or stored yet. Give the person the order_url: they check the details, add an email "
                         "and pay there themselves."}


def tools():
    text = {"type": "string"}
    read = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
    return [
        {"name": "get_report_info", "title": "About the AI Visibility Check",
         "description": "What the paid AI Visibility Check report covers, its price, delivery time, refund rule and limits, and "
                        "what to ask the person before ordering. Use it when a US local business wants to know whether AI "
                        "assistants name it.",
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}, "annotations": read},
        {"name": "prepare_order", "title": "Prepare an order",
         "description": "Checks the details of one US local business and returns a filled-in order page for the person. "
                        "It does not order, store or charge anything. Ask the person for the details first; do not guess.",
         "inputSchema": {"type": "object", "additionalProperties": False, "required": ["business", "city", "niche"], "properties": {
             "business": {**text, "maxLength": 120, "description": "Business name as customers know it"},
             "city": {**text, "maxLength": 60, "description": "US city and state, for example Austin, TX"},
             "niche": {**text, "enum": sorted(_trades()), "description": "Type of business"},
             "website": {**text, "maxLength": 200, "description": "The business website, if there is one"}}},
         "annotations": read}]


def poppy(origin):
    u = urllib.parse.urlsplit(origin)
    return {"protocol_version": "1.0", "organization": {"name": "AI Visibility Check", "domain": u.netloc}, "web": {},
            "tasks": {"endpoint": origin + TASKS_PATH},
            "apis": [{"type": "mcp", "url": origin + MCP_PATH,
                      "description": "Facts and price of the AI Visibility Check report, and a filled-in order page for the person"}]}


def tasks(origin):
    page = lambda p, text: {"instructions": text, "references": [{"type": "web", "url": origin + p}]}
    return {"excluded_tasks": [
        {"task": "Pay for a report on the person's behalf",
         "alternative": page(ORDER_PATH, "Call prepare_order and give the person the order page; they pay there themselves.")},
        {"task": "Request a refund or cancel an order",
         "alternative": page("/refunds.html", "The refund policy says when a refund is due and how the person asks for it.")},
        {"task": "Check a business outside the United States"}]}


# ---- controller ----------------------------------------------------------------------------------
def rpc(msg, origin, clean):
    """One JSON-RPC message -> (http status, answer or None)."""
    def err(code, text, status=200):
        return status, {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}}
    mid = msg.get("id") if isinstance(msg, dict) else None
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(mid, (str, int, type(None))):
        mid = None
        return err(-32600, "Invalid request", 400)
    method, params = msg.get("method"), msg.get("params", {})
    if "id" not in msg or method is None:           # a notification, or an answer we never asked for
        return 202, None
    if not isinstance(params, dict):
        return err(-32602, "params must be an object")
    if method == "initialize":
        want = params.get("protocolVersion")
        res = {"protocolVersion": want if want in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}},
               "serverInfo": {"name": "ai-visibility-check", "title": "AI Visibility Check", "version": "1.0.0"},
               "instructions": STEPS}
    elif method == "ping":
        res = {}
    elif method == "tools/list":
        res = {"tools": tools()}
    elif method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if name not in ("get_report_info", "prepare_order"):
            return err(-32602, "Unknown tool")
        if not isinstance(args, dict):
            return err(-32602, "arguments must be an object")
        try:
            out, bad = (report_info(origin) if name == "get_report_info" else prepare_order(args, origin, clean)), False
        except ValueError as e:
            out, bad = {"ready": False, "problem": str(e)}, True
        opslog.log("agent_tool", "info", tool=name, ok=not bad, message=f"agent_tool {name} ok={not bad}")    # no detail of the call
        res = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "structuredContent": out, "isError": bad}
    else:
        return err(-32601, "Method not found")
    return 200, {"jsonrpc": "2.0", "id": mid, "result": res}


def post(h, ip, origin, clean):
    """POST /mcp -> (status, answer or None)."""
    if ratelimit.limited("agent-ip", ip, PER_IP_PER_MINUTE) or ratelimit.limited("agent-all", "all", GLOBAL_PER_MINUTE):
        h.close_connection = True
        return 429, {"jsonrpc": "2.0", "id": None, "error": {"code": -32000, "message": "Too many requests. Try again in a minute."}}
    ratelimit.note("agent-ip", ip); ratelimit.note("agent-all", "all")
    v = h.headers.get("MCP-Protocol-Version")
    raw = h._bounded(MAX_BODY)
    if v is not None and v not in VERSIONS:
        return 400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Unsupported protocol version"}}
    try:
        msg = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        return 400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
    return rpc(msg, origin, clean)


def order_page(query):
    """The order form (site/order.html) filled from the query. Every value is escaped; an unknown trade selects nothing."""
    q = {k: v[0] for k, v in urllib.parse.parse_qs(query, max_num_fields=50).items()}
    with open(os.path.join(_HERE, "order.html"), encoding="utf-8") as fh:
        page = fh.read()
    options = "".join(f'<option value="{k}"{" selected" if q.get("niche") == k else ""}>{html.escape(t)}</option>'
                      for k, t in _trades().items())
    first = "" if q.get("niche") in _trades() else '<option value="">Choose one</option>'
    vals = {"BUSINESS": q.get("business", "")[:120], "CITY": q.get("city", "")[:60], "WEBSITE": q.get("website", "")[:200],
            "PRICE": str(products.TYPES["base"]["price_usd"])}
    # one pass, so a value that looks like a token stays text
    fill = lambda m: first + options if m.group(1) == "TRADES" else html.escape(vals[m.group(1)]).replace("{", "&#123;")
    return re.sub(r"\[\[(BUSINESS|CITY|WEBSITE|PRICE|TRADES)\]\]", fill, page).encode()


def page(raw):
    """Every served page loads agent.js while the switch is on."""
    return raw.replace(b"</body>", b'<script src="/assets/agent.js" defer></script></body>', 1) if on() else raw
