// Retention of the data branches: dated files older than N days go, undated files and the newest M never.
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { prune } from '../tools/prune_dated.mjs';

const days = (from: string, n: number) => Array.from({ length: n }, (_, i) => new Date(Date.parse(from) + i * 86_400_000).toISOString().slice(0, 10));

describe('prune', () => {
  it('deletes only dated files older than the cutoff', () => {
    const names = days('2026-09-01', 120).map((d) => `${d}.jsonl`); // 09-01 .. 12-29
    const gone = prune(names, '2026-12-13', 90, 0);
    expect(gone[0]).toBe('2026-09-01.jsonl');
    expect(gone.at(-1)).toBe('2026-09-13.jsonl'); // 12-13 minus 90 days = 09-14: that day stays
    expect(gone).toHaveLength(13);
  });
  it('never deletes an undated or malformed name', () => {
    const names = ['DEPLOYS.md', 'README.md', '.gitkeep', '2026-13-45.json', '20260101.json', 'x-2026-01-01.json', '2026-01-01', '2026-01-01.jsonl'];
    expect(prune(names, '2026-12-13', 90, 0)).toEqual(['2026-01-01.jsonl']);
  });
  it('never deletes the newest N dated files, even when all are old', () => {
    const names = ['2025-01-01.json', '2025-01-02.json', '2025-01-03.json', 'a.txt'];
    expect(prune(names, '2026-12-13', 90, 2)).toEqual(['2025-01-01.json']);
    expect(prune(names, '2026-12-13', 90, 3)).toEqual([]);
    expect(prune(names, '2026-12-13', 90, 99)).toEqual([]);
  });
  it('keeps future-dated files and a day exactly on the cutoff', () => {
    expect(prune(['2026-09-14.json', '2026-09-13.json', '2027-01-01.json'], '2026-12-13', 90, 0)).toEqual(['2026-09-13.json']);
  });
  it('rejects bad arguments', () => {
    expect(() => prune([], '2026-12-13', 0, 0)).toThrow();
    expect(() => prune([], 'yesterday', 90, 0)).toThrow();
    expect(() => prune([], '2026-12-13', 90, -1)).toThrow();
  });
});

describe('prune_dated CLI', () => {
  it('deletes the old files of the given dirs, skips a missing dir, leaves the rest', () => {
    const root = mkdtempSync(join(tmpdir(), 'prune-'));
    try {
      mkdirSync(join(root, 'shadow'));
      for (const f of ['2026-01-01.jsonl', '2026-12-12.jsonl', 'note.md']) writeFileSync(join(root, 'shadow', f), 'x');
      const out = execFileSync('node', ['tools/prune_dated.mjs', '--days', '90', '--keep-newest', '1', '--today', '2026-12-13', join(root, 'shadow'), join(root, 'nope')], { encoding: 'utf8' });
      expect(readdirSync(join(root, 'shadow')).sort()).toEqual(['2026-12-12.jsonl', 'note.md']);
      expect(out).toContain('1 deleted');
      expect(out).toContain('skipped');
      expect(existsSync(join(root, 'shadow', 'note.md'))).toBe(true);
    } finally { rmSync(root, { recursive: true, force: true }); }
  });
  it('the usage and outcomes jobs run it with their windows before the commit; shadow-log is not pruned (all-time totals)', () => {
    expect(readFileSync('.github/workflows/prefilter.yml', 'utf8')).not.toContain('prune_dated');
    const use = readFileSync('.github/workflows/apify-usage.yml', 'utf8');
    expect(use).toMatch(/prune_dated\.mjs"? --days 90 --keep-newest 30 usage/);
    expect(use.indexOf('prune_dated.mjs')).toBeLessThan(use.indexOf('git add usage'));
    const out = readFileSync('ci/outcomes-weekly.yml', 'utf8');
    expect(out).toMatch(/prune_dated\.mjs"? --days 365 --keep-newest 8 weekly/);
    expect(out.indexOf('prune_dated.mjs')).toBeLessThan(out.indexOf('git add weekly'));
  });
});
