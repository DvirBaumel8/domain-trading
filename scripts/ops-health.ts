// CR-ops-github-actions-monitors: the daily health ping (.github/workflows/ops-health.yml). Read-only, no token, no secret.
// `node scripts/ops-health.ts api`: GET /health/ping on the API (the Oracle VM since 19 Dec 2026; the tries still allow a slow start)
//   and passes on a 200 with `status: "ok"`. `/health` and `/report` need a token, so they are not read (no secret in this job).
// `node scripts/ops-health.ts avc`: GET the AI Visibility Check `/health`, passes on a 200 with `"ok": true`.
// Exit 0 = pass, 1 = fail; the reason and the numbers go to $GITHUB_STEP_SUMMARY (or stdout). Self-contained: Node's own fetch only.
import { appendFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export const API_BASE = 'https://domain-trading-api.92.4.213.108.sslip.io';
export const AVC_BASE = 'https://check.answertrackerai.com';

export type Fetch = (url: string, init: RequestInit) => Promise<Response>;
export interface Tries {
  /** Total time for all tries of one check, ms. */
  budgetMs: number;
  /** One try at most, ms. */
  tryMs: number;
  /** Waits between tries, ms; the last one repeats. */
  backoffMs: readonly number[];
}
/** The API: up to ~4 minutes, 70 s a try (a cold start is up to ~60 s). */
export const API_TRIES: Tries = { budgetMs: 240_000, tryMs: 70_000, backoffMs: [5_000, 10_000, 20_000, 40_000] };
/** AVC never sleeps: 3 short tries. */
export const AVC_TRIES: Tries = { budgetMs: 90_000, tryMs: 20_000, backoffMs: [5_000, 10_000] };

export interface Result { ok: boolean; url: string; tries: number; ms: number | null; lines: string[] }
interface Answer { status: number; body: unknown; ms: number }

/** One GET with a timeout; the JSON body, or null when it is not JSON. Throws on a network error or the timeout. */
async function getJson(fetchFn: Fetch, url: string, timeoutMs: number): Promise<Answer> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  const t0 = performance.now();
  try {
    const res = await fetchFn(url, { redirect: 'error', headers: { accept: 'application/json' }, signal: ctrl.signal });
    const text = await res.text();
    let body: unknown = null;
    try { body = JSON.parse(text); } catch { /* not JSON */ }
    return { status: res.status, body, ms: Math.round(performance.now() - t0) };
  } finally {
    clearTimeout(timer);
  }
}

const field = (body: unknown, key: string): unknown => (body !== null && typeof body === 'object' ? (body as Record<string, unknown>)[key] : undefined);

/** GETs `url` until `good` says yes or the budget is used. A wrong answer is retried too (a waking server can answer 502/503). */
async function poll(fetchFn: Fetch, url: string, tries: Tries, sleep: (ms: number) => Promise<void>, good: (a: Answer) => string | null): Promise<Result & { last: Answer | null }> {
  const start = Date.now();
  let n = 0;
  let reason = 'no try';
  let answered: string | null = null; // the last wrong answer outranks a later timeout or network error
  let last: Answer | null = null;
  for (;;) {
    const left = tries.budgetMs - (Date.now() - start);
    if (left <= 0) break;
    n++;
    try {
      last = await getJson(fetchFn, url, Math.min(tries.tryMs, left));
      const why = good(last);
      if (why === null) return { ok: true, url, tries: n, ms: last.ms, lines: [], last };
      reason = answered = why;
    } catch (e) {
      reason = (e as Error).name === 'AbortError' ? `no answer within ${Math.round(Math.min(tries.tryMs, left) / 1000)} s` : `network error: ${(e as Error).message}`;
    }
    const wait = Math.min(tries.backoffMs[Math.min(n - 1, tries.backoffMs.length - 1)] ?? 0, tries.budgetMs - (Date.now() - start));
    if (wait <= 0) break;
    await sleep(wait);
  }
  return { ok: false, url, tries: n, ms: null, lines: [`FAIL ${url}: ${answered ?? reason} (after ${n} tries)`], last };
}

const realSleep = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

/** The API: GET /health/ping must answer 200 with status "ok"; records version, commit and the response time. */
export async function checkApi(base: string, fetchFn: Fetch = fetch, tries: Tries = API_TRIES, sleep = realSleep): Promise<Result> {
  const r = await poll(fetchFn, `${base.replace(/\/$/, '')}/health/ping`, tries, sleep, (a) =>
    a.status !== 200 ? `HTTP ${a.status}` : field(a.body, 'status') !== 'ok' ? `status is ${JSON.stringify(field(a.body, 'status') ?? null)}, not "ok"` : null);
  if (!r.ok) return r;
  const str = (k: string) => { const v = field(r.last!.body, k); return typeof v === 'string' ? v : 'unknown'; };
  return { ...r, lines: [`PASS ${r.url}: status ok, version ${str('version')}, commit ${str('commit')}, response ${r.ms} ms, tries ${r.tries}`] };
}

/** AVC: GET /health must answer 200 with "ok": true. Nothing else in the body is read. */
export async function checkAvc(base: string, fetchFn: Fetch = fetch, tries: Tries = AVC_TRIES, sleep = realSleep): Promise<Result> {
  const r = await poll(fetchFn, `${base.replace(/\/$/, '')}/health`, tries, sleep, (a) =>
    a.status !== 200 ? `HTTP ${a.status}` : field(a.body, 'ok') !== true ? '"ok" is not true' : null);
  return r.ok ? { ...r, lines: [`PASS ${r.url}: ok true, response ${r.ms} ms, tries ${r.tries}`] } : r;
}

/** Writes the lines to the job summary (or stdout) and returns the exit code. */
export function report(title: string, r: Result, summary = process.env.GITHUB_STEP_SUMMARY): number {
  const text = [`### ${title} (${new Date().toISOString()})`, '', ...r.lines.map((l) => `- ${l}`), ''].join('\n');
  console.log(text);
  if (summary) appendFileSync(summary, `${text}\n`);
  return r.ok ? 0 : 1;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const which = process.argv[2];
  if (which === 'api') process.exitCode = report('API health', await checkApi(process.env.OPS_API_BASE || API_BASE));
  else if (which === 'avc') process.exitCode = report('AVC health', await checkAvc(process.env.OPS_AVC_BASE || AVC_BASE));
  else { console.error('usage: node scripts/ops-health.ts api|avc'); process.exitCode = 2; }
}
