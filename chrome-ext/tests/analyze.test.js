import { describe, it, expect, beforeAll } from 'vitest';
import { analyze } from '../src/analyze.js';
import { BOTS } from '../src/bots.js';
import { run, rowOf, statusMap, loadRobots, ORIGIN } from './helpers.js';

let base;
beforeAll(async () => {
  base = (await run('ssr-business.html')).facts;
});
const clone = (f = base) => structuredClone(f);
const statusOf = (facts, id) => rowOf(analyze(facts), id).status;
const textOf = (facts, id) => rowOf(analyze(facts), id).text;

const doc = (head, words = 60, body = '') =>
  `<!doctype html><html><head><meta charset="utf-8"><title>T</title>${head}</head><body><main><p>${Array.from({ length: words }, (_, i) => 'w' + i).join(' ')}</p>${body}</main></body></html>`;

describe('21: crawler matrix', () => {
  const cls = (token) => BOTS.find((b) => b.token === token).cls;
  const expectBy = (analysis, table) => {
    for (const bot of BOTS) {
      expect(rowOf(analysis, 'crawler-' + bot.token.toLowerCase()).status, bot.token).toBe(table[bot.cls]);
    }
  };

  it('has 12 bots in the three classes', () => {
    expect(BOTS.length).toBe(12);
    expect(BOTS.filter((b) => b.cls === 'search').length).toBe(5);
    expect(BOTS.filter((b) => b.cls === 'training').length).toBe(5);
    expect(BOTS.filter((b) => b.cls === 'user').length).toBe(2);
  });

  it('robots-open: all pass', async () => {
    const { analysis } = await run('ssr-business.html', { robots: loadRobots('robots-open.txt') });
    expectBy(analysis, { search: 'pass', user: 'pass', training: 'pass' });
  });

  it('robots-block-ai-training: the five training tokens are info, the rest pass', async () => {
    const { analysis } = await run('ssr-business.html', { robots: loadRobots('robots-block-ai-training.txt') });
    for (const t of ['GPTBot', 'ClaudeBot', 'CCBot', 'Google-Extended', 'Applebot-Extended']) {
      expect(rowOf(analysis, 'crawler-' + t.toLowerCase()).status).toBe('info');
    }
    expectBy(analysis, { search: 'pass', user: 'pass', training: 'info' });
  });

  it('robots-block-all: search fail, user warn, training info', async () => {
    const { analysis } = await run('ssr-business.html', { robots: loadRobots('robots-block-all.txt') });
    expectBy(analysis, { search: 'fail', user: 'warn', training: 'info' });
    expect(rowOf(analysis, 'crawler-gptbot').text).toBe(
      'Blocked. Your site is excluded from training for this crawler. That is a valid choice, and it does not stop the search or answer bots, which are listed separately.',
    );
  });

  it('robots-allow-search-only: search pass, the others follow the wildcard block', async () => {
    const { analysis } = await run('ssr-business.html', { robots: loadRobots('robots-allow-search-only.txt') });
    expectBy(analysis, { search: 'pass', user: 'warn', training: 'info' });
  });

  it('robots-partial: the open page is disallowed, the site is not', async () => {
    const url = ORIGIN + '/private/x';
    const { analysis } = await run('ssr-business.html', { url, robots: loadRobots('robots-partial.txt') });
    expectBy(analysis, { search: 'warn', user: 'warn', training: 'info' });
    expect(rowOf(analysis, 'crawler-googlebot').text).toBe('This page is blocked for Googlebot by the rule `Disallow: /private/`.');
    const open = await run('ssr-business.html', { robots: loadRobots('robots-partial.txt') });
    expectBy(open.analysis, { search: 'pass', user: 'pass', training: 'pass' });
  });

  it('robots-gotchas: split groups, BOM, CRLF', async () => {
    const { analysis } = await run('ssr-business.html', { url: ORIGIN + '/b', robots: loadRobots('robots-gotchas.txt') });
    expect(rowOf(analysis, 'crawler-gptbot').status).toBe('info'); // /b blocked by the split group
    expect(rowOf(analysis, 'crawler-ccbot').status).toBe('pass'); // /b is allowed for CCBot
    expect(rowOf(analysis, 'crawler-googlebot').status).toBe('fail'); // wildcard Disallow /
  });

  it('file responses: 404 and 410 and soft-404 pass, 5xx and 429 warn everywhere, errors are unknown', async () => {
    for (const spec of [{ status: 404, body: 'x' }, { status: 410, body: 'x' }, { body: '<html>nope</html>', type: 'text/html' }]) {
      const { analysis } = await run('ssr-business.html', { robots: spec });
      expectBy(analysis, { search: 'pass', user: 'pass', training: 'pass' });
    }
    const missing = (await run('ssr-business.html', { robots: { status: 404, body: '' } })).analysis;
    expect(rowOf(missing, 'crawler-gptbot').text).toBe('Allowed. GPTBot may use this page for training. Block it only if you want that.');
    expect(rowOf(missing, 'crawler-oai-searchbot').text).toBe('Allowed. OAI-SearchBot can read this page (no robots.txt found, so nothing is blocked).');
    for (const status of [500, 503, 429]) {
      const { analysis } = await run('ssr-business.html', { robots: { status, body: '' } });
      expectBy(analysis, { search: 'warn', user: 'warn', training: 'warn' });
      expect(rowOf(analysis, 'crawler-gptbot').text).toBe(
        `robots.txt returned a server error (${status}). Crawlers that follow the standard treat that as 'everything blocked' until it recovers.`,
      );
      expect(rowOf(analysis, 'crawler-gptbot').fix).toBe('Make /robots.txt answer 200 or 404.');
    }
    const err = (await run('ssr-business.html', { robots: { throws: true } })).analysis;
    expectBy(err, { search: 'unknown', user: 'unknown', training: 'unknown' });
    expect(rowOf(err, 'crawler-gptbot').text).toBe("Couldn't read robots.txt (the request was blocked).");
    const redirect = (await run('ssr-business.html', { robots: { body: 'x', url: 'https://other.test/robots.txt' } })).analysis;
    expect(rowOf(redirect, 'crawler-gptbot').text).toBe("Couldn't read robots.txt (it redirected to another site).");
  });

  it('the exact words for a blocked search bot and a blocked user bot', async () => {
    const { analysis } = await run('ssr-business.html', { robots: loadRobots('robots-block-all.txt') });
    const s = rowOf(analysis, 'crawler-oai-searchbot');
    expect(s.text).toBe(
      'Blocked. Your robots.txt tells OAI-SearchBot not to read your site by `Disallow: /` (the `*` group). Sites that opt out will not be shown in ChatGPT search answers, though they can still appear as navigational links.',
    );
    expect(s.fix).toBe(
      'Remove the `Disallow: /` that applies to OAI-SearchBot (it comes from the `*` group), or add a group `User-agent: OAI-SearchBot` with `Allow: /`.',
    );
    const u = rowOf(analysis, 'crawler-claude-user');
    expect(u.text).toBe('Blocked. Claude-User fetches a page when a person asks about it. Blocking it may reduce visibility for user-directed web search.');
    expect(u.fix).toBe('Allow Claude-User in robots.txt if you want people to be able to ask about your site.');
    const open = await run('ssr-business.html', { robots: 'User-agent: GPTBot\nDisallow: /' });
    expect(rowOf(open.analysis, 'crawler-gptbot').status).toBe('info');
    expect(cls('GPTBot')).toBe('training');
  });
});

