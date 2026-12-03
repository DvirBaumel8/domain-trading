// CR-143: npm run comps prints one JSON line per name, exit 0, and no line says "bid".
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
  it('CR-144: fangig and freefoodfacts are capped, with cap and capped, and no bid', () => {
    const out = execFileSync('npm', ['run', '--silent', 'comps', '--', '--sales', 'docs/requests/CR-144/comps-fixture2-sales.csv', 'fangig', 'freefoodfacts'], { encoding: 'utf8' });
    const lines = out.trim().split('\n');
    const p = lines.map((l) => JSON.parse(l) as { name: string; comp: number; cap: number; capped: boolean; oneSided: boolean });
    expect(p[0]).toMatchObject({ name: 'fangig', comp: 3500, cap: 3500, capped: true, oneSided: true });
    expect(p[1]).toMatchObject({ name: 'freefoodfacts', comp: 1700, cap: 1700, capped: true, oneSided: true });
    for (const l of lines) expect(l.toLowerCase()).not.toContain('bid');
  }, 30_000);
});
