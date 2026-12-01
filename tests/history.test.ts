import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { createHistory, historyLines, historyMaxNames, reusable, type History } from '../src/prefilter/history.js';
import { SourceError } from '../src/sources/client.js';

const NOW = Date.parse('2026-12-01T15:30:00Z');
const fx = (name: string) => readFileSync(`tests/fixtures/history/${name}`, 'utf8');
const ok = (body: string, status = 200, headers: Record<string, string> = {}) => new Response(body, { status, headers });
const timeout = () => new DOMException('timed out', 'TimeoutError');
const tls = () => new TypeError('fetch failed', { cause: { code: 'ECONNRESET' } });
const busy = () => ok(fx('nginx-504.html'), 504);

type Kind = 'cdx' | 'oldest' | 'latest' | 'collinfo' | 'crawl';
const classify = (url: string): { kind: Kind; domain: string } | null => {
  const u = new URL(url);
  const domain = u.searchParams.get('url') ?? '';
  if (u.host === 'web.archive.org' && u.pathname === '/cdx/search/cdx') return { kind: 'cdx', domain };
  if (u.host === 'archive.org' && u.pathname === '/wayback/available') return { kind: u.searchParams.has('timestamp') ? 'oldest' : 'latest', domain };
  if (u.href === 'https://index.commoncrawl.org/collinfo.json') return { kind: 'collinfo', domain };
  if (u.host === 'index.commoncrawl.org' && /^\/CC-MAIN-[\d-]+-index$/.test(u.pathname)) return { kind: 'crawl', domain };
  return null;
};
type Answer = Response | Error;
type Handlers = Partial<Record<Kind, (domain: string, n: number, url: string) => Answer>>;

/** A mock clock and a fetch that throws on any address the test did not list. */
function world(handlers: Handlers) {
  let t = NOW;
  const calls: { kind: Kind; domain: string; host: string; at: number; url: string }[] = [];
  const fetchFn = async (input: unknown) => {
    const url = String(input);
    const c = classify(url);
    const h = c && handlers[c.kind];
    if (!c || !h) throw new Error(`unmocked address ${url}`);
    calls.push({ ...c, host: new URL(url).host, at: t, url });
    const answer = h(c.domain, calls.filter((x) => x.kind === c.kind && x.domain === c.domain).length, url);
    if (answer instanceof Error) { if (answer.name === 'TimeoutError') t += 15_000; throw answer; }
    return answer;
  };
  const waits: number[] = [];
  const history = (reuse?: Parameters<typeof createHistory>[3]) => createHistory(() => t, async (ms) => { waits.push(ms); t += ms; }, fetchFn as never, reuse);
  return { history, calls, waits, clock: () => t };
}
const gaps = (starts: number[]) => starts.slice(1).map((x, i) => x - starts[i]!);
const happy: Handlers = { cdx: () => ok(fx('cdx.json')) };

