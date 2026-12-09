// What the web archives keep about a name: page addresses that point to an adult, pharma, gambling or spam past. Addresses only, no page is read.
// CR-139: three sources in turn (Wayback CDX, Wayback availability, Common Crawl), each read slowly, retried with backoff, and skipped once it is down.
import { readText, SourceError, type Fetch } from '../sources/client.js';

export type HistorySource = 'wayback_cdx' | 'wayback_available' | 'commoncrawl' | 'reused' | 'unavailable';
export interface HistoryError { source: string; code: string; http_status: number | null; detail: string | null; attempts: number }

export interface History {
  /** `no_hits` is not "clean": only addresses were looked at. */
  status: 'no_hits' | 'no_snapshots' | 'suspect' | 'killed' | 'error' | 'not_checked';
  pages: number | null;
  /** More pages exist than were read, or the answer came from a source that does not list every address. */
  partial: boolean;
  first_snapshot: string | null;
  evidence: { date: string; url: string }[];
  reason: string | null;
  /** Set when the answer is an earlier day's (DATE of the shadow file), not a new call to the archive. */
  reused_from?: string;
  // CR-139 fields; rows written before it have none of them.
  source?: HistorySource | null;
  first_seen?: string | null;
  last_seen?: string | null;
  capture_count?: number | null;
  sample?: { date: string; status: string; url: string }[];
  errors?: HistoryError[];
}
export type HistoryFn = ((domain: string) => Promise<History>) & {
  /** The answers of the last 30 days this function gives without a call (the run does not spend a shortlist place on them). */
  reuse?: Reuse;
};

const LIMIT = 300;
const BAD = new Set(['porn', 'porno', 'xxx', 'sex', 'nude', 'nudes', 'escort', 'escorts', 'hentai', 'camgirl', 'camgirls', 'viagra', 'cialis', 'levitra', 'kamagra', 'tramadol', 'xanax', 'casino', 'casinos', 'poker', 'gambling', 'baccarat', 'roulette', 'sportsbook', 'togel', 'judi', 'replica', 'replicas', 'payday']);
/** One address can be a stray link; two make a past. */
const KILL_AT = 2;
/** The archive asks for slow reading (about 24 a minute at most): one gap for every archive.org host, retries included. */
export const GAP_MS = 4000;
export const CRAWL_GAP_MS = 1000;
export const BUDGET_MS = 40 * 60_000;
const TIMEOUT_MS = 15_000;
const TRIES = 4;
const BACKOFF_MS = [4000, 8000, 16_000];
const MAX_WAIT_MS = 60_000;
/** A source that failed every try on this many names in a row is skipped for the rest of the run. */
const SOURCE_DOWN_AFTER = 3;
export const REUSE_DAYS = 30;
export const HISTORY_MAX_NAMES_DEFAULT = 10;
export const TIME_USED = 'the time for this run is used';

/** `HISTORY_MAX_NAMES`: an integer 0-100, 10 when unset. Anything else stops the run before any network. */
export function historyMaxNames(raw: string | undefined): number {
  if (raw === undefined || raw.trim() === '') return HISTORY_MAX_NAMES_DEFAULT;
  const n = /^\d{1,3}$/.test(raw.trim()) ? Number(raw.trim()) : NaN;
  if (!Number.isInteger(n) || n < 0 || n > 100) throw new Error(`HISTORY_MAX_NAMES must be a whole number from 0 to 100, not "${raw}"`);
  return n;
}

export type Reuse = ReadonlyMap<string, { date: string; history: History }>;

const fromCdx = (h: History) => h.source === undefined || h.source === 'wayback_cdx' || h.source === 'reused';

/** The newest usable answer a name already has in the last 30 days of the log. `files` are the shadow files, `date` = the file's UTC date. Only full Wayback CDX answers (or rows from before CR-139) count; a partial answer never does. */
export function reusable(files: readonly { date: string; rows: readonly { domain: string; checks: { history: History } }[] }[], today: string): Reuse {
  const from = new Date(Date.parse(today) - REUSE_DAYS * 86_400_000).toISOString().slice(0, 10);
  const found = new Map<string, { date: string; history: History }>();
  for (const f of [...files].sort((a, b) => a.date.localeCompare(b.date))) {
    if (f.date < from || f.date >= today) continue;
    for (const r of f.rows) {
      const h = r.checks?.history;
      if (h && h.status !== 'error' && h.status !== 'not_checked' && fromCdx(h) && !h.partial) found.set(r.domain, { date: h.reused_from ?? f.date, history: h });
    }
  }
  return found;
}