describe('22: meta robots and X-Robots-Tag', () => {
  const meta = async (head, headers) => {
    const html = doc(head);
    const { analysis } = await run(html, { page: { body: html, type: 'text/html', headers } });
    return rowOf(analysis, 'meta-robots');
  };

  it('fails on noindex, none and googlebot noindex', async () => {
    expect((await meta('<meta name="robots" content="noindex">')).status).toBe('fail');
    expect((await meta('<meta name="googlebot" content="noindex">')).status).toBe('fail');
    expect((await meta('<meta name="robots" content="none">')).status).toBe('fail');
    const f = await meta('<meta name="robots" content="NoIndex, follow">');
    expect(f.text).toBe('This page tells search engines not to index it: noindex in the meta tag.');
    expect(f.fix).toBe('Remove noindex from the meta tag. A page that is not indexed is not shown in Google or Bing results.');
    expect(f.hint).toBe('If robots.txt blocks the page, crawlers never see these tags.');
  });

  it('warns on nosnippet, max-snippet:0 and an applebot-only noindex', async () => {
    const b = await meta('<meta name="bingbot" content="nosnippet">');
    expect(b.status).toBe('warn');
    expect(b.text).toBe('Snippets are limited: nosnippet is set for bingbot in the meta tag.');
    expect(b.fix).toBe('Remove nosnippet if you want search and answer engines to quote this page.');
    expect((await meta('<meta name="robots" content="max-snippet:0">')).status).toBe('warn');
    expect((await meta('<meta name="robots" content="max-snippet: 0">')).status).toBe('warn');
    expect((await meta('<meta name="robots" content="max-snippet:50">')).status).toBe('pass');
    expect((await meta('<meta name="applebot" content="noindex">')).status).toBe('warn');
  });

  it('reads X-Robots-Tag, with and without an agent', async () => {
    expect((await meta('', { 'x-robots-tag': 'noindex' })).status).toBe('fail');
    expect((await meta('', { 'x-robots-tag': 'googlebot: noindex' })).status).toBe('fail');
    expect((await meta('', { 'x-robots-tag': 'otherbot: noindex' })).status).toBe('pass');
    expect((await meta('', { 'x-robots-tag': 'max-snippet:0' })).status).toBe('warn');
    const h = await meta('', { 'x-robots-tag': 'otherbot: nosnippet, googlebot: noindex' });
    expect(h.status).toBe('fail');
    expect(h.text).toBe('This page tells search engines not to index it: noindex for googlebot in the X-Robots-Tag header.');
  });

  it('combines several tags, fail beats warn, and the clean page passes', async () => {
    expect((await meta('<meta name="robots" content="nosnippet"><meta name="googlebot" content="noindex">')).status).toBe('fail');
    expect((await meta('<meta name="robots" content="index, follow">')).status).toBe('pass');
  });

  it('an unreadable header with clean meta is unknown, not pass; a found noindex still fails', () => {
    const f = clone();
    f.headers = { ok: false, xRobots: [] };
    expect(statusOf(f, 'meta-robots')).toBe('unknown');
    expect(textOf(f, 'meta-robots')).toBe("Couldn't read the response headers (the request was blocked). The meta tags show no noindex or nosnippet.");
    f.raw.metaRobots = [{ name: 'robots', content: 'noindex' }];
    expect(statusOf(f, 'meta-robots')).toBe('fail');
  });

  it('an unreadable page is unknown', async () => {
    const { analysis } = await run('ssr-business.html', { page: { throws: true } });
    expect(rowOf(analysis, 'meta-robots').status).toBe('unknown');
    expect(rowOf(analysis, 'meta-robots').text).toBe("Couldn't read the page's HTML (the request was blocked).");
  });
});

