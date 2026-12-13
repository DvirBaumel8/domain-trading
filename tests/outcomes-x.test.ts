// CR-OUTCOMES-P1 part C.
import { readFileSync } from 'node:fs';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { mswServer } from './setup/network.js';
import { dueWindow, parseManual, parsePosts, readX, X_HOST } from '../src/outcomes/x.js';

const F = 'tests/fixtures/outcomes/';
const posts = readFileSync(`${F}x-posts.csv`, 'utf8');
const manual = readFileSync(`${F}x-manual.csv`, 'utf8');
const api = JSON.parse(readFileSync(`${F}x-api.json`, 'utf8'));
const NOW = Date.parse('2026-12-14T06:40:00Z');
const run = (token: string | undefined) => readX({ token, postsCsv: posts, manualCsv: manual, week: '2026-12-07', now: NOW });
const hits: string[] = [];

describe('part C', () => {
  it('CSV parsing reports and skips bad rows', () => {
    const p = parsePosts(posts);
    expect(p.posts.map((x) => x.id)).toEqual(['11111111', '22222222']);
    expect(p.bad).toEqual(['x-posts.csv line 4 skipped']);
    const m = parseManual(manual, '2026-12-07');
    expect(m.rows).toHaveLength(10);
    expect(m.bad).toEqual(['x-manual.csv line 4 skipped']);
  });
  it('windows: 48h from 2 days, 7d from 7 days, none after 14', () => {
    expect(dueWindow(NOW - 86_400_000, NOW)).toBeNull();
    expect(dueWindow(NOW - 3 * 86_400_000, NOW)).toBe('48h');
    expect(dueWindow(NOW - 8 * 86_400_000, NOW)).toBe('7d');
    expect(dueWindow(NOW - 15 * 86_400_000, NOW)).toBeNull();
  });
  it('no token, no call: manual rows only (an unhandled request would fail the test)', async () => {
    const r = await run(undefined);
    expect(r.xSource).toBe('manual');
    expect(r.rows.every((x) => x.source === 'x_manual')).toBe(true);
    expect(r.rows.some((x) => x.ref === 'x-22222222' && x.window === '7d' && x.metric === 'clicks' && x.value === 18)).toBe(true);
  });
  it('a canned API answer gives x_api rows, the CSV adds only what the API lacks (clicks)', async () => {
    hits.length = 0;
    mswServer.use(http.get('https://api.x.com/2/tweets', ({ request }) => { hits.push(request.headers.get('authorization') ?? ''); return HttpResponse.json(api); }));
    const r = await run('fake-x-token');
    expect(r.xSource).toBe('api');
    expect(hits).toEqual(['Bearer fake-x-token']);
    const api1 = r.rows.filter((x) => x.source === 'x_api' && x.ref === 'x-11111111');
    expect(api1.map((x) => [x.metric, x.window, x.value])).toContainEqual(['impressions', '48h', 1200]);
    expect(r.rows.filter((x) => x.source === 'x_manual').map((x) => x.metric)).toEqual(['clicks', 'clicks']);
  });
  it.each([401, 402, 403, 429, 500])('status %i gives manual with exactly one request, no retry', async (status) => {
    let n = 0;
    mswServer.use(http.get('https://api.x.com/2/tweets', () => { n++; return new HttpResponse(null, { status }); }));
    const r = await run('fake-x-token');
    expect(r.xSource).toBe('manual');
    expect(n).toBe(1);
    expect(r.rows.length).toBeGreaterThan(0);
  });
  it('a network error is manual, one request', async () => {
    let n = 0;
    mswServer.use(http.get('https://api.x.com/2/tweets', () => { n++; return HttpResponse.error(); }));
    expect((await run('fake-x-token')).xSource).toBe('manual');
    expect(n).toBe(1);
  });
  it('the only host in x.ts is the one constant', () => {
    expect(X_HOST).toBe('api.x.com');
    const src = readFileSync('src/outcomes/x.ts', 'utf8');
    expect(src.match(/https?:\/\/[^\s'"`/$]+/g) ?? []).toEqual([]);
    expect(src.match(/[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|io|co|app|dev|ai)\b/gi)?.filter((h, i, a) => a.indexOf(h) === i)).toEqual(['api.x.com']);
    expect(src.match(/https:\/\/\$\{X_HOST\}/g)).toHaveLength(1);
  });
});
