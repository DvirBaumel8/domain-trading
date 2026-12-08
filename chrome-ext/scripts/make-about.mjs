// Generates about.html from src/bots.js and the table below (node scripts/make-about.mjs).
// A test regenerates it and compares, so the page cannot drift from the checks.
import { writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { BOTS } from '../src/bots.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');

const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const link = (u) => `<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(u)}</a>`;

const PAGE_CHECKS = [
  {
    id: 'meta-robots',
    name: 'Indexing rules (meta robots and X-Robots-Tag)',
    reads: 'The robots, googlebot, bingbot and applebot meta tags in the HTML the server sends, and every X-Robots-Tag response header. Looks for noindex, none, nosnippet and max-snippet:0.',
    sources: ['https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag', 'https://support.apple.com/en-us/119829', 'https://www2.bing.com/webmasters/help/Webmaster-Guidelines-30fba23a'],
  },
  {
    id: 'js-text',
    name: 'Text without JavaScript',
    reads: 'Counts the words of the main text in the HTML the server sends and in the finished page, with the same rule for both, and compares them. Several AI crawlers have been observed not running JavaScript (Vercel and MERJ, December 2024: the OpenAI, Anthropic and Perplexity crawlers did not execute it; Applebot and Googlebot render; Common Crawl does not). No vendor documents this, there is no public replication since, and a November 2026 test saw some exceptions.',
    sources: ['https://vercel.com/blog/the-rise-of-the-ai-crawler', 'https://jsseo.dev/'],
  },
  { id: 'title', name: 'Title', reads: 'The title tag, in the HTML the server sends and in the finished page. Its length is not checked.', sources: [] },
  {
    id: 'meta-description',
    name: 'Meta description',
    reads: 'The description meta tag, in the HTML the server sends and in the finished page.',
    sources: ['https://developers.google.com/search/docs/appearance/snippet'],
  },
  {
    id: 'canonical',
    name: 'Canonical address',
    reads: 'The canonical link tag. The address is compared with the open page by host and path; the query, a trailing slash and a fragment are ignored.',
    sources: ['https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls'],
  },
  {
    id: 'structured-data',
    name: 'Business details in JSON-LD',
    reads: 'JSON-LD blocks in the HTML the server sends. Looks for Organization, Corporation or a LocalBusiness type with a name, an address and a telephone. A business that is not local, with no street address, will see a note on the address: that is a gap in the markup, not a failure.',
    sources: ['https://developers.google.com/search/docs/appearance/structured-data/local-business', 'https://schema.org/LocalBusiness'],
  },
  { id: 'https', name: 'HTTPS', reads: 'Whether the open tab uses https. Mixed content is not checked.', sources: [] },
];

const FILE_CHECKS = [
  {
    id: 'sitemap',
    name: 'Sitemap',
    reads: 'Up to 2 same-site Sitemap lines from robots.txt, then /sitemap.xml, in that order, stopping at the first valid one. Valid means a 200 answer whose first 64 KiB holds a urlset or sitemapindex root.',
    sources: ['https://www.sitemaps.org/protocol.html'],
  },
  {
    id: 'llms-txt',
    name: 'llms.txt (optional)',
    reads: 'Whether /llms.txt exists. It is shown as information only and never counts as a pass or a problem.',
    sources: ['https://llmstxt.org/', 'https://www.searchenginejournal.com/googles-llms-txt-guidance-depends-on-which-product-you-ask/575431/', 'https://www.seroundtable.com/google-ai-llms-txt-39607.html'],
  },
];

const checkItem = (c) =>
  `<li id="${c.id}"><h3>${esc(c.name)}</h3><p>${esc(c.reads)}</p>` +
  (c.sources.length ? `<p>Sources: ${c.sources.map(link).join(' ')}</p>` : '') +
  '</li>';

const botItem = (b) =>
  `<li id="crawler-${b.token.toLowerCase()}"><h3>${esc(b.token)} <small>(${b.cls})</small></h3><p>${esc(b.what)}</p>` +
  `<p>Sources: ${b.sources.map(link).join(' ')}</p></li>`;

const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>How these checks work</title>
<style>body{max-width:720px;margin:24px auto;padding:0 16px;font:15px/1.5 system-ui,sans-serif;color:#1a1a1a}li{margin:0 0 14px;list-style:none}ul{padding:0}h3{font-size:15px;margin:0}small{font-weight:400;color:#555}a{word-break:break-all}</style>
</head>
<body>
<h1>How these checks work</h1>
<p>This extension runs 21 checks on the page you have open, only when you click its icon. It shows no number out of 100 and no letter mark. It says what a crawler can read, and it does not show whether ChatGPT, Gemini or Claude mention your business.</p>
<p>The only requests it makes go to the website you are checking, from your browser, without cookies: the page itself, /robots.txt, /llms.txt, /sitemap.xml and at most 2 sitemap addresses listed in robots.txt on the same site. Nothing is sent anywhere else and nothing is stored.</p>
<p>A check that could not run says so ("Couldn't check") and gives the reason. It is never shown as a pass.</p>
<h2>AI crawlers (robots.txt), 12 checks</h2>
<p>Each token is matched against the groups in robots.txt as RFC 9309 describes: the most specific group applies, the longest matching rule wins, and Allow wins a tie. A missing robots.txt (404) means nothing is blocked. A server error (5xx) is treated as everything blocked. ${link('https://www.rfc-editor.org/rfc/rfc9309.html')}</p>
<ul>
${BOTS.map(botItem).join('\n')}
</ul>
<h2>This page, 7 checks</h2>
<ul>
${PAGE_CHECKS.map(checkItem).join('\n')}
</ul>
<h2>Files, 2 checks</h2>
<ul>
${FILE_CHECKS.map(checkItem).join('\n')}
</ul>
</body>
</html>
`;

export { html };
if (process.argv[1] && process.argv[1].endsWith('make-about.mjs')) writeFileSync(join(root, 'about.html'), html);
