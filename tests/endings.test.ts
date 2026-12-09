import { delay, http, HttpResponse } from 'msw';
import { afterEach, describe, expect, it } from 'vitest';
import type { FastifyInstance } from 'fastify';
import { buildApp } from '../src/app.js';
import { loadConfig } from '../src/config.js';
import { EndingsService, type EndingsResult, type Lookups } from '../src/endings/check.js';
import { PARKED_HOST_LIST, PARKED_PHRASE_SOURCES, RdapQueue, isPublicAddress, type Clock, type DnsFn, type FetchLike } from '../src/endings/probe.js';
import { hashToken } from '../src/http/auth.js';
import { parseState } from '../src/state.js';
import { mswServer } from './setup/network.js';

const TOKEN = 'dt_fake-test-token';
const auth = { authorization: `Bearer ${TOKEN}` };
const START = Date.parse('2026-12-09T12:03:11Z');

/** A clock that only moves when the test says so: no test waits on real time. */
class ManualClock implements Clock {
  t = START;
  private timers: { at: number; resolve: () => void }[] = [];
  now() { return this.t; }
  sleep(ms: number) { return new Promise<void>((resolve) => { this.timers.push({ at: this.t + ms, resolve }); }); }
  private flush() { return new Promise<void>((r) => setImmediate(r)); }
  async advance(ms: number) {
    const target = this.t + ms;
    for (;;) {
      await this.flush();
      const due = this.timers.filter((x) => x.at <= target).sort((a, b) => a.at - b.at)[0];
      if (!due) break;
      this.timers = this.timers.filter((x) => x !== due);
      this.t = Math.max(this.t, due.at);
      due.resolve();
    }
    this.t = target;
    await this.flush();
  }
  /** Moves time forward in steps until the promise is done (for tests whose I/O is all fake). */
  async settle<T>(p: Promise<T>, stepMs = 100, maxMs = 120_000): Promise<T> {
    let done = false;
    void p.then(() => { done = true; }, () => { done = true; });
    for (let spent = 0; !done && spent <= maxMs; spent += stepMs) await this.advance(stepMs);
    return p;
  }
}

const PUBLIC = '93.184.216.34';
const dnsOf = (map: Record<string, Partial<Record<'A' | 'AAAA', string[] | string>>> = {}): DnsFn & { calls: string[] } => {
  const fn = (async (host, type) => {
    fn.calls.push(`${type} ${host}`);
    const v = map[host]?.[type] ?? (type === 'A' ? [PUBLIC] : 'ENODATA');
    if (typeof v === 'string') throw Object.assign(new Error(v), { code: v });
    return v;
  }) as DnsFn & { calls: string[] };
  fn.calls = [];
  return fn;
};

const LONG = '<html><body><h1>Zivo</h1><p>' + 'We build software for teams that ship every day. '.repeat(8) + '</p></body></html>';
const html = (body: string) => new HttpResponse(body, { headers: { 'content-type': 'text/html' } });
const rdapBody = (name: string, extra: object = {}) => ({ objectClassName: 'domain', ldhName: name, events: [{ eventAction: 'registration', eventDate: '2024-03-02T10:00:00Z' }], ...extra });
const rdapOk = (name: string) => HttpResponse.json(rdapBody(name), { headers: { 'content-type': 'application/rdap+json' } });
const rdapAt = (res: (name: string) => Response) => http.get('https://rdap.identitydigital.services/rdap/domain/:name', ({ params }) => res(String(params.name)));
const site = (host: string, res: () => Response) => http.get(`https://${host}/*`, res);

const silent = () => { const lines: { level: string; obj: Record<string, unknown>; msg: string }[] = []; return { lines, info: (obj: Record<string, unknown>, msg: string) => lines.push({ level: 'info', obj, msg }), warn: (obj: Record<string, unknown>, msg: string) => lines.push({ level: 'warn', obj, msg }) }; };

