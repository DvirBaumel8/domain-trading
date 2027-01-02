// CR-live-manifest-and-drift-check-2026-12-19: live state vs ops/live-manifest.json (.github/workflows/live-drift.yml).
// Read-only: GETs on an allow-list only (the public Apify Store API, the domain API /health/ping, the letters site /health), no token, no secret, no retry loop.
// `node scripts/live-drift-check.ts [--manifest ops/live-manifest.json] [--usage-dir DIR | --usage FILE] [--chrome-manifest chrome-ext/manifest.json]`
// The usage file (apify-usage branch, written by apify-usage.yml with its own token) gives isPublic, id and build for every actor,
// private ones included. AVC and GHL SHAs are not readable from outside (by design): those rows say NOT CHECKED FROM CI, and
// ops/host-version-check.sh reads them on the VM. Statuses: MATCH, MISMATCH, KNOWN DRIFT (labelled in the manifest), UNKNOWN (could
// not read; a warning, never a match), NOT CHECKED. Exit 1 on any MISMATCH or KNOWN DRIFT (fail loudly), 2 on a bad manifest, else 0.
import { execFileSync } from 'node:child_process';
import { appendFileSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

export const STORE_URL = 'https://api.apify.com/v2/store?username=looped_kite&limit=100';
export const APIFY_USER = 'looped_kite';
const TRY_MS = 20_000;
const TRIES = 2; // one retry after a short wait, never more
const STALE_DAYS = 2; // a usage file older than this is not live state

export type Fetch = (url: string, init: RequestInit) => Promise<Response>;
export type Status = 'MATCH' | 'MISMATCH' | 'KNOWN DRIFT' | 'UNKNOWN' | 'NOT CHECKED';
export interface Row { surface: string; field: string; expected: string; live: string; status: Status; note?: string }

export interface KnownDrift { field: string; live_recorded?: string; reason: string; since?: string }
export interface Entry {
  key: string;
  surface: 'apify-actor' | 'domain-api' | 'avc' | 'ghl-app' | 'ghl-audit-app' | 'chrome-extension' | 'letters';
  name: string;
  actor_id?: string;
  host?: string;
  expected_public: boolean;
  expected_build?: string;
  expected_version?: string;
  /** A SHA, or "main" for a site that deploys itself: then the live code must equal main in its paths. */
  expected_commit?: string;
  known_drift?: KnownDrift[];
  note?: string;
}
export interface Manifest { schema: string; entries: Entry[] }

export interface UsageActor { id?: string; name?: string; isPublic?: boolean | null; build?: string | null }
export interface Usage { date?: string; actors?: UsageActor[] }

/** The HTTP allow-list: https only, a known host, never a checkout or redirect path, never Polar. */
export function allowedUrl(url: string, hosts: readonly string[]): boolean {
  const low = url.toLowerCase();
  if (low.includes('/go/') || low.includes('polar.sh') || low.includes('/r/')) return false;
  let u: URL;
  try { u = new URL(url); } catch { return false; }
  return u.protocol === 'https:' && hosts.includes(u.hostname) && !u.username && !u.password;
}

/** One GET (at most TRIES tries, TRY_MS each, no auth header); the JSON body, or the reason it could not be read. */
async function getJson(fetchFn: Fetch, url: string, hosts: readonly string[], sleep: (ms: number) => Promise<void>): Promise<{ body: unknown } | { error: string }> {
  if (!allowedUrl(url, hosts)) return { error: 'refused by the allow-list' };
  let reason = 'no try';
  for (let n = 1; n <= TRIES; n++) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), TRY_MS);
    try {
      const res = await fetchFn(url, { redirect: 'error', headers: { accept: 'application/json' }, signal: ctrl.signal });
      const text = await res.text();
      if (res.status !== 200) { reason = `HTTP ${res.status}`; if (res.status < 500 && res.status !== 429) break; }
      else {
        try { return { body: JSON.parse(text) }; } catch { reason = 'not JSON'; break; }
      }
    } catch (e) {
      reason = (e as Error).name === 'AbortError' ? `no answer within ${TRY_MS / 1000} s` : 'network error';
    } finally {
      clearTimeout(timer);
    }
    if (n < TRIES) await sleep(5_000);
  }
  return { error: reason };
}

const obj = (v: unknown): Record<string, unknown> => (v !== null && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : {});
const str = (v: unknown): string | null => (typeof v === 'string' && v.trim() ? v.trim() : typeof v === 'number' ? String(v) : null);
const sameCommit = (a: string, b: string) => { const x = a.toLowerCase(); const y = b.toLowerCase(); return Math.min(x.length, y.length) >= 7 && (x.startsWith(y) || y.startsWith(x)); };
const isUnknown = (v: string | undefined) => v === undefined || v === '' || v.toLowerCase() === 'unknown';

