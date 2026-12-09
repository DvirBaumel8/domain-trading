// CR-139: the history source chain, offline. Every URL a test does not expect throws.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { Feed, Listing } from '../src/prefilter/feed.js';
import { BUDGET_MS, createHistory, historyCheck, reusable, type History } from '../src/prefilter/history.js';
import { runPrefilter } from '../src/prefilter/run.js';
import { parseState } from '../src/state.js';

const fx = (name: string) => readFileSync(`tests/fixtures/history/${name}`, 'utf8');
type Kind = 'cdx' | 'oldest' | 'latest' | 'collinfo' | 'cc';
const kindOf = (url: string): Kind => {
  if (url.startsWith('https://web.archive.org/cdx/search/cdx?url=')) return 'cdx';
  if (/^https:\/\/archive\.org\/wayback\/available\?url=[^&]+&timestamp=19960101$/.test(url)) return 'oldest';
  if (/^https:\/\/archive\.org\/wayback\/available\?url=[^&]+$/.test(url)) return 'latest';
  if (url === 'https://index.commoncrawl.org/collinfo.json') return 'collinfo';
  if (/^https:\/\/index\.commoncrawl\.org\/CC-MAIN-[\d-]+-index\?url=/.test(url)) return 'cc';
  throw new Error(`unexpected URL ${url}`);
};
type Reply = (url: string) => Response;

/** A fake network with a mock clock: each kind of URL answers from its handler; a timeout costs 15 s of clock. */
function net(handlers: Partial<Record<Kind, Reply>>, start = 0) {
  let t = start;
  const calls: { kind: Kind; url: string; at: number }[] = [];
  const fetchFn = (async (input: string) => {
    const kind = kindOf(input);
    calls.push({ kind, url: input, at: t });
    const h = handlers[kind];
    if (!h) throw new Error(`no handler for ${input}`);
    return h(input);
  }) as never;
  return { calls, fetchFn, now: () => t, sleep: async (ms: number) => { t += ms; }, tick: (ms: number) => { t += ms; } };
}
const ok = (body: string): Reply => () => new Response(body);
const code = (status: number, body = '', headers: Record<string, string> = {}): Reply => () => new Response(body, { status, headers });
const tls: Reply = () => { throw new TypeError('fetch failed', { cause: { code: 'ECONNRESET' } }); };
/** Replies in turn, the last one repeated. */
const seq = (...r: Reply[]): Reply => { let n = 0; return (u) => r[Math.min(n++, r.length - 1)]!(u); };

