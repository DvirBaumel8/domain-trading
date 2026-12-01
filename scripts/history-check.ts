// npm run history-check -- a.com b.com
// CR-139: the pre-filter's history chain (same throttle, retries and source breakers) on up to 25 names, for the evening's real passers.
// Prints one JSON line per name. Writes no file and touches no branch.
import { normalizeDomain } from '../src/domain-name.js';
import { createHistory, historyCheck } from '../src/prefilter/history.js';

const domains = process.argv.slice(2).map((d) => normalizeDomain(d));
await historyCheck(domains, createHistory(Date.now, (ms) => new Promise((r) => setTimeout(r, ms)), fetch), (line) => console.log(line));
