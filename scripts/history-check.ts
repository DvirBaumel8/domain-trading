// npm run history-check -- a.com b.com
// The prefilter's archive check (same source chain, throttle, retries and breakers) on the names given, at most 25: one JSON line a name. Writes no file and touches no branch.
import { createHistory, historyLines } from '../src/prefilter/history.js';

const names = process.argv.slice(2);
for (const line of await historyLines(names, createHistory(Date.now, (ms) => new Promise((r) => setTimeout(r, ms)), fetch))) console.log(line);