describe('the source chain', () => {
  it('CDX answers: header + rows, kill scan on 200 text/html, first and last seen, a sample', async () => {
    const n = net({ cdx: ok(fx('cdx-rows.json')) });
    const h = await createHistory(n.now, n.sleep, n.fetchFn)('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_hits', source: 'wayback_cdx', partial: false, pages: 2, capture_count: 4, first_seen: '2010-06-28', first_snapshot: '2010-06-28', last_seen: '2019-08-05', errors: [] });
    expect(h.sample).toHaveLength(4);
    expect(n.calls[0]!.url).toBe('https://web.archive.org/cdx/search/cdx?url=shortleaf.com&matchType=domain&output=json&fl=timestamp,statuscode,mimetype,original&collapse=digest&limit=300');
    const e = net({ cdx: ok(fx('cdx-empty.json')) });
    expect(await createHistory(e.now, e.sleep, e.fetchFn)('x.com')).toMatchObject({ status: 'no_snapshots', source: 'wayback_cdx', partial: false, capture_count: 0 });
  });

  it('CDX 429 (Retry-After 10) then 503 then 200: one answer, 3 calls, waits of at least 10 s and 8 s', async () => {
    const n = net({ cdx: seq(code(429, 'slow down', { 'retry-after': '10' }), code(503, fx('nginx-504.html')), ok(fx('cdx-rows.json'))) });
    const h = await createHistory(n.now, n.sleep, n.fetchFn)('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_hits', source: 'wayback_cdx', errors: [] });
    expect(n.calls.length).toBe(3);
    expect(n.calls[1]!.at - n.calls[0]!.at).toBeGreaterThanOrEqual(10_000);
    expect(n.calls[2]!.at - n.calls[1]!.at).toBeGreaterThanOrEqual(8_000);
  });

  it('fallback order: CDX fails 4 times, availability answers; then Common Crawl; a 404 "No Captures" is an answer; two bad URLs kill', async () => {
    let tries = 0;
    const timeoutThenOthers: Reply = (u) => [() => { throw new DOMException('timeout', 'TimeoutError'); }, tls, code(429), code(504, fx('nginx-504.html'))][tries++]!(u);
    const a = net({ cdx: timeoutThenOthers, oldest: ok(fx('available-closest.json')), latest: ok(fx('available-latest.json')) });
    expect(await createHistory(a.now, a.sleep, a.fetchFn)('shortleaf.com')).toMatchObject({
      source: 'wayback_available', partial: true, status: 'not_checked', reason: 'partial', first_seen: '2010-06-28', last_seen: '2024-11-09', capture_count: null,
      errors: [{ source: 'wayback_cdx', code: 'HTTP_ERROR', http_status: 504, attempts: 4 }],
    });
    const cc = (body: Reply) => net({ cdx: code(503), oldest: code(502), latest: code(502), collinfo: ok(fx('collinfo.json')), cc: body });
    const b = cc(ok(fx('cc-lines.ndjson')));
    const hb = await createHistory(b.now, b.sleep, b.fetchFn)('shortleaf.com');
    expect(hb).toMatchObject({ source: 'commoncrawl', partial: true, status: 'not_checked', reason: 'partial', first_seen: '2026-08-12', last_seen: '2026-08-14' });
    expect(hb.errors!.map((e) => e.source)).toEqual(['wayback_cdx', 'wayback_available']);
    expect(b.calls.filter((c) => c.kind === 'cc').map((c) => c.url.slice(30, 46))).toEqual(['CC-MAIN-2026-44-', 'CC-MAIN-2026-40-', 'CC-MAIN-2026-33-']);
    const c = cc(code(404, fx('cc-404.json')));
    expect(await createHistory(c.now, c.sleep, c.fetchFn)('x.com')).toMatchObject({ source: 'commoncrawl', status: 'no_snapshots', partial: true });
    const d = cc(ok(fx('cc-bad.ndjson')));
    expect(await createHistory(d.now, d.sleep, d.fetchFn)('shortleaf.com')).toMatchObject({ source: 'commoncrawl', status: 'killed', partial: true });
  });

  it('availability with no snapshots is an answer, asked once', async () => {
    const n = net({ cdx: code(500), oldest: ok(fx('available-empty.json')) });
    expect(await createHistory(n.now, n.sleep, n.fetchFn)('nothing.com')).toMatchObject({ source: 'wayback_available', status: 'no_snapshots', partial: true });
    expect(n.calls.filter((c) => c.kind === 'latest').length).toBe(0);
  });

  it('all sources fail: error, ALL_SOURCES_FAILED, unavailable, three errors, open, never reused', async () => {
    const n = net({ cdx: tls, oldest: code(503), collinfo: code(504, fx('nginx-504.html')) });
    const h = await createHistory(n.now, n.sleep, n.fetchFn)('shortleaf.com');
    expect(h).toMatchObject({ status: 'error', reason: 'ALL_SOURCES_FAILED', source: 'unavailable' });
    expect(h.errors).toEqual([
      { source: 'wayback_cdx', code: 'NETWORK', http_status: null, detail: 'ECONNRESET', attempts: 4 },
      { source: 'wayback_available', code: 'HTTP_ERROR', http_status: 503, detail: null, attempts: 4 },
      { source: 'commoncrawl', code: 'HTTP_ERROR', http_status: 504, detail: null, attempts: 4 },
    ]);
    const state = parseState(JSON.stringify({ domains: [], ledger: [] }));
    const listing: Listing = { domain: 'shortleaf.com', auctionId: '1', type: 'Bid', endsAt: Date.parse('2026-11-26T18:00:00Z'), priceCents: 1200, bids: 2, age: 9, adult: false, exactMatchTlds: 4, developedTlds: 3, valuation: 0, keywordRegistrations: 0 };
    const feed = (listings: Listing[]): Feed => ({ builtAt: Date.parse('2026-11-25T14:00:00Z'), listings, counts: { read: listings.length, not_com: 0, not_letters: 0, too_long: 0, unreadable: 0 } });
    const r = await runPrefilter({ state, now: () => Date.parse('2026-11-25T15:25:00Z'), kills: new Set(), logged: [], closed: new Set(), auctions: feed([listing]), endingToday: feed([]), closeouts: feed([]), webRisk: async () => ({ status: 'clean', threatTypes: [], checkedAt: new Date(), errorCode: null }), history: async () => h });
    expect(r.rows[0]!.open_checks).toContain('history');
    expect(r.history_coverage.error).toBe(1);
    expect(reusable([{ date: '2026-11-22', rows: [{ domain: 'shortleaf.com', checks: { history: h } }] }], '2026-11-25').size).toBe(0);
  });

  it('only full CDX answers are reused; fallback answers and out-of-scope rows never are', async () => {
    const row = (history: Partial<History>) => ({ domain: 'a.com', checks: { history: { status: 'no_hits', pages: 1, partial: false, first_snapshot: null, evidence: [], reason: null, ...history } as History } });
    const used = (h: Partial<History>) => reusable([{ date: '2026-11-22', rows: [row(h)] }], '2026-11-25').size;
    expect([used({}), used({ source: 'wayback_cdx' }), used({ source: 'reused' })]).toEqual([1, 1, 1]);
    expect([used({ source: 'wayback_available', partial: true }), used({ source: 'commoncrawl', partial: true }), used({ source: 'unavailable', status: 'error' }), used({ source: null, status: 'not_checked', reason: 'out_of_scope' })]).toEqual([0, 0, 0, 0]);
  });

  it('a 4xx other than 429 is not retried: the next source is asked', async () => {
    const n = net({ cdx: code(403), oldest: ok(fx('available-empty.json')) });
    expect((await createHistory(n.now, n.sleep, n.fetchFn)('a.com')).errors).toEqual([{ source: 'wayback_cdx', code: 'HTTP_ERROR', http_status: 403, detail: null, attempts: 1 }]);
  });
});

