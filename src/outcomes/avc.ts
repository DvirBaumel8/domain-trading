// CR-OUTCOMES-P1 part A: one GET /api/stats?from=<Mon>&to=<Sun>&group=source (UTC days). Only `rows` and `totals` are read.
// `internal`, `all` and `origins` are never read. page_views -> visits (never page_views_raw).
import { REF_RE, row, type Line, type Metric, type OutcomeRow } from './schema.js';

const FIELDS: readonly [string, Metric][] = [['page_views', 'visits'], ['free_check_starts', 'free_checks'], ['checkout_clicks', 'checkout_clicks'], ['paid_orders', 'paid_orders']];

export type StatsResult = { ok: true; rows: OutcomeRow[] } | { ok: false; line: string };

export function weekEnd(week: string): string { return new Date(Date.parse(`${week}T00:00:00Z`) + 6 * 86_400_000).toISOString().slice(0, 10); }

/** The line a source tag is summed into. Only x-<id> is a ref; every other tag is summed by prefix and never written. */
export function lineFor(source: string): { line: Line; ref: string | null } {
  if (REF_RE.test(source)) return { line: 'x', ref: source };
  if (source.startsWith('ghl-') || source === 'ghl') return { line: 'ghl', ref: null };
  if (source.startsWith('apify-')) return { line: 'apify', ref: null };
  if (source.startsWith('email-') || source.startsWith('dir-') || source === 'site' || source === '') return { line: 'avc', ref: null };
  return { line: 'other', ref: null };
}

const count = (v: unknown): number | null => (typeof v === 'number' && Number.isInteger(v) && v >= 0 ? v : null);

export function mapStats(body: unknown, week: string): OutcomeRow[] {
  if (typeof body !== 'object' || body === null) return [];
  const b = body as { rows?: unknown; totals?: unknown };
  const sums = new Map<string, { line: Line; ref: string | null; metric: Metric; value: number }>();
  const add = (source: string, rec: Record<string, unknown>): void => {
    const { line, ref } = lineFor(source);
    for (const [field, metric] of FIELDS) {
      const n = count(rec[field]);
      if (n === null) continue;
      const k = `${line}|${ref ?? ''}|${metric}`;
      const cur = sums.get(k);
      if (cur) cur.value += n; else sums.set(k, { line, ref, metric, value: n });
    }
  };
  if (Array.isArray(b.rows)) {
    for (const r of b.rows) if (typeof r === 'object' && r !== null && typeof (r as { source?: unknown }).source === 'string') add((r as { source: string }).source, r as Record<string, unknown>);
  } else if (typeof b.totals === 'object' && b.totals !== null) {
    add('site', b.totals as Record<string, unknown>); // no rows: the totals are the site's own line
  }
  return [...sums.values()].map((s) => row(week, s.line, s.metric, 'week', s.value, 'stats', s.ref));
}

export async function readStats(baseUrl: string | undefined, token: string | undefined, week: string, fetchFn: typeof fetch = fetch): Promise<StatsResult> {
  if (!baseUrl || !token) return { ok: false, line: 'no data source (stats not configured)' };
  try {
    const url = `${baseUrl.replace(/\/+$/, '')}/api/stats?from=${week}&to=${weekEnd(week)}&group=source`;
    const res = await fetchFn(url, { headers: { authorization: `Bearer ${token}` }, redirect: 'error', signal: AbortSignal.timeout(20_000) });
    if (res.status !== 200) return { ok: false, line: 'stats unreachable' };
    return { ok: true, rows: mapStats(await res.json(), week) };
  } catch {
    return { ok: false, line: 'stats unreachable' }; // the message is never printed: it could hold the URL
  }
}
