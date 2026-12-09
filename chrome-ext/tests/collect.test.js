import { describe, it, expect, vi, afterEach } from 'vitest';
import { JSDOM } from 'jsdom';
import { collectPageFacts } from '../src/collect.js';
import { tokenize, limitBytes } from '../src/robots.js';
import { run, rowOf, makeFetch, renderedWindow, loadPage, loadRobots, ORIGIN, PAGE_URL } from './helpers.js';

afterEach(() => vi.useRealTimers());

const SITEMAP_OK = { body: '<urlset></urlset>', type: 'application/xml' };

describe('network (test 4 and gap 9)', () => {
  it('a full run asks only for the page, robots.txt, llms.txt and sitemaps, same-origin, GET, no cookies', async () => {
    const robots = [
      'Sitemap: https://example.test/s1.xml',
      'Sitemap: https://example.test/s2.xml',
      'Sitemap: https://example.test/s3.xml',
      'Sitemap: https://evil.test/s.xml',
    ].join('\n');
    const { log, facts } = await run('ssr-business.html', { robots, sitemap: { status: 404, body: 'x', type: 'text/html' } });
    expect(log.map((l) => l.url)).toEqual([
      PAGE_URL,
      ORIGIN + '/robots.txt',
      ORIGIN + '/llms.txt',
      ORIGIN + '/s1.xml',
      ORIGIN + '/s2.xml',
      ORIGIN + '/sitemap.xml',
    ]);
    expect(log.length).toBeLessThanOrEqual(6);
    for (const l of log) {
      expect(new URL(l.url).origin).toBe(ORIGIN);
      expect(l.init.method).toBe('GET');
      expect(l.init.credentials).toBe('omit');
    }
    expect(log[0].init.headers).toEqual({ Accept: 'text/html' });
    expect(facts.sitemap.crossHosts).toEqual(['evil.test']);
  });

  it('every shipped fixture run stays inside the list', async () => {
    for (const p of ['ssr-business.html', 'spa-empty-root.html', 'tiny-page.html', 'js-only-head.html']) {
      const { log } = await run(p);
      expect(log.length).toBeLessThanOrEqual(6);
      for (const l of log) expect(l.url.startsWith(ORIGIN + '/')).toBe(true);
    }
  });

  it('9: the sitemap check stops at the first valid candidate', async () => {
    const extra = { [ORIGIN + '/s1.xml']: SITEMAP_OK };
    const { log, analysis } = await run('ssr-business.html', { robots: 'Sitemap: https://example.test/s1.xml\nSitemap: https://example.test/s2.xml', extra });
    expect(log.map((l) => l.url)).toEqual([PAGE_URL, ORIGIN + '/robots.txt', ORIGIN + '/llms.txt', ORIGIN + '/s1.xml']);
    expect(analysis.rows.find((r) => r.id === 'sitemap').text).toBe('Sitemap found: https://example.test/s1.xml.');
  });
});

describe('time and size limits (test 5)', () => {
  it('a request that never answers ends at 8 s with timeout', async () => {
    const html = loadPage('ssr-business.html');
    const win = renderedWindow(html);
    const table = {
      [PAGE_URL]: { hang: true },
      [ORIGIN + '/robots.txt']: { hang: true },
      [ORIGIN + '/llms.txt']: { hang: true },
      [ORIGIN + '/sitemap.xml']: { hang: true },
    };
    vi.useFakeTimers();
    const p = collectPageFacts(win.document, makeFetch(table), win.location);
    await vi.advanceTimersByTimeAsync(7999);
    let settled = false;
    p.then(() => (settled = true));
    await vi.advanceTimersByTimeAsync(0);
    expect(settled).toBe(false);
    await vi.advanceTimersByTimeAsync(1);
    await vi.advanceTimersByTimeAsync(8000);
    const facts = await p;
    expect(facts.page.state).toBe('timeout');
    expect(facts.robots).toEqual({ state: 'timeout', reason: 'timeout' });
    expect(facts.llms.state).toBe('timeout');
    expect(facts.sitemap.tried[0].state).toBe('timeout');
  });

  it('a page past 3 MiB is cut and marked truncated', async () => {
    const big = '<html><body>' + 'a '.repeat(1600000) + '</body></html>';
    const { facts } = await run('ssr-business.html', { page: { body: big, type: 'text/html' } });
    expect(facts.page.state).toBe('truncated');
    expect(facts.raw).toBeNull();
  });

  it('robots.txt past its cap is cut: a rule before the cut applies, one after does not', async () => {
    const pad = '# ' + 'x'.repeat(98) + '\n';
    const text = 'User-agent: *\nDisallow: /early\n' + pad.repeat(6000) + 'Disallow: /late\n';
    const { facts } = await run('ssr-business.html', { robots: text });
    const values = facts.robots.lines.map((l) => l[1]);
    expect(values).toContain('/early');
    expect(values).not.toContain('/late');
  });

  it('a sitemap root after the first 64 KiB is not valid', async () => {
    const sitemap = { body: ' '.repeat(70000) + '<urlset></urlset>', type: 'application/xml' };
    const { facts } = await run('ssr-business.html', { sitemap });
    expect(facts.sitemap.tried.at(-1).state).toBe('invalid');
  });
});

