import { Resolver } from 'node:dns/promises';
import { isIP } from 'node:net';

/** Time as the code sees it. Tests inject a manual clock; nothing here reads the real time directly. */
export interface Clock { now(): number; sleep(ms: number): Promise<void> }
export const systemClock: Clock = {
  now: () => Date.now(),
  sleep: (ms) => new Promise((resolve) => { setTimeout(resolve, ms).unref(); }),
};

/** One DNS question. Rejects with an error whose `code` is the resolver code (`ENOTFOUND`, `ENODATA`, `ESERVFAIL`, ...). */
export type DnsFn = (host: string, type: 'A' | 'AAAA') => Promise<string[]>;
export const systemDns: DnsFn = (host, type) => {
  const r = new Resolver({ timeout: 3000, tries: 1 });
  return type === 'A' ? r.resolve4(host) : r.resolve6(host);
};

export type FetchLike = (url: string, init: RequestInit) => Promise<Response>;
export const systemFetch: FetchLike = (url, init) => fetch(url, init);

export type Tri = 'yes' | 'no' | 'unknown';
export type Site = 'live' | 'parked' | 'redirect_to_com' | 'redirect_other' | 'none' | 'unknown';
export interface RdapResult { registered: Tri; created: string | null }
export interface SiteResult { site: Site; httpStatus: number | null; finalHost: string | null }
/** `cancelled` turns true when the check's deadline has passed: no new request is sent after that. */
export interface ProbeCtx { fetchFn: FetchLike; dns: DnsFn; clock: Clock; cancelled?: () => boolean }

const USER_AGENT = 'domain-trading-api';
const RDAP_BASE = 'https://rdap.identitydigital.services/rdap/domain/';

class TimeoutError extends Error {}

/** Runs `run` with a deadline on the injected clock. Aborts the request only when the deadline wins. */
async function limited<T>(clock: Clock, ms: number, run: (signal: AbortSignal) => Promise<T>): Promise<T> {
  const ctl = new AbortController();
  let done = false;
  let timedOut = false;
  const timer = clock.sleep(ms).then((): never => {
    if (!done) { timedOut = true; ctl.abort(); }
    throw new TimeoutError();
  });
  try {
    return await Promise.race([run(ctl.signal), timer]);
  } catch (e) {
    throw timedOut ? new TimeoutError() : e; // the abort may reject the request first
  } finally { done = true; }
}

/** Reads at most `maxBytes` of the body, and stops after `stopMs` when given; the rest is cancelled. */
async function readCapped(res: Response, maxBytes: number, clock: Clock, stopMs?: number): Promise<string> {
  if (!res.body) return '';
  const reader = res.body.getReader();
  const stop = stopMs === undefined ? new Promise<'stop'>(() => {}) : clock.sleep(stopMs).then(() => 'stop' as const);
  const chunks: Uint8Array[] = [];
  let size = 0;
  try {
    while (size < maxBytes) {
      const r = await Promise.race([reader.read(), stop]);
      if (r === 'stop' || r.done) break;
      chunks.push(r.value);
      size += r.value.length;
    }
  } finally { void reader.cancel().catch(() => {}); }
  return Buffer.concat(chunks).subarray(0, maxBytes).toString('utf8');
}

const dropBody = (res: Response): void => { void res.body?.cancel().catch(() => {}); };

// ---------- RDAP ----------

/** One shared queue for the RDAP server: one request at a time, at least `gapMs` between sends, and a request that would wait over `maxWaitMs` is not sent. */
export class RdapQueue {
  private reserved = -Infinity;
  private lastSent = -Infinity;
  private tail: Promise<void> = Promise.resolve();
  constructor(private readonly clock: Clock, private readonly gapMs = 1200, private readonly maxWaitMs = 6000) {}