const make = (o: { dns?: DnsFn; clock?: ManualClock; fetchFn?: FetchLike; lookups?: Partial<Lookups> } = {}) => {
  const clock = o.clock ?? new ManualClock();
  const log = silent();
  const service = new EndingsService({ log: log as never, clock, dns: o.dns ?? dnsOf(), fetchFn: o.fetchFn, lookups: o.lookups, queue: new RdapQueue(clock, 0) });
  return { service, clock, log };
};
const ai = async (m: ReturnType<typeof make>, domain = 'zivo.com') => (await m.service.check(domain)).endings[0]!;
const io = async (m: ReturnType<typeof make>, domain = 'zivo.com') => (await m.service.check(domain)).endings[1]!;
const quiet = () => mswServer.use(rdapAt(() => new HttpResponse(null, { status: 404, headers: { 'content-type': 'application/rdap+json' } })));
const hang: FetchLike = (_u, init) => new Promise((_r, rej) => init.signal?.addEventListener('abort', () => rej(new Error('aborted'))));

describe('site classes (table of the 6 values)', () => {
  it('live: 200, 300+ characters; and the same page on www. of the name', async () => {
    quiet();
    mswServer.use(site('zivo.ai', () => html(LONG)), site('www.zivo.io', () => html(LONG)), site('zivo.io', () => HttpResponse.redirect('https://www.zivo.io/', 301)));
    const m = make();
    expect(await ai(m)).toMatchObject({ site: 'live', httpStatus: 200, finalHost: 'zivo.ai', resolves: 'yes', unknown: [] });
    expect(await io(m)).toMatchObject({ site: 'live', finalHost: 'www.zivo.io' });
  });

  it('live: a page that says "Islander" is not parked by "lander"', async () => {
    quiet();
    mswServer.use(site('zivo.ai', () => html(`<p>The Islander ferry company. ${'We sail every day of the year. '.repeat(10)}</p>`)), site('zivo.io', () => html('x')));
    expect((await ai(make())).site).toBe('live');
  });

  it('parked, redirect_to_com, redirect_other, none, unknown: one call each', async () => {
    quiet();
    mswServer.use(
      site('zivo.ai', () => html('<p>This domain is for sale</p>')),
      site('zivo.io', () => HttpResponse.redirect('https://www.zivo.com/', 301)),
      site('www.zivo.com', () => html(LONG)),
    );
    const r = (await make().service.check('zivo.com')).endings;
    expect([r[0]!.site, r[1]!.site, r[1]!.finalHost]).toEqual(['parked', 'redirect_to_com', 'www.zivo.com']);

    mswServer.use(site('zivo.ai', () => HttpResponse.redirect('https://other.test/', 302)), site('other.test', () => html(LONG)), site('zivo.io', () => html('x'.repeat(100))));
    const o = (await make().service.check('zivo.com')).endings;
    expect([o[0]!.site, o[0]!.finalHost, o[1]!.site]).toEqual(['redirect_other', 'other.test', 'none']);

    const u = make({ fetchFn: hang });
    quiet();
    const res = await u.clock.settle(u.service.check('zivo.com'));
    expect(res.endings[0]).toMatchObject({ site: 'unknown', resolves: 'yes', unknown: ['rdap', 'http'] });
  });

  it('parked: every phrase and every host of the list has a case', async () => {
    quiet();
    const phrases = ['Domain is for sale', 'Buy this domain', 'is available for purchase', 'domain is parked', 'parked by x', 'domain parking', 'inquire about this domain', 'make an offer', 'purchase this domain', 'get this domain', 'domain has expired', 'coming soon', 'under construction', 'website coming', 'default web site page', 'welcome to nginx', 'apache2 ubuntu default', 'it works!', 'index of /', 'account suspended', 'future home of', 'this domain is registered', 'renew this domain', "this site can't be reached", 'Lander'];
    expect(phrases.length).toBe(PARKED_PHRASE_SOURCES.length);
    for (const p of phrases) {
      mswServer.use(site('zivo.ai', () => html(`<p>${p} ${'filler words here '.repeat(20)}</p>`)));
      expect([p, (await ai(make())).site]).toEqual([p, 'parked']);
    }
    for (const h of PARKED_HOST_LIST) {
      mswServer.use(site('zivo.ai', () => HttpResponse.redirect(`https://www.${h}/x`, 302)), site(`www.${h}`, () => html(LONG)));
      expect([h, (await ai(make())).site]).toEqual([h, 'parked']);
    }
  });

  it('parked: meta refresh with little text; none: 100 characters, empty page', async () => {
    quiet();
    mswServer.use(site('zivo.ai', () => html('<meta http-equiv="refresh" content="0;url=/x"><p>hi</p>')));
    expect((await ai(make())).site).toBe('parked');
    mswServer.use(site('zivo.ai', () => html('y'.repeat(100))));
    expect((await ai(make())).site).toBe('none');
    mswServer.use(site('zivo.ai', () => html('')));
    expect((await ai(make())).site).toBe('none');
  });

  it('none: 403, 404, 500, a bot check; connection refused and TLS error (the same fetch error under msw)', async () => {
    quiet();
    for (const status of [403, 404, 500, 429]) {
      mswServer.use(site('zivo.ai', () => new HttpResponse('x', { status })));
      expect([status, (await ai(make())).site]).toEqual([status, 'none']);
    }
    mswServer.use(site('zivo.ai', () => html('<title>Just a moment...</title><p>Checking your browser</p>')));
    expect((await ai(make())).site).toBe('none');
    mswServer.use(site('zivo.ai', () => HttpResponse.error()));
    expect(await ai(make())).toMatchObject({ site: 'none', httpStatus: null, finalHost: null, unknown: [] });
  });
});

