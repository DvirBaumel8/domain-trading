// @vitest-environment jsdom
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createPopup } from '../popup.js';
import { collectPageFacts } from '../src/collect.js';
import { run, ROOT, loadPage } from './helpers.js';

const popupHtml = readFileSync(join(ROOT, 'popup.html'), 'utf8');
const bodyHtml = /<body>([\s\S]*)<\/body>/.exec(popupHtml)[1];

beforeEach(() => {
  document.body.innerHTML = bodyHtml;
});

function fakeChrome({ url = 'https://example.test/', facts, reject, gate } = {}) {
  const executeScript = vi.fn(async (args) => {
    if (gate) await gate;
    if (reject) throw new Error('Cannot access contents of the page');
    return [{ result: facts }];
  });
  return {
    api: { tabs: { query: vi.fn(async () => [{ id: 7, url }]) }, scripting: { executeScript } },
    executeScript,
  };
}

const rowsInDom = () => [...document.querySelectorAll('#groups .row')];

describe('28: pages that cannot be checked', () => {
  const DENIED =
    "This page can't be checked. Chrome does not let extensions read browser pages, the Web Store or local files. Open the website you want to check and click the icon again.";

  it.each([
    'chrome://extensions',
    'https://chromewebstore.google.com/detail/x',
    'file:///tmp/a.html',
    'about:blank',
    'edge://settings',
    'chrome-extension://abc/page.html',
  ])('%s shows the message, no rows and no summary, and runs no script', async (url) => {
    const { api, executeScript } = fakeChrome({ url });
    await createPopup({ chromeApi: api, doc: document }).run();
    expect(document.getElementById('denied').textContent).toBe(DENIED);
    expect(document.getElementById('denied').hidden).toBe(false);
    expect(rowsInDom().length).toBe(0);
    expect(document.getElementById('summary').hidden).toBe(true);
    expect(document.getElementById('summary').textContent).toBe('');
    expect(executeScript).not.toHaveBeenCalled();
    expect(document.body.textContent).not.toContain('Pass');
  });

  it('executeScript rejecting shows the same message', async () => {
    const { api } = fakeChrome({ reject: true });
    await createPopup({ chromeApi: api, doc: document }).run();
    expect(document.getElementById('denied').textContent).toBe(DENIED);
    expect(rowsInDom().length).toBe(0);
    expect(document.getElementById('summary').hidden).toBe(true);
  });

  it('a result with no facts shows the same message', async () => {
    const { api } = fakeChrome({ facts: undefined });
    await createPopup({ chromeApi: api, doc: document }).run();
    expect(document.getElementById('denied').hidden).toBe(false);
    expect(rowsInDom().length).toBe(0);
  });

  it('runs the bundled function in the top frame of the active tab', async () => {
    const { facts } = await run('ssr-business.html');
    const { api, executeScript } = fakeChrome({ facts });
    await createPopup({ chromeApi: api, doc: document }).run();
    expect(executeScript).toHaveBeenCalledWith({ target: { tabId: 7, allFrames: false }, func: collectPageFacts });
  });
});

describe('34: rendering', () => {
  it('every status shows its icon, its word and its own class; only warn and fail have a fix line', async () => {
    const seen = new Map();
    for (const [page, opts] of [
      ['spa-empty-root.html', {}],
      ['ssr-business.html', { robots: { throws: true } }],
    ]) {
      document.body.innerHTML = bodyHtml;
      const { facts } = await run(page, opts);
      const { api } = fakeChrome({ facts });
      await createPopup({ chromeApi: api, doc: document }).run();
      for (const row of rowsInDom()) {
        const status = [...row.classList].find((c) => c.startsWith('status-')).slice(7);
        const word = row.querySelector('.word').textContent;
        seen.set(status, word);
        expect(row.querySelector('.icon').textContent.length).toBeGreaterThan(0);
        expect(Boolean(row.querySelector('.fix')), `${status}`).toBe(status === 'warn' || status === 'fail');
        if (row.querySelector('.fix')) expect(row.querySelector('.fix').textContent.startsWith('How to fix: ')).toBe(true);
      }
    }
    expect(Object.fromEntries(seen)).toEqual({ pass: 'Pass', warn: 'Worth fixing', fail: 'Problem', unknown: "Couldn't check", info: 'Info' });
  });

  it('shows 21 rows in three groups, a summary and the disclaimer', async () => {
    const { facts } = await run('ssr-business.html');
    const { api } = fakeChrome({ facts });
    await createPopup({ chromeApi: api, doc: document }).run();
    expect(rowsInDom().length).toBe(21);
    expect([...document.querySelectorAll('#groups h2')].map((h) => h.textContent)).toEqual(['AI crawlers (robots.txt)', 'This page', 'Files']);
    expect(document.getElementById('summary').textContent).toBe('No problems found in these checks.');
    expect(document.getElementById('disclaimer').hidden).toBe(false);
    expect(document.getElementById('host').textContent).toBe('example.test');
  });

  it('page-derived text is shown as text, never as an element', async () => {
    const evil = '<img src=x onerror=alert(1)>';
    const html = loadPage('ssr-business.html').replace('Example Dental Care | Family dentist in Springfield', evil);
    const { facts } = await run(html);
    const { api } = fakeChrome({ facts });
    await createPopup({ chromeApi: api, doc: document }).run();
    expect(document.querySelector('img')).toBeNull();
    expect(document.getElementById('groups').textContent).toContain(evil);
  });
});

describe('35: check again', () => {
  it('shows "Checking…" until done and replaces the rows on each run', async () => {
    const { facts } = await run('ssr-business.html');
    let release;
    const gate = new Promise((r) => (release = r));
    const { api, executeScript } = fakeChrome({ facts, gate });
    createPopup({ chromeApi: api, doc: document });
    document.getElementById('again').click();
    await vi.waitFor(() => expect(executeScript).toHaveBeenCalledTimes(1));
    expect(document.getElementById('status').textContent).toBe('Checking…');
    expect(document.getElementById('status').hidden).toBe(false);
    expect(document.getElementById('again').disabled).toBe(true);
    release();
    await vi.waitFor(() => expect(rowsInDom().length).toBe(21));
    expect(document.getElementById('status').hidden).toBe(true);
    expect(document.getElementById('again').disabled).toBe(false);
    document.getElementById('again').click();
    await vi.waitFor(() => expect(executeScript).toHaveBeenCalledTimes(2));
    await vi.waitFor(() => expect(document.getElementById('again').disabled).toBe(false));
    expect(rowsInDom().length).toBe(21);
  });

  it('a double click starts one run', async () => {
    const { facts } = await run('ssr-business.html');
    let release;
    const gate = new Promise((r) => (release = r));
    const { api, executeScript } = fakeChrome({ facts, gate });
    const popup = createPopup({ chromeApi: api, doc: document });
    const a = popup.run();
    const b = popup.run();
    document.getElementById('again').click();
    release();
    await Promise.all([a, b]);
    expect(executeScript).toHaveBeenCalledTimes(1);
  });
});