describe('23: text without JavaScript', () => {
  const withWords = (r, d) => {
    const f = clone();
    f.raw.words = r;
    f.rendered.words = d;
    return f;
  };

  it('fixtures', async () => {
    expect(rowOf((await run('ssr-business.html')).analysis, 'js-text').status).toBe('pass');
    const spa = rowOf((await run('spa-empty-root.html', { page: { body: loadPageSpa(), type: 'text/html' } })).analysis, 'js-text');
    expect(spa.status).toBe('fail');
    expect(spa.text).toBe(
      "Most of this page's text (300 of 300 words) only appears after JavaScript runs. Several AI crawlers have been observed not running JavaScript.",
    );
    const half = rowOf((await run('half-rendered.html')).analysis, 'js-text');
    expect(half.status).toBe('warn');
    expect(half.text).toBe("Only 90 of 150 words are in the page's HTML. The rest appears after JavaScript runs.");
    const tiny = rowOf((await run('tiny-page.html')).analysis, 'js-text');
    expect(tiny.status).toBe('warn');
    expect(tiny.text).toBe('This page has very little text (12 words), so there is little for any crawler to read.');
  });

  it('boundaries', () => {
    expect(statusOf(withWords(40, 40), 'js-text')).toBe('pass'); // gap 7
    expect(statusOf(withWords(16, 20), 'js-text')).toBe('pass'); // D = 20, R/D = 0.8
    expect(statusOf(withWords(10, 19), 'js-text')).toBe('warn'); // D < 20
    expect(statusOf(withWords(50, 100), 'js-text')).toBe('warn'); // R = 50, 0.5
    expect(statusOf(withWords(50, 62), 'js-text')).toBe('pass'); // 0.806
    expect(statusOf(withWords(50, 63), 'js-text')).toBe('warn'); // 0.794
    expect(statusOf(withWords(40, 100), 'js-text')).toBe('fail'); // R = 40 < 50, D = 100
    expect(statusOf(withWords(40, 99), 'js-text')).toBe('warn'); // R < 50, D < 100
    expect(statusOf(withWords(80, 200), 'js-text')).toBe('warn'); // R/D = 0.4
    expect(statusOf(withWords(79, 200), 'js-text')).toBe('fail'); // R/D < 0.4, D >= 100
    expect(statusOf(withWords(30, 90), 'js-text')).toBe('warn'); // low ratio, D < 100
  });

  it('a truncated or failed raw fetch is unknown', async () => {
    const f = clone();
    f.page = { state: 'truncated', status: 200 };
    f.raw = null;
    expect(textOf(f, 'js-text')).toBe("Couldn't compare the page's HTML with the finished page (the page is larger than 3 MiB).");
    f.page = { state: 'timeout', status: 0 };
    expect(textOf(f, 'js-text')).toBe("Couldn't compare the page's HTML with the finished page (it took longer than 8 seconds).");
    f.page = { state: 'error', status: 0 };
    expect(textOf(f, 'js-text')).toBe("Couldn't compare the page's HTML with the finished page (the request was blocked).");
  });

  it('the same HTML on both sides gives R = D', async () => {
    const { facts } = await run('ssr-business.html');
    expect(facts.raw.words).toBe(facts.rendered.words);
    expect(facts.raw.words).toBe(153); // 3 words of h1 + 150; nav and footer are dropped
  });
});

