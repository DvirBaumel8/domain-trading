// CR-OUTCOMES-P1: the `outcome/1` row. Allow-lists first (enums, one ref shape, an ISO week); the forbidden-shape scan is the second check.
export const SCHEMA = 'outcome/1';
export const LINES = ['avc', 'ghl', 'apify', 'domains', 'x', 'other'] as const;
export const COUNT_METRICS = ['visits', 'free_checks', 'checkout_clicks', 'paid_orders', 'impressions', 'likes', 'reposts', 'replies', 'clicks', 'names_ranked', 'names_closed', 'no_close_yet'] as const;
export const RATIO_METRICS = ['rank_corr', 'top_bucket_hit'] as const;
export const METRICS = [...COUNT_METRICS, ...RATIO_METRICS] as const;
export const WINDOWS = ['48h', '7d', 'week'] as const;
export const SOURCES = ['stats', 'x_api', 'x_manual', 'shadow_log'] as const;
export const REF_RE = /^x-[0-9]{5,25}$/;
export const WEEK_RE = /^\d{4}-\d{2}-\d{2}$/;
export const KEYS = ['schema', 'week', 'line', 'metric', 'ref', 'window', 'value', 'source'] as const;

export type Line = (typeof LINES)[number];
export type Metric = (typeof METRICS)[number];
export type Window = (typeof WINDOWS)[number];
export type Source = (typeof SOURCES)[number];
export interface OutcomeRow { schema: typeof SCHEMA; week: string; line: Line; metric: Metric; ref: string | null; window: Window; value: number; source: Source }

export function row(week: string, line: Line, metric: Metric, window: Window, value: number, source: Source, ref: string | null = null): OutcomeRow {
  return { schema: SCHEMA, week, line, metric, ref, window, value, source };
}

const SHAPES: [string, RegExp][] = [
  ['email', /[^\s"@]+@[^\s"@]+\.[a-z]{2,}/i],
  ['ip', /(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])/],
  ['ipv6', /\b[0-9a-f]{1,4}(?::[0-9a-f]{0,4}){3,}\b/i],
  ['phone', /\+?\d(?:[\s().-]?\d){9,}/],
  ['order id', /\b(?:ord|order)[_-]?[a-z0-9]{6,}/i],
  ['ghl id', /\bghl[_-]?[a-z0-9]{4,}/i],
  ['token', /\b(?:sk|pk|ghp|gho|xox[a-z])[_-][A-Za-z0-9_-]{8,}|\b[A-Za-z0-9_-]{32,}\b|\bbearer\b/i],
];
/** Names of the forbidden shapes found in a text (never the text itself). */
export function forbiddenShapes(text: string): string[] { return SHAPES.filter(([, re]) => re.test(text)).map(([name]) => name); }

const isDate = (s: string): boolean => WEEK_RE.test(s) && !Number.isNaN(Date.parse(`${s}T00:00:00Z`)) && new Date(`${s}T00:00:00Z`).toISOString().slice(0, 10) === s;
const has = (list: readonly string[], v: unknown): boolean => typeof v === 'string' && list.includes(v);

/** The problems of one row, as short messages that never repeat a value. Empty = the row passes. */
export function problems(r: unknown): string[] {
  if (typeof r !== 'object' || r === null || Array.isArray(r)) return ['row is not an object'];
  const o = r as Record<string, unknown>;
  const out: string[] = [];
  for (const k of Object.keys(o)) if (!(KEYS as readonly string[]).includes(k)) out.push(`field outside the schema: ${k.slice(0, 20).replace(/[^a-z_]/gi, '?')}`);
  for (const k of KEYS) if (!(k in o)) out.push(`missing field: ${k}`);
  if (out.length) return out;
  if (o.schema !== SCHEMA) out.push('schema is not outcome/1');
  if (typeof o.week !== 'string' || !isDate(o.week)) out.push('week is not an ISO date');
  else if (new Date(`${o.week}T00:00:00Z`).getUTCDay() !== 1) out.push('week is not a Monday');
  if (!has(LINES, o.line)) out.push('line is not allowed');
  if (!has(METRICS, o.metric)) out.push('metric is not allowed');
  if (!has(WINDOWS, o.window)) out.push('window is not allowed');
  if (!has(SOURCES, o.source)) out.push('source is not allowed');
  if (o.ref !== null && !(typeof o.ref === 'string' && REF_RE.test(o.ref))) out.push('ref is not null or x-<id>');
  if (typeof o.value !== 'number' || !Number.isFinite(o.value)) out.push('value is not a finite number');
  else if (has(COUNT_METRICS, o.metric) && (!Number.isInteger(o.value) || o.value < 0)) out.push('a count must be a non-negative integer');
  else if (o.metric === 'rank_corr' && (o.value < -1 || o.value > 1)) out.push('rank_corr is outside -1..1');
  else if (o.metric === 'top_bucket_hit' && (o.value < 0 || o.value > 1)) out.push('top_bucket_hit is outside 0..1');
  // Second check: the serialised row without its ref and its number (a valid x-<id> is 5-25 digits, a count can have ten).
  const shapes = forbiddenShapes(JSON.stringify({ ...o, ref: null, value: 0 }));
  for (const s of shapes) out.push(`forbidden shape: ${s}`);
  return out;
}