describe('redirects and hop safety', () => {
  const hop = (target: string) => { mswServer.use(site('zivo.ai', () => HttpResponse.redirect(target, 302))); };
  it('a chain of 5 hops ends well; 6 hops is none', async () => {
    quiet();
    const chain = (n: number) => {
      mswServer.use(site('zivo.ai', () => HttpResponse.redirect('https://h1.test/', 302)));
      for (let i = 1; i <= n; i++) mswServer.use(site(`h${i}.test`, () => (i < n ? HttpResponse.redirect(`https://h${i + 1}.test/`, 302) : html(LONG))));
    };
    chain(5);
    expect((await ai(make())).site).toBe('redirect_other');
    chain(6);
    expect((await ai(make())).site).toBe('none');
  });

  it.each([
    'http://127.0.0.1/', 'http://localhost/', 'https://10.0.0.5/', 'https://[::1]/', 'http://x.test:8080/', 'https://user:pw@x.test/', 'https://box.internal/', 'https://2130706433/',
  ])('refuses %s and sends no request to it', async (target) => {
    quiet();
    let hits = 0;
    mswServer.use(http.all(/x\.test|box\.internal|127\.0\.0\.1|localhost|10\.0\.0\.5|\[::1\]|2130706433/, () => { hits++; return html(LONG); }));
    hop(target);
    expect((await ai(make())).site).toBe('none');
    expect(hits).toBe(0);
  });

  it.each(['10.0.0.5', '169.254.169.254'])('refuses a name that resolves to %s, and the first host too', async (addr) => {
    quiet();
    let hits = 0;
    mswServer.use(http.all('https://evil.test/', () => { hits++; return html(LONG); }));
    hop('https://evil.test/');
    expect((await ai(make({ dns: dnsOf({ 'evil.test': { A: [addr] } }) }))).site).toBe('none');
    mswServer.use(site('zivo.ai', () => { hits++; return html(LONG); }));
    expect((await ai(make({ dns: dnsOf({ 'zivo.ai': { A: [addr] } }) }))).site).toBe('none');
    expect(hits).toBe(0);
  });

  it('A public and AAAA fc00::1 is refused, no request is made (IPv6 gap)', async () => {
    quiet();
    let hits = 0;
    mswServer.use(site('zivo.ai', () => { hits++; return html(LONG); }));
    const r = await ai(make({ dns: dnsOf({ 'zivo.ai': { A: [PUBLIC], AAAA: ['fc00::1'] } }) }));
    expect([r.resolves, r.site, hits]).toEqual(['yes', 'none', 0]);
  });

  it('a host with no address at the hop check is refused; a failing hop lookup is unknown with http', async () => {
    quiet();
    mswServer.use(site('zivo.ai', () => html(LONG)));
    const calls = new Map<string, number>();
    const dns: DnsFn = async (h, t) => { const k = `${h}${t}`; calls.set(k, (calls.get(k) ?? 0) + 1); if (calls.get(k)! > 1 || t === 'AAAA') throw Object.assign(new Error('x'), { code: calls.get(k)! > 1 ? 'ESERVFAIL' : 'ENODATA' }); return [PUBLIC]; };
    const r = await ai(make({ dns }));
    expect(r).toMatchObject({ resolves: 'yes', site: 'unknown', unknown: ['http'] });
    const none = await ai(make({ dns: dnsOf({ 'zivo.ai': { A: [PUBLIC] } }), lookups: { resolves: async () => 'yes' } }));
    expect(none.site).toBe('live');
  });

  it('isPublicAddress follows the pinned ranges', () => {
    for (const a of ['0.1.2.3', '10.1.1.1', '100.64.0.1', '127.0.0.1', '169.254.1.1', '172.16.0.1', '192.0.0.1', '192.168.0.1', '198.18.0.1', '224.0.0.1', '240.0.0.1', '::', '::1', 'fc00::1', 'fd12::1', 'fe80::1', '::ffff:10.0.0.1', '::ffff:7f00:1', 'nope'])
      expect([a, isPublicAddress(a)]).toEqual([a, false]);
    for (const a of ['93.184.216.34', '172.32.0.1', '2606:2800:220:1::1', '::ffff:93.184.216.34']) expect([a, isPublicAddress(a)]).toEqual([a, true]);
  });
});

