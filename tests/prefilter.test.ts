import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { feedObjects, readFeed, type Feed, type Listing } from '../src/prefilter/feed.js';
import { createHistory, historyMaxNames, readHistory, reusable, type History } from '../src/prefilter/history.js';
import { gate, metrics, runPrefilter, type CloseRow, type RunInput, type ShadowRow } from '../src/prefilter/run.js';
import { ranks, score } from '../src/prefilter/score.js';
import type { WebRisk } from '../src/sources/web-risk.js';
import { parseState, type State } from '../src/state.js';

const NOW = Date.parse('2026-11-25T15:25:00Z');
const BUILT = '2026-11-25T14:00:00Z';
const TOMORROW = '2026-11-26T18:00:00Z';
const approval = { approved_on: '2026-10-04', ref: 'r' };
const state = (extra: { domains?: unknown[]; ledger?: unknown[] } = {}): State => parseState(JSON.stringify({
  domains: [
    { domain: 'oldname.com', display_name: 'OldName.com', deal_id: 'D-001', registrar: 'porkbun', expiry_date: '2027-10-04', status: 'owned', do_not_renew_since: '2026-11-23' },
    { domain: 'mine.com', display_name: 'Mine.com', deal_id: 'D-005', registrar: 'godaddy', expiry_date: '2027-10-04', status: 'owned', renewal_cents: 2200 },
    ...(extra.domains ?? []),
  ],
  ledger: [
    { id: 1, date: '2026-10-04', type: 'purchase', domain: 'oldname.com', amount_cents: -1108, note: 'n', approval },
    { id: 2, date: '2026-10-05', type: 'purchase', domain: 'mine.com', amount_cents: -2419, note: 'n', approval },
    ...(extra.ledger ?? []),
  ],
}));

const raw = (o: Record<string, unknown> = {}) => ({ domainName: 'GOODNAME.COM', link: 'https://x/goodname-com-738327432?isc=y', auctionType: 'Bid', auctionEndTime: TOMORROW, price: '$12', numberOfBids: 2, domainAge: 9, isAdult: false, exactMatchTlds: 4, developedTlds: 3, ...o });
const file = (rows: unknown[], meta: unknown = { lastBuildDate: BUILT, fieldDescription: { domainName: 'a "name" {[' } }) => JSON.stringify({ meta, data: rows }, null, 1);
async function* pieces(text: string, size = 7) { for (let i = 0; i < text.length; i += size) yield text.slice(i, i + size); }
const read = (rows: unknown[], meta?: unknown) => readFeed(pieces(file(rows, meta)), NOW);

describe('the inventory file', () => {
  it('reads every row across pieces, with braces and quotes inside text', async () => {
    const rows = [raw(), raw({ domainName: 'OTHER.COM', description: 'odd "}]{[ \\ text' })];
    for (const size of [1, 2, 13, 100_000]) {
      const seen: unknown[] = [];
      for await (const o of feedObjects(pieces(file(rows), size))) if (o.kind === 'row') seen.push(JSON.parse(o.text));
      expect(seen).toEqual(rows);
    }
    expect((await read(rows)).listings[0]).toEqual({ domain: 'goodname.com', auctionId: '738327432', type: 'Bid', endsAt: Date.parse(TOMORROW), priceCents: 1200, bids: 2, age: 9, adult: false, exactMatchTlds: 4, developedTlds: 3, valuation: 0, keywordRegistrations: 0 });
  });
  it('drops other endings, digits, hyphens and names over 13 letters, and counts each', async () => {
    const f = await read([raw(), raw({ domainName: 'A.NET' }), raw({ domainName: 'ABC1.COM' }), raw({ domainName: 'A-B.COM' }), raw({ domainName: 'ABCDEFGHIJKLM.COM' }), raw({ domainName: 'ABCDEFGHIJKLMN.COM' })]);
    expect(f.listings.map((l) => l.domain)).toEqual(['goodname.com', 'abcdefghijklm.com']);
    expect(f.counts).toEqual({ read: 6, not_com: 1, not_letters: 2, too_long: 1, unreadable: 0 });
  });
  it('a price of $1,234 and $5.50 is read exactly; an age that is missing is null', async () => {
    const f = await read([raw({ price: '$1,234' }), raw({ price: '$5.50', domainAge: undefined })]);
    expect(f.listings.map((l) => [l.priceCents, l.age])).toEqual([[123_400, 9], [550, null]]);
  });
  it('cut short, stale, undated, empty or changed is an error, never an empty list', async () => {
    const whole = file([raw(), raw()]);
    for (const cut of [whole.length - 1, whole.length - 3, 400]) await expect(readFeed(pieces(whole.slice(0, cut)), NOW)).rejects.toThrow(/ends early/);
    await expect(readFeed(pieces(''), NOW)).rejects.toThrow(/ends early/);
    await expect(readFeed(pieces('{"data":[}]}'), NOW)).rejects.toThrow(/not valid JSON/);
    await expect(read([raw()], { lastBuildDate: '2026-11-25T03:00:00Z' })).rejects.toThrow(/12 hours/);
    await expect(read([raw()], { title: 'x' })).rejects.toThrow(/no build date/);
    await expect(read([])).rejects.toThrow(/no usable rows/);
    await expect(read([raw(), raw({ price: 'call us' })])).rejects.toThrow(/over 1%/);
    await expect(read([{ name: 'x' }])).rejects.toThrow(/over 1%/);
  });
});

