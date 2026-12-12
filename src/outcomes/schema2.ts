// CR-OUTCOMES-P2 Part A: the `outcome/2` row. The Python twin `shared/outcomes_rows.py` applies the same rules;
// `tests/fixtures/outcomes/conformance.json` is the contract both must agree on, row by row.
import { readFileSync } from 'node:fs';
import { forbiddenShapes, problems as problems1, SCHEMA as SCHEMA1 } from './schema.js';

export const SCHEMA2 = 'outcome/2';
export const LINES2 = ['avc', 'r1', 'ghl_tracker', 'ghl_audit', 'ghl_domain_health', 'apify', 'rapidapi', 'domains', 'x', 'chrome'] as const;
export const WINDOWS2 = ['week', '48h', '7d'] as const;
export const SOURCES2 = ['stats', 'outcomes_route', 'apify_usage', 'health_probe', 'x_api', 'x_manual', 'shadow_log', 'dom_finals', 'own_ledger'] as const;
export const KEYS2 = ['schema', 'week', 'line', 'metric', 'window', 'value', 'source', 'ref', 'version', 'dim'] as const;
export const OPTIONAL2 = ['ref', 'version', 'dim'] as const;
export const REF2_RE = /^x-[0-9]{5,25}$/;
export const VERSION_RE = /^[a-z0-9][a-z0-9._-]{0,39}$/;

/** The dim lists live in one data file both twins read (engine names are data here, never a client). */
const D = JSON.parse(readFileSync(new URL('../../shared/outcomes_dims.json', import.meta.url), 'utf8')) as Record<string, string[]>;
const ENGINES = D.engine, REFUND_KINDS = D.refund, HOLD_REASONS = D.hold, RUN_FAIL = D.run_fail;
/** The Apify actors and RapidAPI copies a row may name (the `LIVE` list of `apify-actors/tools/apify_guard.py`). */
export const TOOLS = D.tool;
const DECILES = D.decile, FINAL_KINDS = D.final_kind, X_FORMATS = D.x_format;

/** How a value is checked: a non-negative integer (the default), a non-negative number, or a closed range. */
type Kind = 'count' | 'number' | [number, number] | 'int0to50';
interface Spec { kind?: Kind; dim?: readonly string[] }
const GHL: Record<string, Spec> = {
  installs: {}, uninstalls: {}, active_locations_7d: {}, runs: {}, runs_failed: { dim: RUN_FAIL }, scans: {}, scans_uncharged_error: {}, spend_usd_cents: {}, log_errors: {},
};
const TOOL: Record<string, Spec> = Object.fromEntries(
  ['runs_outside', 'runs_failed_outside', 'runs_empty_outside', 'rows_charged', 'rows_not_charged_failed', 'users_new', 'users_returning', 'store_views', 'probe_ms', 'probe_results']
    .map((m) => [m, { dim: TOOLS }] as [string, Spec]).concat([['probe_ok', { kind: [0, 1], dim: TOOLS }]]),
);
const SECONDS: Spec = { kind: 'number' };
/** A2, the contract: per line, the metrics it may write, how each value is checked and its own `dim` list (none = dim must be null). */
export const METRICS2: Record<(typeof LINES2)[number], Record<string, Spec>> = {
  avc: {
    visits: {}, free_checks: {}, free_checks_partial: {}, free_checks_empty: { dim: ENGINES }, free_to_ready_p50_s: SECONDS, free_to_ready_p90_s: SECONDS,
    checkout_clicks: {}, paid_orders: {}, reports_ready: {}, reports_blank_answers: { dim: ENGINES }, qa_holds: { dim: HOLD_REASONS }, refunds: { dim: REFUND_KINDS },
    time_to_ready_p50_s: SECONDS, time_to_ready_p90_s: SECONDS, cost_usd_cents: {}, log_errors: {}, feedback_yes: {}, feedback_partly: {}, feedback_no: {},
  },
  r1: {
    orders: {}, fields_right: {}, fields_differs: {}, fields_not_stated: {}, fields_could_not_tell: {}, actually_correct_clicks: {}, refunds: { dim: REFUND_KINDS }, cost_usd_cents: {}, log_errors: {},
  },
  ghl_tracker: GHL, ghl_audit: GHL, ghl_domain_health: GHL,
  apify: TOOL, rapidapi: TOOL,
  domains: {
    score_close_pairs: {}, rank_corr_final: { kind: [-1, 1] }, top_quartile_median_final_cents: {}, bottom_quartile_median_final_cents: {}, top_bucket_hit: { kind: [0, 1] },
    decile_median_final_cents: { dim: DECILES }, finals_by_kind: { dim: FINAL_KINDS }, no_close_yet: {},
  },
  x: { impressions: {}, likes: {}, reposts: {}, replies: {}, clicks: {}, format_score: { kind: 'number', dim: X_FORMATS } },
  chrome: { listing_users: {}, listing_rating_x10: { kind: 'int0to50' }, listing_reviews: {}, ref_visits: {} },
};

