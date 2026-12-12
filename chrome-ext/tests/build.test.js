import { describe, it, expect } from 'vitest';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { inflateRawSync, inflateSync } from 'node:zlib';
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

describe('CR-chrome-ext-store-assets: final icons', () => {
  const HASHES = {
    'icons/icon-16.png': '137d8924ac21df85f469a44facb25a4c0bdb9ac9ae0ca119247c4f31b0a52b3f',
    'icons/icon-48.png': '90cb2e6d6321ac9a87fefdbfbd127eb3b078dacf6a7c9e19a0161190e8b3d8dc',
    'icons/icon-128.png': '1cae8f596a577bbbb19e62b0a213dbbed6866e9982c2442d715a62e3a843bbde',
  };
  const sha = (b) => createHash('sha256').update(b).digest('hex');

  it('I1 the icons are the committed art', () => {
    for (const [f, h] of Object.entries(HASHES)) expect(sha(readFileSync(join(ROOT, f)))).toBe(h);
  });

  it('I2 the manifest names them and they exist', () => {
    const m = JSON.parse(readFileSync(join(ROOT, 'manifest.json'), 'utf8'));
    const want = { 16: 'icons/icon-16.png', 48: 'icons/icon-48.png', 128: 'icons/icon-128.png' };
    expect(m.icons).toEqual(want);
    expect(m.action.default_icon).toEqual(want);
    for (const f of Object.values(want)) expect(existsSync(join(ROOT, f))).toBe(true);
  });

  it('I3 the zip carries them and has 15 entries', () => {
    const out = tmp();
    expect(build(out).status).toBe(0);
    const entries = readZip(readFileSync(join(out, 'can-ai-read-my-site-0.1.0.zip')));
    expect(entries.length).toBe(15);
    for (const f of Object.keys(HASHES)) {
      const e = entries.find((x) => x.name === f);
      expect(e, f).toBeTruthy();
      expect(e.data.equals(readFileSync(join(ROOT, f)))).toBe(true);
    }
  });

  it('I4 the 128 icon keeps its transparent padding', () => {
    const png = readFileSync(join(ROOT, 'icons/icon-128.png'));
    let p = 8;
    let width = 0;
    let height = 0;
    const idat = [];
    while (p < png.length) {
      const len = png.readUInt32BE(p);
      const type = png.subarray(p + 4, p + 8).toString('latin1');
      const body = png.subarray(p + 8, p + 8 + len);
      if (type === 'IHDR') {
        width = body.readUInt32BE(0);
        height = body.readUInt32BE(4);
        expect(body[8]).toBe(8);
        expect(body[9]).toBe(6);
        expect(body[12]).toBe(0);
      } else if (type === 'IDAT') idat.push(body);
      p += 12 + len;
    }
    expect([width, height]).toEqual([128, 128]);
    const raw = inflateSync(Buffer.concat(idat));
    const bpp = 4;
    const stride = width * bpp;
    const prev = Buffer.alloc(stride);
    let prior = prev;
    const rows = [];
    for (let y = 0; y < height; y++) {
      const o = y * (stride + 1);
      const ft = raw[o];
      const line = Buffer.from(raw.subarray(o + 1, o + 1 + stride));
      for (let i = 0; i < stride; i++) {
        const a = i >= bpp ? line[i - bpp] : 0;
        const b = prior[i];
        const c = i >= bpp ? prior[i - bpp] : 0;
        let add = 0;
        if (ft === 1) add = a;
        else if (ft === 2) add = b;
        else if (ft === 3) add = (a + b) >> 1;
        else if (ft === 4) {
          const pa = Math.abs(b - c);
          const pb = Math.abs(a - c);
          const pc = Math.abs(a + b - 2 * c);
          add = pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
        }
        line[i] = (line[i] + add) & 255;
      }
      rows.push(line);
      prior = line;
    }
    for (let y = 0; y < 13; y++) for (let x = 0; x < width; x++) expect(rows[y][x * 4 + 3]).toBe(0);
  });

  it('I5 the placeholder generator is gone', () => {
    expect(existsSync(join(ROOT, 'scripts/make-icons.mjs'))).toBe(false);
    const pkg = JSON.parse(readFileSync(join(ROOT, 'package.json'), 'utf8'));
    expect(pkg.scripts['make-icons']).toBeUndefined();
  });
});