import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT } from './helpers.js';
function loadPageSpa() {
  return readFileSync(join(ROOT, 'tests/fixtures/pages/spa-empty-root.html'), 'utf8');
}

describe('24: title, description, canonical, structured data', () => {
  it('present in the raw HTML passes', async () => {
    const a = (await run('ssr-business.html')).analysis;
    expect(rowOf(a, 'title').text).toBe('Title: “Example Dental Care | Family dentist in Springfield”.');
    expect(rowOf(a, 'meta-description').text).toBe('Meta description found (94 characters).');
    expect(rowOf(a, 'canonical').text).toBe('The canonical address is this page.');
    expect(rowOf(a, 'structured-data').text).toBe('Found Dentist markup with name, address and phone.');
  });

  it('only added by JavaScript warns', async () => {
    const a = (await run('js-only-head.html')).analysis;
    expect(rowOf(a, 'title')).toMatchObject({ status: 'warn', text: 'The title is only added by JavaScript.', fix: 'Put the <title> in the HTML the server sends.' });
    expect(rowOf(a, 'meta-description').text).toBe('The meta description is only added by JavaScript.');
    expect(rowOf(a, 'canonical').text).toBe('The canonical tag is only added by JavaScript.');
    expect(rowOf(a, 'structured-data').text).toBe('The business markup is only added by JavaScript.');
    for (const id of ['title', 'meta-description', 'canonical', 'structured-data']) expect(rowOf(a, id).status).toBe('warn');
  });

  it('absent in both warns', async () => {
    const a = (await run('half-rendered.html')).analysis;
    expect(rowOf(a, 'meta-description')).toMatchObject({
      status: 'warn',
      text: 'No meta description. Search and answer engines will write their own snippet.',
      fix: 'Add a short description of the page; Google may use it as the snippet.',
    });
    expect(rowOf(a, 'canonical')).toMatchObject({ status: 'warn', text: 'No canonical tag.', fix: 'Add `<link rel="canonical" href="https://example.test/">`.' });
    expect(rowOf(a, 'structured-data')).toMatchObject({
      status: 'warn',
      text: 'No Organization or LocalBusiness JSON-LD found.',
      fix: 'Add JSON-LD with your business name, address and phone.',
    });
    const none = clone();
    none.raw.title = '';
    none.rendered.title = '';
    expect(rowOf(analyze(none), 'title')).toMatchObject({ status: 'warn', text: 'No title found.', fix: 'Add a <title> that says what the page is and who you are.' });
  });

  it('raw unavailable is unknown for all five', async () => {
    const f = clone();
    f.page = { state: 'login', status: 200 };
    f.raw = null;
    for (const id of ['title', 'meta-description', 'canonical', 'structured-data']) {
      expect(statusOf(f, id)).toBe('unknown');
      expect(textOf(f, id)).toBe("Couldn't read the page's HTML (the page needs a login or redirected).");
    }
  });

  it('canonical cases', async () => {
    expect(rowOf((await run('ssr-no-schema.html')).analysis, 'canonical').status).toBe('pass'); // relative href
    const other = rowOf((await run('canonical-other.html')).analysis, 'canonical');
    expect(other).toMatchObject({ status: 'warn', text: 'The canonical tag points to a different address: https://other.test/page.' });
    expect(other.fix).toBe("If that is not intended, change it to this page's address.");
    const two = rowOf((await run('two-canonicals.html')).analysis, 'canonical');
    expect(two).toMatchObject({ status: 'warn', text: '2 different canonical tags.', fix: 'Keep one canonical tag.' });
    const sub = await run('ssr-no-schema.html', { url: ORIGIN + '/a/b' });
    expect(rowOf(sub.analysis, 'canonical').status).toBe('warn'); // "/" is not "/a/b"
    const slash = '<link rel="canonical" href="https://EXAMPLE.test/a/b/#frag">';
    expect(rowOf((await run(doc(slash), { url: ORIGIN + '/a/b?x=1' })).analysis, 'canonical').status).toBe('pass');
    const path = '<link rel="canonical" href="/other">';
    expect(rowOf((await run(doc(path))).analysis, 'canonical').status).toBe('warn');
  });

  it('JSON-LD cases', async () => {
    const ld = (o) => `<script type="application/ld+json">${typeof o === 'string' ? o : JSON.stringify(o)}</script>`;
    const row = async (head) => rowOf((await run(doc(head))).analysis, 'structured-data');
    const lb = { '@type': 'LocalBusiness', name: 'A', address: '1 Road', telephone: '1' };
    expect((await row(ld({ '@context': 'x', '@graph': [{ '@type': 'WebSite' }, lb] }))).status).toBe('pass');
    expect((await row(ld([lb]))).status).toBe('pass');
    const arr = await row(ld({ ...lb, '@type': ['Thing', 'Plumber'] }));
    expect(arr.text).toBe('Found Plumber markup with name, address and phone.');
    expect((await row(ld({ ...lb, '@type': 'Dentist' }))).status).toBe('pass');
    expect((await row(ld({ ...lb, '@type': 'https://schema.org/Dentist' }))).text).toBe('Found Dentist markup with name, address and phone.');
    const noPhone = await row(ld({ '@type': 'LocalBusiness', name: 'A', address: { addressLocality: 'X' } }));
    expect(noPhone).toMatchObject({ status: 'warn', text: 'Found LocalBusiness markup, but missing: phone.', fix: 'Add phone to the JSON-LD.' });
    const two = await row(ld({ '@type': 'Organization' }));
    expect(two.text).toBe('Found Organization markup, but missing: name, address, phone.');
    expect(await row(ld('{ bad json,'))).toMatchObject({ status: 'warn', text: 'A JSON-LD block could not be read (invalid JSON).', fix: 'Fix the JSON, then check again.' });
    expect(await row(ld({ '@type': 'Product', name: 'W' }))).toMatchObject({
      status: 'warn',
      text: 'Found schema type Product, which this check does not count as Organization or LocalBusiness.',
      fix: 'If this is a business, add Organization or LocalBusiness markup.',
    });
    expect((await row('')).status).toBe('warn');
    expect((await row(ld({ '@type': 'LocalBusiness', name: 'A', address: { '@type': 'PostalAddress' }, telephone: '1' }))).text).toContain('missing: address');
  });

  it('fixtures: bad-jsonld and product-only', async () => {
    expect(rowOf((await run('bad-jsonld.html')).analysis, 'structured-data').text).toBe('A JSON-LD block could not be read (invalid JSON).');
    expect(rowOf((await run('product-only-jsonld.html')).analysis, 'structured-data').text).toContain('Product');
  });
});

