// CR-prefilter-missed-schedule-and-alert: the 17:30 UTC alert, with a fake clock and a temp shadow-log folder.
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { missingDayAlert } from '../src/prefilter/deadline.js';

let dir: string;
beforeEach(() => { dir = mkdtempSync(join(tmpdir(), 'alert-')); });
afterEach(() => rmSync(dir, { recursive: true, force: true }));
const at = (iso: string) => Date.parse(iso);
const logDay = (day: string) => { mkdirSync(join(dir, 'runs'), { recursive: true }); writeFileSync(join(dir, 'runs', `${day}.json`), '{}\n'); };

describe('missingDayAlert', () => {
  it('no file for today: exit 1 with a clear message', () => {
    const r = missingDayAlert(dir, at('2026-12-16T17:30:00Z'));
    expect(r.code).toBe(1);
    expect(r.message).toMatch(/2026-12-16 is MISSING on shadow-log at 17:30 UTC/);
  });
  it("only yesterday's file: still red", () => {
    logDay('2026-12-15');
    expect(missingDayAlert(dir, at('2026-12-16T17:30:00Z')).code).toBe(1);
  });
  it("today's file present: exit 0", () => {
    logDay('2026-12-16');
    expect(missingDayAlert(dir, at('2026-12-16T17:30:00Z'))).toEqual({ code: 0, message: '2026-12-16 is logged on shadow-log' });
  });
});

describe('prefilter-alert workflow', () => {
  const wf = readFileSync('.github/workflows/prefilter-alert.yml', 'utf8');
  const on = wf.slice(wf.indexOf('\non:'), wf.indexOf('\npermissions:'));
  it('is dispatch-only and read-only, and checks out shadow-log', () => {
    expect(on).toContain('workflow_dispatch');
    expect(on).not.toMatch(/schedule|push:|pull_request/);
    expect(wf).toContain('contents: read');
    expect(wf).not.toMatch(/contents: write|git push/);
    expect(wf).toContain('ref: shadow-log');
    expect(wf).toContain('npm run -s prefilter-alert -- shadow-log');
  });
  it('states the 17:30 UTC dispatch time, after the file normally lands', () => {
    expect(wf).toContain('17:30 UTC (19:30 IST)');
    expect(wf).not.toContain('16:00 UTC');
  });
});
