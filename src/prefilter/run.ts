// The daily pre-filter (CR-117): the cheap gates over two GoDaddy files, then the outside checks on what is left, then the rows of the shadow log.
// It judges nothing and buys nothing. Our own maximum and planned price never enter here: the log is public.
import { budget } from '../budget.js';
import { toJerusalemIso } from '../core/dates.js';
import type { WebRiskFn } from '../sources/web-risk.js';
import type { State } from '../state.js';
import type { Feed, Listing } from './feed.js';
import { outOfScope, parseMaxNames, type History, type HistoryFn } from './history.js';
import { ranks, score, SCORE_VERSION, type ScoreInput } from './score.js';

const MIN_HOURS_LEFT = 16;
/** Closeouts have no bids, so they need another sign of demand: the same name live on 3 other endings, and 5 years of age. */
export const CLOSEOUT = { minCents: 500, maxCents: 1100, minDevelopedTlds: 3, minAge: 5 };
/** A closeout is in the file on several days: it is logged once. */
const LOGGED_AGAIN_AFTER_MS = 14 * 86_400_000;
/** Never part of the new method's results (Dvir, 23 Nov 2026). */
const OLD_METHOD_DEALS: readonly string[] = ['D-001', 'D-002', 'D-003', 'D-004'];

export interface ShadowRow {
  domain: string; source: 'auction' | 'closeout'; auction_id: string | null; logged_at: string; file_built_at: string; ends_at: string;
  price_cents: number; bids: number; age: number | null; exact_match_tlds: number; developed_tlds: number;
  /** GoDaddy's valuation in dollars and keyword registrations, as read (0 when missing): the score's inputs. */
  valuation: number; keyword_registrations: number;
  budget: 'unknown';
  checks: {
    web_risk: { status: 'clean' | 'missing_key' | 'error'; reason: string | null };
    history: History;
    trademark: { status: 'not_checked'; reason: string };
    spamhaus: { status: 'not_checked'; reason: string };
  };
  /** What a bot still has to check. Never empty: trademark and Spamhaus are never done here. */
  open_checks: string[];
  /** CR-137: the order only, never a kill, a gate or a buy signal. null when scoring failed (ranked last). */
  score: number | null; rank: number; rank_le40: number | null; score_version: typeof SCORE_VERSION;
}
export interface CloseRow { domain: string; source: ShadowRow['source']; logged_at: string; last_price_cents: number | null; last_bids: number | null; seen_at: string | null; final: false; reason: string | null }

export interface RunInput {
  state: State; now: () => number; kills: ReadonlySet<string>;
  auctions: Feed; endingToday: Feed; closeouts: Feed;
  /** Every row already in the log, and the ones that already have a close row (`domain logged_at`). */
  logged: readonly ShadowRow[]; closed: ReadonlySet<string>;
  webRisk: WebRiskFn; history: HistoryFn;
  /** `HISTORY_MAX_NAMES` as given (string from the env or a number); default 10, a whole number 0-100 or the run fails before any network. */
  historyMaxNames?: string | number;
  /** The score (tests replace it); defaults to score-v1. */
  score?: (source: ShadowRow['source'], r: ScoreInput) => number;
}

type Drops = Record<string, number>;
const closeKey = (r: { domain: string; logged_at: string }) => `${r.domain} ${r.logged_at}`;

export function gate(source: ShadowRow['source'], feed: Feed, i: Pick<RunInput, 'state' | 'kills' | 'logged'>, now: number): { left: Listing[]; dropped: Drops } {
  const dropped: Drops = {};
  const owned = new Set(i.state.domains.map((d) => d.domain));
  const recent = new Set(i.logged.filter((r) => now - Date.parse(r.logged_at) < LOGGED_AGAIN_AFTER_MS).map((r) => r.domain));
  const why = (l: Listing): string | null => {
    if (l.type !== (source === 'auction' ? 'Bid' : 'BuyNow')) return 'wrong_type';
    if (source === 'auction' ? l.endsAt - now < MIN_HOURS_LEFT * 3_600_000 : l.endsAt <= now) return source === 'auction' ? 'under_16h' : 'ended';
    if (l.adult) return 'adult';
    if (source === 'auction' && l.bids < 1) return 'no_bid';
    if (source === 'closeout') {
      if (l.priceCents < CLOSEOUT.minCents || l.priceCents > CLOSEOUT.maxCents) return 'price';
      if (l.developedTlds < CLOSEOUT.minDevelopedTlds || l.age === null || l.age < CLOSEOUT.minAge) return 'no_demand_sign';
    }
    if (owned.has(l.domain)) return 'owned';
    if (i.kills.has(l.domain)) return 'prior_kill';
    if (recent.has(l.domain)) return 'already_logged';
    // the renewal price is not in the file, so this can only say "over" or "unknown"
    const b = budget(i.state, { allInCents: l.priceCents, renewalCents: null, source }, null);
    return b.status === 'over' ? `over_${b.over[0]}` : null;
  };
  const left = feed.listings.filter((l) => {
    const reason = why(l);
    if (reason) dropped[reason] = (dropped[reason] ?? 0) + 1;
    return reason === null;
  });
  return { left: left.sort((a, b) => b.bids - a.bids || b.developedTlds - a.developedTlds || a.domain.localeCompare(b.domain)), dropped };
}

