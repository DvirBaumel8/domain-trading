import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bid, buy, dollars, explain, main, openBids } from '../scripts/godaddy.js';
import { SourceError } from '../src/sources/client.js';
import type { State } from '../src/state.js';

const s = JSON.parse(readFileSync('data/state.json', 'utf8')) as State;
const keys = { key: 'k', secret: 's' };
const now = new Date('2026-12-27T10:00:00Z');
const day = '2026-12-27';
const listing = { listingId: 7, listingType: 'EXPIRY_AUCTIONS', currencyId: 'USD', auctionEndAt: '2026-12-28T10:00:00Z', priceCurrent: 20_000_000, priceNextBid: 25_000_000, priceTransfer: 11_990_000, priceRenewal: 21_990_000 };

/** Fakes GoDaddy; `sent` holds only the calls that can spend. */
function fake(o: { listing?: object; total?: number; spendStatus?: number; spendBody?: unknown; drop?: boolean } = {}) {
  const sent: { url: string; body: unknown }[] = [];
  const f = (async (u: string, init: { body: string }) => {
    const answer = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status });
    if (u.includes('/available')) return answer({ availabilities: [{ domainName: 'example.com', status: 'AVAILABLE', listing: { ...listing, ...o.listing } }] });
    if (u.endsWith('/preview')) return answer({ auctions: [{ domainName: 'example.com', totalPrice: o.total ?? 41_990_000 }] });
    sent.push({ url: u, body: JSON.parse(init.body) });
    if (o.drop) throw new Error('socket closed');
    return answer(o.spendBody ?? (u.endsWith('/bids') ? [{ listingId: 7, status: 'SUCCESS', isHighestBidder: true }] : { orderDetails: { orderId: '1' }, auctions: [{ domainName: 'example.com', status: 'SUCCESS' }] }), o.spendStatus);
  }) as unknown as typeof fetch;
  return { f, sent };
}
const order = { domain: 'example.com', amountCents: 2500, approvedOn: day, open: [] };
const closeout = { domain: 'example.com', totalCents: 4199, renewalCents: 2199, approvedOn: day, open: [] };

describe('bid', () => {
  it('sends the approved amount once', async () => {
    const { f, sent } = fake();
    expect(await bid(s, order, keys, now, f)).toContain('bid placed');
    expect(sent).toEqual([{ url: 'https://api.godaddy.com/v1/customers/MY/aftermarket/listings/bids', body: [{ listingId: 7, bidAmountUsd: 25_000_000, tosAccepted: true }] }]);
  });
  it.each([
    ['no approval day', { approvedOn: undefined }, {}, /approved-on/],
    ['an old approval', { approvedOn: '2026-12-22' }, {}, /approved-on/],
    ['below the next bid', { amountCents: 2499 }, {}, /new yes/],
    ['over the cap for one name', { amountCents: 24_000 }, {}, /per_name/],
    ['a closed auction', {}, { auctionEndAt: '2026-12-27T09:00:00Z' }, /no open auction/],
    ['a listing that is not an expiry auction', {}, { listingType: 'OTHER' }, /no open auction/],
    ['an unknown renewal price', {}, { priceRenewal: null }, /unknown/],
  ])('refuses %s and sends nothing', async (_n, change, l, why) => {
    const { f, sent } = fake({ listing: l });
    await expect(bid(s, { ...order, ...change }, keys, now, f)).rejects.toThrow(why);
    expect(sent).toEqual([]);
  });
  it('never retries an unclear answer', async () => {
    for (const o of [{ drop: true }, { spendStatus: 500 }, { spendBody: { odd: 1 } }]) {
      const { f, sent } = fake(o);
      await expect(bid(s, order, keys, now, f)).rejects.toThrow('OUTCOME UNKNOWN');
      expect(sent).toHaveLength(1);
    }
  });
  it('says when GoDaddy refused', async () => {
    await expect(bid(s, order, keys, now, fake({ spendStatus: 207, spendBody: [{ listingId: 7, status: 'FAILED', failureReason: 'BID_MIN_NOT_MET' }] }).f)).rejects.toThrow('no bid was placed: BID_MIN_NOT_MET');
    await expect(bid(s, order, keys, now, fake({ spendStatus: 403 }).f)).rejects.toThrow('nothing was placed');
  });
});

describe('buy', () => {
  it('buys only at exactly the approved total', async () => {
    const good = fake();
    expect(await buy(s, closeout, keys, now, good.f)).toContain('bought example.com');
    expect(good.sent).toHaveLength(1);
    const moved = fake({ total: 42_990_000 });
    await expect(buy(s, closeout, keys, now, moved.f)).rejects.toThrow('new yes');
    expect(moved.sent).toEqual([]);
  });
  it('refuses a name we own', async () => {
    const { f, sent } = fake();
    await expect(buy(s, { ...closeout, domain: s.domains[0]!.domain }, keys, now, f)).rejects.toThrow('already');
    expect(sent).toEqual([]);
  });
});

it('says why GoDaddy refused a read', () => {
  expect(explain(new SourceError('godaddy_auctions', 'HTTP_ERROR', 403, 'NOT_ELIGIBLE'))).toBe('godaddy_auctions: HTTP_ERROR (403 NOT_ELIGIBLE)');
  expect(explain(new Error('x'))).toBe('x');
});

describe('the locks', () => {
  it('spends only through godaddy:spend', async () => {
    await expect(main(['bid', 'example.com', '--amount', '25.00'], false)).rejects.toThrow('godaddy:spend');
    await expect(main(['buy', 'a.com', 'b.com'], true)).rejects.toThrow('exactly one');
    expect(() => dollars('25', '--amount')).toThrow();
    expect(() => openBids(undefined)).toThrow('--open-bids');
  });
  const decide = (command: string) => execFileSync('node', ['.claude/hooks/godaddy-gate.mjs'], { input: JSON.stringify({ tool_input: { command } }) }).toString();
  it('asks for every spend, blocks a direct call, and leaves the rest alone', () => {
    expect(decide('npm run godaddy:spend -- bid example.com --amount 25.00')).toContain('"ask"');
    expect(decide('npx tsx scripts/godaddy.ts --spend buy example.com')).toContain('"ask"');
    expect(decide('curl -X POST https://api.godaddy.com/v1/customers/MY/auctions/purchases')).toContain('"deny"');
    expect(decide('npm run godaddy -- check example.com')).toBe('');
    expect(decide('npm test')).toBe('');
  });
  it('keeps the service unable to spend', () => {
    expect(() => execFileSync('git', ['grep', '-lE', 'listings/bids|auctions/purchases', '--', 'src'])).toThrow(); // git grep exits 1 on no match
  });
});
