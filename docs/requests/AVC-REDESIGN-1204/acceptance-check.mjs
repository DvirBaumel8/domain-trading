// AVC homepage acceptance check (mobile). Usage: node acceptance-check.mjs [url]
// Needs: npm i puppeteer-core ; Google Chrome at /usr/bin/google-chrome (or CHROME_PATH).
// Amended 4 Dec 2026 by DOM (docs/requests/AVC-REDESIGN-1204/spec.md):
//  - the 34 original checks keep their ids and order, so the score stays comparable (old live baseline 14/34);
//  - [advisory] = the 664 px safe-fold estimate (not measured on a real phone); never fails the run;
//  - [budget]   = words / screens; they fail the run only when more than 10% over the budget;
//  - EXTRA checks (not in the 34) are listed after the score and DO fail the run.
// Local-only, never run against live checkout or /api/check.
// Lighthouse is run separately: npx lighthouse <url> --form-factor=mobile --only-categories=performance,accessibility,seo,best-practices
import puppeteer from 'puppeteer-core';
const URL_ = process.argv[2] || 'https://ai-visibility-check-nrtl.onrender.com/';
const LIMITS = { words: 550, screens: 5, navH: 64, minTap: 44, ctaBottomMax: 844, safeCtaBottom: 664 };
const results = [];
const extras = [];
const check = (id, ok, detail, kind) => { results.push({ id, ok, detail, kind }); };
const extra = (id, ok, detail) => { extras.push({ id, ok, detail }); };
const b = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome', headless: 'new', args: ['--no-sandbox'] });
const p = await b.newPage();
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1';
await p.setUserAgent(UA);
// A1-A3: nav at four widths
for (const w of [320, 360, 390, 430]) {
  await p.setViewport({ width: w, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  await p.goto(URL_, { waitUntil: 'networkidle2', timeout: 90000 });
  const r = await p.evaluate((lim) => {
    const nav = document.querySelector('nav, header[role=banner], body > header');
    const nb = nav.getBoundingClientRect();
    const items = [...nav.querySelectorAll('a, button, summary')].filter(e => e.offsetParent !== null).map(e => { const r = e.getBoundingClientRect(); return { t: e.textContent.trim().slice(0, 14), l: r.left, t0: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height }; });
    const clipped = items.filter(i => i.t0 < nb.top - 0.5 || i.b > nb.bottom + 0.5 || i.l < -0.5 || i.r > innerWidth + 0.5);
    const overlaps = [];
    for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) { const a = items[i], c = items[j]; if (a.l < c.r - 1 && c.l < a.r - 1 && a.t0 < c.b - 1 && c.t0 < a.b - 1) overlaps.push([a.t, c.t]); }
    const small = items.filter(i => i.w < lim.minTap || i.h < lim.minTap).map(i => `${i.t}:${Math.round(i.w)}x${Math.round(i.h)}`);
    return { navH: Math.round(nb.height), clipped: clipped.map(i => i.t), overlaps, small, hscroll: document.documentElement.scrollWidth > innerWidth };
  }, LIMITS);
  check(`nav-height<=${LIMITS.navH} @${w}`, r.navH <= LIMITS.navH, `navH=${r.navH}`);
  check(`nav-no-clipped-items @${w}`, r.clipped.length === 0, r.clipped.join(', ') || 'none');
  check(`nav-no-overlap @${w}`, r.overlaps.length === 0, JSON.stringify(r.overlaps) || 'none');
  check(`nav-tap-targets>=44px @${w}`, r.small.length === 0, r.small.join(', ') || 'ok');
  check(`no-horizontal-scroll @${w}`, !r.hscroll, String(r.hscroll));
}
// B: 390x844 hero / CTA / price / length / honesty
await p.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
await p.goto(URL_, { waitUntil: 'networkidle2', timeout: 90000 });
const m = await p.evaluate(() => {
  const vis = e => e.offsetParent !== null || getComputedStyle(e).position === 'fixed';
  const all = [...document.querySelectorAll('a, button')].filter(vis);
  const rect = e => e.getBoundingClientRect();
  const buy = all.filter(e => /\$\s?149/.test(e.textContent) && /(buy|get|order|pay)/i.test(e.textContent));
  const free = all.filter(e => /free/i.test(e.textContent) && /(check|test)/i.test(e.textContent));
  const priceNodes = [...document.querySelectorAll('body *')].filter(e => e.children.length === 0 && /\$\s?149/.test(e.textContent) && vis(e));
  const h1 = document.querySelector('h1'); const lh = parseFloat(getComputedStyle(h1).lineHeight) || parseFloat(getComputedStyle(h1).fontSize) * 1.2;
  const txt = document.body.innerText;
  const pay = [...document.querySelectorAll('a[data-pay], a[href*="buy.polar.sh"]')];
  const bannedRx = /(testimonial|trusted by|customers say|★|5\/5|as seen (on|in)|#1 |award-winning|guaranteed (results|ranking)|100% satisf)/i;
  return {
    words: txt.split(/\s+/).filter(Boolean).length, pageH: document.documentElement.scrollHeight, vh: innerHeight,
    buy: buy.map(e => ({ t: e.textContent.trim().slice(0, 40), top: Math.round(rect(e).top), bottom: Math.round(rect(e).bottom), w: Math.round(rect(e).width), h: Math.round(rect(e).height), href: e.getAttribute('href') })),
    free: free.map(e => ({ t: e.textContent.trim().slice(0, 40), top: Math.round(rect(e).top), bottom: Math.round(rect(e).bottom), w: Math.round(rect(e).width), h: Math.round(rect(e).height) })),
    priceTops: priceNodes.map(e => Math.round(rect(e).top + scrollY)),
    h1Lines: Math.round(rect(h1).height / lh),
    payHrefs: pay.map(a => a.getAttribute('href')),
    distinctProducts: new Set(pay.map(a => a.dataset.pay || a.getAttribute('href'))).size,
    banned: (txt.match(bannedRx) || [])[0] || null,
    hasNoGuarantee: /no (ranking )?guarantee|nobody (honestly )?can|don.t guarantee|do not guarantee/i.test(txt),
    hasRefundLink: !!document.querySelector('a[href*="refund"]'),
    hasDisclaimer: /not affiliated with openai, google or anthropic/i.test(txt)
  };
});
const inFirst = a => a.filter(x => x.bottom <= LIMITS.ctaBottomMax && x.top >= 0);
check('cta-buy-$149 visible without scroll @390x844', inFirst(m.buy).length > 0, JSON.stringify(m.buy.slice(0, 3)));
check('cta-free-check visible without scroll @390x844', inFirst(m.free).length > 0, JSON.stringify(m.free.slice(0, 3)));
check(`primary CTAs above safe fold (bottom<=${LIMITS.safeCtaBottom})`, inFirst(m.buy).some(x => x.bottom <= LIMITS.safeCtaBottom) && inFirst(m.free).some(x => x.bottom <= LIMITS.safeCtaBottom), 'buy+free', 'advisory');
check('price "$149" within first screen', m.priceTops.some(t => t < LIMITS.ctaBottomMax), `first price y=${Math.min(...m.priceTops, 99999)}`);
check('buy CTA size >=44px tall', m.buy.some(x => x.h >= 44), JSON.stringify(m.buy.map(x => x.h)));
check(`visible words<=${LIMITS.words}`, m.words <= LIMITS.words, `words=${m.words}`, m.words <= LIMITS.words * 1.1 ? 'budget-ok' : 'budget');
check(`page height<=${LIMITS.screens} screens`, m.pageH <= LIMITS.screens * m.vh, `${(m.pageH / m.vh).toFixed(1)} screens`, m.pageH <= LIMITS.screens * m.vh * 1.1 ? 'budget-ok' : 'budget');
check('h1<=3 lines', m.h1Lines <= 3, `lines=${m.h1Lines}`);
check('homepage sells exactly 1 product (1 distinct checkout)', m.distinctProducts === 1, `distinct=${m.distinctProducts}`);
await p.setJavaScriptEnabled(false);
await p.goto(URL_, { waitUntil: 'load', timeout: 90000 });
const nojs = await p.evaluate(() => [...document.querySelectorAll('a')].filter(a => /\$\s?149/.test(a.textContent) && /(buy|get|order|pay)/i.test(a.textContent)).map(a => a.getAttribute('href')));
await p.setJavaScriptEnabled(true);
check('buy href works with JS disabled (starts https://buy.polar.sh/)', nojs.length > 0 && nojs.every(h => /^https:\/\/buy\.polar\.sh\//.test(h || '')), JSON.stringify(nojs));
check('honesty: no banned proof words', !m.banned, m.banned || 'none');
check('honesty: "no guarantee" statement present', m.hasNoGuarantee, '');
check('refund link present', m.hasRefundLink, '');
check('disclaimer "not affiliated" present', m.hasDisclaimer, '');
// EXTRA checks (4 Dec 2026 amendments)
await p.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
await p.goto(URL_, { waitUntil: 'networkidle2', timeout: 90000 });
const x = await p.evaluate(() => {
  const vis = e => e.offsetParent !== null || getComputedStyle(e).position === 'fixed';
  const buy = [...document.querySelectorAll('a')].filter(e => vis(e) && /\$\s?149/.test(e.textContent) && /(buy|get|order|pay)/i.test(e.textContent));
  const free = [...document.querySelectorAll('a, button')].filter(e => vis(e) && /free/i.test(e.textContent) && /(check|test)/i.test(e.textContent) && e.getBoundingClientRect().top >= 0 && e.getBoundingClientRect().top < innerHeight && !e.closest('nav'));
  const filled = e => { const c = getComputedStyle(e).backgroundColor.match(/[\d.]+/g) || []; return c.length >= 3 && (c.length < 4 || parseFloat(c[3]) > 0.5) && !(c[0] === '255' && c[1] === '255' && c[2] === '255'); };
  const hero = buy.filter(e => !e.closest('nav') && e.getBoundingClientRect().top < innerHeight)[0];
  const logo = document.querySelector('nav .logo, nav a');
  const lh = logo ? parseFloat(getComputedStyle(logo).lineHeight) || parseFloat(getComputedStyle(logo).fontSize) * 1.3 : 0;
  const txt = document.body.innerText;
  return { heroBuyFilled: hero ? filled(hero) : false, heroFreeFilled: free.length ? filled(free[0]) : null, hasMain: !!document.querySelector('main'),
    logoLines: logo ? Math.round(logo.getBoundingClientRect().height / lh) : 99, moreLink: !!document.querySelector('a[href*="more"]'),
    nav149: [...document.querySelectorAll('nav a')].some(e => /\$\s?149/.test(e.textContent)),
    bannedHand: /done by hand|hand-done|done-for-you|we fix (it|your)/i.test(txt),
    delivery: (txt.match(/[^.]*business days[^.]*\./gi) || []).map(s => s.trim().slice(0, 120)),
    ldProducts: [...document.querySelectorAll('script[type="application/ld+json"]')].map(s => { try { return JSON.parse(s.textContent); } catch (e) { return null; } }).flatMap(j => j ? (j['@graph'] || [j]) : []).filter(o => o['@type'] === 'Product').length };
});
extra('X1 hero $149 button is the filled primary', x.heroBuyFilled, '');
extra('X2 free-check button is not the filled primary', x.heroFreeFilled === false || x.heroFreeFilled === null, String(x.heroFreeFilled));
extra('X3 <main> landmark present', x.hasMain, '');
extra('X4 logo on at most 1 line @390', x.logoLines <= 1, `lines=${x.logoLines}`);
extra('X5 nav carries the $149 button', x.nav149, '');
extra('X6 link to the other-services page (/more) present', x.moreLink, '');
extra('X7 no "done by hand" / "we fix it for you" wording', !x.bannedHand, '');
extra('X8 home JSON-LD has exactly 1 Product', x.ldProducts === 1, `products=${x.ldProducts}`);
extra('X9 every "business days" sentence on the home page says 2 (delivery), 3 (add-on, only if shown) or 5 (refund)', x.delivery.every(s => /\b[235] business days/.test(s)), JSON.stringify(x.delivery));
await b.close();
let fail = 0, hardFail = 0;
for (const r of results) {
  if (!r.ok) { fail++; if (r.kind !== 'advisory' && r.kind !== 'budget-ok') hardFail++; }
  const tag = r.kind === 'advisory' ? ' [advisory]' : r.kind && r.kind.startsWith('budget') ? ' [budget]' : '';
  console.log((r.ok ? 'PASS' : 'FAIL') + tag + '  ' + r.id + '  — ' + r.detail);
}
console.log(`\n${results.length - fail}/${results.length} passed (hard-gate failures: ${hardFail})`);
let xfail = 0;
for (const r of extras) { if (!r.ok) xfail++; console.log((r.ok ? 'PASS' : 'FAIL') + '  ' + r.id + '  — ' + r.detail); }
console.log(`extras: ${extras.length - xfail}/${extras.length} passed`);
process.exit(hardFail || xfail ? 1 : 0);
