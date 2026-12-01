// CR-139: the site-history check on a shortlist, the source chain, the throttle, retries and breakers. Offline: every fetch is a table entry, any other URL throws.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { historyCheck } from '../scripts/history-check.js';
import type { Listing, Feed } from '../src/prefilter/feed.js';
import { createHistory, parseMaxNames, reusable, type History, type HistoryFn } from '../src/prefilter/history.js';
import { runPrefilter, type RunInput, type ShadowRow } from '../src/prefilter/run.js';
import { score } from '../src/prefilter/score.js';
import { parseState } from '../src/state.js';

const NOW = Date.parse('2026-12-01T16:00:00Z');
const BUILT = '2026-12-01T14:00:00Z';
const fx = (name: string) => readFileSync(`tests/fixtures/history/${name}`, 'utf8');

const ok = (body: string) => new Response(body);
const status = (code: number, body = '', headers: Record<string, string> = {}) => new Response(body, { status: code, headers });
const tls = (): never => { throw new TypeError('fetch failed', { cause: { code: 'ECONNRESET' } }); };
const timeout = (): never => { throw new DOMException('timeout', 'TimeoutError'); };

const CDX = /web\.archive\.org\/cdx\/search/;
const AVAIL_FIRST = /archive\.org\/wayback\/available\?url=[^&]+&timestamp=19960101/;
const AVAIL_LAST = /archive\.org\/wayback\/available\?url=[^&]+$/;
const COLLINFO = /index\.commoncrawl\.org\/collinfo\.json/;
const CC = /index\.commoncrawl\.org\/CC-MAIN-2026-\d\d-index\?/;
const domainOf = (url: string) => /[?&]url=([^&]+)/.exec(url)![1]!;

type Route = { match: RegExp; reply: (n: number, url: string) => Response; ms?: number };
/** A mock clock and a fetch that serves only the table: any other URL is recorded and throws. */
function world(routes: Route[]) {
  const w = { t: NOW, starts: [] as { url: string; at: number }[], unmocked: [] as string[], sleeps: [] as number[] };
  const counts = new Map<Route, number>();
  const fetchFn = (async (url: string) => {
    w.starts.push({ url, at: w.t });
    const route = routes.find((r) => r.match.test(url));
    if (!route) { w.unmocked.push(url); throw new Error(`unmocked ${url}`); }
    const n = counts.get(route) ?? 0;
    counts.set(route, n + 1);
    w.t += route.ms ?? 1000;
    return route.reply(n, url);
  }) as typeof fetch;
  const sleep = async (ms: number) => { w.sleeps.push(ms); w.t += ms; };
  const history = (reuse?: Parameters<typeof createHistory>[3]) => createHistory(() => w.t, sleep, fetchFn, reuse);
  const calls = (re: RegExp) => w.starts.filter((s) => re.test(s.url));
  return { w, fetchFn, sleep, history, calls };
}
const R = (match: RegExp, reply: Route['reply'], ms?: number): Route => ({ match, reply, ...(ms === undefined ? {} : { ms }) });

