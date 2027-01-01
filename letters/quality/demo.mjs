// Shared by the browser checks: our own demo server on this machine, and the browser to use. Nothing is paid, mailed or sent.
// BROWSER=chromium (default), webkit (the engine of Safari and of every iPhone) or firefox. The last two are only on GitHub's machines: `.github/workflows/letters-tests.yml`.
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const playwright = createRequire(join(process.env.NODE_PATH ?? '.', 'x.js'))('playwright');

export const { devices } = playwright, ENGINE = process.env.BROWSER || 'chromium';

export async function demo(port, work) {
  const base = `http://127.0.0.1:${port}`;
  const server = spawn('python3', ['app.py', '--port', String(port)], { cwd: join(dirname(fileURLToPath(import.meta.url)), '..'), stdio: 'ignore', env: {
    PATH: process.env.PATH, HOME: process.env.HOME, LETTERS_OFFER: 'plain', LETTERS_DRIVE: '1-demo.apps.googleusercontent.com', LETTERS_BRAND: 'Letter Heron', LETTERS_CONTACT: 'help@example.com', LETTERS_BASE_URL: base, LETTERS_DB: join(mkdtempSync(join(tmpdir(), 'letters-')), 'l.db') } });
  let browser;
  try {
    for (let i = 0; i < 60; i++) { if (await fetch(`${base}/health`).then((r) => r.ok, () => false)) break; await new Promise((r) => setTimeout(r, 250)); }
    browser = await playwright[ENGINE].launch();
    await work(browser, base);
  } finally { await browser?.close(); server.kill(); }
}

/** A phone or a screen as this engine can play it: Firefox has no phone mode, so it gets only the size. */
export const screen = ({ defaultBrowserType, isMobile, ...rest }) => ({ ...rest, ...(ENGINE === 'firefox' ? {} : { isMobile }), deviceScaleFactor: 1 });

/** Firefox on GitHub's machines now and then never ends a load (1 Jan 2027: three pushes in a row, another page each time, and all good on the same code ten minutes later).
 *  So a page gets one more try, and says what was still open: a page that is really broken fails twice. */
export const patient = (page) => {
  const open = new Set(), go = page.goto.bind(page);
  page.on('request', (r) => open.add(r)); page.on('requestfinished', (r) => open.delete(r)); page.on('requestfailed', (r) => open.delete(r));
  page.goto = async (url, how = {}) => {
    try { return await go(url, { timeout: 15000, ...how }); } catch (err) {
      if (!/Timeout/.test(err.message)) throw err;
      console.log(`${ENGINE}: ${url} did not end its load; still open: ${[...open].map((r) => r.url()).join(', ') || 'nothing'}. Once more.`);
      open.clear();
      await go('about:blank', { timeout: 15000 });        // a second try for the same address with a # would not load anything
      return go(url, { timeout: 15000, ...how });
    }
  };
  return page;
};