describe('RDAP', () => {
  const run = (res: (n: string) => Response) => { mswServer.use(rdapAt(res), site('zivo.ai', () => HttpResponse.error()), site('zivo.io', () => HttpResponse.error())); return ai(make()); };
  it('200 with the same ldhName is yes and gives the registration date; none gives null', async () => {
    expect(await run((n) => rdapOk(n))).toMatchObject({ registered: 'yes', created: '2024-03-02', unknown: [] });
    expect(await run((n) => HttpResponse.json(rdapBody(n, { events: [] }), { headers: { 'content-type': 'application/rdap+json' } }))).toMatchObject({ registered: 'yes', created: null });
  });
  it('404 with an RDAP content type is no', async () => {
    expect(await run(() => new HttpResponse(null, { status: 404, headers: { 'content-type': 'application/rdap+json' } }))).toMatchObject({ registered: 'no', created: null, unknown: [] });
  });
  it.each([
    ['404 as HTML', () => new HttpResponse('<p>x</p>', { status: 404, headers: { 'content-type': 'text/html' } })],
    ['429', () => new HttpResponse(null, { status: 429 })],
    ['500', () => new HttpResponse(null, { status: 500 })],
    ['a redirect', () => HttpResponse.redirect('https://rdap.org/domain/zivo.ai', 302)],
    ['another ldhName', () => HttpResponse.json(rdapBody('other.ai'), { headers: { 'content-type': 'application/rdap+json' } })],
    ['invalid JSON', () => new HttpResponse('{nope', { headers: { 'content-type': 'application/rdap+json' } })],
  ])('%s is unknown and names rdap', async (_n, res) => {
    expect(await run(res)).toMatchObject({ registered: 'unknown', created: null, unknown: ['rdap'] });
  });
  it('a timeout is unknown; the request goes to identitydigital, with manual redirects', async () => {
    const seen: { url: string; redirect?: RequestRedirect }[] = [];
    const fetchFn: FetchLike = (url, init) => { seen.push({ url, redirect: init.redirect }); return url.includes('rdap') ? hang(url, init) : Promise.reject(new Error('refused')); };
    const m = make({ fetchFn });
    const e = (await m.clock.settle(m.service.check('zivo.com'))).endings[0]!;
    expect(e).toMatchObject({ registered: 'unknown', unknown: ['rdap'] });
    expect(seen.find((s) => s.url.includes('rdap'))).toEqual({ url: 'https://rdap.identitydigital.services/rdap/domain/zivo.ai', redirect: 'manual' });
    expect(seen.some((s) => s.url.includes('rdap.org'))).toBe(false);
  });
});

