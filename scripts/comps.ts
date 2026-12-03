// npm run comps -- --sales <path.csv> name1 name2 ...
// CR-143: the tiered comp for each name, one JSON line each. Prints no bid and no price math; writes no file.
import { readFileSync } from 'node:fs';
import { parseSales, tieredComp } from '../src/prefilter/comps-tiers.js';

const args = process.argv.slice(2);
const i = args.indexOf('--sales');
const path = i >= 0 ? args[i + 1] : undefined;
if (!path) {
  console.error('usage: npm run comps -- --sales <path.csv> name1 name2 ...');
  process.exit(2);
}
const names = args.filter((_, j) => j !== i && j !== i + 1).map((n) => n.trim().toLowerCase().replace(/\.com$/, ''));
const sales = parseSales(readFileSync(path, 'utf8'));
for (const name of names) {
  const { comp, tier, oneSided, words } = tieredComp(name, sales);
  console.log(JSON.stringify({ name, comp, tier, oneSided, words }));
}
