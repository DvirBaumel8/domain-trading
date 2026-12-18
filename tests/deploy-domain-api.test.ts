// CR-migrate-domain-trading-api-render-to-oracle-2026-12-18: the VM container files, read as text (the container smoke runs by hand, see deploy/domain-api/README.md).
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';

const dir = 'deploy/domain-api';
const dockerfile = readFileSync(`${dir}/Dockerfile`, 'utf8');
const ignore = readFileSync(`${dir}/Dockerfile.dockerignore`, 'utf8');
const compose = readFileSync(`${dir}/compose.yml`, 'utf8');
const caddy = readFileSync(`${dir}/Caddyfile.snippet`, 'utf8');

describe('deploy/domain-api', () => {
  it('Dockerfile: Node 26, production deps only, non-root, health check on /health/ping, commit from a build arg', () => {
    expect(dockerfile.match(/^FROM node:26-slim/gm)).toHaveLength(2);
    expect(dockerfile).toContain('npm prune --omit=dev');
    expect(dockerfile).toMatch(/^USER node$/m);
    expect(dockerfile).toMatch(/^HEALTHCHECK [\s\S]*\/health\/ping/m);
    expect(dockerfile).toMatch(/^ARG RENDER_GIT_COMMIT$/m);
    for (const p of ['dist', 'data', 'shared']) expect(dockerfile).toContain(`./${p}`);
  });
  it('the build context is an allow-list: no .env, no .git, no other product', () => {
    expect(ignore.split('\n')).toContain('*');
    const allowed = ignore.split('\n').filter((l) => l.startsWith('!'));
    expect(allowed.sort()).toEqual(['!data/', '!package-lock.json', '!package.json', '!shared/', '!src/', '!tsconfig.build.json', '!tsconfig.json']);
  });
  it('compose: own project, restart unless-stopped, memory limit, loopback port only, keys from the env file outside git, network web', () => {
    expect(compose).toMatch(/^name: domain-api$/m);
    expect(compose).toContain('restart: unless-stopped');
    expect(compose).toContain('mem_limit: 512m');
    expect(compose).toContain('"127.0.0.1:8094:3000"');
    expect(compose).toContain('env_file: /opt/domain-api/domain-api.env');
    expect(compose.replace(/^#.*\n/gm, '')).not.toMatch(/\/opt\/avc/);
    expect(compose).toMatch(/web:\n {4}external: true/);
  });
  it('no key value in any file: names only', () => {
    for (const f of [dockerfile, compose, caddy]) expect(f).not.toMatch(/(KEY|SECRET|PAT)\s*[=:]\s*\S/);
  });
  it('Caddy: one new block for the sslip.io host to domain-api:3000', () => {
    expect(caddy).toContain('domain-trading-api.92.4.213.108.sslip.io {');
    expect(caddy).toContain('reverse_proxy domain-api:3000');
    expect(caddy.match(/^\S.*\{$/gm)).toHaveLength(1);
  });
});
