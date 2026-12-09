// CR-143/144: npm run comps prints one JSON line per name, exit 0, and no line says "bid".
import { execFileSync } from 'node:child_process';
import { describe, expect, it } from 'vitest';

describe('npm run comps (CR-143)', () => {
  it('prints one JSON line per name and nothing about a bid', () => {
    const names = ['labcloud', 'scopelab', 'relaxgear', 'jobfather.com'];
    const out = execFileSync('npm', ['run', '--silent', 'comps', '--', '--sales', 'docs/requests/CR-143/comps-fixture-sales.csv', ...names], { encoding: 'utf8' });
    const lines = out.trim().split('\n');
    expect(lines).toHaveLength(names.length);
    const parsed = lines.map((l) => JSON.parse(l) as { name: string; comp: number | null; tier: number | null; oneSided: boolean; words: unknown[] });
    expect(parsed.map((p) => p.name)).toEqual(['labcloud', 'scopelab', 'relaxgear', 'jobfather']);
    expect(parsed[0]).toMatchObject({ comp: 2000, tier: 0 });
    expect(parsed[2]).toMatchObject({ comp: null, tier: null });
    for (const l of lines) expect(l.toLowerCase()).not.toContain('bid');
  }, 30_000);
  it('CR-144: fangig and freefoodfacts print their capped comps', () => {
    const out = execFileSync('npm', ['run', '--silent', 'comps', '--', '--sales', 'docs/requests/CR-144/comps-fixture2-sales.csv', 'fangig', 'freefoodfacts'], { encoding: 'utf8' });
    const lines = out.trim().split('\n');
    expect(lines.map((l) => JSON.parse(l))).toMatchObject([
      { name: 'fangig', comp: 3500, oneSided: true, capped: true, cap: 3500 },
      { name: 'freefoodfacts', comp: 1700, oneSided: true, capped: true, cap: 1700 },
    ]);
    for (const l of lines) expect(l.toLowerCase()).not.toContain('bid');
  }, 30_000);
  it('CR-dom-comps-split-guard: split, splitReal and weak follow words, in that order', () => {
    const out = execFileSync('npm', ['run', '--silent', 'comps', '--', '--sales', 'docs/requests/CR-143/comps-fixture-sales.csv', 'labcloud', 'relaxgear'], { encoding: 'utf8' });
    const lines = out.trim().split('\n');
    const [a, b] = lines.map((l) => JSON.parse(l) as Record<string, unknown>);
    expect(Object.keys(a!)).toEqual(['name', 'comp', 'tier', 'oneSided', 'cap', 'capped', 'words', 'split', 'splitReal', 'weak']);
    expect(a).toMatchObject({ comp: 2000, split: ['lab', 'cloud'], splitReal: true, weak: null });
    expect(b).toMatchObject({ comp: null, splitReal: null, weak: null });
    for (const l of lines) expect(l.toLowerCase()).not.toContain('bid');
  }, 30_000);
});