/** Checks the manifest's shape; returns the problems (empty = fine). */
export function manifestProblems(m: unknown): string[] {
  const out: string[] = [];
  const mm = obj(m);
  if (mm.schema !== 'live-manifest/1') out.push('schema is not live-manifest/1');
  if (!Array.isArray(mm.entries) || mm.entries.length === 0) return [...out, 'entries missing'];
  const keys = new Set<string>();
  for (const e of mm.entries as Entry[]) {
    if (!e.key || keys.has(e.key)) out.push(`duplicate or empty key ${e.key}`);
    keys.add(e.key);
    if (typeof e.expected_public !== 'boolean') out.push(`${e.key}: expected_public must be true or false`);
    if (e.surface === 'apify-actor' && (!e.actor_id || !e.name || e.expected_build === undefined)) out.push(`${e.key}: actor needs name, actor_id, expected_build`);
    for (const d of e.known_drift ?? []) if (!d.field || !d.reason) out.push(`${e.key}: known_drift needs field and reason`);
  }
  return out;
}

/** One compared value: MATCH, or MISMATCH (KNOWN DRIFT when the manifest labels that field), or UNKNOWN when either side is unknown. */
function compare(e: Entry, field: string, expected: string | undefined, live: string | null, same: (a: string, b: string) => boolean, why?: string): Row {
  const surface = e.surface === 'apify-actor' ? `apify ${e.name}` : e.name;
  const drift = e.known_drift?.find((d) => d.field === field);
  if (live === null && drift?.live_recorded) { // a labelled drift stays loud even on a day the live value cannot be read
    return { surface, field, expected: expected ?? 'unknown', live: `${drift.live_recorded} (recorded${drift.since ? ` since ${drift.since}` : ''}; not read live: ${why ?? 'unreadable'})`, status: 'KNOWN DRIFT', note: drift.reason };
  }
  if (live === null) return { surface, field, expected: expected ?? 'unknown', live: 'unknown', status: 'UNKNOWN', note: why ?? 'could not be read' };
  if (isUnknown(expected)) return { surface, field, expected: 'unknown', live, status: 'UNKNOWN', note: 'expected value not recorded in the manifest' };
  if (same(expected!, live)) return { surface, field, expected: expected!, live, status: 'MATCH' };
  return drift
    ? { surface, field, expected: expected!, live, status: 'KNOWN DRIFT', note: drift.reason }
    : { surface, field, expected: expected!, live, status: 'MISMATCH' };
}

export interface Inputs {
  manifest: Manifest;
  usage: Usage | null;
  usageWhy?: string; // why the usage file is missing
  chromeVersion: string | null;
  /** Does this live commit hold the same code as main for that site? null = cannot tell. */
  codeOnMain?: (sha: string, surface: string) => boolean | null;
  today: string; // YYYY-MM-DD, Asia/Jerusalem
  fetchFn?: Fetch;
  sleep?: (ms: number) => Promise<void>;
}

/** Days between two YYYY-MM-DD dates. */
const daysBetween = (a: string, b: string) => Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86_400_000);

