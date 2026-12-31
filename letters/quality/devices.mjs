// Opens every kind of page, and one whole order up to the pay button, on phones, tablets and computers. Local demo server only: nothing is paid, mailed or sent.
// NODE_PATH=$(npm root -g) node letters/quality/devices.mjs [folder for pictures]     exit 1 when something is wrong. About 30 seconds.
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const { chromium, devices } = createRequire(join(process.env.NODE_PATH ?? '.', 'x.js'))('playwright');

const PORT = 8947, URL_ = `http://127.0.0.1:${PORT}`, folder = process.argv[2];
if (folder) mkdirSync(folder, { recursive: true });
const PHONES = ['iPhone SE', 'iPhone 16', 'iPhone 16 landscape', 'iPhone 17 Pro Max', 'Galaxy S24', 'Galaxy Z Fold 6 Cover', 'Galaxy Z Fold 6', 'Pixel 10', 'iPad Mini', 'iPad Pro 11'];
const SCREENS = { ...Object.fromEntries(PHONES.map((n) => [n, devices[n]])), Laptop: { viewport: { width: 1280, height: 720 } }, 'Full HD': { viewport: { width: 1920, height: 1080 } }, 'Large screen': { viewport: { width: 2560, height: 1440 } } };
const PAGES = ['/', '/cancel', '/cancel-policies', '/prices', '/help', '/contact', '/terms', '/privacy', '/certified-mail', '/assistants', '/upload', '/letter', '/letters/landlord', '/cancel/gym', '/cancel/la-fitness', '/home/repair-request', '/print-and-mail-service', '/how-to-address-an-envelope', '/not-a-page'];
const ORDER = { to_name: 'Example Property Management', to_line1: '500 Main St', to_city: 'Dallas', to_zip: '75201', from_name: 'Dana Example', from_line1: '210 King St', from_city: 'San Francisco', from_zip: '94107', note: 'The kitchen sink has leaked since December 12.' };

function look() {      // runs in the page
  const out = [], wide = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  const seen = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const size = (e) => parseFloat(getComputedStyle(e).fontSize);
  if (wide > 1) out.push(`the page is ${wide} px too wide`);
  for (const e of document.querySelectorAll('input:not([type=radio]):not([type=checkbox]),select,textarea')) if (seen(e) && size(e) < 16) out.push(`an iPhone zooms in on the field ${e.name}`);
  for (const e of document.querySelectorAll('a,button,summary,select')) {
    const inText = getComputedStyle(e).display === 'inline' && e.closest('p,li,td,.soft');
    if (seen(e) && !inText && e.getBoundingClientRect().height < 31) out.push(`too small for a finger: ${(e.textContent || e.name).trim().slice(0, 30)}`);
  }
  const text = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (text.nextNode()) { const e = text.currentNode.parentElement; if (text.currentNode.data.trim() && seen(e) && size(e) < 13) out.push(`text too small: ${text.currentNode.data.trim().slice(0, 30)}`); }
  return [...new Set(out)];
}

const server = spawn('python3', ['app.py', '--port', String(PORT)], { cwd: join(dirname(fileURLToPath(import.meta.url)), '..'), stdio: 'ignore', env: {
  PATH: process.env.PATH, LETTERS_OFFER: 'plain', LETTERS_BRAND: 'Letter Heron', LETTERS_CONTACT: 'help@example.com', LETTERS_BASE_URL: URL_, LETTERS_DB: join(mkdtempSync(join(tmpdir(), 'letters-')), 'l.db') } });
const wrong = new Map(), note = (what, screen) => wrong.set(what, [...(wrong.get(what) ?? []), screen]);
let browser;
try {
  for (let i = 0; i < 40; i++) { if (await fetch(`${URL_}/health`).then((r) => r.ok, () => false)) break; await new Promise((r) => setTimeout(r, 250)); }
  browser = await chromium.launch();
  const one = async ([name, { defaultBrowserType, ...screen }]) => {
    const page = await (await browser.newContext({ ...screen, deviceScaleFactor: 1 })).newPage();
    let at = '';
    page.on('pageerror', (e) => note(`${at}: script error: ${e.message}`, name));
    for (at of PAGES) {
      await page.goto(URL_ + at);
      for (const w of await page.evaluate(look)) note(`${at}: ${w}`, name);
      if (folder && ['/', '/letter', '/cancel'].includes(at)) await page.screenshot({ path: join(folder, `${name}${at.replace('/', '-')}.png`) });
    }
    at = 'order';
    await page.goto(`${URL_}/home/repair-request`);
    for (const [k, v] of Object.entries(ORDER)) await page.fill(`[name=${k}]`, v);
    await page.selectOption('[name=to_state]', 'TX'); await page.selectOption('[name=from_state]', 'CA');
    await page.click('button.wide'); await page.waitForLoadState();
    for (const w of await page.evaluate(look)) note(`order: ${w}`, name);
    if (await page.locator('button:has-text("Pay $")').count() !== 2) note('order: the two pay buttons are not there', name);
    if (folder) await page.screenshot({ path: join(folder, `${name}-order.png`), fullPage: true });
    await page.context().close();
  };
  const all = Object.entries(SCREENS);
  await Promise.all([0, 1, 2, 3].map(async (i) => { for (let j = i; j < all.length; j += 4) await one(all[j]); }));
  for (const [what, on] of wrong) console.log(`${what} | ${on.length === all.length ? 'every screen' : on.join(', ')}`);
  console.log(`${all.length} screens, ${PAGES.length} pages and one order on each: ${wrong.size ? `${wrong.size} problems` : 'all good'}`);
} finally { await browser?.close(); server.kill(); }
process.exitCode = wrong.size ? 1 : 0;
