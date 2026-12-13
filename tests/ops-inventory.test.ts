// CR-ops-github-actions-monitors: the GoDaddy inventory save against a fake local HTTP server serving tiny zips built here (no binary fixtures).
import { createHash } from 'node:crypto';
import { createServer, type Server } from 'node:http';
import type { AddressInfo } from 'node:net';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { crc32 } from 'node:zlib';
import { http, passthrough } from 'msw';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { expectedDay, FILES, githubArtifactExists, saveInventory, zipProblem } from '../scripts/ops-inventory.js';
import { mswServer } from './setup/network.js';

/** A one-entry stored zip: local header, data, central directory, end record. */
function zip(name: string, text: string): Buffer {
  const data = Buffer.from(text);
  const fname = Buffer.from(name);
  const crc = crc32(data);
  const local = Buffer.alloc(30);
  local.writeUInt32LE(0x04034b50, 0); local.writeUInt16LE(20, 4); local.writeUInt32LE(crc, 14);
  local.writeUInt32LE(data.length, 18); local.writeUInt32LE(data.length, 22); local.writeUInt16LE(fname.length, 26);
  const central = Buffer.alloc(46);
  central.writeUInt32LE(0x02014b50, 0); central.writeUInt16LE(20, 4); central.writeUInt16LE(20, 6); central.writeUInt32LE(crc, 16);
  central.writeUInt32LE(data.length, 20); central.writeUInt32LE(data.length, 24); central.writeUInt16LE(fname.length, 28);
  const cdOffset = local.length + fname.length + data.length;
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(1, 8); end.writeUInt16LE(1, 10);
  end.writeUInt32LE(central.length + fname.length, 12); end.writeUInt32LE(cdOffset, 16);
  return Buffer.concat([local, fname, data, central, fname, end]);
}

const TODAY_LM = 'Sat, 12 Dec 2026 14:44:07 GMT';
const YESTERDAY_LM = 'Fri, 11 Dec 2026 14:44:07 GMT';
const AT_1650Z = Date.parse('2026-12-12T16:50:00Z');
const AT_2150Z = Date.parse('2026-12-12T21:50:00Z');

interface Served { body: Buffer; lastModified?: string; status?: number }
let server: Server;
let base: string;
let files: Record<string, Served>;
let gets: string[];

const fiveFromToday = () => Object.fromEntries(FILES.map((n) => [n, { body: zip(`${n}.json`, `{"meta":{},"data":["${n}"]}`), lastModified: TODAY_LM }]));

