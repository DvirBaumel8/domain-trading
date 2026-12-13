// CR-OUTCOMES-P1 part C: X post metrics. The official API on the free tier (only with X_BEARER_TOKEN), else the hand-filled CSV.
// One call at most, no retry, no other host. The CSVs are read from the checkout (docs/requests/outcomes/), never written.
import { REF_RE, row, type OutcomeRow, type Window } from './schema.js';

export const X_HOST = 'api.x.com';
const POST_ID = /^[0-9]{5,25}$/;
const API_FIELDS = [['impression_count', 'impressions'], ['like_count', 'likes'], ['retweet_count', 'reposts'], ['reply_count', 'replies']] as const;
const MANUAL_METRICS = ['impressions', 'likes', 'reposts', 'replies', 'clicks'] as const;
const DAY = 86_400_000;

export interface Post { id: string; postedAt: number }
export interface XResult { xSource: 'api' | 'manual'; rows: OutcomeRow[]; bad: string[] }

export function parsePosts(csv: string): { posts: Post[]; bad: string[] } {
  const posts: Post[] = []; const bad: string[] = [];
  csv.split('\n').map((l) => l.trim()).forEach((l, i) => {
    if (!l || (i === 0 && l.startsWith('post_id'))) return;
    const [id = '', at = '', ...rest] = l.split(',').map((c) => c.trim());
    const t = Date.parse(at);
    if (!POST_ID.test(id) || rest.length || !/^\d{4}-\d{2}-\d{2}/.test(at) || Number.isNaN(t)) bad.push(`x-posts.csv line ${i + 1} skipped`);
    else posts.push({ id, postedAt: t });
  });
  return { posts, bad };
}

export function parseManual(csv: string, week: string): { rows: OutcomeRow[]; bad: string[] } {
  const rows: OutcomeRow[] = []; const bad: string[] = [];
  const lines = csv.split('\n').map((l) => l.trim());
  const header = (lines[0] ?? '').split(',').map((c) => c.trim());
  if (header[0] !== 'post_id' || header[1] !== 'window') return { rows, bad: lines[0] ? ['x-manual.csv header skipped'] : [] };
  lines.slice(1).forEach((l, i) => {
    if (!l) return;
    const c = l.split(',').map((x) => x.trim());
    const w = c[1];
    if (c.length !== header.length || !POST_ID.test(c[0] ?? '') || (w !== '48h' && w !== '7d')) { bad.push(`x-manual.csv line ${i + 2} skipped`); return; }
    const made: OutcomeRow[] = [];
    for (let k = 2; k < header.length; k++) {
      const m = header[k] as (typeof MANUAL_METRICS)[number];
      const cell = c[k] ?? '';
      if (cell === '') continue;
      if (!(MANUAL_METRICS as readonly string[]).includes(m) || !/^\d{1,12}$/.test(cell)) { bad.push(`x-manual.csv line ${i + 2} skipped`); return; }
      made.push(row(week, 'x', m, w as Window, Number(cell), 'x_manual', `x-${c[0]}`));
    }
    rows.push(...made);
  });
  return { rows, bad };
}

/** The window a post is due for in this run: 48h from 48 hours old, 7d from 7 days old, nothing after 14 days. */
export function dueWindow(postedAt: number, now: number): '48h' | '7d' | null {
  const age = now - postedAt;
  if (age >= 7 * DAY && age < 14 * DAY) return '7d';
  if (age >= 2 * DAY && age < 7 * DAY) return '48h';
  return null;
}

export async function readX(o: { token: string | undefined; postsCsv: string; manualCsv: string; week: string; now: number; fetchFn?: typeof fetch }): Promise<XResult> {
  const { posts, bad } = parsePosts(o.postsCsv);
  const manual = parseManual(o.manualCsv, o.week);
  bad.push(...manual.bad);
  const wanted = new Map(posts.filter((p) => REF_RE.test(`x-${p.id}`)).map((p) => [p.id, dueWindow(p.postedAt, o.now)] as const));
  const due = [...wanted].filter(([, w]) => w !== null);
  let apiRows: OutcomeRow[] = [];
  let xSource: 'api' | 'manual' = 'manual';
  if (o.token && due.length) {
    try {
      const ids = due.slice(0, 100).map(([id]) => id).join(',');
      const res = await (o.fetchFn ?? fetch)(`https://${X_HOST}/2/tweets?ids=${ids}&tweet.fields=public_metrics`, { headers: { authorization: `Bearer ${o.token}` }, redirect: 'error', signal: AbortSignal.timeout(20_000) });
      if (res.status === 200) {
        const body = (await res.json()) as { data?: { id?: unknown; public_metrics?: Record<string, unknown> }[] };
        for (const t of body.data ?? []) {
          const id = typeof t.id === 'string' ? t.id : '';
          const w = wanted.get(id);
          if (!w || !t.public_metrics) continue;
          for (const [f, m] of API_FIELDS) {
            const v = t.public_metrics[f];
            if (typeof v === 'number' && Number.isInteger(v) && v >= 0) apiRows.push(row(o.week, 'x', m, w, v, 'x_api', `x-${id}`));
          }
        }
        xSource = 'api';
      } // 401, 402, 403, 429 and anything else: manual, no retry
    } catch { apiRows = []; } // network error: manual, no retry
  }
  const have = new Set(apiRows.map((r) => `${r.ref}|${r.window}|${r.metric}`));
  const known = new Set(posts.map((p) => `x-${p.id}`));
  const fromCsv = manual.rows.filter((r) => known.has(r.ref ?? '') && !have.has(`${r.ref}|${r.window}|${r.metric}`));
  return { xSource, rows: [...apiRows, ...fromCsv], bad };
}
