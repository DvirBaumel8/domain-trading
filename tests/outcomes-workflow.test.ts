// CR-OUTCOMES-P1: the staged workflow (read as text), isolation from the service, no AI, no secret, no write outside.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { mswServer } from './setup/network.js';
import { runAndWrite } from '../scripts/outcomes-write.js';

const wf = readFileSync('ci/outcomes-weekly.yml', 'utf8');
const walk = (d: string): string[] => readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(join(d, e.name)) : [join(d, e.name)]));
const tree = (d: string): string => { const h = createHash('sha256'); for (const f of walk(d).sort()) h.update(f).update(readFileSync(f)); return h.digest('hex'); };

describe('staged workflow', () => {
  it('cron at a fixed minute outside 23:45-01:00 UTC, dispatch, concurrency without cancel', () => {
    expect(wf).toMatch(/- cron: '40 6 \* \* 1'/);
    expect(wf).toContain('workflow_dispatch:');
    expect(wf).toMatch(/concurrency:\s*\n\s+group: outcomes-weekly\s*\n\s+cancel-in-progress: false/);
  });
  it('permissions are limited, no package.json change: npm ci then npx tsx', () => {
    expect(wf).toMatch(/permissions:\s*\n\s+contents: write/);
    expect(wf.indexOf('- run: npm ci')).toBeGreaterThan(0);
    expect(wf.indexOf('npx tsx scripts/outcomes-weekly.ts')).toBeGreaterThan(wf.indexOf('- run: npm ci'));
  });
  it('pushes HEAD:outcomes from the worktree, touches weekly/ only, never main, never docs/requests', () => {
    const pushes = wf.match(/push -q [^\n]*/g) ?? [];
    expect(pushes).toHaveLength(1);
    expect(pushes[0]).toContain('HEAD:outcomes');
    expect(wf).toContain('git add weekly\n');
    expect(wf).not.toMatch(/git add (-A|\.)/);
    expect(wf).not.toMatch(/HEAD:(refs\/heads\/)?(main|shadow-log)/);
    expect(wf).not.toContain('docs/requests/outcomes/x'); // the CSVs are read from the checkout, never staged
    expect(wf).not.toMatch(/x\/(posts|manual)\.csv/);
  });
  it('secrets only as ${{ secrets.NAME }} in env, never in a run line', () => {
    for (const m of wf.matchAll(/secrets\.[A-Z_]+/g)) expect(['secrets.AVC_STATS_TOKEN', 'secrets.AVC_STATS_URL', 'secrets.X_BEARER_TOKEN']).toContain(m[0]);
    for (const l of wf.split('\n').filter((x) => x.includes('${{ secrets.'))) expect(l).toMatch(/^\s+[A-Z_]+: \$\{\{ secrets\.[A-Z_]+ \}\}$/);
    expect(wf).not.toMatch(/echo[^\n]*(AVC_STATS|X_BEARER|secrets\.)/);
  });
});

describe('isolation', () => {
  it('nothing in the service imports src/outcomes', () => {
    for (const f of ['src/main.ts', 'src/app.ts', ...walk('src/http')]) expect(readFileSync(f, 'utf8')).not.toMatch(/outcomes/);
    for (const f of walk('src').filter((x) => !x.startsWith('src/outcomes'))) expect(readFileSync(f, 'utf8')).not.toMatch(/from '[^']*outcomes\//);
  });
  it('no model provider name in src/outcomes or the job script', () => {
    const files = [...walk('src/outcomes'), 'scripts/outcomes-weekly.ts', 'scripts/outcomes-write.ts', 'scripts/xref.ts'];
    for (const f of files) expect(readFileSync(f, 'utf8')).not.toMatch(/openai|anthropic|gemini|claude|gpt-|mistral|cohere|llama/i);
  });
});

describe('the whole job against fixtures', () => {
  const TOKENS = { AVC_STATS_URL: 'https://stats.example', AVC_STATS_TOKEN: 'fake-stats-token-AAAA1111', X_BEARER_TOKEN: 'fake-x-bearer-BBBB2222' };
  it('writes weekly/ only, leaks no secret, leaves the repo trees byte-identical', async () => {
    const before = ['data', 'ai-visibility-check', '.github'].map((d) => tree(d));
    const status = execFileSync('git', ['status', '--porcelain']).toString();
    const out = mkdtempSync(join(tmpdir(), 'out-'));
    const shadow = mkdtempSync(join(tmpdir(), 'sh-'));
    mkdirSync(join(shadow, 'shadow')); mkdirSync(join(shadow, 'closes'));
    const s: string[] = [], c: string[] = [];
    for (let i = 0; i < 35; i++) {
      const b = { domain: `n${i}.com`, source: 'auction', logged_at: '2026-12-08T10:00:00Z' };
      s.push(JSON.stringify({ ...b, score: i, rank: 35 - i }));
      c.push(JSON.stringify({ ...b, last_price_cents: 1000 + i * 10, final: true }));
    }
    writeFileSync(join(shadow, 'shadow/2026-12-08.jsonl'), s.join('\n'));
    writeFileSync(join(shadow, 'closes/2026-12-08.jsonl'), c.join('\n'));
    mswServer.use(
      http.get('https://stats.example/api/stats', () => HttpResponse.json(JSON.parse(readFileSync('tests/fixtures/outcomes/stats.json', 'utf8')))),
      http.get('https://api.x.com/2/tweets', () => new HttpResponse(null, { status: 401 })),
    );
    const logs: string[] = [];
    const root = mkdtempSync(join(tmpdir(), 'root-'));
    mkdirSync(join(root, 'docs/requests/outcomes'), { recursive: true });
    for (const f of ['x-posts.csv', 'x-manual.csv']) writeFileSync(join(root, 'docs/requests/outcomes', f), readFileSync(`tests/fixtures/outcomes/${f}`));
    logs.push(...(await runAndWrite({ env: TOKENS, outDir: out, shadowDir: shadow, repoRoot: root, now: Date.parse('2026-12-14T06:40:00Z') })));
    const files = walk(out).map((f) => f.slice(out.length + 1)).sort();
    expect(files).toEqual(['weekly/2026-12-07.jsonl', 'weekly/2026-12-07.md']);
    const all = [...logs, ...files.map((f) => readFileSync(join(out, f), 'utf8'))].join('\n');
    for (const t of Object.values(TOKENS)) expect(all).not.toContain(t);
    expect(all).not.toContain('email-k3m9x2q7ab');
    expect(all).toContain('x_source manual');
    expect(readFileSync(join(out, 'weekly/2026-12-07.md'), 'utf8')).toMatch(/rank correlation/);
    expect(['data', 'ai-visibility-check', '.github'].map((d) => tree(d))).toEqual(before);
    expect(execFileSync('git', ['status', '--porcelain']).toString()).toBe(status);
    expect(existsSync('weekly')).toBe(false);
    expect(statSync(out).isDirectory()).toBe(true);
  });
});