beforeEach(async () => {
  mswServer.use(http.all(/^http:\/\/127\.0\.0\.1:\d+\//, () => passthrough()));
  files = fiveFromToday();
  gets = [];
  server = createServer((req, res) => {
    const f = files[(req.url ?? '').replace(/^\//, '').replace(/\.json\.zip$/, '')];
    if (!f) { res.writeHead(404).end('not found'); return; }
    if (req.method === 'GET') gets.push(req.url ?? '');
    res.writeHead(f.status ?? 200, { 'content-length': String(f.body.length), ...(f.lastModified ? { 'last-modified': f.lastModified } : {}) });
    res.end(req.method === 'HEAD' ? undefined : f.body);
  });
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok));
  base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
});
afterEach(async () => {
  server.closeAllConnections();
  await new Promise<void>((ok) => server.close(() => ok()));
});

const outDir = () => mkdtempSync(join(tmpdir(), 'inv-'));
const run = (now: number, dir = outDir(), artifactExists?: (n: string) => Promise<boolean>) => saveInventory({ base, outDir: dir, now: () => now, artifactExists });

describe('GoDaddy inventory save', () => {
  it('5 valid zips from today: saved unchanged, with a manifest of sha256, bytes, origin, Last-Modified and saved_at', async () => {
    const dir = outDir();
    const o = await run(AT_1650Z, dir);
    expect(o.kind).toBe('saved');
    expect(o.day).toBe('2026-12-12');
    const manifest = JSON.parse(readFileSync(join(dir, 'manifest.json'), 'utf8'));
    expect(manifest.day).toBe('2026-12-12');
    expect(manifest.saved_at).toMatch(/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$/);
    expect(manifest.files.map((f: { name: string }) => f.name)).toEqual([...FILES]);
    for (const f of manifest.files) {
      const saved = readFileSync(join(dir, f.file));
      expect(saved.equals(files[f.name]!.body)).toBe(true);
      expect(f.bytes).toBe(saved.length);
      expect(f.sha256).toBe(createHash('sha256').update(saved).digest('hex'));
      expect(f.url).toBe(`${base}/${f.name}.json.zip`);
      expect(f.last_modified).toBe(TODAY_LM);
    }
  });
  it('already saved for the day: green, nothing downloaded', async () => {
    const asked: string[] = [];
    const o = await run(AT_1650Z, outDir(), async (n) => { asked.push(n); return true; });
    expect(o.kind).toBe('already');
    expect(asked).toEqual(['godaddy-inventory-2026-12-12']);
    expect(gets).toEqual([]);
  });
  it('a run before 15:00 UTC saves the previous day it finds (a late GitHub start after midnight)', async () => {
    files = Object.fromEntries(Object.entries(fiveFromToday()).map(([k, v]) => [k, { ...v, lastModified: YESTERDAY_LM }]));
    const o = await run(Date.parse('2026-12-12T03:10:00Z'));
    expect(o.kind).toBe('saved');
    expect(o.day).toBe('2026-12-11');
  });

  for (const [what, change, message] of [
    ['missing', (s: Served) => ({ ...s, status: 404 }), /missing \(HTTP 404\)/],
    ['stale', (s: Served) => ({ ...s, lastModified: YESTERDAY_LM }), /stale, Last-Modified .* is before 2026-12-12/],
  ] as const) {
    it(`a ${what} file before 20:00 UTC is "not ready" (green, nothing downloaded); after 20:00 it fails naming the file`, async () => {
      files.closeout_listings = change(files.closeout_listings!);
      const early = await run(AT_1650Z);
      expect(early.kind).toBe('not_ready');
      expect(gets).toEqual([]);
      const late = await run(AT_2150Z);
      expect(late.kind).toBe('failed');
      expect(late.lines.join('\n')).toMatch(new RegExp(`^closeout_listings: ${message.source}`));
      expect(late.lines).toHaveLength(1);
    });
  }
  it('an empty file fails naming the file', async () => {
    files.auctions_ending_today = { body: Buffer.alloc(0), lastModified: TODAY_LM };
    const o = await run(AT_1650Z);
    expect(o.kind).toBe('failed');
    expect(o.lines).toEqual(['auctions_ending_today: empty (0 bytes)']);
  });
  it('a corrupt or cut zip fails naming the file', async () => {
    const good = files.all_expiring_auctions!.body;
    files.all_expiring_auctions = { body: good.subarray(0, good.length - 10), lastModified: TODAY_LM };
    files.all_biddable_auctions = { body: Buffer.from('<html>error page, not a zip</html>'), lastModified: TODAY_LM };
    const o = await run(AT_1650Z);
    expect(o.kind).toBe('failed');
    expect(o.lines).toEqual([
      expect.stringMatching(/^all_biddable_auctions: not a valid zip/),
      expect.stringMatching(/^all_expiring_auctions: not a valid zip/),
    ]);
  });
  it('a missing file in the morning (expected day = yesterday) fails at once', async () => {
    delete files.all_listings_ending_today;
    const o = await run(Date.parse('2026-12-12T06:00:00Z'));
    expect(o.kind).toBe('failed');
    expect(o.lines).toEqual(['all_listings_ending_today: missing (HTTP 404)']);
  });
});

describe('pieces', () => {
  it('expectedDay: today from 15:00 UTC, yesterday before', () => {
    expect(expectedDay(Date.parse('2026-12-12T14:59:59Z'))).toBe('2026-12-11');
    expect(expectedDay(Date.parse('2026-12-12T15:00:00Z'))).toBe('2026-12-12');
  });
  it('zipProblem: accepts a real zip, refuses short, no end record, a bad offset, no entries', () => {
    const z = zip('a.json', '{}');
    expect(zipProblem(z.subarray(0, 4), z, z.length)).toBeNull();
    expect(zipProblem(z, z.subarray(0, 10), 10)).toMatch(/too short/);
    const noEnd = Buffer.alloc(40, 1);
    expect(zipProblem(noEnd, noEnd, noEnd.length)).toMatch(/no end-of-central-directory/);
    const bad = Buffer.from(z); bad.writeUInt32LE(9_999, bad.length - 6);
    expect(zipProblem(bad, bad, bad.length)).toMatch(/outside the file/);
    const empty = Buffer.alloc(22); empty.writeUInt32LE(0x06054b50, 0);
    expect(zipProblem(empty, empty, 22)).toMatch(/no entries/);
  });
  it('githubArtifactExists: off without a token; lists by name, ignores expired; an API error counts as not saved', async () => {
    expect(githubArtifactExists({})).toBeUndefined();
    const calls: { url: string; auth: string | null }[] = [];
    const answers = [
      new Response(JSON.stringify({ artifacts: [{ name: 'godaddy-inventory-2026-12-12', expired: false }] }), { status: 200 }),
      new Response(JSON.stringify({ artifacts: [{ name: 'godaddy-inventory-2026-12-12', expired: true }] }), { status: 200 }),
      new Response('no', { status: 500 }),
    ];
    const exists = githubArtifactExists({ GITHUB_TOKEN: 't0ken', GITHUB_REPOSITORY: 'o/r', GITHUB_API_URL: 'https://api.example' }, async (url, init) => {
      calls.push({ url, auth: new Headers(init.headers).get('authorization') });
      return answers.shift()!;
    })!;
    expect(await exists('godaddy-inventory-2026-12-12')).toBe(true);
    expect(await exists('godaddy-inventory-2026-12-12')).toBe(false);
    expect(await exists('godaddy-inventory-2026-12-12')).toBe(false);
    expect(calls[0]).toEqual({ url: 'https://api.example/repos/o/r/actions/artifacts?name=godaddy-inventory-2026-12-12&per_page=100', auth: 'Bearer t0ken' });
  });
});
