// CR-137: the frozen score-v1 model and the order it gives the shadow log.
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { readFeed, type Feed, type Listing } from '../src/prefilter/feed.js';
import type { History } from '../src/prefilter/history.js';
import { runPrefilter } from '../src/prefilter/run.js';
import { ranks, score, split } from '../src/prefilter/score.js';
import { parseState } from '../src/state.js';

const DIR = 'data/score-v1/';
const fixtures = JSON.parse(readFileSync(`${DIR}fixtures-v1.json`, 'utf8')) as { source: 'auction' | 'closeout'; domain: string; price: number; bids: number; valuation: number | null; exactMatchTlds: number | null; keywordRegistrations: number | null; domainAge: number | null; split: string; score: number }[];

describe('the frozen files', () => {
  it('each sha256 matches CR-137', () => {
    const sha = (f: string) => createHash('sha256').update(readFileSync(DIR + f)).digest('hex');
    expect({ s: sha('score-v1.json'), w: sha('words-v1.csv'), c: sha('comps-v1.csv'), f: sha('fixtures-v1.json') }).toEqual({
      s: '6767bab7d9b599af3c3933bc8f5a2afd2eaa0ee22ab6b74009b20f5f2f561cf1',
      w: 'bc240c4fb4febe64ad625d5d1fd5d31fc1fba17ce6dd4b7b919eb1206a6257aa',
      c: '2779372a50493ba57c1e0920579261d9a76c04639af95733442f6d4148c203c1',
      f: '35d311e7574a94514163099473c4a1de9149406a8ec9f8c2f9b66de1357c97e6',
    });
    expect(readFileSync(`${DIR}NOTICE.md`, 'utf8')).toMatch(/CC BY-SA 4\.0/);
  });
});