const listing = (o: Partial<Listing> = {}): Listing => ({ domain: 'goodname.com', auctionId: '1', type: 'Bid', endsAt: Date.parse(TOMORROW), priceCents: 1200, bids: 2, age: 9, adult: false, exactMatchTlds: 4, developedTlds: 3, valuation: 0, keywordRegistrations: 0, ...o });
const closeout = (o: Partial<Listing> = {}): Listing => listing({ type: 'BuyNow', bids: 0, priceCents: 1100, endsAt: Date.parse('2026-11-25T18:00:00Z'), ...o });
const feed = (listings: Listing[]): Feed => ({ builtAt: Date.parse(BUILT), listings, counts: { read: listings.length, not_com: 0, not_letters: 0, too_long: 0, unreadable: 0 } });
const row = (o: Partial<ShadowRow> = {}): ShadowRow => ({ domain: 'goodname.com', source: 'auction', logged_at: '2026-11-24T17:25:00+02:00', ends_at: '2026-11-25T20:00:00+02:00', ...o } as ShadowRow);
const no = { state: state(), kills: new Set<string>(), logged: [] as ShadowRow[] };
const dropped = (source: 'auction' | 'closeout', l: Listing, i: Partial<typeof no> = {}) => Object.keys(gate(source, feed([l]), { ...no, ...i }, NOW).dropped)[0] ?? 'left';