describe('source chain', () => {
  it('3. CDX 429 (Retry-After 10), then 503, then 200: one answer, 3 calls, waits of at least 10 s and 8 s', async () => {
    const { w, history, calls } = world([R(CDX, (n) => (n === 0 ? status(429, 'slow down', { 'retry-after': '10' }) : n === 1 ? status(503, fx('nginx-504.html')) : ok(fx('cdx.json'))))]);
    const h = await history()('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_hits', source: 'wayback_cdx', errors: [], pages: 3, capture_count: 4, partial: false, first_seen: '2010-06-28', last_seen: '2022-07-04', first_snapshot: '2010-06-28' });
    expect(calls(CDX)).toHaveLength(3);
    const gaps = w.starts.slice(1).map((s, i) => s.at - w.starts[i]!.at);
    expect(gaps[0]).toBeGreaterThanOrEqual(10_000);
    expect(gaps[1]).toBeGreaterThanOrEqual(8000);
    expect(w.sleeps).toEqual(expect.arrayContaining([10_000, 8000]));
    expect(h.sample).toHaveLength(4);
  });
  it('an empty answer, [] or nothing, is "no captures", not an error', async () => {
    for (const body of [fx('cdx-empty.json'), '']) {
      const { history } = world([R(CDX, () => ok(body))]);
      expect(await history()('x.com')).toMatchObject({ status: 'no_snapshots', source: 'wayback_cdx', errors: [], partial: false });
    }
  });
  it('4. CDX fails 4 times (timeout, TLS, 429, 5xx): availability answers with first_seen and last_seen, partial', async () => {
    const seq = [timeout, tls, () => status(429), () => status(503)];
    const { history, calls } = world([R(CDX, (n) => seq[n]!() as Response), R(AVAIL_FIRST, () => ok(fx('available-first.json'))), R(AVAIL_LAST, () => ok(fx('available-last.json')))]);
    const h = await history()('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_hits', source: 'wayback_available', partial: true, first_seen: '2010-06-28', last_seen: '2023-11-05', capture_count: null, first_snapshot: null });
    expect(h.errors).toEqual([{ source: 'wayback_cdx', code: 'HTTP_ERROR', http_status: 503, detail: null, attempts: 4 }]);
    expect(calls(CDX)).toHaveLength(4);
    expect(calls(/wayback\/available/)).toHaveLength(2);
  });
  it('4. availability with no snapshots is an answer: no_snapshots, partial', async () => {
    const { history } = world([R(CDX, () => status(503)), R(AVAIL_FIRST, () => ok(fx('available-none.json')))]);
    expect(await history()('x.com')).toMatchObject({ status: 'no_snapshots', source: 'wayback_available', partial: true });
  });
  const crawlRoutes = (cc: Route['reply']) => [R(CDX, () => status(503)), R(/wayback\/available/, () => status(503, fx('nginx-504.html'))), R(COLLINFO, () => ok(fx('collinfo.json'))), R(CC, cc)];
  it('4. CDX and availability fail: Common Crawl answers, from the newest 3 collections, partial', async () => {
    const { history, calls } = world(crawlRoutes(() => ok(fx('cc.ndjson'))));
    const h = await history()('shortleaf.com');
    expect(h).toMatchObject({ status: 'no_hits', source: 'commoncrawl', partial: true, first_seen: '2026-09-01', last_seen: '2026-09-02', capture_count: 6 });
    expect(h.errors!.map((e) => [e.source, e.attempts])).toEqual([['wayback_cdx', 4], ['wayback_available', 4]]);
    expect(calls(CC).map((c) => /CC-MAIN-2026-\d\d/.exec(c.url)![0])).toEqual(['CC-MAIN-2026-40', 'CC-MAIN-2026-33', 'CC-MAIN-2026-26']);
    expect(calls(COLLINFO)).toHaveLength(1);
  });
  it('4. Common Crawl 404 "No Captures found" is an answer: no_snapshots, partial, not an error', async () => {
    const { history } = world(crawlRoutes(() => status(404, fx('cc-404.json'))));
    const h = await history()('x.com');
    expect(h).toMatchObject({ status: 'no_snapshots', source: 'commoncrawl', partial: true });
    expect(h.status).not.toBe('error');
  });
  it('4. two bad-word addresses from Common Crawl kill', async () => {
    const { history } = world(crawlRoutes(() => ok(fx('cc-bad.ndjson'))));
    expect(await history()('x.com')).toMatchObject({ status: 'killed', source: 'commoncrawl', evidence: [{ url: 'https://x.com/casino-bonus' }, { url: 'https://x.com/cheap-viagra' }, { url: 'https://x.com/casino-bonus' }, { url: 'https://x.com/cheap-viagra' }, { url: 'https://x.com/casino-bonus' }] });
  });
  it('CDX rows with two bad-word addresses kill; non-200 rows are not scanned', async () => {
    const { history } = world([R(CDX, () => ok(fx('cdx-bad.json')))]);
    expect(await history()('x.com')).toMatchObject({ status: 'killed', source: 'wayback_cdx', partial: false });
  });
  it('a 4xx other than 429 is not retried: it goes to the next source', async () => {
    const { history, calls } = world([R(CDX, () => status(403, 'no')), R(AVAIL_FIRST, () => ok(fx('available-none.json')))]);
    const h = await history()('x.com');
    expect(calls(CDX)).toHaveLength(1);
    expect(h.errors).toEqual([{ source: 'wayback_cdx', code: 'HTTP_ERROR', http_status: 403, detail: null, attempts: 1 }]);
  });

  const failing = () => world([R(CDX, () => tls()), R(/wayback\/available/, () => status(503)), R(COLLINFO, () => status(504, fx('nginx-504.html')))]);
  it('5. every source fails: error, ALL_SOURCES_FAILED, unavailable, three errors, never reused', async () => {
    const { history } = failing();
    const h = await history()('x.com');
    expect(h).toMatchObject({ status: 'error', reason: 'ALL_SOURCES_FAILED', source: 'unavailable', first_seen: null, capture_count: null });
    expect(h.errors).toEqual([
      { source: 'wayback_cdx', code: 'NETWORK', http_status: null, detail: 'ECONNRESET', attempts: 4 },
      { source: 'wayback_available', code: 'HTTP_ERROR', http_status: 503, detail: null, attempts: 4 },
      { source: 'commoncrawl', code: 'HTTP_ERROR', http_status: 504, detail: null, attempts: 4 },
    ]);
    expect(reusable([{ date: '2026-11-30', rows: [{ domain: 'x.com', checks: { history: h } }] }], '2026-12-01').size).toBe(0);
  });
});

