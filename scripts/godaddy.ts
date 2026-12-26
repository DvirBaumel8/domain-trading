// GoDaddy Auctions from a DOM session: read a price, and only after Dvir's yes for that one action place one bid or buy one closeout.
//   npm run godaddy -- check a.com b.com                      live auction prices (reads)
//   npm run godaddy -- quote a.com                            the all-in closeout price (reads)
//   npm run godaddy:spend -- bid a.com --amount 40.00 --approved-on 2026-12-27 --open-bids none
//   npm run godaddy:spend -- buy a.com --total 61.99 --renewal 21.99 --approved-on 2026-12-27 --open-bids none
// The service (src/) never spends. `.claude/settings.json` makes every godaddy:spend stop for a click. One name and one try per run: an unclear answer is never retried.
// Official docs: https://developer.godaddy.com/docs/api-users/auctions
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { z } from 'zod';
import { budget, type Cost } from '../src/budget.js';
import { auctionLookup } from '../src/sources/auctions.js';
import { SourceError, type Fetch } from '../src/sources/client.js';
import { APPROVAL_MAX_AGE_DAYS, SOURCES, type State } from '../src/state.js';

const BASE = 'https://api.godaddy.com/v1/customers/MY';
export interface Keys { key: string; secret: string }

export function dollars(text: string | undefined, name: string): number {
  if (!text || !/^\d{1,4}\.\d{2}$/.test(text)) throw new Error(`${name} is needed as dollars and cents, like 40.00`);
  return Number(text.replace('.', ''));
}

export function openBids(text: string | undefined): Cost[] {
  if (text === 'none') return [];
  return (text ?? '').split(',').map((part) => {
    const [a, r, source, ...rest] = part.split(':');
    const ok = z.object({ allInCents: z.string().regex(/^\d{1,6}$/).transform(Number), renewalCents: z.string().regex(/^\d{1,6}$/).transform(Number), source: z.enum(SOURCES) })
      .safeParse({ allInCents: a, renewalCents: r, source });
    if (!ok.success || rest.length > 0) throw new Error('--open-bids is needed: none, or all_in_cents:renewal_cents:source,...');
    return ok.data;
  });
}

function approvalFresh(day: string | undefined, now: Date): void {
  const at = day && /^\d{4}-\d{2}-\d{2}$/.test(day) ? Date.parse(`${day}T00:00:00Z`) : NaN;
  const today = Date.parse(`${now.toISOString().slice(0, 10)}T00:00:00Z`);
  const age = (today - at) / 86_400_000;
  // one day ahead is allowed: Israel's date is ahead of UTC at night
  if (!(age >= -1 && age <= APPROVAL_MAX_AGE_DAYS)) throw new Error(`--approved-on is needed: the day of Dvir's yes for this action, at most ${APPROVAL_MAX_AGE_DAYS} days ago`);
}

function insideRules(s: State, domain: string, c: Cost, open: Cost[]): void {
  if (!/^[a-z0-9-]+\.com$/.test(domain)) throw new Error('one .com name, in lower case');
  if (s.domains.some((d) => d.domain === domain)) throw new Error(`${domain} is already in data/state.json`);
  const b = budget(s, c, open);
  if (b.status !== 'within') throw new Error(`the money rules say ${b.status}: ${[...b.over, ...b.unknown].join(', ')}`);
}

async function post(fetchFn: Fetch, path: string, keys: Keys, body: unknown): Promise<unknown> {
  const res = await fetchFn(`${BASE}${path}`, {
    method: 'POST', redirect: 'error', signal: AbortSignal.timeout(30_000), body: JSON.stringify(body),
    headers: { accept: 'application/json', 'content-type': 'application/json', authorization: `sso-key ${keys.key}:${keys.secret}` },
  });
  if (res.status !== 200 && res.status !== 207) throw new Error(`GoDaddy answered ${res.status}`);
  return res.json();
}

/** Sends the one request that can spend. Whatever is not a clear answer is "unknown": look at the account, never send again. */
async function spend<T>(fetchFn: Fetch, path: string, keys: Keys, body: unknown, shape: z.ZodType<T>): Promise<T> {
  let answer: unknown;
  try { answer = await post(fetchFn, path, keys, body); } catch (e) {
    if (/answered 4\d\d$/.test((e as Error).message)) throw new Error(`refused, nothing was placed: ${(e as Error).message}`);
    throw new Error('OUTCOME UNKNOWN: check the GoDaddy account before anything else, do not run this again');
  }
  const p = shape.safeParse(answer);
  if (!p.success) throw new Error('OUTCOME UNKNOWN: check the GoDaddy account before anything else, do not run this again');
  return p.data;
}

const Preview = z.object({ auctions: z.array(z.object({ domainName: z.string(), totalPrice: z.number().int().nullish(), status: z.string().nullish(), failureReason: z.string().nullish() })).length(1) });
export async function quote(domain: string, keys: Keys, fetchFn: Fetch = fetch): Promise<number> {
  const a = Preview.parse(await post(fetchFn, '/auctions/purchases/preview', keys, { domains: [domain] })).auctions[0]!;
  if (a.domainName.toLowerCase() !== domain || !a.totalPrice || a.totalPrice % 10_000 !== 0) throw new Error(`no closeout price for ${domain}: ${a.failureReason ?? 'unclear answer'}`);
  return a.totalPrice / 10_000;
}