describe('the source chain', () => {
  it('Wayback CDX answers: addresses read, dates, count, sample, nothing in errors', async () => {
    const w = world(happy);
    const h = await w.history()('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_hits', source: 'wayback_cdx', pages: 2, partial: false, first_seen: '2010-06-28', first_snapshot: '2010-06-28', last_seen: '2019-02-02', capture_count: 4, errors: [], evidence: [], reason: null });
    expect(h.sample).toHaveLength(4);
    expect(h.sample![0]).toEqual({ date: '2010-06-28', status: '200', url: 'http://shortleaf.com:80/' });
    expect(w.calls.map((c) => c.url)).toEqual(['https://web.archive.org/cdx/search/cdx?url=shortleaf.com&matchType=domain&output=json&fl=timestamp,statuscode,mimetype,original&collapse=digest&limit=300']);
  });
  it('CDX: an empty array or an empty body is "no captures"; 300 rows is partial', async () => {
    for (const body of [fx('cdx-empty.json'), '']) {
      expect(await world({ cdx: () => ok(body) }).history()('a.com')).toMatchObject({ status: 'no_snapshots', source: 'wayback_cdx', partial: false, capture_count: 0, errors: [] });
    }
    const rows = Array.from({ length: 300 }, (_, i) => ['20150101000000', '200', 'text/html', `http://a.com/${i}`]);
    expect(await world({ cdx: () => ok(JSON.stringify([['timestamp', 'statuscode', 'mimetype', 'original'], ...rows])) }).history()('a.com')).toMatchObject({ status: 'no_hits', partial: true, first_snapshot: null, first_seen: '2015-01-01', capture_count: 300 });
  });
  it('CDX: two telling addresses kill and one is suspect; non-page captures are not scanned', async () => {
    const cdx = (...urls: string[]) => () => ok(JSON.stringify([['timestamp', 'statuscode', 'mimetype', 'original'], ...urls.map((u) => ['20150101000000', '200', 'text/html', u]), ['20150101000000', '404', 'text/html', 'http://a.com/xxx'], ['20150101000000', '200', 'image/png', 'http://a.com/porn.png']]));
    expect(await world({ cdx: cdx('http://a.com/online-casino', 'http://a.com/buy-viagra') }).history()('a.com')).toMatchObject({ status: 'killed', evidence: [{ date: '2015-01-01', url: 'http://a.com/online-casino' }, { url: 'http://a.com/buy-viagra' }] });
    expect(await world({ cdx: cdx('http://a.com/online-casino', 'http://a.com/about') }).history()('a.com')).toMatchObject({ status: 'suspect', pages: 2 });
  });

  it('3. CDX 429 (Retry-After 10), then 503, then 200: one answer, 3 calls, waits of at least 10 s and 8 s', async () => {
    const w = world({ cdx: (_d, n) => (n === 1 ? ok('slow down', 429, { 'retry-after': '10' }) : n === 2 ? ok('<html>503</html>', 503) : ok(fx('cdx.json'))) });
    const h = await w.history()('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_hits', source: 'wayback_cdx', errors: [] });
    expect(w.calls).toHaveLength(3);
    expect(gaps(w.calls.map((c) => c.at))).toEqual([10_000, 8000]);
  });
  it('retries back off 4 s, 8 s, 16 s, a larger Retry-After wins, and 60 s is the most', async () => {
    const w = world({ cdx: (_d, n) => (n === 2 ? ok('x', 429, { 'retry-after': '500' }) : n < 4 ? timeout() : ok(fx('cdx.json'))) });
    await w.history()('shortleaf.com');
    // call 1 times out (15 s, then 4 s), call 2 is a 429 with Retry-After 500 (60 s), call 3 times out (15 s, then 16 s)
    expect(gaps(w.calls.map((c) => c.at))).toEqual([15_000 + 4000, 60_000, 15_000 + 16_000]);
  });
  it('a 4xx other than 429 is not retried: the next source answers at once', async () => {
    const w = world({ cdx: () => ok('nope', 403), oldest: () => ok(fx('available-none.json')) });
    const h = await w.history()('a.com');
    expect(w.calls.map((c) => c.kind)).toEqual(['cdx', 'oldest']);
    expect(h).toMatchObject({ source: 'wayback_available', status: 'no_snapshots', errors: [{ source: 'wayback_cdx', code: 'HTTP_ERROR', http_status: 403, attempts: 1 }] });
  });
  it('a body of another shape is BAD_RESPONSE, tried once, then the next source', async () => {
    const w = world({ cdx: () => ok('<html>hello</html>'), oldest: () => ok(fx('available-none.json')) });
    expect((await w.history()('a.com')).errors).toEqual([{ source: 'wayback_cdx', code: 'BAD_RESPONSE', http_status: 200, detail: null, attempts: 1 }]);
    expect(w.calls.filter((c) => c.kind === 'cdx')).toHaveLength(1);
  });

  it('4. fallback order: CDX fails 4 times, availability answers with two dates and partial', async () => {
    const mixed = [timeout(), tls(), ok('x', 429), busy()];
    const w = world({ cdx: (_d, n) => mixed[n - 1]!, oldest: () => ok(fx('available-closest.json')), latest: () => ok(fx('available-latest.json')) });
    const h = await w.history()('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_hits', source: 'wayback_available', partial: true, first_seen: '2010-06-28', last_seen: '2024-09-15', first_snapshot: null, capture_count: null, pages: null, evidence: [] });
    expect(h.errors).toEqual([{ source: 'wayback_cdx', code: 'HTTP_ERROR', http_status: 504, detail: null, attempts: 4 }]);
    expect(w.calls.map((c) => c.kind)).toEqual(['cdx', 'cdx', 'cdx', 'cdx', 'oldest', 'latest']);
    expect(w.calls[4]!.url).toBe('https://archive.org/wayback/available?url=shortleaf.com&timestamp=19960101');
    expect(w.calls[5]!.url).toBe('https://archive.org/wayback/available?url=shortleaf.com');
  });
  it('availability with no snapshots is one call and no_snapshots, partial', async () => {
    const w = world({ cdx: () => timeout(), oldest: () => ok(fx('available-none.json')) });
    const h = await w.history()('a.com');
    expect(h).toMatchObject({ status: 'no_snapshots', source: 'wayback_available', partial: true, first_seen: null, last_seen: null });
    expect(w.calls.filter((c) => c.kind === 'latest')).toHaveLength(0);
  });
  it('availability fails too: Common Crawl answers (newest 3 collections, collinfo read once per run)', async () => {
    const w = world({ cdx: () => timeout(), oldest: () => busy(), collinfo: () => ok(fx('collinfo.json')), crawl: () => ok(fx('commoncrawl.ndjson')) });
    const history = w.history();
    const h = await history('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_hits', source: 'commoncrawl', partial: true, pages: 6, capture_count: 6, first_seen: '2026-08-12', last_seen: '2026-08-12' });
    expect(h.errors!.map((e) => [e.source, e.attempts])).toEqual([['wayback_cdx', 4], ['wayback_available', 4]]);
    const crawl = w.calls.filter((c) => c.kind === 'crawl').map((c) => c.url.split('?')[0]);
    expect(crawl).toEqual(['https://index.commoncrawl.org/CC-MAIN-2026-40-index', 'https://index.commoncrawl.org/CC-MAIN-2026-33-index', 'https://index.commoncrawl.org/CC-MAIN-2026-21-index']);
    expect(w.calls.find((c) => c.kind === 'crawl')!.url).toContain('fl=timestamp,url,status,mime&limit=300');
    await history('other.com');
    expect(w.calls.filter((c) => c.kind === 'collinfo')).toHaveLength(1);
  });
  it('Common Crawl 404 "No Captures found" is an answer: no_snapshots, partial, not an error', async () => {
    const w = world({ cdx: () => timeout(), oldest: () => timeout(), collinfo: () => ok(fx('collinfo.json')), crawl: () => ok(fx('commoncrawl-404.json'), 404) });
    const h = await w.history()('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_snapshots', source: 'commoncrawl', partial: true, capture_count: 0 });
    expect(h.errors!.map((e) => e.source)).toEqual(['wayback_cdx', 'wayback_available']);
    expect(w.calls.filter((c) => c.kind === 'crawl')).toHaveLength(3);
  });
  it('Common Crawl: two bad-word addresses kill; an nginx 404 that is not "No Captures" is an error', async () => {
    const dead = { cdx: () => timeout(), oldest: () => timeout(), collinfo: () => ok(fx('collinfo.json')) };
    const w = world({ ...dead, crawl: () => ok(fx('commoncrawl-bad.ndjson')) });
    expect(await w.history()('shortleaf.com')).toMatchObject({ status: 'killed', source: 'commoncrawl', partial: true, evidence: [{ url: 'https://shortleaf.com/online-casino' }, { url: 'https://shortleaf.com/buy-viagra' }] });
    const other = world({ ...dead, crawl: () => ok('<html>404</html>', 404) });
    expect(await other.history()('a.com')).toMatchObject({ status: 'error', reason: 'ALL_SOURCES_FAILED' });
  });

  it('5. all sources fail: error, ALL_SOURCES_FAILED, unavailable, three errors, history open, never reused', async () => {
    const w = world({ cdx: () => tls(), oldest: () => busy(), collinfo: () => ok('x', 429, { 'retry-after': '3' }) });
    const h = await w.history()('a.com');
    expect(h).toMatchObject({ status: 'error', reason: 'ALL_SOURCES_FAILED', source: 'unavailable', pages: null, partial: false, first_seen: null, last_seen: null });
    expect(h.errors).toEqual([
      { source: 'wayback_cdx', code: 'NETWORK', http_status: null, detail: 'ECONNRESET', attempts: 4 },
      { source: 'wayback_available', code: 'HTTP_ERROR', http_status: 504, detail: null, attempts: 4 },
      { source: 'commoncrawl', code: 'HTTP_ERROR', http_status: 429, detail: null, attempts: 4 },
    ]);
    const row = { domain: 'a.com', checks: { history: h } };
    expect(reusable([{ date: '2026-11-30', rows: [row] }], '2026-12-01').size).toBe(0);
  });
  it('a timeout is TIMEOUT and a TLS reset keeps its code in detail (SourceError)', async () => {
    const w = world({ cdx: () => tls(), oldest: () => timeout(), collinfo: () => timeout() });
    expect((await w.history()('a.com')).errors!.map((e) => [e.code, e.detail])).toEqual([['NETWORK', 'ECONNRESET'], ['TIMEOUT', 'TimeoutError'], ['TIMEOUT', 'TimeoutError']]);
    expect(new SourceError('x', 'NETWORK').detail).toBeNull();
  });

  it('6. throttle: 10 names with retries and fallbacks, archive.org starts 4 s apart, Common Crawl 1 s apart', async () => {
    const w = world({
      cdx: (d, n) => (d.startsWith('r') ? (n < 3 ? ok('x', 503) : ok(fx('cdx.json'))) : d.startsWith('f') ? timeout() : ok(fx('cdx.json'))),
      oldest: (d) => (d.startsWith('f0') ? busy() : ok(fx('available-closest.json'))), latest: () => ok(fx('available-latest.json')),
      collinfo: () => ok(fx('collinfo.json')), crawl: () => ok(fx('commoncrawl.ndjson')),
    });
    const h = w.history();
    const names = ['ok1.com', 'r1.com', 'f0.com', 'ok2.com', 'r2.com', 'f1.com', 'ok3.com', 'r3.com', 'f2.com', 'ok4.com'];
    const got = [];
    for (const n of names) got.push((await h(n)).source);
    expect(got).toEqual(['wayback_cdx', 'wayback_cdx', 'commoncrawl', 'wayback_cdx', 'wayback_cdx', 'wayback_available', 'wayback_cdx', 'wayback_cdx', 'wayback_available', 'wayback_cdx']);
    const at = (pred: (host: string) => boolean) => gaps(w.calls.filter((c) => pred(c.host)).map((c) => c.at));
    const archive = at((host) => host.endsWith('archive.org'));
    const crawl = at((host) => host === 'index.commoncrawl.org');
    expect(archive.length).toBeGreaterThan(20);
    expect(Math.min(...archive)).toBeGreaterThanOrEqual(4000);
    expect(crawl.length).toBeGreaterThan(2);
    expect(Math.min(...crawl)).toBeGreaterThanOrEqual(1000);
    expect(w.clock() - NOW).toBeLessThan(40 * 60_000 + 15_000);
  });
  it('6. the 40 minutes: the rest is not_checked, and the clock stops within one request of the budget', async () => {
    const w = world({ cdx: () => ok(fx('cdx.json')) });
    const h = w.history();
    const got: History[] = [];
    for (let i = 0; i < 700; i++) got.push(await h(`n${i}.com`));
    expect(got.filter((x) => x.status === 'not_checked').length).toBeGreaterThan(50);
    expect(got.at(-1)).toMatchObject({ status: 'not_checked', reason: 'the time for this run is used', source: null });
    expect(w.clock() - NOW).toBeLessThanOrEqual(40 * 60_000 + 15_000);
  });

  it('7. breaker per source: CDX times out for 3 names, is then skipped, and names 4-10 are still answered', async () => {
    const w = world({ cdx: () => timeout(), oldest: () => ok(fx('available-closest.json')), latest: () => ok(fx('available-latest.json')) });
    const h = w.history();
    const got: History[] = [];
    for (let i = 1; i <= 10; i++) got.push(await h(`n${i}.com`));
    expect(got.map((x) => x.source)).toEqual(Array(10).fill('wayback_available'));
    expect(got.map((x) => x.status)).not.toContain('not_checked');
    expect(got[2]!.errors).toEqual([{ source: 'wayback_cdx', code: 'TIMEOUT', http_status: null, detail: 'TimeoutError', attempts: 4 }]);
    expect(got[3]!.errors).toEqual([{ source: 'wayback_cdx', code: 'SKIPPED_SOURCE_DOWN', http_status: null, detail: null, attempts: 0 }]);
    expect(w.calls.filter((c) => c.kind === 'cdx')).toHaveLength(12);
  });
  it('7. a source that answers resets its streak', async () => {
    const w = world({ cdx: (d) => (d === 'ok.com' ? ok(fx('cdx.json')) : timeout()), oldest: () => ok(fx('available-none.json')) });
    const h = w.history();
    for (const d of ['a.com', 'b.com', 'ok.com', 'c.com', 'd.com', 'e.com']) await h(d);
    expect(w.calls.filter((c) => c.kind === 'cdx' && ['c.com', 'd.com', 'e.com'].includes(c.domain))).toHaveLength(12);
    expect((await h('f.com')).errors![0]!.code).toBe('SKIPPED_SOURCE_DOWN');
  });
});

