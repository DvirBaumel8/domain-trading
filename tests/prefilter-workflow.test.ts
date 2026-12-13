// CR-142: the prefilter workflow asks 40 names on the schedule and on a dispatch with no input; a dispatch can set history_max_names.
import { readdirSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const wf = readFileSync('.github/workflows/prefilter.yml', 'utf8');

describe('prefilter workflow (CR-142)', () => {
  it('has a history_max_names dispatch input with default 40', () => {
    const inputs = wf.slice(wf.indexOf('workflow_dispatch:'), wf.indexOf('concurrency:'));
    expect(inputs).toMatch(/inputs:\s*\n\s+history_max_names:/);
    expect(inputs).toMatch(/default:\s*40\b/);
    expect(inputs).toMatch(/required:\s*false/);
  });
  it('the Run the pre-filter step sets HISTORY_MAX_NAMES from the input with fallback 40', () => {
    const step = wf.slice(wf.indexOf('- name: Run the pre-filter'), wf.indexOf('- name: Push the shadow log'));
    expect(step).toContain('HISTORY_MAX_NAMES: ${{ github.event.inputs.history_max_names || 40 }}');
    expect(step).toContain('GOOGLE_WEB_RISK_API_KEY: ${{ secrets.GOOGLE_WEB_RISK_API_KEY }}');
  });
  it('no other place sets HISTORY_MAX_NAMES', () => {
    const all = readdirSync('.github/workflows').map((f) => readFileSync(`.github/workflows/${f}`, 'utf8'));
    expect(all.join('\n').match(/HISTORY_MAX_NAMES:/g)).toHaveLength(1);
  });
});

// CR-domain-prefilter-and-comps-path: delayed scheduled starts land after the files are built; a missed day turns red.
describe('prefilter workflow schedule and deadline (CR-domain-prefilter-and-comps-path)', () => {
  const crons = [...wf.matchAll(/- cron: '([^']+)'/g)].map((m) => m[1]);
  it('one hourly cron, 05:25-21:25 UTC: past 15:25 UTC, no tick at 22:xx-00:xx or after midnight', () => {
    expect(crons).toEqual(['25 5-21 * * *']);
    const [min, hours] = crons[0]!.split(' ');
    const [from, to] = hours!.split('-').map(Number);
    expect(min).toBe('25');
    expect(from).toBe(5);
    expect(to).toBeGreaterThan(15);
    expect(to).toBeLessThanOrEqual(21);
  });
  it('the manual backup stays, permissions are unchanged, and the job pushes only to shadow-log', () => {
    expect(wf).toMatch(/\n  workflow_dispatch:\n/);
    expect(wf).toMatch(/permissions:\n  contents: write # only for the push to shadow-log below\n\njobs:/);
    expect(wf.match(/permissions:/g)).toHaveLength(1);
    expect(wf).not.toMatch(/refs\/heads\/main|push[^\n]*\bmain\b/);
    expect(wf.match(/ push -q /g)).toHaveLength(1);
    expect(wf).toContain('HEAD:refs/heads/shadow-log');
  });
  it('the deadline check is the last step, after the push', () => {
    const push = wf.indexOf('- name: Push the shadow log');
    const check = wf.indexOf('- name: Deadline check');
    expect(push).toBeGreaterThan(-1);
    expect(check).toBeGreaterThan(push);
    expect(wf.slice(check)).toContain('npm run -s prefilter-deadline -- ../shadow-log');
    expect(wf.slice(check + 1)).not.toContain('- name:');
  });
});
