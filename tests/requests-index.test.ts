// tools/requests_index.mjs builds docs/requests/INDEX.md. Bots add request files with any first line, so the build must
// never fail on one and must never turn CI red; DOM regenerates INDEX.md when it handles requests (it may lag a bot push).
import { describe, expect, it } from 'vitest';
// @ts-expect-error plain .mjs tool without types
import { buildIndex } from '../tools/requests_index.mjs';

describe('docs/requests index', () => {
  it('builds over every request file without throwing, open first', () => {
    const index = buildIndex() as string;
    expect(index).toMatch(/^# Requests index/);
    const rows = index.split('\n').filter((l) => /^\| (open|waiting|done)/.test(l));
    expect(rows.length).toBeGreaterThan(0);
    const firstDone = rows.findIndex((l) => l.startsWith('| done'));
    expect(rows.slice(firstDone === -1 ? rows.length : firstDone).every((l) => l.startsWith('| done'))).toBe(true);
  });

});
