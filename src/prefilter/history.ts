// What the web archives keep about a name: page addresses that point to an adult, pharma, gambling or spam past. Addresses only, no page is read.
// Source chain (CR-139): Wayback CDX, then Wayback availability, then Common Crawl. No answer from any of them is an error, never "clean".
import { normalizeDomain } from '../domain-name.js';
import { readText, SourceError, type Fetch } from '../sources/client.js';

export type HistorySource = 'wayback_cdx' | 'wayback_available' | 'commoncrawl' | 'reused' | 'unavailable';
export interface HistoryError { source: string; code: string; http_status: number | null; detail: string | null; attempts: number }

export interface History {
  /** `no_hits` is not "clean": only addresses were looked at. */
  status: 'no_hits' | 'no_snapshots' | 'suspect' | 'killed' | 'error' | 'not_checked';
  pages: number | null;
  /** More pages exist than were read, or the answer came from a source that does not list them all. */
  partial: boolean;
  first_snapshot: string | null;
  evidence: { date: string; url: string }[];
  reason: string | null;
  /** Set when the answer is an earlier day's (DATE of the shadow file), not a new call to the archive. */
  reused_from?: string;
  /** CR-139, all optional so older log rows still read. `null` source: not asked (out of scope, or the time was used). */
  source?: HistorySource | null;
  first_seen?: string | null;
  last_seen?: string | null;
  /** Capture rows read (a lower bound when `partial`); null when the source gives none. */
  capture_count?: number | null;
  sample?: { date: string; status: string; url: string }[];
  errors?: HistoryError[];
}
export type HistoryFn = ((domain: string) => Promise<History>) & {
  /** The answer a name already has in the last 30 days of the log, with no network call; null when it has none. */
  reused?: (domain: string) => History | null;
};

const LIMIT = 300;
const BAD = new Set(['porn', 'porno', 'xxx', 'sex', 'nude', 'nudes', 'escort', 'escorts', 'hentai', 'camgirl', 'camgirls', 'viagra', 'cialis', 'levitra', 'kamagra', 'tramadol', 'xanax', 'casino', 'casinos', 'poker', 'gambling', 'baccarat', 'roulette', 'sportsbook', 'togel', 'judi', 'replica', 'replicas', 'payday']);
/** One address can be a stray link; two make a past. */
const KILL_AT = 2;
/** archive.org asks for slow reading (about 24 a minute at most): one gate for all its hosts. Common Crawl has its own. */
const GAP_MS = 4000;
const CRAWL_GAP_MS = 1000;
const BUDGET_MS = 40 * 60_000;
const TIMEOUT_MS = 15_000;
/** 3 retries (4 tries) on a timeout, a network failure, 429 and 5xx: 4 s, 8 s, 16 s, or Retry-After if larger, at most 60 s. */
const BACKOFF_MS = [4000, 8000, 16_000];
const RETRY_CAP_MS = 60_000;
/** A source that failed every try on this many names in a row is skipped for the rest of the run. */
const BREAKER_AT = 3;
const COLLECTIONS = 3;
export const MAX_CHECK_NAMES = 25;
export const REUSE_DAYS = 30;
export const DEFAULT_MAX_NAMES = 10;

/** HISTORY_MAX_NAMES: an integer 0-100, default 10. Anything else throws, so a run fails before it asks the network. */
export function historyMaxNames(env: Record<string, string | undefined> = process.env): number {
  const v = env.HISTORY_MAX_NAMES?.trim();
  if (v === undefined || v === '') return DEFAULT_MAX_NAMES;
  if (!/^\d{1,3}$/.test(v) || Number(v) > 100) throw new Error(`HISTORY_MAX_NAMES must be an integer from 0 to 100, got "${env.HISTORY_MAX_NAMES}"`);
  return Number(v);
}

export type Reuse = ReadonlyMap<string, { date: string; history: History }>;

/** The newest usable answer a name already has in the last 30 days of the log. `files` are the shadow files, `date` = the file's UTC date. Only a full CDX read (or a row from before CR-139) counts. */
export function reusable(files: readonly { date: string; rows: readonly { domain: string; checks: { history: History } }[] }[], today: string): Reuse {
  const from = new Date(Date.parse(today) - REUSE_DAYS * 86_400_000).toISOString().slice(0, 10);
  const found = new Map<string, { date: string; history: History }>();
  for (const f of [...files].sort((a, b) => a.date.localeCompare(b.date))) {
    if (f.date < from || f.date >= today) continue;
    for (const r of f.rows) {
      const h = r.checks?.history;
      if (h && h.status !== 'error' && h.status !== 'not_checked' && (h.source === undefined || h.source === 'wayback_cdx')) found.set(r.domain, { date: h.reused_from ?? f.date, history: h });
    }
  }
  return found;
}

