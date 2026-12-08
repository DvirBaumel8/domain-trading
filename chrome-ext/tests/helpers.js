import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { JSDOM } from 'jsdom';
import { collectPageFacts } from '../src/collect.js';
import { analyze } from '../src/analyze.js';

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
export const ORIGIN = 'https://example.test';
export const PAGE_URL = ORIGIN + '/';

export function loadPage(name) {
  const text = readFileSync(join(ROOT, 'tests/fixtures/pages', name), 'utf8');
  return text.replace(/\{\{WORDS:(\d+)\}\}/g, (_, n) => Array.from({ length: Number(n) }, (_, i) => 'word' + i).join(' '));
}

export function loadRobots(name) {
  return readFileSync(join(ROOT, 'tests/fixtures/robots', name), 'utf8');
}

/** The rendered page: scripts run, like in the open tab. */
export function renderedWindow(html, url = PAGE_URL) {
  return new JSDOM(html, { url, runScripts: 'dangerously' }).window;
}

/**
 * A fake Response with a final url. spec: { status, body, type, headers, url, throws, hang }.
 */
function makeResponse(spec, requested) {
  if (spec.opaque) {
    // Chrome's shape of a manual redirect: type opaqueredirect, status 0, no readable headers or body
    return { type: 'opaqueredirect', status: 0, url: requested, ok: false, body: null, headers: new Headers(), text: async () => '' };
  }
  const headers = { ...(spec.headers || {}) };
  if (spec.type !== null) headers['content-type'] = spec.type || 'text/plain';
  const res = new Response(spec.body ?? '', { status: spec.status ?? 200, headers });
  Object.defineProperty(res, 'url', { value: spec.url ?? requested });
  return res;
}

/** A recording fake fetch over a table of url -> spec. Unknown urls answer 404 with an HTML body. */
export function makeFetch(table, log = []) {
  const fn = (url, init = {}) => {
    log.push({ url: String(url), init });
    const spec = table[url];
    if (!spec) return Promise.resolve(makeResponse({ status: 404, body: '<html>Not found</html>', type: 'text/html' }, url));
    if (spec.throws) return Promise.reject(new TypeError('Failed to fetch'));
    if (spec.hang) {
      return new Promise((_, reject) => {
        init.signal.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError')));
      });
    }
    return Promise.resolve(makeResponse(spec, url));
  };
  fn.log = log;
  return fn;
}

/**
 * Run the whole pipeline on a fixture. opts: { url, rendered (html for the rendered side), page (spec override),
 * robots (spec or text), llms, sitemap, extra (more table entries) }.
 */
export async function run(pageName, opts = {}) {
  const url = opts.url || PAGE_URL;
  const html = typeof pageName === 'string' && pageName.endsWith('.html') ? loadPage(pageName) : pageName;
  const win = renderedWindow(opts.rendered ?? html, url);
  const o = new URL(url).origin;
  const asSpec = (v, dflt) => (typeof v === 'string' ? { body: v, type: 'text/plain' } : v === undefined ? dflt : v);
  const table = {
    [url.split('#')[0]]: opts.page || { body: html, type: 'text/html; charset=utf-8' },
    [o + '/robots.txt']: asSpec(opts.robots, { body: 'User-agent: *\nDisallow:\n', type: 'text/plain' }),
    [o + '/llms.txt']: asSpec(opts.llms, { status: 404, body: 'no', type: 'text/plain' }),
    [o + '/sitemap.xml']: asSpec(opts.sitemap, { body: '<?xml version="1.0"?><urlset></urlset>', type: 'application/xml' }),
    ...(opts.extra || {}),
  };
  const log = [];
  const fetchFn = makeFetch(table, log);
  const facts = await collectPageFacts(win.document, fetchFn, win.location);
  return { facts, analysis: analyze(facts), log, win, table };
}

export const rowOf = (analysis, id) => analysis.rows.find((r) => r.id === id);
export const statusMap = (analysis) => Object.fromEntries(analysis.rows.map((r) => [r.id, r.status]));