describe('what an old log still says', () => {
  const pre = (status: History['status']): History => ({ status, pages: 3, partial: false, first_snapshot: '2015-01-01', evidence: [], reason: null });
  const file = (date: string, rows: Record<string, History>) => ({ date, rows: Object.entries(rows).map(([domain, history]) => ({ domain, checks: { history } })) });

  it('8. a row from before CR-139 (no source, errors, ...) is reused as it was, with source "reused"', async () => {
    const reuse = reusable([file('2026-11-20', { 'old.com': pre('no_hits') })], '2026-12-01');
    const w = world({});
    const h = w.history(reuse);
    expect(h.reused!('old.com')).toMatchObject({ ...pre('no_hits'), source: 'reused', reused_from: '2026-11-20' });
    expect(await h('old.com')).toMatchObject({ status: 'no_hits', reused_from: '2026-11-20' });
    expect(w.calls).toHaveLength(0);
    expect(h.reused!('new.com')).toBeNull();
  });
  it('8. only a full CDX read or an old row is reused: never unavailable, out_of_scope or a fallback answer', () => {
    const row = (source: History['source'], status: History['status'] = 'no_hits'): History => ({ ...pre(status), source });
    const reuse = reusable([file('2026-11-25', { 'cdx.com': row('wayback_cdx'), 'old.com': pre('suspect'), 'avail.com': row('wayback_available'), 'crawl.com': row('commoncrawl'), 'gone.com': row('unavailable', 'error'), 'scope.com': { ...pre('not_checked'), source: null, reason: 'out_of_scope' }, 'again.com': row('reused') })], '2026-12-01');
    expect([...reuse.keys()].sort()).toEqual(['cdx.com', 'old.com']);
  });
  it('the reuse window is the last 30 days', () => {
    expect([...reusable([file('2026-10-30', { 'a.com': pre('no_hits') }), file('2026-11-02', { 'b.com': pre('no_hits') })], '2026-12-01').keys()]).toEqual(['b.com']);
  });
});

