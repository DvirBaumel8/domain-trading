// What visitors do on our pages, for us only (insight.py; the privacy page says it in plain words). No cookie, no private order link, nothing typed except the words in the letter search box.
// Off when the browser asks not to be tracked, in an automated browser, and after a visit to a page with ?off=1.
(() => {
  const q = new URLSearchParams(location.search);
  try {
    if (q.has('off')) { localStorage.setItem('off', '1'); document.getElementById('counted')?.replaceChildren('Done: this browser is not counted.'); }
    if (q.has('on')) localStorage.removeItem('off');
    if (localStorage.getItem('off')) return;
  } catch { /* storage closed: go on */ }
  if (navigator.globalPrivacyControl || navigator.doNotTrack === '1' || navigator.webdriver) return;
  const clean = (path) => path.replace(/^\/order\/[^/]+/, '/order').slice(0, 80);
  const host = (url) => { try { return new URL(url).host; } catch { return ''; } };
  const label = (el) => {
    if (el.tagName === 'SUMMARY') return 'open: ' + el.textContent.slice(0, 80);
    if (el.tagName === 'BUTTON') return 'button: ' + el.textContent.replace(/\$[\d.]+/, '$').slice(0, 40);
    if (el.protocol === 'mailto:') return 'mail to us';
    return el.host === location.host ? clean(el.pathname) : 'out: ' + el.host;
  };
  let v;
  const start = (fresh) => {
    v = { id: crypto.randomUUID(), p: clean(location.pathname), r: fresh && host(document.referrer) !== location.host ? host(document.referrer) : '',
      us: q.get('utm_source') || '', um: q.get('utm_medium') || '', uc: q.get('utm_campaign') || '', w: innerWidth, h: innerHeight,
      t: matchMedia('(pointer: coarse)').matches ? 1 : 0, l: navigator.language, z: Intl.DateTimeFormat().resolvedOptions().timeZone,
      s: 0, d: 0, f: {}, last: '', c: [], sv: '', b: 0, q: '', n: 0, lcp: 0, tt: 0, e: 0, bad: document.querySelectorAll('[aria-invalid]').length };
  };
  start(true);
  let since = document.hidden ? 0 : Date.now(), field = '', at = 0, taps = [];
  const nav = performance.getEntriesByType('navigation')[0];
  const leaveField = () => { if (field) v.f[field] = Math.round((v.f[field] || 0) + (Date.now() - at) / 1000); field = ''; };
  const send = () => {
    if (since) { v.s += (Date.now() - since) / 1000; since = document.hidden ? 0 : Date.now(); }
    if (nav) v.tt = Math.round(nav.responseStart);
    navigator.sendBeacon('/seen', JSON.stringify({ ...v, s: Math.round(v.s) }));
  };
  try { new PerformanceObserver((list) => { for (const x of list.getEntries()) v.lcp = Math.round(x.startTime); }).observe({ type: 'largest-contentful-paint', buffered: true }); } catch { /* old browser */ }
  const deep = () => { v.d = Math.max(v.d, Math.min(100, Math.round((scrollY + innerHeight) / document.documentElement.scrollHeight * 100))); };
  addEventListener('scroll', deep, { passive: true });
  addEventListener('error', () => { v.e += 1; });
  addEventListener('focusin', (ev) => { leaveField(); if (ev.target.form && ev.target.name) { field = v.last = ev.target.name; at = Date.now(); v.f[field] = v.f[field] || 0; } });
  addEventListener('focusout', leaveField);
  addEventListener('change', (ev) => { if (ev.target.name === 'service') v.sv = ev.target.value; });
  addEventListener('submit', () => { v.b = 1; });
  document.getElementById('find')?.addEventListener('input', (ev) => { if (ev.target.value.length > 2) { v.q = ev.target.value; v.n = +ev.target.dataset.hits || 0; } });
  addEventListener('click', (ev) => {
    const el = ev.target.closest('a,button,summary'), now = Date.now();
    if (el && v.c.length < 40) v.c.push(label(el));
    taps = [...taps.filter((x) => now - x < 1000), now];
    if (taps.length === 4 && !ev.target.closest('input,select,textarea') && v.c.length < 40) v.c.push('angry taps');
  });
  addEventListener('visibilitychange', () => { if (!document.hidden) since = Date.now(); else if (since) { leaveField(); send(); } });
  addEventListener('pagehide', () => { if (since) { leaveField(); send(); } since = 0; });
  addEventListener('pageshow', (ev) => { if (ev.persisted) { start(false); since = Date.now(); send(); } });
  setTimeout(() => { deep(); send(); }, 1500);          // a first sign of life, also when the end is never sent
})();
