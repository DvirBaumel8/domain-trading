// CR-136: learns a GoDaddy file's meta.lastBuildDate from its first 8 KiB (an HTTP Range read), without downloading the zip.
// The daily job does the day's work only when all three files were built on today's UTC date; otherwise it stops and writes nothing.
import { constants, inflateRawSync } from 'node:zlib';
import { buildDate, feedObjects } from './feed.js';

export const PEEK_BYTES = 8192;
export type Fetch = (url: string, init: RequestInit) => Promise<Response>;

/** The first bytes of the file, at most 8 KiB; null unless the answer is a 206 for the start of the file. A 200 body is never read. */
async function prefix(fetchFn: Fetch, url: string): Promise<Uint8Array | null> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 30_000);
  try {
    const res = await fetchFn(url, { redirect: 'error', headers: { Range: `bytes=0-${PEEK_BYTES - 1}` }, signal: ctrl.signal });
    if (res.status !== 206 || !/^bytes 0-\d+\/(\d+|\*)$/.test(res.headers.get('content-range') ?? '') || !res.body) { ctrl.abort(); return null; }
    const reader = res.body.getReader();
    const parts: Uint8Array[] = [];
    let size = 0;
    while (size < PEEK_BYTES) {
      const { done, value } = await reader.read();
      if (done) break;
      parts.push(value.subarray(0, PEEK_BYTES - size));
      size += Math.min(value.length, PEEK_BYTES - size);
    }
    ctrl.abort();
    const out = new Uint8Array(size);
    let at = 0;
    for (const p of parts) { out.set(p, at); at += p.length; }
    return out;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

/** meta.lastBuildDate from the start of a zip of one deflated JSON file; null when it cannot be read. */
export async function builtAtFromPrefix(bytes: Uint8Array): Promise<number | null> {
  const b = Buffer.from(bytes.buffer, bytes.byteOffset, bytes.length);
  if (b.length < 30 || b.readUInt32LE(0) !== 0x04034b50 || b.readUInt16LE(6) !== 0 || b.readUInt16LE(8) !== 8) return null;
  const start = 30 + b.readUInt16LE(26) + b.readUInt16LE(28);
  if (start >= b.length) return null;
  let text: string;
  try { text = inflateRawSync(b.subarray(start), { finishFlush: constants.Z_SYNC_FLUSH }).toString('utf8'); } catch { return null; }
  async function* one() { yield text; }
  try {
    for await (const o of feedObjects(one())) return o.kind === 'meta' ? buildDate(JSON.parse(o.text)) : null;
  } catch { /* the prefix always ends early */ }
  return null;
}

export async function peekBuiltAt(fetchFn: Fetch, url: string): Promise<number | null> {
  const bytes = await prefix(fetchFn, url);
  return bytes ? builtAtFromPrefix(bytes) : null;
}

export const utcDate = (ms: number) => new Date(ms).toISOString().slice(0, 10);

/** Each file's lastBuildDate when all of them are from `today` (UTC); otherwise the reason to stop. */
export async function dayReady(fetchFn: Fetch, base: string, names: readonly string[], today: string): Promise<{ ready: true; builtAt: Record<string, number> } | { ready: false; reason: string }> {
  const builtAt: Record<string, number> = {};
  for (const name of names) {
    const at = await peekBuiltAt(fetchFn, `${base}/${name}.json.zip`);
    if (at === null) return { ready: false, reason: `${name}: the build date cannot be read` };
    if (utcDate(at) !== today) return { ready: false, reason: `${name}: built ${new Date(at).toISOString()}, not today` };
    builtAt[name] = at;
  }
  return { ready: true, builtAt };
}

/** After the full read: 'stale' = a file is not from today (write nothing, exit 0). A full file whose date differs from its peek has changed: an error. */
export function checkFull(peeked: Record<string, number>, full: Record<string, number>, today: string): 'ok' | 'stale' {
  for (const [name, at] of Object.entries(full)) if (at !== peeked[name]) throw new Error(`${name}: the file changed during the run (its build date differs from the peek)`);
  return Object.values(full).every((at) => utcDate(at) === today) ? 'ok' : 'stale';
}
