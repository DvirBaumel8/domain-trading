// npm run comps -- --sales <path.csv> name1 name2 ...
// CR-143/144: the tiered comp (one-sided capped) of each name, one JSON line per name; CR-dom-comps-split-guard adds split, splitReal, weak. It prints no bid and no price math, and writes no file.
import { readFileSync } from 'node:fs';
import { parseSales, splitGuard, tieredComp } from '../src/prefilter/comps-tiers.js';

const args = process.argv.slice(2);
const at = args.indexOf('--sales');
const path = at >= 0 ? args[at + 1] : undefined;
if (!path) {
  console.error('usage: npm run comps -- --sales <path.csv> name1 name2 ...');
  process.exit(1);
}
const names = args.filter((_, i) => i !== at && i !== at + 1).map((n) => n.toLowerCase().replace(/\.com$/, ''));
const sales = parseSales(readFileSync(path, 'utf8'));
for (const name of names) {
  const r = tieredComp(name, sales);
  const g = splitGuard(name, r.comp);
  console.log(JSON.stringify({ name, comp: r.comp, tier: r.tier, oneSided: r.oneSided, cap: r.cap, capped: r.capped, words: r.words, split: g.split, splitReal: g.splitReal, weak: g.weak }));
}