describe('25: https', () => {
  it('https passes and http warns', async () => {
    expect(rowOf((await run('ssr-business.html')).analysis, 'https').status).toBe('pass');
    const http = rowOf((await run('ssr-business.html', { url: 'http://example.test/' })).analysis, 'https');
    expect(http).toMatchObject({ status: 'warn', text: 'This page uses plain HTTP.', fix: 'Serve the site over HTTPS and redirect HTTP to it.' });
  });
});

describe('26: sitemap and llms.txt', () => {
  const NO = { status: 404, body: '<html></html>', type: 'text/html' };
  const sm = async (opts) => rowOf((await run('ssr-business.html', opts)).analysis, 'sitemap');
  const ll = async (llms) => rowOf((await run('ssr-business.html', { llms })).analysis, 'llms-txt');

  it('sitemap', async () => {
    expect(await sm({ sitemap: { body: '<urlset/>' } })).toMatchObject({ status: 'pass', text: 'Sitemap found: https://example.test/sitemap.xml.' });
    expect((await sm({ sitemap: { body: '<?xml version="1.0"?><sitemapindex></sitemapindex>' } })).status).toBe('pass');
    expect((await sm({ robots: 'Sitemap: https://example.test/m.xml', sitemap: NO, extra: { [ORIGIN + '/m.xml']: { body: '<urlset/>' } } })).text).toBe('Sitemap found: https://example.test/m.xml.');
    expect(await sm({ sitemap: NO })).toMatchObject({
      status: 'warn',
      text: 'No sitemap found at /sitemap.xml or in robots.txt.',
      fix: 'Add a sitemap.xml and list it in robots.txt with a `Sitemap:` line.',
    });
    expect(await sm({ robots: 'Sitemap: https://example.test/m.xml', sitemap: NO, extra: { [ORIGIN + '/m.xml']: NO } })).toMatchObject({
      status: 'warn',
      text: 'https://example.test/m.xml is listed but did not return a valid sitemap (status 404).',
      fix: 'Make it return a sitemap in XML.',
    });
    expect((await sm({ robots: 'Sitemap: https://example.test/m.xml', sitemap: NO, extra: { [ORIGIN + '/m.xml']: { body: '<html>hi</html>', type: 'text/html' } } })).text).toContain('status 200');
    expect(await sm({ robots: 'Sitemap: https://other.test/s.xml', sitemap: NO })).toMatchObject({
      status: 'unknown',
      text: 'The sitemap is listed at another site (other.test) and was not checked.',
    });
    expect(await sm({ sitemap: { throws: true } })).toMatchObject({ status: 'unknown', text: "Couldn't check the sitemap (the request was blocked)." });
    expect((await sm({ robots: { throws: true }, sitemap: NO })).status).toBe('unknown');
  });

  it('llms.txt: info or unknown, never pass, warn or fail', async () => {
    expect(await ll({ body: '# Site\n> About' })).toMatchObject({
      status: 'info',
      text: 'llms.txt found. This file is not a known ranking factor: Google says it is not needed for its AI features, and the OpenAI, Anthropic and Perplexity pages we checked do not say they use it.',
    });
    expect(await ll({ status: 404, body: 'x' })).toMatchObject({ status: 'info', text: 'No llms.txt. That is fine: it is optional and not a known ranking factor.' });
    expect((await ll({ body: '<html>soft 404</html>', type: 'text/html' })).text).toMatch(/^No llms\.txt/);
    expect((await ll({ body: '  \n' })).text).toMatch(/^No llms\.txt/);
    expect(await ll({ throws: true })).toMatchObject({ status: 'unknown', text: "Couldn't check llms.txt (the request was blocked)." });
  });

  it('property: every response shape gives info or unknown', async () => {
    const shapes = [
      { body: 'x' }, { body: '' }, { status: 404 }, { status: 403 }, { status: 410 }, { status: 500 }, { status: 503 }, { status: 429 },
      { body: '<html>', type: 'text/html' }, { throws: true }, { body: 'x', url: 'https://other.test/llms.txt' }, { status: 301, body: '' },
    ];
    for (const s of shapes) expect(['info', 'unknown'], JSON.stringify(s)).toContain((await ll(s)).status);
  });
});

