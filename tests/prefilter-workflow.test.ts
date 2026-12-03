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
  it('the cron is unchanged and no other place sets HISTORY_MAX_NAMES', () => {
    expect(wf).toContain("- cron: '25 5-15 * * *'");
    const all = readdirSync('.github/workflows').map((f) => readFileSync(`.github/workflows/${f}`, 'utf8'));
    expect(all.join('\n').match(/HISTORY_MAX_NAMES:/g)).toHaveLength(1);
  });
});
