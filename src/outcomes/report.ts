// CR-OUTCOMES-P1: the Markdown and JSONL builders. Pure functions of rows; the file writer is scripts/outcomes-write.ts (src/ never writes a file).
import { dropoff } from './dropoff.js';
import type { ScoreClose } from './score-close.js';
import { problems, type OutcomeRow } from './schema.js';

export const MOVE_MIN_ABS = 10;
export const MOVE_MIN_RATIO = 0.5;

export interface ReportInput { week: string; rows: OutcomeRow[]; prev: OutcomeRow[]; statsLine: string | null; xSource: 'api' | 'manual'; xBad: string[]; sc: ScoreClose | null; shadowMissing: boolean }

export function jsonl(rows: readonly OutcomeRow[]): string { return rows.map((r) => JSON.stringify(r)).join('\n') + (rows.length ? '\n' : ''); }

const total = (rows: readonly OutcomeRow[], line: string, metric: string): number | null => {
  const r = rows.filter((x) => x.line === line && x.metric === metric && x.ref === null && x.window === 'week');
  return r.length ? r.reduce((s, x) => s + x.value, 0) : null;
};

/** The rule: a weekly count that changed by at least 10 and at least 50 percent against last week, or any first paid order. */
export function moved(rows: readonly OutcomeRow[], prev: readonly OutcomeRow[]): string[] {
  const out: string[] = [];
  for (const line of ['avc', 'ghl', 'apify'] as const) for (const m of ['visits', 'free_checks', 'checkout_clicks', 'paid_orders'] as const) {
    const a = total(rows, line, m), b = total(prev, line, m);
    if (a === null || b === null) continue;
    if (m === 'paid_orders' && a > 0 && b === 0) { out.push(`${line} paid_orders: ${b} -> ${a}`); continue; }
    if (Math.abs(a - b) >= MOVE_MIN_ABS && Math.abs(a - b) >= MOVE_MIN_RATIO * Math.max(b, 1)) out.push(`${line} ${m}: ${b} -> ${a}`);
  }
  return out;
}

const table = (head: string[], body: (string | number)[][]): string[] => [`| ${head.join(' | ')} |`, `|${head.map(() => '---').join('|')}|`, ...body.map((r) => `| ${r.join(' | ')} |`)];
const num = (v: number | null): string => (v === null ? '-' : String(v));

export function markdown(i: ReportInput): string {
  const L: string[] = [`# Outcomes, week of ${i.week}`, '', `Days are UTC, Monday to Sunday. Counts are real outside visitors only. Source: stats.`, ''];
  L.push('## A. Lines', '');
  if (i.statsLine) L.push(i.statsLine, '');
  else L.push(...table(['line', 'visits', 'free checks', 'checkout clicks', 'paid orders'], (['avc', 'ghl', 'apify', 'other'] as const).map((l) => [l, ...(['visits', 'free_checks', 'checkout_clicks', 'paid_orders'] as const).map((m) => num(total(i.rows, l, m)))])), '');
  L.push('## B. Score vs close (score-v1)', '');
  if (i.shadowMissing || !i.sc) L.push('no data source', '');
  else L.push(...table(['names ranked', 'with a final close', 'no close yet', 'rank correlation', 'top bucket hit'], [[i.sc.ranked, i.sc.closed, i.sc.noClose, i.sc.tooFew ? 'too few' : num(i.sc.corr === null ? null : Math.round(i.sc.corr * 1e4) / 1e4), i.sc.tooFew ? 'too few' : num(i.sc.topHit === null ? null : Math.round(i.sc.topHit * 1e4) / 1e4)]]), '');
  L.push(`## C. X posts (x_source: ${i.xSource})`, '');
  const refs = [...new Set(i.rows.filter((r) => r.line === 'x' && r.ref).map((r) => r.ref as string))].sort();
  if (!refs.length) L.push('no data source', '');
  else {
    const pick = (ref: string, w: string, m: string): string => num(i.rows.find((r) => r.ref === ref && r.metric === m && (r.window === w || (r.window === 'week' && w === 'week')))?.value ?? null);
    L.push(...table(['post', 'window', 'impressions', 'likes', 'reposts', 'replies', 'clicks'], refs.flatMap((ref) => (['48h', '7d'] as const).filter((w) => i.rows.some((r) => r.ref === ref && r.window === w)).map((w) => [ref, w, ...(['impressions', 'likes', 'reposts', 'replies', 'clicks'] as const).map((m) => pick(ref, w, m))]))), '');
    L.push(...table(['post', 'visits', 'checkout clicks'], refs.map((ref) => [ref, pick(ref, 'week', 'visits'), pick(ref, 'week', 'checkout_clicks')])), '');
  }
  if (i.xBad.length) L.push(`Skipped input rows: ${i.xBad.length} (${i.xBad.join('; ')})`, '');
  L.push('## D. Where people drop off', '', ...dropoff(i.rows).map((l) => `- ${l}`), '');
  L.push('## What the Architect should look at', '');
  const m = moved(i.rows, i.prev);
  L.push(...(m.length ? m.map((x) => `- ${x}`) : [`- nothing moved by the rule (a count changed by ${MOVE_MIN_ABS} or more and ${MOVE_MIN_RATIO * 100}% or more against last week, or a first paid order)`]), '');
  return L.join('\n');
}

export function checkRows(rows: readonly OutcomeRow[]): void {
  const bad = rows.flatMap((r, n) => problems(r).map((p) => `row ${n + 1}: ${p}`));
  if (bad.length) throw new Error(`schema check failed: ${bad.slice(0, 5).join('; ')}`);
}