describe('27: unknown is never pass', () => {
  const rowsFor = (facts) => analyze(facts).rows;

  it('each failing input turns its rows to unknown or worse', async () => {
    const cases = [
      ['raw page', { page: { throws: true } }, ['meta-robots', 'js-text', 'title', 'meta-description', 'canonical', 'structured-data']],
      ['raw page (login)', { page: { body: 'x', type: 'text/html', url: ORIGIN + '/login' } }, ['meta-robots', 'js-text', 'title', 'meta-description', 'canonical', 'structured-data']],
      ['raw page (403)', { page: { status: 403, body: 'x', type: 'text/html' } }, ['meta-robots', 'js-text', 'title', 'meta-description', 'canonical', 'structured-data']],
      ['robots.txt', { robots: { throws: true }, sitemap: { status: 404, body: 'x' } }, [...BOTS.map((b) => 'crawler-' + b.token.toLowerCase()), 'sitemap']],
      ['llms.txt', { llms: { throws: true } }, ['llms-txt']],
      ['sitemap', { sitemap: { throws: true } }, ['sitemap']],
    ];
    for (const [label, opts, ids] of cases) {
      const { analysis } = await run('ssr-business.html', opts);
      for (const id of ids) expect(['unknown', 'warn', 'fail', 'info'], `${label}: ${id}`).toContain(rowOf(analysis, id).status);
      for (const id of ids.filter((i) => i !== 'sitemap' || label === 'sitemap')) {
        expect(rowOf(analysis, id).status, `${label}: ${id}`).toBe('unknown');
      }
    }
  });

  it('a missing header with clean meta is not pass', () => {
    const f = clone();
    f.headers.ok = false;
    expect(rowsFor(f).find((r) => r.id === 'meta-robots').status).toBe('unknown');
  });
});

