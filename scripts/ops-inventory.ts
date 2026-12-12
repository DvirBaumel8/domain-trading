// CR-ops-github-actions-monitors: the daily GoDaddy inventory save (.github/workflows/ops-inventory.yml).
// Saves GoDaddy's 5 public inventory zips unchanged plus manifest.json into OUT_DIR; the workflow uploads that folder as the run
// artifact `godaddy-inventory-<day>` (90 days). It fetches GoDaddy on its own, apart from the pre-filter (different files, no shared state).
// Exit 0: saved, already saved for the day, or not built yet (before 20:00 UTC). Exit 1: a file is missing, empty, not a zip or stale,
// each named. Self-contained: Node's own fetch, crypto and fs; no package, no secret (GITHUB_TOKEN only to list this repo's artifacts).
import { createHash } from 'node:crypto';
import { appendFileSync, createWriteStream, mkdirSync, writeFileSync } from 'node:fs';
import { open } from 'node:fs/promises';
import { join } from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import type { ReadableStream as NodeReadableStream } from 'node:stream/web';
import { pathToFileURL } from 'node:url';

export const BASE = 'https://inventory.auctions.godaddy.com';
export const FILES = ['all_biddable_auctions', 'all_expiring_auctions', 'all_listings_ending_today', 'auctions_ending_today', 'closeout_listings'] as const;
export const ARTIFACT_PREFIX = 'godaddy-inventory-';
/** GoDaddy builds the files at about 14:45 UTC. From 15:00 UTC the expected day is today, before that yesterday. */
const BUILT_BY_HOUR = 15;
/** A missing or late build is "not ready" (green) from 14:00 to 20:00 UTC; outside that window it is a failure (red). */
const WAIT_FROM_HOUR = 14;
const WAIT_UNTIL_HOUR = 20;

export type Fetch = (url: string, init: RequestInit) => Promise<Response>;

