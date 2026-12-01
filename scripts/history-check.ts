// npm run history-check -- a.com b.com
// The prefilter's site-history chain (CR-139) on the names given, for the passers the shortlist did not reach.
// Prints one JSON line per name. Writes no file and touches no branch.
import { fileURLToPath } from 'node:url';
import { normalizeDomain } from '../src/domain-name.js';
import { createHistory, type HistoryFn } from '../src/prefilter/history.js';

export const MAX_NAMES = 25;

export async function historyCheck(args: readonly string[], history: HistoryFn, write: (line: string) => void): Promise<void> {
  if (args.length === 0 || args.length > MAX_NAMES) throw new Error(`usage: npm run history-check -- <1 to ${MAX_NAMES} .com names>`);
  const names = args.map((a) => normalizeDomain(a)); // a bad name fails before any network
  for (const domain of names) write(JSON.stringify({ domain, ...(await history(domain)) }));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  await historyCheck(process.argv.slice(2), createHistory(Date.now, (ms) => new Promise((r) => setTimeout(r, ms))), (l) => console.log(l));
}