const approvalState = () => parseState(JSON.stringify({ domains: [], ledger: [] }));
const listing = (k: number, o: Partial<Listing> = {}): Listing => ({
  domain: `name${String.fromCharCode(97 + (k % 26))}${String.fromCharCode(97 + Math.floor(k / 26))}.com`, auctionId: String(k), type: 'Bid', endsAt: NOW + (20 + (k % 5)) * 3_600_000,
  priceCents: 1500 + k * 150, bids: 1 + ((k * 7) % 9), age: 5 + (k % 11), adult: false, exactMatchTlds: k % 5, developedTlds: 1 + (k % 4), valuation: ((k * 13) % 40) * 50, keywordRegistrations: (k * 3) % 50, ...o,
});
const closeout = (k: number): Listing => listing(100 + k, { type: 'BuyNow', bids: 0, priceCents: 500 + k * 100, endsAt: NOW + 3 * 3_600_000, developedTlds: 3, age: 9 });
const feed = (listings: Listing[]): Feed => ({ builtAt: Date.parse(BUILT), listings, counts: { read: listings.length, not_com: 0, not_letters: 0, too_long: 0, unreadable: 0 } });
const clean = { status: 'clean' as const, threatTypes: [], checkedAt: new Date(NOW), errorCode: null };
const input = (history: HistoryFn, o: Partial<RunInput> = {}): RunInput => ({
  state: approvalState(), now: () => NOW, kills: new Set(), logged: [], closed: new Set(), auctions: feed(Array.from({ length: 40 }, (_, k) => listing(k))), endingToday: feed([]),
  closeouts: feed(Array.from({ length: 5 }, (_, k) => closeout(k))), webRisk: async () => clean, history, ...o,
});
const cdxOnly = () => world([R(CDX, () => ok(fx('cdx.json')))]);

/** The rule of CR-139 item 1, written out again: rank_le40 first, then rank, alternating. */
function expectedShortlist(rows: readonly ShadowRow[], cap: number, skip: ReadonlySet<string> = new Set()): string[] {
  const auctions = rows.filter((r) => r.source === 'auction' && !skip.has(r.domain));
  const a = auctions.filter((r) => r.rank_le40 !== null).sort((x, y) => x.rank_le40! - y.rank_le40!).map((r) => r.domain);
  const b = [...auctions].sort((x, y) => x.rank - y.rank).map((r) => r.domain);
  const out: string[] = [];
  for (let k = 0; out.length < cap && (a.length || b.length); k++) {
    const list = k % 2 === 0 ? a : b;
    const d = list.shift();
    if (d && !out.includes(d)) out.push(d);
    else if (d) k++; // a duplicate: the same list gives its next name
  }
  return out;
}

