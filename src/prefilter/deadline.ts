// CR-domain-prefilter-and-comps-path: a missed day turns the run red. Pure apart from the folder read; the clock and the day gate are passed in.
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { utcDate } from './peek.js';

/** The day must be logged by this UTC hour once its files are ready (18:00 IST, before the buy search). */
export const DEADLINE_UTC_HOUR = 16;
export type Outcome = 'wrote' | 'already logged' | 'not ready' | 'stale';

/** One line of the job summary: what started the run and what it did. */
export const summaryLine = (trigger: string | undefined, outcome: string) => `prefilter: trigger \`${trigger || 'unknown'}\`, outcome \`${outcome}\`\n`;

/**
 * 1 (red) only when, at `now`, the files of the day are ready, the deadline has passed and `runs/<day>.json` is missing in `folder`.
 * The day gate is asked only when the day is missing and past the deadline.
 */
export async function deadlineCheck(folder: string, now: number, ready: (day: string) => Promise<boolean>): Promise<{ code: 0 | 1; message: string }> {
  const day = utcDate(now);
  if (existsSync(join(folder, 'runs', `${day}.json`))) return { code: 0, message: `${day} is logged` };
  if (new Date(now).getUTCHours() < DEADLINE_UTC_HOUR) return { code: 0, message: `${day} not logged yet; the deadline is ${DEADLINE_UTC_HOUR}:00 UTC` };
  if (!(await ready(day))) return { code: 0, message: `${day} not logged; the files of the day are not ready` };
  return { code: 1, message: `${day} is NOT logged: the files of the day are ready and it is past ${DEADLINE_UTC_HOUR}:00 UTC` };
}
