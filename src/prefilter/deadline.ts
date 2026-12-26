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

/** The alert judges a day only from this UTC hour (the file normally lands 16:30-16:45 UTC); a late tick after UTC midnight is earlier than it. */
export const ALERT_UTC_HOUR = 17;

/**
 * CR-prefilter-missed-schedule-and-alert: the 17:30 UTC (19:30 IST) alert, on a GitHub schedule since 7.15.2 (Gavriel's box routine ends 26 Dec 2026).
 * 1 (red) when `runs/<today UTC>.json` is missing in `folder` at or after 17:00 UTC, whatever the reason; before 17:00 UTC it judges nothing (green). No network.
 */
export function missingDayAlert(folder: string, now: number): { code: 0 | 1; message: string } {
  const day = utcDate(now);
  if (existsSync(join(folder, 'runs', `${day}.json`))) return { code: 0, message: `${day} is logged on shadow-log` };
  if (new Date(now).getUTCHours() < ALERT_UTC_HOUR) return { code: 0, message: `${day} not judged: before ${ALERT_UTC_HOUR}:00 UTC (a late tick after midnight lands here)` };
  return { code: 1, message: `${day} is MISSING on shadow-log at ${new Date(now).toISOString().slice(11, 16)} UTC: dispatch the prefilter workflow now (the buy list needs it)` };
}

/** A scheduled start in this UTC window waits for the day's files (build date about 14:05 UTC, on the site about 14:45 or later) instead of stopping, so the day no longer needs an outside dispatch. */
export const WAIT_FROM_UTC = '10:45';
export const WAIT_UNTIL_UTC = '15:45';
export const WAIT_STEP_MS = 2 * 60_000;

/** Asks `check` until it is ready or the window is closed; outside the window, or not started by the schedule, it asks once. */
export async function waitForDay<T extends { ready: boolean }>(check: () => Promise<T>, scheduled: boolean, now: () => number, sleep: (ms: number) => Promise<void>): Promise<T> {
  for (;;) {
    const answer = await check();
    const clock = new Date(now()).toISOString().slice(11, 16);
    if (answer.ready || !scheduled || clock < WAIT_FROM_UTC || clock >= WAIT_UNTIL_UTC) return answer;
    await sleep(WAIT_STEP_MS);
  }
}
