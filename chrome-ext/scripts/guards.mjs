// Checks shared by build-zip.mjs and the tests: which files ship, which patterns are banned, which permissions are allowed.
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';

export const ALLOWED_PERMISSIONS = ['activeTab', 'scripting'];
export const FORBIDDEN_MANIFEST_KEYS = [
  'host_permissions', 'optional_host_permissions', 'optional_permissions', 'content_scripts', 'background',
  'web_accessible_resources', 'externally_connectable', 'commands', 'storage', 'content_security_policy',
];

export const BANNED = [
  ['eval(', /\beval\s*\(/],
  ['new Function', /new\s+Function\b/],
  ['string timer', /\bset(?:Timeout|Interval)\s*\(\s*["'`]/],
  ['XMLHttpRequest', /XMLHttpRequest/],
  ['sendBeacon', /sendBeacon/],
  ['WebSocket', /WebSocket/],
  ['EventSource', /EventSource/],
  ['importScripts', /importScripts/],
  ['remote script tag', /<script[^>]+src=["']?https?:/i],
  ['innerHTML', /innerHTML/],
  ['chrome.storage', /chrome\.storage/],
  ['chrome.runtime.sendMessage', /chrome\.runtime\.sendMessage/],
];

const TOP_FILES = ['manifest.json', 'popup.html', 'popup.css', 'popup.js', 'about.html'];

function walk(dir, out) {
  for (const name of readdirSync(dir).sort()) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p, out);
    else out.push(p);
  }
}

/** Relative paths (forward slashes, sorted) of the files that go into the zip. */
export function shippedFiles(root) {
  const out = [];
  for (const f of TOP_FILES) out.push(join(root, f));
  for (const d of ['src', 'icons']) walk(join(root, d), out);
  return out.map((p) => relative(root, p).split('\\').join('/')).sort();
}

/** @returns {string[]} problems; empty when the package is clean */
export function checkPackage(root) {
  const problems = [];
  const manifest = JSON.parse(readFileSync(join(root, 'manifest.json'), 'utf8'));
  if (JSON.stringify(manifest.permissions) !== JSON.stringify(ALLOWED_PERMISSIONS)) {
    problems.push(`permissions must be exactly ${JSON.stringify(ALLOWED_PERMISSIONS)}`);
  }
  for (const k of FORBIDDEN_MANIFEST_KEYS) if (k in manifest) problems.push(`manifest key not allowed: ${k}`);
  for (const file of shippedFiles(root)) {
    if (file.endsWith('.png')) continue;
    const text = readFileSync(join(root, file), 'utf8');
    for (const [label, re] of BANNED) if (re.test(text)) problems.push(`${file}: banned pattern ${label}`);
    if (file !== 'src/collect.js' && /\bfetch\s*\(/.test(text)) problems.push(`${file}: fetch( outside src/collect.js`);
  }
  return problems;
}
