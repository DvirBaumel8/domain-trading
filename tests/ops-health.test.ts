// CR-ops-github-actions-monitors: the daily health ping against a fake local HTTP server (127.0.0.1 only; MSW lets loopback through).
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { http, passthrough } from 'msw';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { checkApi, checkAvc, report, type Tries } from '../scripts/ops-health.js';
import { mswServer } from './setup/network.js';

const FAST: Tries = { budgetMs: 2_000, tryMs: 150, backoffMs: [1] };
const noSleep = async () => {};

type Reply = { status: number; body?: unknown } | 'hang';
let server: Server;
let base: string;
let replies: Reply[];
let seen: string[];

beforeEach(async () => {
  mswServer.use(http.all(/^http:\/\/127\.0\.0\.1:\d+\//, () => passthrough()));
  replies = [];
  seen = [];
  server = createServer((req, res) => {
    seen.push(req.url ?? '');
    const r = replies.length > 1 ? replies.shift()! : replies[0]!;
    if (r === 'hang') return; // never answers
    res.writeHead(r.status, { 'content-type': 'application/json' });
    res.end(r.body === undefined ? '' : JSON.stringify(r.body));
  });
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok));
  base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
});
afterEach(async () => {
  server.closeAllConnections();
  await new Promise<void>((ok) => server.close(() => ok()));
});

describe('API health (/health/ping)', () => {
  it('200 with status ok passes and records version, commit and the response time', async () => {
    replies = [{ status: 200, body: { status: 'ok', version: '7.10.0', commit: 'abc1234' } }];
    const r = await checkApi(base, fetch, FAST, noSleep);
    expect(r.ok).toBe(true);
    expect(seen).toEqual(['/health/ping']);
    expect(r.lines[0]).toMatch(/^PASS .*status ok, version 7\.10\.0, commit abc1234, response \d+ ms, tries 1$/);
  });
  it('a waking server (502, then hang, then 200) passes after retries', async () => {
    replies = [{ status: 502, body: 'x' }, 'hang', { status: 200, body: { status: 'ok', version: '1', commit: 'c' } }];
    const r = await checkApi(base, fetch, FAST, noSleep);
    expect(r.ok).toBe(true);
    expect(r.tries).toBe(3);
  });
  it('non-200 every time fails', async () => {
    replies = [{ status: 503, body: { status: 'ok' } }];
    const r = await checkApi(base, fetch, { ...FAST, budgetMs: 300 }, noSleep);
    expect(r.ok).toBe(false);
    expect(r.tries).toBeGreaterThan(1);
    expect(r.lines[0]).toMatch(/^FAIL .*HTTP 503/);
  });
  it('no answer within the tries fails as a timeout', async () => {
    replies = ['hang'];
    const r = await checkApi(base, fetch, { budgetMs: 400, tryMs: 100, backoffMs: [1] }, noSleep);
    expect(r.ok).toBe(false);
    expect(r.lines[0]).toMatch(/no answer within/);
  });
  it('200 with status not ok fails', async () => {
    replies = [{ status: 200, body: { status: 'degraded' } }];
    const r = await checkApi(base, fetch, { ...FAST, budgetMs: 300 }, noSleep);
    expect(r.ok).toBe(false);
    expect(r.lines[0]).toMatch(/status is "degraded", not "ok"/);
  });
  it('a closed port fails as a network error', async () => {
    const r = await checkApi('http://127.0.0.1:1', fetch, { ...FAST, budgetMs: 300 }, noSleep);
    expect(r.ok).toBe(false);
    expect(r.lines[0]).toMatch(/network error/);
  });
  it('report: exit 0 on pass, 1 on fail, lines appended to the summary file', async () => {
    const summary = join(mkdtempSync(join(tmpdir(), 'ops-')), 'summary.md');
    expect(report('API health', { ok: true, url: 'u', tries: 1, ms: 5, lines: ['PASS u'] }, summary)).toBe(0);
    expect(report('API health', { ok: false, url: 'u', tries: 2, ms: null, lines: ['FAIL u'] }, summary)).toBe(1);
    expect(readFileSync(summary, 'utf8')).toMatch(/- PASS u[\s\S]*- FAIL u/);
  });
});

describe('AVC health (/health)', () => {
  it('200 with "ok": true passes', async () => {
    replies = [{ status: 200, body: { ok: true } }];
    const r = await checkAvc(base, fetch, FAST, noSleep);
    expect(r.ok).toBe(true);
    expect(seen).toEqual(['/health']);
  });
  it('"ok": false, a string "true", or non-200 fails', async () => {
    for (const reply of [{ status: 200, body: { ok: false } }, { status: 200, body: { ok: 'true' } }, { status: 500, body: { ok: true } }]) {
      replies = [reply];
      expect((await checkAvc(base, fetch, { ...FAST, budgetMs: 200 }, noSleep)).ok).toBe(false);
    }
  });
});