describe('the gates', () => {
  it('an auction: 16 hours left, one bid, not adult, not owned, not killed before, not just logged', () => {
    expect(dropped('auction', listing())).toBe('left');
    expect(dropped('auction', listing({ endsAt: NOW + 16 * 3_600_000 }))).toBe('left');
    expect(dropped('auction', listing({ endsAt: NOW + 16 * 3_600_000 - 1 }))).toBe('under_16h');
    expect(dropped('auction', listing({ bids: 0 }))).toBe('no_bid');
    expect(dropped('auction', listing({ adult: true }))).toBe('adult');
    expect(dropped('auction', listing({ type: 'BuyNow' }))).toBe('wrong_type');
    expect(dropped('auction', listing({ domain: 'mine.com' }))).toBe('owned');
    expect(dropped('auction', listing(), { kills: new Set(['goodname.com']) })).toBe('prior_kill');
    expect(dropped('auction', listing(), { logged: [row()] })).toBe('already_logged');
    expect(dropped('auction', listing(), { logged: [row({ logged_at: '2026-11-10T17:25:00+02:00' })] })).toBe('left');
  });
  it('a closeout: $5 to $11, live on 3 endings, 5 years old, not ended', () => {
    for (const ok of [{}, { priceCents: 500 }, { age: 5 }]) expect(dropped('closeout', closeout(ok))).toBe('left');
    for (const priceCents of [499, 1101]) expect(dropped('closeout', closeout({ priceCents }))).toBe('price');
    for (const o of [{ developedTlds: 2 }, { age: 4 }, { age: null }]) expect(dropped('closeout', closeout(o))).toBe('no_demand_sign');
    expect(dropped('closeout', closeout({ endsAt: NOW }))).toBe('ended');
    expect(dropped('closeout', closeout({ type: 'Bid' }))).toBe('wrong_type');
  });
  it('the caps: $250 a name, $1,500 in total with the year-2 money, 40 names, $300 of closeouts', () => {
    expect(dropped('auction', listing({ priceCents: 25_000 }))).toBe('left');
    expect(dropped('auction', listing({ priceCents: 25_001 }))).toBe('over_per_name');
    const spent = (cents: number) => state({ ledger: [{ id: 3, date: '2026-11-01', type: 'cost', domain: null, amount_cents: -cents, note: 'n', approval: null }] });
    const room = 150_000 - 1108 - 2419 - 2200; // the year-2 renewal of mine.com; none is kept for oldname.com
    expect(dropped('auction', listing({ priceCents: 1200 }), { state: spent(room - 1200) })).toBe('left');
    expect(dropped('auction', listing({ priceCents: 1200 }), { state: spent(room - 1199) })).toBe('over_total');
    const n = Array.from({ length: 38 }, (_, k) => k + 10);
    const full = state({ domains: n.map((k) => ({ domain: `n${k}.com`, display_name: `N${k}.com`, deal_id: `D-0${k}`, registrar: 'godaddy', expiry_date: '2027-10-04', status: 'owned', renewal_cents: 1 })), ledger: n.map((k, i) => ({ id: i + 3, date: '2026-10-05', type: 'purchase', domain: `n${k}.com`, amount_cents: -100, note: 'n', approval })) });
    expect(dropped('auction', listing(), { state: full })).toBe('over_slots');
    const pilot = (cents: number) => state({ domains: [{ domain: 'co.com', display_name: 'Co.com', deal_id: 'D-006', registrar: 'godaddy', expiry_date: '2027-10-04', status: 'owned', renewal_cents: 1 }], ledger: [{ id: 3, date: '2026-11-24', type: 'purchase', domain: 'co.com', amount_cents: -25_000, note: 'n', source: 'closeout', approval: { approved_on: '2026-11-24', ref: 'r' } }, { id: 4, date: '2026-11-24', type: 'cost', domain: 'co.com', amount_cents: -cents, note: 'n', approval: null }] });
    expect(dropped('closeout', closeout(), { state: pilot(3900) })).toBe('left');
    expect(dropped('closeout', closeout(), { state: pilot(3901) })).toBe('over_closeout_pilot');
    expect(dropped('auction', listing(), { state: pilot(3901) })).toBe('left');
  });
});

const nothing: History = { status: 'no_hits', pages: 3, partial: false, first_snapshot: '2015-01-01', evidence: [], reason: null };
const risk = (status: WebRisk['status']): WebRisk => ({ status, threatTypes: status === 'flagged' ? ['MALWARE'] : [], checkedAt: new Date(NOW), errorCode: status === 'error' ? 'TIMEOUT' : status === 'missing_key' ? 'KEY_MISSING' : null });
const run = (o: Partial<RunInput> = {}) => runPrefilter({ ...no, now: () => NOW, auctions: feed([listing()]), endingToday: feed([]), closeouts: feed([closeout({ domain: 'closeout.com' })]), closed: new Set(), webRisk: async () => risk('clean'), history: async () => nothing, ...o });