/** The last price the files showed. Never the final one: no public file has it. */
function closes(i: RunInput): CloseRow[] {
  const now = i.now();
  const day = (t: number) => Math.floor(t / 86_400_000);
  return i.logged.filter((r) => !i.closed.has(closeKey(r)) && day(Date.parse(r.ends_at)) <= day(now)).map((r) => {
    const feed = r.source === 'auction' ? i.endingToday : i.closeouts;
    const l = feed.listings.find((x) => x.domain === r.domain);
    return {
      domain: r.domain, source: r.source, logged_at: r.logged_at, last_price_cents: l?.priceCents ?? null, last_bids: l?.bids ?? null,
      seen_at: l ? toJerusalemIso(new Date(feed.builtAt)) : null, final: false, reason: l ? null : 'not in the file',
    };
  });
}

/** The new method's numbers, without the four names bought before it. */
export function metrics(rows: readonly ShadowRow[], closed: readonly CloseRow[], state: State) {
  const old = new Set(state.domains.filter((d) => OLD_METHOD_DEALS.includes(d.deal_id)).map((d) => d.domain));
  const mine = rows.filter((r) => !old.has(r.domain));
  const seen = closed.filter((c) => !old.has(c.domain) && c.last_price_cents !== null);
  return { auctions: mine.filter((r) => r.source === 'auction').length, closeouts: mine.filter((r) => r.source === 'closeout').length, with_last_price: seen.length };
}

/** What is still open on a row, from its checks as they are now. */
const openChecks = (c: ShadowRow['checks']): string[] => [
  'budget', 'trademark', 'spamhaus', ...(c.web_risk.status === 'clean' ? [] : ['web_risk']),
  ...(['no_hits', 'no_snapshots'].includes(c.history.status) && !c.history.partial ? [] : ['history']),
];

/** CR-139: at most `cap` auctions, alternately from the rank_le40 order and the rank order (rank_le40 first); closeouts by rank only when auctions run out. Names with a reusable answer take no place. */
function shortlist(rows: readonly ShadowRow[], cap: number, reused: (d: string) => boolean): string[] {
  const free = rows.filter((r) => !reused(r.domain));
  const auctions = free.filter((r) => r.source === 'auction');
  const le40 = auctions.filter((r) => r.rank_le40 !== null).sort((a, b) => a.rank_le40! - b.rank_le40!);
  const byRank = [...auctions].sort((a, b) => a.rank - b.rank);
  const picked: string[] = [];
  const take = (list: readonly ShadowRow[]) => {
    const r = list.find((x) => !picked.includes(x.domain));
    if (r) picked.push(r.domain);
    return r !== undefined;
  };
  while (picked.length < cap) {
    const a = take(le40);
    if (picked.length >= cap) break;
    const b = take(byRank);
    if (!a && !b) break;
  }
  const closeouts = free.filter((r) => r.source === 'closeout').sort((a, b) => a.rank - b.rank);
  for (const r of closeouts) if (picked.length < cap) picked.push(r.domain);
  return picked;
}

