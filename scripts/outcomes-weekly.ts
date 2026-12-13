// npx tsx scripts/outcomes-weekly.ts <outcomes checkout folder> [shadow-log checkout folder]
// CR-OUTCOMES-P1: the weekly outcomes report. Writes weekly/<Monday>.md and .jsonl in the first folder; never uses git (the workflow pushes).
import { existsSync } from 'node:fs';
import { runAndWrite } from './outcomes-write.js';

const [out, shadow] = process.argv.slice(2);
if (!out || !existsSync(out)) { console.error('usage: outcomes-weekly <existing outcomes folder> [shadow-log folder]'); process.exit(1); }
const secrets = ['AVC_STATS_TOKEN', 'AVC_STATS_URL', 'X_BEARER_TOKEN'].map((k) => process.env[k]).filter((v): v is string => !!v && v.length > 3);
try {
  for (const line of await runAndWrite({ env: process.env, outDir: out, shadowDir: shadow })) console.log(line);
} catch (e) {
  let m = e instanceof Error ? e.message : 'failed';
  for (const s of secrets) m = m.split(s).join('***');
  console.error(m);
  process.exit(1);
}