describe('a run', () => {
  it('logs every name left, from both files, and never says the budget is within', async () => {
    const r = await run();
    expect(r.rows.map((x) => [x.domain, x.source, x.price_cents, x.budget])).toEqual([['goodname.com', 'auction', 1200, 'unknown'], ['closeout.com', 'closeout', 1100, 'unknown']]);
    expect(r.rows[0]).toMatchObject({ auction_id: '1', bids: 2, ends_at: '2026-11-26T20:00:00+02:00', checks: { trademark: { status: 'not_checked' }, spamhaus: { status: 'not_checked' } }, open_checks: ['budget', 'trademark', 'spamhaus'] });
  });
  it('a missing key, an error or an unread history stays open; a flagged name is killed', async () => {
    for (const s of ['missing_key', 'error'] as const) {
      const [x] = (await run({ webRisk: async () => risk(s) })).rows;
      expect(x!.checks.web_risk.status).toBe(s);
      expect(x!.open_checks).toContain('web_risk');
    }
    for (const h of [{ status: 'error' }, { status: 'not_checked' }, { status: 'suspect' }, { partial: true }] as Partial<History>[]) expect((await run({ history: async () => ({ ...nothing, ...h }) })).rows[0]!.open_checks, JSON.stringify(h)).toContain('history');
    const flagged = await run({ webRisk: async () => risk('flagged') });
    expect([flagged.rows.length, flagged.killed.map((k) => k.by)]).toEqual([0, ['web_risk', 'web_risk']]);
    const past = await run({ history: async () => ({ ...nothing, status: 'killed' }) });
    expect([past.rows.length, past.killed.map((k) => k.by)]).toEqual([0, ['history', 'history']]);
  });
  it('outside checks run only on names that passed the cheap gates', async () => {
    const asked: string[] = [];
    await run({ auctions: feed([listing({ bids: 0 }), listing({ domain: 'fine.com' })]), closeouts: feed([]), webRisk: async (d) => { asked.push(d); return risk('clean'); } });
    expect(asked).toEqual(['fine.com']);
  });
  it('a row has only known fields: no maximum, planned price, key or Buyer word can be in the public log', async () => {
    const [x] = (await run()).rows;
    expect(Object.keys(x!).sort()).toEqual(['age', 'auction_id', 'bids', 'budget', 'checks', 'developed_tlds', 'domain', 'ends_at', 'exact_match_tlds', 'file_built_at', 'keyword_registrations', 'logged_at', 'open_checks', 'price_cents', 'rank', 'rank_le40', 'score', 'score_version', 'source', 'valuation']);
  });
  it('the day after: the last price and bids the file showed, marked not final; once a row, and null when it is gone', async () => {
    const logged = [row(), row({ domain: 'gone.com' }), row({ domain: 'co.com', source: 'closeout', ends_at: '2026-11-24T20:00:00+02:00' }), row({ domain: 'done.com' }), row({ domain: 'later.com', ends_at: '2026-11-26T20:00:00+02:00' })];
    const r = await run({ logged, closed: new Set(['done.com 2026-11-24T17:25:00+02:00']), endingToday: feed([listing({ priceCents: 4500, bids: 9 }), listing({ domain: 'done.com' })]), closeouts: feed([closeout({ domain: 'co.com', priceCents: 500 })]) });
    expect(r.closes).toEqual([
      { domain: 'goodname.com', source: 'auction', logged_at: '2026-11-24T17:25:00+02:00', last_price_cents: 4500, last_bids: 9, seen_at: '2026-11-25T16:00:00+02:00', final: false, reason: null },
      { domain: 'gone.com', source: 'auction', logged_at: '2026-11-24T17:25:00+02:00', last_price_cents: null, last_bids: null, seen_at: null, final: false, reason: 'not in the file' },
      { domain: 'co.com', source: 'closeout', logged_at: '2026-11-24T17:25:00+02:00', last_price_cents: 500, last_bids: 0, seen_at: '2026-11-25T16:00:00+02:00', final: false, reason: null },
    ]);
  });
  it('the numbers leave out the four names bought before this method', () => {
    const c = (domain: string, last_price_cents: number | null) => ({ domain, last_price_cents } as CloseRow);
    expect(metrics([row(), row({ domain: 'oldname.com' }), row({ domain: 'c.com', source: 'closeout' })], [c('goodname.com', 1), c('oldname.com', 1), c('c.com', null)], state())).toEqual({ auctions: 1, closeouts: 1, with_last_price: 1 });
  });
});

describe('the name in the past (Wayback)', () => {
  const cdx = (rows: string[][]) => JSON.stringify([['timestamp', 'statuscode', 'mimetype', 'original'], ...rows]);
  const text = (...urls: string[]) => cdx(urls.map((u, i) => [`2015${String(i + 1).padStart(2, '0')}01000000`, '200', 'text/html', u]));
  it('two telling addresses kill, one is suspect, the name itself and parts of words never count', () => {
    expect(readHistory('a.com', text('http://a.com/online-casino', 'http://viagra.a.com/'))).toMatchObject({ status: 'killed', evidence: [{ date: '2015-01-01', url: 'http://a.com/online-casino' }, { date: '2015-02-01' }] });
    expect(readHistory('a.com', text('http://a.com/buy%20cialis', 'http://a.com/about'))).toMatchObject({ status: 'suspect', pages: 2, first_snapshot: '2015-01-01' });
    expect(readHistory('pokertable.com', text('http://www.pokertable.com/essex/poker-free'))).toMatchObject({ status: 'suspect' });
    expect(readHistory('casino.com', text('http://casino.com/', 'http://www.casino.com/sussex', 'http://casino.com/middlesex'))).toMatchObject({ status: 'no_hits' });
  });
  it('no pages is its own answer, 300 is partial, and an answer of another shape is an error', () => {
    expect(readHistory('a.com', '').status).toBe('no_snapshots');
    expect(readHistory('a.com', cdx(Array.from({ length: 300 }, (_, i) => ['20150101000000', '200', 'text/html', `http://a.com/${i}`])))).toMatchObject({ partial: true, first_snapshot: null });
    expect(readHistory('a.com', '<html>503</html>').status).toBe('error');
  });
});