export async function check(inp: Inputs): Promise<Row[]> {
  const fetchFn = inp.fetchFn ?? fetch;
  const sleep = inp.sleep ?? ((ms: number) => new Promise<void>((r) => setTimeout(r, ms)));
  const entries = inp.manifest.entries;
  const hosts = ['api.apify.com', ...entries.filter((e) => (e.surface === 'domain-api' || e.surface === 'letters') && e.host).map((e) => e.host!)];
  const rows: Row[] = [];

  // The usage file: fresh enough to stand for live state?
  let usage: Map<string, UsageActor> | null = null;
  let usageWhy = inp.usageWhy ?? 'no usage file';
  if (inp.usage) {
    const d = str(inp.usage.date);
    if (!d || !/^\d{4}-\d{2}-\d{2}$/.test(d)) usageWhy = 'usage file has no date';
    else if (daysBetween(d, inp.today) > STALE_DAYS) usageWhy = `usage file ${d} is older than ${STALE_DAYS} days`;
    else if (!Array.isArray(inp.usage.actors)) usageWhy = 'usage file has no actors list';
    else usage = new Map(inp.usage.actors.filter((a) => str(a.name)).map((a) => [str(a.name)!, a]));
  }

  // The public Store list.
  let store: Set<string> | null = null;
  let storeWhy = '';
  const s = await getJson(fetchFn, STORE_URL, hosts, sleep);
  if ('error' in s) storeWhy = `Store API: ${s.error}`;
  else {
    const items = obj(obj(s.body).data).items;
    if (!Array.isArray(items)) storeWhy = 'Store API: no items list';
    else store = new Set(items.map(obj).filter((i) => i.username === undefined || i.username === APIFY_USER).map((i) => str(i.name)).filter((n): n is string => n !== null));
  }

  const actors = entries.filter((e) => e.surface === 'apify-actor');
  for (const e of actors) {
    const surface = `apify ${e.name}`;
    const u = usage?.get(e.name);
    if (usage && !u) { // the usage file lists every actor of the account, private ones included
      rows.push({ surface, field: 'present', expected: 'yes', live: 'missing from the usage file', status: 'MISMATCH', note: 'in the manifest but not among the live actors' });
      continue;
    }
    // public: the usage file first; else the Store list, which proves "public" but cannot prove "private".
    let livePublic: string | null = null;
    let why: string | undefined;
    if (u && typeof u.isPublic === 'boolean') livePublic = String(u.isPublic);
    else if (store?.has(e.name)) livePublic = 'true';
    else if (store && e.expected_public) livePublic = 'false';
    else why = [u ? 'the usage file has no isPublic' : usageWhy, store ? 'not in the public Store list; private state needs the usage file' : storeWhy].filter(Boolean).join('; ');
    rows.push(compare(e, 'public', String(e.expected_public), livePublic, (a, b) => a === b, why));
    if (store && u && typeof u.isPublic === 'boolean' && u.isPublic !== store.has(e.name)) {
      rows.push({ surface, field: 'public (Store list)', expected: String(u.isPublic), live: String(store.has(e.name)), status: 'MISMATCH', note: 'the Store list and the usage file disagree' });
    }
    if (u && str(u.id) && str(u.id) !== e.actor_id) rows.push({ surface, field: 'actor id', expected: e.actor_id!, live: str(u.id)!, status: 'MISMATCH' });
    rows.push(compare(e, 'build', e.expected_build, u ? str(u.build) : null, (a, b) => a === b,
      u ? 'build unknown: the usage file has no build number' : `build unknown: ${usageWhy}`));
  }
  // Live actors the manifest does not know.
  const known = new Set(actors.map((e) => e.name));
  for (const n of [...(store ?? [])].filter((n) => !known.has(n)).sort()) {
    rows.push({ surface: `apify ${n}`, field: 'in manifest', expected: 'yes', live: 'public on the Store, not in the manifest', status: 'MISMATCH' });
  }
  for (const n of [...(usage?.keys() ?? [])].filter((n) => !known.has(n) && !store?.has(n)).sort()) {
    rows.push({ surface: `apify ${n}`, field: 'in manifest', expected: 'yes', live: `live (isPublic ${String(usage!.get(n)!.isPublic)}), not in the manifest`, status: 'MISMATCH' });
  }
  if (!store) rows.push({ surface: 'apify Store list', field: 'read', expected: 'readable', live: 'unknown', status: 'UNKNOWN', note: storeWhy });
  if (!usage) rows.push({ surface: 'apify usage file', field: 'read', expected: `not older than ${STALE_DAYS} days`, live: 'unknown', status: 'UNKNOWN', note: usageWhy });

  const commitRow = (e: Entry, live: string | null, why: string): Row => {
    if (e.expected_commit !== 'main' || !live) return compare(e, 'commit', e.expected_commit, live, sameCommit, why);
    const same = /^[0-9a-f]{40}$/.test(live) ? inp.codeOnMain?.(live, e.surface) ?? null : null;
    return compare(e, 'commit', 'main', same === null ? null : same ? 'main' : live, (x, y) => x === y, `cannot compare ${live.slice(0, 8)} with main`);
  };
  for (const e of entries.filter((x) => x.surface !== 'apify-actor')) {
    if (e.surface === 'domain-api') {
      const r = await getJson(fetchFn, `https://${e.host}/health/ping`, hosts, sleep);
      const b = 'error' in r ? null : obj(r.body);
      const why = 'error' in r ? `/health/ping: ${r.error}` : undefined;
      if (e.expected_commit !== 'main') rows.push(compare(e, 'version', e.expected_version, b ? str(b.version) : null, (x, y) => x === y, why ?? 'no version in the answer'));
      rows.push(commitRow(e, b ? str(b.commit) : null, why ?? 'no commit in the answer'));
    } else if (e.surface === 'letters') { // public /health: {"ok": true, "commit": "<sha>"}
      const r = await getJson(fetchFn, `https://${e.host}/health`, hosts, sleep);
      const b = 'error' in r ? null : obj(r.body);
      rows.push(commitRow(e, b ? str(b.commit) : null, 'error' in r ? `/health: ${r.error}` : 'no commit in the answer'));
    } else if (e.surface === 'chrome-extension') {
      rows.push(compare(e, 'version (repo package)', e.expected_version, inp.chromeVersion, (x, y) => x === y, 'chrome-ext/manifest.json not readable'));
      rows.push({ surface: e.name, field: 'public (Web Store)', expected: String(e.expected_public), live: 'not checked', status: 'NOT CHECKED', note: 'no Store item id recorded; the Store has no public API without one' });
    } else {
      rows.push({ surface: e.name, field: 'commit', expected: e.expected_commit ?? 'unknown', live: 'not checked from CI', status: 'NOT CHECKED', note: 'operator-only endpoint by design; run ops/host-version-check.sh on the VM' });
    }
  }
  return rows;
}