describe('self-contained and plain (test 6 and gap 5)', () => {
  it('evaluated in a fresh window with no module scope it returns the same facts', async () => {
    const html = loadPage('ssr-business.html');
    const win = renderedWindow(html);
    const table = {
      [PAGE_URL]: { body: html, type: 'text/html', headers: { 'x-robots-tag': 'googlebot: nosnippet' } },
      [ORIGIN + '/robots.txt']: { body: loadRobots('robots-gotchas.txt'), type: 'text/plain' },
      [ORIGIN + '/sitemap.xml']: SITEMAP_OK,
    };
    const direct = await collectPageFacts(win.document, makeFetch(table), win.location);
    const fresh = new JSDOM('', { url: PAGE_URL, runScripts: 'outside-only' }).window;
    fresh.TextDecoder = TextDecoder; // a browser has these; jsdom does not
    fresh.TextEncoder = TextEncoder;
    const fn = fresh.eval('(' + collectPageFacts.toString() + ')');
    const viaEval = await fn(win.document, makeFetch(table), win.location);
    expect(JSON.parse(JSON.stringify(viaEval))).toEqual(direct);
    expect(direct.page.state).toBe('ok');
    expect(direct.headers.xRobots).toEqual(['googlebot: nosnippet']);
  });

  it('the result is JSON, holds no HTML and no string over 300 characters', async () => {
    const long = 'https://example.test/' + 'p'.repeat(500);
    const page = loadPage('ssr-business.html').replace('https://example.test/">', long + '">').replace('Example Dental Care |', 'T'.repeat(400) + ' |');
    const robots = 'User-agent: *\nDisallow: /' + 'z'.repeat(500) + '\nSitemap: ' + long + '\n';
    const { facts } = await run(page, { robots, extra: { [long]: SITEMAP_OK } });
    expect(JSON.parse(JSON.stringify(facts))).toEqual(facts);
    const strings = [];
    (function walk(v) {
      if (typeof v === 'string') strings.push(v);
      else if (Array.isArray(v)) v.forEach(walk);
      else if (v && typeof v === 'object') Object.values(v).forEach(walk);
    })(facts);
    expect(strings.length).toBeGreaterThan(10);
    for (const s of strings) {
      expect(s.length).toBeLessThanOrEqual(300);
      expect(s).not.toMatch(/<\/?[a-z]/i);
    }
    expect(facts.raw.title.length).toBe(120);
    expect(facts.raw.canonicals[0].href.length).toBe(120);
  });

  it('never throws', async () => {
    const facts = await collectPageFacts({}, () => 1, {});
    expect(facts).toEqual({ v: 1, failed: true });
  });

  it('its robots.txt tokenizer agrees with robots.js', async () => {
    for (const name of ['robots-gotchas.txt', 'robots-block-ai-training.txt', 'robots-partial.txt']) {
      const text = loadRobots(name);
      const { facts } = await run('ssr-business.html', { robots: text });
      const want = tokenize(limitBytes(text))
        .filter(([k]) => ['user-agent', 'allow', 'disallow'].includes(k));
      expect(facts.robots.lines).toEqual(want);
    }
    const big = 'User-agent: *\n' + '# x\n'.repeat(200000) + 'Disallow: /late\n';
    const { facts } = await run('ssr-business.html', { robots: big });
    expect(facts.robots.lines).toEqual(tokenize(limitBytes(big)).filter(([k]) => ['user-agent', 'allow', 'disallow'].includes(k)));
  });
});

