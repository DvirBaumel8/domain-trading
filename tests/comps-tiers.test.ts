// CR-143/CR-144: tiered comps for the max-bid helper (a one-sided comp is capped at the same-word-count median). T0 exact position (min 3), else T1 same word anywhere (min 10, x0.8); nothing wider.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseSales, tieredComp, type SaleRow } from '../src/prefilter/comps-tiers.js';

const csv = readFileSync('docs/requests/CR-143/comps-fixture-sales.csv', 'utf8');
const sales = parseSales(csv);
type Word = { word: string; n: number; tier: 0 | 1 | null; comp: number | null };
type Gold = { comp: number | null; tier: 0 | 1 | null; words: Word[]; oneSided: boolean; cap: number | null; capped: boolean };
const golden = JSON.parse(readFileSync('docs/requests/CR-144/comps-fixture-golden.json', 'utf8')) as Record<string, Gold>;
const sales2 = parseSales(readFileSync('docs/requests/CR-144/comps-fixture2-sales.csv', 'utf8'));
const golden2 = JSON.parse(readFileSync('docs/requests/CR-144/comps-fixture2-golden.json', 'utf8')) as Record<string, Gold>;
function same(r: ReturnType<typeof tieredComp>, g: Gold, name: string) {
  if (g.comp === null) expect(r.comp, name).toBeNull();
  else expect(Math.abs(r.comp! - g.comp), name).toBeLessThan(1e-6);
  expect([r.oneSided, r.capped], name).toEqual([g.oneSided, g.capped]);
  if (g.cap === null) expect(r.cap, name).toBeNull();
  else expect(Math.abs(r.cap! - g.cap), name).toBeLessThan(1e-6);
}

const FILLERS = ['cloud', 'data', 'route', 'share', 'best', 'apps', 'soft', 'sleep', 'job', 'gear', 'father', 'relax', 'lab', 'scope'];
/** Rows from "domain,price" pairs, through parseSales (so through split). */
const rows = (pairs: [string, number][]) => parseSales(['domain,price_usd,sale_date', ...pairs.map(([d, p]) => `${d}.com,${p},2025-06-01`)].join('\n'));
const med = (xs: number[]) => { const s = [...xs].sort((a, b) => a - b), m = s.length >> 1; return s.length % 2 ? s[m]! : (s[m - 1]! + s[m]!) / 2; };
/** `own` sales with the word first, then `any - own` with the word last, prices 100, 200, ... */
function pool(word: string, own: number, any: number): [string, number][] {
  const others = FILLERS.filter((f) => f !== word);
  const out: [string, number][] = [];
  for (let i = 0; i < any; i++) {
    const other = others[i % others.length]! + (i >= others.length ? 's' : '');
    out.push([i < own ? word + other : other + word, 100 * (i + 1)]);
  }
  return out;
}

describe('parseSales (CR-143)', () => {
  it('keeps the 76 usable fixture rows and drops the 2022 sale, the hyphen name and the non-word name', () => {
    expect(sales).toHaveLength(76);
    const domains = sales.map((s) => s.domain);
    for (const bad of ['oldname.com', 'relax-sleep.com', 'xyzzyfoo.com']) expect(domains).not.toContain(bad);
  });
  it('drops a row with a missing or bad price and never throws', () => {
    const r = parseSales('domain,price_usd,sale_date,extra\nlabcloud.com,,2025-01-01,x\nlabdata.com,abc,2025-01-01,x\nlabroute.com,-5,2025-01-01,x\nlabshare.com,500,,x\nlabsoft.com,700,2025-01-01,x\nlab.com,900,2025-01-01,x\nlabsoft.net,700,2025-01-01,x\nbroken');
    expect(r.map((s) => s.domain)).toEqual(['labsoft.com']);
    expect(parseSales('')).toEqual([]);
    expect(parseSales('name,price\nlabsoft.com,700')).toEqual([]);
  });
});

