import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { build, load, report, verdictOf } from '../scripts/knowledge.js';
import type { KbSettings } from '../scripts/knowledge-verdict.js';

const NOW = new Date('2026-12-26T18:00:00Z');
const settings = JSON.parse(readFileSync('knowledge/settings.json', 'utf8')) as KbSettings;
const src = (n: number, reliability = 'A', o = {}) => ({ kind: 'source', url: `https://s${n}.test`, type: 'paper', title: `S${n}`, publisher: 'x', reliability, reliability_reason: 'measured', conflict_of_interest: 'none', status: 'graded', retrieved_at: NOW.toISOString(), ...o });
const claim = { kind: 'claim', topic: 'other', questions: ['q'], statement: 'it works', variable: 'v', population: 'p' };
const ev = (n: number, o = {}) => ({ kind: 'evidence', source: `https://s${n}.test`, claim: { topic: 'other', variable: 'v', population: 'p' }, stance: 'supports', credibility: 1, evidence_kind: 'measured', population_match: 'direct', locator: '1', sample_size: 1000, ...o });
const q = { kind: 'question', slug: 'q', text: 'does it work?', options: [] };
const kbOf = (...rows: object[]) => build([{ name: 'a.jsonl', text: rows.map((r) => JSON.stringify(r)).join('\n') }], settings);
const certainty = (...rows: object[]) => { const { kb, problems } = kbOf(q, claim, ...rows); expect(problems).toEqual([]); return verdictOf(kb, 'q', NOW).certainty; };

describe('the knowledge base', () => {
  it('the real files have no problem and every question has a verdict', () => {
    const { kb, problems } = load();
    expect(problems).toEqual([]);
    expect(kb.sources.size).toBeGreaterThan(380);
    expect(report(kb, [], NOW)).toHaveLength(kb.questions.size);
  });
  it('three independent A sources are high; one source, echoes of one source and D sources are very low', () => {
    expect(certainty(src(1), src(2), src(3), ev(1), ev(2), ev(3))).toBe('high');
    expect(certainty(src(1), ev(1))).toBe('very_low');
    const echo = (n: number) => ({ kind: 'link', from: `https://s${n}.test`, to: 'https://s1.test', link_kind: 'echo_of' });
    expect(certainty(src(1), src(2), src(3), ev(1), ev(2), ev(3), echo(2), echo(3))).toBe('very_low');
    expect(certainty(src(1, 'D'), src(2, 'D'), src(3, 'D'), ev(1), ev(2), ev(3))).toBe('very_low');
  });
  it('a very low answer is never shown as an answer', () => {
    const { kb } = kbOf(q, claim, src(1), ev(1));
    expect(report(kb, [], NOW)[0]).toContain('NOT PROVEN');
  });
  it('names a bad row: no reason for a grade, an unknown source, claim, topic or question, a silent repeat', () => {
    expect(kbOf(src(1, 'A', { reliability_reason: '' })).problems[0]).toContain('reason');
    const bad = kbOf(q, { ...claim, topic: 'nope', questions: ['zz'] }, ev(9)).problems.join();
    for (const w of ['unknown topic', 'unknown question', 'unknown source']) expect(bad).toContain(w);
    expect(kbOf(q, claim, { ...claim, statement: 'other' }).problems[0]).toContain('repeats');
    expect(kbOf(q, claim, { ...claim, statement: 'other', supersede: true }).problems).toEqual([]);
  });
  it('find and one question show the grades; an unknown question fails', () => {
    const { kb } = kbOf(q, claim, src(1), ev(1));
    expect(report(kb, ['find', 'works'], NOW)).toEqual(['claim [A1 supports] it works']);
    expect(report(kb, ['q'], NOW).join('\n')).toContain('source A supports');
    expect(() => report(kb, ['none'], NOW)).toThrow('no question');
  });
});
