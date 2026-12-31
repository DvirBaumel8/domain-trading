// The weekly check (docs/contract/ops-monitors.md): is something filling up, getting slower, or known to be unsafe?
// `npm run weekly-check` measures, compares with the weeks before in ops/weekly.jsonl, prints a table and adds one row. Read-only everywhere else.
import { execFileSync } from 'node:child_process';
import { appendFileSync, existsSync, readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { AVC_BASE, GHL_BASE, LETTERS_BASE } from './ops-health.js';

const HISTORY = 'ops/weekly.jsonl';
const SITES: Record<string, string> = {
  letters_ms: `${LETTERS_BASE}/`, letters_order_ms: `${LETTERS_BASE}/letter`, avc_ms: `${AVC_BASE}/`, ghl_ms: `${GHL_BASE}/health`,
};
export type Numbers = Record<string, number | null>;
export interface Row { day: string; numbers: Numbers }

/** A number past its limit is always looked at. `min` = too little of it. */
export const LIMITS: Record<string, { max?: number; min?: number }> = {
  disk_free_gb: { min: 8 }, disk_used_percent: { max: 80 }, orders_mb: { max: 2500 }, visits_mb: { max: 500 }, memory_mb: { max: 1500 }, slow_page_ms: { max: 300 },
  letters_ms: { max: 1500 }, letters_order_ms: { max: 1500 }, avc_ms: { max: 2000 }, ghl_ms: { max: 1500 },
  failed_runs: { max: 3 }, holes_high: { max: 0 }, usps_prices_changed: { max: 0 },
};
/** Smaller changes than this are noise, whatever their share. */
const step = (name: string): number => (name.endsWith('_ms') ? 200 : name.endsWith('_mb') ? 50 : name.endsWith('_min') ? 2 : 5);

export const middle = (all: number[]): number | null => (all.length ? [...all].sort((a, b) => a - b)[Math.floor(all.length / 2)]! : null);

/** Why a number needs a look, or ''. */
export function why(name: string, now: number | null, before: (number | null | undefined)[]): string {
  if (now === null) return 'could not be read';
  const limit = LIMITS[name];
  if (limit?.max !== undefined && now > limit.max) return `over ${limit.max}`;
  if (limit?.min !== undefined && now < limit.min) return `under ${limit.min}`;
  const usual = middle(before.filter((x): x is number => typeof x === 'number'));
  if (usual === null) return '';
  const change = limit?.min !== undefined ? usual - now : now - usual;
  return change > step(name) && change > 0.5 * usual ? `was ${usual}` : '';
}

export function table(row: Row, history: Row[]): string {
  const past = history.slice(-4);
  return Object.entries(row.numbers).map(([name, now]) => {
    const reason = why(name, now, past.map((r) => r.numbers[name]));
    return `${reason ? 'LOOK' : 'ok  '} ${name.padEnd(28)} ${String(now ?? '-').padStart(8)}  ${reason || `last: ${past.at(-1)?.numbers[name] ?? '-'}`}`;
  }).join('\n');
}

async function speed(url: string): Promise<number | null> {
  const took: number[] = [];
  for (let i = 0; i < 8; i++) {
    const t0 = performance.now();
    try {
      const res = await fetch(url, { signal: AbortSignal.timeout(20_000) });
      await res.arrayBuffer();
      if (res.ok && i > 0) took.push(Math.round(performance.now() - t0)); // the first one also opens the connection
    } catch { /* counted as missing */ }
  }
  return took.length > 3 ? middle(took) : null;
}

function run(cmd: string, args: string[]): string {
  try { return execFileSync(cmd, args, { encoding: 'utf8', maxBuffer: 1e8, stdio: ['ignore', 'pipe', 'ignore'] }); }
  catch (e) { return String((e as { stdout?: string }).stdout ?? ''); } // npm audit exits 1 when it finds something
}
const json = (text: string): any => { try { return JSON.parse(text); } catch { return null; } };

/** 1 when the USPS price list has another first day than the one our pages were written from (`letters/articles.py`), null when either is not found. */
export function changed(list: string, ours: string): number | null {
  const [now, then] = [/Effective\s+(\w+ \d+, \d{4})/.exec(list.replace(/<[^>]+>|&nbsp;/g, ' ').replace(/\s+/g, ' '))?.[1], /"(\w+ \d+, \d{4})"\s+# EFFECTIVE/.exec(ours)?.[1]];
  return now && then ? Number(now !== then) : null;
}

async function measure(): Promise<Numbers> {
  const out: Numbers = {};
  for (const [name, url] of Object.entries(SITES)) out[name] = await speed(url);
  const health = await fetch(`${LETTERS_BASE}/health`, { signal: AbortSignal.timeout(20_000) }).then((r) => r.json() as Promise<any>).catch(() => null);
  for (const name of ['disk_free_gb', 'disk_used_percent', 'orders_mb', 'visits_mb', 'memory_mb', 'slow_page_ms']) out[name] = health?.room?.[name] ?? null;

  const since = new Date(Date.now() - 7 * 86_400_000).toISOString().slice(0, 10);
  const runs: any[] = [];
  let read = true;
  for (let page = 1; page <= 10; page++) { // GitHub shows at most 1,000
    const got = json(run('gh', ['api', `repos/dvirbaumel8/domain-trading/actions/runs?branch=main&status=completed&created=>=${since}&per_page=100&page=${page}`]))?.workflow_runs;
    if (!got) { read = false; break; }
    runs.push(...got);
    if (got.length < 100) break;
  }
  out.failed_runs = read ? runs.filter((r) => r.conclusion === 'failure').length : null;
  for (const name of ['ci', 'letters-tests', 'avc-tests', 'ghl-app-tests', 'apify-actors']) {
    const took = runs.filter((r) => r.name === name && r.conclusion === 'success').map((r) => Math.round((Date.parse(r.updated_at) - Date.parse(r.run_started_at)) / 6000) / 10);
    if (took.length) out[`${name}_min`] = middle(took);
  }
  const audit = json(run('npm', ['audit', '--json']))?.metadata?.vulnerabilities;
  out.usps_prices_changed = await fetch('https://pe.usps.com/text/dmm300/Notice123.htm', { signal: AbortSignal.timeout(20_000) }).then((r) => r.text())
    .then((list) => changed(list, readFileSync('letters/articles.py', 'utf8'))).catch(() => null);
  out.holes_high = audit ? audit.high + audit.critical : null;
  out.repo_mb = Math.round(run('git', ['ls-files', '-z']).split('\0').reduce((sum, f) => sum + (f && existsSync(f) ? readFileSync(f).length : 0), 0) / 1e5) / 10;
  return out;
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const history: Row[] = existsSync(HISTORY) ? readFileSync(HISTORY, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l) as Row) : [];
  const day = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jerusalem' }).format(new Date());
  const row: Row = { day, numbers: await measure() };
  console.log(table(row, history.filter((r) => r.day !== day)));
  if (!history.some((r) => r.day === day)) appendFileSync(HISTORY, `${JSON.stringify(row)}\n`);
}
