import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT } from './helpers.js';
import { html as aboutHtml } from '../scripts/make-about.mjs';

const read = (f) => readFileSync(join(ROOT, f), 'utf8');
const BANNED = /\b(score|grade|ranks?|ranked|will appear|will show up|guarantee[sd]?|boost|ensure)\b/i;
const WILL = /\b(will|would) (rank|appear|show up|be (shown|listed|found))\b/i;
const noUrls = (s) => s.replace(/https?:\/\/[^\s"'<>)`\\]+/g, '');

describe('30: copy guard', () => {
  it.each(['src/messages.js', 'src/bots.js', 'popup.html', 'about.html', 'src/analyze.js', 'popup.js'])('%s has no banned word', (f) => {
    const text = noUrls(read(f));
    expect(text.match(BANNED), f).toBeNull();
    expect(text.match(WILL), f).toBeNull();
  });

  it('the llms.txt sentence may say "ranking factor", and the disclaimer says "does not show whether"', () => {
    expect(read('src/messages.js')).toContain('not a known ranking factor');
    expect(read('src/messages.js')).toContain('It does not show whether ChatGPT, Gemini or Claude mention your business.');
  });

  it('about.html says "no number out of 100" and is the generated file', () => {
    expect(read('about.html')).toContain('no number out of 100');
    expect(read('about.html')).toBe(aboutHtml);
  });

  it('about.html lists every check', () => {
    const about = read('about.html');
    for (const id of ['meta-robots', 'js-text', 'title', 'meta-description', 'canonical', 'structured-data', 'https', 'sitemap', 'llms-txt']) {
      expect(about).toContain(`id="${id}"`);
    }
    expect((about.match(/id="crawler-/g) || []).length).toBe(12);
  });
});
