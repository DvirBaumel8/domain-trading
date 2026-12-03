// CR-143: npm run comps on the fixture.
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

describe('npm run comps', () => {
  it('prints one JSON line per name, exit 0, no "bid"', () => {
    const golden = JSON.parse(readFileSync('docs/requests/CR-143/comps-fixture-golden.json', 'utf8')) as Record<string, { comp: number | null; tier: number | null }>;
    const names = Object.keys(golden);
    const out = execFileSync('npm', ['run', '--silent', 'comps', '--', '--sales', 'docs/requests/CR-143/comps-fixture-sales.csv', ...names], { encoding: 'utf8' });
    const lines = out.trim().split('\n');
    expect(lines).toHaveLength(names.length);
    lines.forEach((l, i) => {
      const j = JSON.parse(l) as { name: string; comp: number | null; tier: number | null };
      expect(j.name).toBe(names[i]);
      expect(j.tier).toBe(golden[j.name]!.tier);
      expect(l.toLowerCase()).not.toContain('bid');
    });
  }, 60_000);
});