describe('response handling (test 19)', () => {
  const state = async (spec) => (await run('ssr-business.html', { robots: spec })).facts.robots;

  it.each([404, 410, 401, 403, 400])('%i is missing', async (status) => {
    expect((await state({ status, body: 'x', type: 'text/plain' })).state).toBe('missing');
  });
  it.each([500, 503, 429])('%i is unreachable', async (status) => {
    expect(await state({ status, body: 'x' })).toEqual({ state: 'unreachable', status });
  });
  it('200 with text/html is html (no rules)', async () => {
    expect((await state({ body: 'User-agent: *\nDisallow: /', type: 'text/html' })).state).toBe('html');
  });
  it('a thrown fetch error is error (an abort at 8 s is timeout, see the time tests)', async () => {
    expect(await state({ throws: true })).toEqual({ state: 'error', reason: 'blocked' });
  });
  it('a redirect to another site is an error with its own reason', async () => {
    expect(await state({ body: 'x', url: 'https://other.test/robots.txt' })).toEqual({ state: 'error', reason: 'redirect' });
  });
});

describe('raw page behind a login (gap 6)', () => {
  it('a raw fetch that lands on /login is unavailable and the page rows are unknown', async () => {
    const { analysis, facts } = await run('ssr-business.html', { page: { body: '<html><title>Sign in</title></html>', type: 'text/html', url: ORIGIN + '/login' } });
    expect(facts.page.state).toBe('login');
    for (const id of ['meta-robots', 'js-text', 'title', 'meta-description', 'canonical', 'structured-data']) {
      const row = analysis.rows.find((r) => r.id === id);
      expect(row.status).toBe('unknown');
      expect(row.text).toContain('the page needs a login or redirected');
    }
  });
  it('a non-2xx raw response is also unavailable', async () => {
    const { facts } = await run('ssr-business.html', { page: { status: 302, body: '', type: 'text/html' } });
    expect(facts.page.state).toBe('login');
    const r = await run('ssr-business.html', { page: { status: 403, body: 'no', type: 'text/html' } });
    expect(r.facts.page.state).toBe('login');
  });
  it('a final url on another origin is unavailable', async () => {
    const { facts } = await run('ssr-business.html', { page: { body: 'x', type: 'text/html', url: 'https://sso.test/' } });
    expect(facts.page.state).toBe('login');
  });
});

const BOTS_TEXT = "Couldn't read robots.txt (it redirected to another site).";
const OPAQUE = { opaque: true };
const cross = (status) => ({ status, body: '', type: null, headers: { location: 'https://other.test/robots.txt' } });
const same = (to, status = 301) => ({ status, body: '', type: null, headers: { location: to } });
const urls = (log) => log.map((l) => l.url);
const noOther = (log) => expect(urls(log).filter((u) => !u.startsWith(ORIGIN))).toEqual([]);

describe('robots.txt redirects', () => {
  it('1: Chrome shape (opaqueredirect): 12 rows unknown, one robots request, no other origin', async () => {
    const { analysis, log } = await run('ssr-business.html', { robots: OPAQUE });
    const texts = analysis.rows.filter((r) => r.text === BOTS_TEXT);
    expect(texts.length).toBe(12);
    expect(texts.every((r) => r.status === 'unknown')).toBe(true);
    expect(urls(log).filter((u) => u.endsWith('/robots.txt'))).toEqual([ORIGIN + '/robots.txt']);
    noOther(log);
    expect(log.find((l) => l.url.endsWith('/robots.txt')).init.redirect).toBe('manual');
  });

  for (const st of [301, 302, 307, 308]) {
    it(`2: Node shape ${st} with a cross-host Location`, async () => {
      const { analysis, log } = await run('ssr-business.html', { robots: cross(st) });
      expect(analysis.rows.filter((r) => r.text === BOTS_TEXT).length).toBe(12);
      expect(urls(log).filter((u) => u.endsWith('/robots.txt'))).toEqual([ORIGIN + '/robots.txt']);
      noOther(log);
    });
  }

  it('3: a same-host redirect with a readable Location is followed', async () => {
    const rules = { body: 'User-agent: GPTBot\nDisallow: /\n', type: 'text/plain' };
    const direct = await run('ssr-business.html', { robots: rules });
    const via = await run('ssr-business.html', {
      robots: same('/robots-new.txt'),
      extra: { [ORIGIN + '/robots-new.txt']: rules },
    });
    expect(via.analysis.rows.map((r) => [r.id, r.status])).toEqual(direct.analysis.rows.map((r) => [r.id, r.status]));
    expect(urls(via.log)).toContain(ORIGIN + '/robots-new.txt');
  });
});

