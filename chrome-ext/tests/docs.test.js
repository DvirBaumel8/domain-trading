import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import net from 'node:net';
import { ROOT } from './helpers.js';

const read = (f) => readFileSync(join(ROOT, f), 'utf8');
const SECRETS = /[\w.+-]+@[\w-]+\.[\w.]+|sk-[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{10,}|AIza[0-9A-Za-z_-]{20,}|Bearer\s+\S{12,}/;

describe('37: the text files', () => {
  it('PRIVACY.md has the promises, the ref, the hosted contact page and the date, and no placeholder or address', () => {
    const p = read('PRIVACY.md');
    expect(p).toContain('does not send the page, its address or anything about you anywhere');
    expect(p).toContain('stores nothing');
    expect(p).toContain('ref=ext-chrome');
    expect(p).toContain('https://check.answertrackerai.com/chrome-ext-privacy.html');
    expect(p).toContain('Effective date: 16 December 2026.');
    expect(p).not.toMatch(/\{\{[^}]*\}\}/);
    expect(p).not.toMatch(SECRETS);
  });

  it('STORE-NOTES.md has the single purpose and a justification for each permission', () => {
    const s = read('STORE-NOTES.md');
    expect(s).toContain(
      "Checks whether AI crawlers and search engines can read the website you have open: robots.txt rules for known AI crawlers, indexing tags, page text, title, description, canonical, business markup, HTTPS, sitemap and llms.txt.",
    );
    expect(s).toMatch(/- `activeTab`: Used only when the user opens the popup/);
    expect(s).toMatch(/- `scripting`: Runs one bundled function in the open tab/);
    expect(s).toContain('No, I am not using remote code.');
    expect(s).toContain('https://check.answertrackerai.com/chrome-ext-privacy.html'); // C1: the hosted page exists
    expect(s).not.toMatch(/would need its own request|new `@claude` issue/); // C1: stale lines gone
    expect(s).not.toMatch(SECRETS);
  });

  it('no file in the folder holds a key, token or address', () => {
    for (const f of ['README.md', 'PRIVACY.md', 'STORE-NOTES.md', 'manifest.json', '../.github/workflows/chrome-ext-tests.yml', 'package.json']) {
      expect(read(f), f).not.toMatch(SECRETS);
    }
  });

  it('the workflow matches the contract', () => {
    const y = read('../.github/workflows/chrome-ext-tests.yml');
    for (const s of ['name: chrome-ext-tests', 'contents: read', 'node-version: 26', 'working-directory: chrome-ext', 'npm ci', 'npm test', 'npm run build:zip']) {
      expect(y).toContain(s);
    }
    expect(y).not.toMatch(/secrets\.|upload-artifact|publish/);
  });
});

describe('38: offline', () => {
  it('a stray fetch throws and sockets cannot connect', () => {
    expect(() => fetch('https://example.test/')).toThrow('network is blocked');
    expect(() => net.connect(80, 'example.test')).toThrow('network is blocked');
  });

  it('the dev dependencies are exact versions and there are no runtime dependencies', () => {
    const pkg = JSON.parse(read('package.json'));
    expect(pkg.dependencies).toBeUndefined();
    for (const v of Object.values(pkg.devDependencies)) expect(v).toMatch(/^\d+\.\d+\.\d+$/);
    expect(Object.keys(pkg.devDependencies).sort()).toEqual(['jsdom', 'vitest']);
  });

  it('every test file is in the folder the code map names', () => {
    expect(readdirSync(join(ROOT, 'tests')).filter((f) => f.endsWith('.test.js')).sort()).toEqual([
      'analyze.test.js', 'build.test.js', 'collect.test.js', 'copy.test.js', 'docs.test.js', 'links.test.js', 'manifest.test.js', 'popup.test.js', 'robots.test.js',
    ]);
  });
});
