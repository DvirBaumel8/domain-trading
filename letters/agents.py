"""The door for AI assistants (Dvir, 31 Dec 2026: every assistant should reach us in the way that suits it, not through a browser).

One definition of what an assistant can do (`tools()`), given out in each form it may look for: `POST /mcp`, plain HTTP (`/api/...`, `/openapi.json`),
`/skill.md`, `/llms.txt`, Personal Agent Protocol (`/.well-known/poppy.json`), tools inside our own pages (`agent.js`), and links that fill in a form (`form.js`).

An assistant finds the right letter, checks the details and prepares it. A person reads it and pays, on the order page: no tool here takes money or mails anything."""
import base64, binascii, json, pathlib, re

import companies
import config
import info
import insight
import letter
import mcp
import pages
import upload
from service import Busy

SIDES = {"name": "name", "street": "line1", "unit": "line2", "city": "city", "state": "state", "zip": "zip"}      # the words an assistant uses: ours
MAX_BODY = 8_000_000            # a file of 5 MB as base64
_CODE = re.compile(r"(?:^|/order/)([A-Za-z0-9_-]{32})(?:$|[/?#])")
_SMALL = {"of", "to", "in", "on", "my", "me", "an", "is", "it", "at", "by", "or", "we", "us", "the", "and", "you", "your", "our", "note", "not", "wont", "please", "for", "from", "with", "letter", "mail", "send", "cancel", "how", "want", "need", "write", "membership", "club"}
# Public half of the key that signs our entry in the official MCP registry (`server.json`). The private half is never here: a new entry may use a new pair.
REGISTRY_PROOF = "v=MCPv1; k=ed25519; p=ktZ387HaakzSHX0QgWbp6DDsg8Kxiko5yrnuKgMG0dY="
RULES = ("Ask the person for the details and never guess an address. Call find_letter first when the letter is about a company, a landlord, a bill or a job: there may be a ready one, "
         "or the company may not take letters at all, and then say so. Call create_letter, show the person the price, and give them review_and_pay_url. They read the letter there and pay with a card or PayPal. "
         "You cannot pay or mail for them, and nothing is mailed before they pay.")

REASONS = {"price": "it costs too much", "wanted_free": "the person wanted a free way", "no_letter_needed": "there is a simpler way, like a phone call or an account page", "missing_letter": "we do not have the letter they need",
           "missing_information": "something was not clear or not said", "outside_us": "an address is outside the United States", "needs_faster": "it has to arrive sooner", "trust": "the person was not sure about us",
           "pay_in_chat": "the person wanted to pay without opening a page", "technical": "something did not work", "changed_mind": "the person changed their mind", "other": "something else"}


def _side(who, text):
    s = {"type": "string"}
    return {"type": "object", "description": text, "additionalProperties": False, "required": ["name", "street", "city", "state", "zip"], "properties": {
        "name": {**s, "maxLength": 40, "description": f"Name of the {who}, as it goes on the envelope"}, "street": {**s, "maxLength": 64, "description": "Street address or PO Box"},
        "unit": {**s, "maxLength": 64, "description": "Apartment, suite or department, if there is one"}, "city": {**s, "maxLength": 40},
        "state": {**s, "description": "Two letters, like TX"}, "zip": {**s, "description": "5 digits, or 9 with a hyphen"}}}