const blank = (status: History['status'], reason: string | null = null, source: History['source'] = null, errors: HistoryError[] = []): History =>
  ({ status, pages: null, partial: false, first_snapshot: null, evidence: [], reason, source, first_seen: null, last_seen: null, capture_count: null, errors });
/** A partial `no_hits` only saw some addresses (or none): it is `not_checked`, `reason: partial`; every other field stays. */
const partialIsNotChecked = (h: History): History => (h.status === 'no_hits' && h.partial ? { ...h, status: 'not_checked', reason: 'partial' } : h);
export const outOfScope = (): History => blank('not_checked', 'out_of_scope');

const day = (ts: string) => `${ts.slice(0, 4)}-${ts.slice(4, 6)}-${ts.slice(6, 8)}`;
interface Capture { ts: string; status: string; mime: string; url: string }

/** The kill scan over the 200 text/html addresses, deduplicated: the name itself never counts, only what comes before and after it. */
function scan(domain: string, captures: readonly Capture[], source: HistorySource, partial: boolean): History {
  if (captures.length === 0) return { ...blank('no_snapshots', null, source), pages: null, partial, capture_count: 0, sample: [] };
  const pages = new Map<string, { date: string; url: string }>();
  for (const c of [...captures].sort((a, b) => a.ts.localeCompare(b.ts))) {
    if (c.status !== '200' || !c.mime.startsWith('text/html')) continue;
    const key = c.url.toLowerCase();
    if (!pages.has(key)) pages.set(key, { date: day(c.ts), url: c.url });
  }
  const hits = [...pages.values()].filter(({ url }) => {
    const rest = url.toLowerCase().replace(/^https?:\/\//, '').replace(domain, ' ');
    let plain = rest;
    try { plain = decodeURIComponent(rest); } catch { /* keep it as written */ }
    return plain.split(/[^a-z]+/).some((w) => BAD.has(w));
  });
  const dates = captures.map((c) => c.ts).sort();
  const first = day(dates[0]!);
  return {
    status: hits.length >= KILL_AT ? 'killed' : hits.length > 0 ? 'suspect' : 'no_hits', pages: pages.size, partial,
    first_snapshot: partial ? null : first, evidence: hits.slice(0, 5).map((h) => ({ date: h.date, url: h.url.slice(0, 200) })), reason: null,
    source, first_seen: first, last_seen: day(dates[dates.length - 1]!), capture_count: captures.length,
    sample: captures.slice(0, 5).map((c) => ({ date: day(c.ts), status: c.status, url: c.url.slice(0, 200) })), errors: [],
  };
}

const TS = /^\d{14}$/;
const bad = (source: string) => new SourceError(source, 'BAD_RESPONSE', 200);

/** A Wayback CDX JSON answer (header row first). An empty body or `[]` is "no captures"; any other shape is an error, never an answer. */
export function readHistory(domain: string, text: string): History {
  try { const caps = cdxCaptures(text); return scan(domain, caps, 'wayback_cdx', caps.length >= LIMIT); } catch { return blank('error', 'BAD_RESPONSE'); }
}
function cdxCaptures(text: string): Capture[] {
  if (text.trim() === '') return [];
  let data: unknown;
  try { data = JSON.parse(text); } catch { throw bad('wayback_cdx'); }
  if (!Array.isArray(data) || data.some((r) => !Array.isArray(r) || r.some((x) => typeof x !== 'string'))) throw bad('wayback_cdx');
  if (data.length === 0) return [];
  const [head, ...rows] = data as string[][];
  const at = (k: string) => head!.indexOf(k);
  const [t, s, m, o] = [at('timestamp'), at('statuscode'), at('mimetype'), at('original')];
  if ([t, s, m, o].includes(-1)) throw bad('wayback_cdx');
  return rows.map((r) => {
    if (!TS.test(r[t]!) || !r[o]) throw bad('wayback_cdx');
    return { ts: r[t]!, status: r[s] ?? '', mime: r[m] ?? '', url: r[o]! };
  });
}
function crawlCaptures(text: string): Capture[] {
  return text.split('\n').filter((l) => l.trim()).map((l) => {
    let x: { timestamp?: unknown; url?: unknown; status?: unknown; mime?: unknown };
    try { x = JSON.parse(l) as typeof x; } catch { throw bad('commoncrawl'); }
    if (typeof x?.timestamp !== 'string' || !TS.test(x.timestamp) || typeof x.url !== 'string') throw bad('commoncrawl');
    return { ts: x.timestamp, status: String(x.status ?? ''), mime: String(x.mime ?? ''), url: x.url };
  });
}
function closest(text: string): string | null {
  let x: { archived_snapshots?: { closest?: { timestamp?: unknown } } };
  try { x = JSON.parse(text) as typeof x; } catch { throw bad('wayback_available'); }
  if (!x || typeof x.archived_snapshots !== 'object' || x.archived_snapshots === null) throw bad('wayback_available');
  const ts = x.archived_snapshots.closest?.timestamp;
  if (ts === undefined) return null;
  if (typeof ts !== 'string' || !TS.test(ts)) throw bad('wayback_available');
  return ts;
}

/** Request starts at least `gap` ms apart. */
class Gate {
  private next = 0;
  constructor(private readonly gap: number) {}
  startAt(now: number) { return Math.max(now, this.next); }
  taken(now: number) { this.next = now + this.gap; }
}

type Got = { text: string } | { fail: HistoryError } | { timeUp: true };
type Source = Exclude<HistorySource, 'reused' | 'unavailable'>;

export function createHistory(now: () => number, sleep: (ms: number) => Promise<unknown>, fetchFn: Fetch = fetch, reuse: Reuse = new Map()): HistoryFn {
  let until: number | null = null;
  const archive = new Gate(GAP_MS);
  const crawl = new Gate(CRAWL_GAP_MS);
  const streak: Record<Source, number> = { wayback_cdx: 0, wayback_available: 0, commoncrawl: 0 };
  let collections: string[] | null = null;

  /** One request: up to 4 tries on a timeout, a network error, 429 or 5xx, with backoff (or Retry-After when longer). */
  async function ask(source: Source, gate: Gate, url: string, noCapturesOk = false): Promise<Got> {
    let wait = 0;
    for (let attempt = 1; ; attempt++) {
      const start = gate.startAt(now() + wait);
      if (start > until!) return { timeUp: true };
      if (start > now()) await sleep(start - now());
      gate.taken(now());
      let retryAfter = 0;
      const seen: Fetch = async (input, init) => {
        const res = await fetchFn(input, init);
        const ra = Number(res.headers.get('retry-after'));
        if (Number.isFinite(ra) && ra > 0) retryAfter = ra * 1000;
        if (noCapturesOk && res.status === 404) {
          const body = await res.text();
          if (/No Captures found/i.test(body)) return new Response('', { status: 200 });
          return new Response(body, { status: 404 });
        }
        return res;
      };
      try {
        return { text: await readText(seen, { source, url, timeoutMs: TIMEOUT_MS }) };
      } catch (e) {
        const err = e instanceof SourceError ? e : new SourceError(source, 'NETWORK');
        const again = err.code === 'TIMEOUT' || err.code === 'NETWORK' || (err.code === 'HTTP_ERROR' && (err.httpStatus === 429 || (err.httpStatus ?? 0) >= 500));
        if (!again || attempt >= TRIES) return { fail: { source, code: err.code, http_status: err.httpStatus, detail: err.detail, attempts: attempt } };
        wait = Math.min(MAX_WAIT_MS, Math.max(BACKOFF_MS[attempt - 1]!, retryAfter));
      }
    }
  }
  /** Reads an answer, or turns a bad shape into a failure of this source. */
  const parse = <T>(source: Source, attempts: number, f: () => T): T | { fail: HistoryError } => {
    try { return f(); } catch (e) { return { fail: { source, code: e instanceof SourceError ? e.code : 'BAD_RESPONSE', http_status: 200, detail: null, attempts } }; }
  };

  const sources: Record<Source, (domain: string) => Promise<{ answer: History } | { fail: HistoryError } | { timeUp: true }>> = {
    async wayback_cdx(domain) {
      const got = await ask('wayback_cdx', archive, `https://web.archive.org/cdx/search/cdx?url=${domain}&matchType=domain&output=json&fl=timestamp,statuscode,mimetype,original&collapse=digest&limit=${LIMIT}`);
      if (!('text' in got)) return got;
      const caps = parse('wayback_cdx', 1, () => cdxCaptures(got.text));
      return 'fail' in caps ? caps : { answer: scan(domain, caps, 'wayback_cdx', caps.length >= LIMIT) };
    },
    async wayback_available(domain) {
      const oldest = await ask('wayback_available', archive, `https://archive.org/wayback/available?url=${domain}&timestamp=19960101`);
      if (!('text' in oldest)) return oldest;
      const first = parse('wayback_available', 1, () => closest(oldest.text));
      if (typeof first === 'object' && first !== null) return first;
      if (first === null) return { answer: { ...blank('no_snapshots', null, 'wayback_available'), partial: true } };
      let last: string | null = null;
      const latest = await ask('wayback_available', archive, `https://archive.org/wayback/available?url=${domain}`);
      if ('text' in latest) { const l = parse('wayback_available', 1, () => closest(latest.text)); if (typeof l === 'string') last = l; }
      return { answer: { ...blank('no_hits', null, 'wayback_available'), partial: true, first_seen: day(first), last_seen: last ? day(last) : null } };
    },
    async commoncrawl(domain) {
      if (!collections) {
        const got = await ask('commoncrawl', crawl, 'https://index.commoncrawl.org/collinfo.json');
        if (!('text' in got)) return got;
        const list = parse('commoncrawl', 1, () => {
          const x = JSON.parse(got.text) as unknown;
          if (!Array.isArray(x)) throw bad('commoncrawl');
          const apis = x.filter((c): c is { id: string; 'cdx-api': string } => typeof c?.id === 'string' && typeof c?.['cdx-api'] === 'string' && /^https:\/\/index\.commoncrawl\.org\//.test(c['cdx-api']))
            .sort((a, b) => b.id.localeCompare(a.id)).slice(0, 3).map((c) => c['cdx-api']);
          if (apis.length === 0) throw bad('commoncrawl');
          return apis;
        });
        if ('fail' in list) return list;
        collections = list;
      }
      const caps: Capture[] = [];
      for (const api of collections) {
        const got = await ask('commoncrawl', crawl, `${api}?url=${domain}&matchType=domain&output=json&fl=timestamp,url,status,mime&limit=${LIMIT}`, true);
        if (!('text' in got)) return got;
        const more = parse('commoncrawl', 1, () => crawlCaptures(got.text));
        if ('fail' in more) return more;
        caps.push(...more);
      }
      return { answer: scan(domain, caps, 'commoncrawl', true) };
    },
  };

  const fn: HistoryFn = async (domain) => {
    const old = reuse.get(domain);
    if (old) return { ...blank(old.history.status), ...old.history, source: 'reused', reused_from: old.date };
    until ??= now() + BUDGET_MS;
    if (now() > until) return blank('not_checked', TIME_USED);
    const errors: HistoryError[] = [];
    for (const s of ['wayback_cdx', 'wayback_available', 'commoncrawl'] as const) {
      if (streak[s] >= SOURCE_DOWN_AFTER) { errors.push({ source: s, code: 'SKIPPED_SOURCE_DOWN', http_status: null, detail: null, attempts: 0 }); continue; }
      const got = await sources[s](domain);
      if ('timeUp' in got) return blank('not_checked', TIME_USED, null, errors);
      if ('answer' in got) { streak[s] = 0; return { ...partialIsNotChecked(got.answer), errors }; }
      streak[s]++;
      errors.push(got.fail);
    }
    return blank('error', 'ALL_SOURCES_FAILED', 'unavailable', errors);
  };
  fn.reuse = reuse;
  return fn;
}

/** `npm run history-check -- a.com b.com`: the same chain on the names given, one JSON line each. Writes nothing. */
export async function historyCheck(domains: readonly string[], history: HistoryFn, print: (line: string) => void): Promise<void> {
  if (domains.length === 0 || domains.length > 25) throw new Error('usage: npm run history-check -- <1 to 25 names>');
  for (const domain of domains) {
    // CR-142: one line per name, even when the chain throws.
    let h: History;
    try { h = await history(domain); } catch (e) { h = blank('not_checked', (e instanceof Error ? e.message : String(e)).slice(0, 200), 'unavailable'); }
    print(JSON.stringify({ domain, ...h }));
  }
}
