// CR-OUTCOMES-P1 part A: /api/stats mapping, refs, unreachable.
import { readFileSync } from 'node:fs';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { mswServer } from './setup/network.js';
import { lineFor, mapStats, readStats } from '../src/outcomes/avc.js';
import { problems } from '../src/outcomes/schema.js';

const stats = JSON.parse(readFileSync('tests/fixtures/outcomes/stats.json', 'utf8'));
const WEEK = '2026-12-07';
const val = (rows: ReturnType<typeof mapStats>, line: string, metric: string, ref: string | null = null) => rows.find((r) => r.line === line && r.metric === metric && r.ref === ref)?.value;

describe('part A', () => {
  it('maps the four fields, sums by prefix, keeps only x-<id> as a ref', () => {
    const rows = mapStats(stats, WEEK);
    expect(val(rows, 'x', 'visits', 'x-11111111')).toBe(40); // page_views, never page_views_raw (900)
    expect(val(rows, 'x', 'free_checks', 'x-11111111')).toBe(6);
    expect(val(rows, 'x', 'checkout_clicks', 'x-11111111')).toBe(2);
    expect(val(rows, 'x', 'paid_orders', 'x-11111111')).toBe(1);
    expect(val(rows, 'avc', 'visits')).toBe(20); // email-... and dir-...
    expect(val(rows, 'ghl', 'visits')).toBe(20);
    expect(val(rows, 'apify', 'visits')).toBe(5);
    expect(val(rows, 'other', 'visits')).toBe(3);
    expect(rows.every((r) => problems(r).length === 0)).toBe(true);
  });
  it('never lets internal, all, origins or page_views_raw reach a row, and never writes an email- source', () => {
    const text = JSON.stringify(mapStats(stats, WEEK));
    for (const s of ['777', '999', '555', '900', 'evil', 'email-k3m9x2q7ab', 'k3m9x2q7ab', 'dir-abc', 'ghl-install', 'reddit']) expect(text).not.toContain(s);
    const onlyInternal = mapStats({ internal: { page_views: 5 }, all: { page_views: 5 }, origins: [{ page_views: 5 }] }, WEEK);
    expect(onlyInternal).toEqual([]);
  });
  it('uses totals only when rows are missing', () => {
    expect(val(mapStats({ totals: { page_views: 9 }, all: { page_views: 99 } }, WEEK), 'avc', 'visits')).toBe(9);
  });
  it('lineFor: x-test and x-deploy are never refs', () => {
    expect(lineFor('x-test')).toEqual({ line: 'other', ref: null });
    expect(lineFor('x-deploy').ref).toBeNull();
  });
  it('one GET with from, to, group and the bearer; rows come back', async () => {
    let seen: { url: URL; auth: string | null } | null = null;
    mswServer.use(http.get('https://stats.example/api/stats', ({ request }) => { seen = { url: new URL(request.url), auth: request.headers.get('authorization') }; return HttpResponse.json(stats); }));
    const r = await readStats('https://stats.example/', 'fake-token-123', WEEK);
    expect(r.ok).toBe(true);
    expect(seen!.url.search).toBe('?from=2026-12-07&to=2026-12-13&group=source');
    expect(seen!.auth).toBe('Bearer fake-token-123');
  });
  it('404, a network error and a timeout give one unreachable line without the URL or token', async () => {
    mswServer.use(http.get('https://stats.example/api/stats', () => new HttpResponse(null, { status: 404 })));
    expect(await readStats('https://stats.example', 'fake-token-123', WEEK)).toEqual({ ok: false, line: 'stats unreachable' });
    mswServer.use(http.get('https://stats.example/api/stats', () => HttpResponse.error()));
    expect(await readStats('https://stats.example', 'fake-token-123', WEEK)).toEqual({ ok: false, line: 'stats unreachable' });
    const timeout = (async () => { throw new DOMException('t', 'TimeoutError'); }) as typeof fetch;
    expect(await readStats('https://stats.example', 'fake-token-123', WEEK, timeout)).toEqual({ ok: false, line: 'stats unreachable' });
  });
  it('without a url or token there is no call', async () => {
    expect((await readStats(undefined, 'x', WEEK)).ok).toBe(false);
    expect((await readStats('https://stats.example', undefined, WEEK)).ok).toBe(false);
  });
});
