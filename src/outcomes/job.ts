// CR-OUTCOMES-P1: the weekly job. Reads /api/stats, shadow-log and the two X CSVs in the checkout; builds weekly/<week>.md and .jsonl (scripts/outcomes-write.ts writes them).
// Network: /api/stats, and X's API only when X_BEARER_TOKEN is set. Never imported by the service (tests/outcomes-isolation.test.ts).
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { readStats, weekEnd } from './avc.js';
import { checkRows, jsonl, markdown } from './report.js';
import { inWeek, scoreClose, scoreCloseRows, type CloseIn, type ShadowIn } from './score-close.js';
import { problems, type OutcomeRow } from './schema.js';
import { readX } from './x.js';

export const POSTS_CSV = 'docs/requests/outcomes/x-posts.csv';
export const MANUAL_CSV = 'docs/requests/outcomes/x-manual.csv';

export interface JobOptions { env: Record<string, string | undefined>; outDir: string; shadowDir?: string; repoRoot?: string; now?: number; fetchFn?: typeof fetch }

/** The Monday of the week that ended before `now` (the cron runs on Monday, the report covers the week just over). */
export function reportWeek(now: number): string {
  const d = new Date(now);
  const sinceMon = (d.getUTCDay() + 6) % 7;
  return new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() - sinceMon - 7)).toISOString().slice(0, 10);
}
const readOr = (p: string): string => (existsSync(p) ? readFileSync(p, 'utf8') : '');
const dayFiles = (dir: string): { date: string; text: string }[] => (existsSync(dir) ? readdirSync(dir).filter((f) => /^\d{4}-\d{2}-\d{2}\.jsonl$/.test(f)).map((f) => ({ date: f.slice(0, 10), text: readFileSync(join(dir, f), 'utf8') })) : []);

export interface JobResult { say: string[]; files: { name: string; text: string }[] }

export async function runJob(o: JobOptions): Promise<JobResult> {
  const now = o.now ?? Date.now();
  const week = reportWeek(now);
  const end = weekEnd(week);
  const root = o.repoRoot ?? '.';
  const say: string[] = [];
  const rows: OutcomeRow[] = [];

  const stats = await readStats(o.env.AVC_STATS_URL, o.env.AVC_STATS_TOKEN, week, o.fetchFn);
  if (stats.ok) rows.push(...stats.rows);
  say.push(stats.ok ? 'stats read' : stats.line);

  const x = await readX({ token: o.env.X_BEARER_TOKEN, postsCsv: readOr(join(root, POSTS_CSV)), manualCsv: readOr(join(root, MANUAL_CSV)), week, now, fetchFn: o.fetchFn });
  rows.push(...x.rows);
  say.push(`x_source ${x.xSource}`);

  let sc = null as ReturnType<typeof scoreClose> | null;
  const shadowMissing = !o.shadowDir || !existsSync(join(o.shadowDir, 'shadow'));
  if (!shadowMissing && o.shadowDir) {
    sc = scoreClose(inWeek(dayFiles(join(o.shadowDir, 'shadow')), week, end) as ShadowIn[], inWeek(dayFiles(join(o.shadowDir, 'closes')), week, end) as CloseIn[]);
    rows.push(...scoreCloseRows(week, sc));
  }
  say.push(shadowMissing ? 'shadow-log not found' : 'shadow-log read');

  checkRows(rows); // the job exits non-zero and writes nothing when any row fails
  const prev = parsePrev(join(o.outDir, 'weekly', `${reportWeek(now - 7 * 86_400_000)}.jsonl`));
  const md = markdown({ week, rows, prev, statsLine: stats.ok ? null : stats.line, xSource: x.xSource, xBad: x.bad, sc, shadowMissing });
  say.push(`report weekly/${week}.md and weekly/${week}.jsonl (${rows.length} rows)`);
  return { say, files: [{ name: `${week}.md`, text: md }, { name: `${week}.jsonl`, text: jsonl(rows) }] };
}

function parsePrev(file: string): OutcomeRow[] {
  return readOr(file).split('\n').filter(Boolean).flatMap((l) => { try { const r = JSON.parse(l) as unknown; return problems(r).length ? [] : [r as OutcomeRow]; } catch { return []; } });
}
