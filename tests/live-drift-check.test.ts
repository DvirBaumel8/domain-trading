// CR-live-manifest-and-drift-check-2026-12-19: the drift check against fake answers (an injected fetch, no network), the real
// manifest's shape, and the host-side SHA check against a fake loopback server with a fake secret.
import { execFile } from 'node:child_process';
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { http, passthrough } from 'msw';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { DEPLOY_PATHS, allowedUrl, check, latestUsage, manifestProblems, render, STORE_URL, type Entry, type Fetch, type Manifest, type Usage } from '../scripts/live-drift-check.js';
import { mswServer } from './setup/network.js';

const API_HOST = 'domain-trading-api.92.4.213.108.sslip.io';
const actor = (name: string, id: string, pub: boolean, build: string, extra: Partial<Entry> = {}): Entry =>
  ({ key: `apify:${name}`, surface: 'apify-actor', name, actor_id: id, expected_public: pub, expected_build: build, ...extra });
const apiEntry: Entry = { key: 'host:api', surface: 'domain-api', name: 'domain-trading-api', host: API_HOST, expected_public: true, expected_version: '7.12.0', expected_commit: 'd41941fe' };
const base = (entries: Entry[]): Manifest => ({ schema: 'live-manifest/1', entries: [...entries, apiEntry] });
const usage = (actors: { name: string; id: string; isPublic: boolean; build?: string | null }[], date = '2026-12-19'): Usage => ({ date, actors });

interface Answers { store?: unknown; storeStatus?: number; ping?: unknown; pingStatus?: number; letters?: unknown; hang?: boolean }
function fake(a: Answers): { fetchFn: Fetch; seen: { url: string; headers: Headers }[] } {
  const seen: { url: string; headers: Headers }[] = [];
  const fetchFn: Fetch = async (url, init) => {
    seen.push({ url, headers: new Headers(init.headers) });
    if (a.hang) throw Object.assign(new Error('aborted'), { name: 'AbortError' });
    if (url === STORE_URL) return new Response(JSON.stringify(a.store ?? { data: { items: [] } }), { status: a.storeStatus ?? 200 });
    if (url === `https://${API_HOST}/health/ping`) return new Response(JSON.stringify(a.ping ?? { status: 'ok', version: '7.12.0', commit: 'd41941fe' }), { status: a.pingStatus ?? 200 });
    if (url === 'https://letterheron.com/health' && a.letters) return new Response(JSON.stringify(a.letters), { status: 200 });
    return new Response('{}', { status: 404 });
  };
  return { fetchFn, seen };
}
const storeOf = (...names: string[]) => ({ data: { items: names.map((name) => ({ name, username: 'looped_kite' })) } });
const noSleep = async () => {};
const run = (manifest: Manifest, u: Usage | null, a: Answers = {}, chromeVersion: string | null = null) => {
  const f = fake(a);
  return check({ manifest, usage: u, chromeVersion, today: '2026-12-19', fetchFn: f.fetchFn, sleep: noSleep }).then((rows) => ({ rows, ...render(rows, 'T'), seen: f.seen }));
};