describe('the shortlist', () => {
  it('1. 40 auctions + 5 closeouts, cap 10: exactly 10 names asked, the alternating picks, in order', async () => {
    const { w, history } = cdxOnly();
    const r = await runPrefilter(input(history(), { historyMaxNames: '10' }));
    const asked = w.starts.map((s) => domainOf(s.url));
    expect(new Set(asked).size).toBe(10);
    expect(asked).toHaveLength(10);
    expect(asked).toEqual(r.history_coverage.shortlist);
    const expected = expectedShortlist(r.rows, 10);
    expect(r.history_coverage.shortlist).toEqual(expected);
    expect(r.rows.find((x) => x.domain === expected[0])!.rank_le40).toBe(1);
    expect(r.rows.find((x) => x.domain === expected[1])!.rank).toBeLessThanOrEqual(2);
    expect(r.history_coverage.max_names).toBe(10);
    expect(w.unmocked).toEqual([]);
  });
  it('1. the default is 10; closeouts are asked only when auctions run out', async () => {
    const { w, history } = cdxOnly();
    const r = await runPrefilter(input(history(), { auctions: feed([0, 1, 2].map((k) => listing(k))) }));
    expect(w.starts).toHaveLength(8); // 3 auctions + 5 closeouts, under the cap of 10
    expect(r.history_coverage.shortlist.filter((d) => r.rows.find((x) => x.domain === d)!.source === 'closeout')).toHaveLength(5);
    expect(r.history_coverage).toMatchObject({ checked: 8, out_of_scope: 0, max_names: 10 });
  });
  it('1. HISTORY_MAX_NAMES=0 asks nothing; a bad value fails before any network', async () => {
    const { w, history } = cdxOnly();
    let risk = 0;
    const r = await runPrefilter(input(history(), { historyMaxNames: '0', webRisk: async () => { risk++; return clean; } }));
    expect([w.starts.length, r.history_coverage.out_of_scope, r.history_coverage.shortlist]).toEqual([0, 45, []]);
    risk = 0;
    for (const bad of ['-1', 'abc', '101', '1.5', ' ']) {
      await expect(runPrefilter(input(history(), { historyMaxNames: bad, webRisk: async () => { risk++; return clean; } }))).rejects.toThrow(/HISTORY_MAX_NAMES/);
      expect(() => parseMaxNames(bad)).toThrow(/HISTORY_MAX_NAMES/);
    }
    expect([risk, w.starts.length]).toEqual([0, 0]);
    expect([parseMaxNames(undefined), parseMaxNames(''), parseMaxNames('100'), parseMaxNames('0')]).toEqual([10, 10, 100, 0]);
  });
  it('2. the other 35 are out_of_scope, not errors, still open, and the numbers add up', async () => {
    const { history } = cdxOnly();
    const r = await runPrefilter(input(history()));
    const out = r.rows.filter((x) => x.checks.history.reason === 'out_of_scope');
    expect(out).toHaveLength(35);
    for (const x of out) {
      expect(x.checks.history).toMatchObject({ status: 'not_checked', reason: 'out_of_scope', source: null });
      expect(x.open_checks).toContain('history');
    }
    const c = r.history_coverage;
    expect([c.out_of_scope, c.error, c.not_checked, c.checked, c.reused]).toEqual([35, 0, 0, 10, 0]);
    expect(c.checked + c.reused + c.not_checked + c.error + c.out_of_scope).toBe(45);
  });
  it('2. a reused name gets its old answer with no call and takes no place', async () => {
    const first = await runPrefilter(input(cdxOnly().history()));
    const top = first.history_coverage.shortlist[0]!;
    const old: History = { status: 'no_hits', pages: 3, partial: false, first_snapshot: '2015-01-01', evidence: [], reason: null };
    const { w, history } = cdxOnly();
    const reuse = reusable([{ date: '2026-11-25', rows: [{ domain: top, checks: { history: old } }] }], '2026-12-01');
    const r = await runPrefilter(input(history(reuse)));
    expect(w.starts.map((s) => domainOf(s.url))).not.toContain(top);
    expect(w.starts).toHaveLength(10);
    expect(r.rows.find((x) => x.domain === top)!.checks.history).toMatchObject({ status: 'no_hits', reused_from: '2026-11-25', source: 'reused' });
    expect(r.history_coverage.shortlist).toEqual(expectedShortlist(r.rows, 10, new Set([top])));
    expect(r.history_coverage).toMatchObject({ reused: 1, checked: 10, out_of_scope: 34 });
  });
});