describe('CR-dom-history-slots part B: a partial no_hits is not_checked, reason partial', () => {
  const cdx300 = (bad = false) => JSON.stringify([['timestamp', 'statuscode', 'mimetype', 'original'],
    ...Array.from({ length: 300 }, (_, i) => ['20190101000000', '200', 'text/html', bad && i < 2 ? `http://a.com/casino-${i}` : `http://a.com/p${i}`])]);

  it('pinned proauth: CDX skipped as down, availability answers -> not_checked, partial, every other field kept, history open', async () => {
    const n = net({ cdx: () => { n.tick(15_000); throw new DOMException('timeout', 'TimeoutError'); }, oldest: ok(fx('available-closest.json')), latest: ok(fx('available-latest.json')) });
    const h = createHistory(n.now, n.sleep, n.fetchFn);
    for (let i = 0; i < 3; i++) await h(`n${i}.com`);
    const p = await h('proauth.com');
    expect(p).toMatchObject({ status: 'not_checked', reason: 'partial', partial: true, source: 'wayback_available', first_seen: '2010-06-28', last_seen: '2024-11-09', capture_count: null,
      errors: [{ source: 'wayback_cdx', code: 'SKIPPED_SOURCE_DOWN', http_status: null, detail: null, attempts: 0 }] });
    const state = parseState(JSON.stringify({ domains: [], ledger: [] }));
    const listing: Listing = { domain: 'proauth.com', auctionId: '1', type: 'Bid', endsAt: Date.parse('2026-11-26T18:00:00Z'), priceCents: 2200, bids: 2, age: 9, adult: false, exactMatchTlds: 4, developedTlds: 3, valuation: 0, keywordRegistrations: 0 };
    const feed = (listings: Listing[]): Feed => ({ builtAt: Date.parse('2026-11-25T14:00:00Z'), listings, counts: { read: listings.length, not_com: 0, not_letters: 0, too_long: 0, unreadable: 0 } });
    const r = await runPrefilter({ state, now: () => Date.parse('2026-11-25T15:25:00Z'), kills: new Set(), logged: [], closed: new Set(), auctions: feed([listing]), endingToday: feed([]), closeouts: feed([]), webRisk: async () => ({ status: 'clean', threatTypes: [], checkedAt: new Date(), errorCode: null }), history: async () => p });
    expect(r.rows[0]!.checks.history).toEqual(p);
    expect(r.rows[0]!.open_checks).toContain('history');
    expect(r.history_coverage).toMatchObject({ checked: 0, not_checked: 1, reused: 0, error: 0, out_of_scope: 0 });
    // an errored shortlist name whose retry comes back partial keeps that answer
    let first = true;
    const again = await runPrefilter({ state, now: () => Date.parse('2026-11-25T15:25:00Z'), kills: new Set(), logged: [], closed: new Set(), auctions: feed([listing]), endingToday: feed([]), closeouts: feed([]), webRisk: async () => ({ status: 'clean', threatTypes: [], checkedAt: new Date(), errorCode: null }),
      history: async () => (first ? ((first = false), { ...p, status: 'error', reason: 'ALL_SOURCES_FAILED', source: 'unavailable' }) : p) });
    expect(again.rows[0]!.checks.history).toEqual(p);
  });

  it('CDX cut at 300 with no bad address -> not_checked, partial; a full CDX answer stays no_hits', async () => {
    const a = net({ cdx: ok(cdx300()) });
    expect(await createHistory(a.now, a.sleep, a.fetchFn)('a.com')).toMatchObject({ status: 'not_checked', reason: 'partial', partial: true, source: 'wayback_cdx', capture_count: 300 });
    const b = net({ cdx: ok(fx('cdx-rows.json')) });
    expect(await createHistory(b.now, b.sleep, b.fetchFn)('shortleaf.com')).toMatchObject({ status: 'no_hits', partial: false, reason: null });
  });

  it('partial no_snapshots, suspect and killed do not change', async () => {
    const a = net({ cdx: ok(cdx300(true)) });
    expect(await createHistory(a.now, a.sleep, a.fetchFn)('a.com')).toMatchObject({ status: 'killed', partial: true });
    const b = net({ cdx: code(500), oldest: ok(fx('available-empty.json')) });
    expect(await createHistory(b.now, b.sleep, b.fetchFn)('b.com')).toMatchObject({ status: 'no_snapshots', partial: true });
    const c = net({ cdx: code(503), oldest: code(502), latest: code(502), collinfo: ok(fx('collinfo.json')), cc: ok(fx('cc-bad.ndjson')) });
    expect(await createHistory(c.now, c.sleep, c.fetchFn)('c.com')).toMatchObject({ status: 'killed', partial: true });
  });

  it('reusable(): an old partial CDX no_hits is not reused, an old full one is', () => {
    const row = (partial: boolean) => ({ domain: 'a.com', checks: { history: { status: 'no_hits', pages: 300, partial, first_snapshot: null, evidence: [], reason: null, source: 'wayback_cdx' } as History } });
    expect(reusable([{ date: '2026-11-22', rows: [row(true)] }], '2026-11-25').size).toBe(0);
    expect(reusable([{ date: '2026-11-22', rows: [row(false)] }], '2026-11-25').size).toBe(1);
  });

  it('npm run history-check prints the same relabelled line', async () => {
    const n = net({ cdx: ok(cdx300()) });
    const lines: string[] = [];
    await historyCheck(['a.com'], createHistory(n.now, n.sleep, n.fetchFn), (l) => lines.push(l));
    expect(JSON.parse(lines[0]!)).toMatchObject({ domain: 'a.com', status: 'not_checked', reason: 'partial', partial: true, source: 'wayback_cdx' });
  });
});