describe('RDAP queue (fake clock)', () => {
  it('4 lookups are 1.2 s apart and one at a time', async () => {
    const clock = new ManualClock();
    const q = new RdapQueue(clock);
    const sent: number[] = [];
    let busy = 0, overlap = false;
    const job = async () => { if (++busy > 1) overlap = true; sent.push(clock.t - START); await clock.sleep(300); busy--; };
    await clock.settle(Promise.all([1, 2, 3, 4].map(() => q.run(job))), 50);
    expect(sent).toEqual([0, 1200, 2400, 3600]);
    expect(overlap).toBe(false);
  });
  it('a lookup that would wait over 6 s is not sent', async () => {
    const clock = new ManualClock();
    const q = new RdapQueue(clock);
    let sentCount = 0;
    const results = await clock.settle(Promise.all(Array.from({ length: 8 }, () => q.run(async () => { sentCount++; }))), 100);
    expect(results.map((r) => r.sent)).toEqual([true, true, true, true, true, true, false, false]);
    expect(sentCount).toBe(6);
  });
});

describe('DNS', () => {
  const dnsCase = async (dns: DnsFn) => { quiet(); mswServer.use(site('zivo.ai', () => html(LONG)), site('zivo.io', () => html(LONG))); return ai(make({ dns })); };
  it('A answer, and AAAA when A is empty, are yes', async () => {
    expect((await dnsCase(dnsOf())).resolves).toBe('yes');
    expect((await dnsCase(dnsOf({ 'zivo.ai': { A: 'ENODATA', AAAA: [PUBLIC.replace(/.*/, '2606:2800:220:1::1')] } }))).resolves).toBe('yes');
  });
  it.each(['ENOTFOUND', 'ENODATA'])('%s on both is no, and no GET is made', async (code) => {
    let gets = 0;
    quiet(); mswServer.use(http.get('https://zivo.ai/', () => { gets++; return html(LONG); }));
    const r = await ai(make({ dns: dnsOf({ 'zivo.ai': { A: code, AAAA: code } }) }));
    expect([r.resolves, r.site, r.unknown, gets]).toEqual(['no', 'none', [], 0]);
  });
  it('SERVFAIL is unknown with dns and no GET', async () => {
    let gets = 0;
    quiet(); mswServer.use(http.get('https://zivo.ai/', () => { gets++; return html(LONG); }));
    const r = await ai(make({ dns: dnsOf({ 'zivo.ai': { A: 'ESERVFAIL' } }) }));
    expect([r.resolves, r.site, r.unknown, gets]).toEqual(['unknown', 'unknown', ['dns'], 0]);
  });
  it('a DNS timeout is unknown with dns', async () => {
    const m = make({ dns: () => new Promise(() => {}), fetchFn: async () => new Response(null, { status: 500 }) });
    const e = (await m.clock.settle(m.service.check('zivo.com'))).endings[0]!;
    expect(e).toMatchObject({ resolves: 'unknown', site: 'unknown', unknown: ['rdap', 'dns'] });
  });
});

