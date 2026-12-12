// CR-OUTCOMES-P1: the only file writer of the outcomes job (src/ never writes a file). It refuses any path outside <root>/weekly/.
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve, sep } from 'node:path';
import { runJob, type JobOptions } from '../src/outcomes/job.js';
import { WEEK_RE } from '../src/outcomes/schema.js';

/** The only writer. The folder is the checkout of the outcomes branch; the file lands in <root>/weekly/ or the call throws. */
export function writeWeekly(root: string, name: string, text: string): string {
  if (!/^\d{4}-\d{2}-\d{2}\.(md|jsonl)$/.test(name) || !WEEK_RE.test(name.slice(0, 10))) throw new Error('refused: not a weekly file name');
  const dir = resolve(root, 'weekly');
  const file = resolve(dir, name);
  if (!file.startsWith(dir + sep)) throw new Error('refused: path outside weekly/');
  mkdirSync(dir, { recursive: true });
  writeFileSync(file, text);
  return file;
}


/** Runs the job; only when every row passed the schema are the two files written. */
export async function runAndWrite(o: JobOptions): Promise<string[]> {
  const { say, files } = await runJob(o);
  for (const f of files) writeWeekly(o.outDir, f.name, f.text);
  return say;
}
