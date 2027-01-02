// What visitors do on our pages, for us only (insight.py; the privacy page says it in plain words). No cookie, no private order link, nothing typed except the words in the letter search box.
// Off when the browser asks not to be tracked, in an automated browser, and after a visit to a page with ?off=1.
(() => {
  const q = new URLSearchParams(location.search);
  try {
    if (q.has('off')) { localStorage.setItem('off', '1'); document.getElementById('counted')?.replaceChildren('Done: this browser is not counted.'); }
    if (q.has('on')) localStorage.removeItem('off');
    if (localStorage.getItem('off')) return;
  } catch { /* storage closed: go on */ }
  if (top !== window) return;                         // our own replay shows the page in a frame (journey.py)
  if (navigator.globalPrivacyControl || navigator.doNotTrack === '1' || navigator.webdriver) return;
  const clean = (path) => path.replace(/^\/order\/[^/]+/, '/order').slice(0, 80);
  const host = (url) => { try { return new URL(url).host; } catch { return ''; } };
  const label = (el) => {
    if (el.closest('.bar')) return 'bar: ' + clean(el.pathname);
    if (el.tagName === 'SUMMARY') return 'open: ' + el.textContent.slice(0, 80);
    if (el.tagName === 'BUTTON') return 'button: ' + el.textContent.replace(/\$[\d.]+/, '$').slice(0, 40);
    if (el.protocol === 'mailto:') return 'mail to us';
    return el.host === location.host ? clean(el.pathname) : 'out: ' + el.host;
  };
  // The path through one page: [tenths of a second, what, across (0-1000), down (pixels), words]. m mouse, k click, x click on a thing that does nothing, s scroll, f into a field, o out of it
  // (1: something is in it, 0: empty), a away to another window, b back. The words are ours: a button, or the heading above. Never what somebody typed.
  let v, began = Date.now(), moves = 0;
  const mark = (what, x = 0, y = 0, words = '') => {
    if (what === 'm' ? moves++ < 500 : v.tr.length - Math.min(moves, 500) < 250) v.tr.push([Math.round((Date.now() - began) / 100), what, Math.round(x), Math.round(y), ...(words === '' ? [] : [words])]);
  };
  const across = (x) => x / document.documentElement.clientWidth * 1000;
  const near = (el) => {
    if (location.pathname.startsWith('/order')) return el.tagName.toLowerCase();
    const above = [...document.querySelectorAll('main h1,main h2')].filter((h) => h === el || h.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING).pop();
    return el.tagName.toLowerCase() + ', ' + (above ? above.textContent.slice(0, 60) : 'top of the page');
  };
  const start = (fresh) => {
    v = { id: crypto.randomUUID(), p: clean(location.pathname), r: fresh && host(document.referrer) !== location.host ? host(document.referrer) : '',
      us: q.get('utm_source') || '', um: q.get('utm_medium') || '', uc: q.get('utm_campaign') || '', w: innerWidth, h: innerHeight,
      t: matchMedia('(pointer: coarse)').matches ? 1 : 0, l: navigator.language, z: Intl.DateTimeFormat().resolvedOptions().timeZone,
      s: 0, d: 0, f: {}, last: '', c: [], sv: '', b: 0, q: '', n: 0, lcp: 0, tt: 0, e: 0, tr: [], ht: 0, bad: document.querySelectorAll('[aria-invalid]').length };
  };
  start(true);
  mark('s', 0, scrollY);
  let away = document.hidden;                            // opened in the background: when it was drawn says nothing about our speed
  let since = document.hidden ? 0 : Date.now(), field = '', at = 0, taps = [];
  const nav = performance.getEntriesByType('navigation')[0];
  const leaveField = () => { if (field) v.f[field] = Math.round((v.f[field] || 0) + (Date.now() - at) / 1000); field = ''; };
  const send = () => {
    if (since) { v.s += (Date.now() - since) / 1000; since = document.hidden ? 0 : Date.now(); }
    v.ht = document.documentElement.scrollHeight;
    if (nav) v.tt = Math.round(nav.responseStart);
    navigator.sendBeacon('/seen', JSON.stringify({ ...v, s: Math.round(v.s) }));
  };
  try { new PerformanceObserver((list) => { for (const x of list.getEntries()) if (!away) v.lcp = Math.round(x.startTime); }).observe({ type: 'largest-contentful-paint', buffered: true }); } catch { /* old browser */ }
  const deep = () => { v.d = Math.max(v.d, Math.min(100, Math.round((scrollY + innerHeight) / document.documentElement.scrollHeight * 100))); };
  let scrolled = 0, moved = 0;
  addEventListener('scroll', () => { deep(); clearTimeout(scrolled); scrolled = setTimeout(() => mark('s', 0, scrollY), 150); }, { passive: true });
  addEventListener('pointermove', (ev) => { if (ev.pointerType === 'mouse' && Date.now() - moved > 200) { moved = Date.now(); mark('m', across(ev.pageX), ev.pageY); } }, { passive: true });
  addEventListener('error', () => { v.e += 1; });
  addEventListener('focusin', (ev) => { leaveField(); if (ev.target.form && ev.target.name) { field = v.last = ev.target.name; at = Date.now(); v.f[field] = v.f[field] || 0; mark('f', 0, 0, field); } });
  addEventListener('focusout', (ev) => { if (field) mark('o', ev.target.value ? 1 : 0, 0, field); leaveField(); });
  addEventListener('change', (ev) => { if (ev.target.name === 'service') v.sv = ev.target.value; });
  addEventListener('submit', () => { v.b = 1; });
  document.getElementById('find')?.addEventListener('input', (ev) => { if (ev.target.value.length > 2) { v.q = ev.target.value; v.n = +ev.target.dataset.hits || 0; } });
  addEventListener('click', (ev) => {
    const el = ev.target.closest('a,button,summary'), now = Date.now();
    if (el && v.c.length < 40) v.c.push(label(el));
    if (ev.detail || el) mark(el || ev.target.closest('input,select,textarea,label') ? 'k' : 'x', across(ev.pageX), ev.pageY, el ? label(el) : ev.target.closest('input,select,textarea,label') ? 'form' : near(ev.target));
    taps = [...taps.filter((x) => now - x < 1000), now];
    if (taps.length === 4 && !ev.target.closest('input,select,textarea') && v.c.length < 40) v.c.push('angry taps');
  });
  addEventListener('visibilitychange', () => { if (!document.hidden) { since = Date.now(); mark('b'); } else { away = true; if (since) { leaveField(); mark('a'); send(); } } });
  addEventListener('pagehide', () => { if (since) { leaveField(); send(); } since = 0; });
  addEventListener('pageshow', (ev) => { if (ev.persisted) { began = Date.now(); moves = 0; start(false); since = Date.now(); send(); } });
  setTimeout(() => { deep(); send(); }, 1500);          // a first sign of life, also when the end is never sent
})();