/** Every allow-listed word (schema, lines, windows, sources, metrics, dims). */
const ENUM_WORDS = new Set<string>([SCHEMA2, ...LINES2, ...WINDOWS2, ...SOURCES2,
  ...Object.values(METRICS2).flatMap((m) => Object.entries(m).flatMap(([name, s]) => [name, ...(s.dim ?? [])]))]);

export interface OutcomeRow2 {
  schema: typeof SCHEMA2; week: string; line: (typeof LINES2)[number]; metric: string; window: (typeof WINDOWS2)[number]; value: number;
  source: (typeof SOURCES2)[number]; ref?: string | null; version?: string | null; dim?: string | null;
}

const has = (list: readonly string[], v: unknown): boolean => typeof v === 'string' && list.includes(v);
const isDate = (s: string): boolean => /^\d{4}-\d{2}-\d{2}$/.test(s) && !Number.isNaN(Date.parse(`${s}T00:00:00Z`)) && new Date(`${s}T00:00:00Z`).toISOString().slice(0, 10) === s;
const own = (o: object, k: string): boolean => Object.prototype.hasOwnProperty.call(o, k);

function valueProblem(kind: Kind, v: number): string | null {
  if (kind === 'count') return Number.isInteger(v) && v >= 0 ? null : 'a count must be a non-negative integer';
  if (kind === 'number') return v >= 0 ? null : 'value must not be negative';
  if (kind === 'int0to50') return Number.isInteger(v) && v >= 0 && v <= 50 ? null : 'value is outside 0..50';
  return v >= kind[0] && v <= kind[1] ? null : `value is outside ${kind[0]}..${kind[1]}`;
}

/** The problems of one `outcome/2` row, as short messages that never repeat a value. Empty = the row passes. */
export function problems2(r: unknown): string[] {
  if (typeof r !== 'object' || r === null || Array.isArray(r)) return ['row is not an object'];
  const o = r as Record<string, unknown>;
  const out: string[] = [];
  for (const k of Object.keys(o)) if (!(KEYS2 as readonly string[]).includes(k)) out.push(`field outside the schema: ${k.slice(0, 20).replace(/[^a-z_]/gi, '?')}`);
  for (const k of KEYS2) if (!(OPTIONAL2 as readonly string[]).includes(k) && !own(o, k)) out.push(`missing field: ${k}`);
  if (out.length) return out;
  if (o.schema !== SCHEMA2) out.push('schema is not outcome/2');
  if (typeof o.week !== 'string' || !isDate(o.week)) out.push('week is not an ISO date');
  else if (new Date(`${o.week}T00:00:00Z`).getUTCDay() !== 1) out.push('week is not a Monday');
  if (!has(WINDOWS2, o.window)) out.push('window is not allowed');
  if (!has(SOURCES2, o.source)) out.push('source is not allowed');
  const ref = o.ref ?? null, version = o.version ?? null, dim = o.dim ?? null;
  if (ref !== null && !(typeof ref === 'string' && REF2_RE.test(ref))) out.push('ref is not null or x-<id>');
  if (version !== null && !(typeof version === 'string' && VERSION_RE.test(version))) out.push('version does not match the pattern');
  const metrics = has(LINES2, o.line) ? METRICS2[o.line as (typeof LINES2)[number]] : null;
  if (!metrics) out.push('line is not allowed');
  const spec = metrics && typeof o.metric === 'string' && own(metrics, o.metric) ? metrics[o.metric] : null;
  if (metrics && !spec) out.push('metric is not allowed on this line');
  if (spec) {
    if (dim !== null && !(spec.dim && has(spec.dim, dim))) out.push('dim is not on this metric\'s list');
    if (typeof o.value !== 'number' || !Number.isFinite(o.value)) out.push('value is not a finite number');
    else { const p = valueProblem(spec.kind ?? 'count', o.value); if (p) out.push(p); }
  } else if (typeof o.value !== 'number' || !Number.isFinite(o.value)) out.push('value is not a finite number');
  // Second check, as in outcome/1: the serialised row without its ref, its number and its allow-listed words (a long enum such as
  // bulk-domain-availability-checker looks like a token). The version is scanned on its own without the phone shape, because
  // a dated model id has ten digits.
  const blank = Object.fromEntries(Object.entries(o).map(([k, v]) => [k, typeof v === 'string' && ENUM_WORDS.has(v) ? '' : v]));
  for (const s of forbiddenShapes(JSON.stringify({ ...blank, ref: null, value: 0, version: null }))) out.push(`forbidden shape: ${s}`);
  if (typeof version === 'string') for (const s of forbiddenShapes(version)) if (s !== 'phone') out.push(`forbidden shape in version: ${s}`);
  return out;
}

/** Phase 1 rows stay valid: `outcome/1` goes to its own check, anything else to `outcome/2`. */
export function problemsAny(r: unknown): string[] {
  const s = typeof r === 'object' && r !== null ? (r as Record<string, unknown>).schema : undefined;
  return s === SCHEMA1 ? problems1(r) : problems2(r);
}