describe('history coverage', () => {
  const withHistory = (domain: string, status: History['status']) => ({ domain, checks: { history: { ...nothing, status } } });
  const names = (n: number) => Array.from({ length: n }, (_, k) => listing({ domain: `n${String(k).padStart(3, '0')}.com`, auctionId: String(k), endsAt: NOW + (20 + (k % 7)) * 3_600_000 }));
  it('a no_hits answer from 5 days ago is reused, not fetched, and marked', async () => {
    const old = reusable([{ date: '2026-11-22', rows: [withHistory('goodname.com', 'no_hits')] }, { date: '2026-09-01', rows: [withHistory('closeout.com', 'no_hits')] }], '2026-11-27');
    expect([...old.keys()]).toEqual(['goodname.com']);
    let calls = 0;
    const h = createHistory(() => NOW, async () => {}, (async () => { calls++; return new Response('[]'); }) as never, old);
    const r = await run({ history: h, closeouts: feed([]) });
    expect(calls).toBe(0);
    expect(r.rows[0]!.checks.history).toMatchObject({ status: 'no_hits', reused_from: '2026-11-22', source: 'reused' });
    expect(r.history_coverage).toEqual({ checked: 0, reused: 1, not_checked: 0, error: 0, out_of_scope: 0, shortlist: [], max_names: 10 });
  });
  it('errors and unread answers are never reused', () => {
    const bad = (status: History['status']) => withHistory('a.com', status);
    expect(reusable([{ date: '2026-11-22', rows: [bad('error'), bad('not_checked')] }], '2026-11-27').size).toBe(0);
  });
  it('the shortlist is read in rank order, closeouts after the auctions; an error is tried once more at the end', async () => {
    const asked: string[] = [];
    const errors = new Set(['b.com']);
    const history = async (d: string): Promise<History> => { asked.push(d); return errors.delete(d) ? { ...nothing, status: 'error' } : nothing; };
    const order: Record<string, number> = { 'late.com': 3, 'b.com': 2, 'soon.com': 1, 'c.com': 1 };
    const r = await run({ history, score: (_, x) => order[x.domain]!, auctions: feed([listing({ domain: 'soon.com', priceCents: 9000 }), listing({ domain: 'b.com', priceCents: 9000 }), listing({ domain: 'late.com', priceCents: 9000 })]), closeouts: feed([closeout({ domain: 'c.com' })]) });
    expect(asked).toEqual(['late.com', 'b.com', 'soon.com', 'c.com', 'b.com']);
    expect(r.rows.find((x) => x.domain === 'b.com')!.checks.history.status).toBe('no_hits');
    expect(r.history_coverage).toMatchObject({ checked: 4, reused: 0, not_checked: 0, error: 0, out_of_scope: 0, shortlist: ['late.com', 'b.com', 'soon.com', 'c.com'] });
  });
});

