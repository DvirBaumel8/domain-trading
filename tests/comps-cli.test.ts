// CR-143/144: npm run comps prints one JSON line per name, exit 0, and no line says "bid".
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterAll, describe, expect, it } from 'vitest';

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

// CR-domain-prefilter-and-comps-path: one default sales path, COMPS_SALES for tests, --sales overrides; a bad file fails loudly.
describe('npm run comps sales file (CR-domain-prefilter-and-comps-path)', () => {
  const DEFAULT = '/workspace/company/domain-data/sales/sales-graded.r2-wc.csv';
  const FIXTURE = 'docs/requests/CR-143/comps-fixture-sales.csv';
  const tmp = mkdtempSync(join(tmpdir(), 'comps-'));
  afterAll(() => rmSync(tmp, { recursive: true, force: true }));
  const run = (args: string[], env: Record<string, string | undefined> = {}) => {
    const e = { ...process.env, ...env };
    for (const [k, v] of Object.entries(env)) if (v === undefined) delete e[k];
    return spawnSync('npm', ['run', '--silent', 'comps', '--', ...args], { encoding: 'utf8', env: e });
  };
  const file = (name: string, text: string) => { const p = join(tmp, name); writeFileSync(p, text); return p; };

  it('the script names the box path once and no other default', () => {
    const script = readFileSync('scripts/comps.ts', 'utf8');
    expect(script).toContain(`'${DEFAULT}'`);
    expect(script).not.toMatch(/workspace\/domain-trading/);
  });
  it('without --sales it reads COMPS_SALES, with the same output as --sales', () => {
    const viaEnv = run(['labcloud', 'fangig'], { COMPS_SALES: FIXTURE });
    const viaArg = run(['--sales', FIXTURE, 'labcloud', 'fangig'], { COMPS_SALES: undefined });
    expect(viaEnv.status).toBe(0);
    expect(viaEnv.stdout).toBe(viaArg.stdout);
    expect(viaEnv.stdout.trim().split('\n')).toHaveLength(2);
  }, 30_000);
  it('--sales overrides COMPS_SALES', () => {
    const r = run(['--sales', FIXTURE, 'labcloud'], { COMPS_SALES: join(tmp, 'nope.csv') });
    expect(r.status).toBe(0);
    expect(JSON.parse(r.stdout)).toMatchObject({ name: 'labcloud', comp: 2000 });
  }, 30_000);
  it.skipIf(existsSync(DEFAULT))('without --sales and COMPS_SALES it reads the default path (missing here: exit 1 naming it)', () => {
    const r = run(['labcloud'], { COMPS_SALES: undefined });
    expect(r.status).not.toBe(0);
    expect(r.stderr).toContain(DEFAULT);
    expect(r.stdout).toBe('');
  }, 30_000);
  it('a missing file: exit 1, a clear message, nothing printed', () => {
    const r = run(['--sales', join(tmp, 'missing.csv'), 'labcloud']);
    expect(r.status).toBe(1);
    expect(r.stderr).toMatch(/cannot read the sales file .*missing\.csv \(ENOENT\)/);
    expect(r.stdout).toBe('');
  }, 30_000);
  it('an unreadable file (a folder): exit 1', () => {
    const r = run(['--sales', tmp, 'labcloud']);
    expect(r.status).toBe(1);
    expect(r.stderr).toMatch(/cannot read the sales file/);
    expect(r.stdout).toBe('');
  }, 30_000);
  it('wrong columns: exit 1 naming them, never a day of comp null', () => {
    const r = run(['--sales', file('wrong.csv', 'name,price,date\nlabcloud.com,2000,2025-01-01\n'), 'labcloud']);
    expect(r.status).toBe(1);
    expect(r.stderr).toContain('lacks the column(s) domain, price_usd, sale_date');
    expect(r.stdout).toBe('');
  }, 30_000);
  it('an empty file, a header only, or no usable row: exit 1', () => {
    for (const text of ['', 'domain,price_usd,sale_date\n', 'domain,price_usd,sale_date\nlab-cloud.net,0,2020-01-01\n']) {
      const r = run(['--sales', file('few.csv', text), 'labcloud']);
      expect(r.status, JSON.stringify(text)).toBe(1);
      expect(r.stdout).toBe('');
    }
    expect(run(['--sales', file('head.csv', 'domain,price_usd,sale_date\n'), 'labcloud']).stderr).toContain('0 usable sales rows');
  }, 60_000);
});