export async function runPrefilter(i: RunInput) {
  const maxNames = parseMaxNames(i.historyMaxNames); // a bad value fails here, before any network
  const now = i.now();
  const loggedAt = toJerusalemIso(new Date(now));
  const rows: ShadowRow[] = [];
  const killed: { domain: string; source: ShadowRow['source']; by: 'web_risk' | 'history'; evidence: unknown }[] = [];
  const summary: Record<string, { file_built_at: string; counts: Feed['counts']; dropped: Drops; checked: number; logged: number; top25?: Top[]; top25_le40?: Top[] }> = {};
  for (const [source, feed] of [['auction', i.auctions], ['closeout', i.closeouts]] as const) {
    const { left, dropped } = gate(source, feed, i, now);
    // the file order of `left` is kept for ties
    if (source === 'auction') left.sort((a, b) => a.endsAt - b.endsAt);
    for (const l of left) {
      const risk = await i.webRisk(l.domain);
      if (risk.status === 'flagged') { killed.push({ domain: l.domain, source, by: 'web_risk', evidence: risk.threatTypes }); continue; }
      const checks: ShadowRow['checks'] = {
        web_risk: { status: risk.status, reason: risk.errorCode }, history: outOfScope(),
        trademark: { status: 'not_checked', reason: 'USPTO has no word search by API' },
        spamhaus: { status: 'not_checked', reason: 'free for non-commercial use only' },
      };
      rows.push({
        domain: l.domain, source, auction_id: l.auctionId, logged_at: loggedAt, file_built_at: toJerusalemIso(new Date(feed.builtAt)), ends_at: toJerusalemIso(new Date(l.endsAt)),
        price_cents: l.priceCents, bids: l.bids, age: l.age, exact_match_tlds: l.exactMatchTlds, developed_tlds: l.developedTlds, budget: 'unknown',
        checks, score: null, rank: 0, rank_le40: null, score_version: SCORE_VERSION,
        valuation: l.valuation, keyword_registrations: l.keywordRegistrations, open_checks: openChecks(checks),
      });
    }
    summary[source] = { file_built_at: toJerusalemIso(new Date(feed.builtAt)), counts: feed.counts, dropped, checked: left.length, logged: 0 };
  }
  // every name that passed Web Risk reaches the history step: it is asked (shortlist), reused, or out of scope
  const scoreFn = i.score ?? score;
  rank(rows, scoreFn);
  const reuses = (d: string) => i.history.reuses?.(d) ?? false;
  const list = shortlist(rows, maxNames, reuses);
  const ask = [...rows.filter((r) => reuses(r.domain)).map((r) => r.domain), ...list];
  const byDomain = new Map(rows.map((r) => [r.domain, r]));
  for (const d of ask) {
    const row = byDomain.get(d)!;
    row.checks.history = await i.history(d);
  }
  // shortlist names that errored get one more try at the end, if the 40 minutes are not used (a `not_checked` answer keeps the first error)
  for (const d of list) {
    const row = byDomain.get(d)!;
    if (row.checks.history.status !== 'error') continue;
    const again = await i.history(d);
    if (again.status === 'not_checked') break;
    row.checks.history = again;
  }
  const history_coverage = { checked: 0, reused: 0, not_checked: 0, error: 0, out_of_scope: 0, shortlist: list, max_names: maxNames };
  for (const r of rows) {
    const h = r.checks.history;
    history_coverage[h.reused_from ? 'reused' : h.status === 'not_checked' ? (h.reason === 'out_of_scope' ? 'out_of_scope' : 'not_checked') : h.status === 'error' ? 'error' : 'checked']++;
  }
  // a name with a killing past is never ranked or logged
  const kept = rows.filter((r) => {
    if (r.checks.history.status !== 'killed') return true;
    killed.push({ domain: r.domain, source: r.source, by: 'history', evidence: r.checks.history.evidence });
    return false;
  });
  for (const r of kept) r.open_checks = openChecks(r.checks);
  const ranking = rank(kept, scoreFn);
  for (const source of ['auction', 'closeout'] as const) summary[source]!.logged = kept.filter((r) => r.source === source).length;
  Object.assign(summary.auction!, ranking.auction);
  Object.assign(summary.closeout!, ranking.closeout);
  return { rows: kept, history_coverage, closes: closes(i), killed, summary, score_version: SCORE_VERSION };
}

/** The $40 line of the cap view (CR-137). */
const LE40_CENTS = 4000;
type Top = { domain: string; score: number | null; rank: number; price_cents: number };
const top25 = (rows: readonly ShadowRow[], key: 'rank' | 'rank_le40'): Top[] =>
  rows.filter((r) => r[key] !== null).sort((a, b) => a[key]! - b[key]!).slice(0, 25).map((r) => ({ domain: r.domain, score: r.score, rank: r[key]!, price_cents: r.price_cents }));

/** Scores every row and ranks it within its source. A row whose scoring throws keeps its fields, gets null and ranks last. */
function rank(rows: ShadowRow[], fn: NonNullable<RunInput['score']>) {
  for (const r of rows) {
    try {
      r.score = fn(r.source, { domain: r.domain, priceCents: r.price_cents, bids: r.bids, valuation: r.valuation, exactMatchTlds: r.exact_match_tlds, keywordRegistrations: r.keyword_registrations, age: r.age });
    } catch { r.score = null; }
  }
  const auctions = rows.filter((r) => r.source === 'auction');
  const closeouts = rows.filter((r) => r.source === 'closeout');
  for (const [r, n] of [...ranks(auctions), ...ranks(closeouts)]) r.rank = n;
  for (const r of closeouts) r.rank_le40 = r.rank;
  for (const [r, n] of ranks(auctions.filter((r) => r.price_cents <= LE40_CENTS))) r.rank_le40 = n;
  return { auction: { top25: top25(auctions, 'rank'), top25_le40: top25(auctions, 'rank_le40') }, closeout: { top25: top25(closeouts, 'rank') } };
}
