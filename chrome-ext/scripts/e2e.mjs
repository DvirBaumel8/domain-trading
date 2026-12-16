// Headless end-to-end check of the built package (CR-chrome-ext-privacy-edits-and-e2e-signoff, part B).
// node scripts/e2e.mjs [zip]   (default: dist/can-ai-read-my-site-<version>.zip; run `npm run build:zip` first)
// Loads the UNPACKED zip into real Chromium (Playwright, preinstalled), opens a local fixture site on 127.0.0.1 and runs the popup
// against it. Chrome gives activeTab only when a person clicks the toolbar icon, which a headless test cannot do, so the popup's
// two chrome.* calls are bridged: tabs.query returns the fixture tab, and scripting.executeScript runs the SAME serialized
// function (collectPageFacts) inside the fixture page, as Chrome does. Everything else is the real package in the real browser.
// Fails (exit 1) unless: permissions are exactly activeTab + scripting with no host access, the popup renders result rows,
// and every network request went to the fixture site's own page or its three same-site files. Prints one JSON line.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const pkg = JSON.parse(readFileSync(join(HERE, '..', 'package.json'), 'utf8'));
const zip = resolve(process.argv[2] || join(HERE, '..', 'dist', `${pkg.name}-${pkg.version}.zip`));
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const FIXTURE = {
  '/': ['text/html', '<!doctype html><html lang="en"><head><title>Fixture Dental</title><meta name="description" content="A fixture page.">'
    + '<link rel="canonical" href="/"></head><body><h1>Fixture Dental</h1><p>We fix teeth in Raleigh.</p></body></html>'],
  '/robots.txt': ['text/plain', 'User-agent: *\nAllow: /\nSitemap: /sitemap.xml\n'],
  '/llms.txt': ['text/plain', '# Fixture Dental\n> A fixture site.\n'],
  '/sitemap.xml': ['application/xml', '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>/</loc></url></urlset>'],
};
const ALLOWED = new Set(Object.keys(FIXTURE));
const served = [];
const server = createServer((req, res) => {
  const path = new URL(req.url, 'http://x').pathname;
  served.push(path);
  const hit = FIXTURE[path];
  res.writeHead(hit ? 200 : 404, { 'content-type': hit ? hit[0] : 'text/plain' });
  res.end(hit ? hit[1] : 'not found');
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const origin = `http://127.0.0.1:${server.address().port}`;

const work = mkdtempSync(join(tmpdir(), 'ext-e2e-'));
const dir = join(work, 'unpacked');
execFileSync('unzip', ['-q', zip, '-d', dir]);
const manifest = JSON.parse(readFileSync(join(dir, 'manifest.json'), 'utf8'));
// An unpacked extension's id: sha256 of its absolute path, first 32 hex digits mapped 0-f -> a-p.
const extId = [...createHash('sha256').update(dir).digest('hex').slice(0, 32)].map((c) => String.fromCharCode(97 + parseInt(c, 16))).join('');

const problems = [];
const outside = [];
let rows = 0;
let summary = '';
const ctx = await chromium.launchPersistentContext(join(work, 'profile'), {
  headless: true,
  channel: 'chromium', // the full browser in new headless mode: the old headless shell cannot load extensions
  args: [`--disable-extensions-except=${dir}`, `--load-extension=${dir}`],
});
try {
  ctx.on('request', (r) => {
    const u = r.url();
    if (u.startsWith(origin + '/') || u.startsWith(`chrome-extension://${extId}/`) || u.startsWith('data:') || u === 'about:blank') return;
    outside.push(u);
  });
  const site = await ctx.newPage();
  await site.goto(origin + '/');
  await site.waitForTimeout(500);
  served.length = 0; // from here on, only what the extension asks for (the tab's own load also fetched /favicon.ico)
  const popup = await ctx.newPage();
  await popup.exposeBinding('__e2eRunInTab', async (_src, fnSource) => site.evaluate(`(${fnSource})()`));
  await popup.addInitScript((pageUrl) => {
    if (typeof chrome === 'undefined' || !chrome.tabs) return;
    chrome.tabs.query = async () => [{ id: 1, url: pageUrl }];
    chrome.scripting.executeScript = async ({ func }) => [{ result: await window.__e2eRunInTab(func.toString()) }];
  }, origin + '/');
  await popup.goto(`chrome-extension://${extId}/popup.html`);
  await popup.waitForFunction(() => document.querySelectorAll('#groups .row').length > 0 || !document.getElementById('denied').hidden, null, { timeout: 30000 });
  rows = await popup.locator('#groups .row').count();
  summary = (await popup.locator('#summary').textContent()) || '';
  if (!rows) problems.push('popup rendered no result rows (denied: ' + ((await popup.locator('#denied').textContent()) || '') + ')');
} finally {
  await ctx.close();
  server.close();
  rmSync(work, { recursive: true, force: true });
}

const perms = [...(manifest.permissions || [])].sort();
if (JSON.stringify(perms) !== JSON.stringify(['activeTab', 'scripting'])) problems.push(`permissions are ${perms.join(',')}`);
for (const k of ['host_permissions', 'optional_permissions', 'optional_host_permissions', 'content_scripts', 'background', 'externally_connectable']) {
  if (manifest[k]) problems.push(`manifest has ${k}`);
}
const strays = served.filter((p) => !ALLOWED.has(p));
if (strays.length) problems.push(`fixture site got other paths: ${strays.join(',')}`);
if (outside.length) problems.push(`requests outside the open site: ${outside.join(',')}`);
const sitePaths = [...new Set(served)].sort();
if (!served.includes('/')) problems.push('the extension did not read the open page');
const report = {
  ok: problems.length === 0, zip: zip.split('/').pop(), sha256: createHash('sha256').update(readFileSync(zip)).digest('hex'),
  permissions: perms, rows, summary: summary.trim(), sitePaths, outsideRequests: outside.length, problems,
};
console.log(JSON.stringify(report));
process.exit(report.ok ? 0 : 1);