describe('tieredComp golden (CR-143)', () => {
  it('has 182 names: 136 two-sided, 44 one-sided (13 capped, 31 not), 2 null', () => {
    const g = Object.values(golden);
    expect(g).toHaveLength(182);
    expect(g.filter((x) => x.comp === null)).toHaveLength(2);
    expect(g.filter((x) => x.comp !== null && !x.oneSided)).toHaveLength(136);
    expect(g.filter((x) => x.comp !== null && x.oneSided)).toHaveLength(44);
    expect(g.filter((x) => x.capped)).toHaveLength(13);
  });
  it('matches every golden comp, tier and per-word n, tier and comp', () => {
    for (const [name, g] of Object.entries(golden)) {
      const r = tieredComp(name, sales);
      expect(r.tier, name).toBe(g.tier);
      same(r, g, name);
      expect(r.words.map((w) => w.word), name).toEqual(g.words.map((w) => w.word));
      r.words.forEach((w, i) => {
        const e = g.words[i]!;
        expect([w.n, w.tier], `${name} ${w.word}`).toEqual([e.n, e.tier]);
        if (e.comp === null) expect(w.comp).toBeNull();
        else expect(Math.abs(w.comp! - e.comp), `${name} ${w.word}`).toBeLessThan(1e-6);
      });
    }
  });
  it('no regression: every two-sided tier 0 golden comp is the plain lower median of the T0 pools', () => {
    for (const [name, g] of Object.entries(golden)) {
      if (g.tier !== 0 || g.oneSided || g.comp === null) continue;
      const [first, last] = [g.words[0]!.word, g.words[1]!.word];
      const a: number[] = [], b: number[] = [];
      for (const s of sales) {
        if (s.domain === `${name}.com`) continue;
        if (s.words[0] === first) a.push(s.price);
        if (s.words[s.words.length - 1] === last) b.push(s.price);
      }
      const comps = [a, b].filter((x) => x.length >= 3).map(med);
      expect(tieredComp(name, sales).comp, name).toBeCloseTo(Math.min(...comps), 6);
    }
  });
  it('self exclusion: jobfather does not use its own sale', () => {
    expect(sales.map((s) => s.domain)).toContain('jobfather.com');
    const r = tieredComp('jobfather', sales);
    const father = r.words.find((w) => w.word === 'father')!;
    expect(father.position).toBe('last');
    expect(father.n).toBe(0);
    const withOwn = sales.filter((s) => s.words[s.words.length - 1] === 'father');
    expect(withOwn.map((s) => s.domain)).toEqual(['jobfather.com']);
  });
  it('low-side rule: two-sided result is the lower word comp; one-sided is never above the word comp or the cap', () => {
    for (const [data, sl] of [[golden, sales], [golden2, sales2]] as const) {
      for (const name of Object.keys(data)) {
        const r = tieredComp(name, sl);
        const c = r.words.flatMap((w) => (w.comp === null ? [] : [w.comp]));
        if (r.comp === null) continue;
        if (r.oneSided) { expect(r.comp, name).toBeLessThanOrEqual(c[0]!); expect(r.comp, name).toBeLessThanOrEqual(r.cap!); } else expect(r.comp).toBe(Math.min(...c));
      }
    }
  });
});

