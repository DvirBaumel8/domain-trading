// CR-137: a fixed score that only orders the shadow log rows. It never kills, gates or buys, and calls nothing outside.
// The model is the frozen files in data/score-v1/ (coefficients, word table, comps); they are read, never refit.
import { readFileSync } from 'node:fs';

export const SCORE_VERSION = 'score-v1';
export type Source = 'auction' | 'closeout';

interface Model { coef: Record<string, number>; intercept: number; scaler_mean: Record<string, number>; scaler_scale: Record<string, number>; features: string[] }
interface Tables { model: Record<Source, Model>; zipf: Map<string, number>; comps: Map<string, { start2: number; end2: number; start1: number; end1: number }> }

const file = (name: string) => readFileSync(new URL(`../../data/score-v1/${name}`, import.meta.url), 'utf8');
const csv = (text: string) => text.trim().split('\n').slice(1).map((l) => l.trim().split(','));
let tables: Tables | null = null;
function load(): Tables {
  if (tables) return tables;
  const m = JSON.parse(file('score-v1.json')) as Record<Source, Model> & { version: string };
  if (m.version !== SCORE_VERSION) throw new Error(`score file is ${m.version}`);
  tables = {
    model: { auction: m.auction, closeout: m.closeout },
    zipf: new Map(csv(file('words-v1.csv')).map(([w, z]) => [w!, Number(z)])),
    comps: new Map(csv(file('comps-v1.csv')).map(([w, a, b, c, d]) => [w!, { start2: Number(a), end2: Number(b), start1: Number(c), end1: Number(d) }])),
  };
  return tables;
}

/** The best split of a label into 1 to 3 words of the table: fewest words, then the highest smallest zipf, then the highest sum. [] when none. */
export function split(s: string): string[] {
  const { zipf } = load();
  let best: { words: string[]; min: number; sum: number } | null = null;
  const consider = (words: string[]) => {
    const z = words.map((w) => zipf.get(w)!);
    const c = { words, min: Math.min(...z), sum: z.reduce((a, b) => a + b, 0) };
    if (!best || c.words.length < best.words.length || (c.words.length === best.words.length && (c.min > best.min || (c.min === best.min && c.sum > best.sum)))) best = c;
  };
  if (zipf.has(s)) return [s];
  for (let i = 1; i < s.length; i++) {
    const a = s.slice(0, i), rest = s.slice(i);
    if (!zipf.has(a)) continue;
    if (zipf.has(rest)) consider([a, rest]);
  }
  if (best) return (best as { words: string[] }).words;
  for (let i = 1; i < s.length - 1; i++) for (let j = i + 1; j < s.length; j++) {
    const w = [s.slice(0, i), s.slice(i, j), s.slice(j)];
    if (w.every((x) => zipf.has(x))) consider(w);
  }
  return best ? (best as { words: string[] }).words : [];
}

/** What the score reads from a row. A missing or bad number is 0. */
export interface ScoreInput { domain: string; priceCents: number; bids: number; valuation: number | null; exactMatchTlds: number | null; keywordRegistrations: number | null; age: number | null }

const n = (x: number | null | undefined) => (typeof x === 'number' && Number.isFinite(x) && x > 0 ? x : 0);
const ln1 = (x: number | null | undefined) => Math.log(1 + n(x));

export function features(source: Source, r: ScoreInput): Record<string, number> {
  const { comps } = load();
  const s = r.domain.toLowerCase().replace(/\.com$/, '');
  const words = split(s);
  const { zipf } = load();
  const z = words.map((w) => zipf.get(w)!);
  const c = (w: string | undefined) => (w === undefined ? undefined : comps.get(w));
  const one = words.length === 1;
  const word = {
    len: s.length, wc: words.length,
    zmin: z.length ? Math.min(...z) : 0, zmean: z.length ? z.reduce((a, b) => a + b, 0) / z.length : 0,
    log_comps_start: words.length ? Math.log(1 + (one ? c(words[0])?.start1 ?? 0 : c(words[0])?.start2 ?? 0)) : 0,
    log_comps_end: words.length ? Math.log(1 + (one ? c(words[0])?.end1 ?? 0 : c(words.at(-1))?.end2 ?? 0)) : 0,
  };
  if (source === 'closeout') return word;
  return { log_price_t: ln1(r.priceCents / 100), log_bids_t: ln1(r.bids), log_val: ln1(r.valuation), log_ext: ln1(r.exactMatchTlds), log_kw: ln1(r.keywordRegistrations), age: n(r.age), ...word };
}

export function score(source: Source, r: ScoreInput): number {
  const m = load().model[source];
  const x = features(source, r);
  let t = m.intercept;
  for (const k of m.features) t += m.coef[k]! * (x[k]! - m.scaler_mean[k]!) / m.scaler_scale[k]!;
  if (!Number.isFinite(t)) throw new Error('score is not a number');
  return 1 / (1 + Math.exp(-t));
}

/** Rank 1 = best within the list; equal scores by domain A to Z; a null score last. */
export function ranks<T extends { domain: string; score: number | null }>(rows: readonly T[]): Map<T, number> {
  const order = [...rows].sort((a, b) => (a.score === null ? 1 : 0) - (b.score === null ? 1 : 0) || (b.score ?? 0) - (a.score ?? 0) || (a.domain < b.domain ? -1 : a.domain > b.domain ? 1 : 0));
  return new Map(order.map((r, i) => [r, i + 1]));
}