describe('failure tolerance, deadline, order', () => {
  it('one ending failing leaves the other answered; everything failing is still an answer', async () => {
    mswServer.use(rdapAt(() => HttpResponse.error()), site('zivo.ai', () => HttpResponse.error()), site('zivo.io', () => html(LONG)));
    const dns: DnsFn = async (h, t) => { if (h === 'zivo.ai') throw new Error('boom'); return t === 'A' ? [PUBLIC] : Promise.reject(Object.assign(new Error('x'), { code: 'ENODATA' })); };
    const r = (await make({ dns }).service.check('zivo.com')).endings;
    expect(r[0]).toMatchObject({ registered: 'unknown', resolves: 'unknown', site: 'unknown', unknown: ['rdap', 'dns'] });
    expect(r[1]).toMatchObject({ registered: 'unknown', resolves: 'yes', site: 'live', unknown: ['rdap'] });
    const all = make({ dns: async () => { throw new Error('x'); }, fetchFn: async () => { throw new Error('x'); } });
    const e = (await all.service.check('zivo.com')).endings;
    expect(e.map((x) => [x.registered, x.resolves, x.site, x.unknown])).toEqual([['unknown', 'unknown', 'unknown', ['rdap', 'dns']], ['unknown', 'unknown', 'unknown', ['rdap', 'dns']]]);
  });

  it('a thrown exception in a probe is caught, logged at warn with the class only, the other ending answers', async () => {
    quiet(); mswServer.use(site('zivo.io', () => html(LONG)));
    const m = make({ lookups: { rdap: async (name) => { if (name.endsWith('.ai')) throw new TypeError('secret page text'); return { registered: 'no', created: null }; } } });
    const [a, b] = (await m.service.check('zivo.com')).endings;
    expect(a).toMatchObject({ registered: 'unknown', resolves: 'unknown', site: 'unknown', unknown: ['rdap', 'dns', 'http'] });
    expect(b).toMatchObject({ registered: 'no', site: 'live' });
    const warn = m.log.lines.find((l) => l.level === 'warn')!;
    expect(warn.obj).toEqual({ tld: 'ai', err: 'TypeError' });
    expect(JSON.stringify(m.log.lines)).not.toContain('secret');
  });

  it('the 12 s deadline turns unfinished lookups into unknown, the finished ones stay', async () => {
    const m = make({
      fetchFn: hang,
      lookups: {
        rdap: async () => ({ registered: 'yes', created: '2020-01-01' }),
        resolves: async () => 'yes',
        site: () => new Promise(() => {}),
      },
    });
    const p = m.service.check('zivo.com');
    await m.clock.advance(11_999);
    let done = false; void p.then(() => { done = true; });
    await m.clock.advance(0);
    expect(done).toBe(false);
    await m.clock.advance(1);
    const e = (await p).endings[0]!;
    expect(e).toMatchObject({ registered: 'yes', resolves: 'yes', site: 'unknown', unknown: ['http'] });
  });

  it('the deadline covers the hop DNS lookups (3 s each) as part of http', async () => {
    quiet();
    const dns: DnsFn = async (h, t) => (h === 'zivo.ai' && t === 'A' && calls++ === 0 ? [PUBLIC] : new Promise(() => {}));
    let calls = 0;
    const m = make({ dns });
    const e = (await m.clock.settle(m.service.check('zivo.com'), 500)).endings[0]!;
    expect(e).toMatchObject({ resolves: 'yes', site: 'unknown', unknown: ['http'] });
    expect(m.clock.t - START).toBeLessThanOrEqual(12_000);
  });

  it('RDAP and the DNS to GET path run at the same time, both endings too', async () => {
    const order: string[] = [];
    const m = make({ lookups: {
      rdap: async (n) => { order.push(`rdap ${n}`); await new Promise((r) => setTimeout(r, 5)); order.push(`rdap end ${n}`); return { registered: 'no', created: null }; },
      resolves: async (n) => { order.push(`dns ${n}`); return 'no'; },
    } });
    await m.service.check('zivo.com');
    expect(order.slice(0, 4)).toEqual(['rdap zivo.ai', 'dns zivo.ai', 'rdap zivo.io', 'dns zivo.io']);
  });
});