describe('acceptance tests (mocked, $0)', () => {
  it('1. manifest says podcast-transcriber expected_public false, live isPublic true: exit non-zero, the row shows it', async () => {
    const m = base([actor('podcast-transcriber', 'P1', false, '0.1.6')]);
    const r = await run(m, usage([{ name: 'podcast-transcriber', id: 'P1', isPublic: true, build: '0.1.6' }]), { store: storeOf('podcast-transcriber') });
    expect(r.exit).toBe(1);
    expect(r.rows).toContainEqual(expect.objectContaining({ surface: 'apify podcast-transcriber', field: 'public', expected: 'false', live: 'true', status: 'MISMATCH' }));
    expect(r.text).toMatch(/\| apify podcast-transcriber \| public \| false \| true \| MISMATCH \|/);
  });
  it('2. a live public actor missing from the manifest: non-zero', async () => {
    const m = base([actor('a', 'A', true, '0.1.1')]);
    const r = await run(m, usage([{ name: 'a', id: 'A', isPublic: true, build: '0.1.1' }, { name: 'stray', id: 'S', isPublic: true, build: '0.1.1' }]), { store: storeOf('a', 'stray') });
    expect(r.exit).toBe(1);
    expect(r.rows).toContainEqual(expect.objectContaining({ surface: 'apify stray', field: 'in manifest', status: 'MISMATCH' }));
  });
  it('2b. a private live actor missing from the manifest, and a manifest actor missing live: non-zero', async () => {
    const m = base([actor('a', 'A', true, '0.1.1'), actor('gone', 'G', false, 'unknown')]);
    const r = await run(m, usage([{ name: 'a', id: 'A', isPublic: true, build: '0.1.1' }, { name: 'hidden', id: 'H', isPublic: false }]), { store: storeOf('a') });
    expect(r.rows).toContainEqual(expect.objectContaining({ surface: 'apify hidden', field: 'in manifest', status: 'MISMATCH' }));
    expect(r.rows).toContainEqual(expect.objectContaining({ surface: 'apify gone', field: 'present', status: 'MISMATCH' }));
    expect(r.exit).toBe(1);
  });
  it('3. all equal: exit 0', async () => {
    const m = base([actor('a', 'A', true, '0.1.12'), actor('p', 'P', false, '0.1.3')]);
    const r = await run(m, usage([{ name: 'a', id: 'A', isPublic: true, build: '0.1.12' }, { name: 'p', id: 'P', isPublic: false, build: '0.1.3' }]), { store: storeOf('a') });
    expect(r.rows.filter((x) => x.status !== 'MATCH')).toEqual([]);
    expect(r.exit).toBe(0);
  });
  it('3. an actor build differs: non-zero', async () => {
    const m = base([actor('a', 'A', true, '0.1.12')]);
    const r = await run(m, usage([{ name: 'a', id: 'A', isPublic: true, build: '0.1.11' }]), { store: storeOf('a') });
    expect(r.rows).toContainEqual(expect.objectContaining({ field: 'build', expected: '0.1.12', live: '0.1.11', status: 'MISMATCH' }));
    expect(r.exit).toBe(1);
  });
  it('3. the domain API commit or version differs: non-zero; a short and a long SHA of the same commit match', async () => {
    const m = base([actor('a', 'A', true, '0.1.1')]);
    const u = usage([{ name: 'a', id: 'A', isPublic: true, build: '0.1.1' }]);
    const bad = await run(m, u, { store: storeOf('a'), ping: { status: 'ok', version: '7.12.0', commit: 'eb7d1408' } });
    expect(bad.rows).toContainEqual(expect.objectContaining({ surface: 'domain-trading-api', field: 'commit', live: 'eb7d1408', status: 'MISMATCH' }));
    expect(bad.exit).toBe(1);
    const v = await run(m, u, { store: storeOf('a'), ping: { status: 'ok', version: '7.13.1', commit: 'd41941fe' } });
    expect(v.rows).toContainEqual(expect.objectContaining({ field: 'version', status: 'MISMATCH' }));
    const long = await run(m, u, { store: storeOf('a'), ping: { status: 'ok', version: '7.12.0', commit: 'd41941fe732ab85df4d46ed5fdd062427908c653' } });
    expect(long.exit).toBe(0);
  });
  it('known drift is labelled KNOWN DRIFT, with its reason, and still exits non-zero', async () => {
    const m = base([actor('podcast-transcriber', 'P1', true, 'not pushed: repo folder tree 61e24260', { known_drift: [{ field: 'build', live_recorded: '0.1.6', reason: 'owner chose to keep it public for now' }] })]);
    const read = await run(m, usage([{ name: 'podcast-transcriber', id: 'P1', isPublic: true, build: '0.1.6' }]), { store: storeOf('podcast-transcriber') });
    expect(read.rows).toContainEqual(expect.objectContaining({ field: 'public', status: 'MATCH' }));
    expect(read.rows).toContainEqual(expect.objectContaining({ field: 'build', live: '0.1.6', status: 'KNOWN DRIFT', note: 'owner chose to keep it public for now' }));
    expect(read.text).toMatch(/KNOWN DRIFT/);
    expect(read.exit).toBe(1);
    // the usage file has no build yet: still KNOWN DRIFT (from the recorded value), never a silent pass
    const unread = await run(m, usage([{ name: 'podcast-transcriber', id: 'P1', isPublic: true }]), { store: storeOf('podcast-transcriber') });
    expect(unread.rows).toContainEqual(expect.objectContaining({ field: 'build', status: 'KNOWN DRIFT', live: expect.stringMatching(/^0\.1\.6 \(recorded; not read live/) }));
    expect(unread.exit).toBe(1);
  });
  it('4. unreadable values (timeout, 404, no build, no usage file, stale usage file) are UNKNOWN, never MATCH', async () => {
    const m = base([actor('a', 'A', true, '0.1.1'), actor('p', 'P', false, '0.1.1')]);
    const t = await run(m, null, { hang: true });
    for (const r of t.rows.filter((x) => x.surface !== 'chrome-extension')) expect(r.status).not.toBe('MATCH');
    expect(t.rows).toContainEqual(expect.objectContaining({ surface: 'apify Store list', status: 'UNKNOWN', note: expect.stringMatching(/no answer within/) }));
    expect(t.rows).toContainEqual(expect.objectContaining({ surface: 'domain-trading-api', field: 'commit', status: 'UNKNOWN' }));
    expect(t.rows).toContainEqual(expect.objectContaining({ surface: 'apify p', field: 'public', status: 'UNKNOWN' }));
    const nf = await run(m, usage([{ name: 'a', id: 'A', isPublic: true }, { name: 'p', id: 'P', isPublic: false }]), { storeStatus: 404, pingStatus: 404 });
    expect(nf.rows).toContainEqual(expect.objectContaining({ surface: 'apify a', field: 'build', status: 'UNKNOWN', note: expect.stringMatching(/build unknown/) }));
    expect(nf.rows).toContainEqual(expect.objectContaining({ surface: 'domain-trading-api', field: 'version', status: 'UNKNOWN', note: expect.stringMatching(/HTTP 404/) }));
    expect(nf.exit).toBe(0); // unknown is a warning, not a pass and not a mismatch
    const stale = await run(m, usage([{ name: 'a', id: 'A', isPublic: true, build: '0.1.1' }], '2026-12-10'), { store: storeOf('a') });
    expect(stale.rows).toContainEqual(expect.objectContaining({ surface: 'apify usage file', status: 'UNKNOWN', note: expect.stringMatching(/older than/) }));
    expect(stale.rows).toContainEqual(expect.objectContaining({ surface: 'apify a', field: 'build', status: 'UNKNOWN' }));
  });
  it('a 503 is tried once more, a 404 is not (no hammering)', async () => {
    const m = base([]);
    const a = await run(m, null, { storeStatus: 503, pingStatus: 404 });
    expect(a.seen.filter((s) => s.url === STORE_URL)).toHaveLength(2);
    expect(a.seen.filter((s) => s.url.endsWith('/health/ping'))).toHaveLength(1);
  });
  it('5. no token or bearer value in the requests or the output, even when one is in the environment', async () => {
    const fakeSecret = 'apify_api_FAKEsecret0123456789';
    const saved = process.env.APIFY_TOKEN;
    process.env.APIFY_TOKEN = fakeSecret;
    try {
      const m = base([actor('a', 'A', true, '0.1.1')]);
      const r = await run(m, usage([{ name: 'a', id: 'A', isPublic: true, build: '0.1.1' }]), { store: storeOf('a') });
      expect(r.text).not.toContain(fakeSecret);
      expect(r.text).not.toMatch(/bearer/i);
      for (const s of r.seen) { expect(s.headers.has('authorization')).toBe(false); expect(s.url).not.toContain(fakeSecret); }
    } finally {
      if (saved === undefined) delete process.env.APIFY_TOKEN; else process.env.APIFY_TOKEN = saved;
    }
    expect(readFileSync('scripts/live-drift-check.ts', 'utf8')).not.toMatch(/process\.env\.(APIFY_TOKEN|[A-Z_]*SECRET)|authorization/i);
  });
  it('6. the allow-list refuses /go/, polar.sh, /r/, http, unknown hosts and credentials in the URL', () => {
    const hosts = ['api.apify.com', API_HOST];
    expect(allowedUrl(STORE_URL, hosts)).toBe(true);
    expect(allowedUrl(`https://${API_HOST}/health/ping`, hosts)).toBe(true);
    for (const bad of [`https://${API_HOST}/go/payLinkCheck`, 'https://buy.polar.sh/x', 'https://api.apify.com/v2/x?u=https://polar.sh', `https://${API_HOST}/r/abc`,
      `http://${API_HOST}/health/ping`, 'https://check.answertrackerai.com/health', 'https://user:pw@api.apify.com/v2/store', 'not a url']) {
      expect(allowedUrl(bad, hosts), bad).toBe(false);
    }
  });
  it('AVC and GHL rows say NOT CHECKED FROM CI; the Chrome extension compares the repo package version', async () => {
    const m: Manifest = { schema: 'live-manifest/1', entries: [
      { key: 'avc', surface: 'avc', name: 'AI Visibility Check', host: 'check.answertrackerai.com', expected_public: true, expected_commit: 'unknown' },
      { key: 'ext', surface: 'chrome-extension', name: 'Can AI read my site?', expected_public: false, expected_version: '0.1.0' }] };
    const ok = await run(m, null, {}, '0.1.0');
    expect(ok.rows).toContainEqual(expect.objectContaining({ surface: 'AI Visibility Check', field: 'commit', live: 'not checked from CI', status: 'NOT CHECKED' }));
    expect(ok.rows).toContainEqual(expect.objectContaining({ surface: 'Can AI read my site?', field: 'version (repo package)', status: 'MATCH' }));
    expect(ok.seen.map((s) => s.url)).toEqual([STORE_URL]); // nothing is requested from AVC or GHL
    const bump = await run(m, null, {}, '0.2.0');
    expect(bump.rows).toContainEqual(expect.objectContaining({ field: 'version (repo package)', status: 'MISMATCH' }));
  });
  it('the letters site: its public /health commit is compared (short and long SHA match); a 404 is UNKNOWN, never a match', async () => {
    const m: Manifest = { schema: 'live-manifest/1', entries: [
      { key: 'host:letters', surface: 'letters', name: 'Letter Heron', host: 'letterheron.com', expected_public: true, expected_commit: '42c57022' }] };
    const ok = await run(m, null, { letters: { ok: true, commit: '42c57022a46de4849b0636fe325a048f0b822f5d' } });
    expect(ok.rows).toContainEqual(expect.objectContaining({ surface: 'Letter Heron', field: 'commit', status: 'MATCH' }));
    expect(ok.seen.map((s) => s.url)).toContain('https://letterheron.com/health');
    const moved = await run(m, null, { letters: { ok: true, commit: '31957a12aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' } });
    expect(moved.rows).toContainEqual(expect.objectContaining({ surface: 'Letter Heron', field: 'commit', status: 'MISMATCH' }));
    expect(moved.exit).toBe(1);
    // "main" (automatic deploys): the code is compared, not the SHA; no answer from git is UNKNOWN
    m.entries[0]!.expected_commit = 'main';
    for (const [same, status] of [[true, 'MATCH'], [false, 'MISMATCH'], [null, 'UNKNOWN']] as const) {
      const f = fake({ letters: { ok: true, commit: '31957a12aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' } });
      const rows = await check({ manifest: m, usage: null, chromeVersion: null, today: '2026-12-19', fetchFn: f.fetchFn, sleep: noSleep, codeOnMain: () => same });
      expect(rows).toContainEqual(expect.objectContaining({ surface: 'Letter Heron', field: 'commit', status }));
    }
    const gone = await run(m, null, {});
    expect(gone.rows).toContainEqual(expect.objectContaining({ surface: 'Letter Heron', field: 'commit', status: 'UNKNOWN', note: expect.stringMatching(/HTTP 404/) }));
  });
});

describe('the real manifest (ops/live-manifest.json)', () => {
  const m = JSON.parse(readFileSync('ops/live-manifest.json', 'utf8')) as Manifest;
  const actors = m.entries.filter((e) => e.surface === 'apify-actor');
  it('is well formed and covers every surface the CR names', () => {
    expect(manifestProblems(m)).toEqual([]);
    expect(actors).toHaveLength(12);
    expect(new Set(m.entries.map((e) => e.surface))).toEqual(new Set(['apify-actor', 'domain-api', 'avc', 'ghl-app', 'ghl-audit-app', 'chrome-extension', 'letters']));
    for (const e of m.entries) expect(e.note, e.key).toBeTruthy();
  });
  it('8 public actors, 4 private; podcast-transcriber public with build 0.1.10 (apify-push run 52010118356, 26 Dec 2026), no known drift', () => {
    expect(actors.filter((e) => e.expected_public).map((e) => e.name).sort()).toEqual(['ai-brand-mention-check', 'broken-link-auditor', 'bulk-dns-email-auth-checker',
      'bulk-domain-availability-checker', 'bulk-pagespeed-checker', 'domain-checkup-report', 'podcast-transcriber', 'sitemap-url-extractor']);
    const p = actors.find((e) => e.name === 'podcast-transcriber')!;
    expect(p.expected_build).toBe('0.1.10');
    expect(p.known_drift ?? []).toEqual([]);
    expect(JSON.stringify(p)).not.toMatch(/waiting for Dvir/i);
  });
  it('the paths compared with main are the ones dom-deploy builds from', () => {
    const sh = readFileSync('deploy/vm/dom-deploy.sh', 'utf8');
    expect(sh).toContain(`api) PATHS=(${DEPLOY_PATHS['domain-api']!.join(' ')})`);
    expect(sh).toContain(`letters) PATHS=(${DEPLOY_PATHS.letters!.join(' ')})`);
  });
  it('every unknown expected value carries its reason', () => {
    const raw = m.entries as unknown as Record<string, unknown>[];
    for (const e of raw) for (const k of ['expected_build', 'expected_commit']) if (e[k] === 'unknown') expect(e[`${k}_reason`], `${String(e.key)} ${k}`).toBeTruthy();
  });
  it('holds no secret, key, token or approval text', () => {
    const text = readFileSync('ops/live-manifest.json', 'utf8');
    expect(text).not.toMatch(/apify_api_|token=|\bsk-[A-Za-z0-9]|password/i);
    expect(text).not.toMatch(/Bearer [A-Za-z0-9]/);
  });
  it('the run against the real manifest with all-equal fake answers: green; only unknowns and not-checked rows warn', async () => {
    const u = usage(actors.map((e) => ({ name: e.name, id: e.actor_id!, isPublic: e.expected_public, build: e.expected_build === 'unknown' ? null : e.expected_build! })));
    const r = await run(m, u, { store: storeOf(...actors.filter((e) => e.expected_public).map((e) => e.name)), letters: { ok: true, commit: 'a'.repeat(40) } }, '0.1.0');
    expect(r.rows.filter((x) => x.status === 'MISMATCH')).toEqual([]);
    expect(r.rows.filter((x) => x.status === 'KNOWN DRIFT')).toEqual([]);
    expect(r.exit).toBe(0);
  });
  it('latestUsage picks the newest dated file', () => {
    const dir = mkdtempSync(join(tmpdir(), 'usage-'));
    writeFileSync(join(dir, '2026-12-18.json'), JSON.stringify({ date: '2026-12-18', actors: [] }));
    writeFileSync(join(dir, '2026-12-19.json'), JSON.stringify({ date: '2026-12-19', actors: [] }));
    writeFileSync(join(dir, 'notes.json'), '{}');
    expect(latestUsage(dir).usage?.date).toBe('2026-12-19');
    expect(latestUsage(join(dir, 'none')).usage).toBeNull();
  });
});

describe('the workflows', () => {
  const wf = readFileSync('.github/workflows/live-drift.yml', 'utf8');
  it('live-drift: daily after apify-usage and by hand, contents read, no secret, nothing written', () => {
    expect(wf).toMatch(/^ {4}- cron: '40 6 \* \* \*'$/m);
    expect(wf).toMatch(/^ {2}workflow_run:\n {4}workflows: \[apify-usage\]\n {4}types: \[completed\]\n {4}branches: \[main\]$/m);
    expect(wf).toMatch(/^ {2}workflow_dispatch:\s*$/m);
    expect(wf).toMatch(/^permissions:\n {2}contents: read\n/m);
    expect(wf).not.toMatch(/secrets\.|: write|git (push|commit)|curl|wget/);
    expect(wf).toContain('ref: apify-usage');
    expect(wf).toContain('node scripts/live-drift-check.ts');
  });
  it('apify-push.yml: the trigger paths are unchanged (comments may change, never which paths push)', () => {
    const push = readFileSync('.github/workflows/apify-push.yml', 'utf8');
    const on = push.split('\non:')[1]!.split('\npermissions:')[0]!;
    expect([...on.matchAll(/^ {6}- '([^']+)'$/gm)].map((x) => x[1])).toEqual([
      'apify-actors/bulk-domain-availability-checker/**', 'apify-actors/sitemap-url-extractor/**', 'apify-actors/broken-link-auditor/**',
      'apify-actors/domain-checkup-report/**', 'apify-actors/bulk-dns-email-auth-checker/**', '.github/workflows/apify-push.yml']);
    expect(push).toContain('ops/live-manifest.json');
  });
});

