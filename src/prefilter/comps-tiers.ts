// CR-143: tiered comps. Pure: no network, no file reading. Two tiers only; a wider tier needs a new CR (see docs/contract/comps.md).
import { split } from './score.js';

export const COMPS_SINCE = '2023-10-01';
export const T0_MIN = 3;
export const T1_MIN = 10;
export const T1_DISCOUNT = 0.8;

export interface SaleRow { domain: string; price: number; date: string; words: string[] }
export interface WordComp { word: string; position: 'first' | 'last'; n: number; tier: 0 | 1 | null; comp: number | null }
export interface TieredComp { comp: number | null; tier: 0 | 1 | null; words: WordComp[]; oneSided: boolean }

/** Sales rows from CSV text (`domain`, `price_usd`, `sale_date`; other columns ignored). Bad rows are skipped. */
export function parseSales(csv: string): SaleRow[] {
  const lines = csv.split(/\r?\n/);
  const head = (lines.shift() ?? '').split(',').map((h) => h.trim().toLowerCase());
  const di = head.indexOf('domain'), pi = head.indexOf('price_usd'), si = head.indexOf('sale_date');
  if (di < 0 || pi < 0 || si < 0) return [];
  const rows: SaleRow[] = [];
  for (const line of lines) {
    if (!line.trim()) continue;
    const c = line.split(',');
    const domain = (c[di] ?? '').trim().toLowerCase();
    const m = /^([a-z]+)\.com$/.exec(domain);
    if (!m) continue;
    const priceText = (c[pi] ?? '').trim();
    const price = priceText === '' ? NaN : Number(priceText);
    if (!(price > 0) || !Number.isFinite(price)) continue;
    const date = (c[si] ?? '').trim().slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || date < COMPS_SINCE) continue;
    const words = split(m[1]!);
    if (words.length < 2 || words.length > 3) continue;
    rows.push({ domain, price, date, words });
  }
  return rows;
}

function median(v: number[]): number {
  const s = [...v].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m]! : (s[m - 1]! + s[m]!) / 2;
}
const r6 = (x: number) => Math.round(x * 1e6) / 1e6;

function oneWord(word: string, position: 'first' | 'last', sales: SaleRow[]): WordComp {
  const own = sales.filter((s) => (position === 'first' ? s.words[0] : s.words[s.words.length - 1]) === word);
  if (own.length >= T0_MIN) return { word, position, n: own.length, tier: 0, comp: r6(median(own.map((s) => s.price))) };
  const any = sales.filter((s) => s.words.includes(word));
  if (any.length >= T1_MIN) return { word, position, n: any.length, tier: 1, comp: r6(median(any.map((s) => s.price)) * T1_DISCOUNT) };
  return { word, position, n: own.length, tier: null, comp: null };
}

/** `name` is the label without `.com`, lowercase. The comp is the lower of the two end words' comps; never a guess. */
export function tieredComp(name: string, sales: SaleRow[]): TieredComp {
  const w = split(name);
  if (w.length < 2) return { comp: null, tier: null, words: [], oneSided: false };
  const pool = sales.filter((s) => s.domain !== `${name}.com`);
  const words = [oneWord(w[0]!, 'first', pool), oneWord(w[w.length - 1]!, 'last', pool)];
  const have = words.filter((x) => x.comp !== null);
  if (!have.length) return { comp: null, tier: null, words, oneSided: false };
  return {
    comp: Math.min(...have.map((x) => x.comp!)),
    tier: Math.max(...have.map((x) => x.tier!)) as 0 | 1,
    words,
    oneSided: have.length === 1,
  };
}
