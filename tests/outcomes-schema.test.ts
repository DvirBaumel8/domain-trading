// CR-OUTCOMES-P1: the outcome/1 schema and the job's refusals.
import { mkdirSync, mkdtempSync, readdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { checkRows } from '../src/outcomes/report.js';
import { runAndWrite, writeWeekly } from '../scripts/outcomes-write.js';
import { forbiddenShapes, problems, row } from '../src/outcomes/schema.js';

const ok = () => ({ ...row('2026-12-07', 'avc', 'visits', 'week', 12, 'stats') });
const bad = (over: Record<string, unknown>) => problems({ ...ok(), ...over });

describe('outcome/1 schema', () => {
  it('passes a good row, a ref row and a ratio', () => {
    expect(problems(ok())).toEqual([]);
    expect(problems(row('2026-12-07', 'x', 'likes', '48h', 7, 'x_api', 'x-12345678901'))).toEqual([]);
    expect(problems(row('2026-12-07', 'domains', 'rank_corr', 'week', -0.25, 'shadow_log'))).toEqual([]);
  });
  it('fails an extra field, a missing field, a wrong type, a negative, a non-finite and a fraction count', () => {
    expect(problems({ ...ok(), extra: 1 })).not.toEqual([]);
    const { value: _v, ...noValue } = ok();
    expect(problems(noValue)).not.toEqual([]);
    expect(bad({ value: '5' })).not.toEqual([]);
    expect(bad({ value: -1 })).not.toEqual([]);
    expect(bad({ value: Number.NaN })).not.toEqual([]);
    expect(bad({ value: Infinity })).not.toEqual([]);
    expect(bad({ value: 1.5 })).not.toEqual([]);
    expect(problems(row('2026-12-07', 'domains', 'rank_corr', 'week', 2, 'shadow_log'))).not.toEqual([]);
  });
  it('fails anything outside the allow-lists, a bad ref and a bad week', () => {
    expect(bad({ line: 'Acme Plumbing LLC' })).not.toEqual([]);
    expect(bad({ source: 'godaddy_closed' })).not.toEqual([]);
    expect(bad({ metric: 'email' })).not.toEqual([]);
    expect(bad({ window: '1h' })).not.toEqual([]);
    for (const ref of ['email-k3m9x2q7ab', 'x-test', 'x-deploy', 'x-1234', 'x-' + '1'.repeat(26), 'ghl_loc1234']) expect(bad({ ref })).not.toEqual([]);
    expect(bad({ week: '2026-12-08' })).not.toEqual([]); // not a Monday
    expect(bad({ week: '2026-13-07' })).not.toEqual([]);
    expect(bad({ week: 'December' })).not.toEqual([]);
  });
  it('the forbidden-shape scan names an email, ip, phone, order id, ghl id and token', () => {
    expect(forbiddenShapes('a@b.com')).toContain('email');
    expect(forbiddenShapes('10.0.0.1')).toContain('ip');
    expect(forbiddenShapes('5551234567')).toContain('phone');
    expect(forbiddenShapes('order_ab12cd34')).toContain('order id');
    expect(forbiddenShapes('ghl_loc1234')).toContain('ghl id');
    expect(forbiddenShapes('sk-abcdefghijkl')).toContain('token');
    expect(forbiddenShapes('outcome/1 2026-12-07 avc visits')).toEqual([]);
  });
});

describe('the job refuses', () => {
  it('writeWeekly refuses a path outside weekly/', () => {
    const d = mkdtempSync(join(tmpdir(), 'o-'));
    for (const n of ['../x.md', '../../etc.md', 'weekly/2026-12-07.md', '2026-12-07.txt', 'x.md']) expect(() => writeWeekly(d, n, 'a')).toThrow(/refused/);
    expect(readdirSync(d)).toEqual([]);
    writeWeekly(d, '2026-12-07.md', 'a');
    expect(readdirSync(join(d, 'weekly'))).toEqual(['2026-12-07.md']);
  });
  it('checkRows throws on a bad row without echoing its value', () => {
    expect(() => checkRows([{ ...ok(), line: 'person@example.com' } as never])).toThrow(/line is not allowed/);
    try { checkRows([{ ...ok(), line: 'person@example.com' } as never]); } catch (e) { expect((e as Error).message).not.toContain('person@'); }
  });
  it('a fraction in the stats is dropped by the mapper and the report is still written under weekly/ only', async () => {
    const d = mkdtempSync(join(tmpdir(), 'o-'));
    const root = mkdtempSync(join(tmpdir(), 'r-'));
    mkdirSync(join(root, 'docs/requests/outcomes'), { recursive: true });
    writeFileSync(join(root, 'docs/requests/outcomes/x-manual.csv'), 'post_id,window,impressions\n11111111,48h,5\n');
    writeFileSync(join(root, 'docs/requests/outcomes/x-posts.csv'), 'post_id,posted_at\n11111111,2026-12-10T12:00:00Z\n');
    const fetchFn = (async () => new Response(JSON.stringify({ rows: [{ source: 'site', page_views: 1.5 }] }), { status: 200 })) as typeof fetch;
    const out = await runAndWrite({ env: { AVC_STATS_URL: 'https://stats.example', AVC_STATS_TOKEN: 'tok' }, outDir: d, repoRoot: root, now: Date.parse('2026-12-14T06:40:00Z'), fetchFn });
    expect(out.join()).toContain('report weekly/'); // a fraction is dropped by the mapper, so the rows stay valid
    expect(readdirSync(join(d, 'weekly')).sort()).toEqual(['2026-12-07.jsonl', '2026-12-07.md']);
  });
});
