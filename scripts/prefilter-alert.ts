// npm run prefilter-alert -- <folder of the shadow log>
// .github/workflows/prefilter-alert.yml, dispatched at 17:30 UTC (after the file normally lands) by Gavriel's box routine: exits 1 when runs/<today UTC>.json is missing.
import { appendFileSync, existsSync } from 'node:fs';
import { missingDayAlert } from '../src/prefilter/deadline.js';

const folder = process.argv[2];
if (!folder || !existsSync(folder)) throw new Error('usage: npm run prefilter-alert -- <existing folder of the shadow log>');
const r = missingDayAlert(folder, Date.now());
console.log(`prefilter alert: ${r.message}`);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `prefilter alert: ${r.code ? 'RED, ' : 'green, '}${r.message}\n`);
process.exit(r.code);