describe('time, throttle, breakers', () => {
  it('6. 10 names with retries and fallbacks: no two archive.org starts under 4 s, no two Common Crawl starts under 1 s, inside the budget', async () => {
    const tries = new Map<string, number>();
    const tick = (key: string) => { const n = tries.get(key) ?? 0; tries.set(key, n + 1); return n; };
    const kind = (url: string) => Number(/name(\d)/.exec(domainOf(url))![1]) % 3;
    const { w, history } = world([
      R(CDX, (_, u) => (kind(u) === 0 ? (tick(`c${domainOf(u)}`) < 2 ? status(429, '', { 'retry-after': '5' }) : ok(fx('cdx.json'))) : kind(u) === 1 ? status(503) : tls())),
      R(AVAIL_FIRST, (_, u) => (kind(u) === 1 ? ok(fx('available-first.json')) : timeout()), 15_000),
      R(AVAIL_LAST, () => ok(fx('available-last.json'))),
      R(COLLINFO, () => ok(fx('collinfo.json'))),
      R(CC, () => ok(fx('cc.ndjson'))),
    ]);
    const h = history();
    const out: History[] = [];
    for (let k = 0; k < 10; k++) out.push(await h(`name${k}.com`));
    expect(out.map((x) => x.source)).toEqual(['wayback_cdx', 'wayback_available', 'commoncrawl', 'wayback_cdx', 'wayback_available', 'commoncrawl', 'wayback_cdx', 'wayback_available', 'commoncrawl', 'wayback_cdx']);
    const gaps = (re: RegExp) => { const s = w.starts.filter((x) => re.test(x.url)).map((x) => x.at); return s.slice(1).map((t, i) => t - s[i]!); };
    expect(Math.min(...gaps(/\/\/(web\.)?archive\.org/))).toBeGreaterThanOrEqual(4000);
    expect(Math.min(...gaps(/commoncrawl\.org/))).toBeGreaterThanOrEqual(1000);
    expect(w.t - NOW).toBeLessThan(40 * 60_000);
    expect(w.unmocked).toEqual([]);
  });
  it('6. when the 40 minutes are used the rest is not_checked, and the clock stops within one request of the budget', async () => {
    const { w, history } = world([R(CDX, (n) => (n % 2 === 0 ? status(503) : ok(fx('cdx.json'))), 15_000)]);
    const h = history();
    const out: History[] = [];
    for (let k = 0; k < 200; k++) out.push(await h(`n${k}.com`));
    const late = out.filter((x) => x.status === 'not_checked');
    expect(late.length).toBeGreaterThan(0);
    expect(late.every((x) => x.reason === 'the time for this run is used' && x.source === null)).toBe(true);
    expect(out.slice(0, 5).every((x) => x.status === 'no_hits')).toBe(true);
    expect(w.t - NOW).toBeLessThanOrEqual(40 * 60_000 + 15_000 + 4000);
  });
  it('7. CDX always times out: skipped after 3 names, names 4-10 still answered, none not_checked', async () => {
    const { history, calls } = world([R(CDX, () => timeout(), 15_000), R(AVAIL_FIRST, () => ok(fx('available-first.json'))), R(AVAIL_LAST, () => ok(fx('available-last.json')))]);
    const h = history();
    const out: History[] = [];
    for (let k = 0; k < 10; k++) out.push(await h(`n${k}.com`));
    expect(calls(CDX)).toHaveLength(12);
    expect(out.every((x) => x.source === 'wayback_available' && x.status === 'no_hits')).toBe(true);
    expect(out.map((x) => x.errors![0]!.code)).toEqual(['TIMEOUT', 'TIMEOUT', 'TIMEOUT', ...Array(7).fill('SKIPPED_SOURCE_DOWN')]);
    expect(out[3]!.errors).toEqual([{ source: 'wayback_cdx', code: 'SKIPPED_SOURCE_DOWN', http_status: null, detail: null, attempts: 0 }]);
    expect(out.some((x) => x.status === 'not_checked')).toBe(false);
  });
  it('5. in a run, an all-fail name is an error that keeps history open, and one more try is made at the end', async () => {
    const { w, history } = failing2();
    const r = await runPrefilter(input(history(), { auctions: feed([listing(1)]), closeouts: feed([]) }));
    expect(r.rows[0]!.checks.history).toMatchObject({ status: 'error', reason: 'ALL_SOURCES_FAILED', source: 'unavailable' });
    expect(r.rows[0]!.open_checks).toContain('history');
    expect(r.history_coverage).toMatchObject({ error: 1, checked: 0, out_of_scope: 0 });
    expect(w.starts.length).toBeGreaterThan(0);
  });
});
const failing2 = () => world([R(CDX, () => tls()), R(/wayback\/available/, () => status(503)), R(COLLINFO, () => status(504, fx('nginx-504.html')))]);

