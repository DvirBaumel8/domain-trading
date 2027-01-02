"""How every page looks: the colours, the heron, the menu and the footer. The scripts (`form.js`, `drive.js`: "Choose from Google Drive", `seen.js`) and the one font come from us; nothing from outside."""
import hashlib
import json
from html import escape as e
from pathlib import Path

import config

_VER = {}


def ver(name, text=None):
    """A short mark of a script or of the styles, put into its address (`/form.js?v=...`). They are kept an hour by browsers and caches, so a new build gets a new address, or people run the old script."""
    if name not in _VER:
        _VER[name] = hashlib.sha256(text.encode() if text is not None else (Path(__file__).parent / name).read_bytes()).hexdigest()[:10]
    return _VER[name]


HERON = ('<svg class="heron" viewBox="0 0 64 64" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">'
         '<path stroke-width="4.6" d="M31 34c9-3 7-9 2-13-4-3-3-9 3-10"/><path stroke-width="2.4" d="M24 43v16M30 42l2 17"/></g>'
         '<path fill="currentColor" d="M36 6.500c3 0 5 1.500 6 3.500L56 13.500 41.500 15c-1.500 1.500-3 2-5 2zM36 30c-3-3-10-3-16 2C14 37 9 42 3 46c10 2 20 1 26-2 6-3 9-9 7-14z"/>'
         '<path fill="var(--coral)" d="M45 17h16v11H45z"/><path fill="none" stroke="#fff" stroke-width="1.400" d="m45.700 18 7.300 5.500 7.300-5.500"/></svg>')
ICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -2 72 72"><style>:root{--coral:#ff8d66}</style><rect x="-4" y="-2" width="72" height="72" rx="16" fill="#133f3d"/>'
        f'<g color="#fff">{HERON}</g></svg>')

