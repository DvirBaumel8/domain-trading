// npm run vet -- <example.com> --price 40 --renewal 22.99 --source auction [--fee 0] [--webrisk clean|hit] [--tm none|other_class|buyers_class] [--firms 3] [--comps 2] [--history clean|bad] [--brand no|yes]
// The Risk Gate codes (docs/requests/bot-logic/05-risk-gate-codes.md) that need no judgment, as code: REJECT, FLAG, or CLEAR.
// What a person or an AI must still read (trademark, firms, history text, brand) is a flag; one not given is OPEN and can never be CLEAR. CLEAR is not a buy: only Dvir's yes is.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { budget } from '../src/budget.js';
import { normalizeDomain } from '../src/domain-name.js';
import { split } from '../src/prefilter/score.js';
import { loadState, SOURCES, type Source, type State } from '../src/state.js';

export interface Card {
  domain: string; priceCents: number; feeCents: number; renewalCents: number; source: Source;
  webrisk?: 'clean' | 'hit'; tm?: 'none' | 'other_class' | 'buyers_class'; firms?: number; comps?: number; history?: 'clean' | 'bad'; brand?: 'no' | 'yes';
}
export interface Verdict { verdict: 'REJECT' | 'FLAG' | 'CLEAR'; reject: string[]; flag: string[]; open: string[] }

export function vet(c: Card, state: State, kills: ReadonlySet<string>): Verdict {
  const reject: string[] = [], flag: string[] = [], open: string[] = [];
  const label = c.domain.replace(/\.com$/, '');
  if (!c.domain.endsWith('.com')) reject.push('not a .com');
  if (!/^[a-z]+$/.test(label)) reject.push('SPELL-1: digits or hyphens');
  if (label.length > 15) reject.push(`LEN-6: ${label.length} letters, at most 15`);
  if (/^[a-z]+$/.test(label) && split(label).length > 2) flag.push(`LEN-6: reads as ${split(label).join(' ')}; more than 2 words needs a fixed term`);
  if (kills.has(c.domain)) reject.push('already rejected before (kills.txt)');
  if (state.domains.some((d) => d.domain === c.domain)) reject.push('already ours');
  const b = budget(state, { allInCents: c.priceCents + c.feeCents + c.renewalCents, renewalCents: c.renewalCents, source: c.source }, []);
  const why: Record<string, string> = { total: 'CAP-1500: over the total cap', per_name: 'PRICE-250: over the cap for one name', slots: 'CAP-40: too many names', closeout_pilot: 'over the closeout pilot' };
  for (const o of b.over) reject.push(why[o] ?? o);
  if (c.priceCents > 4000) flag.push('PRICE-40: above $40, needs a written case');

  const need = <T>(v: T | undefined, name: string, f: (v: T) => void) => { if (v === undefined) open.push(name); else f(v); };
  need(c.webrisk, 'Web Risk', (v) => { if (v === 'hit') reject.push('WEBRISK-1: unsafe by Web Risk'); });
  need(c.brand, 'brand or product name', (v) => { if (v === 'yes') reject.push('BRAND-1: a brand, a product or a typo of one'); });
  need(c.tm, 'trademark (US, EU, UK)', (v) => {
    if (v === 'buyers_class') reject.push('TM-1: live mark in a buyers\' class');
    if (v === 'other_class') flag.push('TM-1-OTHER: live mark in another class, never pitch its owner');
  });
  need(c.history, 'site history', (v) => { if (v === 'bad') reject.push('HIST-BAD: bad past use'); });
  need(c.firms, 'unrelated businesses that sell this service', (v) => { if (v === 0) reject.push('no business sells this service'); else if (v === 1) flag.push('only one possible buyer'); });
  need(c.comps, 'sales of similar names in 36 months', (v) => { if (v < 2) reject.push(`3b: ${v} similar sales, at least 2 needed`); });
  return { verdict: reject.length > 0 ? 'REJECT' : flag.length + open.length > 0 ? 'FLAG' : 'CLEAR', reject, flag, open };
}

const OPTS = { price: 's', fee: 's', renewal: 's', source: 's', webrisk: 's', tm: 's', firms: 's', comps: 's', history: 's', brand: 's' } as const;
const CHOICES: Record<string, readonly string[]> = { source: SOURCES, webrisk: ['clean', 'hit'], tm: ['none', 'other_class', 'buyers_class'], history: ['clean', 'bad'], brand: ['no', 'yes'] };

export function cardOf(argv: string[]): Card {
  const { values: v, positionals } = parseArgs({ args: argv, allowPositionals: true, options: Object.fromEntries(Object.keys(OPTS).map((k) => [k, { type: 'string' as const }])) });
  const get = (k: string) => v[k] as string | undefined;
  for (const [k, allowed] of Object.entries(CHOICES)) if (get(k) !== undefined && !allowed.includes(get(k)!)) throw new Error(`--${k} is one of ${allowed.join(', ')}`);
  const cents = (k: string, def?: string) => { const t = get(k) ?? def; if (t === undefined || !/^\d{1,5}(\.\d{1,2})?$/.test(t)) throw new Error(`--${k} is dollars, for example 22.99`); return Math.round(Number(t) * 100); };
  const count = (k: string) => { const t = get(k); if (t === undefined) return undefined; if (!/^\d+$/.test(t)) throw new Error(`--${k} is a whole number`); return Number(t); };
  if (positionals.length !== 1 || get('source') === undefined) throw new Error('usage: npm run vet -- example.com --price 40 --renewal 22.99 --source auction');
  return { ...(v as object), domain: normalizeDomain(positionals[0]!), priceCents: cents('price'), feeCents: cents('fee', '0'), renewalCents: cents('renewal'), firms: count('firms'), comps: count('comps') } as Card;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const kills = new Set(readFileSync('docs/requests/kills.txt', 'utf8').split('\n').map((l) => l.trim()).filter((l) => l !== '' && !l.startsWith('#')));
    const c = cardOf(process.argv.slice(2)), r = vet(c, loadState(), kills);
    console.log(`${c.domain}: ${r.verdict}`);
    for (const x of r.reject) console.log(`  reject: ${x}`);
    for (const x of r.flag) console.log(`  flag: ${x}`);
    for (const x of r.open) console.log(`  open: ${x}`);
  } catch (e) { console.error((e as Error).message); process.exitCode = 1; }
}