describe('29: summary', () => {
  const mk = (statuses) => {
    // build facts then force row statuses through analyze output: use summarize on rows
    return statuses;
  };
  it('each of the five cases and the plural forms', async () => {
    const { summarize } = await import('../src/analyze.js');
    const rows = (o) => Object.entries(o).flatMap(([s, n]) => Array.from({ length: n }, () => ({ status: s })));
    expect(summarize(rows({ pass: 5 }))).toBe('No problems found in these checks.');
    expect(summarize(rows({ pass: 5, info: 3 }))).toBe('No problems found in these checks.');
    expect(summarize(rows({ unknown: 1 }))).toBe('No problems found in the checks that could run. 1 could not be checked.');
    expect(summarize(rows({ unknown: 2 }))).toBe('No problems found in the checks that could run. 2 could not be checked.');
    expect(summarize(rows({ warn: 1 }))).toBe('No blockers found. 1 thing worth fixing.');
    expect(summarize(rows({ warn: 2 }))).toBe('No blockers found. 2 things worth fixing.');
    expect(summarize(rows({ warn: 2, unknown: 1 }))).toBe('No blockers found. 2 things worth fixing. 1 could not be checked.');
    expect(summarize(rows({ fail: 1 }))).toBe('1 problem to fix first.');
    expect(summarize(rows({ fail: 2 }))).toBe('2 problems to fix first.');
    expect(summarize(rows({ fail: 1, warn: 1 }))).toBe('1 problem to fix first, 1 more worth fixing.');
    expect(summarize(rows({ fail: 2, warn: 3, unknown: 2 }))).toBe('2 problems to fix first, 3 more worth fixing. 2 could not be checked.');
    expect(summarize(rows({ fail: 1, unknown: 1 }))).toBe('1 problem to fix first. 1 could not be checked.');
    mk(0);
  });

  it('a real run: disclaimer always present, no summary when the facts failed', async () => {
    const { analysis } = await run('ssr-business.html');
    expect(analysis.disclaimer).toBe(
      'This is a technical check of what a crawler can read. It does not show whether ChatGPT, Gemini or Claude mention your business.',
    );
    expect(analysis.summary).toBe('No problems found in these checks.');
    expect(analyze({ v: 1, failed: true })).toEqual({ canCheck: false });
  });
});