describe('llms.txt redirects', () => {
  it('opaqueredirect', async () => {
    const { analysis, log } = await run('ssr-business.html', { llms: OPAQUE });
    expect(rowOf(analysis, 'llms-txt').text).toBe("Couldn't check llms.txt (it redirected to another site).");
    expect(urls(log).filter((u) => u.endsWith('/llms.txt')).length).toBe(1);
    noOther(log);
  });
  it('cross-host Location', async () => {
    const { analysis, log } = await run('ssr-business.html', { llms: cross(302) });
    expect(rowOf(analysis, 'llms-txt').text).toBe("Couldn't check llms.txt (it redirected to another site).");
    noOther(log);
  });
  it('same-host Location is followed', async () => {
    const { facts } = await run('ssr-business.html', {
      llms: same('/llms-new.txt'),
      extra: { [ORIGIN + '/llms-new.txt']: { body: '# Site\n', type: 'text/plain' } },
    });
    expect(facts.llms.state).toBe('found');
  });
});

describe('sitemap redirects', () => {
  const TEXT = "Couldn't check the sitemap (it redirected to another site).";
  it('opaqueredirect', async () => {
    const { analysis, log } = await run('ssr-business.html', { sitemap: OPAQUE });
    const row = rowOf(analysis, 'sitemap');
    expect(row.status).toBe('unknown');
    expect(row.text).toBe(TEXT);
    noOther(log);
  });
  it('cross-host Location', async () => {
    const { analysis, log } = await run('ssr-business.html', { sitemap: cross(301) });
    expect(rowOf(analysis, 'sitemap').text).toBe(TEXT);
    noOther(log);
  });
  it('same-host Location is followed and a valid sitemap passes', async () => {
    const { analysis } = await run('ssr-business.html', {
      sitemap: same('/sm.xml'),
      extra: { [ORIGIN + '/sm.xml']: { body: '<urlset></urlset>', type: 'application/xml' } },
    });
    expect(rowOf(analysis, 'sitemap').status).toBe('pass');
  });
});

describe('hop and request limits', () => {
  it('a chain longer than 2 extra hops ends as redirect, at most 6 requests', async () => {
    const { facts, log } = await run('ssr-business.html', {
      robots: same('/r1'),
      extra: { [ORIGIN + '/r1']: same('/r2'), [ORIGIN + '/r2']: same('/r3'), [ORIGIN + '/r3']: same('/r4') },
    });
    expect(facts.robots).toEqual({ state: 'error', reason: 'redirect' });
    expect(urls(log)).not.toContain(ORIGIN + '/r4');
    expect(log.length).toBeLessThanOrEqual(6);
  });
  it('the run never passes 6 requests', async () => {
    const loop = (n) => same('/s' + n);
    const { log, facts } = await run('ssr-business.html', {
      robots: same('/r1'),
      llms: same('/l1'),
      sitemap: same('/s1'),
      extra: { [ORIGIN + '/r1']: same('/r2'), [ORIGIN + '/l1']: same('/l2'), [ORIGIN + '/s1']: loop(2), [ORIGIN + '/s2']: loop(3) },
    });
    expect(log.length).toBeLessThanOrEqual(6);
    expect(facts.sitemap.tried[0].reason).toBe('redirect');
  });
});

describe('page fetch', () => {
  it('7: the page still uses redirect follow', async () => {
    const { log } = await run('ssr-business.html');
    expect(log[0].init.redirect).toBe('follow');
    expect(log.filter((l) => l.init.redirect === 'manual').length).toBe(log.length - 1);
  });
});