// The host-side check: a fake loopback app, a fake env file with a fake secret; the script must print SHAs and never the secret.
describe('ops/host-version-check.sh (fake loopback server, fake secret)', () => {
  const SECRET = 'FAKE-cron-secret-do-not-print-42';
  let server: Server;
  let url: string;
  let auth: (string | undefined)[];
  beforeEach(async () => {
    mswServer.use(http.all(/^http:\/\/127\.0\.0\.1:\d+\//, () => passthrough()));
    auth = [];
    server = createServer((req, res) => {
      auth.push(req.headers.authorization);
      if (req.url === '/health/full') { res.writeHead(200); res.end(JSON.stringify({ ok: true, git_sha: '4fe768fd', provider_key: SECRET })); return; }
      if (req.url === '/api/ops/version' && req.headers.authorization === `Bearer ${SECRET}`) {
        res.writeHead(200); res.end(JSON.stringify({ app: 'App', version: '1.2.3', sha: 'eb7d1408', extra: SECRET })); return;
      }
      res.writeHead(404); res.end('{}');
    });
    await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok));
    url = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  });
  afterEach(async () => { server.closeAllConnections(); await new Promise<void>((ok) => server.close(() => ok())); });

  const sh = (env: Record<string, string>) => new Promise<{ code: number; out: string }>((resolve) => {
    execFile('bash', ['ops/host-version-check.sh'], { env: { PATH: process.env.PATH ?? '', ...env }, timeout: 30_000 }, (err, stdout, stderr) =>
      resolve({ code: err ? (typeof err.code === 'number' ? err.code : 1) : 0, out: stdout + stderr }));
  });

  it('prints app, version and sha for each app and the AVC git_sha; the secret goes only in the header, never in the output', async () => {
    const dir = mkdtempSync(join(tmpdir(), 'hostcheck-'));
    writeFileSync(join(dir, 'ghl.env'), `OTHER=x\nGHL_CRON_SECRET="${SECRET}"\n`);
    writeFileSync(join(dir, 'audit.env'), `AUDIT_CRON_SECRET=${SECRET}\n`);
    const r = await sh({ AVC_FULL_URL: `${url}/health/full`, GHL_URL: url, GHL_ENV_FILE: join(dir, 'ghl.env'), AUDIT_URL: url, AUDIT_ENV_FILE: join(dir, 'audit.env') });
    expect(r.out).toContain('avc: git_sha=4fe768fd');
    expect(r.out).toContain('ghl-app: app=App version=1.2.3 sha=eb7d1408');
    expect(r.out).toContain('ghl-audit-app: app=App version=1.2.3 sha=eb7d1408');
    expect(r.out).not.toContain(SECRET);
    expect(r.code).toBe(0);
    expect(auth.filter((a) => a === `Bearer ${SECRET}`)).toHaveLength(2);
  });
  it('a wrong or missing secret, or a non-loopback URL, prints "unreadable" and exits 1, still without the secret', async () => {
    const dir = mkdtempSync(join(tmpdir(), 'hostcheck-'));
    writeFileSync(join(dir, 'ghl.env'), `GHL_CRON_SECRET=wrong-${SECRET}\n`);
    const r = await sh({ AVC_FULL_URL: 'http://example.com/health/full', GHL_URL: url, GHL_ENV_FILE: join(dir, 'ghl.env'), AUDIT_URL: url, AUDIT_ENV_FILE: join(dir, 'none.env') });
    expect(r.out).toContain('avc: unreadable (refused: not a loopback URL)');
    expect(r.out).toContain('ghl-app: unreadable (HTTP 404)');
    expect(r.out).toContain('ghl-audit-app: unreadable (AUDIT_CRON_SECRET not found in its env file)');
    expect(r.out).not.toContain(SECRET);
    expect(r.code).toBe(1);
  });
});