describe('cache and limits', () => {
  const counting = () => { let n = 0; const lookups: Partial<Lookups> = { rdap: async () => { n++; return { registered: 'no', created: null }; }, resolves: async () => 'no' }; return { lookups, count: () => n }; };

  it('a full answer is reused for 6 h, with the first checked_at; an answer with unknown only for 5 minutes', async () => {
    const c = counting();
    const m = make({ lookups: c.lookups });
    const first = await m.service.check('zivo.com');
    await m.clock.advance(6 * 3_600_000 - 1);
    const again = await m.service.check('zivo.com');
    expect([again.cached, again.checkedAt, c.count()]).toEqual([true, first.checkedAt, 2]);
    await m.clock.advance(1);
    expect((await m.service.check('zivo.com')).cached).toBe(false);
    expect(first.cached).toBe(false);

    let flaky = 0;
    const u = make({ lookups: { rdap: async () => { flaky++; return { registered: 'unknown', created: null }; }, resolves: async () => 'no' } });
    await u.service.check('a.com');
    await u.clock.advance(5 * 60_000 - 1);
    expect((await u.service.check('a.com')).cached).toBe(true);
    await u.clock.advance(1);
    expect((await u.service.check('a.com')).cached).toBe(false);
    expect(flaky).toBe(4);
  });

  it('1,001 names evict the oldest', async () => {
    const c = counting();
    const m = make({ lookups: c.lookups });
    for (let i = 0; i <= 1000; i++) await m.service.check(`n${i}.com`);
    const before = c.count();
    expect((await m.service.check('n1000.com')).cached).toBe(true);
    expect((await m.service.check('n0.com')).cached).toBe(false);
    expect(c.count()).toBe(before + 2);
  });

  it('two simultaneous requests make one set of calls; at most 3 checks run at once', async () => {
    let active = 0, peak = 0, calls = 0;
    const gates: (() => void)[] = [];
    const m = make({ lookups: { rdap: async () => { calls++; active++; peak = Math.max(peak, active); await new Promise<void>((r) => gates.push(r)); active--; return { registered: 'no', created: null }; }, resolves: async () => 'no' } });
    const same = [m.service.check('same.com'), m.service.check('same.com')];
    const others = ['a', 'b', 'c', 'd'].map((n) => m.service.check(`${n}.com`));
    await m.clock.advance(0);
    expect(calls).toBe(6); // 3 checks, 2 endings each
    expect(peak).toBe(6);
    while (gates.length) { gates.shift()!(); await m.clock.advance(0); }
    await Promise.all([...same, ...others]);
    expect(calls).toBe(10); // 5 distinct names, 2 endings
    expect((await same[1]!).domain).toBe('same.com');
  });
});

describe('logging', () => {
  it('one other-endings line per uncached check; no token, user-agent, page text, path or query', async () => {
    quiet();
    mswServer.use(site('zivo.ai', () => html(LONG.replace('Zivo', 'SECRETWORD'))), site('zivo.io', () => HttpResponse.redirect('https://zivo.com/private?token=abc', 302)), site('zivo.com', () => html(LONG)));
    const m = make();
    await m.service.check('zivo.com'); await m.service.check('zivo.com');
    expect(m.log.lines).toHaveLength(1);
    expect(m.log.lines[0]).toEqual({ level: 'info', msg: 'other-endings', obj: {
      domain: 'zivo.com',
      ai: 'registered=no resolves=yes site=live status=200 host=zivo.ai unknown=-',
      io: 'registered=no resolves=yes site=redirect_to_com status=200 host=zivo.com unknown=-',
    } });
    const text = JSON.stringify(m.log.lines);
    for (const bad of [TOKEN, 'domain-trading-api', 'SECRETWORD', 'private', 'token=abc']) expect(text).not.toContain(bad);
  });
});