export const utcDay = (ms: number) => new Date(ms).toISOString().slice(0, 10);
export function expectedDay(now: number): string {
  return new Date(now).getUTCHours() >= BUILT_BY_HOUR ? utcDay(now) : utcDay(now - 86_400_000);
}
/** ISO 8601 in Asia/Jerusalem with its offset (the repo's time convention; same as src/core/dates.ts toJerusalemIso). */
export function jerusalemIso(ms: number): string {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Jerusalem', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' })
    .formatToParts(new Date(ms)).map((x) => [x.type, x.value])) as Record<string, string>;
  const off = Math.round((Date.UTC(+p.year!, +p.month! - 1, +p.day!, +p.hour!, +p.minute!, +p.second!) - Math.floor(ms / 1000) * 1000) / 60_000);
  const hh = String(Math.floor(Math.abs(off) / 60)).padStart(2, '0');
  const mm = String(Math.abs(off) % 60).padStart(2, '0');
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}:${p.second}${off >= 0 ? '+' : '-'}${hh}:${mm}`;
}
const inWaitWindow = (now: number) => { const h = new Date(now).getUTCHours(); return h >= WAIT_FROM_HOUR && h < WAIT_UNTIL_HOUR; };
/** The UTC day of an HTTP Last-Modified header, or null. */
export function lastModifiedDay(header: string | null): string | null {
  const t = header ? Date.parse(header) : NaN;
  return Number.isNaN(t) ? null : utcDay(t);
}

/** Null when the bytes look like a whole zip: the end-of-central-directory record is in the tail and points at a central directory. */
export function zipProblem(head: Uint8Array, tail: Uint8Array, size: number): string | null {
  if (size < 22) return 'not a valid zip (too short)';
  const t = Buffer.from(tail.buffer, tail.byteOffset, tail.length);
  let at = -1;
  for (let i = t.length - 22; i >= 0; i--) if (t.readUInt32LE(i) === 0x06054b50) { at = i; break; }
  if (at < 0) return 'not a valid zip (no end-of-central-directory record)';
  const entries = t.readUInt16LE(at + 10);
  const cdSize = t.readUInt32LE(at + 12);
  const cdOffset = t.readUInt32LE(at + 16);
  const eocdPos = size - t.length + at;
  if (cdOffset !== 0xffffffff && cdOffset + cdSize > eocdPos) return 'not a valid zip (the central directory is outside the file)';
  if (entries === 0) return 'not a valid zip (no entries)';
  const h = Buffer.from(head.buffer, head.byteOffset, head.length);
  if (h.length < 4 || h.readUInt32LE(0) !== 0x04034b50) return 'not a valid zip (no local file header at the start)';
  return null;
}

/** Reads the first 4 bytes and the last 64 KiB + 22 bytes of a saved file and checks it. */
export async function zipFileProblem(path: string): Promise<string | null> {
  const fh = await open(path, 'r');
  try {
    const size = (await fh.stat()).size;
    const head = Buffer.alloc(Math.min(4, size));
    await fh.read(head, 0, head.length, 0);
    const tail = Buffer.alloc(Math.min(size, 65_535 + 22));
    await fh.read(tail, 0, tail.length, size - tail.length);
    return zipProblem(head, tail, size);
  } finally {
    await fh.close();
  }
}

export interface Saved { name: string; file: string; url: string; bytes: number; sha256: string; last_modified: string | null }
export interface Outcome { kind: 'saved' | 'already' | 'not_ready' | 'failed'; day: string | null; lines: string[]; files: Saved[] }
export interface Deps {
  base?: string;
  outDir: string;
  now?: () => number;
  fetchFn?: Fetch;
  /** True when this repo already has a live artifact of that name. */
  artifactExists?: (name: string) => Promise<boolean>;
}

/** The Last-Modified of each file from a HEAD request: no download. */
async function peek(fetchFn: Fetch, url: string): Promise<{ status: number | null; lastModified: string | null; error?: string }> {
  try {
    const res = await fetchFn(url, { method: 'HEAD', redirect: 'error', signal: AbortSignal.timeout(30_000) });
    return { status: res.status, lastModified: res.headers.get('last-modified') };
  } catch (e) {
    return { status: null, lastModified: null, error: (e as Error).message };
  }
}

/** Streams one file to disk, hashing it on the way. */
async function download(fetchFn: Fetch, url: string, path: string): Promise<{ status: number; lastModified: string | null; bytes: number; sha256: string }> {
  const res = await fetchFn(url, { redirect: 'error', signal: AbortSignal.timeout(15 * 60_000) });
  if (res.status !== 200 || !res.body) { await res.body?.cancel(); return { status: res.status, lastModified: null, bytes: 0, sha256: '' }; }
  const hash = createHash('sha256');
  let bytes = 0;
  await pipeline(Readable.fromWeb(res.body as unknown as NodeReadableStream<Uint8Array>), async function* (src: AsyncIterable<Buffer>) {
    for await (const chunk of src) { hash.update(chunk); bytes += chunk.length; yield chunk; }
  }, createWriteStream(path));
  return { status: 200, lastModified: res.headers.get('last-modified'), bytes, sha256: hash.digest('hex') };
}

export async function saveInventory(deps: Deps): Promise<Outcome> {
  const base = (deps.base ?? BASE).replace(/\/$/, '');
  const now = (deps.now ?? Date.now)();
  const fetchFn = deps.fetchFn ?? fetch;
  const expected = expectedDay(now);
  const url = (name: string) => `${base}/${name}.json.zip`;

  // 1. Which day do the files hold? HEAD only.
  const peeks = await Promise.all(FILES.map(async (name) => ({ name, ...(await peek(fetchFn, url(name))) })));
  const days = peeks.map((p) => (p.status === 200 ? lastModifiedDay(p.lastModified) : null));
  const known = days.filter((d): d is string => d !== null);
  const newest = known.length ? known.reduce((a, b) => (a > b ? a : b)) : expected;
  const target = newest > expected ? newest : expected;
  const peekProblems = peeks.flatMap((p, i) => {
    if (p.status === null) return [`${p.name}: missing (${p.error})`];
    if (p.status !== 200) return [`${p.name}: missing (HTTP ${p.status})`];
    if (days[i] === null) return [`${p.name}: no readable Last-Modified (${JSON.stringify(p.lastModified)})`];
    if (days[i]! < target) return [`${p.name}: stale, Last-Modified ${p.lastModified} is before ${target} (UTC)`];
    return [];
  });
  if (peekProblems.length) {
    if (inWaitWindow(now)) return { kind: 'not_ready', day: target, lines: [`not ready: the files for ${target} are not all built yet`, ...peekProblems], files: [] };
    return { kind: 'failed', day: target, lines: peekProblems, files: [] };
  }
  const day = target;

  // 2. Saved already today? Then nothing to do.
  if (deps.artifactExists && (await deps.artifactExists(`${ARTIFACT_PREFIX}${day}`))) {
    return { kind: 'already', day, lines: [`already saved: artifact ${ARTIFACT_PREFIX}${day} exists`], files: [] };
  }

  // 3. Download, check, write the manifest.
  mkdirSync(deps.outDir, { recursive: true });
  const files: Saved[] = [];
  const problems: string[] = [];
  for (const name of FILES) {
    const file = `${name}.json.zip`;
    const path = join(deps.outDir, file);
    let got;
    try { got = await download(fetchFn, url(name), path); } catch (e) { problems.push(`${name}: download failed (${(e as Error).message})`); continue; }
    if (got.status !== 200) { problems.push(`${name}: missing (HTTP ${got.status})`); continue; }
    files.push({ name, file, url: url(name), bytes: got.bytes, sha256: got.sha256, last_modified: got.lastModified });
    if (got.bytes === 0) { problems.push(`${name}: empty (0 bytes)`); continue; }
    const zip = await zipFileProblem(path);
    if (zip) problems.push(`${name}: ${zip}`);
    const lm = lastModifiedDay(got.lastModified);
    if (lm === null) problems.push(`${name}: no readable Last-Modified (${JSON.stringify(got.lastModified)})`);
    else if (lm !== day) problems.push(`${name}: Last-Modified ${got.lastModified} is not ${day} (UTC)`);
  }
  writeFileSync(join(deps.outDir, 'manifest.json'), `${JSON.stringify({ day, source: base, saved_at: jerusalemIso(Date.now()), files }, null, 2)}\n`);
  if (problems.length) return { kind: 'failed', day, lines: problems, files };
  return { kind: 'saved', day, lines: files.map((f) => `${f.name}: ${f.bytes} bytes, sha256 ${f.sha256}, Last-Modified ${f.last_modified}`), files };
}

/** Lists this repo's artifacts by name through the GitHub REST API. An error counts as "not saved" (a second copy is harmless). */
export function githubArtifactExists(env: NodeJS.ProcessEnv = process.env, fetchFn: Fetch = fetch): ((name: string) => Promise<boolean>) | undefined {
  const token = env.GITHUB_TOKEN;
  const repo = env.GITHUB_REPOSITORY;
  if (!token || !repo) return undefined;
  const api = (env.GITHUB_API_URL || 'https://api.github.com').replace(/\/$/, '');
  return async (name) => {
    try {
      const res = await fetchFn(`${api}/repos/${repo}/actions/artifacts?name=${encodeURIComponent(name)}&per_page=100`, {
        headers: { authorization: `Bearer ${token}`, accept: 'application/vnd.github+json', 'x-github-api-version': '2022-11-28' },
        signal: AbortSignal.timeout(30_000),
      });
      if (res.status !== 200) { console.log(`artifact list: HTTP ${res.status}, saving anyway`); return false; }
      const body = (await res.json()) as { artifacts?: { name?: string; expired?: boolean }[] };
      return (body.artifacts ?? []).some((a) => a.name === name && a.expired !== true);
    } catch (e) {
      console.log(`artifact list failed (${(e as Error).message}), saving anyway`);
      return false;
    }
  };
}

const TITLE: Record<Outcome['kind'], string> = { saved: 'saved', already: 'already saved', not_ready: 'not ready', failed: 'FAILED' };

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const outDir = process.env.OUT_DIR || 'godaddy-inventory';
  const o = await saveInventory({ base: process.env.OPS_GODADDY_BASE || BASE, outDir, artifactExists: githubArtifactExists() });
  const text = [`### GoDaddy inventory ${o.day ?? ''}: ${TITLE[o.kind]}`, '', ...o.lines.map((l) => `- ${l}`), ''].join('\n');
  console.log(text);
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${text}\n`);
  if (o.kind === 'saved' && process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `artifact=${ARTIFACT_PREFIX}${o.day}\ndir=${outDir}\n`);
  process.exitCode = o.kind === 'failed' ? 1 : 0;
}
