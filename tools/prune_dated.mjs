// Retention for the data branches (shadow-log, apify-usage, outcomes). Plain Node, no install, so every job can call it.
// node tools/prune_dated.mjs --days 90 --keep-newest 14 [--today YYYY-MM-DD] <dir>...
// Deletes files named YYYY-MM-DD.<ext> in each dir (not below it) that are older than --days, but never the newest --keep-newest
// dated files of that dir, and never a file without such a date. The job then commits the deletions with its own commit; git keeps the old files.
import { readdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const DATED = /^(\d{4})-(\d{2})-(\d{2})\.[A-Za-z0-9]+$/;
const realDay = (name) => {
  const m = DATED.exec(name);
  if (!m) return null;
  const day = `${m[1]}-${m[2]}-${m[3]}`;
  const d = new Date(`${day}T00:00:00Z`);
  return Number.isNaN(d.getTime()) || d.toISOString().slice(0, 10) !== day ? null : day;
};

/** The names to delete: dated, older than `days` before `today` (YYYY-MM-DD), and not among the newest `keepNewest` dated names. */
export function prune(names, today, days, keepNewest) {
  if (!Number.isInteger(days) || days < 1 || !Number.isInteger(keepNewest) || keepNewest < 0) throw new Error('days must be >= 1 and keepNewest >= 0');
  if (realDay(`${today}.x`) === null) throw new Error(`bad today: ${today}`);
  const cutoff = new Date(Date.parse(`${today}T00:00:00Z`) - days * 86_400_000).toISOString().slice(0, 10);
  const dated = names.map((n) => ({ n, day: realDay(n) })).filter((x) => x.day !== null).sort((a, b) => b.day.localeCompare(a.day) || b.n.localeCompare(a.n));
  return dated.slice(keepNewest).filter((x) => x.day < cutoff).map((x) => x.n).sort();
}

function main(argv) {
  const dirs = [];
  let days = null, keep = 0, today = new Date().toISOString().slice(0, 10);
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--days') days = Number(argv[++i]);
    else if (argv[i] === '--keep-newest') keep = Number(argv[++i]);
    else if (argv[i] === '--today') today = argv[++i];
    else dirs.push(argv[i]);
  }
  if (days === null || dirs.length === 0) { console.error('usage: prune_dated.mjs --days N [--keep-newest M] [--today YYYY-MM-DD] <dir>...'); process.exit(2); }
  for (const dir of dirs) {
    let names;
    try { names = readdirSync(dir); } catch { console.log(`${dir}: not there, skipped`); continue; }
    const gone = prune(names, today, days, keep);
    for (const n of gone) rmSync(join(dir, n));
    console.log(`${dir}: ${gone.length} deleted, older than ${days} days`);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main(process.argv.slice(2));