describe('history on the shortlist only (CR-139)', () => {
  // 40 auctions (odd ones at $30, even at $90; a00 scores highest) and 5 closeouts
  const auctions = Array.from({ length: 40 }, (_, k) => listing({ domain: `a${String(k).padStart(2, '0')}.com`, auctionId: String(k), priceCents: k % 2 ? 3000 : 9000 }));
  const closeouts = Array.from({ length: 5 }, (_, k) => closeout({ domain: `c${k}.com` }));
  const order = (_: unknown, x: { domain: string }) => 100 - Number(x.domain.slice(1, 3).replace('.', ''));
  const PICKS = ['a01.com', 'a00.com', 'a03.com', 'a02.com', 'a05.com', 'a04.com', 'a07.com', 'a06.com', 'a09.com', 'a08.com'];
  const cdx = JSON.stringify([['timestamp', 'statuscode', 'mimetype', 'original'], ['20150101000000', '200', 'text/html', 'http://x.com/']]);
  const network = () => {
    const asked: string[] = [];
    let t = NOW;
    const fetchFn = (async (url: string) => {
      const m = /web\.archive\.org\/cdx\/search\/cdx\?url=([^&]+)&/.exec(url);
      if (!m) throw new Error(`unexpected URL ${url}`);
      asked.push(m[1]!);
      return new Response(cdx);
    }) as never;
    return { asked, fetchFn, clock: () => t, sleep: async (ms: number) => { t += ms; } };
  };
  const big = (o: Partial<RunInput> = {}) => run({ auctions: feed(auctions), closeouts: feed(closeouts), score: order, ...o });

  it('at most HISTORY_MAX_NAMES names are asked, picked in turn from the $40 order and the full order', async () => {
    const n = network();
    const r = await big({ history: createHistory(n.clock, n.sleep, n.fetchFn), historyMaxNames: 10 });
    expect(n.asked).toEqual(PICKS);
    expect(r.history_coverage.shortlist).toEqual(PICKS);
    expect(r.history_coverage.max_names).toBe(10);
    const none = network();
    const z = await big({ history: createHistory(none.clock, none.sleep, none.fetchFn), historyMaxNames: 0 });
    expect([none.asked.length, z.history_coverage.shortlist, z.history_coverage.out_of_scope]).toEqual([0, [], 45]);
  });
  it('closeouts fill the places only when there are fewer auctions than the cap', async () => {
    const n = network();
    const r = await run({ auctions: feed(auctions.slice(0, 3)), closeouts: feed(closeouts), score: order, history: createHistory(n.clock, n.sleep, n.fetchFn), historyMaxNames: 5 });
    expect(r.history_coverage.shortlist).toEqual(['a01.com', 'a00.com', 'a02.com', 'c0.com', 'c1.com']);
  });
  it('a bad HISTORY_MAX_NAMES stops the run before any network', async () => {
    for (const bad of ['-1', 'abc', '101', '2.5']) expect(() => historyMaxNames(bad), bad).toThrow(/HISTORY_MAX_NAMES/);
    expect([historyMaxNames(undefined), historyMaxNames(''), historyMaxNames('0'), historyMaxNames('100')]).toEqual([10, 10, 0, 100]);
    let webRisk = 0;
    const n = network();
    for (const bad of [-1, 101, 2.5, NaN]) await expect(big({ historyMaxNames: bad, webRisk: async () => { webRisk++; return risk('clean'); }, history: createHistory(n.clock, n.sleep, n.fetchFn) })).rejects.toThrow(/HISTORY_MAX_NAMES/);
    expect([webRisk, n.asked.length]).toEqual([0, 0]);
  });
  it('out of scope is not an error, stays open and adds up; a reused name uses no place', async () => {
    const n = network();
    const r = await big({ history: createHistory(n.clock, n.sleep, n.fetchFn), historyMaxNames: 10 });
    const out = r.rows.filter((x) => !PICKS.includes(x.domain));
    expect(out.length).toBe(35);
    for (const x of out) {
      expect(x.checks.history).toMatchObject({ status: 'not_checked', reason: 'out_of_scope', source: null });
      expect(x.open_checks).toContain('history');
    }
    const c = r.history_coverage;
    expect([c.out_of_scope, c.error, c.checked]).toEqual([35, 0, 10]);
    expect(c.checked + c.reused + c.not_checked + c.error + c.out_of_scope).toBe(45);
    const old = reusable([{ date: '2026-11-22', rows: [{ domain: 'a01.com', checks: { history: nothing } }] }], '2026-11-25');
    const m = network();
    const again = await big({ history: createHistory(m.clock, m.sleep, m.fetchFn, old), historyMaxNames: 10 });
    expect(m.asked).not.toContain('a01.com');
    expect(again.history_coverage.shortlist).toEqual(['a03.com', 'a00.com', 'a05.com', 'a02.com', 'a07.com', 'a04.com', 'a09.com', 'a06.com', 'a11.com', 'a08.com']);
    expect(again.history_coverage).toMatchObject({ checked: 10, reused: 1, out_of_scope: 34 });
    expect(again.rows.find((x) => x.domain === 'a01.com')!.checks.history).toMatchObject({ status: 'no_hits', reused_from: '2026-11-22', source: 'reused' });
  });
  it('backward compatible: old rows are reused, new rows keep every old key, runs keep every old key, scores and ranks unchanged', async () => {
    expect(reusable([{ date: '2026-11-22', rows: [{ domain: 'a.com', checks: { history: nothing } }] }], '2026-11-25').get('a.com')).toEqual({ date: '2026-11-22', history: nothing });
    const n = network();
    const r = await big({ history: createHistory(n.clock, n.sleep, n.fetchFn) });
    const h = r.rows[0]!.checks.history;
    expect(typeof h.status).toBe('string');
    expect(h.pages === null || typeof h.pages === 'number').toBe(true);
    expect([typeof h.partial, Array.isArray(h.evidence)]).toEqual(['boolean', true]);
    expect(Object.keys(h)).toEqual(expect.arrayContaining(['status', 'pages', 'partial', 'first_snapshot', 'evidence', 'reason', 'source', 'first_seen', 'last_seen', 'capture_count', 'errors']));
    expect(Object.keys(r.history_coverage)).toEqual(expect.arrayContaining(['checked', 'reused', 'not_checked', 'error']));
    expect(Object.keys(r.summary.auction!)).toEqual(expect.arrayContaining(['top25', 'top25_le40']));
    expect(r.score_version).toBeDefined();
    // the real score-v1 with history mocked to no_hits: every score and rank is what rank() gives on the same rows
    const plain = await run({ auctions: feed(auctions), closeouts: feed(closeouts), history: async () => nothing });
    for (const src of ['auction', 'closeout'] as const) {
      const mine = plain.rows.filter((x) => x.source === src);
      for (const x of mine) expect(x.score).toBe(score(src, { domain: x.domain, priceCents: x.price_cents, bids: x.bids, valuation: x.valuation, exactMatchTlds: x.exact_match_tlds, keywordRegistrations: x.keyword_registrations, age: x.age }));
      for (const [x, k] of ranks(mine)) expect(x.rank).toBe(k);
    }
  });
});

