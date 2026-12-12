// CR-136: the day's gate is the files' lastBuildDate (an 8 KiB Range read), not the UTC hour. Fixture zips and a fake fetch; no live GoDaddy.
import { randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { deflateRawSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';
import { builtAtFromPrefix, checkFull, dayReady, PEEK_BYTES, peekBuiltAt, type Fetch } from '../src/prefilter/peek.js';

const BASE = 'https://inventory.auctions.godaddy.com';
const NAMES = ['auctions_ending_tomorrow', 'auctions_ending_today', 'closeout_listings'] as const;
const TODAY = '2026-11-29';
const BUILT_TODAY = '2026-11-29T14:04:01Z';
const BUILT_YESTERDAY = '2026-11-28T14:04:01Z';

/** A zip of one deflated JSON file, the shape GoDaddy serves; `rows` of random text make it larger than 8 KiB compressed. */
function zip(meta: unknown, { rows = 0, method = 8, flag = 0, dosToday = false } = {}): Buffer {
  const data = Array.from({ length: rows }, () => ({ domainName: `${randomBytes(12).toString('hex')}.com`, note: randomBytes(40).toString('base64') }));
  const body = deflateRawSync(Buffer.from(JSON.stringify({ meta, data })));
  const name = Buffer.from('auctions.json');
  const h = Buffer.alloc(30);
  h.writeUInt32LE(0x04034b50, 0); h.writeUInt16LE(20, 4); h.writeUInt16LE(flag, 6); h.writeUInt16LE(method, 8);
  h.writeUInt16LE(dosToday ? (7 << 11) | (25 << 5) : 0, 10); h.writeUInt16LE(dosToday ? ((2026 - 1980) << 9) | (11 << 5) | 29 : 0, 12);
  h.writeUInt32LE(body.length, 18); h.writeUInt32LE(body.length, 22); h.writeUInt16LE(name.length, 26);
  return Buffer.concat([h, name, body]);
}
const meta = (lastBuildDate: unknown) => ({ title: 'x', lastBuildDate, fieldDescription: { domainName: 'a "name" {[' } });

interface Call { url: string; range: string | null; pulled: number }
/** A server that honors Range like GoDaddy (206 + Content-Range), or answers with `status` and the whole file. Counts the chunks read. */
function server(files: Record<string, Buffer>, opt: { status?: number; lastModifiedToday?: boolean; fail?: Error } = {}) {
  const calls: Call[] = [];
  const fetchFn: Fetch = async (url, init) => {
    const range = new Headers(init.headers).get('range');
    const call: Call = { url, range, pulled: 0 };
    calls.push(call);
    if (opt.fail) throw opt.fail;
    expect(init.redirect).toBe('error');
    const file = files[url.slice(BASE.length + 1, -'.json.zip'.length)];
    if (!file) return new Response('not found', { status: 404 });
    const status = opt.status ?? (range ? 206 : 200);
    const end = status === 206 ? Math.min(Number(/bytes=0-(\d+)/.exec(range!)![1]), file.length - 1) : file.length - 1;
    const bytes = file.subarray(0, end + 1);
    let at = 0;
    const body = new ReadableStream<Uint8Array>({
      pull(c) { call.pulled++; if (at >= bytes.length) { c.close(); return; } c.enqueue(new Uint8Array(bytes.subarray(at, at + 4096))); at += 4096; },
    }, { highWaterMark: 0 });
    const headers: Record<string, string> = { 'content-length': String(bytes.length), 'accept-ranges': 'bytes' };
    if (status === 206) headers['content-range'] = `bytes 0-${end}/${file.length}`;
    if (opt.lastModifiedToday) headers['last-modified'] = 'Sun, 29 Nov 2026 14:44:07 GMT';
    return new Response(body, { status, headers });
  };
  return { fetchFn, calls };
}
const three = (dates: [unknown, unknown, unknown], o: Parameters<typeof zip>[1] = {}) => Object.fromEntries(NAMES.map((n, i) => [n, zip(meta(dates[i]), o)]));

describe('the day gate (CR-136)', () => {
  it('all three built today: ready, with each build date, read only by Range prefixes of at most 8 KiB', async () => {
    const s = server(three([BUILT_TODAY, '2026-11-29T14:03:24Z', '2026-11-29T14:06:55Z'], { rows: 2000 }));
    const r = await dayReady(s.fetchFn, BASE, NAMES, TODAY);
    expect(r).toEqual({ ready: true, builtAt: { auctions_ending_tomorrow: Date.parse(BUILT_TODAY), auctions_ending_today: Date.parse('2026-11-29T14:03:24Z'), closeout_listings: Date.parse('2026-11-29T14:06:55Z') } });
    expect(s.calls.map((c) => c.range)).toEqual(['bytes=0-8191', 'bytes=0-8191', 'bytes=0-8191']);
    for (const c of s.calls) expect(c.pulled).toBeLessThanOrEqual(PEEK_BYTES / 4096); // never past 8 KiB
  });
  for (const odd of [0, 1, 2]) {
    it(`file ${odd + 1} built yesterday: not ready, whatever the hour (no clock in the gate)`, async () => {
      const dates: [string, string, string] = [BUILT_TODAY, BUILT_TODAY, BUILT_TODAY];
      dates[odd] = BUILT_YESTERDAY;
      const s = server(three(dates));
      const r = await dayReady(s.fetchFn, BASE, NAMES, TODAY);
      expect(r.ready).toBe(false);
      expect(s.calls.every((c) => c.range === 'bytes=0-8191')).toBe(true); // zero full downloads
    });
  }
  it('all three yesterday (the 08:25 UTC tick): not ready; every request has a Range', async () => {
    const s = server(three([BUILT_YESTERDAY, BUILT_YESTERDAY, BUILT_YESTERDAY], { rows: 2000 }));
    expect((await dayReady(s.fetchFn, BASE, NAMES, TODAY)).ready).toBe(false);
    expect(s.calls.length).toBeGreaterThan(0);
    expect(s.calls.every((c) => c.range === 'bytes=0-8191' && c.pulled <= 2)).toBe(true);
  });
  it('Last-Modified and the zip time say today, lastBuildDate says yesterday: not ready', async () => {
    const s = server(three([BUILT_YESTERDAY, BUILT_YESTERDAY, BUILT_YESTERDAY], { dosToday: true }), { lastModifiedToday: true });
    expect((await dayReady(s.fetchFn, BASE, NAMES, TODAY)).ready).toBe(false);
  });
  it('a 200 with the whole file is aborted unread', async () => {
    const s = server(three([BUILT_TODAY, BUILT_TODAY, BUILT_TODAY], { rows: 2000 }), { status: 200 });
    expect(await peekBuiltAt(s.fetchFn, `${BASE}/${NAMES[0]}.json.zip`)).toBeNull();
    expect(s.calls[0]!.pulled).toBe(0);
    expect((await dayReady(s.fetchFn, BASE, NAMES, TODAY)).ready).toBe(false);
  });
  for (const status of [403, 404, 500, 503]) {
    it(`HTTP ${status}: not ready`, async () => {
      const s = server(three([BUILT_TODAY, BUILT_TODAY, BUILT_TODAY]), { status });
      expect(await peekBuiltAt(s.fetchFn, `${BASE}/${NAMES[0]}.json.zip`)).toBeNull();
    });
  }
  it('a timeout or a network error: not ready', async () => {
    const s = server({}, { fail: new DOMException('timed out', 'TimeoutError') });
    expect((await dayReady(s.fetchFn, BASE, NAMES, TODAY)).ready).toBe(false);
  });
  it('a missing file is not ready', async () => {
    const files = three([BUILT_TODAY, BUILT_TODAY, BUILT_TODAY]);
    delete files.closeout_listings;
    expect((await dayReady(server(files).fetchFn, BASE, NAMES, TODAY)).ready).toBe(false);
  });
  it('not a zip, another method, a data descriptor, no or a bad lastBuildDate, meta after 8 KiB: null', async () => {
    const ok = zip(meta(BUILT_TODAY));
    expect(await builtAtFromPrefix(ok)).toBe(Date.parse(BUILT_TODAY));
    expect(await builtAtFromPrefix(Buffer.from('{"meta":{"lastBuildDate":"2026-11-29T14:04:01Z"}}'))).toBeNull();
    expect(await builtAtFromPrefix(zip(meta(BUILT_TODAY), { method: 0 }))).toBeNull();
    expect(await builtAtFromPrefix(zip(meta(BUILT_TODAY), { flag: 8 }))).toBeNull();
    expect(await builtAtFromPrefix(zip({ title: 'x' }))).toBeNull();
    expect(await builtAtFromPrefix(zip(meta('yesterday')))).toBeNull();
    expect(await builtAtFromPrefix(ok.subarray(0, 20))).toBeNull();
    const late = deflateRawSync(Buffer.from(JSON.stringify({ data: Array.from({ length: 2000 }, () => ({ n: randomBytes(40).toString('base64') })), meta: meta(BUILT_TODAY) })));
    const h = Buffer.from(ok.subarray(0, 30 + 'auctions.json'.length));
    expect(await builtAtFromPrefix(Buffer.concat([h, late]).subarray(0, PEEK_BYTES))).toBeNull();
  });
});

describe('after the full read (CR-136)', () => {
  const peeked = { a: Date.parse(BUILT_TODAY), b: Date.parse(BUILT_TODAY) };
  it('same dates, today: ok', () => expect(checkFull(peeked, { ...peeked }, TODAY)).toBe('ok'));
  it('a full file with another date than its peek has changed: an error (the run fails, nothing written)', () => {
    expect(() => checkFull(peeked, { ...peeked, b: Date.parse('2026-11-29T15:00:00Z') }, TODAY)).toThrow(/changed/);
  });
  it('a full file that is not from today: stale (exit 0, nothing written)', () => {
    const y = { a: Date.parse(BUILT_YESTERDAY), b: Date.parse(BUILT_TODAY) };
    expect(checkFull(y, { ...y }, TODAY)).toBe('stale');
  });
});

describe('the job keeps its shape (CR-136)', () => {
  const script = readFileSync('scripts/prefilter.ts', 'utf8');
  it('the cron is every hour 05:25-21:25 UTC plus by hand (CR-domain-prefilter-and-comps-path)', () => {
    const workflow = readFileSync('.github/workflows/prefilter.yml', 'utf8');
    expect(workflow).toMatch(/cron: '25 5-21 \* \* \*'/);
    expect(workflow).toMatch(/workflow_dispatch:/);
  });
  it('no clock gate; the order is already-logged, peek, ledger, full reads, then the after-read check', () => {
    expect(script).not.toMatch(/getUTCHours|before 15:00/);
    const at = (s: string) => { const i = script.indexOf(s); expect(i, s).toBeGreaterThan(-1); return i; };
    expect(at('is already logged')).toBeLessThan(at('await dayReady('));
    expect(at('await dayReady(')).toBeLessThan(at('loadState();'));
    expect(at('loadState();')).toBeLessThan(at('await feed('));
    expect(at("await feed('closeout_listings')")).toBeLessThan(at('checkFull('));
    expect(at('checkFull(')).toBeLessThan(at("write('shadow'"));
  });
  it('no bid, buy, register, renew or listing route in the job', () => {
    const peek = readFileSync('src/prefilter/peek.ts', 'utf8');
    for (const t of [script, peek]) expect(t).not.toMatch(/\/(bid|purchase|buy|register|renew|listings?)\b|method: ['"](POST|PUT|PATCH|DELETE)/i);
  });
});