describe('throttle, breakers and the time budget', () => {
  it('10 names with retries and fallbacks: archive.org starts 4 s apart, Common Crawl 1 s apart, inside the budget', async () => {
    let k = 0;
    const n = net({ cdx: (u) => (k++ % 3 === 0 ? ok(fx('cdx-rows.json')) : code(503))(u), oldest: seq(code(429), code(503)), collinfo: ok(fx('collinfo.json')), cc: ok(fx('cc-lines.ndjson')) });
    const h = createHistory(n.now, n.sleep, n.fetchFn);
    for (let i = 0; i < 10; i++) expect((await h(`n${i}.com`)).status).not.toBe('error');
    const gaps = (kinds: Kind[]) => { const at = n.calls.filter((c) => kinds.includes(c.kind)).map((c) => c.at); return at.slice(1).map((x, i) => x - at[i]!); };
    expect(Math.min(...gaps(['cdx', 'oldest', 'latest']))).toBeGreaterThanOrEqual(4000);
    expect(Math.min(...gaps(['collinfo', 'cc']))).toBeGreaterThanOrEqual(1000);
    expect(n.now()).toBeLessThanOrEqual(BUDGET_MS + 15_000);
  });

  it('the budget: the clock never passes 40 minutes plus one request, and the rest is not_checked', async () => {
    // every name: three 15 s timeouts, then an answer (about 88 s a name with the backoff)
    let k = 0;
    const n = net({ cdx: (u) => { if (k++ % 4 < 3) { n.tick(15_000); throw new DOMException('timeout', 'TimeoutError'); } return ok(fx('cdx-rows.json'))(u); } });
    const h = createHistory(n.now, n.sleep, n.fetchFn);
    const got: History[] = [];
    for (let i = 0; i < 40; i++) got.push(await h(`n${i}.com`));
    expect(n.now()).toBeLessThanOrEqual(BUDGET_MS + 15_000);
    expect(got.at(-1)).toMatchObject({ status: 'not_checked', reason: 'the time for this run is used', source: null });
    expect(got.filter((x) => x.status === 'no_hits').length).toBeGreaterThan(20);
    expect(got.some((x) => x.status === 'error')).toBe(false);
  });

  it('a source down on 3 names in a row is skipped; the other names are still answered', async () => {
    const n = net({ cdx: () => { n.tick(15_000); throw new DOMException('timeout', 'TimeoutError'); }, oldest: ok(fx('available-closest.json')), latest: ok(fx('available-latest.json')) });
    const h = createHistory(n.now, n.sleep, n.fetchFn);
    const got: History[] = [];
    for (let i = 0; i < 10; i++) got.push(await h(`n${i}.com`));
    expect(got.map((x) => x.source)).toEqual(Array(10).fill('wayback_available'));
    expect(got.slice(0, 3).map((x) => x.errors![0]!.code)).toEqual(['TIMEOUT', 'TIMEOUT', 'TIMEOUT']);
    expect(got.slice(3).map((x) => x.errors)).toEqual(Array(7).fill([{ source: 'wayback_cdx', code: 'SKIPPED_SOURCE_DOWN', http_status: null, detail: null, attempts: 0 }]));
    expect(n.calls.filter((c) => c.kind === 'cdx').length).toBe(12);
  });
});

