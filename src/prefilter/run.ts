// The daily pre-filter (CR-117): the cheap gates over two GoDaddy files, then the outside checks on what is left, then the rows of the shadow log.
// It judges nothing and buys nothing. Our own maximum and planned price never enter here: the log is public.
import { budget } from '../budget.js';
import { toJerusalemIso } from '../core/dates.js';
import type { WebRiskFn } from '../sources/web-risk.js';
import type { State } from '../state.js';
import type { Feed, Listing } from './feed.js';
import { historyMaxNames, type History, type HistoryFn } from './history.js';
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
  /** CR-139: names the archive is asked about (default: HISTORY_MAX_NAMES from the environment, else 10). */
  historyMaxNames?: number;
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

/** A row is open on history unless a full CDX read said `no_hits` or `no_snapshots`. */
const historyOpen = (h: History) => !(['no_hits', 'no_snapshots'].includes(h.status) && !h.partial);
const notAsked: History = { status: 'not_checked', pages: null, partial: false, first_snapshot: null, evidence: [], reason: 'out_of_scope', source: null, first_seen: null, last_seen: null, capture_count: null, errors: [] };

/** CR-139: at most `max` auctions, picked alternately from the `rank_le40` order and the `rank` order (`rank_le40` first), then closeouts by `rank` only if auctions run short. */
function shortlist(rows: readonly ShadowRow[], max: number): ShadowRow[] {
  const by = (list: ShadowRow[], key: 'rank' | 'rank_le40') => list.filter((r) => r[key] !== null).sort((a, b) => a[key]! - b[key]!);
  const auctions = rows.filter((r) => r.source === 'auction');
  const queues = [by(auctions, 'rank_le40'), by(auctions, 'rank')];
  const picked: ShadowRow[] = [];
  for (let turn = 0; picked.length < max; turn++) {
    const next = (queues[turn % 2]!.length > 0 ? queues[turn % 2]! : queues[(turn + 1) % 2]!)[0];
    if (!next) break;
    picked.push(next);
    for (const q of queues) { const k = q.indexOf(next); if (k >= 0) q.splice(k, 1); }
  }
  return [...picked, ...by(rows.filter((r) => r.source === 'closeout'), 'rank').slice(0, max - picked.length)];
}

export async function runPrefilter(i: RunInput) {
  const maxNames = i.historyMaxNames ?? historyMaxNames(); // a bad value throws here, before any network call
  const now = i.now();
  const loggedAt = toJerusalemIso(new Date(now));
  const rows: ShadowRow[] = [];
  const killed: { domain: string; source: ShadowRow['source']; by: 'web_risk' | 'history'; evidence: unknown }[] = [];
  const summary: Record<string, { file_built_at: string; counts: Feed['counts']; dropped: Drops; checked: number; logged: number; top25?: Top[]; top25_le40?: Top[] }> = {};
  for (const [source, feed] of [['auction', i.auctions], ['closeout', i.closeouts]] as const) {
    const { left, dropped } = gate(source, feed, i, now);
    const before = rows.length;
    if (source === 'auction') left.sort((a, b) => a.endsAt - b.endsAt);
    for (const l of left) {
      const risk = await i.webRisk(l.domain);
      if (risk.status === 'flagged') { killed.push({ domain: l.domain, source, by: 'web_risk', evidence: risk.threatTypes }); continue; }
      rows.push({
        domain: l.domain, source, auction_id: l.auctionId, logged_at: loggedAt, file_built_at: toJerusalemIso(new Date(feed.builtAt)), ends_at: toJerusalemIso(new Date(l.endsAt)),
        price_cents: l.priceCents, bids: l.bids, age: l.age, exact_match_tlds: l.exactMatchTlds, developed_tlds: l.developedTlds, budget: 'unknown',
        checks: {
          web_risk: { status: risk.status, reason: risk.errorCode }, history: notAsked,
          trademark: { status: 'not_checked', reason: 'USPTO has no word search by API' },
          spamhaus: { status: 'not_checked', reason: 'free for non-commercial use only' },
        },
        score: null, rank: 0, rank_le40: null, score_version: SCORE_VERSION,
        valuation: l.valuation, keyword_registrations: l.keywordRegistrations,
        open_checks: ['budget', 'trademark', 'spamhaus', ...(risk.status === 'clean' ? [] : ['web_risk']), 'history'],
      });
    }
    summary[source] = { file_built_at: toJerusalemIso(new Date(feed.builtAt)), counts: feed.counts, dropped, checked: left.length, logged: rows.length - before };
  }
  // the order first (the existing score, unchanged), then the archive on the shortlist only; a name with an answer from the last 30 days gets it, off the shortlist too
  rank(rows, i.score ?? score);
  const answers = new Map<string, History>();
  for (const r of rows) { const old = i.history.reused?.(r.domain); if (old) answers.set(r.domain, old); }
  const list = shortlist(rows.filter((r) => !answers.has(r.domain)), maxNames);
  for (const r of list) answers.set(r.domain, await i.history(r.domain));
  // names that errored get one more try at the end, if the 40 minutes are not used (a `not_checked` answer keeps the first error)
  for (const r of list) {
    if (answers.get(r.domain)!.status !== 'error') continue;
    const again = await i.history(r.domain);
    if (again.status === 'not_checked') break;
    answers.set(r.domain, again);
  }
  const history_coverage = { checked: 0, reused: 0, not_checked: 0, error: 0, out_of_scope: 0, shortlist: list.map((r) => r.domain), max_names: maxNames };
  const kept: ShadowRow[] = [];
  for (const r of rows) {
    const history = answers.get(r.domain) ?? notAsked;
    history_coverage[history.reused_from ? 'reused' : history.reason === 'out_of_scope' ? 'out_of_scope' : history.status === 'not_checked' ? 'not_checked' : history.status === 'error' ? 'error' : 'checked']++;
    if (history.status === 'killed') { killed.push({ domain: r.domain, source: r.source, by: 'history', evidence: history.evidence }); summary[r.source]!.logged--; continue; }
    r.checks.history = history;
    r.open_checks = r.open_checks.filter((c) => c !== 'history').concat(historyOpen(history) ? ['history'] : []);
    kept.push(r);
  }
  const ranking = rank(kept, i.score ?? score);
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
