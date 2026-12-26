import { describe, expect, it } from 'vitest';
import { cardOf, vet, type Card } from '../scripts/vet.js';
import { loadState } from '../src/state.js';

const state = loadState();
const card = (o: Partial<Card> = {}): Card => ({ domain: 'resumedesign.com', priceCents: 3000, feeCents: 0, renewalCents: 2299, source: 'auction', webrisk: 'clean', tm: 'none', firms: 3, comps: 2, history: 'clean', brand: 'no', ...o });
const run = (o: Partial<Card> = {}, kills: string[] = []) => vet(card(o), state, new Set(kills));

describe('the Risk Gate codes as code', () => {
  it('a full clean card is CLEAR; a check that was not done is OPEN and never CLEAR', () => {
    expect(run()).toEqual({ verdict: 'CLEAR', reject: [], flag: [], open: [] });
    for (const k of ['webrisk', 'tm', 'firms', 'comps', 'history', 'brand'] as const) {
      const r = run({ [k]: undefined });
      expect(r.verdict).toBe('FLAG');
      expect(r.open).toHaveLength(1);
    }
  });
  it.each([
    [{ domain: '4roofing.com' }, 'SPELL-1'], [{ domain: 'roof-ing.com' }, 'SPELL-1'], [{ domain: 'aievalsconsulting.com' }, 'LEN-6'], [{ domain: 'resumedesign.net' }, 'not a .com'],
    [{ priceCents: 25_001 }, 'PRICE-250'], [{ webrisk: 'hit' as const }, 'WEBRISK-1'], [{ tm: 'buyers_class' as const }, 'TM-1'], [{ firms: 0 }, 'no business'], [{ comps: 1 }, '3b'],
    [{ history: 'bad' as const }, 'HIST-BAD'], [{ brand: 'yes' as const }, 'BRAND-1'], [{ domain: state.domains[0]!.domain }, 'already ours'],
  ])('%o is rejected with %s', (o, code) => {
    const r = run(o);
    expect(r.verdict).toBe('REJECT');
    expect(r.reject.join()).toContain(code);
  });
  it('a killed name is rejected; above $40, one buyer and a mark in another class are flags', () => {
    expect(run({}, ['resumedesign.com']).reject.join()).toContain('kills.txt');
    expect(run({ priceCents: 4001 }).flag.join()).toContain('PRICE-40');
    expect(run({ priceCents: 4000 }).verdict).toBe('CLEAR');
    expect(run({ firms: 1 }).verdict).toBe('FLAG');
    expect(run({ tm: 'other_class' }).flag.join()).toContain('never pitch');
  });
  it('reads the command line and refuses a bad value', () => {
    expect(cardOf(['ResumeDesign.com', '--price', '30', '--renewal', '22.99', '--source', 'auction', '--firms', '3'])).toMatchObject({ domain: 'resumedesign.com', priceCents: 3000, renewalCents: 2299, feeCents: 0, firms: 3 });
    expect(() => cardOf(['a.com', '--price', '30', '--renewal', '22.99', '--source', 'shop'])).toThrow('--source');
    expect(() => cardOf(['a.com', '--price', 'x', '--renewal', '1', '--source', 'auction'])).toThrow('--price');
  });
});