describe('HISTORY_MAX_NAMES', () => {
  it('is an integer from 0 to 100, default 10', () => {
    expect(historyMaxNames({})).toBe(10);
    expect(historyMaxNames({ HISTORY_MAX_NAMES: '' })).toBe(10);
    expect([historyMaxNames({ HISTORY_MAX_NAMES: '0' }), historyMaxNames({ HISTORY_MAX_NAMES: '40' }), historyMaxNames({ HISTORY_MAX_NAMES: '100' })]).toEqual([0, 40, 100]);
    for (const bad of ['-1', 'abc', '101', '1.5', '1e1', ' 5x']) expect(() => historyMaxNames({ HISTORY_MAX_NAMES: bad }), bad).toThrow(/HISTORY_MAX_NAMES must be an integer from 0 to 100/);
  });
  it('is read from the real environment when nothing is passed', () => {
    const was = process.env.HISTORY_MAX_NAMES;
    try {
      process.env.HISTORY_MAX_NAMES = '40';
      expect(historyMaxNames()).toBe(40);
      delete process.env.HISTORY_MAX_NAMES;
      expect(historyMaxNames()).toBe(10);
    } finally {
      if (was === undefined) delete process.env.HISTORY_MAX_NAMES; else process.env.HISTORY_MAX_NAMES = was;
    }
  });
  it('the script passes the value it read to the run', () => {
    const script = readFileSync('scripts/prefilter.ts', 'utf8');
    expect(script).toMatch(/const maxNames = historyMaxNames\(\)/);
    expect(script).toMatch(/historyMaxNames: maxNames/);
    expect(script.indexOf('historyMaxNames()')).toBeLessThan(script.indexOf('dayReady('));
  });
});

