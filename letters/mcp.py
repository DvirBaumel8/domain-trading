"""The MCP protocol (Streamable HTTP, JSON answers, no session), without a word about letters: `agents.py` says what the tools do.
The same few rules live in `ai-visibility-check/site/agent_connect.py`. They move to `libs/py` once the server's deploy script takes a new shared folder."""
import json

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")       # newest first; a newer client falls back to `initialize`


class Problem(Exception):
    """What the assistant can put right: a sentence, and the fields it is about."""
    def __init__(self, text, fields=None, code="check_details"):
        super().__init__(text)
        self.fields, self.code = fields or {}, code


def failed(mid, code, text):
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}}


def answer(raw, server, instructions, tools, call):
    """(http status, answer or None). `call(name, args)` returns a dict or raises Problem."""
    try:
        msg = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError):
        return 400, failed(None, -32700, "Parse error")
    mid = msg.get("id") if isinstance(msg, dict) else None
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(mid, (str, int, type(None))):
        return 400, failed(None, -32600, "Invalid request")
    method, params = msg.get("method"), msg.get("params") or {}
    if "id" not in msg or method is None:                   # a notification, or an answer we never asked for
        return 202, None
    if not isinstance(params, dict):
        return 200, failed(mid, -32602, "params must be an object")
    if method == "initialize":
        want = params.get("protocolVersion")
        result = {"protocolVersion": want if want in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}}, "serverInfo": server, "instructions": instructions}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": tools}
    elif method == "tools/call":
        args = params.get("arguments") or {}
        if params.get("name") not in [t["name"] for t in tools]:
            return 200, failed(mid, -32602, "Unknown tool")
        if not isinstance(args, dict):
            return 200, failed(mid, -32602, "arguments must be an object")
        try:
            out, bad = call(params["name"], args), False
        except Problem as e:
            out, bad = {"problem": str(e), "fields": e.fields}, True
        result = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "structuredContent": out, "isError": bad}
    else:
        return 200, failed(mid, -32601, "Method not found")
    return 200, {"jsonrpc": "2.0", "id": mid, "result": result}


def client(raw):
    """The name a program gives itself when it connects ("claude-ai"), or ""."""
    try:
        msg = json.loads(raw)
        name = msg["params"]["clientInfo"]["name"] if msg.get("method") == "initialize" else ""
        return name[:40] if isinstance(name, str) else ""
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return ""
