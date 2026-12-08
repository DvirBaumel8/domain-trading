import { collectPageFacts } from './src/collect.js';
import { analyze } from './src/analyze.js';
import { STATUS_WORDS, STATUS_ICONS, DENIED, FIX } from './src/messages.js';

const BLOCKED_HOSTS = ['chromewebstore.google.com', 'chrome.google.com'];

function el(doc, tag, className, text) {
  const node = doc.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderRow(doc, row) {
  const box = el(doc, 'div', `row status-${row.status}`);
  const head = el(doc, 'div', 'row-head');
  const icon = el(doc, 'span', 'icon', STATUS_ICONS[row.status]);
  icon.setAttribute('aria-hidden', 'true');
  head.append(icon, el(doc, 'span', 'word', STATUS_WORDS[row.status]), el(doc, 'span', 'name', row.name));
  box.append(head, el(doc, 'p', 'text', row.text));
  if (row.fix) box.append(el(doc, 'p', 'fix', `${FIX} ${row.fix}`));
  if (row.hint) box.append(el(doc, 'p', 'hint', row.hint));
  return box;
}

/**
 * The popup flow. `chromeApi` and `doc` are passed in so tests can fake them.
 * No fetch here: every request is made by collectPageFacts inside the open tab.
 */
export function createPopup({ chromeApi, doc }) {
  const $ = (id) => doc.getElementById(id);
  let running = false;

  function showDenied() {
    $('groups').replaceChildren();
    $('summary').textContent = '';
    $('summary').hidden = true;
    $('disclaimer').hidden = true;
    $('denied').textContent = DENIED;
    $('denied').hidden = false;
  }

  function showResult(analysis) {
    $('denied').hidden = true;
    $('summary').textContent = analysis.summary;
    $('summary').hidden = false;
    $('disclaimer').textContent = analysis.disclaimer;
    $('disclaimer').hidden = false;
    const groups = analysis.groups.map((g) => {
      const section = el(doc, 'section', 'group');
      section.append(el(doc, 'h2', '', g.title));
      for (const row of g.rows) section.append(renderRow(doc, row));
      return section;
    });
    $('groups').replaceChildren(...groups);
  }

  async function run() {
    if (running) return;
    running = true;
    $('again').disabled = true;
    $('status').textContent = 'Checking…';
    $('status').hidden = false;
    $('denied').hidden = true;
    $('groups').replaceChildren();
    $('summary').hidden = true;
    try {
      const tabs = await chromeApi.tabs.query({ active: true, currentWindow: true });
      const tab = tabs && tabs[0];
      let url = null;
      try { url = new URL(tab.url); } catch (e) { url = null; }
      if (!url || !/^https?:$/.test(url.protocol) || BLOCKED_HOSTS.includes(url.hostname)) {
        showDenied();
        return;
      }
      $('host').textContent = url.host;
      const results = await chromeApi.scripting.executeScript({
        target: { tabId: tab.id, allFrames: false },
        func: collectPageFacts,
      });
      const analysis = analyze(results && results[0] && results[0].result);
      if (analysis.canCheck) showResult(analysis);
      else showDenied();
    } catch (e) {
      showDenied();
    } finally {
      running = false;
      $('again').disabled = false;
      $('status').hidden = true;
    }
  }

  $('again').addEventListener('click', run);
  return { run };
}

if (typeof chrome !== 'undefined' && chrome.tabs && chrome.scripting && typeof document !== 'undefined') {
  createPopup({ chromeApi: chrome, doc: document }).run();
}
