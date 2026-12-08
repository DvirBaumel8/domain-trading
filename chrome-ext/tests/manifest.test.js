import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT } from './helpers.js';
import { BANNED, shippedFiles } from '../scripts/guards.mjs';

const read = (f) => readFileSync(join(ROOT, f), 'utf8');
const manifest = JSON.parse(read('manifest.json'));

describe('1: manifest and permissions', () => {
  it('is MV3 with exactly activeTab and scripting', () => {
    expect(manifest.manifest_version).toBe(3);
    expect(manifest.permissions).toEqual(['activeTab', 'scripting']);
    expect(manifest.name).toBe('Can AI read my site?');
    expect(manifest.version).toMatch(/^\d+\.\d+\.\d+$/);
    expect(manifest.minimum_chrome_version).toBe('110');
    expect(manifest.action.default_popup).toBe('popup.html');
  });

  it('has none of the forbidden keys and no custom CSP', () => {
    for (const k of [
      'host_permissions', 'optional_host_permissions', 'optional_permissions', 'content_scripts', 'background',
      'web_accessible_resources', 'externally_connectable', 'commands', 'storage', 'content_security_policy',
    ]) {
      expect(manifest, k).not.toHaveProperty(k);
    }
  });

  it('every file the manifest names exists in the package', () => {
    const files = new Set(shippedFiles(ROOT));
    const named = [manifest.action.default_popup, ...Object.values(manifest.icons), ...Object.values(manifest.action.default_icon)];
    for (const f of named) expect(files.has(f), f).toBe(true);
  });
});

describe('2: static scan of the shipped files', () => {
  const files = shippedFiles(ROOT).filter((f) => !f.endsWith('.png'));

  it('ships what is expected', () => {
    expect(files).toEqual([
      'about.html', 'manifest.json', 'popup.css', 'popup.html', 'popup.js',
      'src/analyze.js', 'src/bots.js', 'src/collect.js', 'src/messages.js', 'src/robots.js', 'src/schema-types.js', 'src/site-links.js',
    ]);
  });

  it.each(BANNED)('no %s', (label, re) => {
    for (const f of files) expect(re.test(read(f)), `${f}: ${label}`).toBe(false);
  });

  it('only src/collect.js makes requests, through its injected doFetch(', () => {
    for (const f of files) {
      expect(/\bfetch\s*\(/.test(read(f)), f).toBe(false); // collect.js calls the injected doFetch, never the global by name
    }
    expect(read('src/collect.js')).toContain('doFetch(');
  });

  it('popup.js and the rendering code write page data only with textContent', () => {
    expect(read('popup.js')).toContain('textContent');
    for (const f of files) expect(read(f)).not.toMatch(/\.(innerHTML|outerHTML)\s*=|insertAdjacentHTML|document\.write/);
  });
});

describe('3: absolute URLs are on the allowlist', () => {
  const files = shippedFiles(ROOT).filter((f) => !f.endsWith('.png'));
  const URL_RE = /https?:\/\/[^\s"'<>)`\\]+/g;

  it('only the site links, bots.js and about.html carry URLs (the sources)', () => {
    for (const f of files) {
      const urls = read(f).match(URL_RE) || [];
      if (['src/bots.js', 'about.html'].includes(f)) {
        expect(urls.length, f).toBeGreaterThan(5);
        continue;
      }
      const allowed = f === 'popup.html' ? ['https://check.answertrackerai.com/?ref=ext-chrome', 'https://check.answertrackerai.com/sample-report.html?ref=ext-chrome'] : f === 'src/site-links.js' ? ['https://check.answertrackerai.com'] : [];
      expect(urls, f).toEqual(allowed);
    }
  });

  it('every source URL in bots.js is on https and is listed in about.html', () => {
    const about = read('about.html');
    for (const url of read('src/bots.js').match(URL_RE) || []) {
      expect(url.startsWith('https://')).toBe(true);
      expect(about, url).toContain(url);
    }
  });
});
