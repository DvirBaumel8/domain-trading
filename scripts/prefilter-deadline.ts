// npm run prefilter-deadline -- <folder of the shadow log>
// The step after the push in .github/workflows/prefilter.yml: exits 1 when the day's files are ready, it is past 16:00 UTC and runs/<today>.json is missing.
import { appendFileSync, existsSync } from 'node:fs';
import { deadlineCheck } from '../src/prefilter/deadline.js';
import { dayReady } from '../src/prefilter/peek.js';

const BASE = 'https://inventory.auctions.godaddy.com';
const FILES = ['auctions_ending_tomorrow', 'auctions_ending_today', 'closeout_listings'] as const;

const out = process.argv[2];
if (!out || !existsSync(out)) throw new Error('usage: npm run prefilter-deadline -- <existing folder of the shadow log>');
const r = await deadlineCheck(out, Date.now(), async (day) => (await dayReady(fetch, BASE, FILES, day)).ready);
console.log(`deadline check: ${r.message}`);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `deadline check: ${r.code ? 'RED, ' : ''}${r.message}\n`);
process.exit(r.code);