const blank = (status: History['status'], reason: string | null = null): History => ({
  status, pages: null, partial: false, first_snapshot: null, evidence: [], reason, source: null, first_seen: null, last_seen: null, capture_count: null, errors: [],
});

const day = (ts: string) => `${ts.slice(0, 4)}-${ts.slice(4, 6)}-${ts.slice(6, 8)}`;
interface Page { date: string; url: string }

/** The addresses with an adult, pharma, gambling or spam word. The name itself never counts: only what comes before and after it. */
function judge(domain: string, all: readonly Page[]): Pick<History, 'status' | 'evidence'> {
  const pages = all.filter((p, i) => all.findIndex((q) => q.url === p.url) === i); // the same address in two captures counts once
  const hits = pages.filter(({ url }) => {
    const rest = url.toLowerCase().replace(/^https?:\/\//, '').replace(domain, ' ');
    let plain = rest;
    try { plain = decodeURIComponent(rest); } catch { /* keep it as written */ }
    return plain.split(/[^a-z]+/).some((w) => BAD.has(w));
  });
  return { status: hits.length >= KILL_AT ? 'killed' : hits.length > 0 ? 'suspect' : 'no_hits', evidence: hits.slice(0, 5).map((h) => ({ date: h.date, url: h.url.slice(0, 200) })) };
}

/** One address a line, `YYYYMMDDhhmmss url` (the plain-text shape). */
export function readHistory(domain: string, text: string): History {
  const lines = text.split('\n').filter(Boolean).map((l) => /^(\d{14}) (\S+)$/.exec(l));
  if (lines.some((m) => m === null)) return blank('error', 'BAD_RESPONSE');
  if (lines.length === 0) return blank('no_snapshots');
  const pages = lines.map((m) => ({ date: day(m![1]!), url: m![2]! }));
  const partial = pages.length >= LIMIT;
  return { ...blank('no_hits'), ...judge(domain, pages), pages: pages.length, partial, first_snapshot: partial ? null : pages.map((p) => p.date).sort()[0]! };
}

interface Capture { date: string; status: string; mime: string; url: string }
const bad = (source: string) => new SourceError(source, 'BAD_RESPONSE', 200);

/** Wayback CDX, `output=json`: an array whose first row is the header; `[]` or an empty body is "no captures". */
function parseCdx(text: string): Capture[] {
  const t = text.trim();
  if (t === '') return [];
  let j: unknown;
  try { j = JSON.parse(t); } catch { throw bad('wayback'); }
  if (!Array.isArray(j)) throw bad('wayback');
  if (j.length === 0) return [];
  const head = j[0] as unknown;
  if (!Array.isArray(head)) throw bad('wayback');
  const col = (n: string) => head.indexOf(n);
  const [ts, st, mt, orig] = [col('timestamp'), col('statuscode'), col('mimetype'), col('original')];
  if ([ts, st, mt, orig].some((c) => c < 0)) throw bad('wayback');
  return j.slice(1).map((r: unknown) => {
    const row = r as unknown[];
    if (!Array.isArray(row) || typeof row[ts] !== 'string' || !/^\d{14}$/.test(row[ts]) || typeof row[orig] !== 'string') throw bad('wayback');
    return { date: day(row[ts]), status: String(row[st]), mime: String(row[mt]), url: row[orig] };
  });
}

/** Common Crawl: one JSON object a line. */
function parseCrawl(text: string): Capture[] {
  return text.split('\n').filter((l) => l.trim() !== '').map((l) => {
    let o: { timestamp?: unknown; url?: unknown; status?: unknown; mime?: unknown };
    try { o = JSON.parse(l) as typeof o; } catch { throw bad('commoncrawl'); }
    if (typeof o?.timestamp !== 'string' || !/^\d{14}$/.test(o.timestamp) || typeof o.url !== 'string') throw bad('commoncrawl');
    return { date: day(o.timestamp), status: String(o.status ?? ''), mime: String(o.mime ?? ''), url: o.url };
  });
}

/** A capture list as an answer. `partial` is true for any source that does not list every address. */
function fromCaptures(domain: string, source: 'wayback_cdx' | 'commoncrawl', caps: readonly Capture[]): History {
  const pages = caps.filter((c) => c.status === '200' && c.mime === 'text/html');
  const dates = caps.map((c) => c.date).sort();
  const partial = source === 'commoncrawl' || caps.length >= LIMIT;
  const first = dates[0] ?? null;
  return {
    ...blank(pages.length === 0 ? 'no_snapshots' : 'no_hits'), ...(pages.length === 0 ? {} : judge(domain, pages)),
    pages: caps.length === 0 ? null : pages.length, partial, first_snapshot: source === 'wayback_cdx' && caps.length < LIMIT ? first : null,
    source, first_seen: first, last_seen: dates.at(-1) ?? null, capture_count: caps.length,
    ...(caps.length === 0 ? {} : { sample: caps.slice(0, 5).map((c) => ({ date: c.date, status: c.status, url: c.url.slice(0, 200) })) }),
  };
}

/** `{"archived_snapshots": {"closest": {"timestamp": ...}}}` -> the day, or null for `{}`. */
function parseAvailable(text: string): string | null {
  let j: { archived_snapshots?: { closest?: { timestamp?: unknown } } };
  try { j = JSON.parse(text) as typeof j; } catch { throw bad('wayback'); }
  if (typeof j?.archived_snapshots !== 'object' || j.archived_snapshots === null) throw bad('wayback');
  const ts = j.archived_snapshots.closest?.timestamp;
  if (ts === undefined) return null;
  if (typeof ts !== 'string' || !/^\d{14}$/.test(ts)) throw bad('wayback');
  return day(ts);
}

/** A source failed every try on this name. */
class Failure { constructor(readonly code: string, readonly http_status: number | null, readonly detail: string | null, readonly attempts: number) {} }
/** The 40 minutes are used. */
const TIME_UP = Symbol('time up');
interface Gate { next: number; gap: number }

export function createHistory(now: () => number, sleep: (ms: number) => Promise<unknown>, fetchFn: Fetch = fetch, reuse: Reuse = new Map()): HistoryFn {
  let until: number | null = null;
  const archive: Gate = { next: 0, gap: GAP_MS };
  const crawl: Gate = { next: 0, gap: CRAWL_GAP_MS };
  const streak: Record<string, number> = {};
  let collections: Promise<string[]> | null = null;
  // what the last answer said that `readText` does not hand back: Retry-After, and the body of a 404
  const last = { retryAfter: null as number | null, body: '' };
  const spy: Fetch = async (input, init) => {
    const res = await fetchFn(input, init);
    const ra = res.headers.get('retry-after');
    last.retryAfter = ra !== null && /^\d+$/.test(ra.trim()) ? Number(ra) : null;
    last.body = res.status === 404 ? await res.clone().text() : '';
    return res;
  };

  /** Waits until a request may start (the gate's gap and an extra delay), or says the time is used. */
  async function slot(g: Gate, delay: number): Promise<boolean> {
    const t = now();
    const at = Math.max(t + delay, g.next);
    if (at > until!) return false;
    if (at > t) await sleep(at - t);
    g.next = now() + g.gap;
    return true;
  }

  async function request(g: Gate, source: string, url: string, noCaptures = false): Promise<string> {
    let delay = 0;
    for (let attempt = 1; ; attempt++) {
      if (!(await slot(g, delay))) throw TIME_UP;
      last.retryAfter = null; last.body = '';
      try {
        return await readText(spy, { source, url, timeoutMs: TIMEOUT_MS });
      } catch (e) {
        const err = e instanceof SourceError ? e : new SourceError(source, 'NETWORK');
        // Common Crawl says "no captures" with a 404: that is an answer
        if (noCaptures && err.code === 'HTTP_ERROR' && err.httpStatus === 404 && /No Captures found/i.test(last.body)) return '';
        const again = err.code === 'TIMEOUT' || err.code === 'NETWORK' || (err.code === 'HTTP_ERROR' && err.httpStatus !== null && (err.httpStatus === 429 || err.httpStatus >= 500));
        if (!again || attempt > BACKOFF_MS.length) throw new Failure(err.code, err.httpStatus, err.detail, attempt);
        delay = Math.min(Math.max(BACKOFF_MS[attempt - 1]!, (last.retryAfter ?? 0) * 1000), RETRY_CAP_MS);
      }
    }
  }

  const sources: { name: 'wayback_cdx' | 'wayback_available' | 'commoncrawl'; read: (domain: string) => Promise<History> }[] = [
    {
      name: 'wayback_cdx',
      read: async (domain) => {
        const url = `https://web.archive.org/cdx/search/cdx?url=${domain}&matchType=domain&output=json&fl=timestamp,statuscode,mimetype,original&collapse=digest&limit=${LIMIT}`;
        return fromCaptures(domain, 'wayback_cdx', parseCdx(await request(archive, 'wayback', url)));
      },
    },
    {
      name: 'wayback_available',
      read: async (domain) => {
        const base = `https://archive.org/wayback/available?url=${domain}`;
        const first = parseAvailable(await request(archive, 'wayback', `${base}&timestamp=19960101`));
        let latest: string | null = null;
        if (first !== null) {
          try { latest = parseAvailable(await request(archive, 'wayback', base)); } catch { /* the oldest day is still an answer */ }
        }
        // it lists no addresses: nothing to scan, and never a full answer
        return { ...blank(first === null ? 'no_snapshots' : 'no_hits'), partial: true, source: 'wayback_available', first_seen: first, last_seen: latest };
      },
    },
    {
      name: 'commoncrawl',
      read: async (domain) => {
        collections ??= (async () => {
          const j = JSON.parse(await request(crawl, 'commoncrawl', 'https://index.commoncrawl.org/collinfo.json')) as { id?: unknown; 'cdx-api'?: unknown }[];
          const apis = j.filter((c) => typeof c?.id === 'string' && typeof c['cdx-api'] === 'string').sort((a, b) => (b.id as string).localeCompare(a.id as string)).slice(0, COLLECTIONS).map((c) => c['cdx-api'] as string);
          if (apis.length === 0) throw bad('commoncrawl');
          return apis;
        })();
        let apis: string[];
        try { apis = await collections; } catch (e) { collections = null; throw e instanceof SyntaxError ? bad('commoncrawl') : e; }
        const caps: Capture[] = [];
        let answered = 0;
        let failure: unknown = null;
        for (const api of apis) {
          try {
            caps.push(...parseCrawl(await request(crawl, 'commoncrawl', `${api}?url=${domain}&matchType=domain&output=json&fl=timestamp,url,status,mime&limit=${LIMIT}`, true)));
            answered++;
          } catch (e) {
            if (e === TIME_UP) throw e;
            failure = e;
          }
        }
        if (answered === 0) throw failure;
        return fromCaptures(domain, 'commoncrawl', caps);
      },
    },
  ];

  const reused = (domain: string): History | null => {
    const old = reuse.get(domain);
    return old ? { ...old.history, source: 'reused', reused_from: old.date } : null;
  };

  const ask: HistoryFn = async (domain) => {
    const old = reused(domain);
    if (old) return old;
    until ??= now() + BUDGET_MS;
    const used = (errors: HistoryError[]): History => ({ ...blank('not_checked', 'the time for this run is used'), errors });
    if (now() > until) return used([]);
    const errors: HistoryError[] = [];
    for (const s of sources) {
      if ((streak[s.name] ?? 0) >= BREAKER_AT) { errors.push({ source: s.name, code: 'SKIPPED_SOURCE_DOWN', http_status: null, detail: null, attempts: 0 }); continue; }
      try {
        const answer = await s.read(domain);
        streak[s.name] = 0;
        return { ...answer, errors };
      } catch (e) {
        if (e === TIME_UP) return used(errors);
        const f = e instanceof Failure ? e : e instanceof SourceError ? new Failure(e.code, e.httpStatus, e.detail, 1) : new Failure('BAD_RESPONSE', null, null, 1);
        streak[s.name] = (streak[s.name] ?? 0) + 1;
        errors.push({ source: s.name, code: f.code, http_status: f.http_status, detail: f.detail, attempts: f.attempts });
      }
    }
    return { ...blank('error', 'ALL_SOURCES_FAILED'), source: 'unavailable', errors };
  };
  return Object.assign(ask, { reused });
}

/** `npm run history-check`: one JSON line a name, in the `History` shape plus `domain`. At most 25 names; a bad name throws before any call. */
export async function historyLines(names: readonly string[], history: HistoryFn): Promise<string[]> {
  if (names.length === 0 || names.length > MAX_CHECK_NAMES) throw new Error(`give 1 to ${MAX_CHECK_NAMES} names`);
  const domains = names.map((n) => normalizeDomain(n));
  const lines: string[] = [];
  for (const domain of domains) lines.push(JSON.stringify({ domain, ...(await history(domain)) }));
  return lines;
}
