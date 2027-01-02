import { describe, expect, it } from 'vitest';
import { changed, table, why } from '../scripts/weekly-check.js';

describe('weekly check', () => {
  it('looks at a number past its limit, or that could not be read', () => {
    expect(why('disk_free_gb', 5, [])).toBe('under 8');
    expect(why('disk_free_gb', 20, [])).toBe('');
    expect(why('holes_high', 1, [])).toBe('over 0');
    expect(why('letters_ms', null, [300])).toBe('could not be read');
  });
  it('looks at a clear change against the weeks before, not at noise', () => {
    expect(why('letters_ms', 900, [300, 320, 310])).toBe('was 310');
    expect(why('letters_ms', 480, [300])).toBe('');
    expect(why('orders_mb', 0.3, [0.1])).toBe('');
    expect(why('disk_free_gb', 12, [40, 41])).toBe('was 41');
    expect(why('disk_free_gb', 80, [40])).toBe('');
  });
  it('notices a new USPS price list', () => {
    const ours = 'READ, EFFECTIVE = "December 31, 2026", "October 04, 2026"       # EFFECTIVE: as the list writes it';
    expect(changed('<p>Effective&nbsp;<b>October 04, 2026</b></p>', ours)).toBe(0);
    expect(changed('Effective January 17, 2027', ours)).toBe(1);
    expect(changed('<html>closed</html>', ours)).toBeNull();
  });
  it('marks the line and shows last week', () => {
    const out = table({ day: '2027-01-10', numbers: { ghl_ms: 400, visits_mb: 900 } }, [{ day: '2027-01-03', numbers: { ghl_ms: 390, visits_mb: 20 } }]);
    expect(out).toMatch(/^ok +ghl_ms +400 +last: 390\nLOOK visits_mb +900 +over 500$/);
  });
});
