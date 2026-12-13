/**
 * render.yaml buildFilter.paths is an allow-list of the domain API paths,
 * so docs-only, Apify-only, AVC-only and other-app commits do not redeploy DOM.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const ROOT = join(import.meta.dirname, '..', '..');

function buildPaths(): string[] {
  const lines = readFileSync(join(ROOT, 'render.yaml'), 'utf8').split('\n');
  const start = lines.findIndex((l) => /^\s*buildFilter:\s*$/.test(l));
  if (start < 0) return [];
  const out: string[] = [];
  for (const l of lines.slice(start + 2)) {
    const m = /^\s*-\s+(\S+)\s*$/.exec(l);
    if (!m) break;
    out.push(m[1]!);
  }
  return out;
}

describe('contract: render.yaml buildFilter', () => {
  it('lists the API paths and nothing from the other apps or docs', () => {
    const paths = buildPaths();
    for (const p of ['src/**', 'tests/**', 'data/**', 'package.json', 'package-lock.json']) {
      expect(paths).toContain(p);
    }
    for (const p of paths) expect(p).not.toMatch(/^(docs|ai-visibility-check|apify-actors|chrome-ext)\b/);
  });
});
