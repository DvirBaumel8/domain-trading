// CR-ops-github-actions-monitors: the daily health ping against a fake local HTTP server (127.0.0.1 only; MSW lets loopback through).
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { http, passthrough } from 'msw';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { checkApi, checkAvc, checkDomains, checkGhl, checkLetters, expiryAlert, namesToWatch, report, type Tries } from '../scripts/ops-health.js';
import { mswServer } from './setup/network.js';

const FAST: Tries = { budgetMs: 2_000, tryMs: 150, backoffMs: [1] };
/** For a server that answers at once: a slow machine must not turn the one try into two. */
const STEADY: Tries = { ...FAST, tryMs: 1_500 };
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
    const r = await checkApi(base, fetch, STEADY, noSleep);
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
    const r = await checkAvc(base, fetch, STEADY, noSleep);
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

describe('GHL App 1 health (/health)', () => {
  it('200 with "ok": true passes; "ok": false fails', async () => {
    replies = [{ status: 200, body: { ok: true, version: '1.0.0' } }];
    expect((await checkGhl(base, fetch, STEADY, noSleep)).ok).toBe(true);
    expect(seen).toEqual(['/health']);
    replies = [{ status: 200, body: { ok: false } }];
    expect((await checkGhl(base, fetch, { ...FAST, budgetMs: 200 }, noSleep)).ok).toBe(false);
  });
});

describe('Letter Heron (/health)', () => {
  it('passes only when nothing waits for a person', async () => {
    replies = [{ status: 200, body: { ok: true, attention: {} } }];
    expect((await checkLetters(base, fetch, STEADY, noSleep)).ok).toBe(true);
    replies = [{ status: 200, body: { ok: true, attention: { order_needs_a_person: 1798650000 } } }];
    const r = await checkLetters(base, fetch, STEADY, noSleep);
    expect(r.ok).toBe(false);
    expect(r.lines[0]).toContain('order_needs_a_person');
    replies = [{ status: 200, body: { ok: true } }];
    expect((await checkLetters(base, fetch, STEADY, noSleep)).ok).toBe(false);
  });
});

