// CR-143: tiered comps, golden fixture and the min-n pins.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { parseSales, tieredComp, type SaleRow } from '../src/prefilter/comps-tiers.js';
import { split } from '../src/prefilter/score.js';

const DIR = 'docs/requests/CR-143/';
const csv = readFileSync(`${DIR}comps-fixture-sales.csv`, 'utf8');
const golden = JSON.parse(readFileSync(`${DIR}comps-fixture-golden.json`, 'utf8')) as Record<string, { comp: number | null; tier: 0 | 1 | null; words: { word: string; n: number; tier: 0 | 1 | null; comp: number | null }[] }>;
const sales = parseSales(csv);

const row = (domain: string, price: number): SaleRow => ({ domain, price, date: '2025-01-01', words: split(domain.replace(/\.com$/, '')) });
const med = (v: number[]) => { const s = [...v].sort((a, b) => a - b); const m = s.length >> 1; return s.length % 2 ? s[m]! : (s[m - 1]! + s[m]!) / 2; };

describe('parse', () => {
  it('keeps 76 usable rows and drops the three bad ones', () => {
    expect(sales).toHaveLength(76);
    expect(csv.trim().split('\n')).toHaveLength(1 + 79);
  });
  it('drops a row with a missing price, never throws', () => {
    expect(parseSales('domain,price_usd,sale_date\nlabcloud.com,,2025-01-01\nlabcloud.com,abc,2025-01-01\nlabcloud.com,-5,2025-01-01\nlabcloud.com,100,2025-01-01\n')).toHaveLength(1);
  });
});

describe('golden', () => {
  const names = Object.keys(golden);
  it('has 182 names: 167 tier 0, 13 tier 1, 2 none', () => {
    expect(names).toHaveLength(182);
    expect(names.filter((n) => golden[n]!.tier === 0)).toHaveLength(167);
    expect(names.filter((n) => golden[n]!.tier === 1)).toHaveLength(13);
    expect(names.filter((n) => golden[n]!.tier === null)).toHaveLength(2);
  });
  it('matches comp, tier and per-word n/tier/comp for every name', () => {
    for (const name of names) {
      const g = golden[name]!, r = tieredComp(name, sales);
      expect(r.tier, name).toBe(g.tier);
      if (g.comp === null) expect(r.comp, name).toBeNull(); else expect(Math.abs(r.comp! - g.comp), name).toBeLessThan(1e-6);
      expect(r.words.length, name).toBe(g.words.length);
      g.words.forEach((gw, i) => {
        const w = r.words[i]!;
        expect([w.word, w.n, w.tier], name).toEqual([gw.word, gw.n, gw.tier]);
        if (gw.comp === null) expect(w.comp, name).toBeNull(); else expect(Math.abs(w.comp! - gw.comp), name).toBeLessThan(1e-6);
      });
    }
  });
  it('does not change tier-0 names: comp is the plain median of the T0 pools (lower word)', () => {
    for (const name of Object.keys(golden).filter((n) => golden[n]!.tier === 0)) {
      const w = split(name), self = `${name}.com`;
      const pools = [
        sales.filter((s) => s.domain !== self && s.words[0] === w[0]).map((s) => s.price),
        sales.filter((s) => s.domain !== self && s.words[s.words.length - 1] === w[w.length - 1]).map((s) => s.price),
      ].filter((p) => p.length >= 3).map(med);
      expect(tieredComp(name, sales).comp, name).toBeCloseTo(Math.min(...pools), 6);
    }
  });
  it('never exceeds the lower word comp', () => {
    for (const name of Object.keys(golden)) {
      const r = tieredComp(name, sales);
      const c = r.words.map((x) => x.comp).filter((x): x is number => x !== null);
      if (c.length) expect(r.comp).toBe(Math.min(...c)); else expect(r.comp).toBeNull();
    }
  });
  it('leaves out the name\'s own sale (jobfather)', () => {
    expect(sales.some((s) => s.domain === 'jobfather.com')).toBe(true);
    const without = sales.filter((s) => s.domain !== 'jobfather.com');
    expect(tieredComp('jobfather', sales)).toEqual(tieredComp('jobfather', without));
  });
});

describe('min-n pins', () => {
  // "scope" last word; the first word "lab" is kept without a comp (0 sales) so the result is one-sided on scope.
  it('2 own + 9 anywhere in total (2 own + 7 elsewhere) gives null', () => {
    const s = [...Array.from({ length: 2 }, (_, i) => row('cloudscope.com', 1000 + i)), ...Array.from({ length: 7 }, (_, i) => row('scopedata.com', 3000 + i))];
    const w = tieredComp('labscope', s).words[1]!;
    expect([w.tier, w.comp, w.n]).toEqual([null, null, 2]);
  });
  it('3 own gives tier 0 even with 50 more anywhere', () => {
    const s = [...Array.from({ length: 3 }, (_, i) => row('cloudscope.com', 1000 + i * 100)), ...Array.from({ length: 50 }, (_, i) => row('scopedata.com', 9000 + i))];
    const w = tieredComp('labscope', s).words[1]!;
    expect([w.tier, w.n, w.comp]).toEqual([0, 3, 1100]);
  });
  it('2 own + 10 anywhere in total (2 own + 8 elsewhere) gives tier 1 = 0.8 x median(anywhere)', () => {
    const own2 = Array.from({ length: 2 }, (_, i) => row('cloudscope.com', 1000 + i));
    const other = Array.from({ length: 8 }, (_, i) => row('scopedata.com', 2000 + i * 100));
    const w = tieredComp('labscope', [...own2, ...other]).words[1]!;
    expect([w.tier, w.n]).toEqual([1, 10]);
    expect(w.comp).toBeCloseTo(0.8 * med([...own2, ...other].map((r) => r.price)), 6);
  });
  it('a sale with the word in the middle counts as anywhere', () => {
    const s = Array.from({ length: 10 }, (_, i) => row('datascopecloud.com', 1000 + i));
    expect(split('datascopecloud')).toEqual(['data', 'scope', 'cloud']);
    expect(tieredComp('labscope', s).words[1]!.tier).toBe(1);
  });
});

describe('no wider tier', () => {
  it('scopes (stem form) with 50 sales gives scope tier null', () => {
    const s = Array.from({ length: 50 }, (_, i) => row('cloudscopes.com', 1000 + i)).filter((r) => r.words.length >= 2);
    expect(s.length).toBe(50);
    const r = tieredComp('labscope', s);
    expect(r.words[1]!.tier).toBeNull();
    expect(r.words[1]!.comp).toBeNull();
    expect(r.comp).toBeNull();
  });
});

describe('one-sided and none', () => {
  const s = Array.from({ length: 3 }, (_, i) => row('labcloud.com', 1000 * (i + 1)));
  it('one word with a comp is oneSided', () => {
    const r = tieredComp('labscope', s);
    expect(r.oneSided).toBe(true);
    expect(r.comp).toBe(2000);
    expect(r.tier).toBe(0);
  });
  it('neither gives null', () => {
    const r = tieredComp('datascope', s);
    expect([r.comp, r.tier, r.oneSided]).toEqual([null, null, false]);
    expect(r.words).toHaveLength(2);
  });
  it('a 1-word name and a no-split name give null', () => {
    for (const n of ['cloud', 'zzqxjv']) expect(tieredComp(n, s)).toEqual({ comp: null, tier: null, words: [], oneSided: false });
  });
});
