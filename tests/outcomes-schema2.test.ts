// CR-OUTCOMES-P2 Part A: the outcome/2 row, its Python twin and the shared conformance fixture.
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { row } from '../src/outcomes/schema.js';
import { problems2, problemsAny, SCHEMA2 } from '../src/outcomes/schema2.js';

const FIXTURE = 'tests/fixtures/outcomes/conformance.json';
const cases = (JSON.parse(readFileSync(FIXTURE, 'utf8')) as { cases: { name: string; ok: boolean; row: unknown }[] }).cases;

describe('outcome/2 conformance', () => {
  it('has 60 or more rows, good and bad', () => {
    expect(cases.length).toBeGreaterThanOrEqual(60);
    expect(cases.some((c) => c.ok)).toBe(true);
    expect(cases.some((c) => !c.ok)).toBe(true);
  });
  it.each(cases.map((c) => [c.name, c] as const))('TS verdict: %s', (_n, c) => {
    expect(problems2(c.row).length === 0).toBe(c.ok);
  });
  it('the Python twin gives the same verdict on every row', () => {
    const out = execFileSync('python3', ['-I', 'shared/outcomes_rows.py', FIXTURE], { encoding: 'utf8' });
    const py = JSON.parse(out) as boolean[];
    expect(py).toEqual(cases.map((c) => problems2(c.row).length === 0));
  });
  it('a problem message never repeats the bad value', () => {
    const p = problems2({ schema: SCHEMA2, week: '2026-12-07', line: 'avc', metric: 'qa_holds', window: 'week', value: 1, source: 'stats', dim: 'person@example.com' });
    expect(p.length).toBeGreaterThan(0);
    expect(p.join(' ')).not.toContain('person@');
  });
});

describe('outcome/1 rows stay valid', () => {
  it('problemsAny sends outcome/1 to its own check and outcome/2 to the new one', () => {
    expect(problemsAny(row('2026-12-07', 'avc', 'visits', 'week', 12, 'stats'))).toEqual([]);
    expect(problemsAny(row('2026-12-07', 'domains', 'names_closed', 'week', 3, 'shadow_log'))).toEqual([]);
    expect(problemsAny({ ...row('2026-12-07', 'other', 'visits', 'week', 1, 'stats'), schema: SCHEMA2 })).not.toEqual([]); // 'other' is an outcome/1 line only
    expect(problemsAny({ ...row('2026-12-07', 'avc', 'visits', 'week', 12, 'stats'), schema: SCHEMA2 })).toEqual([]);
  });
});