  async run<T>(fn: () => Promise<T>, skip?: () => boolean): Promise<{ sent: true; value: T } | { sent: false }> {
    const t0 = this.clock.now();
    const start = Math.max(t0, this.reserved);
    if (start - t0 > this.maxWaitMs) return { sent: false };
    this.reserved = start + this.gapMs;
    const prev = this.tail;
    let release!: () => void;
    this.tail = new Promise<void>((r) => { release = r; });
    try {
      await prev;
      const wait = Math.max(start, this.lastSent + this.gapMs) - this.clock.now();
      if (wait > 0) await this.clock.sleep(wait);
      if (skip?.()) return { sent: false };
      this.lastSent = this.clock.now();
      return { sent: true, value: await fn() };
    } finally { release(); }
  }
}

/** RDAP says whether `name` is registered. Anything but a clear answer is `unknown`. Never throws on a network or parse problem. */
export async function rdapLookup(name: string, ctx: ProbeCtx, queue: RdapQueue): Promise<RdapResult> {
  const unknown: RdapResult = { registered: 'unknown', created: null };
  try {
    const out = await queue.run(() => limited(ctx.clock, 5000, async (signal): Promise<RdapResult> => {
      const res = await ctx.fetchFn(RDAP_BASE + encodeURIComponent(name), {
        method: 'GET', redirect: 'manual', signal, headers: { accept: 'application/rdap+json', 'user-agent': USER_AGENT },
      });
      if (res.status !== 200) {
        dropBody(res);
        return res.status === 404 && /application\/(rdap\+)?json/i.test(res.headers.get('content-type') ?? '') ? { registered: 'no', created: null } : unknown;
      }
      const body = JSON.parse(await readCapped(res, 256 * 1024, ctx.clock)) as { ldhName?: unknown; events?: unknown } | null;
      if (typeof body?.ldhName !== 'string' || body.ldhName.toLowerCase().replace(/\.$/, '') !== name) return unknown;
      const events = Array.isArray(body.events) ? (body.events as { eventAction?: unknown; eventDate?: unknown }[]) : [];
      const reg = events.find((e) => e?.eventAction === 'registration' && typeof e.eventDate === 'string' && /^\d{4}-\d{2}-\d{2}/.test(e.eventDate));
      return { registered: 'yes', created: reg ? (reg.eventDate as string).slice(0, 10) : null };
    }), ctx.cancelled);
    return out.sent ? out.value : unknown;
  } catch {
    return unknown;
  }
}

// ---------- DNS ----------

const NO_ANSWER = new Set(['ENOTFOUND', 'ENODATA']);

async function addresses(host: string, type: 'A' | 'AAAA', ctx: ProbeCtx): Promise<string[]> {
  try {
    return await limited(ctx.clock, 3000, () => ctx.dns(host, type));
  } catch (e) {
    if (NO_ANSWER.has((e as { code?: string } | null)?.code ?? '')) return [];
    throw e;
  }
}

/** `resolves`: an A answer, or an AAAA answer when A is empty. NXDOMAIN and NODATA are `no`; any other failure is `unknown`. */
export async function resolvesLookup(name: string, ctx: ProbeCtx): Promise<Tri> {
  try {
    if ((await addresses(name, 'A', ctx)).length > 0) return 'yes';
    return (await addresses(name, 'AAAA', ctx)).length > 0 ? 'yes' : 'no';
  } catch {
    return 'unknown';
  }
}

// ---------- public-address check ----------

function v4Public(a: number[]): boolean {
  const [p, q] = a as [number, number, number, number];
  if (p === 0 || p === 10 || p === 127 || p >= 224) return false;
  if (p === 100 && q >= 64 && q <= 127) return false;
  if (p === 169 && q === 254) return false;
  if (p === 172 && q >= 16 && q <= 31) return false;
  if (p === 192 && ((q === 0 && a[2] === 0) || q === 168)) return false;
  if (p === 198 && (q === 18 || q === 19)) return false;
  return true;
}

