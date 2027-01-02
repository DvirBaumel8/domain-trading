// CR-ops-github-actions-monitors: the daily health ping (.github/workflows/ops-health.yml). Read-only, no token, no secret.
// `node scripts/ops-health.ts api`: GET /health/ping on the API (the Oracle VM since 19 Dec 2026; the tries still allow a slow start)
//   and passes on a 200 with `status: "ok"`. `/health` and `/report` need a token, so they are not read (no secret in this job).
// `node scripts/ops-health.ts avc`: GET the AI Visibility Check `/health`, passes on a 200 with `"ok": true`.
// `node scripts/ops-health.ts ghl`: GET GHL App 1 `/health` (answertrackerai.com), passes on a 200 with `"ok": true`.
// `node scripts/ops-health.ts letters`: GET letterheron.com `/health`, passes on a 200 with `"ok": true` and an empty `attention` (codes and times only, no customer data).
// `node scripts/ops-health.ts domains`: every owned name of data/state.json plus ops/domains-watch.json: public RDAP (Verisign) registrar
//   and expiry against the record, nameservers by DNS-over-HTTPS (dns.google) on the Afternic lander, red near expiry (see DOMAIN_ALERTS).
// Exit 0 = pass, 1 = fail; the reason and the numbers go to $GITHUB_STEP_SUMMARY (or stdout). Self-contained: Node's own fetch only.
import { appendFileSync, readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

export const API_BASE = 'https://domain-trading-api.92.4.213.108.sslip.io';
export const AVC_BASE = 'https://check.answertrackerai.com';
export const GHL_BASE = 'https://answertrackerai.com';
export const LETTERS_BASE = 'https://letterheron.com';
export const RDAP_BASE = 'https://rdap.verisign.com/com/v1/domain/';
export const DOH_BASE = 'https://dns.google/resolve';
/** Nameservers every owned name must use (the Afternic lander). */
export const LANDER_NS = ['ns1.afternic.com', 'ns2.afternic.com'];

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

/** GET <base>/health must answer 200 with "ok": true. Nothing else in the body is read. Used for AVC and GHL App 1. */
async function checkOkTrue(base: string, fetchFn: Fetch, tries: Tries, sleep: (ms: number) => Promise<void>): Promise<Result> {
  const r = await poll(fetchFn, `${base.replace(/\/$/, '')}/health`, tries, sleep, (a) =>
    a.status !== 200 ? `HTTP ${a.status}` : field(a.body, 'ok') !== true ? '"ok" is not true' : null);
  return r.ok ? { ...r, lines: [`PASS ${r.url}: ok true, response ${r.ms} ms, tries ${r.tries}`] } : r;
}
export const checkAvc = (base: string, fetchFn: Fetch = fetch, tries: Tries = AVC_TRIES, sleep = realSleep) => checkOkTrue(base, fetchFn, tries, sleep);
export const checkGhl = (base: string, fetchFn: Fetch = fetch, tries: Tries = AVC_TRIES, sleep = realSleep) => checkOkTrue(base, fetchFn, tries, sleep);

/** Letter Heron: up, and nothing waits for a person. `attention` is {code: unix time}; a server without it is red, so a silent monitor is not mistaken for a quiet day. */
export async function checkLetters(base: string, fetchFn: Fetch = fetch, tries: Tries = AVC_TRIES, sleep = realSleep): Promise<Result> {
  const r = await poll(fetchFn, `${base.replace(/\/$/, '')}/health`, tries, sleep, (a) =>
    a.status !== 200 ? `HTTP ${a.status}` : field(a.body, 'ok') !== true ? '"ok" is not true' : null);
  if (!r.ok) return r;
  const found = field(r.last!.body, 'attention');
  if (found === null || typeof found !== 'object') return { ...r, ok: false, lines: [`FAIL ${r.url}: no "attention" in the answer`] };
  const codes = Object.keys(found);
  return codes.length ? { ...r, ok: false, lines: [`FAIL ${r.url}: a person must look: ${codes.join(', ')} (letters/README.md, "When something needs a person")`] }
    : { ...r, lines: [`PASS ${r.url}: ok true, nothing waits for a person, response ${r.ms} ms, tries ${r.tries}`] };
}

/** One name to watch: from data/state.json (owned) or ops/domains-watch.json (held, not yet in the ledger). */
export interface WatchedName { domain: string; registrar: string; expiry_date: string; source: 'state' | 'watch'; ownSite?: boolean }

/** The names to check: owned names of the state, then watch-list names that the state does not hold yet. `own_sites` are brands of our products, not for sale. */
export function namesToWatch(state: unknown, watch: unknown): WatchedName[] {
  const out: WatchedName[] = [];
  const list = (v: unknown, key: string): Record<string, unknown>[] =>
    (v !== null && typeof v === 'object' && Array.isArray((v as Record<string, unknown>)[key]) ? (v as Record<string, unknown[]>)[key]! : []) as Record<string, unknown>[];
  const ok = (d: Record<string, unknown>) => typeof d.domain === 'string' && typeof d.registrar === 'string' && typeof d.expiry_date === 'string';
  for (const d of list(state, 'domains')) if (d.status === 'owned' && ok(d)) out.push({ domain: d.domain as string, registrar: d.registrar as string, expiry_date: d.expiry_date as string, source: 'state' });
  for (const d of list(watch, 'names')) if (ok(d) && !out.some((o) => o.domain === d.domain)) out.push({ domain: d.domain as string, registrar: d.registrar as string, expiry_date: d.expiry_date as string, source: 'watch' });
  const own = watch !== null && typeof watch === 'object' && Array.isArray((watch as Record<string, unknown>).own_sites) ? (watch as { own_sites: unknown[] }).own_sites : [];
  return out.map((n) => (own.includes(n.domain) ? { ...n, ownSite: true } : n));
}

/** Days before expiry when the check goes red: a 7-day window at 120 and 60 days (so a late or skipped daily run still catches it), every day from 30. */
export const DOMAIN_ALERTS = { windows: [[113, 120], [53, 60]] as const, dailyFrom: 30 };
export function expiryAlert(daysLeft: number): boolean {
  return daysLeft <= DOMAIN_ALERTS.dailyFrom || DOMAIN_ALERTS.windows.some(([lo, hi]) => daysLeft > lo && daysLeft <= hi);
}

/** One GET with the API's tries, JSON body or a reason. */
async function getOnce(fetchFn: Fetch, url: string, tries: Tries, sleep: (ms: number) => Promise<void>): Promise<{ body: unknown } | { error: string }> {
  const r = await poll(fetchFn, url, tries, sleep, (a) => (a.status !== 200 ? `HTTP ${a.status}` : a.body === null ? 'not JSON' : null));
  return r.ok ? { body: r.last!.body } : { error: r.lines[0]!.slice(`FAIL ${url}: `.length) };
}

/** The registrar name and expiry day from a Verisign RDAP answer. */
export function readRdap(body: unknown): { registrar: string | null; expiry: string | null } {
  const ents = field(body, 'entities');
  let registrar: string | null = null;
  if (Array.isArray(ents)) {
    for (const e of ents) {
      const roles = field(e, 'roles');
      if (!Array.isArray(roles) || !roles.includes('registrar')) continue;
      const card = field(e, 'vcardArray');
      const rows = Array.isArray(card) && Array.isArray(card[1]) ? (card[1] as unknown[]) : [];
      for (const row of rows) if (Array.isArray(row) && row[0] === 'fn' && typeof row[3] === 'string') registrar = row[3];
    }
  }
  let expiry: string | null = null;
  const events = field(body, 'events');
  if (Array.isArray(events)) for (const ev of events) {
    const date = field(ev, 'eventDate');
    if (field(ev, 'eventAction') === 'expiration' && typeof date === 'string') expiry = date.slice(0, 10);
  }
  return { registrar, expiry };
}

/** The NS host names (lower case, no trailing dot) from a dns.google JSON answer. */
export function readNs(body: unknown): string[] {
  const ans = field(body, 'Answer');
  if (!Array.isArray(ans)) return [];
  return ans.filter((a) => field(a, 'type') === 2 && typeof field(a, 'data') === 'string').map((a) => (field(a, 'data') as string).toLowerCase().replace(/\.$/, '')).sort();
}

/** Every watched name: RDAP registrar and expiry vs the record, NS on the lander, and the expiry alert. Public reads only, no secret. */
export async function checkDomains(names: WatchedName[], now = new Date(), fetchFn: Fetch = fetch, tries: Tries = AVC_TRIES, sleep = realSleep, rdapBase = RDAP_BASE, dohBase = DOH_BASE): Promise<Result> {
  const lines: string[] = [];
  let ok = names.length > 0;
  if (!names.length) lines.push('FAIL no owned name found in data/state.json');
  for (const n of names) {
    const problems: string[] = [];
    const facts: string[] = [];
    const rdap = await getOnce(fetchFn, `${rdapBase}${encodeURIComponent(n.domain)}`, tries, sleep);
    if ('error' in rdap) problems.push(`RDAP unreadable (${rdap.error})`);
    else {
      const { registrar, expiry } = readRdap(rdap.body);
      if (!registrar) problems.push('RDAP has no registrar');
      else if (!registrar.toLowerCase().replace(/[^a-z0-9]/g, '').includes(n.registrar.toLowerCase().replace(/[^a-z0-9]/g, ''))) problems.push(`registrar is "${registrar}", record says ${n.registrar}`);
      else facts.push(`registrar ${registrar}`);
      if (!expiry) problems.push('RDAP has no expiry');
      else {
        if (expiry !== n.expiry_date) problems.push(`expiry is ${expiry}, record says ${n.expiry_date}`);
        const days = Math.floor((Date.parse(`${expiry}T00:00:00Z`) - now.getTime()) / 86_400_000);
        facts.push(`expiry ${expiry} (${days} days)`);
        if (expiryAlert(days)) problems.push(`expires in ${days} days`);
      }
    }
    const dns = await getOnce(fetchFn, `${dohBase}?name=${encodeURIComponent(n.domain)}&type=NS`, tries, sleep);
    if ('error' in dns) problems.push(`DNS unreadable (${dns.error})`);
    else {
      const ns = readNs(dns.body);
      if (n.ownSite) {
        if (ns.length && ns.every((x) => x.endsWith('.porkbun.com'))) facts.push('our own site, nameservers at Porkbun');
        else problems.push(`nameservers are ${ns.length ? ns.join(', ') : 'none'}, not Porkbun (our own site)`);
      } else if (ns.join(',') !== [...LANDER_NS].sort().join(',')) problems.push(`nameservers are ${ns.length ? ns.join(', ') : 'none'}, not the Afternic lander`);
      else facts.push('nameservers on the Afternic lander');
    }
    const tail = n.source === 'watch' ? ' [watch list: not in data/state.json yet]' : '';
    if (problems.length) { ok = false; lines.push(`FAIL ${n.domain}: ${problems.join('; ')}${tail}`); }
    else lines.push(`PASS ${n.domain}: ${facts.join(', ')}${tail}`);
  }
  return { ok, url: rdapBase, tries: 1, ms: null, lines };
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
  else if (which === 'ghl') process.exitCode = report('GHL App 1 health', await checkGhl(GHL_BASE));
  else if (which === 'letters') process.exitCode = report('Letter Heron', await checkLetters(LETTERS_BASE));
  else if (which === 'domains') {
    const read = (p: string) => JSON.parse(readFileSync(p, 'utf8')) as unknown;
    process.exitCode = report('Domains (RDAP, DNS, expiry)', await checkDomains(namesToWatch(read('data/state.json'), read('ops/domains-watch.json'))));
  } else { console.error('usage: node scripts/ops-health.ts api|avc|ghl|domains'); process.exitCode = 2; }
}
