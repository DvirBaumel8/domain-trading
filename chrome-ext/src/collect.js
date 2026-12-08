// collectPageFacts runs inside the open tab (chrome.scripting.executeScript({ func })).
// It is ONE self-contained function: no imports, no outer variables, every helper nested inside,
// because executeScript serialises it. All requests are same-origin GETs with credentials omitted.
// It returns plain JSON: counts and short strings, never the HTML. It never throws.
// This file is the only one in the package that calls fetch.

/**
 * @param {Document} doc the rendered page
 * @param {typeof fetch} doFetch
 * @param {Location} loc
 */
export async function collectPageFacts(doc = document, doFetch = fetch, loc = location) {
  const TIMEOUT_MS = 8000;
  const PAGE_CAP = 3 * 1024 * 1024;
  const ROBOTS_CAP = 512 * 1024;
  const ROBOTS_PARSE_BYTES = 512000;
  const FILE_CAP = 64 * 1024;

  const cut = (s, n) => {
    const t = String(s == null ? '' : s);
    return t.length > n ? t.slice(0, n) : t;
  };

  // ---- one GET: 8 s limit for the request and the body, size cap, never throws
  async function get(url, cap, accept, manual) {
    const ctl = new AbortController();
    let timer;
    const timeout = new Promise((resolve) => {
      timer = setTimeout(() => {
        try { ctl.abort(); } catch (e) { /* ignore */ }
        resolve({ kind: 'timeout' });
      }, TIMEOUT_MS);
    });
    const work = (async () => {
      try {
        const init = { method: 'GET', credentials: 'omit', cache: 'no-store', redirect: manual ? 'manual' : 'follow', signal: ctl.signal };
        if (accept) init.headers = { Accept: accept };
        const res = await doFetch(url, init);
        if (manual && (res.type === 'opaqueredirect' || (res.status >= 300 && res.status <= 399))) {
          let location = '';
          try { location = String(res.headers.get('location') || ''); } catch (e) { /* unreadable */ }
          try { if (res.body && typeof res.body.cancel === 'function') res.body.cancel(); } catch (e) { /* ignore */ }
          return { kind: 'redirect', location };
        }
        let text = '';
        let truncated = false;
        if (res.body && typeof res.body.getReader === 'function') {
          const reader = res.body.getReader();
          const dec = new TextDecoder();
          let total = 0;
          for (;;) {
            const { done, value } = await reader.read();
            if (done) break;
            total += value.length;
            if (total > cap) {
              text += dec.decode(value.subarray(0, value.length - (total - cap)));
              truncated = true;
              try { await reader.cancel(); } catch (e) { /* ignore */ }
              break;
            }
            text += dec.decode(value, { stream: true });
          }
          text += dec.decode();
        } else {
          const all = await res.text();
          truncated = all.length > cap;
          text = truncated ? all.slice(0, cap) : all;
        }
        let contentType = '';
        try { contentType = String(res.headers.get('content-type') || '').toLowerCase(); } catch (e) { /* ignore */ }
        return { kind: 'ok', res, status: res.status, url: res.url ? String(res.url) : '', contentType, text, truncated };
      } catch (e) {
        return { kind: ctl.signal.aborted ? 'timeout' : 'error' };
      }
    })();
    const out = await Promise.race([work, timeout]);
    clearTimeout(timer);
    return out;
  }

  function originOf(u) {
    try { return new URL(u).origin; } catch (e) { return ''; }
  }
  function sameOrigin(u) {
    return originOf(u) === loc.origin;
  }
  function failState(r) {
    if (r.kind === 'redirect') return { state: 'error', reason: 'redirect' };
    return r.kind === 'timeout' ? { state: 'timeout', reason: 'timeout' } : { state: 'error', reason: 'blocked' };
  }

  // ---- one file request: robots.txt, llms.txt or a sitemap: redirect 'manual', so nothing is ever sent to another host.
  // A same-origin Location (readable in Node, never in Chrome) is followed by hand: at most 2 extra hops per file,
  // at most MAX_REQUESTS requests in the whole run. Anything else that redirects is { kind: 'redirect' }.
  const MAX_REQUESTS = 6;
  const MAX_HOPS = 2;
  let requests = 0;
  async function getFile(url, cap) {
    let target = url;
    for (let hop = 0; hop <= MAX_HOPS; hop++) {
      if (requests >= MAX_REQUESTS) return { kind: 'redirect' };
      requests++;
      const r = await get(target, cap, undefined, true);
      if (r.kind !== 'redirect') return r;
      let next = '';
      try { next = r.location ? new URL(r.location, target).href : ''; } catch (e) { next = ''; }
      if (!next || !sameOrigin(next)) return { kind: 'redirect' };
      target = next;
    }
    return { kind: 'redirect' };
  }

  // ---- robots.txt text to [key, value] lines (a copy of tokenize() and limitBytes() in robots.js; a test compares them)
  function limitBytes(text) {
    const bytes = new TextEncoder().encode(text);
    if (bytes.length <= ROBOTS_PARSE_BYTES) return text;
    let part = new TextDecoder().decode(bytes.subarray(0, ROBOTS_PARSE_BYTES));
    const nl = Math.max(part.lastIndexOf('\n'), part.lastIndexOf('\r'));
    part = nl >= 0 ? part.slice(0, nl) : '';
    return part;
  }
  function tokenize(text) {
    const out = [];
    const src = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
    for (const raw of src.split(/\r\n|\r|\n/)) {
      const hash = raw.indexOf('#');
      const line = hash >= 0 ? raw.slice(0, hash) : raw;
      const i = line.indexOf(':');
      if (i < 0) continue;
      out.push([line.slice(0, i).trim().toLowerCase(), line.slice(i + 1).trim()]);
    }
    return out;
  }

  // ---- main text: the same function for the raw and the rendered document
  function mainWords(d) {
    if (!d || !d.body) return 0;
    const body = d.body.cloneNode(true);
    const drop = 'script, style, noscript, template, svg, iframe, nav, header, footer, aside, form, [hidden], [aria-hidden=true]';
    body.querySelectorAll(drop).forEach((n) => n.remove());
    const root = body.querySelector('main, [role=main], article') || body;
    const tokens = String(root.textContent || '').split(/\s+/);
    let n = 0;
    for (const t of tokens) if (/[\p{L}\p{N}]/u.test(t)) n++;
    return n;
  }

  function pathKey(u) {
    try {
      const x = new URL(u, loc.href);
      const p = x.pathname.replace(/\/+$/, '');
      return x.origin + (p || '/');
    } catch (e) {
      return '';
    }
  }
  const pageKey = pathKey(loc.href);

  function jsonLd(d) {
    const out = { blocks: 0, invalid: 0, nodes: [] };
    const flat = [];
    const add = (v) => {
      if (Array.isArray(v)) { v.forEach(add); return; }
      if (!v || typeof v !== 'object') return;
      flat.push(v);
      if (Array.isArray(v['@graph'])) v['@graph'].forEach(add);
    };
    d.querySelectorAll('script[type]').forEach((s) => {
      if (String(s.getAttribute('type')).trim().toLowerCase() !== 'application/ld+json') return;
      out.blocks++;
      try { add(JSON.parse(s.textContent || '')); } catch (e) { out.invalid++; }
    });
    const text = (v) => typeof v === 'string' && v.trim() !== '';
    for (const n of flat) {
      if (out.nodes.length >= 50) break;
      const t = n['@type'];
      const types = (Array.isArray(t) ? t : [t]).filter((x) => typeof x === 'string').map((x) => cut(x.slice(x.lastIndexOf('/') + 1), 60));
      if (!types.length) continue;
      const a = n.address;
      const address = text(a) || (!!a && typeof a === 'object' && (text(a.streetAddress) || text(a.addressLocality)));
      out.nodes.push({ types, name: text(n.name), address: !!address, telephone: text(n.telephone) });
    }
    return out;
  }

  function extract(d) {
    const title = d.querySelector('title');
    const desc = d.querySelector('meta[name="description" i]');
    const canon = [];
    d.querySelectorAll('link[rel~="canonical" i]').forEach((l) => {
      const href = l.getAttribute('href');
      if (!href || !href.trim()) return;
      let abs = '';
      try { abs = new URL(href.trim(), loc.href).href; } catch (e) { return; }
      const key = pathKey(abs);
      canon.push({ href: cut(abs, 120), key: cut(key, 120), same: key === pageKey });
    });
    return {
      title: cut(title ? String(title.textContent || '').trim() : '', 120),
      descriptionLength: desc ? String(desc.getAttribute('content') || '').trim().length : 0,
      canonicals: canon.slice(0, 10),
      words: mainWords(d),
      jsonld: jsonLd(d),
    };
  }

  try {
    const origin = loc.origin;
    requests++;
    const [pageRes, robotsRes, llmsRes] = await Promise.all([
      get(loc.href, PAGE_CAP, 'text/html'),
      getFile(origin + '/robots.txt', ROBOTS_CAP),
      getFile(origin + '/llms.txt', FILE_CAP),
    ]);

    // ---- the open page's raw HTML and headers
    const page = { state: 'ok', status: 0 };
    let raw = null;
    const headers = { ok: false, xRobots: [] };
    if (pageRes.kind !== 'ok') {
      page.state = failState(pageRes).state;
    } else {
      page.status = pageRes.status;
      let finalUrl = null;
      try { finalUrl = pageRes.url ? new URL(pageRes.url) : null; } catch (e) { finalUrl = null; }
      const moved = finalUrl && (finalUrl.origin !== loc.origin || finalUrl.pathname !== loc.pathname);
      if (pageRes.status < 200 || pageRes.status > 299 || moved) {
        page.state = 'login';
      } else if (pageRes.truncated) {
        page.state = 'truncated';
      } else {
        try {
          const view = doc.defaultView || globalThis;
          const parsed = new view.DOMParser().parseFromString(pageRes.text, 'text/html');
          raw = extract(parsed);
          raw.metaRobots = [];
          parsed.querySelectorAll('meta[name]').forEach((m) => {
            const name = String(m.getAttribute('name')).trim().toLowerCase();
            if (['robots', 'googlebot', 'bingbot', 'applebot'].includes(name)) {
              raw.metaRobots.push({ name, content: cut(m.getAttribute('content') || '', 120) });
            }
          });
        } catch (e) {
          page.state = 'error';
        }
      }
      if (page.state === 'ok') {
        try {
          const v = pageRes.res.headers.get('x-robots-tag');
          headers.ok = true;
          if (v) headers.xRobots.push(cut(v, 300));
        } catch (e) { /* headers stay unreadable */ }
      }
    }

    // ---- robots.txt
    let robots;
    let sitemapUrls = [];
    const crossHosts = [];
    if (robotsRes.kind !== 'ok') {
      robots = failState(robotsRes);
    } else if (robotsRes.url && originOf(robotsRes.url) !== origin) {
      robots = { state: 'error', reason: 'redirect' };
    } else {
      const s = robotsRes.status;
      if (s === 200) {
        if (robotsRes.contentType.includes('html')) {
          robots = { state: 'html' };
        } else {
          const all = tokenize(limitBytes(robotsRes.text));
          const lines = [];
          for (const [k, v] of all) {
            if (k === 'user-agent' || k === 'allow' || k === 'disallow') lines.push([k, cut(v, 300)]);
            else if (k === 'sitemap' && v) sitemapUrls.push(v);
          }
          robots = { state: 'ok', lines };
        }
      } else if (s >= 500 || s === 429) {
        robots = { state: 'unreachable', status: s };
      } else {
        robots = { state: 'missing', status: s };
      }
    }

    // ---- llms.txt
    let llms;
    if (llmsRes.kind !== 'ok') {
      llms = failState(llmsRes);
    } else if (llmsRes.url && originOf(llmsRes.url) !== origin) {
      llms = { state: 'error', reason: 'redirect' };
    } else if (llmsRes.status >= 500) {
      llms = { state: 'error', reason: 'server', status: llmsRes.status };
    } else if (llmsRes.status === 200 && !llmsRes.contentType.includes('html') && llmsRes.text.trim() !== '') {
      llms = { state: 'found' };
    } else {
      llms = { state: 'missing' };
    }

    // ---- sitemap: listed same-origin ones (max 2) in order, then /sitemap.xml; stop at the first valid
    const candidates = [];
    for (const u of sitemapUrls) {
      let abs = '';
      try { abs = new URL(u, origin).href; } catch (e) { continue; }
      if (sameOrigin(abs)) {
        if (candidates.length < 2 && !candidates.some((c) => c.url === abs)) candidates.push({ url: abs, listed: true });
      } else {
        const h = cut(new URL(abs).host, 120);
        if (crossHosts.length < 3 && !crossHosts.includes(h)) crossHosts.push(h);
      }
    }
    const fallback = origin + '/sitemap.xml';
    if (!candidates.some((c) => c.url === fallback)) candidates.push({ url: fallback, listed: false });
    const tried = [];
    for (const c of candidates) {
      const r = await getFile(c.url, FILE_CAP);
      const entry = { url: cut(c.url, 120), listed: c.listed, state: 'invalid', status: 0 };
      if (r.kind !== 'ok') {
        entry.state = r.kind === 'timeout' ? 'timeout' : 'error';
        if (r.kind === 'redirect') entry.reason = 'redirect';
      } else if (r.url && originOf(r.url) !== origin) {
        entry.state = 'error';
      } else {
        entry.status = r.status;
        if (r.status === 200 && /<urlset|<sitemapindex/i.test(r.text)) entry.state = 'valid';
      }
      tried.push(entry);
      if (entry.state === 'valid') break;
    }

    return {
      v: 1,
      url: cut(loc.origin + loc.pathname, 120),
      host: cut(loc.host, 120),
      protocol: loc.protocol,
      path: cut(loc.pathname + (loc.search || ''), 300),
      page,
      headers,
      raw,
      rendered: extract(doc),
      robots,
      llms,
      sitemap: { tried, crossHosts },
    };
  } catch (e) {
    return { v: 1, failed: true };
  }
}
