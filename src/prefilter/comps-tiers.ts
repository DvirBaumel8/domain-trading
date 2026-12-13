// CR-143: the comp behind a hand max bid, in two tiers only. Pure: no network, no file reading here. It prints a comp, never a bid.
// T0: sales with the word at the same end (first / last). T1, only when T0 has fewer than 3: the word anywhere, 10 or more, x0.8.
// CR-144: a one-sided comp is capped at the median of all sales with the same word count (own sale left out); empty pool -> null.
// Stem, synonym and WordNet tiers were tested and rejected in CR-143 (they lower precision); none is added without a new CR.
import { split } from './score.js';

export const COMPS_SINCE = '2023-10-01';
export const T0_MIN = 3;
export const T1_MIN = 10;
export const T1_DISCOUNT = 0.8;

export interface SaleRow { domain: string; price: number; words: string[] }
export type Position = 'first' | 'last';
export interface WordComp { word: string; position: Position; n: number; tier: 0 | 1 | null; comp: number | null }
export interface TieredComp { comp: number | null; tier: 0 | 1 | null; words: WordComp[]; oneSided: boolean; cap: number | null; capped: boolean }

/** One CSV line into fields; double quotes may wrap a field. */
function fields(line: string): string[] {
  const out: string[] = [];
  let cur = '', q = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) {
      if (c === '"' && line[i + 1] === '"') { cur += '"'; i++; } else if (c === '"') q = false; else cur += c;
    } else if (c === '"') q = true;
    else if (c === ',') { out.push(cur); cur = ''; } else cur += c;
  }
  out.push(cur);
  return out.map((f) => f.trim());
}

export const SALES_COLUMNS = ['domain', 'price_usd', 'sale_date'] as const;

/** The required columns the CSV header lacks (all of them for an empty file). */
export function missingSalesColumns(csv: string): string[] {
  const first = csv.split(/\r?\n/).find((l) => l.trim() !== '');
  const head = first === undefined ? [] : fields(first).map((h) => h.toLowerCase());
  return SALES_COLUMNS.filter((c) => !head.includes(c));
}

/** The usable sales: .com, letters only, positive price, sold on or after COMPS_SINCE, 2 or 3 words. Bad rows are skipped. */
export function parseSales(csv: string): SaleRow[] {
  const lines = csv.split(/\r?\n/).filter((l) => l.trim() !== '');
  if (lines.length === 0) return [];
  const head = fields(lines[0]!).map((h) => h.toLowerCase());
  const [di, pi, si] = ['domain', 'price_usd', 'sale_date'].map((h) => head.indexOf(h));
  if (di! < 0 || pi! < 0 || si! < 0) return [];
  const rows: SaleRow[] = [];
  for (const line of lines.slice(1)) {
    const f = fields(line);
    const domain = (f[di!] ?? '').toLowerCase();
    const label = domain.endsWith('.com') ? domain.slice(0, -4) : '';
    if (!/^[a-z]+$/.test(label)) continue;
    const ps = f[pi!] ?? '';
    const price = ps === '' ? NaN : Number(ps);
    if (!Number.isFinite(price) || price <= 0) continue;
    const date = (f[si!] ?? '').slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || date < COMPS_SINCE) continue;
    const words = split(label);
    if (words.length < 2 || words.length > 3) continue;
    rows.push({ domain, price, words });
  }
  return rows;
}

function median(xs: number[]): number {
  const s = [...xs].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m]! : (s[m - 1]! + s[m]!) / 2;
}
const r6 = (x: number) => Math.round(x * 1e6) / 1e6;

/** The comp of a label (no .com): per end word T0, else T1, else none; the lower word comp wins. Never a guess. */
export function tieredComp(name: string, sales: readonly SaleRow[]): TieredComp {
  const label = name.toLowerCase();
  const w = split(label);
  if (w.length < 2) return { comp: null, tier: null, words: [], oneSided: false, cap: null, capped: false };
  const own = `${label}.com`;
  const pool = sales.filter((s) => s.domain !== own);
  const words: WordComp[] = ([[w[0]!, 'first'], [w[w.length - 1]!, 'last']] as const).map(([word, position]) => {
    const exact = pool.filter((s) => (position === 'first' ? s.words[0] : s.words[s.words.length - 1]) === word).map((s) => s.price);
    if (exact.length >= T0_MIN) return { word, position, n: exact.length, tier: 0, comp: r6(median(exact)) };
    const any = pool.filter((s) => s.words.includes(word)).map((s) => s.price);
    if (any.length >= T1_MIN) return { word, position, n: any.length, tier: 1, comp: r6(median(any) * T1_DISCOUNT) };
    return { word, position, n: exact.length, tier: null, comp: null };
  });
  const used = words.filter((x) => x.comp !== null);
  if (used.length === 0) return { comp: null, tier: null, words, oneSided: false, cap: null, capped: false };
  const tier = used.some((x) => x.tier === 1) ? 1 : 0;
  const low = Math.min(...used.map((x) => x.comp!));
  if (used.length === 2) return { comp: r6(low), tier, words, oneSided: false, cap: null, capped: false };
  // CR-144: one word only. Never above the median sale of names with the same word count; no such sale -> no comp.
  const same = pool.filter((s) => s.words.length === w.length).map((s) => s.price);
  if (same.length === 0) return { comp: null, tier, words, oneSided: true, cap: null, capped: false };
  const cap = r6(median(same));
  return { comp: r6(Math.min(low, cap)), tier, words, oneSided: true, cap, capped: low > cap };
}

// CR-dom-comps-split-guard: a comp is weak when the full score-v1 split is not the name's real words. Fixed lists; a change needs a new CR.
export const SHORT_OK: readonly string[] = ['ai', 'go', 'my', 'up', 'co', 'io', 'tv', 'in', 'on', 'it', 'by', 'of', 'to', 'at', 'an', 'or', 'is', 'be', 'do', 'no', 'so', 'hi', 'ok', 'we', 'me', 'us', 'uk', 'ny', 'la', 'dr'];
export const FRAGMENTS: readonly string[] = ['ers', 'ion', 'ions', 'ing', 'ely', 'ins', 'les', 'est', 'ness', 'ment', 'ism', 'ist', 'ive', 'ish', 'able', 'sion', 'ted'];

/** True when the split has 2 or 3 parts that join to the label and every part is in SHORT_OK, or is 3+ letters, in the word table and not a FRAGMENT. */
export function realSplit(parts: readonly string[], label: string): boolean {
  if (parts.length < 2 || parts.length > 3 || parts.join('') !== label) return false;
  return parts.every((p) => SHORT_OK.includes(p) || (p.length >= 3 && !FRAGMENTS.includes(p) && split(p).join() === p));
}

export interface SplitGuard { split: string[]; splitReal: boolean | null; weak: 'split_not_real' | null }
/** The guard fields for a name and its comp: splitReal null when there is no comp (already no comp, nothing to guard). */
export function splitGuard(name: string, comp: number | null): SplitGuard {
  const label = name.toLowerCase();
  const parts = split(label);
  if (comp === null) return { split: parts, splitReal: null, weak: null };
  const real = realSplit(parts, label);
  return { split: parts, splitReal: real, weak: real ? null : 'split_not_real' };
}