describe('backward compatible', () => {
  it('8. a pre-CR shadow row is reused; fallback, unavailable and out_of_scope answers are not', () => {
    const pre = { status: 'no_hits', pages: 3, partial: false, first_snapshot: '2015-01-01', evidence: [], reason: null } as History;
    const row = (domain: string, h: Partial<History>) => ({ domain, checks: { history: { ...pre, ...h } as History } });
    const got = reusable([{ date: '2026-11-25', rows: [
      row('pre.com', {}), row('cdx.com', { source: 'wayback_cdx' }), row('avail.com', { source: 'wayback_available', partial: true }), row('cc.com', { source: 'commoncrawl', partial: true }),
      row('down.com', { status: 'error', source: 'unavailable' }), row('out.com', { status: 'not_checked', reason: 'out_of_scope', source: null }),
    ] }], '2026-12-01');
    expect([...got.keys()]).toEqual(['pre.com', 'cdx.com']);
  });
  it('8. a new row has every old History key with the old types; the run keeps every old key', async () => {
    const { history } = cdxOnly();
    const r = await runPrefilter(input(history()));
    const h = r.rows.find((x) => x.checks.history.status === 'no_hits')!.checks.history;
    expect([typeof h.status, typeof h.pages, typeof h.partial, typeof h.first_snapshot, Array.isArray(h.evidence), h.reason]).toEqual(['string', 'number', 'boolean', 'string', true, null]);
    for (const k of ['checked', 'reused', 'not_checked', 'error']) expect(typeof (r.history_coverage as Record<string, unknown>)[k]).toBe('number');
    expect(Object.keys(r.summary.auction!)).toEqual(expect.arrayContaining(['top25', 'top25_le40', 'checked', 'logged', 'dropped', 'counts', 'file_built_at']));
    expect(r.score_version).toBeDefined();
    expect(r.summary.auction!.top25_le40!.length).toBeGreaterThan(0);
  });
  it('8. scores and ranks are the same as when every name is asked (history mocked to no_hits)', async () => {
    const mock = async (): Promise<History> => ({ status: 'no_hits', pages: 3, partial: false, first_snapshot: '2015-01-01', evidence: [], reason: null });
    const small = await runPrefilter(input(mock, { historyMaxNames: 10 }));
    const all = await runPrefilter(input(mock, { historyMaxNames: 100 }));
    const pick = (rs: ShadowRow[]) => rs.map((r) => [r.domain, r.score, r.rank, r.rank_le40]);
    expect(pick(small.rows)).toEqual(pick(all.rows));
    for (const r of small.rows) expect(r.score).toBe(score(r.source, { domain: r.domain, priceCents: r.price_cents, bids: r.bids, valuation: r.valuation, exactMatchTlds: r.exact_match_tlds, keywordRegistrations: r.keyword_registrations, age: r.age }));
    expect(small.summary.auction!.top25).toEqual(all.summary.auction!.top25);
  });
  it('a history-killed name is never ranked or logged, as before', async () => {
    const bad = async (d: string): Promise<History> => ({ status: d === listing(3).domain ? 'killed' : 'no_hits', pages: 2, partial: false, first_snapshot: null, evidence: [], reason: null });
    const r = await runPrefilter(input(bad, { historyMaxNames: 100 }));
    expect(r.rows.some((x) => x.domain === listing(3).domain)).toBe(false);
    expect(r.killed.filter((k) => k.by === 'history').map((k) => k.domain)).toEqual([listing(3).domain]);
    expect(r.rows.filter((x) => x.source === 'auction').map((x) => x.rank).sort((a, b) => a - b)).toEqual(Array.from({ length: 39 }, (_, k) => k + 1));
    expect(r.summary.auction!.logged).toBe(39);
  });
});

describe('npm run history-check', () => {
  it('9. two names, two JSON lines in the History shape plus domain; no file is written', async () => {
    const { history } = world([R(CDX, (_, u) => ok(domainOf(u) === 'a.com' ? fx('cdx.json') : fx('cdx-empty.json')))]);
    const lines: string[] = [];
    await historyCheck(['A.com', 'b.com'], history(), (l) => lines.push(l));
    const got = lines.map((l) => JSON.parse(l) as Record<string, unknown>);
    expect(got.map((g) => g.domain)).toEqual(['a.com', 'b.com']);
    expect(got[0]).toMatchObject({ status: 'no_hits', source: 'wayback_cdx', pages: 3, partial: false, errors: [] });
    expect(got[1]).toMatchObject({ status: 'no_snapshots', source: 'wayback_cdx' });
    for (const k of ['status', 'pages', 'partial', 'first_snapshot', 'evidence', 'reason', 'source', 'first_seen', 'last_seen', 'capture_count', 'errors']) expect(got[0]).toHaveProperty(k);
    expect(readFileSync('scripts/history-check.ts', 'utf8')).not.toMatch(/node:fs|writeFile|appendFile|git/);
    await expect(historyCheck(Array.from({ length: 26 }, (_, k) => `n${k}.com`), history(), () => {})).rejects.toThrow(/usage/);
  });
});