describe('route', () => {
  let app: FastifyInstance;
  afterEach(() => app.close());
  const result = (over: Partial<EndingsResult> = {}): EndingsResult => ({
    domain: 'zivo.com', checkedAt: new Date('2026-12-09T12:03:11Z'), cached: false,
    endings: [
      { tld: 'ai', name: 'zivo.ai', registered: 'yes', created: '2024-03-02', resolves: 'yes', site: 'live', httpStatus: 200, finalHost: 'zivo.ai', unknown: [] },
      { tld: 'io', name: 'zivo.io', registered: 'no', created: null, resolves: 'no', site: 'none', httpStatus: null, finalHost: null, unknown: [] },
    ], ...over,
  });
  const make2 = (endings = async () => result()) => (app = buildApp({
    config: loadConfig({ RENDER_GIT_COMMIT: 'abc' }, JSON.stringify({ tester: hashToken(TOKEN) })), state: parseState(JSON.stringify({ domains: [], ledger: [] })), logger: false, endings,
  }));
  const get = (url: string, headers: Record<string, string> = auth) => app.inject({ method: 'GET', url, headers });

  it('answers the pinned shape, keys in order, Jerusalem time', async () => {
    make2();
    const r = (await get('/other-endings?domain=Zivo.com')).json();
    expect(Object.keys(r)).toEqual(['domain', 'checked_at', 'cached', 'endings']);
    expect(r.checked_at).toBe('2026-12-09T14:03:11+02:00');
    expect(r.endings.map((e: { tld: string }) => e.tld)).toEqual(['ai', 'io']);
    for (const e of r.endings) expect(Object.keys(e)).toEqual(['tld', 'name', 'registered', 'created', 'resolves', 'site', 'http_status', 'final_host', 'unknown']);
    expect(r.endings[1]).toEqual({ tld: 'io', name: 'zivo.io', registered: 'no', created: null, resolves: 'no', site: 'none', http_status: null, final_host: null, unknown: [] });
  });

  it('every site value passes through the presenter', async () => {
    for (const s of ['live', 'parked', 'redirect_to_com', 'redirect_other', 'none', 'unknown'] as const) {
      const base = result();
      make2(async () => ({ ...base, endings: [{ ...base.endings[0]!, site: s }, base.endings[1]!] }));
      expect((await get('/other-endings?domain=zivo.com')).json().endings[0].site).toBe(s);
      await app.close();
    }
    make2();
  });

  it('input errors and a missing token', async () => {
    make2();
    expect((await get('/other-endings')).statusCode).toBe(400);
    expect((await get('/other-endings?domain=a.b.com')).json().error.code).toBe('DOMAIN_INVALID');
    expect((await get('/other-endings?domain=a.net')).json().error.code).toBe('TLD_NOT_SUPPORTED');
    expect((await get('/other-endings?domain=a.com', {})).statusCode).toBe(401);
  });

  it('the real service behind the route: an unreachable network gives 200 with unknown, never a 5xx', async () => {
    app = buildApp({
      config: loadConfig({ RENDER_GIT_COMMIT: 'abc' }, JSON.stringify({ tester: hashToken(TOKEN) })), state: parseState(JSON.stringify({ domains: [], ledger: [] })), logger: false,
      endings: (d) => make({ dns: async () => { throw new Error('x'); }, fetchFn: async () => { throw new Error('x'); } }).service.check(d),
    });
    const r = await get('/other-endings?domain=zivo.com');
    expect(r.statusCode).toBe(200);
    expect(r.json().endings[0].unknown).toEqual(['rdap', 'dns']);
  });

  it('only GET exists', async () => {
    make2();
    expect((await app.inject({ method: 'POST', url: '/other-endings?domain=zivo.com', headers: auth })).statusCode).toBe(404);
  });
});
