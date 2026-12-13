// CR-OUTCOMES-P1 part B.
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { scoreClose, scoreCloseRows, spearman, type CloseIn, type ShadowIn } from '../src/outcomes/score-close.js';

const mk = (n: number, price: (i: number) => number, finalFrom = 0) => {
  const shadow: ShadowIn[] = [], closes: CloseIn[] = [];
  for (let i = 0; i < n; i++) {
    const base = { domain: `name${i}.com`, source: 'auction', logged_at: '2026-12-08T10:00:00Z' };
    shadow.push({ ...base, score: i + 1 });
    closes.push({ ...base, last_price_cents: price(i), final: i >= finalFrom });
  }
  return { shadow, closes };
};

describe('part B', () => {
  it('spearman: perfect, reversed, ties', () => {
    expect(spearman([1, 2, 3, 4], [10, 20, 30, 40])).toBeCloseTo(1);
    expect(spearman([1, 2, 3, 4], [40, 30, 20, 10])).toBeCloseTo(-1);
    expect(spearman([1, 2, 3, 4], [5, 5, 5, 5])).toBeNull();
    expect(spearman([1, 2, 3], [1, 1, 2])).toBeCloseTo(0.8660254, 6);
  });
  it('40 names, price rising with score: corr 1, top bucket (4 names) all above the median', () => {
    const { shadow, closes } = mk(40, (i) => 1000 + i * 100);
    const s = scoreClose(shadow, closes);
    expect(s).toMatchObject({ ranked: 40, closed: 40, noClose: 0, tooFew: false, topHit: 1 });
    expect(s.corr).toBeCloseTo(1);
  });
  it('reversed prices: corr -1, top bucket hit 0', () => {
    const { shadow, closes } = mk(40, (i) => 5000 - i * 100);
    const s = scoreClose(shadow, closes);
    expect(s.corr).toBeCloseTo(-1);
    expect(s.topHit).toBe(0);
  });
  it('final:false rows count as no close yet', () => {
    const { shadow, closes } = mk(40, (i) => 1000 + i, 10);
    const s = scoreClose(shadow, closes);
    expect(s).toMatchObject({ ranked: 40, closed: 30, noClose: 10, tooFew: false });
  });
  it('the join needs domain, source and the logged_at day', () => {
    const { shadow, closes } = mk(40, (i) => 1000 + i);
    const other = closes.map((c, i) => (i < 5 ? { ...c, source: 'closeout' } : i < 10 ? { ...c, logged_at: '2026-12-09T10:00:00Z' } : c));
    expect(scoreClose(shadow, other).closed).toBe(30);
  });
  it('fewer than 30 pairs: too few, no ratio rows', () => {
    const { shadow, closes } = mk(29, (i) => 1000 + i);
    const s = scoreClose(shadow, closes);
    expect(s).toMatchObject({ tooFew: true, corr: null, topHit: null, closed: 29 });
    expect(scoreCloseRows('2026-12-07', s).map((r) => r.metric)).toEqual(['names_ranked', 'names_closed', 'no_close_yet']);
  });
  it('reads data/score-v1 for nothing: the bytes are unchanged after the code ran', () => {
    const hash = (d: string): string => {
      const h = createHash('sha256');
      for (const f of readdirSync(d, { recursive: true, withFileTypes: false }).map(String).sort()) { const p = join(d, f); if (statSync(p).isFile()) h.update(f).update(readFileSync(p)); }
      return h.digest('hex');
    };
    const before = hash('data/score-v1');
    const { shadow, closes } = mk(40, (i) => 1000 + i);
    scoreClose(shadow, closes);
    expect(hash('data/score-v1')).toBe(before);
    expect(readFileSync('src/outcomes/score-close.ts', 'utf8')).not.toMatch(/node:fs/); // the pure part touches no file
    for (const f of readdirSync('src/outcomes')) expect(readFileSync(join('src/outcomes', f), 'utf8')).not.toMatch(/import[^\n]*score-v1|readFileSync\([^)]*score-v1/);
  });
});
