import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { inflateRawSync } from 'node:zlib';
import { ROOT } from './helpers.js';
import { shippedFiles } from '../scripts/guards.mjs';

const SCRIPT = join(ROOT, 'scripts/build-zip.mjs');
const tmp = () => mkdtempSync(join(tmpdir(), 'ext-'));

function build(out, root) {
  const args = [SCRIPT, '--out', out, ...(root ? ['--root', root] : [])];
  return spawnSync(process.execPath, args, { encoding: 'utf8' });
}

/** Tiny zip reader: the central directory gives names and sizes; the data is inflated to check the CRC fields exist. */
function readZip(buf) {
  const end = buf.lastIndexOf(Buffer.from([0x50, 0x4b, 0x05, 0x06]));
  const count = buf.readUInt16LE(end + 10);
  let p = buf.readUInt32LE(end + 16);
  const entries = [];
  for (let i = 0; i < count; i++) {
    const method = buf.readUInt16LE(p + 10);
    const csize = buf.readUInt32LE(p + 20);
    const usize = buf.readUInt32LE(p + 24);
    const nlen = buf.readUInt16LE(p + 28);
    const offset = buf.readUInt32LE(p + 42);
    const name = buf.subarray(p + 46, p + 46 + nlen).toString('utf8');
    const lnlen = buf.readUInt16LE(offset + 26);
    const start = offset + 30 + lnlen;
    const data = inflateRawSync(buf.subarray(start, start + csize));
    expect(method).toBe(8);
    expect(data.length).toBe(usize);
    entries.push({ name, data });
    p += 46 + nlen;
  }
  return entries;
}

describe('36: build:zip', () => {
  const out = tmp();
  const first = build(out);
  const file = join(out, 'can-ai-read-my-site-0.1.0.zip');

  it('builds, names the file after the manifest version, stays small', () => {
    expect(first.status, first.stderr).toBe(0);
    const zip = readFileSync(file);
    expect(zip.length).toBeLessThan(500 * 1024);
    expect(JSON.parse(readFileSync(join(ROOT, 'manifest.json'), 'utf8')).version).toBe('0.1.0');
  });

  it('holds manifest.json at its root and only the allowed files', () => {
    const entries = readZip(readFileSync(file));
    const names = entries.map((e) => e.name);
    expect(names).toEqual(shippedFiles(ROOT));
    expect(names).toContain('manifest.json');
    for (const n of names) expect(n).not.toMatch(/^(tests|scripts|node_modules|ci|dist)\/|package.*\.json$|\.map$|\.md$/);
    const manifest = entries.find((e) => e.name === 'manifest.json').data.toString();
    expect(JSON.parse(manifest).permissions).toEqual(['activeTab', 'scripting']);
    for (const e of entries) expect(e.data.equals(readFileSync(join(ROOT, e.name)))).toBe(true);
  });

  it('building twice gives the same SHA-256', () => {
    const a = createHash('sha256').update(readFileSync(file)).digest('hex');
    const out2 = tmp();
    expect(build(out2).status).toBe(0);
    const b = createHash('sha256').update(readFileSync(join(out2, 'can-ai-read-my-site-0.1.0.zip'))).digest('hex');
    expect(b).toBe(a);
    expect(first.stdout).toContain(a);
  });

  describe('refuses a planted problem in a temp copy', () => {
    const copy = () => {
      const dir = tmp();
      for (const f of shippedFiles(ROOT)) {
        mkdirSync(dirname(join(dir, f)), { recursive: true });
        cpSync(join(ROOT, f), join(dir, f));
      }
      return dir;
    };

    it('a clean copy builds', () => {
      expect(build(tmp(), copy()).status).toBe(0);
    });

    it.each([
      ['eval', 'src/robots.js', '\neval("1");\n'],
      ['new Function', 'popup.js', '\nnew Function("return 1");\n'],
      ['XMLHttpRequest', 'popup.js', '\nnew XMLHttpRequest();\n'],
      ['a global fetch call', 'popup.js', '\nfetch("/x");\n'],
      ['chrome.storage', 'popup.js', '\nchrome.storage.local.get();\n'],
      ['innerHTML', 'popup.js', '\ndocument.body.innerHTML = "";\n'],
    ])('%s', (_label, file, extra) => {
      const dir = copy();
      writeFileSync(join(dir, file), readFileSync(join(dir, file), 'utf8') + extra);
      const r = build(tmp(), dir);
      expect(r.status).not.toBe(0);
      expect(r.stderr).toContain('refused');
    });

    it.each([
      ['an extra permission', (m) => (m.permissions = ['activeTab', 'scripting', 'tabs'])],
      ['a host permission', (m) => (m.host_permissions = ['https://*/*'])],
      ['a service worker', (m) => (m.background = { service_worker: 'sw.js' })],
    ])('%s', (_label, change) => {
      const dir = copy();
      const m = JSON.parse(readFileSync(join(dir, 'manifest.json'), 'utf8'));
      change(m);
      writeFileSync(join(dir, 'manifest.json'), JSON.stringify(m));
      expect(build(tmp(), dir).status).not.toBe(0);
    });
  });

  it('npm run build:zip is wired to the script', () => {
    const pkg = JSON.parse(readFileSync(join(ROOT, 'package.json'), 'utf8'));
    expect(pkg.scripts['build:zip']).toBe('node scripts/build-zip.mjs');
  });
});