export interface BidOrder { domain: string; amountCents: number; approvedOn: string | undefined; open: Cost[] }
const Bids = z.array(z.object({ listingId: z.number(), status: z.enum(['SUCCESS', 'FAILED']), isHighestBidder: z.boolean().nullish(), failureReason: z.string().nullish() })).length(1);
export async function bid(s: State, o: BidOrder, keys: Keys, now = new Date(), fetchFn: Fetch = fetch): Promise<string> {
  approvalFresh(o.approvedOn, now);
  const [l] = await auctionLookup([o.domain], keys, fetchFn);
  if (!l?.for_sale || !l.listing_id || l.listing_type !== 'EXPIRY_AUCTIONS' || !l.ends_at || !(Date.parse(l.ends_at) > now.getTime())) throw new Error(`${o.domain} has no open auction now`);
  if (l.next_bid_cents === null || o.amountCents < l.next_bid_cents) throw new Error('the amount is below the next bid: a new price needs a new yes');
  if (l.renewal_cents === null || l.transfer_cents === null) throw new Error('GoDaddy did not give the renewal and transfer price: the full cost is unknown');
  // both are counted, though GoDaddy may charge only one: never less than the real cost
  insideRules(s, o.domain, { allInCents: o.amountCents + l.renewal_cents + l.transfer_cents, renewalCents: l.renewal_cents, source: 'auction' }, o.open);
  const [r] = await spend(fetchFn, '/aftermarket/listings/bids', keys, [{ listingId: l.listing_id, bidAmountUsd: o.amountCents * 10_000, tosAccepted: true }], Bids);
  if (r!.listingId !== l.listing_id) throw new Error('OUTCOME UNKNOWN: check the GoDaddy account before anything else, do not run this again');
  if (r!.status === 'FAILED') throw new Error(`refused, no bid was placed: ${r!.failureReason ?? 'no reason given'}`);
  return `bid placed on ${o.domain}; highest bidder: ${r!.isHighestBidder ?? 'not said'}; ends ${l.ends_at}`;
}

export interface BuyOrder { domain: string; totalCents: number; renewalCents: number; approvedOn: string | undefined; open: Cost[] }
const Bought = z.object({ orderDetails: z.object({ orderId: z.string() }).nullish(), auctions: z.array(z.object({ domainName: z.string(), status: z.enum(['SUCCESS', 'FAILED']), failureReason: z.string().nullish() })).length(1) });
export async function buy(s: State, o: BuyOrder, keys: Keys, now = new Date(), fetchFn: Fetch = fetch): Promise<string> {
  approvalFresh(o.approvedOn, now);
  insideRules(s, o.domain, { allInCents: o.totalCents, renewalCents: o.renewalCents, source: 'closeout' }, o.open);
  if (await quote(o.domain, keys, fetchFn) !== o.totalCents) throw new Error('the price is not the approved one: a new price needs a new yes');
  const r = await spend(fetchFn, '/auctions/purchases', keys, { currencyId: 'USD', domains: [{ domainName: o.domain, totalPrice: o.totalCents * 10_000, acceptTos: true }] }, Bought);
  const a = r.auctions[0]!;
  if (a.domainName.toLowerCase() !== o.domain) throw new Error('OUTCOME UNKNOWN: check the GoDaddy account before anything else, do not run this again');
  if (a.status === 'FAILED') throw new Error(`refused, nothing was charged: ${a.failureReason ?? 'no reason given'}`);
  return `bought ${o.domain}, order ${r.orderDetails?.orderId ?? 'not said'}: add the ledger row now`;
}

/** The message, with GoDaddy's own status and code when a read failed (never a key). */
export function explain(e: unknown): string {
  const extra = e instanceof SourceError ? [e.httpStatus, e.sourceCode, e.detail].filter((x) => x !== null).join(' ') : '';
  return (e as Error).message + (extra && ` (${extra})`);
}

export async function main(argv: string[], maySpend: boolean): Promise<string> {
  const [cmd, ...rest] = argv;
  const at = rest.findIndex((x) => x.startsWith('--'));
  const names = at < 0 ? rest : rest.slice(0, at);
  const opt = (n: string) => { const i = rest.indexOf(`--${n}`); return i < 0 ? undefined : rest[i + 1]; };
  // in the cloud session the real key is a network secret, added outside this process; the placeholder is never valid
  const keys = { key: process.env.GODADDY_API_KEY || 'placeholder', secret: process.env.GODADDY_API_SECRET || 'placeholder' };
  if (cmd === 'check' && names.length > 0 && names.length <= 50) return JSON.stringify(await auctionLookup(names, keys), null, 1);
  if (names.length !== 1) throw new Error('exactly one name is needed');
  const domain = names[0]!;
  if (cmd === 'quote') return `${domain}: $${(await quote(domain, keys) / 100).toFixed(2)} all in`;
  if (cmd !== 'bid' && cmd !== 'buy') throw new Error('commands: check, quote; with godaddy:spend also bid, buy');
  if (!maySpend) throw new Error(`${cmd} runs only through npm run godaddy:spend`);
  const s = JSON.parse(readFileSync(new URL('../data/state.json', import.meta.url), 'utf8')) as State;
  const common = { domain, approvedOn: opt('approved-on'), open: openBids(opt('open-bids')) };
  return cmd === 'bid'
    ? bid(s, { ...common, amountCents: dollars(opt('amount'), '--amount') }, keys)
    : buy(s, { ...common, totalCents: dollars(opt('total'), '--total'), renewalCents: dollars(opt('renewal'), '--renewal') }, keys);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2);
  const maySpend = args[0] === '--spend';
  main(maySpend ? args.slice(1) : args, maySpend).then(console.log, (e: unknown) => { console.error(explain(e)); process.exitCode = 1; });
}