describe('score-v1', () => {
  it('every fixture: the split, and the score within 1e-6 (no split, one letter and nulls included)', () => {
    expect(fixtures.map((f) => f.domain)).toEqual(expect.arrayContaining(['qzxkvb.com', 'a.com', 'lawbid.com']));
    for (const f of fixtures) {
      expect(split(f.domain.slice(0, -4)).join(' '), f.domain).toBe(f.split);
      const s = score(f.source, { domain: f.domain, priceCents: Math.round(f.price * 100), bids: f.bids, valuation: f.valuation, exactMatchTlds: f.exactMatchTlds, keywordRegistrations: f.keywordRegistrations, age: f.domainAge });
      expect(Math.abs(s - f.score), f.domain).toBeLessThan(1e-6);
    }
  });
  it('no network: scoring works with fetch gone', () => {
    const real = globalThis.fetch;
    globalThis.fetch = (() => { throw new Error('network'); }) as typeof fetch;
    try { expect(score('closeout', { domain: 'kidmap.com', priceCents: 0, bids: 0, valuation: null, exactMatchTlds: null, keywordRegistrations: null, age: null })).toBeGreaterThan(0); } finally { globalThis.fetch = real; }
    expect(readFileSync('src/prefilter/score.ts', 'utf8')).not.toMatch(/fetch|http|import .* from '(?!node:fs)/);
  });
  it('ties rank by domain A to Z, null last, the same order every time', () => {
    const rows = [{ domain: 'b.com', score: 0.5 }, { domain: 'z.com', score: null }, { domain: 'a.com', score: 0.5 }, { domain: 'c.com', score: 0.9 }];
    const order = (r: typeof rows) => [...ranks(r)].sort((x, y) => x[1] - y[1]).map(([x]) => x.domain);
    expect(order(rows)).toEqual(['c.com', 'a.com', 'b.com', 'z.com']);
    expect(order([...rows].reverse())).toEqual(order(rows));
  });
});

describe('the feed reads the two new fields and never drops a row for them', () => {
  const raw = (o: Record<string, unknown>) => ({ domainName: 'GOODNAME.COM', link: 'https://x/goodname-com-1', auctionType: 'Bid', auctionEndTime: '2026-11-26T18:00:00Z', price: '$12', numberOfBids: 2, isAdult: false, exactMatchTlds: 4, developedTlds: 3, ...o });
  it('a $ string, a number, missing or bad: 0 when missing or bad', async () => {
    const text = JSON.stringify({ meta: { lastBuildDate: '2026-11-25T14:00:00Z' }, data: [raw({ valuation: '$1,200', keywordRegistrations: 150 }), raw({ valuation: 900 }), raw({ valuation: 'n/a', keywordRegistrations: null }), raw({ valuation: -5, keywordRegistrations: '7' })] });
    async function* one() { yield text; }
    const f = await readFeed(one(), Date.parse('2026-11-25T15:00:00Z'));
    expect(f.listings.map((l) => [l.valuation, l.keywordRegistrations])).toEqual([[1200, 150], [900, 0], [0, 0], [0, 7]]);
  });
});

describe('a run with scores', () => {
  const NOW = Date.parse('2026-11-25T15:25:00Z');
  const state = parseState(JSON.stringify({ domains: [], ledger: [] }));
  const auction = (domain: string, priceCents: number): Listing => ({ domain, auctionId: '1', type: 'Bid', endsAt: Date.parse('2026-11-26T18:00:00Z'), priceCents, bids: 2, age: 9, adult: false, exactMatchTlds: 4, developedTlds: 3, valuation: 900, keywordRegistrations: 40 });
  const closeout = (domain: string): Listing => ({ ...auction(domain, 800), type: 'BuyNow', bids: 0, endsAt: Date.parse('2026-11-25T18:00:00Z') });
  const feed = (listings: Listing[]): Feed => ({ builtAt: Date.parse('2026-11-25T14:00:00Z'), listings, counts: { read: listings.length, not_com: 0, not_letters: 0, too_long: 0, unreadable: 0 } });
  const nothing: History = { status: 'no_hits', pages: 3, partial: false, first_snapshot: '2015-01-01', evidence: [], reason: null };
  const run = (scoreFn?: (s: 'auction' | 'closeout', r: { domain: string }) => number) => runPrefilter({
    state, kills: new Set(), logged: [], closed: new Set(), now: () => NOW, endingToday: feed([]),
    auctions: feed([auction('cloudpay.com', 1200), auction('bedsales.com', 4000), auction('lawbid.com', 4001), auction('kidmap.com', 300), auction('broken.com', 1000)]),
    closeouts: feed([closeout('webclients.com'), closeout('legalbid.com')]),
    webRisk: async () => ({ status: 'clean', threatTypes: [], checkedAt: new Date(NOW), errorCode: null }), history: async () => nothing,
    ...(scoreFn ? { score: scoreFn } : {}),
  });

  it('rank within each source, rank_le40 dense over auctions at $40 or less, closeouts rank_le40 = rank', async () => {
    const r = await run();
    const auctions = r.rows.filter((x) => x.source === 'auction');
    expect(auctions.map((x) => x.rank).sort()).toEqual([1, 2, 3, 4, 5]);
    for (const x of r.rows) expect(x.score_version).toBe('score-v1');
    expect(auctions.find((x) => x.domain === 'lawbid.com')!.rank_le40).toBeNull();
    expect(auctions.filter((x) => x.price_cents <= 4000).map((x) => x.rank_le40).sort()).toEqual([1, 2, 3, 4]);
    for (const x of r.rows.filter((x) => x.source === 'closeout')) expect(x.rank_le40).toBe(x.rank);
    expect(r.rows.filter((x) => x.source === 'closeout').map((x) => x.rank).sort()).toEqual([1, 2]);
    const ok = r.rows.filter((x) => x.source === 'auction').sort((a, b) => a.rank - b.rank);
    for (let k = 1; k < ok.length; k++) expect(ok[k - 1]!.score!).toBeGreaterThanOrEqual(ok[k]!.score!);
    expect(r.summary.auction!.top25!.map((t) => t.rank)).toEqual([1, 2, 3, 4, 5]);
    expect(r.summary.auction!.top25_le40!.map((t) => t.domain)).not.toContain('lawbid.com');
    expect(r.summary.closeout!.top25!.length).toBe(2);
    expect(r.summary.closeout!.top25_le40).toBeUndefined();
    expect(r.score_version).toBe('score-v1');
    expect((await run()).rows.map((x) => [x.domain, x.rank])).toEqual(r.rows.map((x) => [x.domain, x.rank]));
  });
  it('a row whose scoring throws keeps its other fields, gets null and ranks last; the run goes on', async () => {
    const r = await run((s, x) => { if (x.domain === 'broken.com') throw new Error('bad'); return score(s, x as never); });
    const b = r.rows.find((x) => x.domain === 'broken.com')!;
    expect(b).toMatchObject({ score: null, rank: 5, rank_le40: 4, price_cents: 1000, checks: { history: { status: 'no_hits' } } });
    expect(r.rows.length).toBe(7);
  });
  it('the score never kills: every name that passed the checks is logged', async () => {
    expect((await run(() => 0)).rows.length).toBe(7);
  });
});
