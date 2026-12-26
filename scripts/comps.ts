// npm run comps -- [--sales <path.csv>] name1 name2 ...
// CR-143/144: the tiered comp (one-sided capped) of each name, one JSON line per name; CR-dom-comps-split-guard adds split, splitReal, weak. It prints no bid and no price math, and writes no file.
// CR-domain-prefilter-and-comps-path: without --sales it reads COMPS_SALES, else the one default below (Dvir's Mac, P-2, 26 Dec 2026); never another place. A missing, unreadable, wrong-column or empty file exits 1.
import { readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { missingSalesColumns, parseSales, splitGuard, tieredComp } from '../src/prefilter/comps-tiers.js';

const DEFAULT_SALES = join(homedir(), 'gavriel-private/domain-data/sales/sales-graded.r2-wc.csv');

function fail(message: string): never {
  console.error(`comps: ${message}`);
  process.exit(1);
}

const args = process.argv.slice(2);
const at = args.indexOf('--sales');
if (at >= 0 && !args[at + 1]) fail('usage: npm run comps -- [--sales <path.csv>] name1 name2 ...');
const path = at >= 0 ? args[at + 1]! : process.env.COMPS_SALES?.trim() || DEFAULT_SALES;
const names = args.filter((_, i) => at < 0 || (i !== at && i !== at + 1)).map((n) => n.toLowerCase().replace(/\.com$/, ''));
let csv: string;
try { csv = readFileSync(path, 'utf8'); } catch (e) { fail(`cannot read the sales file ${path} (${(e as NodeJS.ErrnoException).code ?? String(e)})`); }
const missing = missingSalesColumns(csv);
if (missing.length) fail(`the sales file ${path} lacks the column(s) ${missing.join(', ')}; no comp printed`);
const sales = parseSales(csv);
if (sales.length === 0) fail(`the sales file ${path} has 0 usable sales rows; no comp printed`);
for (const name of names) {
  const r = tieredComp(name, sales);
  const g = splitGuard(name, r.comp);
  console.log(JSON.stringify({ name, comp: r.comp, tier: r.tier, oneSided: r.oneSided, cap: r.cap, capped: r.capped, words: r.words, split: g.split, splitReal: g.splitReal, weak: g.weak }));
}
