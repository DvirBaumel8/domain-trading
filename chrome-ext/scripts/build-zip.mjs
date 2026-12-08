// npm run build:zip -> dist/can-ai-read-my-site-<version>.zip. Deterministic (sorted entries, fixed time).
// Uploads nothing and needs no token. Options: --root <dir> (package folder) and --out <dir> (output folder).
import { deflateRawSync } from 'node:zlib';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { crc32 } from './crc32.mjs';
import { checkPackage, shippedFiles } from './guards.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const arg = (name, fallback) => {
  const i = process.argv.indexOf(name);
  return i >= 0 ? resolve(process.argv[i + 1]) : fallback;
};
const root = arg('--root', join(here, '..'));
const outDir = arg('--out', join(root, 'dist'));

const problems = checkPackage(root);
if (problems.length) {
  console.error('build:zip refused:\n' + problems.map((p) => '  - ' + p).join('\n'));
  process.exit(1);
}

const DOS_TIME = 0;
const DOS_DATE = (0 << 9) | (1 << 5) | 1; // 1980-01-01

const locals = [];
const centrals = [];
let offset = 0;
for (const name of shippedFiles(root)) {
  const data = readFileSync(join(root, name));
  const packed = deflateRawSync(data, { level: 9 });
  const nameBuf = Buffer.from(name, 'utf8');
  const crc = crc32(data);
  const local = Buffer.alloc(30);
  local.writeUInt32LE(0x04034b50, 0);
  local.writeUInt16LE(20, 4);
  local.writeUInt16LE(0x0800, 6); // UTF-8 names
  local.writeUInt16LE(8, 8);
  local.writeUInt16LE(DOS_TIME, 10);
  local.writeUInt16LE(DOS_DATE, 12);
  local.writeUInt32LE(crc, 14);
  local.writeUInt32LE(packed.length, 18);
  local.writeUInt32LE(data.length, 22);
  local.writeUInt16LE(nameBuf.length, 26);
  const central = Buffer.alloc(46);
  central.writeUInt32LE(0x02014b50, 0);
  central.writeUInt16LE(0x031e, 4); // made by: unix, 3.0
  local.copy(central, 6, 4, 30); // version needed .. name length
  central.writeUInt32LE((0o100644 << 16) >>> 0, 38);
  central.writeUInt32LE(offset, 42);
  locals.push(local, nameBuf, packed);
  centrals.push(central, nameBuf);
  offset += local.length + nameBuf.length + packed.length;
}
const centralBuf = Buffer.concat(centrals);
const end = Buffer.alloc(22);
end.writeUInt32LE(0x06054b50, 0);
end.writeUInt16LE(centrals.length / 2, 8);
end.writeUInt16LE(centrals.length / 2, 10);
end.writeUInt32LE(centralBuf.length, 12);
end.writeUInt32LE(offset, 16);
const zip = Buffer.concat([...locals, centralBuf, end]);

const version = JSON.parse(readFileSync(join(root, 'manifest.json'), 'utf8')).version;
mkdirSync(outDir, { recursive: true });
const file = join(outDir, `can-ai-read-my-site-${version}.zip`);
writeFileSync(file, zip);
console.log(`${file}\n${zip.length} bytes, ${centrals.length / 2} files\nsha256 ${createHash('sha256').update(zip).digest('hex')}`);