describe('npm run history-check', () => {
  it('two names: two JSON lines in the History shape plus domain; the script writes nothing', async () => {
    const n = net({ cdx: ok(fx('cdx-rows.json')) });
    const lines: string[] = [];
    await historyCheck(['shortleaf.com', 'b.com'], createHistory(n.now, n.sleep, n.fetchFn), (l) => lines.push(l));
    expect(lines.map((l) => JSON.parse(l) as { domain: string; source: string })).toMatchObject([{ domain: 'shortleaf.com', source: 'wayback_cdx', status: 'no_hits' }, { domain: 'b.com', source: 'wayback_cdx' }]);
    await expect(historyCheck([], createHistory(n.now, n.sleep, n.fetchFn), () => {})).rejects.toThrow(/usage/);
    await expect(historyCheck(Array(26).fill('a.com'), createHistory(n.now, n.sleep, n.fetchFn), () => {})).rejects.toThrow(/usage/);
    const script = readFileSync('scripts/history-check.ts', 'utf8');
    expect(script).not.toMatch(/writeFileSync|createWriteStream|appendFileSync|['"]git['"]|node:fs/);
  });
  it('CR-142: a name whose check throws still prints one not_checked line, and the rest go on', async () => {
    const lines: string[] = [];
    const answer = (): History => ({ status: 'no_hits', pages: 1, partial: false, first_snapshot: null, evidence: [], reason: null, source: 'wayback_cdx' });
    const fn = async (d: string) => { if (d === 'b.com') throw new Error('ECONNRESET'); return answer(); };
    await expect(historyCheck(['a.com', 'b.com', 'c.com'], fn, (l) => lines.push(l))).resolves.toBeUndefined();
    const got = lines.map((l) => JSON.parse(l) as History & { domain: string });
    expect(got.map((g) => g.domain)).toEqual(['a.com', 'b.com', 'c.com']);
    expect(got[0]).toMatchObject({ status: 'no_hits', source: 'wayback_cdx' });
    expect(got[1]).toMatchObject({ status: 'not_checked', source: 'unavailable' });
    expect(got[1]?.reason).toMatch(/ECONNRESET/);
    expect(got[2]).toMatchObject({ status: 'no_hits' });
    const quiet: string[] = [];
    await expect(historyCheck([], fn, (l) => quiet.push(l))).rejects.toThrow(/usage/);
    await expect(historyCheck(Array(26).fill('a.com'), fn, (l) => quiet.push(l))).rejects.toThrow(/usage/);
    expect(quiet).toEqual([]);
  });
});