function v6Groups(s: string): number[] | null {
  let str = s.toLowerCase().split('%')[0]!;
  const dotted = /(\d+\.\d+\.\d+\.\d+)$/.exec(str);
  if (dotted) {
    const o = dotted[1]!.split('.').map(Number);
    if (o.some((x) => x > 255)) return null;
    str = str.slice(0, -dotted[1]!.length) + ((o[0]! << 8) | o[1]!).toString(16) + ':' + ((o[2]! << 8) | o[3]!).toString(16);
  }
  const halves = str.split('::');
  if (halves.length > 2) return null;
  const parse = (x: string) => (x === '' ? [] : x.split(':').map((g) => parseInt(g, 16)));
  const head = parse(halves[0]!);
  const tail = halves.length === 2 ? parse(halves[1]!) : [];
  const fill = 8 - head.length - tail.length;
  if ((halves.length === 1 && fill !== 0) || fill < 0) return null;
  const groups = [...head, ...new Array<number>(halves.length === 2 ? fill : 0).fill(0), ...tail];
  return groups.length === 8 && groups.every((g) => Number.isInteger(g) && g >= 0 && g <= 0xffff) ? groups : null;
}

/** True only for an address that is public. Anything that does not parse is not public. */
export function isPublicAddress(addr: string): boolean {
  const kind = isIP(addr);
  if (kind === 4) return v4Public(addr.split('.').map(Number));
  if (kind !== 6) return false;
  const g = v6Groups(addr);
  if (!g) return false;
  const embedded = (): number[] => [g[6]! >> 8, g[6]! & 255, g[7]! >> 8, g[7]! & 255];
  if (g.every((x) => x === 0)) return false; // ::
  if (g.slice(0, 7).every((x) => x === 0) && g[7] === 1) return false; // ::1
  if (g.slice(0, 5).every((x) => x === 0) && g[5] === 0xffff) return v4Public(embedded()); // ::ffff:a.b.c.d
  if (g[0] === 0x64 && g[1] === 0xff9b && g.slice(2, 6).every((x) => x === 0)) return v4Public(embedded()); // 64:ff9b::/96
  if ((g[0]! & 0xfe00) === 0xfc00) return false; // fc00::/7
  if ((g[0]! & 0xffc0) === 0xfe80) return false; // fe80::/10
  if ((g[0]! & 0xff00) === 0xff00) return false; // multicast
  return true;
}

/** A and AAAA, both. Every address must be public; a host with no address at all is refused. */
async function hostCheck(host: string, ctx: ProbeCtx): Promise<'public' | 'refused' | 'failed'> {
  const [a, b] = await Promise.allSettled([addresses(host, 'A', ctx), addresses(host, 'AAAA', ctx)]);
  const found = [a, b].flatMap((r) => (r.status === 'fulfilled' ? r.value : []));
  if (found.some((x) => !isPublicAddress(x))) return 'refused';
  if (a.status === 'rejected' || b.status === 'rejected') return 'failed';
  return found.length > 0 ? 'public' : 'refused';
}

function urlAllowed(url: URL, isRedirect: boolean): boolean {
  if (url.protocol !== 'https:' && !(isRedirect && url.protocol === 'http:')) return false;
  if (url.username !== '' || url.password !== '' || url.port !== '') return false;
  const host = url.hostname.toLowerCase().replace(/\.$/, '');
  if (host === '' || host.startsWith('[') || isIP(host) !== 0 || /(^|\.)\d+$/.test(host)) return false;
  return !(host === 'localhost' || /\.(local|internal|localhost)$/.test(host));
}

// ---------- the page ----------