describe('domains (RDAP, DNS, expiry)', () => {
  const rdap = (registrar: string, expiry: string) => ({
    entities: [{ roles: ['registrar'], vcardArray: ['vcard', [['version', {}, 'text', '4.0'], ['fn', {}, 'text', registrar]]] }],
    events: [{ eventAction: 'registration', eventDate: '2025-10-04T00:00:00Z' }, { eventAction: 'expiration', eventDate: `${expiry}T12:00:00Z` }],
  });
  const ns = (...hosts: string[]) => ({ Status: 0, Answer: hosts.map((h) => ({ name: 'x.com.', type: 2, data: `${h}.` })) });
  const NOW = new Date('2026-12-24T06:00:00Z');
  const one = (over: Partial<{ registrar: string; expiry_date: string; source: 'state' | 'watch' }> = {}) =>
    [{ domain: 'example.com', registrar: 'godaddy', expiry_date: '2027-10-04', source: 'state' as const, ...over }];
  const run = (names = one(), now = NOW) => checkDomains(names, now, fetch, { ...FAST, tryMs: 1_500, budgetMs: 300 }, noSleep, `${base}/rdap/`, `${base}/dns`);

  it('names: owned rows of the state, then watch-list names the state does not hold', () => {
    const state = { domains: [{ domain: 'a.com', registrar: 'godaddy', expiry_date: '2027-01-01', status: 'owned' }, { domain: 'b.com', registrar: 'porkbun', expiry_date: '2027-01-01', status: 'sold' }] };
    const watch = { names: [{ domain: 'a.com', registrar: 'x', expiry_date: '2030-01-01' }, { domain: 'c.com', registrar: 'godaddy', expiry_date: '2027-11-05' }] };
    expect(namesToWatch(state, watch).map((n) => `${n.domain}:${n.source}`)).toEqual(['a.com:state', 'c.com:watch']);
  });
  it('the repo: the owned names plus podtutor.com from the watch list', () => {
    const names = namesToWatch(JSON.parse(readFileSync('data/state.json', 'utf8')), JSON.parse(readFileSync('ops/domains-watch.json', 'utf8')));
    expect(names.length).toBeGreaterThanOrEqual(6);
    expect(names.find((n) => n.domain === 'podtutor.com')).toBeTruthy();
  });
  it('matching registrar, expiry and lander nameservers pass', async () => {
    replies = [{ status: 200, body: rdap('GoDaddy.com, LLC', '2027-10-04') }, { status: 200, body: ns('ns2.afternic.com', 'ns1.afternic.com') }];
    const r = await run();
    expect(seen).toEqual(['/rdap/example.com', '/dns?name=example.com&type=NS']);
    expect(r.ok).toBe(true);
    expect(r.lines[0]).toMatch(/^PASS example\.com: registrar GoDaddy\.com, LLC, expiry 2027-10-04 \(\d+ days\), nameservers on the Afternic lander$/);
  });
  it('a name of our own product stays at Porkbun, not on the sale page', async () => {
    const [n] = namesToWatch({ domains: [{ domain: 'example.com', registrar: 'porkbun', expiry_date: '2027-10-04', status: 'owned' }] }, { names: [], own_sites: ['example.com'] });
    replies = [{ status: 200, body: rdap('Porkbun LLC', '2027-10-04') }, { status: 200, body: ns('curitiba.porkbun.com', 'maceio.porkbun.com') }];
    expect((await run([n as never])).ok).toBe(true);
    replies = [{ status: 200, body: rdap('Porkbun LLC', '2027-10-04') }, { status: 200, body: ns('ns1.afternic.com', 'ns2.afternic.com') }];
    expect((await run([n as never])).lines[0]).toMatch(/not Porkbun \(our own site\)/);
  });
  it('another registrar, another expiry, or other nameservers fail and are each named', async () => {
    replies = [{ status: 200, body: rdap('Porkbun LLC', '2028-10-04') }, { status: 200, body: ns('ns1.parking.example') }];
    const r = await run();
    expect(r.ok).toBe(false);
    expect(r.lines[0]).toMatch(/registrar is "Porkbun LLC", record says godaddy; expiry is 2028-10-04, record says 2027-10-04; nameservers are ns1\.parking\.example, not the Afternic lander/);
  });
  it('expiry alert: red in the 120 and 60 day windows and from 30 days, green between', () => {
    expect([121, 120, 114, 113, 90, 60, 54, 53, 31, 30, 1, -5].map(expiryAlert)).toEqual([false, true, true, false, false, true, true, false, false, true, true, true]);
  });
  it('a name 50 days from expiry is green; 25 days is red', async () => {
    const at = (d: number) => new Date(Date.parse('2027-10-04T00:00:00Z') - d * 86_400_000);
    replies = [{ status: 200, body: rdap('GoDaddy.com, LLC', '2027-10-04') }, { status: 200, body: ns('ns1.afternic.com', 'ns2.afternic.com') }];
    expect((await run(one(), at(50))).ok).toBe(true);
    seen = [];
    replies = [{ status: 200, body: rdap('GoDaddy.com, LLC', '2027-10-04') }, { status: 200, body: ns('ns1.afternic.com', 'ns2.afternic.com') }];
    const r = await run(one(), at(25));
    expect(r.ok).toBe(false);
    expect(r.lines[0]).toMatch(/expires in 25 days/);
  });
  it('RDAP down fails; a watch-list name is labelled', async () => {
    replies = [{ status: 503, body: {} }];
    const r = await run(one({ source: 'watch' }));
    expect(r.ok).toBe(false);
    expect(r.lines[0]).toMatch(/RDAP unreadable \(HTTP 503/);
    expect(r.lines[0]).toMatch(/\[watch list: not in data\/state\.json yet\]$/);
  });
  it('no names at all is red', async () => {
    expect((await run([])).ok).toBe(false);
  });
});