describe('where it writes', () => {
  const workflow = readFileSync('.github/workflows/prefilter.yml', 'utf8');
  it('the only push is to the branch shadow-log', () => {
    expect(workflow.match(/push .*$/gm)!.filter((l) => /refs|HEAD|main/.test(l))).toEqual(['push -q "https://github.com/$GITHUB_REPOSITORY.git" HEAD:refs/heads/shadow-log']);
    expect(workflow).toMatch(/persist-credentials: false/);
  });
  it('the script uses no git, writes only in the log folder, and reads the ledger before anything else', () => {
    const script = readFileSync('scripts/prefilter.ts', 'utf8');
    expect(script.match(/writeFileSync\([^;]*;/g)).toEqual(['writeFileSync(join(out, dir, name), text);']);
    expect(script).not.toMatch(/['"]git['"]|state\.json/);
    expect(script.indexOf('loadState();')).toBeLessThan(script.indexOf('await feed('));
  });
  it('the kill list is one .com name a line', () => {
    const lines = readFileSync('docs/requests/kills.txt', 'utf8').split('\n').filter((l) => l && !l.startsWith('#'));
    expect(lines.filter((l) => /^[a-z0-9-]+\.com$/.test(l)).length).toBeGreaterThan(0); // bots edit it; the job counts the lines it cannot read
  });
});

describe('prefilter workflow (CR-142)', () => {
  const wf = readFileSync('.github/workflows/prefilter.yml', 'utf8');
  it('has the history_max_names input with default 40 and sets the env from it', () => {
    expect(wf).toMatch(/workflow_dispatch:\n\s+inputs:\n\s+history_max_names:[\s\S]*?default: 40\b/);
    const step = wf.slice(wf.indexOf('- name: Run the pre-filter'), wf.indexOf('- name: Push the shadow log'));
    expect(step).toContain("HISTORY_MAX_NAMES: ${{ github.event.inputs.history_max_names || 40 }}");
    expect(wf).toContain("- cron: '25 5-15 * * *'");
  });
  it('no other workflow sets HISTORY_MAX_NAMES', () => {
    const dir = '.github/workflows';
    const n = readdirSync(dir).reduce((a, f) => a + (readFileSync(`${dir}/${f}`, 'utf8').match(/HISTORY_MAX_NAMES/g) ?? []).length, 0);
    expect(n).toBe(1);
  });
});
