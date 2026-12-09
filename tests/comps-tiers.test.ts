// CR-143/144: tiered comps for the max-bid helper. T0 exact position (min 3), else T1 same word anywhere (min 10, x0.8); nothing wider. CR-144: one-sided comps capped at the same-word-count median.
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { FRAGMENTS, SHORT_OK, parseSales, realSplit, splitGuard, tieredComp, type SaleRow } from '../src/prefilter/comps-tiers.js';

const csv = readFileSync('docs/requests/CR-143/comps-fixture-sales.csv', 'utf8');
const sales = parseSales(csv);
type Word = { word: string; n: number; tier: 0 | 1 | null; comp: number | null };
type Gold = { comp: number | null; tier: 0 | 1 | null; words: Word[]; oneSided: boolean; cap: number | null; capped: boolean };
const golden = JSON.parse(readFileSync('docs/requests/CR-144/comps-fixture-golden.json', 'utf8')) as Record<string, Gold>;
const csv2 = readFileSync('docs/requests/CR-144/comps-fixture2-sales.csv', 'utf8');
const sales2 = parseSales(csv2);
const golden2 = JSON.parse(readFileSync('docs/requests/CR-144/comps-fixture2-golden.json', 'utf8')) as Record<string, Gold>;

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

function expectGolden(gold: Record<string, Gold>, rows: SaleRow[]): void {
  for (const [name, g] of Object.entries(gold)) {
    const r = tieredComp(name, rows);
    expect([r.oneSided, r.capped], name).toEqual([g.oneSided, g.capped]);
    if (g.cap === null) expect(r.cap, name).toBeNull();
    else expect(Math.abs(r.cap! - g.cap), name).toBeLessThan(1e-6);
    expect(r.tier, name).toBe(g.tier);
    if (g.comp === null) expect(r.comp, name).toBeNull();
    else expect(Math.abs(r.comp! - g.comp), name).toBeLessThan(1e-6);
    expect(r.words.map((w) => w.word), name).toEqual(g.words.map((w) => w.word));
    r.words.forEach((w, i) => {
      const e = g.words[i]!;
      expect([w.n, w.tier], `${name} ${w.word}`).toEqual([e.n, e.tier]);
      if (e.comp === null) expect(w.comp).toBeNull();
      else expect(Math.abs(w.comp! - e.comp), `${name} ${w.word}`).toBeLessThan(1e-6);
    });
  }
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
  it('has 182 names: 167 tier 0, 13 tier 1, 2 none', () => {
    const t = Object.values(golden).map((g) => String(g.tier));
    expect(t).toHaveLength(182);
    expect(t.filter((x) => x === '0')).toHaveLength(167);
    expect(t.filter((x) => x === '1')).toHaveLength(13);
    expect(t.filter((x) => x === 'null')).toHaveLength(2);
  });
  it('matches every golden comp, tier, oneSided, cap, capped and per-word n, tier and comp', () => {
    expectGolden(golden, sales);
  });
  it('CR-144 golden counts: 136 two-sided, 44 one-sided (13 capped, 31 not), 2 null', () => {
    const g = Object.values(golden);
    expect(g.filter((x) => x.comp !== null && !x.oneSided)).toHaveLength(136);
    expect(g.filter((x) => x.oneSided && x.capped)).toHaveLength(13);
    expect(g.filter((x) => x.oneSided && !x.capped)).toHaveLength(31);
    expect(g.filter((x) => x.comp === null)).toHaveLength(2);
  });
  it('no regression: every two-sided tier 0 golden comp is the plain lower median of the T0 pools', () => {
    for (const [name, g] of Object.entries(golden)) {
      if (g.tier !== 0 || g.oneSided) continue;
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
  it('low-side rule: two-sided is the lower word comp; one-sided is at most its word comp and the cap', () => {
    for (const [gold, rs] of [[golden, sales], [golden2, sales2]] as const) {
      for (const name of Object.keys(gold)) {
        const r = tieredComp(name, rs);
        const c = r.words.flatMap((w) => (w.comp === null ? [] : [w.comp]));
        if (c.length === 2) expect(r.comp, name).toBe(Math.min(...c));
        if (r.oneSided && r.comp !== null) {
          expect(r.comp, name).toBeLessThanOrEqual(c[0]!);
          expect(r.comp, name).toBeLessThanOrEqual(r.cap!);
        }
      }
    }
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

describe('one-sided cap (CR-144)', () => {
  it('golden fixture 2: fangig, freefoodfacts, fancloud capped; freecloud, datafoodlab two-sided and unchanged', () => {
    expectGolden(golden2, sales2);
    const pick = (n: string) => { const r = tieredComp(n, sales2); return [r.comp, r.oneSided, r.capped, r.cap]; };
    expect(pick('fangig')).toEqual([3500, true, true, 3500]);
    expect(pick('freefoodfacts')).toEqual([1700, true, true, 1700]);
    expect(pick('fancloud')).toEqual([3500, true, true, 3500]);
    expect(pick('freecloud')).toEqual([4500, false, false, null]);
    expect(pick('datafoodlab')).toEqual([1500, false, false, null]);
    const fangig = tieredComp('fangig', sales2).words;
    expect(fangig.map((w) => [w.word, w.n, w.comp])).toEqual([['fan', 3, 5888], ['gig', 1, null]]);
  });
  it('the cap never raises a comp: a one-sided comp below the cap stays', () => {
    // lab first x3 at 100..300 (comp 200); 2-word pool median is higher because of the scope-free fillers
    const r = tieredComp('labscope', rows([...pool('lab', 3, 3), ['cloudsoft', 9000], ['datasoft', 9000], ['routesoft', 9000]]));
    expect([r.comp, r.oneSided, r.capped]).toEqual([200, true, false]);
    expect(r.cap).toBeGreaterThan(200);
  });
  it('empty pool: a one-sided 3-word name with no 3-word sale gives comp null', () => {
    const r = tieredComp('labclouddata', rows(pool('lab', 3, 3)));
    expect(r.words[0]!.comp).toBe(200);
    expect([r.comp, r.oneSided, r.cap, r.capped]).toEqual([null, true, null, false]);
  });
  it('self exclusion in the cap pool: the own sale as the only 3-word sale gives comp null', () => {
    const rs = rows([...pool('lab', 3, 3), ['labclouddata', 1000]]);
    expect(rs.filter((s) => s.words.length === 3).map((s) => s.domain)).toEqual(['labclouddata.com']);
    const r = tieredComp('labclouddata', rs);
    expect([r.comp, r.cap]).toEqual([null, null]);
  });
});

describe('split guard (CR-dom-comps-split-guard)', () => {
  it('pins both lists (30 and 17)', () => {
    expect(SHORT_OK).toEqual(['ai', 'go', 'my', 'up', 'co', 'io', 'tv', 'in', 'on', 'it', 'by', 'of', 'to', 'at', 'an', 'or', 'is', 'be', 'do', 'no', 'so', 'hi', 'ok', 'we', 'me', 'us', 'uk', 'ny', 'la', 'dr']);
    expect(FRAGMENTS).toEqual(['ers', 'ion', 'ions', 'ing', 'ely', 'ins', 'les', 'est', 'ness', 'ment', 'ism', 'ist', 'ive', 'ish', 'able', 'sion', 'ted']);
    expect([SHORT_OK.length, FRAGMENTS.length]).toEqual([30, 17]);
  });
  it('proauth, agrobid and filterd are weak with their full splits', () => {
    expect(splitGuard('proauth', 2142.8)).toEqual({ split: ['pro', 'au', 'th'], splitReal: false, weak: 'split_not_real' });
    expect(splitGuard('agrobid', 1499.5)).toEqual({ split: ['ag', 'rob', 'id'], splitReal: false, weak: 'split_not_real' });
    expect(splitGuard('filterd', 2599.5)).toEqual({ split: ['fi', 'lte', 'rd'], splitReal: false, weak: 'split_not_real' });
  });
  it('supplyfactory is real', () => {
    expect(splitGuard('supplyfactory', 3499)).toEqual({ split: ['supply', 'factory'], splitReal: true, weak: null });
  });
  it('skincrafters and complexation are weak; the real names stay real', () => {
    for (const n of ['skincrafters', 'complexation']) expect(splitGuard(n, 1000).weak, n).toBe('split_not_real');
    for (const n of ['getfestivals', 'dropshiptools', 'grandmasbook', 'truefarmer', 'absurdvision', 'maximumtravel']) expect(splitGuard(n, 1000), n).toMatchObject({ splitReal: true, weak: null });
  });
  it('no comp: splitReal and weak are null', () => {
    expect(splitGuard('proauth', null)).toEqual({ split: ['pro', 'au', 'th'], splitReal: null, weak: null });
    expect(splitGuard('xqzv', null)).toMatchObject({ splitReal: null, weak: null });
  });
  it('realSplit needs 2 or 3 parts that join to the label', () => {
    expect(realSplit(['supply'], 'supply')).toBe(false);
    expect(realSplit(['supply', 'factory'], 'supplyfactor')).toBe(false);
    expect(realSplit(['go', 'my', 'up', 'in'], 'gomyupin')).toBe(false);
    expect(realSplit(['my', 'shop'], 'myshop')).toBe(true);
  });
  it('a weak comp keeps every tieredComp field (the guard only adds fields)', () => {
    const s = rows([['procloud', 1000], ['prodata', 2000], ['proroute', 3000], ['cloudsoft', 1500], ['datajob', 2500], ['dropshiptools', 4000]]);
    const r = tieredComp('proauth', s);
    expect(r.comp).not.toBeNull();
    expect(splitGuard('proauth', r.comp).weak).toBe('split_not_real');
    expect(tieredComp('proauth', s)).toEqual(r);
  });
  it('no golden fixture name turns weak (187 names)', () => {
    let n = 0;
    for (const [gold, rs] of [[golden, sales], [golden2, sales2]] as const) for (const name of Object.keys(gold)) {
      n++;
      expect(splitGuard(name, tieredComp(name, rs).comp).weak, name).toBeNull();
    }
    expect(n).toBe(187);
  });
});
