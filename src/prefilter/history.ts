// What the web archives keep about a name: page addresses that point to an adult, pharma, gambling or spam past. Addresses only, no page is read.
// Chain per name (CR-139): Wayback CDX, then Wayback availability, then Common Crawl. All failing is `error`, never clean.
import { readText, SourceError, type Fetch } from '../sources/client.js';

export type HistorySource = 'wayback_cdx' | 'wayback_available' | 'commoncrawl';
export interface HistoryError { source: HistorySource; code: string; http_status: number | null; detail: string | null; attempts: number }

export interface History {
  /** `no_hits` is not "clean": only addresses were looked at. */
  status: 'no_hits' | 'no_snapshots' | 'suspect' | 'killed' | 'error' | 'not_checked';
  pages: number | null;
  /** More pages exist than were read, or the source does not list every address. */
  partial: boolean;
  first_snapshot: string | null;
  evidence: { date: string; url: string }[];
  reason: string | null;
  /** Set when the answer is an earlier day's (DATE of the shadow file), not a new call to the archive. */
  reused_from?: string;
  // CR-139, additive: rows from before it lack these.
  /** `null` when no source was asked (out of scope, time used). */
  source?: HistorySource | 'reused' | 'unavailable' | null;
  first_seen?: string | null;
  last_seen?: string | null;
  /** Capture rows read (a lower bound when `partial`); null when the source gives none. */
  capture_count?: number | null;
  sample?: { date: string; status: string; url: string }[];
  /** One entry per source that failed (empty when the first source answered). */
  errors?: HistoryError[];
}
export type HistoryFn = ((domain: string) => Promise<History>) & {
  /** True when the name has a usable answer from the last 30 days: asking costs no network call. */
  reuses?: (domain: string) => boolean;
};

const LIMIT = 300;
const BAD = new Set(['porn', 'porno', 'xxx', 'sex', 'nude', 'nudes', 'escort', 'escorts', 'hentai', 'camgirl', 'camgirls', 'viagra', 'cialis', 'levitra', 'kamagra', 'tramadol', 'xanax', 'casino', 'casinos', 'poker', 'gambling', 'baccarat', 'roulette', 'sportsbook', 'togel', 'judi', 'replica', 'replicas', 'payday']);
/** One address can be a stray link; two make a past. */
const KILL_AT = 2;
/** The archive asks for slow reading (about 24 a minute at most). */
const GAP_MS = 4000;
const BUDGET_MS = 40 * 60_000;
/** A source that fails all its tries on this many names in a row is skipped for the rest of the run. */
const SOURCE_DOWN_AT = 3;
const RETRIES = 3;
const BACKOFF_MS = [4000, 8000, 16_000] as const;
const BACKOFF_CAP_MS = 60_000;
const CC_GAP_MS = 1000;
const CC_COLLECTIONS = 3;
export const DEFAULT_MAX_NAMES = 10;
const TIMEOUT_MS = 15_000;
export const REUSE_DAYS = 30;

export type Reuse = ReadonlyMap<string, { date: string; history: History }>;

/** The newest usable answer a name already has in the last 30 days of the log. `files` are the shadow files, `date` = the file's UTC date. */
export function reusable(files: readonly { date: string; rows: readonly { domain: string; checks: { history: History } }[] }[], today: string): Reuse {
  const from = new Date(Date.parse(today) - REUSE_DAYS * 86_400_000).toISOString().slice(0, 10);
  const found = new Map<string, { date: string; history: History }>();
  for (const f of [...files].sort((a, b) => a.date.localeCompare(b.date))) {
    if (f.date < from || f.date >= today) continue;
    for (const r of f.rows) {
      const h = r.checks?.history;
      if (h && h.status !== 'error' && h.status !== 'not_checked' && (h.source === undefined || h.source === 'wayback_cdx' || h.source === 'reused')) found.set(r.domain, { date: h.reused_from ?? f.date, history: h });
    }
  }
  return found;
}