CSS = """@font-face{font-family:"Young Serif";src:url(/young-serif.woff2) format("woff2");font-display:swap}
:root{--ink:#16302f;--soft:#506362;--paper:#fff;--bg:#fbf8f1;--line:#dfe0d6;--deep:#133f3d;--coral:#ff8d66;--mist:#dcebe6;--bad:#b3372b;--head:"Young Serif",Georgia,serif}
*{box-sizing:border-box}html{scroll-padding-top:16px}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:#0f5f59}.wrap{max-width:720px;margin:0 auto;padding:30px 18px 50px}.wide-page .wrap{max-width:1080px}
.top{max-width:1080px;margin:0 auto;padding:14px 18px;display:flex;flex-wrap:wrap;gap:6px 22px;align-items:center;justify-content:space-between}
.brand{display:flex;align-items:center;gap:8px;font:21px var(--head);color:var(--deep);text-decoration:none}.heron{width:38px;height:38px;flex:none}
nav{display:flex;gap:4px 18px}nav a{color:var(--ink);text-decoration:none;font-size:16px;padding:8px 0}nav a:hover{text-decoration:underline}
h1{font:400 clamp(31px,6.500vw,46px)/1.12 var(--head);margin:0 0 14px;text-wrap:balance}h2{font:400 26px/1.2 var(--head);margin:46px 0 12px;text-wrap:balance}h3{font:400 19px/1.3 var(--head);margin:0 0 6px}.lead{font-size:19px;color:var(--soft);margin:0 0 22px;max-width:60ch}
.hero{background:var(--deep);color:#fff;border-radius:24px;padding:clamp(28px,5vw,60px) clamp(20px,5vw,56px);display:grid;grid-template-columns:1.150fr 1fr;gap:34px;align-items:center;overflow:hidden}.hero h1{font-size:clamp(35px,5.400vw,56px)}.hero .lead{color:#d2e4df}
.go{display:flex;flex-wrap:wrap;gap:12px}.facts{list-style:none;display:flex;flex-wrap:wrap;gap:4px 20px;padding:0;margin:22px 0 0;font-size:15px;color:#d2e4df}.facts.dark{color:var(--soft);margin:-8px 0 22px}.facts li{margin:0}.facts li:before{content:"\\2713\\00a0";color:var(--coral)}
.btn{display:inline-block;background:var(--coral);color:#2b1108;border:0;border-radius:10px;padding:14px 22px;font:600 17px system-ui,sans-serif;text-decoration:none;cursor:pointer}.btn:hover{background:#ff9f7d}.btn.two{background:none;color:#fff;box-shadow:inset 0 0 0 2px #7fa8a1}.btn.two:hover{background:#1d5350}.btn.line{background:none;color:var(--ink);box-shadow:inset 0 0 0 2px var(--deep)}.btn.line:hover{background:var(--mist)}.ways{display:grid;gap:10px}.wide{width:100%;text-align:center}
a:focus-visible,summary:focus-visible,.btn:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid #e0a63b;outline-offset:2px}
.art{position:relative;height:330px}.sheet{position:absolute;inset:0 26px auto 10px;height:250px;background:#fff;color:var(--ink);border-radius:4px;transform:rotate(3deg);padding:24px;font:13px/1.55 Georgia,serif;box-shadow:0 14px 34px #0005}.sheet p{margin:0 0 9px}
.env{position:absolute;left:0;right:0;bottom:0;height:142px;background:#f4e6cf;border-radius:6px;transform:rotate(-3deg);box-shadow:0 14px 30px #0005;color:var(--ink);font:13px/1.45 Georgia,serif;padding:14px 16px}.env b{position:absolute;left:31%;top:62px;font-weight:400;font-size:15px}.env i{position:absolute;right:14px;top:14px;width:56px;height:64px;border:2px dashed #fff;background:var(--deep);color:#fff;display:grid;place-items:center}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr));gap:14px}.tile{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:18px;color:var(--ink);text-decoration:none;display:block}a.tile:hover{border-color:var(--deep)}.tile p{margin:0;color:var(--soft);font-size:15px}.num{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--mist);font-weight:650;margin-bottom:10px}
.card{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:20px;margin:16px 0}.card h2,.tile h2{font-size:22px;margin-top:0}a.tile h2{font-size:19px;line-height:1.3;margin-bottom:6px}
label{display:block;font-weight:600;font-size:15px;margin:12px 0 4px}input,select,textarea{width:100%;font:inherit;padding:11px;border:1px solid #9fada8;border-radius:8px;background:#fff;color:var(--ink)}input,select{height:50px}input[type=file]{height:auto;padding:26px 16px;border:2px dashed #9fada8;border-radius:12px;background:var(--bg);cursor:pointer}input[type=file]:hover{border-color:var(--deep)}input::file-selector-button{font:600 16px system-ui,sans-serif;background:var(--deep);color:#fff;border:0;border-radius:9px;padding:12px 18px;margin-right:14px;cursor:pointer}.photos{list-style:none;padding:0;margin:12px 0 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}.photos li{margin:0;border:1px solid var(--line);border-radius:12px;padding:8px;text-align:center}.photos img{width:100%;height:170px;object-fit:contain;background:var(--mist);border-radius:8px}.photos div{display:flex;flex-wrap:wrap;justify-content:center;gap:0}.photos button{border:0;background:none;color:#0f5f59;font:600 14px system-ui,sans-serif;text-decoration:underline;padding:11px 4px;cursor:pointer}.btn:disabled{opacity:.65;cursor:progress}.places.list a{display:inline;padding:0}.places.list li{padding:12px 0}.record{max-width:440px;margin:0}.record dt{font-size:14px}.record dd{color:var(--ink);font-size:15px}.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:14px 34px;align-items:center}.fine{color:#0f5f59;font-weight:600;margin:8px 0 0}.search{background:var(--paper);border:1px solid var(--line);border-radius:18px;padding:20px 22px;margin:18px 0 0}.search label{font:400 24px var(--head);margin:0 0 10px}.search input{height:56px;font-size:18px;border-radius:10px;border-width:2px}.search .list{margin-top:8px}.live{align-self:start}.live summary{border:0}.blank{color:#62726e}.live summary small{display:block;font:400 15px system-ui,sans-serif;color:var(--soft)}.live[open] summary span{display:none}@media(max-width:999px){.live summary{background:var(--mist);border-radius:10px;padding:13px 16px}}.mine{background:#ffeadf;border-radius:4px;padding:1px 4px;box-decoration-break:clone;-webkit-box-decoration-break:clone}.own{white-space:pre-wrap}[hidden]{display:none!important}
summary{font:400 18px var(--head);padding:13px 0;cursor:pointer}details{border-top:1px solid var(--line)}details p{margin:0 0 16px}.known{border:0}.known summary{font-family:inherit;font-size:17px;line-height:1.5;display:flex;justify-content:space-between;gap:16px;padding:0 0 6px;list-style:none}.known summary::-webkit-details-marker{display:none}.list{list-style:none;padding:0;margin:0}.list li{margin:0;border-top:1px solid var(--line)}.list li:first-child{border:0}.list a{display:block;padding:11px 0}.list.card{padding:8px 20px}
.row{display:grid;grid-template-columns:120px 92px 1fr;gap:10px;align-items:end}.opt{display:flex;gap:12px;align-items:flex-start;border:1px solid var(--line);border-radius:9px;padding:13px;margin:10px 0;font-weight:400}.opt input{accent-color:var(--deep);flex:none;width:20px;height:20px;margin-top:3px}.opt b{display:block}.opt i{margin-left:auto;font-style:normal;font-weight:650;font-size:18px}
.bar{position:fixed;z-index:5;left:0;right:0;bottom:0;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 18px calc(10px + env(safe-area-inset-bottom));background:var(--paper);border-top:1px solid var(--line);box-shadow:0 -6px 20px #0000001a}.bar[hidden]{display:none}.bar p{margin:0;line-height:1.3}.bar b,.bar span{display:block;white-space:nowrap}.bar span{font-size:15px;color:var(--soft)}.bar .btn{white-space:nowrap;flex:0 1 180px;text-align:center;padding:14px 12px}
@media(min-width:761px){.bar{left:auto;right:24px;bottom:24px;gap:22px;padding:14px 14px 14px 20px;background:var(--deep);color:#fff;border:0;border-radius:16px;box-shadow:0 12px 34px #0000003d}.bar span{color:#d2e4df}.bar .btn{flex:none;padding:14px 20px}}
.social{display:flex;gap:10px}footer .social a{display:grid;place-items:center;width:44px;height:44px;border-radius:50%;box-shadow:inset 0 0 0 1px #7fa8a1;color:#fff}footer .social a:hover{background:#1d5350}.social svg{width:24px;height:24px}
.opt>span{flex:1;min-width:0}.who{list-style:none;padding:0;margin:0 0 10px}.who li{display:grid;grid-template-columns:1fr auto;gap:4px 14px;align-items:start;border-bottom:1px solid var(--line);padding:12px 0;margin:0}.who i{text-align:right;font-style:normal;font-weight:650}.who em{font-style:normal;color:var(--bad);grid-column:1/-1}.who form{margin:0;grid-column:2;text-align:right}#who .btn{margin-top:14px}.who span{grid-row:1/span 2}.link{background:none;border:0;padding:9px 0;font:inherit;color:var(--deep);text-decoration:underline;cursor:pointer}#who details{border:0}#who summary small{display:block;font:400 15px system-ui,sans-serif;color:var(--soft)}.pick-me{display:block;width:max-content;font-style:normal;font-size:13px;font-weight:600;background:var(--mist);color:var(--deep);border-radius:20px;padding:2px 10px;margin:4px 0}
.look{background:#fff3cf;border-color:#e0c36a}.look ul{margin:6px 0}.err{color:var(--bad);font-size:14px;margin:4px 0 0}.soft{color:var(--soft);font-size:15px}.cards{text-align:center;margin:10px 0 0}.demo{background:#ffe9a8;color:#3a2c00;padding:8px 18px;text-align:center;font-size:15px}
.letter{background:#fff;border:1px solid var(--line);box-shadow:0 10px 26px #0002;padding:clamp(20px,6vw,48px);font:16px/1.6 Georgia,serif;overflow-wrap:anywhere}.letter p:empty{height:.6em;margin:0}.letter address{font-style:normal;margin-bottom:22px}address{font-style:normal}
.steps{display:flex;list-style:none;padding:0;margin:0 0 24px;gap:8px}.steps li{flex:1;margin:0;border-top:5px solid var(--line);padding-top:8px;font-size:14px;color:var(--soft)}.steps .on{border-color:var(--coral);color:var(--ink);font-weight:600}
.envelope{display:grid;grid-template-columns:1fr auto;background:var(--paper);border:1px solid var(--line);border-radius:6px;padding:18px;margin:20px 0;max-width:560px;font:14px/1.5 ui-monospace,monospace;box-shadow:0 2px 8px rgba(0,0,0,.08)}.envelope p{margin:0;font-size:inherit}.envelope b{border:1px dashed currentColor;padding:14px 6px;align-self:start;font-size:13px}.envelope p:last-child{grid-column:1/-1;justify-self:center;margin:26px 0 18px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:480px;background:var(--paper)}th,td{text-align:left;padding:13px 14px;border-bottom:1px solid var(--line);font-weight:400;vertical-align:top}thead th{font-size:15px;color:var(--soft)}td{font-weight:650;font-size:18px;white-space:nowrap}
dl{margin:0 0 14px}dt{font-weight:650;margin-top:12px}dd{margin:2px 0 0;color:var(--soft)}ol,ul{padding-left:22px}li{margin:7px 0}footer{background:var(--deep);color:#d2e4df;font-size:15px;margin-top:30px}footer .in{max-width:1080px;margin:0 auto;padding:34px 18px 40px}footer a{color:#fff;display:block;padding:6px 0}footer .cols{display:grid;grid-template-columns:2fr 1fr 1fr;gap:24px}footer .brand{color:#fff;display:flex}footer a.in-line{display:inline;padding:0}footer h2{font:600 15px system-ui,sans-serif;margin:0 0 4px;color:#d2e4df}
@media(min-width:1000px){.tap{display:none}.beside{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,470px);gap:0 34px}.beside>div{grid-column:1}.live{grid-column:2;grid-row:1/span 2;position:sticky;top:18px;border:0;margin-top:16px}.live .letter{padding:34px;font-size:15px;max-height:calc(100vh - 100px);overflow:auto}}@media(max-width:560px){.row{grid-template-columns:1fr 1fr}.row>:nth-child(3){grid-column:1/-1}}@media(max-width:760px){.hero{grid-template-columns:1fr}.art{height:300px;margin-top:6px}.hero .btn{flex:1 1 100%;text-align:center}footer .cols{grid-template-columns:1fr 1fr}footer .cols>div:first-child{grid-column:1/-1}.brand{font-size:19px;gap:6px}.top{gap:0 8px}nav{gap:12px}nav a{font-size:15px}.wrap{padding-top:14px}table{min-width:0}thead{display:none}tr{display:block;border-bottom:1px solid var(--line);padding:12px 14px}tbody th{display:block;border:0;padding:0 0 6px;font:400 18px/1.3 var(--head)}td{display:flex;justify-content:space-between;gap:12px;border:0;padding:5px 0;white-space:normal}td:before{content:attr(data-name);font-weight:400;font-size:16px}}
.compare td{font-weight:400;white-space:normal}.compare .ours{background:var(--mist)}@media(max-width:760px){.compare.card{padding:4px 0}.compare.many tr{display:grid;grid-template-columns:repeat(4,1fr);gap:0 8px}.compare.two tr{grid-template-columns:1fr 1fr}.compare tbody th{grid-column:1/-1}.compare.many td{display:block;padding:3px 0}.compare td:before{display:block;font-size:14px;color:var(--soft)}}th a,.many td a{display:inline-block;padding:9px 0}.many th,.many td{vertical-align:middle;padding:5px 14px;height:44px}.short{display:none}@media(max-width:760px){.large{display:none}.many tr{padding:6px 14px}.many th,.many td{height:auto;padding:3px 0}.many td{align-items:center}.many td.each{display:none}.many td.short{display:flex;font-weight:400;font-size:17px;text-align:right}}@media(max-width:375px){.brand{font-size:17px;gap:4px}.heron{width:31px;height:31px}nav{gap:9px}nav a{font-size:14px;padding:10px 0}}"""


