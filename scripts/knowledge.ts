// npm run knowledge                 every decision question with its verdict and certainty
// npm run knowledge -- <slug>       one question: the options, why the certainty is what it is, and the sources behind it
// npm run knowledge -- find <text>  claims and sources that mention the text, with the grades
// Reads knowledge/*.jsonl (rules: knowledge/README.md). No network, no AI, writes nothing.
import { readdirSync, readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { computeVerdict, GRADE_ORDER, type EvKind, type Grade, type Item, type KbSettings, type Stance, type VerdictResult } from './knowledge-verdict.js';

type Row = Record<string, unknown> & { kind: string };
export interface Source { url: string; type: string; title: string; publisher: string; reliability: Grade; reliability_reason: string; conflict_of_interest: string; status: string; published_at?: string; retrieved_at: string }
export interface Claim { topic: string; questions: string[]; statement: string; variable: string; population: string; option?: string; date_range_end?: string; half_life_days?: number }
export interface Evidence {
  source: string; claim: { topic: string; variable: string; population: string }; stance: Stance; credibility: number; evidence_kind: EvKind; population_match: 'direct' | 'indirect';
  locator: string; sample_size?: number; effect_value?: number; effect_unit?: string; survivorship?: boolean; claim_grade?: Grade;
}
export interface Question { slug: string; text: string; options: string[] }
export interface Kb { settings: KbSettings; sources: Map<string, Source>; claims: Map<string, Claim>; questions: Map<string, Question>; evidence: Map<string, Evidence>; edges: [string, string][] }

const SAME = new Set(['echo_of', 'syndicated', 'same_author', 'aggregator_of']);
const STANCES = ['supports', 'contradicts', 'qualifies'], KINDS = ['measured', 'reported_sale', 'experience', 'opinion'];
const urlKey = (u: string) => u.trim().replace(/#.*$/, '').replace(/\/+$/, '');
const claimKey = (c: { topic: string; variable: string; population: string }) => [c.topic, c.variable, c.population].map((s) => s.trim().toLowerCase()).join(' | ');

/** Rows of all files in name order. A later row with the same key replaces the earlier one only with `"supersede": true`; anything else that repeats or points nowhere is a problem. */
export function build(files: { name: string; text: string }[], settings: KbSettings): { kb: Kb; problems: string[] } {
  const kb: Kb = { settings, sources: new Map(), claims: new Map(), questions: new Map(), evidence: new Map(), edges: [] };
  const problems: string[] = [];
  const rows: { at: string; r: Row }[] = [];
  for (const f of files) {
    f.text.split('\n').forEach((line, i) => {
      if (line.trim() === '' || line.startsWith('//')) return;
      try { rows.push({ at: `${f.name}:${i + 1}`, r: JSON.parse(line) as Row }); } catch { problems.push(`${f.name}:${i + 1} is not JSON`); }
    });
  }
  const put = <T>(m: Map<string, T>, key: string, at: string, r: Row) => {
    const old = m.get(key);
    if (old && r.supersede !== true && JSON.stringify(old) !== JSON.stringify(r)) problems.push(`${at} repeats ${r.kind} "${key}" without supersede`);
    m.set(key, r as unknown as T);
  };
  const of = (kind: string) => rows.filter((x) => x.r.kind === kind);
  for (const { at, r } of of('question')) put(kb.questions, String(r.slug), at, r);
  for (const { at, r } of of('source')) {
    const s = r as unknown as Source;
    if (!(s.reliability in GRADE_ORDER) || (s.reliability !== 'F' && !s.reliability_reason)) problems.push(`${at} a source needs a grade A to F and a reason`);
    put(kb.sources, urlKey(s.url), at, r);
  }
  for (const { at, r } of of('claim')) {
    const c = r as unknown as Claim;
    if (!settings.values.topics.includes(c.topic)) problems.push(`${at} unknown topic ${c.topic}`);
    for (const q of c.questions) {
      const known = kb.questions.get(q);
      if (!known) problems.push(`${at} unknown question ${q}`);
      else if (c.option !== undefined && c.questions.length === 1 && !known.options.includes(c.option)) problems.push(`${at} ${q} has no option ${c.option}`);
    }
    put(kb.claims, claimKey(c), at, r);
  }
  for (const { at, r } of of('evidence')) {
    const e = r as unknown as Evidence;
    if (!kb.sources.has(urlKey(e.source))) problems.push(`${at} unknown source ${e.source}`);
    if (!kb.claims.has(claimKey(e.claim))) problems.push(`${at} unknown claim ${claimKey(e.claim)}`);
    if (!STANCES.includes(e.stance) || !KINDS.includes(e.evidence_kind) || !(String(e.credibility) in settings.values.credibility_weight)) problems.push(`${at} bad stance, evidence_kind or credibility`);
    put(kb.evidence, `${urlKey(e.source)} -> ${claimKey(e.claim)} @ ${e.locator}`, at, r);
  }
  for (const { at, r } of of('link')) {
    const from = urlKey(String(r.from)), to = urlKey(String(r.to));
    if (!kb.sources.has(from) || !kb.sources.has(to)) problems.push(`${at} a link names an unknown source`);
    else if (SAME.has(String(r.link_kind))) kb.edges.push([from, to]);
  }
  return { kb, problems };
}

export function load(dir = 'knowledge'): { kb: Kb; problems: string[] } {
  const files = readdirSync(dir).filter((f) => f.endsWith('.jsonl')).sort().map((name) => ({ name, text: readFileSync(`${dir}/${name}`, 'utf8') }));
  return build(files, JSON.parse(readFileSync(`${dir}/settings.json`, 'utf8')) as KbSettings);
}

const lower = (a: Grade, b?: Grade): Grade => (b && GRADE_ORDER[b] < GRADE_ORDER[a] ? b : a);

/** The verdict of one question on the day `now`. */
export function verdictOf(kb: Kb, slug: string, now: Date): VerdictResult {
  const q = kb.questions.get(slug);
  if (!q) throw new Error(`no question "${slug}"`);
  const ids = new Map([...kb.sources.keys()].map((k, i) => [k, i + 1]));
  const items: Item[] = [];
  let n = 0;
  for (const e of kb.evidence.values()) {
    n++;
    const c = kb.claims.get(claimKey(e.claim)), s = kb.sources.get(urlKey(e.source));
    if (!c || !s || !c.questions.includes(slug)) continue;
    const day = c.date_range_end ?? s.published_at ?? s.retrieved_at;
    items.push({
      evidenceId: n, source: ids.get(urlKey(e.source))!, sourceUrl: s.url, sourceType: s.type, sourceStatus: s.status, conflict: s.conflict_of_interest, grade: lower(s.reliability, e.claim_grade),
      claimKey: claimKey(c), option: c.option ?? null, stance: e.stance, credibility: e.credibility, sampleSize: e.sample_size ?? null, kind: e.evidence_kind,
      populationMatch: e.population_match, survivorship: e.survivorship === true, effectValue: e.effect_value ?? null, effectUnit: e.effect_unit ?? null,
      halfLifeDays: c.half_life_days ?? kb.settings.values.half_life_days[c.topic] ?? 730, ageDays: (now.getTime() - Date.parse(day)) / 86_400_000,
    });
  }
  return computeVerdict({ options: q.options, items, edges: kb.edges.map(([a, b]) => [ids.get(a)!, ids.get(b)!]), settings: kb.settings });
}

/** Very low certainty is said first, so a lone weak source never reads like an answer. */
const short = (v: VerdictResult) => `${v.certainty === 'very_low' ? 'NOT PROVEN, leans to ' : ''}${v.verdict.leading_option ?? v.verdict.direction}, certainty ${v.certainty.replace('_', ' ')}, ${v.verdict.clusters_n} independent sources`;

export function report(kb: Kb, args: string[], now: Date): string[] {
  const [first, ...rest] = args;
  if (first === undefined) return [...kb.questions.values()].map((q) => `${q.slug}: ${short(verdictOf(kb, q.slug, now))}\n    ${q.text}`);
  if (first === 'find') {
    const w = rest.join(' ').toLowerCase();
    const best = (key: string) => [...kb.evidence.values()].filter((e) => claimKey(e.claim) === key).map((e) => `${lower(kb.sources.get(urlKey(e.source))!.reliability, e.claim_grade)}${e.credibility} ${e.stance}`);
    return [
      ...[...kb.claims].filter(([, c]) => `${c.statement} ${c.variable} ${c.topic}`.toLowerCase().includes(w)).map(([k, c]) => `claim [${best(k).join(', ')}] ${c.statement}`),
      ...[...kb.sources.values()].filter((s) => `${s.title} ${s.publisher} ${s.url}`.toLowerCase().includes(w)).map((s) => `source ${s.reliability} ${s.title} ${s.url} (${s.reliability_reason})`),
    ];
  }
  const v = verdictOf(kb, first, now), q = kb.questions.get(first)!;
  const claims = [...kb.claims.values()].filter((c) => c.questions.includes(first));
  return [
    q.text, `verdict: ${short(v)}`,
    ...v.verdict.options.filter((o) => o.option !== null).map((o) => `option ${o.option}: weight for ${o.w_for}, against ${o.w_against}`),
    ...(v.verdict.numeric ? [`number: ${v.verdict.numeric.median} (${v.verdict.numeric.low} to ${v.verdict.numeric.high}) ${v.verdict.numeric.unit ?? ''}`] : []),
    ...v.downgrades.map((d) => `lower because ${d}`),
    ...v.clusters.map((c) => `source ${c.grade} ${c.stance} (weight ${c.w}, ${c.kind}): ${c.sources[0]!.url}`),
    ...claims.map((c) => `claim${c.option ? ` for ${c.option}` : ''}: ${c.statement}`),
  ];
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const { kb, problems } = load();
  for (const p of problems) console.error(`problem: ${p}`);
  try { for (const l of report(kb, process.argv.slice(2), new Date())) console.log(l); } catch (e) { console.error((e as Error).message); process.exitCode = 1; }
  if (problems.length > 0) process.exitCode = 1;
}