export const blank = (status: History['status'], reason: string | null = null): History => ({
  status, pages: null, partial: false, first_snapshot: null, evidence: [], reason, source: null, first_seen: null, last_seen: null, capture_count: null, errors: [],
});
/** A row the shortlist did not reach: not an error, never retried, `history` stays open. */
export const outOfScope = (): History => blank('not_checked', 'out_of_scope');

/** `HISTORY_MAX_NAMES`: a whole number from 0 to 100 (default 10). Throws on anything else. */
export function parseMaxNames(v: string | number | null | undefined): number {
  if (v === undefined || v === null || v === '') return DEFAULT_MAX_NAMES;
  const n = typeof v === 'number' ? v : /^\d{1,3}$/.test(v.trim()) ? Number(v.trim()) : NaN;
  if (!Number.isInteger(n) || n < 0 || n > 100) throw new Error(`HISTORY_MAX_NAMES must be a whole number from 0 to 100, got ${JSON.stringify(v)}`);
  return n;
}

interface Capture { date: string; status: string; url: string; ok: boolean }
const day = (ts: string) => `${ts.slice(0, 4)}-${ts.slice(4, 6)}-${ts.slice(6, 8)}`;

/** The kill scan over the addresses already read. `limitHit` = the source stopped at its limit. */
function judge(domain: string, rows: readonly Capture[], limitHit: boolean): History {
  if (rows.length === 0) return blank('no_snapshots');
  const scan = rows.filter((r) => r.ok);
  const hits = scan.filter(({ url }) => {
    // the name itself never counts: only what comes before and after it
    const rest = url.toLowerCase().replace(/^https?:\/\//, '').replace(domain, ' ');
    let plain = rest;
    try { plain = decodeURIComponent(rest); } catch { /* keep it as written */ }
    return plain.split(/[^a-z]+/).some((w) => BAD.has(w));
  });
  const dates = rows.map((r) => r.date).sort();
  return {
    status: hits.length >= KILL_AT ? 'killed' : hits.length > 0 ? 'suspect' : 'no_hits', pages: scan.length, partial: limitHit,
    first_snapshot: limitHit ? null : dates[0]!, evidence: hits.slice(0, 5).map((h) => ({ date: h.date, url: h.url.slice(0, 200) })), reason: null,
    source: null, first_seen: dates[0]!, last_seen: dates[dates.length - 1]!, capture_count: rows.length,
    sample: rows.slice(0, 5).map((r) => ({ date: r.date, status: r.status, url: r.url.slice(0, 200) })), errors: [],
  };
}

/** Plain text, one `TIMESTAMP URL` a line (the format before CR-139). */
export function readHistory(domain: string, text: string): History {
  const lines = text.split('\n').filter(Boolean).map((l) => /^(\d{14}) (\S+)$/.exec(l));
  if (lines.some((m) => m === null)) return blank('error', 'BAD_RESPONSE');
  return judge(domain, lines.map((m) => ({ date: day(m![1]!), status: '200', url: m![2]!, ok: true })), lines.length >= LIMIT);
}

class Failure extends Error {
  constructor(readonly code: string, readonly httpStatus: number | null, readonly detail: string | null, readonly attempts: number) { super(code); }
}
class OutOfTime extends Error {}

function parseJson(text: string, attempts: number): unknown {
  try { return JSON.parse(text); } catch { throw new Failure('BAD_RESPONSE', 200, null, attempts); }
}

function readCdx(domain: string, text: string, attempts: number): History {
  if (text.trim() === '') return judge(domain, [], false);
  const table = parseJson(text, attempts);
  if (!Array.isArray(table)) throw new Failure('BAD_RESPONSE', 200, null, attempts);
  if (table.length === 0) return judge(domain, [], false);
  const head = table[0] as unknown;
  const col = (n: string) => (Array.isArray(head) ? head.indexOf(n) : -1);
  const [ts, sc, mt, orig] = [col('timestamp'), col('statuscode'), col('mimetype'), col('original')];
  if (ts < 0 || sc < 0 || mt < 0 || orig < 0) throw new Failure('BAD_RESPONSE', 200, null, attempts);
  const rows: Capture[] = table.slice(1).map((r: unknown) => {
    const a = r as unknown[];
    if (!Array.isArray(a) || typeof a[ts] !== 'string' || !/^\d{14}$/.test(a[ts]) || typeof a[orig] !== 'string') throw new Failure('BAD_RESPONSE', 200, null, attempts);
    return { date: day(a[ts]), status: String(a[sc]), url: a[orig], ok: String(a[sc]) === '200' && String(a[mt]).toLowerCase() === 'text/html' };
  });
  return judge(domain, rows, rows.length >= LIMIT);
}

function readCommonCrawl(text: string, attempts: number): Capture[] {
  return text.split('\n').filter((l) => l.trim()).map((l) => {
    const o = parseJson(l, attempts) as { timestamp?: unknown; url?: unknown; status?: unknown; mime?: unknown } | null;
    if (!o || typeof o.timestamp !== 'string' || !/^\d{14}$/.test(o.timestamp) || typeof o.url !== 'string') throw new Failure('BAD_RESPONSE', 200, null, attempts);
    return { date: day(o.timestamp), status: String(o.status), url: o.url, ok: String(o.status) === '200' && String(o.mime).toLowerCase() === 'text/html' };
  });
}

/** `closest` of an availability answer: its timestamp, or null for "no snapshots". */
function readAvailable(text: string, attempts: number): string | null {
  const o = parseJson(text, attempts) as { archived_snapshots?: { closest?: { timestamp?: unknown; available?: unknown } } } | null;
  const snaps = o?.archived_snapshots;
  if (!snaps || typeof snaps !== 'object') throw new Failure('BAD_RESPONSE', 200, null, attempts);
  const c = snaps.closest;
  if (!c || c.available === false) return null;
  if (typeof c.timestamp !== 'string' || !/^\d{14}$/.test(c.timestamp)) throw new Failure('BAD_RESPONSE', 200, null, attempts);
  return day(c.timestamp);
}

export function createHistory(now: () => number, sleep: (ms: number) => Promise<unknown>, fetchFn: Fetch = fetch, reuse: Reuse = new Map()): HistoryFn {
  let until: number | null = null;
  /** Gates: at least `gap` ms between request STARTS (retries included). One for every archive.org host, one for Common Crawl. */
  const gate = (gap: number) => {
    let next = 0;
    return async () => { if (now() < next) await sleep(next - now()); next = now() + gap; };
  };
  const archive = gate(GAP_MS);
  const crawl = gate(CC_GAP_MS);

  /** One request with up to 3 retries (timeout, network, 429, 5xx). `emptyOn404`: a 404 whose body says "No Captures found" is an answer. */
  async function request(wait: () => Promise<void>, source: string, url: string, emptyOn404 = false): Promise<{ text: string; attempts: number }> {
    for (let attempt = 0; ; attempt++) {
      if (until !== null && now() > until) throw new OutOfTime();
      await wait();
      try {
        return { text: await readText(fetchFn, { source, url, timeoutMs: TIMEOUT_MS }), attempts: attempt + 1 };
      } catch (e) {
        if (!(e instanceof SourceError)) throw new Failure('BAD_RESPONSE', null, null, attempt + 1);
        if (emptyOn404 && e.httpStatus === 404 && e.bodyHead?.includes('No Captures found')) return { text: '', attempts: attempt + 1 };
        const retryable = e.code === 'TIMEOUT' || e.code === 'NETWORK' || (e.code === 'HTTP_ERROR' && (e.httpStatus === 429 || (e.httpStatus ?? 0) >= 500));
        if (!retryable || attempt >= RETRIES) throw new Failure(e.code, e.httpStatus, e.detail, attempt + 1);
        const backoff = Math.min(BACKOFF_CAP_MS, Math.max(BACKOFF_MS[attempt]!, (e.retryAfterSeconds ?? 0) * 1000));
        if (until !== null && now() + backoff > until) throw new OutOfTime();
        await sleep(backoff);
      }
    }
  }

  const sources: { name: HistorySource; run: (domain: string) => Promise<History> }[] = [
    {
      name: 'wayback_cdx',
      run: async (domain) => {
        const url = `https://web.archive.org/cdx/search/cdx?url=${domain}&matchType=domain&output=json&fl=timestamp,statuscode,mimetype,original&collapse=digest&limit=${LIMIT}`;
        const r = await request(archive, 'wayback', url);
        return readCdx(domain, r.text, r.attempts);
      },
    },
    {
      name: 'wayback_available',
      run: async (domain) => {
        const base = `https://archive.org/wayback/available?url=${domain}`;
        const first = await request(archive, 'wayback', `${base}&timestamp=19960101`);
        const firstSeen = readAvailable(first.text, first.attempts);
        let lastSeen: string | null = null;
        if (firstSeen !== null) {
          try {
            const last = await request(archive, 'wayback', base);
            lastSeen = readAvailable(last.text, last.attempts);
          } catch (e) { if (e instanceof OutOfTime) throw e; /* the first call answered: keep it */ }
        }
        return { ...blank(firstSeen === null ? 'no_snapshots' : 'no_hits'), partial: true, first_seen: firstSeen, last_seen: lastSeen };
      },
    },
    {
      name: 'commoncrawl',
      run: async (domain) => {
        collections ??= (async () => {
          const r = await request(crawl, 'commoncrawl', 'https://index.commoncrawl.org/collinfo.json');
          const list = parseJson(r.text, r.attempts);
          const apis = Array.isArray(list) ? list.map((c: { 'cdx-api'?: unknown }) => c?.['cdx-api']).filter((a): a is string => typeof a === 'string').slice(0, CC_COLLECTIONS) : [];
          if (apis.length === 0) throw new Failure('BAD_RESPONSE', 200, null, r.attempts);
          return apis;
        })().catch((e: unknown) => { collections = null; throw e; });
        const rows: Capture[] = [];
        let answered = false;
        let attempts = 0;
        let lastFailure: Failure | null = null;
        for (const api of await collections) {
          if (rows.length >= LIMIT) break;
          try {
            const r = await request(crawl, 'commoncrawl', `${api}?url=${domain}&matchType=domain&output=json&fl=timestamp,url,status,mime&limit=${LIMIT}`, true);
            attempts += r.attempts;
            rows.push(...readCommonCrawl(r.text, r.attempts));
            answered = true;
          } catch (e) {
            if (!(e instanceof Failure)) throw e;
            attempts += e.attempts;
            lastFailure = e;
          }
        }
        if (!answered) throw new Failure(lastFailure?.code ?? 'BAD_RESPONSE', lastFailure?.httpStatus ?? null, lastFailure?.detail ?? null, attempts);
        return { ...judge(domain, rows.slice(0, LIMIT), false), partial: true };
      },
    },
  ];
  let collections: Promise<string[]> | null = null;
  const inARow = new Map<HistorySource, number>();

  const fn: HistoryFn = async (domain) => {
    const old = reuse.get(domain);
    if (old) return { ...old.history, reused_from: old.date, source: 'reused' };
    until ??= now() + BUDGET_MS;
    const timeUp = () => blank('not_checked', 'the time for this run is used');
    if (now() > until) return timeUp();
    const errors: HistoryError[] = [];
    for (const s of sources) {
      if ((inARow.get(s.name) ?? 0) >= SOURCE_DOWN_AT) {
        errors.push({ source: s.name, code: 'SKIPPED_SOURCE_DOWN', http_status: null, detail: null, attempts: 0 });
        continue;
      }
      try {
        const answer = await s.run(domain);
        inARow.set(s.name, 0);
        return { ...answer, source: s.name, errors };
      } catch (e) {
        if (e instanceof OutOfTime) return timeUp();
        if (!(e instanceof Failure)) throw e;
        inARow.set(s.name, (inARow.get(s.name) ?? 0) + 1);
        errors.push({ source: s.name, code: e.code, http_status: e.httpStatus, detail: e.detail, attempts: e.attempts });
      }
    }
    return { ...blank('error', 'ALL_SOURCES_FAILED'), source: 'unavailable', errors };
  };
  fn.reuses = (domain) => reuse.has(domain);
  return fn;
}