def contact(cfg, words="", subject=""):
    return f'<a class="in-line" href="mailto:{e(cfg.contact)}{"?subject=" + e(subject.replace(" ", "%20")) if subject else ""}">{e(words or cfg.contact)}</a>'


def behind(cfg):
    """Who runs the site, in words Dvir approved on 31 Dec 2026, for the footer and Contact. They change only with his yes."""
    return f"{e(cfg.brand)} is a small independent service, run by its founder, Dvir. Your letter is printed and mailed inside the United States."


def dollars(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def questions(asked):
    return "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in asked)


def steps(names, done):
    """Where the customer is: `done` names are behind or now."""
    return '<ol class="steps">' + "".join(f'<li{" class=on" if i < done else ""}>{e(n)}</li>' for i, n in enumerate(names)) + "</ol>"


SIGNS = {        # drawn here in one line style, so that they sit with the heron
    "YouTube": '<rect x="2.500" y="5.500" width="19" height="13" rx="4"/><path d="m10.200 9.300 5 2.700-5 2.700z" fill="currentColor"/>',
    "Instagram": '<rect x="3.500" y="3.500" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="16.800" cy="7.200" r=".7" fill="currentColor"/>',
    "TikTok": '<path d="M13.500 3.500v11.300a3.700 3.700 0 1 1-3.700-3.700M13.500 3.500c.3 2.800 2.200 4.700 5 4.900"/>'}


def social():
    links = "".join(f'<a href="{e(config.SOCIAL[n])}" rel="me noopener" aria-label="{n}"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.700" stroke-linecap="round" stroke-linejoin="round">{SIGNS[n]}</svg></a>'
                    for n in config.SOCIAL_SHOWN)
    return f'<p class="social">{links}</p>' if links else ""


NO_BAR = ("/help", "/contact", "/terms", "/privacy", "/assistants", "/cancel", "/cancel-policies")      # people come here to read, to ask or to pick from a list


def page(cfg, title, body, index=False, about="", path="", wide=False, script=False, data=None, bar=None):
    demo = "" if cfg.live else '<div class="demo">Demo: nothing is charged and no letter is mailed.</div>'
    robots = '<meta name="robots" content="max-image-preview:large">' if index and cfg.live else '<meta name="robots" content="noindex">'
    share = f'<meta property="og:title" content="{e(title)}"><meta property="og:image" content="{e(cfg.base_url)}/card.png"><meta property="og:site_name" content="{e(cfg.brand)}"><meta name="twitter:card" content="summary_large_image">' if index and path else ""
    share += f'<script type="application/ld+json">{json.dumps(data).replace("<", chr(92) + "u003c")}</script>' if data else ""       # facts for search engines, not a program
    more = (f'<meta name="description" content="{e(about)}">' if about else "") + (f'<link rel="canonical" href="{e(cfg.base_url + path)}">' if path and index else "") + ('<link rel="ai-catalog" href="/.well-known/ai-catalog.json" type="application/ai-catalog+json">' if index else "")
    if bar is None and index and path not in NO_BAR:
        bar = ("Mail a real letter", f"From {dollars(min(config.PRICES.values()))}, once", "/upload", "Mail a file")
    stay = f'<div class="bar" hidden><p><b>{e(bar[0])}</b><span>{e(bar[1])}</span></p><a class="btn" href="{bar[2]}">{e(bar[3])}</a></div>' if bar else ""
    brand = f'<a class="brand" href="/">{HERON}{e(cfg.brand)}</a>'
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)}</title>{robots}{more}{share}<link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="stylesheet" href="/style.css?v={ver("style.css", CSS)}"></head>'
            f'<body{" class=wide-page" if wide else ""}>{demo}<header class="top">{brand}<nav aria-label="Main"><a href="/prices">Prices</a><a href="/help">Help</a><a href="/contact">Contact</a></nav></header>'
            f'<div class="wrap"><main>{body}</main></div><footer><div class="in"><div class="cols"><div>{brand}<p>{behind(cfg)}</p><p>We are not a law firm, and we are not connected to the companies you write to.</p>'
            f'<p>Questions: {contact(cfg)}</p>{social()}</div><div><h2>Send</h2><a href="/upload">Mail a file</a><a href="/letter">Write a letter</a><a href="/certified-mail">Certified Mail</a><a href="/assistants">With an AI assistant</a><a href="/prices">Prices</a></div>'
            f'<div><h2>Help</h2><a href="/help">Questions</a><a href="/contact">Contact</a><a href="/terms">Terms and refunds</a><a href="/privacy">Privacy</a></div></div></div></footer>{stay}{f'<script src="/form.js?v={ver("form.js")}" defer></script>' if script or bar else ''}<script src="/seen.js?v={ver("seen.js")}" defer></script><script src="/agent.js?v={ver("agent.js")}" defer></script></body></html>')