const cell = (s: string) => s.replace(/\|/g, '\\|').replace(/\n/g, ' ');

/** The diff table (markdown) and the exit code: 1 on any MISMATCH or KNOWN DRIFT, else 0. */
export function render(rows: Row[], when: string): { text: string; exit: number } {
  const count = (s: Status) => rows.filter((r) => r.status === s).length;
  const bad = count('MISMATCH') + count('KNOWN DRIFT');
  const head = `### Live drift check (${when}): ${bad === 0 ? 'no mismatch' : `${count('MISMATCH')} mismatch, ${count('KNOWN DRIFT')} known drift`}; ${count('UNKNOWN')} unknown, ${count('NOT CHECKED')} not checked, ${count('MATCH')} match`;
  const order: Status[] = ['MISMATCH', 'KNOWN DRIFT', 'UNKNOWN', 'NOT CHECKED', 'MATCH'];
  const sorted = [...rows].sort((a, b) => order.indexOf(a.status) - order.indexOf(b.status));
  const lines = [head, '', '| surface | field | expected | live | status | note |', '|---|---|---|---|---|---|',
    ...sorted.map((r) => `| ${cell(r.surface)} | ${cell(r.field)} | ${cell(r.expected)} | ${cell(r.live)} | ${r.status} | ${cell(r.note ?? '')} |`), ''];
  return { text: lines.join('\n'), exit: bad === 0 ? 0 : 1 };
}

/** The newest YYYY-MM-DD.json in a folder, parsed; or why there is none. */
export function latestUsage(dir: string): { usage: Usage | null; why: string } {
  let names: string[];
  try { names = readdirSync(dir).filter((n) => /^\d{4}-\d{2}-\d{2}\.json$/.test(n)).sort(); } catch { return { usage: null, why: `usage folder ${dir} not readable` }; }
  const last = names.at(-1);
  if (!last) return { usage: null, why: 'no usage file' };
  try { return { usage: JSON.parse(readFileSync(join(dir, last), 'utf8')) as Usage, why: '' }; } catch { return { usage: null, why: `${last} is not JSON` }; }
}

/** What each self-deploying site is built from: the PATHS of deploy/vm/dom-deploy.sh. */
export const DEPLOY_PATHS: Record<string, string[]> = {
  'domain-api': ['src', 'data', 'shared', 'package.json', 'package-lock.json', 'tsconfig.json', 'tsconfig.build.json', 'deploy/domain-api'],
  letters: ['letters', 'libs/py/opslog'],
};

export function codeOnMain(sha: string, surface: string): boolean | null {
  const paths = DEPLOY_PATHS[surface];
  if (!paths) return null;
  try { execFileSync('git', ['diff', '--quiet', sha, 'HEAD', '--', ...paths], { stdio: 'ignore' }); return true; }
  catch (e) { return (e as { status?: number }).status === 1 ? false : null; }
}

export function israelDate(d = new Date()): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jerusalem', year: 'numeric', month: '2-digit', day: '2-digit' }).format(d);
}

function arg(name: string): string | undefined {
  const i = process.argv.indexOf(name);
  return i > 0 ? process.argv[i + 1] : undefined;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  let manifest: Manifest;
  try { manifest = JSON.parse(readFileSync(arg('--manifest') ?? 'ops/live-manifest.json', 'utf8')) as Manifest; } catch { manifest = { schema: '', entries: [] }; }
  const problems = manifestProblems(manifest);
  if (problems.length) { console.error(`bad manifest: ${problems.join('; ')}`); process.exit(2); }
  let usage: Usage | null = null;
  let usageWhy = 'no --usage-dir or --usage given';
  const file = arg('--usage');
  const dir = arg('--usage-dir');
  if (file) { try { usage = JSON.parse(readFileSync(file, 'utf8')) as Usage; } catch { usageWhy = 'usage file not readable'; } }
  else if (dir) ({ usage, why: usageWhy } = latestUsage(dir));
  let chromeVersion: string | null = null;
  try { chromeVersion = str(obj(JSON.parse(readFileSync(arg('--chrome-manifest') ?? 'chrome-ext/manifest.json', 'utf8'))).version); } catch { /* unknown */ }
  const rows = await check({ manifest, usage, usageWhy, chromeVersion, codeOnMain, today: israelDate() });
  const { text, exit } = render(rows, new Date().toISOString());
  console.log(text);
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${text}\n`);
  process.exitCode = exit;
}