describe('tieredComp one-sided cap (CR-144)', () => {
  it('matches the fixture2 golden: fangig 3500, freefoodfacts 1700, fancloud capped, two-sided unchanged', () => {
    expect(golden2.fangig!.comp).toBe(3500);
    expect(golden2.freefoodfacts!.comp).toBe(1700);
    for (const [name, g] of Object.entries(golden2)) {
      const r = tieredComp(name, sales2);
      same(r, g, name);
      r.words.forEach((w, i) => {
        const e = g.words[i]!;
        expect([w.n, w.tier], `${name} ${w.word}`).toEqual([e.n, e.tier]);
        if (e.comp === null) expect(w.comp).toBeNull(); else expect(Math.abs(w.comp! - e.comp)).toBeLessThan(1e-6);
      });
    }
    expect(tieredComp('freecloud', sales2)).toMatchObject({ comp: 4500, oneSided: false, capped: false, cap: null });
    expect(tieredComp('datafoodlab', sales2)).toMatchObject({ comp: 1500, oneSided: false, capped: false, cap: null });
    expect(tieredComp('fangig', sales2)).toMatchObject({ oneSided: true, capped: true, cap: 3500 });
  });
  it('the cap never raises a comp: a one-sided comp below the cap stays', () => {
    // lab has 3 sales (comp 200); the other 2-word sales lift the same-word-count median above 200
    const r = tieredComp('labscope', rows([...pool('lab', 3, 3), ['cloudshare', 5000], ['datasoft', 6000], ['gearjob', 7000]]));
    expect(r).toMatchObject({ comp: 200, oneSided: true, capped: false });
    expect(r.cap!).toBeGreaterThan(200);
  });
  it('empty pool: no sale with the same word count gives comp null', () => {
    const three: SaleRow[] = [1, 2, 3].map((i) => ({ domain: `labxx${i}.com`, price: 900, words: ['lab', 'xx', 'yy'] }));
    const r = tieredComp('labscope', three);
    expect(r.words[0]!.comp).toBe(900);
    expect([r.comp, r.cap, r.capped, r.oneSided]).toEqual([null, null, false, true]);
  });
  it('self exclusion in the cap pool: the only 3-word sale is the name itself', () => {
    const s: SaleRow[] = [1, 2, 3].map((i) => ({ domain: `labcloud${i}.com`, price: 900, words: ['lab', 'cloud'] }));
    s.push({ domain: 'labscopesoft.com', price: 4000, words: ['lab', 'scope', 'soft'] });
    expect(tieredComp('labscopesoft', s).comp).toBeNull();
  });
});

describe('tieredComp min-n pins (CR-143)', () => {
  it('2 own-position sales and 9 anywhere: no comp', () => {
    const w = tieredComp('labscope', rows(pool('lab', 2, 9))).words[0]!;
    expect([w.word, w.tier, w.comp, w.n]).toEqual(['lab', null, null, 2]);
  });
  it('3 own-position sales: tier 0 even with 50 more anywhere', () => {
    const p = pool('lab', 3, 53);
    const w = tieredComp('labscope', rows(p)).words[0]!;
    expect([w.tier, w.n, w.comp]).toEqual([0, 3, 200]);
  });
  it('2 own-position + 10 anywhere: tier 1 at 0.8 x median(anywhere)', () => {
    const p = pool('lab', 2, 10);
    const w = tieredComp('labscope', rows(p)).words[0]!;
    expect([w.tier, w.n]).toEqual([1, 10]);
    expect(w.comp).toBeCloseTo(0.8 * med(p.map(([, x]) => x)), 6);
    expect(tieredComp('labscope', rows(p)).tier).toBe(1);
  });
  it('2 own + 9 anywhere (word last): no comp', () => {
    // the same pool mirrored: 2 sales with lab last, 7 with lab first
    const p = pool('lab', 2, 9).map(([d, x]): [string, number] => [d.startsWith('lab') ? d.slice(3) + 'lab' : 'lab' + d.slice(0, -3), x]);
    const w = tieredComp('scopelab', rows(p)).words[1]!;
    expect([w.word, w.position, w.tier, w.comp]).toEqual(['lab', 'last', null, null]);
  });
  it('no wider tier: scope with 0 sales stays null although scopes (stem) and telescope (sibling) have 50 each', () => {
    const wide: SaleRow[] = [];
    for (let i = 0; i < 50; i++) {
      wide.push({ domain: `scopesx${i}.com`, price: 5000, words: ['scopes', 'lab'] });
      wide.push({ domain: `telescopex${i}.com`, price: 5000, words: ['lab', 'telescope'] });
    }
    const r = tieredComp('cloudscope', wide);
    expect(r.words[1]).toEqual({ word: 'scope', position: 'last', n: 0, tier: null, comp: null });
  });
});

describe('tieredComp one-sided and none (CR-143)', () => {
  it('one word with a comp: oneSided; neither: comp and tier null', () => {
    const one = tieredComp('labscope', rows(pool('lab', 3, 3)));
    expect(one.oneSided).toBe(true);
    expect(one.comp).toBe(200);
    const none = tieredComp('labscope', []);
    expect([none.comp, none.tier, none.oneSided]).toEqual([null, null, false]);
  });
  it('a 1-word name and a name with no split give comp null', () => {
    for (const n of ['lab', 'xyzzyfoo']) {
      const r = tieredComp(n, sales);
      expect([r.comp, r.tier, r.words]).toEqual([null, null, []]);
    }
  });
});