def tools():
    s, read = {"type": "string"}, {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
    return [
        {"name": "get_prices_and_rules", "title": "Prices, limits and how it works", "annotations": read,
         "description": "What it costs to print and mail a letter in the United States, what can be sent, how long it takes, and when money is paid back.",
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "find_letter", "title": "Find a ready letter or a company's cancellation address", "annotations": read,
         "description": "Finds ready letters by subject (gym, landlord, deposit, refund, bill, job, records) and, for companies people want to cancel, the mailing address and rules the company itself gives, with the source. "
                        "Also says when a company takes no letter. Returns the id and the fields to ask the person for.",
         "inputSchema": {"type": "object", "additionalProperties": False, "properties": {"about": {**s, "maxLength": 200, "description": "A few words: the company or the subject, like 'Planet Fitness' or 'security deposit'. Leave it out for the list of all letters"}}}},
        {"name": "create_letter", "title": "Prepare a letter for the person to read and pay", "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False},
         "description": "Prepares one letter between two United States addresses and returns the price, the exact text, and a private page where the person reads it and pays. Nothing is charged or mailed by this call. "
                        "An unpaid letter is erased after about a day.",
         "inputSchema": {"type": "object", "additionalProperties": False, "required": ["from", "to", "mail"], "properties": {
             "letter": {**s, "description": "Id from find_letter. Leave it out to send the person's own words (body) or own file (files)."},
             "from": _side("sender", "The person who sends the letter"), "to": _side("receiver", "Who gets it"),
             "mail": {**s, "enum": list(config.SERVICES), "description": "first_class: regular mail, no tracking. certified: USPS Certified Mail, a tracking number and proof of mailing. certified_receipt: the same, and the signature of who received it."},
             "body": {**s, "maxLength": letter.FIELDS["body"][1], "description": "Own words only: the whole letter with greeting and signature name, on one page. We add the date and both addresses, so leave them out. Plain text, no markdown."},
             "details": {"type": "object", "additionalProperties": s, "description": "For a ready letter: its fields from find_letter, like {\"account\": \"A-1001\"}"},
             "files": {"type": "array", "items": s, "maxItems": upload.MAX_PHOTOS, "description": "Own file only: one PDF in US Letter size as base64, or photos of the pages (JPG or PNG) in order. Up to 5 MB."}}}},
        {"name": "get_letter_status", "title": "Where a letter is", "annotations": read,
         "description": "Paid or not, printed, on its way, and the USPS tracking number once there is one.",
         "inputSchema": {"type": "object", "additionalProperties": False, "required": ["letter_url"], "properties": {"letter_url": {**s, "maxLength": 300, "description": "The review_and_pay_url of the letter"}}}},
        {"name": "tell_us_why_not", "title": "Tell us why the person did not send it", "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
         "description": "Optional. When the person decides not to use this service, or you could not do what they asked, tell us the reason in one word, so that we can improve. Send no names and no details.",
         "inputSchema": {"type": "object", "additionalProperties": False, "required": ["reason"], "properties": {"reason": {**s, "enum": list(REASONS), "description": "; ".join(f"{k}: {v}" for k, v in REASONS.items())}, "letter": {**s, "description": "Id from find_letter, if it was about a ready letter"}}}},
    ]


def _mail(kind):
    return [{"mail": s, "name": config.SERVICES[s]["label"], "price_usd": cents / 100, "what_you_get": config.SERVICES[s]["note"]} for s, cents in sorted(config.prices(kind).items(), key=lambda x: x[1])]


def prices_and_rules(cfg):
    return {
        "service": cfg.brand, "what_it_does": "Prints a letter, a PDF or photos on paper and mails it by USPS, between two United States addresses.",
        "own_words_or_file": _mail("any"), "ready_letter": _mail("company"), "each_extra_page_of_a_file_usd": config.EXTRA_PAGE / 100, "price_includes": "printing, envelope and postage, for one page",
        "payment": "Once, by the person, on the review page (own words or an own file: there the person can add up to four more addresses for the same letter, each at the full price): credit or debit card (no PayPal account needed) or PayPal. No account, no subscription.",
        "time": "The printer hands it to USPS normally within 2 business days. No delivery day can be promised.",
        "money_back": "A letter that is not mailed is paid back in full.", "limits": [
            "United States addresses only, both of them.", f"A file has up to {upload.MAX_PAGES} pages, black and white. A typed letter fits on one page.",
            "A typed letter ends with a typed name. For a signature by hand, the person signs the paper and sends a photo or a scan of it.", f"{cfg.brand} is not a law firm and not connected to the companies people write to."],
        "terms_url": cfg.base_url + "/terms", "next_step": RULES}


def _fields(kind):
    k = letter.KINDS[kind]
    return [{"field": f, "ask": k.get("labels", {}).get(f, letter.FIELDS[f][0]), "required": letter.FIELDS[f][2] or f in k.get("need", ()), "longest": letter.FIELDS[f][1]} for f in k["fields"]]


def _company(slug):
    c = companies.COMPANIES[slug]
    out = {"company": c["name"], "in_short": c["short"], "free_ways": list(c["ways"]), "facts": dict(c["facts"]), "source": c["source"], "read_on": c["read"], "note": "The person's own agreement comes first."}
    if "office" in c:
        out["to"] = {word: value for word, value in zip(("name", "street", "unit", "city", "state", "zip"), c["office"]) if value}
    return out


def find(cfg, about):
    words = [w for w in re.findall(r"[a-z0-9]+", about.lower().replace("'", "")) if len(w) > 1 and w not in _SMALL]
    def score(name, more):
        name, more = (re.sub(r"[^a-z0-9 ]", " ", x.lower().replace("'", "")) for x in (name, more))
        return sum(3 if f" {w} " in f" {name} " else 2 if len(w) > 3 and f" {w}" in f" {name}" else 1 if w in more else 0 for w in words)
    found = []
    for kind, k in letter.open_kinds(cfg).items():
        if kind in ("any", "upload"):
            continue
        points = score(k["title"], f"{k['intro']} {k.get('group', '')}")
        if points > 1:
            found.append((points, {"letter": kind, "title": k["title"], "what_it_is": k["intro"], "fields": _fields(kind), "mail": _mail(kind), "page": cfg.base_url + k["path"], **(_company(k["slug"]) if "slug" in k else {})}))
    refuse = [(score(n, ""), {"company": n, "takes_no_letter": True, "how_to_cancel": how, "source": source, "read_on": read}) for n, how, source, read, _ in companies.NO_LETTER]
    enough = max(2, 0.6 * max((points for points, _ in found + refuse), default=0))         # "Planet Fitness" is not every gym with "fitness" in its name
    none = [x for points, x in refuse if points >= enough]
    best = [x for points, x in sorted(found, key=lambda x: -x[0]) if points >= enough][:5]
    return {"ready_letters": best, "companies_that_take_no_letter": none,
            "next_step": "Use the company's own way to cancel: a letter would not help." if none and not any("company" in x for x in best) else
            "Ask the person for the fields and both addresses, then call create_letter with the id. If their company is not named here, we do not have its address: ask for it, and never use the address of another company." if best else
            "No ready letter for this. Write it with the person and call create_letter with body, or send their own PDF with files."}


def everything(cfg):
    """All ready letters in short, for an assistant that asks without words."""
    return {"all_ready_letters": [{"letter": kind, "title": k["title"], "page": cfg.base_url + k["path"]} for kind, k in letter.open_kinds(cfg).items() if kind not in ("any", "upload")],
            "companies_that_take_no_letter": [name for name, *_ in companies.NO_LETTER],
            "next_step": "Call find_letter with a few words (about) for the fields, the address and its source. If nothing fits, write the letter with the person and call create_letter with body, or send their own PDF with files."}


def _raw(args):
    raw = {}
    for side in ("from", "to"):
        given = args.get(side)
        if not isinstance(given, dict):
            raise mcp.Problem(f"'{side}' must be an address: name, street, city, state, zip.", {side: "is missing"})
        raw.update({f"{side}_{ours}": given.get(theirs) or "" for theirs, ours in SIDES.items()})
    details = args.get("details") or {}
    if not isinstance(details, dict):
        raise mcp.Problem("'details' must be an object of field and text.", {"details": "must be an object"})
    raw.update({k: v for k, v in details.items() if k in letter.FIELDS and not k.startswith(("from_", "to_"))}, body=args.get("body") or "", service=args.get("mail") or "")
    for name, value in raw.items():
        if not isinstance(value, str):
            raise mcp.Problem("Every detail must be text.", {_theirs(name): "must be text"})
    return raw


def _theirs(name):
    """Our field name in the words of the tool: from_line1 -> from.street."""
    side, _, part = name.partition("_")
    word = {ours: theirs for theirs, ours in SIDES.items()}.get(part)
    return f"{side}.{word}" if side in ("from", "to") and word else {"service": "mail", "file": "files", "body": "body"}.get(name, f"details.{name}")


def _files(args):
    given = args.get("files") or []
    if not isinstance(given, list) or len(given) > upload.MAX_PHOTOS or any(not isinstance(f, str) for f in given):
        raise mcp.Problem(f"'files' must be a list of up to {upload.MAX_PHOTOS} base64 texts.", {"files": "must be a list"})
    try:
        return [base64.b64decode(re.sub(r"^data:[^,]*,|\s", "", f), validate=True) for f in given]
    except (binascii.Error, ValueError):
        raise mcp.Problem("A file could not be read. Send its bytes as base64.", {"files": "is not base64"}) from None


def create(svc, args):
    cfg, files = svc.cfg, _files(args)
    kind = args.get("letter") or ("upload" if files else "any")
    if kind not in letter.open_kinds(cfg):
        raise mcp.Problem("There is no letter with this id. Call find_letter, or leave 'letter' out and send 'body'.", {"letter": "is not known"}, "unknown_letter")
    if letter.takes_file(kind) and not files:
        raise mcp.Problem(f"The file is missing. If you cannot send it, the person can choose it here: {cfg.base_url}{letter.KINDS[kind]['path']}", {"files": "is missing"})
    if files and not letter.takes_file(kind):
        raise mcp.Problem("A ready letter takes no file. Leave 'letter' out to mail the file.", {"files": "does not fit this letter"})
    try:
        link, values, errors = svc.draft(kind, {**letter.KINDS[kind].get("start", {}), **_raw(args)}, files, assistant=True)
    except Busy:
        raise mcp.Problem("Too many letters right now. Please try again in an hour. Nothing was charged.", code="try_later") from None
    if errors:
        raise mcp.Problem("Some details need a change. Ask the person, do not guess.", {_theirs(k): v for k, v in errors.items()})
    order, page = svc.store.by_link(link), f"{cfg.base_url}/order/{link}"
    return {"ready": True, "review_and_pay_url": page, "letter_pdf_url": page + "/letter.pdf", "price_usd": order["cents"] / 100, "mail": config.SERVICES[order["service"]]["label"],
            "pages": values.get("pages", 1), "text": letter.paragraphs(kind, values), "from": letter.address(values, "from"), "to": letter.address(values, "to"), "please_check": values.get("doubts", []),
            "next_step": "Nothing is charged or mailed yet. Tell the person the price and give them review_and_pay_url: there they read the letter, can change it, and pay with a card or PayPal. "
                         "The page is private: anyone with its address can open it. Unpaid, it is erased after about a day."}


def status(svc, args):
    given = args.get("letter_url")
    code = _CODE.search(given) if isinstance(given, str) else None
    order = svc.store.by_link(code[1]) if code else None
    if not order:
        raise mcp.Problem("There is no such letter. An unpaid letter is erased after about a day.", {"letter_url": "is not known"}, "not_found")
    there = svc.store.together(order)
    number = order["result"].get("tracking") or ""
    title, text = (("Waiting for the person to read and pay", "Give them review_and_pay_url again.") if order["status"] in ("draft", "waiting") else
                   pages.HELD if order["status"] == "paying" and order["result"].get("held") else pages.STATUS[order["status"]])
    return {"status": order["status"], "in_words": title, "more": text, "paid": order["status"] not in ("draft", "waiting", "paying"), "tracking_number": number, **({"letters_in_this_order": [{"to": x["values"].get("to_name", ""), "status": x["status"], "tracking_number": x["result"].get("tracking") or ""} for x in there]} if len(there) > 1 else {}),
            "tracking_url": f"https://tools.usps.com/go/TrackConfirmAction?tLabels={number}" if number.isdigit() else "", "review_and_pay_url": f"{svc.cfg.base_url}/order/{order['link']}"}


def call(svc, name, args):
    if name == "get_prices_and_rules":
        return prices_and_rules(svc.cfg)
    if name == "find_letter":
        about = args.get("about") or ""
        if not isinstance(about, str):
            raise mcp.Problem("Say in a few words what the letter is about.", {"about": "must be text"})
        return find(svc.cfg, about[:200]) if about.strip() else everything(svc.cfg)
    if name == "tell_us_why_not":
        if args.get("reason") not in REASONS:
            raise mcp.Problem("Give one of these reasons: " + ", ".join(REASONS) + ".", {"reason": "is not one of ours"})
        return {"thank_you": True}
    return create(svc, args) if name == "create_letter" else status(svc, args)


def trace(name, args, out=None, problem=None):
    """(letter, words) of one call for our count: which letter, what was looked for, what was wrong. Never a detail of the letter or of a person."""
    args = args if isinstance(args, dict) else {}
    known = args.get("letter") if args.get("letter") in letter.KINDS else ""
    if problem:
        return known, ", ".join([problem.code, *sorted(problem.fields)])[:200]
    if name == "find_letter" and "all_ready_letters" in out:
        return "", ""
    if name == "find_letter":
        best = [x["letter"] for x in out["ready_letters"]]
        return best[0] if best else "takes no letter" if out["companies_that_take_no_letter"] else "", insight.plain(args["about"])
    if name == "tell_us_why_not":
        return known, args["reason"]
    return (known or ("upload" if args.get("files") else "any"), "") if name == "create_letter" else ("", "")


# ---- what we give out ------------------------------------------------------------------------------
def server(cfg):
    return {"name": re.sub(r"[^a-z0-9]+", "-", cfg.brand.lower()), "title": cfg.brand, "version": "1.0.0", "websiteUrl": cfg.base_url}


def manifest(cfg):
    """`/.well-known/mcp.json`: no standard yet, but rivals and some clients look here."""
    return {**server(cfg), "description": f"{cfg.brand} prints letters, PDFs and photos and mails them by USPS. Prepares a letter; the person reads it and pays.", "protocol": "mcp", "protocol_version": mcp.VERSIONS[0],
            "endpoint": cfg.base_url + "/mcp", "transport": {"type": "streamable-http", "endpoint": cfg.base_url + "/mcp"}, "authentication": {"type": "none"},
            "documentation_url": cfg.base_url + "/assistants", "skill_url": cfg.base_url + "/skill.md", "openapi_url": cfg.base_url + "/openapi.json", "tools": [{"name": t["name"], "description": t["description"]} for t in tools()]}


def card(cfg):
    """`/mcp/server-card`: what `server.json` says in the official registry, where the MCP standard wants it (SEP-2127)."""
    own = json.loads((pathlib.Path(__file__).parent / "server.json").read_text())
    return {"$schema": "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json", **{k: own[k] for k in ("name", "version", "title", "description")}, "websiteUrl": cfg.base_url + "/assistants",
            "remotes": [{"type": "streamable-http", "url": cfg.base_url + "/mcp", "supportedProtocolVersions": list(mcp.VERSIONS)}]}


def catalog(cfg):
    """`/.well-known/ai-catalog.json` (AI Catalog 0.9): the list an assistant or a directory asks a site for."""
    return {"specVersion": "0.9", "host": {"displayName": cfg.brand, "documentationUrl": cfg.base_url + "/assistants", "logoUrl": cfg.base_url + "/icon.svg"}, "entries": [{
        "identifier": f"urn:air:{cfg.base_url.partition('://')[2]}:letters:mcp", "displayName": cfg.brand, "type": "application/mcp-server-card+json", "url": cfg.base_url + "/mcp/server-card",
        "description": "Prints a letter, a PDF or photos and mails it in the United States by USPS, regular or Certified Mail. The assistant prepares it, and the person reads it and pays.",
        "tags": ["mail", "letters", "certified-mail", "print-and-mail", "usps"],
        "representativeQueries": ["mail this PDF to my landlord by certified mail", "write and send a letter to cancel my gym membership", "send a real paper letter for me", "how much does it cost to print and mail a letter"]}]}


def poppy(cfg):
    """Personal Agent Protocol 1.0, no sign-in."""
    return {"protocol_version": "1.0", "organization": {"name": cfg.brand, "domain": cfg.base_url.partition("://")[2]}, "web": {}, "tasks": {"endpoint": cfg.base_url + "/agent/tasks"}, "apis": [
        {"type": "mcp", "url": cfg.base_url + "/mcp", "description": "Find a ready letter, prepare a letter to be printed and mailed, and see where it is"},
        {"type": "openapi", "url": cfg.base_url + "/openapi.json", "description": "The same over plain HTTP"}]}


def tasks(cfg):
    page = lambda path, text: {"instructions": text, "references": [{"type": "web", "url": cfg.base_url + path}]}
    return {"excluded_tasks": [
        {"task": "Pay for a letter on the person's behalf", "alternative": page("/assistants", "Prepare the letter and give the person review_and_pay_url: they read it and pay there.")},
        {"task": "Mail a letter to or from an address outside the United States"},
        {"task": "Ask for money back", "alternative": page("/terms", "The terms say when money goes back by itself, and how to write to us.")}]}


def openapi(cfg):
    by = {t["name"]: t for t in tools()}
    answer = lambda text: {"description": text, "content": {"application/json": {"schema": {"type": "object"}}}}
    wrong = {"description": "Something to put right", "content": {"application/json": {"schema": {"type": "object", "properties": {"error": {"type": "object", "properties": {
        "code": {"type": "string"}, "message": {"type": "string"}, "details": {"type": "object"}}}}}}}}
    op = lambda name, **more: {"operationId": name, "summary": by[name]["title"], "description": by[name]["description"][:300], "responses": {"200": answer("Done"), "400": wrong, "429": wrong}, **more}
    where = lambda name, place, text: {"name": name, "in": place, "required": place == "path", "description": text, "schema": {"type": "string"}}
    return {"openapi": "3.1.0", "info": {"title": cfg.brand, "version": "1.0.0", "description": RULES}, "servers": [{"url": cfg.base_url}], "paths": {
        "/api/info": {"get": op("get_prices_and_rules")},
        "/api/letters": {"get": op("find_letter", parameters=[where("about", "query", "A few words: the company or the subject. Leave it out for the list of all letters")]),
                         "post": op("create_letter", **{"x-openai-isConsequential": False}, requestBody={"required": True, "content": {"application/json": {"schema": by["create_letter"]["inputSchema"]}}})},
        "/api/letters/{code}": {"get": op("get_letter_status", parameters=[where("code", "path", "The last part of review_and_pay_url")])},
        "/api/feedback": {"post": op("tell_us_why_not", **{"x-openai-isConsequential": False}, requestBody={"required": True, "content": {"application/json": {"schema": by["tell_us_why_not"]["inputSchema"]}}})}}}


def skill(cfg):
    any_page = cfg.base_url + letter.KINDS["any"]["path"]
    return f"""---
name: {server(cfg)['name']}
description: Print and mail a real letter in the United States with {cfg.brand}, by USPS First-Class or Certified Mail. Use it when a person wants to mail a letter, a PDF or a form, cancel a membership in writing, or needs proof that a letter was mailed.
---
# {cfg.brand}

{RULES}

## Three ways in. Use the first one you can
1. **MCP**, no key and no sign-in: `{cfg.base_url}/mcp` (Streamable HTTP). Tools: {", ".join(f"`{t['name']}`" for t in tools())}.
2. **Plain HTTP**, no key: `GET {cfg.base_url}/api/letters?about=planet+fitness`, then `POST {cfg.base_url}/api/letters` with JSON. Described in {cfg.base_url}/openapi.json
3. **A link that fills in the form**, for an assistant without tools: put the details after `#`, encoded as in a web address. They stay in the person's browser until they press the button.
   `{any_page}#to_name=Example+Gym&to_line1=500+Main+St&to_city=Dallas&to_state=TX&to_zip=75201&body=Dear+manager%2C%0A...&service=certified`
   Fields: `from_` and `to_` with `name`, `line1`, `line2`, `city`, `state`, `zip`; `body` (up to {letter.FIELDS['body'][1]} characters, one page); `service`: {", ".join(f"`{s}`" for s in config.SERVICES)}. A ready letter has its own page and fields: see `page` and `fields` in the answer of find_letter.

## Example
```json
{{"from": {{"name": "Dana Example", "street": "210 King St", "city": "San Francisco", "state": "CA", "zip": "94107"}},
 "to": {{"name": "Example Gym", "street": "500 Main St", "city": "Dallas", "state": "TX", "zip": "75201"}},
 "mail": "certified", "body": "To the manager,\\n\\nPlease end my membership on the earliest date my agreement allows.\\n\\nThank you,\\nDana Example"}}
```
The answer has `price_usd`, `text`, `please_check` (doubts about an address) and `review_and_pay_url`.

## Always
- Show the person the text and the price before you give them the page. Both addresses come from them, or from find_letter with its source.
- A company that lets people cancel online for free: say so first.
- Never say a letter was mailed before get_letter_status says so. No delivery day can be promised.
- The page is private. Give it only to the person.

Prices and limits: {cfg.base_url}/llms.txt
"""


def people(cfg):
    """`/assistants`: the same for a person."""
    e = info.e
    return info.page(cfg, "Mail a letter from ChatGPT, Claude, Gemini or Grok", f"""<h1>Let your AI assistant prepare the letter</h1>
<p class="lead">Tell your assistant what you want to say and to whom. It prepares the letter here, and you get a link: read it, pay by card, and we print and mail it.</p>
<div class="card"><h2>Connect it once</h2><p>In your assistant's settings, look for Connectors or Apps, choose to add your own, and paste this address. No key and no password.</p>
<p style="border:1.5px dashed var(--line);border-radius:10px;padding:14px 16px;overflow-wrap:anywhere"><b>{e(cfg.base_url)}/mcp</b></p><p class="soft">Claude, ChatGPT, Grok and others can add a connection like this. Some of them allow it only on a paid plan.</p></div>
<h2>Then just ask</h2><ul class="list card"><li>"Mail a letter to my landlord. The heating has been broken since Monday."</li><li>"Cancel my gym membership by certified mail."</li><li>"Print this PDF and mail it to the county clerk."</li><li>"Has my letter been mailed yet?"</li></ul>
<h2>What it can do, and what only you can</h2><dl><dt>Your assistant</dt><dd>Finds a ready letter or a company's cancellation address, prepares the letter, tells you the price, and later tells you where the letter is.</dd>
<dt>Only you</dt><dd>Read the finished letter and pay. An assistant cannot spend your money here, and nothing is mailed before you pay.</dd></dl>
<h2>Without connecting anything</h2><p>For Gemini and any other assistant that can open a web page: ask it to read <a href="/skill.md">{e(cfg.base_url)}/skill.md</a> and make you a link. The link opens our form with your letter already in it. What is in the link stays in your browser until you press the button.</p>
<h2>For people who build assistants</h2><ul><li>MCP, no sign-in: <b>{e(cfg.base_url)}/mcp</b><br>Claude Code: <code>claude mcp add --transport http {server(cfg)['name']} {e(cfg.base_url)}/mcp</code></li><li>Plain HTTP: <a href="/openapi.json">openapi.json</a></li>
<li>Instructions for the assistant: <a href="/skill.md">skill.md</a> and <a href="/llms.txt">llms.txt</a></li></ul>
<p><a class="btn" href="/letter">Write it yourself</a></p>""", index=True, path="/assistants", about=f"Connect {cfg.brand} to ChatGPT, Claude, Gemini or Grok. Your assistant prepares the letter, you read it and pay, and we print and mail it by USPS.")
