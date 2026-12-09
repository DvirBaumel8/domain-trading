import type { FastifyBaseLogger } from 'fastify';
import {
  RdapQueue, resolvesLookup, rdapLookup, siteLookup, systemClock, systemDns, systemFetch,
  type Clock, type DnsFn, type FetchLike, type ProbeCtx, type RdapResult, type Site, type SiteResult, type Tri,
} from './probe.js';

export type Lookup = 'rdap' | 'dns' | 'http';
export const TLDS = ['ai', 'io'] as const;

export interface Ending {
  tld: (typeof TLDS)[number];
  name: string;
  registered: Tri;
  created: string | null;
  resolves: Tri;
  site: Site;
  httpStatus: number | null;
  finalHost: string | null;
  unknown: Lookup[];
}
export interface EndingsResult { domain: string; checkedAt: Date; cached: boolean; endings: Ending[] }
export type EndingsFn = (domain: string) => Promise<EndingsResult>;

export interface Lookups {
  rdap: (name: string, ctx: ProbeCtx, queue: RdapQueue) => Promise<RdapResult>;
  resolves: (name: string, ctx: ProbeCtx) => Promise<Tri>;
  site: (name: string, ctx: ProbeCtx) => Promise<SiteResult>;
}

export interface EndingsOptions {
  log: Pick<FastifyBaseLogger, 'info' | 'warn'>;
  fetchFn?: FetchLike;
  dns?: DnsFn;
  clock?: Clock;
  queue?: RdapQueue;
  lookups?: Partial<Lookups>;
}

const FULL_TTL_MS = 6 * 3_600_000;
const PARTIAL_TTL_MS = 5 * 60_000;
const MAX_ENTRIES = 1000;
const MAX_CONCURRENT = 3;
const DEADLINE_MS = 12_000;

const allUnknown = (tld: Ending['tld'], name: string): Ending => ({
  tld, name, registered: 'unknown', created: null, resolves: 'unknown', site: 'unknown', httpStatus: null, finalHost: null, unknown: ['rdap', 'dns', 'http'],
});

const logValue = (e: Ending): string =>
  `registered=${e.registered} resolves=${e.resolves} site=${e.site} status=${e.httpStatus ?? 'null'} host=${e.finalHost ?? 'null'} unknown=${e.unknown.length > 0 ? e.unknown.join(',') : '-'}`;

/** Looks at name.ai and name.io for one .com name. Display and logging only; it never throws. */
export class EndingsService {
  private readonly clock: Clock;
  private readonly fetchFn: FetchLike;
  private readonly dns: DnsFn;
  private readonly queue: RdapQueue;
  private readonly lookups: Lookups;
  private readonly cache = new Map<string, { result: EndingsResult; expires: number }>();
  private readonly inflight = new Map<string, Promise<EndingsResult>>();
  private active = 0;
  private readonly waiters: (() => void)[] = [];

  constructor(private readonly opts: EndingsOptions) {
    this.clock = opts.clock ?? systemClock;
    this.fetchFn = opts.fetchFn ?? systemFetch;
    this.dns = opts.dns ?? systemDns;
    this.queue = opts.queue ?? new RdapQueue(this.clock);
    this.lookups = { rdap: rdapLookup, resolves: resolvesLookup, site: siteLookup, ...opts.lookups };
  }

  readonly check: EndingsFn = async (domain) => {
    const hit = this.cache.get(domain);
    if (hit && hit.expires > this.clock.now()) return { ...hit.result, cached: true };
    const running = this.inflight.get(domain);
    if (running) return { ...(await running) };
    const job = this.run(domain).finally(() => this.inflight.delete(domain));
    this.inflight.set(domain, job);
    return { ...(await job) };
  };

  private async acquire(): Promise<void> {
    if (this.active < MAX_CONCURRENT) { this.active++; return; }
    await new Promise<void>((resolve) => this.waiters.push(resolve)); // the slot is handed over, `active` stays
  }

  private release(): void {
    const next = this.waiters.shift();
    if (next) next(); else this.active--;
  }

  private async run(domain: string): Promise<EndingsResult> {
    await this.acquire();
    try {
      const label = domain.slice(0, -'.com'.length);
      let expired = false;
      const deadline = this.clock.sleep(DEADLINE_MS).then((): null => { expired = true; return null; });
      const ctx: ProbeCtx = { fetchFn: this.fetchFn, dns: this.dns, clock: this.clock, cancelled: () => expired };
      const endings = await Promise.all(TLDS.map((tld) => this.probeEnding(label, tld, ctx, deadline)));
      const result: EndingsResult = { domain, checkedAt: new Date(this.clock.now()), cached: false, endings };
      this.opts.log.info({ domain, ai: logValue(endings[0]!), io: logValue(endings[1]!) }, 'other-endings');
      const ttl = endings.some((e) => e.unknown.length > 0) ? PARTIAL_TTL_MS : FULL_TTL_MS;
      this.cache.delete(domain);
      this.cache.set(domain, { result, expires: this.clock.now() + ttl });
      while (this.cache.size > MAX_ENTRIES) this.cache.delete(this.cache.keys().next().value as string);
      return result;
    } finally { this.release(); }
  }

  /** RDAP and the DNS then GET path run at the same time. The deadline turns what is unfinished into `unknown`. */
  private async probeEnding(label: string, tld: Ending['tld'], ctx: ProbeCtx, deadline: Promise<null>): Promise<Ending> {
    const name = `${label}.${tld}`;
    try {
      const rdapP = this.lookups.rdap(name, ctx, this.queue);
      const resolvesP = this.lookups.resolves(name, ctx);
      const siteP = resolvesP.then((r) => (r === 'yes' ? this.lookups.site(name, ctx) : null));
      for (const p of [rdapP, resolvesP, siteP]) p.catch(() => {}); // a late failure is read below, never unhandled

      const rdap = await Promise.race([rdapP, deadline]);
      const resolves: Tri = (await Promise.race([resolvesP, deadline])) ?? 'unknown';
      const site = resolves === 'yes' ? await Promise.race([siteP, deadline]) : null;

      const unknown: Lookup[] = [];
      const registered: Tri = rdap?.registered ?? 'unknown';
      if (registered === 'unknown') unknown.push('rdap');
      if (resolves === 'unknown') unknown.push('dns');
      let out: SiteResult;
      if (resolves === 'no') out = { site: 'none', httpStatus: null, finalHost: null };
      else if (resolves === 'unknown') out = { site: 'unknown', httpStatus: null, finalHost: null };
      else out = site ?? { site: 'unknown', httpStatus: null, finalHost: null };
      if (resolves === 'yes' && out.site === 'unknown') unknown.push('http');
      return {
        tld, name, registered, created: registered === 'yes' ? rdap?.created ?? null : null, resolves,
        site: out.site, httpStatus: out.httpStatus, finalHost: out.finalHost, unknown,
      };
    } catch (e) {
      this.opts.log.warn({ tld, err: e instanceof Error ? e.constructor.name : typeof e }, 'other-endings probe failed');
      return allUnknown(tld, name);
    }
  }
}
