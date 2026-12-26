// CR-domain-prefilter-and-comps-path: the deadline check after the run, with a fake clock and a temp shadow-log folder.
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { deadlineCheck, summaryLine, waitForDay } from '../src/prefilter/deadline.js';

let dir: string;
beforeEach(() => { dir = mkdtempSync(join(tmpdir(), 'deadline-')); });
afterEach(() => rmSync(dir, { recursive: true, force: true }));

const at = (iso: string) => Date.parse(iso);
const logDay = (day: string) => { mkdirSync(join(dir, 'runs'), { recursive: true }); writeFileSync(join(dir, 'runs', `${day}.json`), '{}\n'); };
function gate(answer: boolean) {
  const asked: string[] = [];
  return { asked, ready: async (day: string) => { asked.push(day); return answer; } };
}

describe('deadlineCheck', () => {
  it('files ready, past 16:00 UTC, no runs/<today>.json: exit 1 (red)', async () => {
    const g = gate(true);
    const r = await deadlineCheck(dir, at('2026-12-12T17:10:00Z'), g.ready);
    expect(r.code).toBe(1);
    expect(r.message).toMatch(/2026-12-12 is NOT logged/);
    expect(g.asked).toEqual(['2026-12-12']);
  });
  it('exactly 16:00 UTC counts as past the deadline', async () => {
    expect((await deadlineCheck(dir, at('2026-12-12T16:00:00Z'), gate(true).ready)).code).toBe(1);
  });
  it('the day already logged: exit 0, the files are not asked', async () => {
    logDay('2026-12-12');
    const g = gate(true);
    expect((await deadlineCheck(dir, at('2026-12-12T20:00:00Z'), g.ready)).code).toBe(0);
    expect(g.asked).toEqual([]);
  });
  it('only yesterday logged does not count for today', async () => {
    logDay('2026-12-11');
    expect((await deadlineCheck(dir, at('2026-12-12T20:00:00Z'), gate(true).ready)).code).toBe(1);
  });
  it('before the deadline: exit 0 whether or not the files are ready, and they are not asked', async () => {
    const g = gate(true);
    expect((await deadlineCheck(dir, at('2026-12-12T15:59:59Z'), g.ready)).code).toBe(0);
    expect((await deadlineCheck(dir, at('2026-12-12T09:00:00Z'), gate(false).ready)).code).toBe(0);
    expect(g.asked).toEqual([]);
  });
  it('files not ready past the deadline: exit 0 (nothing to log yet)', async () => {
    const r = await deadlineCheck(dir, at('2026-12-12T18:00:00Z'), gate(false).ready);
    expect(r).toMatchObject({ code: 0 });
    expect(r.message).toMatch(/not ready/);
  });
  it('after midnight UTC the day is the new UTC date, before its deadline: exit 0', async () => {
    expect((await deadlineCheck(dir, at('2026-12-13T00:30:00Z'), gate(true).ready)).code).toBe(0);
  });
});

describe('waitForDay', () => {
  // The files are ready from `readyAt`; the fake clock moves only when the code sleeps.
  async function run(start: string, readyAt: string, scheduled = true) {
    let clock = at(start), asked = 0;
    const r = await waitForDay(async () => { asked++; return { ready: clock >= at(readyAt) }; }, scheduled, () => clock, async (ms) => { clock += ms; });
    return { ready: r.ready, asked, end: new Date(clock).toISOString().slice(11, 16) };
  }
  it('the noon tick waits until the files are built (the 24 and 25 Dec 2026 misses)', async () => {
    expect(await run('2026-12-25T12:26:00Z', '2026-12-25T14:05:00Z')).toMatchObject({ ready: true, end: '14:06' });
  });
  it('gives up at 15:00 UTC, so the job ends inside its 350 minutes', async () => {
    expect(await run('2026-12-25T10:30:00Z', '2026-12-25T18:00:00Z')).toMatchObject({ ready: false, end: '15:00' });
  });
  it('asks once before the window, after it, and on a dispatch', async () => {
    for (const [start, scheduled] of [['2026-12-25T10:29:00Z', true], ['2026-12-25T15:00:00Z', true], ['2026-12-25T00:24:00Z', true], ['2026-12-25T12:26:00Z', false]] as const) {
      expect(await run(start, '2026-12-25T23:00:00Z', scheduled)).toMatchObject({ ready: false, asked: 1 });
    }
  });
  it('the workflow leaves room for the wait and 80 minutes of work, under the 360 of GitHub', () => {
    const minutes = Number(/timeout-minutes: (\d+)/.exec(readFileSync('.github/workflows/prefilter.yml', 'utf8'))![1]);
    expect(minutes).toBeGreaterThanOrEqual(270 + 80);
    expect(minutes).toBeLessThan(360);
  });
});

describe('the job summary', () => {
  it('names the trigger and the outcome', () => {
    expect(summaryLine('schedule', 'already logged')).toBe('prefilter: trigger `schedule`, outcome `already logged`\n');
    expect(summaryLine(undefined, 'wrote')).toContain('trigger `unknown`');
  });
  it('prefilter.ts reports each of the four outcomes', () => {
    const script = readFileSync('scripts/prefilter.ts', 'utf8');
    for (const o of ['wrote', 'already logged', 'not ready', 'stale']) expect(script).toContain(`report('${o}')`);
    expect(script).toContain('GITHUB_STEP_SUMMARY');
    expect(script).toContain('GITHUB_EVENT_NAME');
  });
});
