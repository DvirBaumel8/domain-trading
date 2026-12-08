import { describe, it, expect } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { JSDOM } from 'jsdom';
import { SITE_ORIGIN, SITE_REF, siteUrl } from '../src/site-links.js';
import { CTA_TEXT } from '../src/messages.js';
import { ROOT } from './helpers.js';

const read = (f) => readFileSync(join(ROOT, f), 'utf8');

describe('31: links to the site', () => {
  const popup = new JSDOM(read('popup.html')).window.document;
  const siteLinks = [...popup.querySelectorAll('a')].filter((a) => a.href.includes('check.answertrackerai.com'));

  it('exactly 2, each equal to siteUrl(...) with one parameter ref=ext-chrome', () => {
    expect(siteLinks.map((a) => a.getAttribute('href'))).toEqual([siteUrl('/'), siteUrl('/sample-report.html')]);
    expect(siteUrl('/')).toBe('https://check.answertrackerai.com/?ref=ext-chrome');
    expect(siteUrl('/sample-report.html')).toBe('https://check.answertrackerai.com/sample-report.html?ref=ext-chrome');
    for (const a of siteLinks) {
      const u = new URL(a.getAttribute('href'));
      expect(u.origin).toBe(SITE_ORIGIN);
      expect([...u.searchParams.keys()]).toEqual(['ref']);
      expect(u.searchParams.get('ref')).toBe('ext-chrome');
      expect(u.hash).toBe('');
      expect(a.getAttribute('href')).not.toMatch(/utm_/);
      expect(a.getAttribute('target')).toBe('_blank');
      expect(a.getAttribute('rel')).toContain('noopener');
    }
  });

  it('about.html has no link to the site, and the about link is local', () => {
    expect(read('about.html')).not.toContain('answertrackerai');
    expect(popup.getElementById('about').getAttribute('href')).toBe('about.html');
  });

  it('no other file builds a site address', () => {
    for (const f of ['popup.js', 'src/analyze.js', 'src/collect.js', 'src/messages.js', 'src/bots.js', 'manifest.json']) {
      expect(read(f), f).not.toContain('answertrackerai');
    }
  });

  it('SITE_REF fits the clean_ref rule', () => {
    expect(SITE_REF).toMatch(/^[A-Za-z0-9._-]{1,32}$/);
    expect(SITE_REF).toBe(SITE_REF.toLowerCase());
  });
});

describe('32: drift against the AVC ref rule', () => {
  const refs = join(ROOT, '..', 'ai-visibility-check', 'site', 'refs.py');
  it.skipIf(!existsSync(refs))('refs.py still accepts [A-Za-z0-9._-]{1,32}', () => {
    expect(readFileSync(refs, 'utf8')).toContain('_OK = re.compile(r"[A-Za-z0-9._-]{1,32}")');
  });
});

describe('33: call to action', () => {
  it('has the exact text', () => {
    expect(CTA_TEXT).toBe('See if ChatGPT, Gemini and Claude actually mention your business');
    const popup = new JSDOM(read('popup.html')).window.document;
    expect(popup.getElementById('cta').textContent).toBe(CTA_TEXT);
    expect(popup.getElementById('sample').textContent).toBe('See a sample report');
  });
});