describe('20: the 21 rows', () => {
  it('there are 21 rows in 12 + 7 + 2 with the ids and names from the contract', async () => {
    const { analysis } = await run('ssr-business.html');
    expect(analysis.groups.map((g) => [g.title, g.rows.length])).toEqual([
      ['AI crawlers (robots.txt)', 12],
      ['This page', 7],
      ['Files', 2],
    ]);
    expect(analysis.rows.map((r) => r.id)).toEqual([
      'crawler-oai-searchbot', 'crawler-gptbot', 'crawler-chatgpt-user', 'crawler-claude-searchbot', 'crawler-claudebot', 'crawler-claude-user',
      'crawler-perplexitybot', 'crawler-google-extended', 'crawler-applebot-extended', 'crawler-ccbot', 'crawler-bingbot', 'crawler-googlebot',
      'meta-robots', 'js-text', 'title', 'meta-description', 'canonical', 'structured-data', 'https', 'sitemap', 'llms-txt',
    ]);
    expect(rowOf(analysis, 'meta-robots').name).toBe('Indexing rules (meta robots and X-Robots-Tag)');
    expect(rowOf(analysis, 'js-text').name).toBe('Text without JavaScript');
    expect(rowOf(analysis, 'structured-data').name).toBe('Business details in JSON-LD');
    expect(rowOf(analysis, 'llms-txt').name).toBe('llms.txt (optional)');
  });

  it('only warn and fail rows carry a fix line', async () => {
    for (const p of ['spa-empty-root.html', 'half-rendered.html', 'ssr-business.html']) {
      for (const r of (await run(p)).analysis.rows) expect(Boolean(r.fix), r.id).toBe(r.status === 'warn' || r.status === 'fail');
    }
  });
});

describe('golden files', () => {
  const update = process.env.UPDATE_GOLDEN === '1';
  const cases = [
    ...['ssr-business', 'ssr-no-schema', 'spa-empty-root', 'half-rendered', 'noindex-meta', 'nosnippet-bing', 'canonical-other', 'two-canonicals', 'bad-jsonld', 'product-only-jsonld', 'tiny-page', 'js-only-head'].map((n) => [n, n + '.html', {}]),
    ...['robots-open', 'robots-block-ai-training', 'robots-block-all', 'robots-allow-search-only', 'robots-partial', 'robots-gotchas'].map((n) => ['ssr-business__' + n, 'ssr-business.html', { robots: loadRobots(n + '.txt') }]),
    ['ssr-business__robots-404', 'ssr-business.html', { robots: { status: 404, body: 'x' } }],
    ['ssr-business__robots-500', 'ssr-business.html', { robots: { status: 500, body: 'x' } }],
    ['ssr-business__robots-soft-404', 'ssr-business.html', { robots: { body: '<html></html>', type: 'text/html' } }],
    ['ssr-business__robots-error', 'ssr-business.html', { robots: { throws: true } }],
  ];
  it.each(cases)('%s', async (name, page, opts) => {
    const { analysis } = await run(page, opts);
    const rows = analysis.rows.map(({ id, status, text, fix }) => ({ id, status, text, ...(fix ? { fix } : {}) }));
    const file = join(ROOT, 'tests/fixtures/expected', name + '.json');
    if (update) {
      const { writeFileSync } = await import('node:fs');
      writeFileSync(file, JSON.stringify({ summary: analysis.summary, rows }, null, 1) + '\n');
    }
    expect({ summary: analysis.summary, rows }).toEqual(JSON.parse(readFileSync(file, 'utf8')));
    expect(statusMap(analysis)).toBeTruthy();
  });
});