describe('npm run history-check', () => {
  it('9. two names: two JSON lines in the History shape plus domain; no file is written', async () => {
    const w = world({ cdx: (d) => (d === 'one.com' ? ok(fx('cdx.json')) : ok(fx('cdx-empty.json'))) });
    const lines = await historyLines(['One.com', 'two.com'], w.history());
    expect(lines).toHaveLength(2);
    const [a, b] = lines.map((l) => JSON.parse(l) as Record<string, unknown>);
    expect(a).toMatchObject({ domain: 'one.com', status: 'no_hits', source: 'wayback_cdx', first_seen: '2010-06-28', errors: [] });
    expect(b).toMatchObject({ domain: 'two.com', status: 'no_snapshots', source: 'wayback_cdx' });
    for (const k of ['status', 'pages', 'partial', 'first_snapshot', 'evidence', 'reason', 'source', 'first_seen', 'last_seen', 'capture_count', 'errors']) expect(a, k).toHaveProperty(k);
    expect(w.calls.map((c) => c.at)).toEqual([NOW, NOW + 4000]);
  });
  it('9. at most 25 names; a bad name throws before any call; the script writes nothing', async () => {
    const w = world(happy);
    await expect(historyLines(Array.from({ length: 26 }, (_, i) => `n${i}.com`), w.history())).rejects.toThrow(/1 to 25/);
    await expect(historyLines([], w.history())).rejects.toThrow(/1 to 25/);
    await expect(historyLines(['fine.com', 'not a name'], w.history())).rejects.toThrow();
    expect(w.calls).toHaveLength(0);
    const script = readFileSync('scripts/history-check.ts', 'utf8');
    expect(script).not.toMatch(/writeFile|createWriteStream|appendFile|mkdir|['"]git['"]|node:fs/);
    expect(JSON.parse(readFileSync('package.json', 'utf8')).scripts['history-check']).toBe('tsx scripts/history-check.ts');
    expect(existsSync('scripts/history-check.ts')).toBe(true);
  });
});
