// CR-OUTCOMES-P1 part B: does score-v1's order predict the final close price? Reads shadow-log rows only; never data/score-v1/.
// closes/DATE.jsonl joins shadow/DATE.jsonl on domain, source and the logged_at day; only final:true closes count, the rest are "no close yet".
import { row, type OutcomeRow } from './schema.js';

export const MIN_PAIRS = 30;
export interface ShadowIn { domain: string; source: string; logged_at: string; score: number | null }
export interface CloseIn { domain: string; source: string; logged_at: string; last_price_cents: number | null; final: boolean }
export interface ScoreClose { ranked: number; closed: number; noClose: number; tooFew: boolean; corr: number | null; topHit: number | null }

const key = (r: { domain: string; source: string; logged_at: string }): string => `${r.domain}|${r.source}|${r.logged_at.slice(0, 10)}`;

function ranks(xs: number[]): number[] {
  const order = xs.map((v, i) => [v, i] as const).sort((a, b) => a[0] - b[0]);
  const out = new Array<number>(xs.length);
  for (let i = 0; i < order.length;) {
    let j = i;
    while (j + 1 < order.length && order[j + 1]![0] === order[i]![0]) j++;
    for (let k = i; k <= j; k++) out[order[k]![1]] = (i + j) / 2 + 1;
    i = j + 1;
  }
  return out;
}
export function spearman(a: number[], b: number[]): number | null {
  const ra = ranks(a), rb = ranks(b);
  const n = a.length;
  const ma = ra.reduce((s, v) => s + v, 0) / n, mb = rb.reduce((s, v) => s + v, 0) / n;
  let num = 0, da = 0, db = 0;
  for (let i = 0; i < n; i++) { const x = ra[i]! - ma, y = rb[i]! - mb; num += x * y; da += x * x; db += y * y; }
  return da === 0 || db === 0 ? null : num / Math.sqrt(da * db);
}
const median = (xs: number[]): number => { const s = [...xs].sort((a, b) => a - b); const m = s.length >> 1; return s.length % 2 ? s[m]! : (s[m - 1]! + s[m]!) / 2; };

export function scoreClose(shadow: readonly ShadowIn[], closes: readonly CloseIn[]): ScoreClose {
  const seen = new Set<string>();
  const names = shadow.filter((r) => { const k = key(r); if (seen.has(k)) return false; seen.add(k); return true; });
  const finals = new Map<string, number>();
  for (const c of closes) if (c.final === true && typeof c.last_price_cents === 'number' && c.last_price_cents >= 0 && !finals.has(key(c))) finals.set(key(c), c.last_price_cents);
  const pairs = names.flatMap((r) => (typeof r.score === 'number' && finals.has(key(r)) ? [{ score: r.score, close: finals.get(key(r))! }] : []));
  const closed = names.filter((r) => finals.has(key(r))).length;
  const base = { ranked: names.length, closed, noClose: names.length - closed };
  if (pairs.length < MIN_PAIRS) return { ...base, tooFew: true, corr: null, topHit: null };
  const corr = spearman(pairs.map((p) => p.score), pairs.map((p) => p.close));
  const med = median(pairs.map((p) => p.close));
  const top = [...pairs].sort((a, b) => b.score - a.score).slice(0, Math.max(1, Math.ceil(pairs.length / 10)));
  return { ...base, tooFew: false, corr, topHit: top.filter((p) => p.close > med).length / top.length };
}

export function scoreCloseRows(week: string, s: ScoreClose): OutcomeRow[] {
  const out = [row(week, 'domains', 'names_ranked', 'week', s.ranked, 'shadow_log'), row(week, 'domains', 'names_closed', 'week', s.closed, 'shadow_log'), row(week, 'domains', 'no_close_yet', 'week', s.noClose, 'shadow_log')];
  if (!s.tooFew && s.corr !== null) out.push(row(week, 'domains', 'rank_corr', 'week', Math.round(s.corr * 1e4) / 1e4, 'shadow_log'));
  if (!s.tooFew && s.topHit !== null) out.push(row(week, 'domains', 'top_bucket_hit', 'week', Math.round(s.topHit * 1e4) / 1e4, 'shadow_log'));
  return out;
}

/** Rows of the week (Monday..Sunday, by the logged_at day) from the shadow-log files {date, text}. */
export function inWeek(files: readonly { date: string; text: string }[], week: string, end: string): unknown[] {
  return files.filter((f) => f.date >= week && f.date <= end).flatMap((f) => f.text.split('\n').filter(Boolean).flatMap((l) => { try { return [JSON.parse(l) as unknown]; } catch { return []; } }));
}
