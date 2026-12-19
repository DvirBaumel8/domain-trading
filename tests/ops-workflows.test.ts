// CR-ops-github-actions-monitors: the shape of the two monitor workflows, read as text (no YAML package).
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const health = readFileSync('.github/workflows/ops-health.yml', 'utf8');
const inventory = readFileSync('.github/workflows/ops-inventory.yml', 'utf8');
const drift = readFileSync('.github/workflows/live-drift.yml', 'utf8');
const block = (wf: string, key: string) => { const m = new RegExp(`^${key}:\\n((?:[ #].*\\n|\\n)*)`, 'm').exec(wf); return m ? m[1]! : ''; };
const crons = (wf: string) => [...wf.matchAll(/- cron: '([^']+)'/g)].map((m) => m[1]!);
/** Every `run:` script, one-line or block. */
const runs = (wf: string) => {
  const out: string[] = [];
  const lines = wf.split('\n');
  lines.forEach((l, i) => {
    const m = /^(\s*)(?:- )?run:\s*(.*)$/.exec(l);
    if (!m) return;
    if (m[2] !== '|' && m[2] !== '>') { out.push(m[2]!); return; }
    const body: string[] = [];
    for (const next of lines.slice(i + 1)) { if (next.trim() && next.search(/\S/) <= m[1]!.length) break; body.push(next); }
    out.push(body.join('\n'));
  });
  return out;
};

describe.each([['ops-health', health], ['ops-inventory', inventory], ['live-drift', drift]])('%s workflow', (name, wf) => {
  it('runs on a schedule and by hand', () => {
    expect(block(wf, 'on')).toMatch(/^ {2}schedule:\n {4}- cron: '/m);
    expect(block(wf, 'on')).toMatch(/^ {2}workflow_dispatch:\s*$/m);
  });
  it('has minimal permissions: contents read, nothing written', () => {
    const perms = block(wf, 'permissions');
    expect(perms).toMatch(/^ {2}contents: read/m);
    expect(perms).not.toMatch(/: write/);
    expect(wf).not.toMatch(/write-all|contents: write/);
    expect(wf.match(/^permissions:/gm)).toHaveLength(1);
  });
  it('no ${{ secrets.* }} anywhere, no ${{ }} expression inside a run script', () => {
    expect(wf).not.toMatch(/secrets\./);
    const scripts = runs(wf);
    expect(scripts.length).toBeGreaterThan(0);
    for (const s of scripts) expect(s).not.toContain('${{');
  });
  it('pushes, commits and posts nothing', () => {
    for (const s of runs(wf)) expect(s).not.toMatch(/git (push|commit)|gh (issue|pr|api)|curl|wget/);
    expect(wf).toMatch(/persist-credentials: false/);
  });
  it(`${name}: no cron at 23:xx or 00:xx UTC`, () => {
    for (const c of crons(wf)) {
      const hours = c.split(' ')[1]!;
      const list = hours.split(',').flatMap((h) => { const [a, b] = h.split('-').map(Number); return b === undefined ? [a!] : Array.from({ length: b - a! + 1 }, (_, k) => a! + k); });
      expect(list.every((h) => h >= 1 && h <= 22)).toBe(true);
    }
  });
});

describe('the schedules', () => {
  it('health: once a day', () => {
    expect(crons(health)).toEqual(['17 5 * * *']);
  });
  it('health: the API host comes from the repo variable OPS_API_BASE (empty = the default in the script), so the switch to the VM and back is one step', () => {
    expect(health).toContain('OPS_API_BASE: ${{ vars.OPS_API_BASE }}');
  });
  it('inventory: hourly after GoDaddy builds the files (15:50-22:50 UTC); the artifact kept 90 days, never committed', () => {
    expect(crons(inventory)).toEqual(['50 15-22 * * *']);
    expect(inventory).toMatch(/uses: actions\/upload-artifact@v\d+/);
    expect(inventory).toMatch(/retention-days: 90/);
    expect(block(inventory, 'permissions')).toMatch(/^ {2}actions: read/m);
    expect(inventory).toContain('GITHUB_TOKEN: ${{ github.token }}');
  });
});