const PARKED_HOSTS = ['sedo.com', 'sedoparking.com', 'dan.com', 'afternic.com', 'hugedomains.com', 'godaddy.com', 'atom.com', 'squadhelp.com', 'bodis.com', 'parkingcrew.net', 'above.com', 'namecheap.com', 'porkbun.com', 'spaceship.com', 'dynadot.com', 'undeveloped.com', 'domainmarket.com', 'buydomains.com', 'parklogic.com', 'namebright.com', 'uniregistry.com', 'park.io', 'sav.com', 'epik.com', 'fabulous.com', 'namesilo.com', 'ionos.com', 'register.com', 'networksolutions.com'];
export const PARKED_HOST_LIST: readonly string[] = PARKED_HOSTS;
const PARKED_PHRASES = [
  'domain (name )?(is |may be )?for sale', 'buy this domain', 'is available for purchase', 'domain is parked', 'parked (domain|free|by)', 'domain parking',
  'inquire about this domain', 'make an offer', 'purchase this domain', 'get this domain', 'domain (has )?expired', 'coming soon', 'under construction',
  'website (is )?coming', 'default web site page', 'welcome to nginx', 'apache2 (ubuntu )?default', 'it works!', 'index of /', 'account suspended', 'future home of',
  'this domain is registered', 'renew(al)? (this|your) domain', 'this (web )?site can.t be reached', '\\blander\\b',
];
export const PARKED_PHRASE_SOURCES: readonly string[] = PARKED_PHRASES;
const PARKED_RE = new RegExp(PARKED_PHRASES.join('|'), 'i');
const REDIRECT_HINT = /meta[^>]*http-equiv\s*=\s*["']?refresh|window\.location|location\.href/i;

const underHost = (host: string, domain: string): boolean => host === domain || host.endsWith(`.${domain}`);

export function visibleText(html: string): string {
  return html
    .replace(/<script\b[\s\S]*?<\/script\s*>/gi, ' ').replace(/<style\b[\s\S]*?<\/style\s*>/gi, ' ').replace(/<noscript\b[\s\S]*?<\/noscript\s*>/gi, ' ')
    .replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
}

/** The parked / live decision for a 200 page. `html` is at most the first 64 KB. */
export function classifyPage(name: string, finalHost: string, html: string): Site {
  if (PARKED_HOSTS.some((d) => underHost(finalHost, d))) return 'parked';
  const text = visibleText(html);
  if (text.length === 0 && html.trim() === '') return 'none';
  if (PARKED_RE.test(text.slice(0, 4000))) return 'parked';
  if (text.length < 200) return REDIRECT_HINT.test(html.slice(0, 3000)) ? 'parked' : 'none';
  if (underHost(finalHost, name)) return 'live';
  return underHost(finalHost, `${name.slice(0, name.lastIndexOf('.'))}.com`) ? 'redirect_to_com' : 'redirect_other';
}

const REDIRECTS = new Set([301, 302, 303, 307, 308]);
const NONE: SiteResult = { site: 'none', httpStatus: null, finalHost: null };
const UNKNOWN: SiteResult = { site: 'unknown', httpStatus: null, finalHost: null };

/** One GET of `https://<name>/`, redirects by hand (5 at most), every hop vetted. `site: "unknown"` means a timeout or a failed hop lookup. */
export async function siteLookup(name: string, ctx: ProbeCtx): Promise<SiteResult> {
  let url = new URL(`https://${name}/`);
  for (let followed = 0; ; followed++) {
    if (ctx.cancelled?.()) return UNKNOWN;
    if (!urlAllowed(url, followed > 0)) return NONE;
    const safety = await hostCheck(url.hostname, ctx);
    if (safety === 'failed') return UNKNOWN;
    if (safety === 'refused') return NONE;
    if (ctx.cancelled?.()) return UNKNOWN;
    let res: Response;
    try {
      res = await limited(ctx.clock, 6000, (signal) => ctx.fetchFn(url.href, { method: 'GET', redirect: 'manual', signal, headers: { accept: 'text/html', 'user-agent': USER_AGENT } }));
    } catch (e) {
      return e instanceof TimeoutError ? UNKNOWN : NONE; // refused connection, TLS error and the like
    }
    const location = res.headers.get('location');
    if (REDIRECTS.has(res.status) && location) {
      dropBody(res);
      if (followed >= 5) return NONE;
      try { url = new URL(location, url); } catch { return NONE; }
      continue;
    }
    const host = url.hostname.toLowerCase().replace(/\.$/, '');
    if (res.status !== 200) { dropBody(res); return { site: 'none', httpStatus: res.status, finalHost: host }; }
    if (PARKED_HOSTS.some((d) => underHost(host, d))) { dropBody(res); return { site: 'parked', httpStatus: 200, finalHost: host }; }
    let html: string;
    try { html = await readCapped(res, 64 * 1024, ctx.clock, 3000); } catch { return { site: 'none', httpStatus: 200, finalHost: host }; }
    return { site: classifyPage(name, host, html), httpStatus: 200, finalHost: host };
  }
}
