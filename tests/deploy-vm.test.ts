// deploy-vm.yml (Dvir, 23 Dec 2026: auto-deploy on push to main): deploy/vm/dom-deploy.sh against a real local git origin and fake
// docker, curl and ssh on PATH. Nothing leaves the machine; no network, no real container.
import { spawnSync } from 'node:child_process';
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { beforeEach, describe, expect, it } from 'vitest';

const SCRIPT = resolve('deploy/vm/dom-deploy.sh');
const CLIENT = resolve('deploy/vm/deploy-client.sh');
let root: string;
let fake: string;
let origin: string;
const sh = (cmd: string, cwd = origin) => spawnSync('bash', ['-c', cmd], { cwd, encoding: 'utf8' }).stdout.trim();

function commit(path: string, text: string): string {
  mkdirSync(join(origin, path, '..'), { recursive: true });
  writeFileSync(join(origin, path), text);
  sh(`git add -A && git -c user.name=t -c user.email=t@t commit -qm '${path}' && git rev-parse HEAD`);
  return sh('git rev-parse HEAD');
}
function bin(name: string, body: string) {
  writeFileSync(join(fake, 'bin', name), `#!/usr/bin/env bash\n${body}\n`);
  chmodSync(join(fake, 'bin', name), 0o755);
}
function deploy(args: string[], env: Record<string, string> = {}) {
  const r = spawnSync('bash', [SCRIPT, ...args], {
    encoding: 'utf8',
    env: { PATH: process.env.PATH!, HOME: root, FAKE: fake, DOM_DEPLOY_TEST_PATH: join(fake, 'bin'), DOM_DEPLOY_CONF: join(fake, 'conf'), ...env },
  });
  return { code: r.status, out: `${r.stdout}${r.stderr}` };
}
const calls = () => (existsSync(join(fake, 'calls')) ? readFileSync(join(fake, 'calls'), 'utf8') : '');
const put = (name: string, text: string) => writeFileSync(join(fake, name), text);

beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), 'dom-deploy-'));
  fake = join(root, 'fake');
  origin = join(root, 'origin');
  mkdirSync(join(fake, 'bin'), { recursive: true });
  mkdirSync(origin);
  sh('git init -q -b main');
  // host-version-check as the VM would run it from the deployed sha: here it reports what the fake containers hold.
  commit('ops/host-version-check.sh', 'echo "avc: git_sha=$(cat $FAKE/avc_live 2>/dev/null)"\necho "ghl-app: app=ghl-app version=1 sha=$(cat $FAKE/ghl_live 2>/dev/null)"\n');
  commit('src/a.ts', 'one');
  commit('ai-visibility-check/x.py', 'one');
  commit('letters/app.py', 'one');
  sh(`git clone -q ${origin} ${root}/src && git clone -q ${origin} ${root}/avc/repo && git clone -q ${origin} ${root}/ghl/repo`, root);
  writeFileSync(join(fake, 'conf'), [
    `SRC=${root}/src`, `LOG=${root}/log`, `LOCK=${root}/lock`, 'VERIFY_TRIES=2', 'VERIFY_WAIT=0',
    `API_DIR=${root}/api`, `LETTERS_DIR=${root}/letters`, 'LETTERS_URL=http://letters', `AVC_DIR=${root}/avc`, `GHL_REPO=${root}/ghl/repo`, `GHL_UP=${fake}/bin/up-sqlite`,
    'AVC_SERVICE=avc', 'AVC_IMAGE=avc', 'AVC_CONTAINER=avc-avc-1', 'GHL_IMAGE=ghl-app', '',
  ].join('\n'));
  mkdirSync(join(root, 'api'));
  mkdirSync(join(root, 'letters'));
  // docker: records each call; images in $FAKE/images; api container image in $FAKE/api_image; "bad" = the new container reports a wrong commit.
  bin('docker', `echo "docker $*" >> $FAKE/calls
case "$1 $2" in
  "inspect -f") case "$4" in letters-*) f=letters_image ;; *) f=api_image ;; esac; cat $FAKE/$f 2>/dev/null || exit 1 ;;
  "image inspect") grep -qx "$3" $FAKE/images 2>/dev/null; exit $? ;;
  "build -f") [ -e $FAKE/fail_build ] && exit 1; for a in "$@"; do [ "$prev" = -t ] && echo "$a" >> $FAKE/images; prev=$a; done ;;
  "tag "*) echo "$3" >> $FAKE/images ;;
  "compose -p") if [ "$3" = letters ]; then echo "letters:$LETTERS_SHA" > $FAKE/letters_image; h=$LETTERS_SHA; [ -e $FAKE/bad ] && [ "$h" != "$(cat $FAKE/good_sha 2>/dev/null)" ] && h=0000000; echo "$h" > $FAKE/letters_live; exit 0; fi
     echo "domain-api:$DOMAIN_API_SHA" > $FAKE/api_image
     if [ -e $FAKE/bad ] && [ "$DOMAIN_API_SHA" != "$(cat $FAKE/good_sha 2>/dev/null)" ]; then echo 0000000 > $FAKE/api_live; else echo "$DOMAIN_API_SHA" > $FAKE/api_live; fi ;;
  "compose up") h=$(git -C ${root}/avc/repo rev-parse HEAD); [ -e $FAKE/bad ] && [ "$h" != "$(cat $FAKE/good_sha)" ] && h=0000000; echo "\${h:0:8}" > $FAKE/avc_live ;;
  "compose build") [ -e $FAKE/fail_build ] && exit 1; echo avc:local >> $FAKE/images ;;
esac
exit 0`);
  // up-sqlite.sh as installed on the VM: checks out the sha in the GHL repo; "start" makes the container report it.
  bin('up-sqlite', `echo "up-sqlite $*" >> $FAKE/calls; git -C ${root}/ghl/repo fetch -q origin main && git -C ${root}/ghl/repo checkout -q --detach "$1" || exit 1
[ "$2" = start ] || exit 0; h=$1; [ -e $FAKE/bad ] && [ "$h" != "$(cat $FAKE/good_sha)" ] && h=0000000; echo "$h" > $FAKE/ghl_live`);
  bin('curl', 'f=api_live; case "$*" in *//letters/health*) f=letters_live ;; esac; echo "{\\"status\\":\\"ok\\",\\"commit\\":\\"$(cat $FAKE/$f 2>/dev/null)\\"}"');
});

describe('dom-deploy.sh: arguments', () => {
  it('refuses anything but api|avc|ghl|letters and a 40-hex sha, also over SSH', () => {
    const sha = 'a'.repeat(40);
    for (const args of [[], ['web', sha], ['api', 'abc1234'], ['api', sha.toUpperCase()], ['api', sha, 'x'], ['api', `${sha};id`]]) {
      expect(deploy(args).code).toBe(2);
    }
    for (const cmd of [`api ${sha} rm`, `api ${sha};reboot`, 'bash -i', `api $(id)`]) {
      expect(deploy([], { SSH_ORIGINAL_COMMAND: cmd }).code).toBe(2);
    }
    expect(calls()).toBe('');
  });
  it('refuses a commit that is not on main, and an unknown key in the settings file', () => {
    sh('git checkout -qb side && echo x > side && git add -A && git -c user.name=t -c user.email=t@t commit -qm side && git checkout -q main');
    const side = sh('git rev-parse side');
    const r = deploy(['api', side]);
    expect(r.code).toBe(1);
    expect(r.out).toMatch(/is not (on main|a known commit)/);
    writeFileSync(join(fake, 'conf'), 'EVIL=1\n');
    expect(deploy(['api', sh('git rev-parse main')]).code).toBe(2);
  });
});

describe('dom-deploy.sh: api', () => {
  it('builds the sha, starts it, checks the live commit; then skips a push that does not touch its paths', () => {
    const live = sh('git rev-parse HEAD~1');
    put('api_image', `domain-api:${live}\n`);
    put('images', `domain-api:${live}\n`);
    const sha = commit('src/a.ts', 'two');
    const r = deploy(['api', sha]);
    expect(r.out).toContain(`dom-deploy api: deploying ${sha} (live ${live})`);
    expect(r.out).toContain(`dom-deploy api: deployed ${sha}`);
    expect(r.code).toBe(0);
    expect(calls()).toContain(`docker build -f deploy/domain-api/Dockerfile --build-arg RENDER_GIT_COMMIT=${sha} -t domain-api:${sha} .`);
    expect(readFileSync(join(root, 'api/repo/src/a.ts'), 'utf8')).toBe('two');
    const docs = commit('docs/x.md', 'only docs');
    const s = deploy(['api', docs]);
    expect(s.code).toBe(0);
    expect(s.out).toContain(`skipped: no change in its paths from ${sha} to ${docs}`);
    expect(deploy(['api', sha]).out).toContain('already live');
  });
  it('a wrong live commit after start rolls back to the previous image and goes red', () => {
    const live = sh('git rev-parse HEAD');
    put('api_image', `domain-api:${live}\n`);
    put('images', `domain-api:${live}\n`);
    put('bad', '');
    put('good_sha', live);
    const sha = commit('data/state.json', '{}');
    const r = deploy(['api', sha]);
    expect(r.code).toBe(1);
    expect(r.out).toContain(`live commit is 0000000, expected ${sha}`);
    expect(r.out).toContain(`rolled back to ${live}`);
    expect(readFileSync(join(fake, 'api_image'), 'utf8').trim()).toBe(`domain-api:${live}`);
  });
  it('a failed build changes nothing that runs and goes red', () => {
    const live = sh('git rev-parse HEAD');
    put('api_image', `domain-api:${live}\n`);
    put('images', `domain-api:${live}\n`);
    put('fail_build', '');
    const r = deploy(['api', commit('src/a.ts', 'three')]);
    expect(r.code).toBe(1);
    expect(r.out).toContain('build or start failed');
    expect(calls()).not.toMatch(/compose -p domain-api .* up -d[\s\S]*compose -p domain-api .* up -d[\s\S]*compose/);
  });
});

describe('dom-deploy.sh: letters', () => {
  it('the first deploy builds and starts it; an api change does not touch it; a wrong live commit rolls back', () => {
    const first = sh('git rev-parse HEAD');
    const r = deploy(['letters', first]);
    expect(r.out).toContain(`dom-deploy letters: deployed ${first}`);
    expect(r.code).toBe(0);
    expect(calls()).toContain(`docker build -f letters/Dockerfile --build-arg GIT_SHA=${first} -t letters:${first} .`);
    expect(calls()).toContain(`docker compose -p letters -f ${root}/letters/repo/letters/deploy/compose.yml up -d`);
    expect(calls()).not.toContain('domain-api');
    expect(deploy(['letters', commit('src/a.ts', 'two')]).out).toContain('skipped: no change in its paths');
    put('bad', '');
    put('good_sha', first);
    const bad = deploy(['letters', commit('letters/app.py', 'two')]);
    expect(bad.code).toBe(1);
    expect(bad.out).toContain(`rolled back to ${first}`);
  });
});

describe('dom-deploy.sh: avc', () => {
  it('needs its settings; builds with GIT_SHA, starts only its service, keeps the old image as dom-prev, checks git_sha', () => {
    writeFileSync(join(fake, 'conf'), readFileSync(join(fake, 'conf'), 'utf8').replace('AVC_SERVICE=avc\n', ''));
    expect(deploy(['avc', sh('git rev-parse HEAD')]).out).toContain('AVC_SERVICE, AVC_IMAGE and AVC_CONTAINER must be set');
    writeFileSync(join(fake, 'conf'), `${readFileSync(join(fake, 'conf'), 'utf8')}AVC_SERVICE=avc\n`);
    put('images', 'avc:local\n');
    mkdirSync(join(origin, 'ai-visibility-check/deploy/vm'), { recursive: true });
    const sha = commit('ai-visibility-check/deploy/vm/Dockerfile', 'FROM x');
    const r = deploy(['avc', sha]);
    expect(r.out).toContain(`dom-deploy avc: deployed ${sha}`);
    expect(r.code).toBe(0);
    expect(calls()).toContain('docker tag avc:local avc:dom-prev');
    expect(calls()).not.toContain('avc:latest');
    expect(calls()).toContain(`docker compose build --build-arg GIT_SHA=${sha.slice(0, 8)} avc`);
    expect(calls()).toContain('docker compose up -d --no-deps --no-build avc');
    expect(readFileSync(join(root, 'avc/Dockerfile'), 'utf8')).toBe('FROM x');
  });
  it('a wrong git_sha rolls back: dom-prev is tagged avc:local again (never avc:latest) and the previous checkout restarts', () => {
    const live = sh('git rev-parse HEAD');
    put('images', 'avc:local\n');
    put('bad', '');
    put('good_sha', live);
    mkdirSync(join(origin, 'ai-visibility-check/deploy/vm'), { recursive: true });
    const sha = commit('ai-visibility-check/deploy/vm/Dockerfile', 'FROM y');
    const r = deploy(['avc', sha]);
    expect(r.code).toBe(1);
    expect(calls()).toContain('docker tag avc:dom-prev avc:local');
    expect(calls()).not.toContain('avc:latest');
    expect(r.out).toContain(`rolled back to ${live}`);
    expect(sh(`git -C ${root}/avc/repo rev-parse HEAD`)).toBe(live);
  });
});

describe('dom-deploy.sh: live image tags (CR 24 Dec 2026: AVC runs as avc:local, GHL App 1 as ghl-app:latest)', () => {
  const dockerfile = () => {
    mkdirSync(join(origin, 'ai-visibility-check/deploy/vm'), { recursive: true });
    return commit('ai-visibility-check/deploy/vm/Dockerfile', `FROM ${Math.random()}`);
  };
  it('the example settings pin avc + local and ghl-app + latest', () => {
    const ex = readFileSync('deploy/vm/dom-deploy.conf.example', 'utf8');
    expect(ex).toMatch(/^AVC_IMAGE=avc$/m);
    expect(ex).toMatch(/^AVC_IMAGE_TAG=local$/m);
    expect(ex).toMatch(/^GHL_IMAGE=ghl-app$/m);
    expect(ex).toMatch(/^GHL_IMAGE_TAG=latest$/m);
  });
  it('avc: no live image under the set tag (only avc:latest) = nothing built, red, a clear message', () => {
    put('images', 'avc:latest\n');
    const r = deploy(['avc', dockerfile()]);
    expect(r.code).toBe(1);
    expect(r.out).toContain('no image avc:local to keep for a rollback');
    expect(calls()).not.toContain('compose build');
  });
  it('avc: AVC_IMAGE_TAG in the settings file is used for backup and rollback', () => {
    writeFileSync(join(fake, 'conf'), `${readFileSync(join(fake, 'conf'), 'utf8')}AVC_IMAGE_TAG=v2\n`);
    const live = sh('git rev-parse HEAD');
    put('images', 'avc:v2\n');
    put('bad', '');
    put('good_sha', live);
    const r = deploy(['avc', dockerfile()]);
    expect(r.code).toBe(1);
    expect(calls()).toContain('docker tag avc:v2 avc:dom-prev');
    expect(calls()).toContain('docker tag avc:dom-prev avc:v2');
    expect(r.out).toContain(`rolled back to ${live}`);
  });
  it('ghl: keeps ghl-app:latest as dom-prev, builds and starts through up-sqlite', () => {
    put('images', 'ghl-app:latest\n');
    put('ghl_live', sh('git rev-parse HEAD'));
    const sha = commit('ghl-app/app.py', 'two');
    const r = deploy(['ghl', sha]);
    expect(r.out).toContain(`dom-deploy ghl: deployed ${sha}`);
    expect(r.code).toBe(0);
    expect(calls()).toContain('docker tag ghl-app:latest ghl-app:dom-prev');
    expect(calls()).toContain(`up-sqlite ${sha} build`);
    expect(calls()).toContain(`up-sqlite ${sha} start`);
  });
  it('ghl: a wrong live sha rolls back: dom-prev is tagged ghl-app:latest again and the previous sha restarts', () => {
    const live = sh('git rev-parse HEAD');
    put('images', 'ghl-app:latest\n');
    put('bad', '');
    put('good_sha', live);
    const sha = commit('ghl-app/app.py', 'three');
    const r = deploy(['ghl', sha]);
    expect(r.code).toBe(1);
    expect(calls()).toContain('docker tag ghl-app:dom-prev ghl-app:latest');
    expect(calls()).toContain(`up-sqlite ${live} start`);
    expect(r.out).toContain(`rolled back to ${live}`);
  });
});

describe('deploy-client.sh (the Actions side)', () => {
  const run = (env: Record<string, string>, args = ['api', 'b'.repeat(40)]) => {
    const summary = join(root, 'summary');
    const r = spawnSync('bash', [CLIENT, ...args], { encoding: 'utf8', env: { PATH: `${join(fake, 'bin')}:${process.env.PATH}`, FAKE: fake, RUNNER_TEMP: root, GITHUB_STEP_SUMMARY: summary, ...env } });
    return { code: r.status, out: `${r.stdout}${r.stderr}`, summary: existsSync(summary) ? readFileSync(summary, 'utf8') : '' };
  };
  const SECRETS = { VM_DEPLOY_SSH_KEY: 'KEYMATERIAL-NOT-REAL', VM_DEPLOY_HOST: 'deploy@vm.example', VM_DEPLOY_KNOWN_HOSTS: 'vm.example ssh-ed25519 AAAA' };

  it('no secret set: "deploy not configured, skipped", exit 0, no ssh', () => {
    bin('ssh', 'echo "ssh $*" >> $FAKE/calls');
    for (const env of [{}, { ...SECRETS, VM_DEPLOY_HOST: '' }, { ...SECRETS, VM_DEPLOY_KNOWN_HOSTS: '' }]) {
      const r = run(env);
      expect(r.code).toBe(0);
      expect(r.summary).toContain('deploy not configured, skipped');
    }
    expect(calls()).toBe('');
  });
  it('with the secrets: one ssh with a pinned host key and only "<product> <sha>" as the command; the key is never printed and is deleted', () => {
    bin('ssh', 'echo "ssh $*" >> $FAKE/calls; for a in "$@"; do case "$a" in -i) k=1;; *) [ -n "$k" ] && cp "$a" $FAKE/keycopy; k=;; esac; done; echo "dom-deploy api: deployed x"');
    const r = run(SECRETS);
    expect(r.code).toBe(0);
    expect(calls()).toMatch(/-o StrictHostKeyChecking=yes -o UserKnownHostsFile=\S+known_hosts .* deploy@vm\.example api b{40}$/m);
    expect(readFileSync(join(fake, 'keycopy'), 'utf8')).toBe('KEYMATERIAL-NOT-REAL\n');
    expect(`${r.out}${r.summary}`).not.toContain('KEYMATERIAL');
    expect(r.summary).toContain('dom-deploy api: deployed x');
    expect(spawnSync('bash', ['-c', `ls ${root} | grep -c '^vm\\.'`], { encoding: 'utf8' }).stdout.trim()).toBe('0');
  });
  it('a red deploy on the VM is a red step', () => {
    bin('ssh', 'echo "dom-deploy api: FAILED: x"; exit 1');
    expect(run(SECRETS).code).toBe(1);
  });
  it('bad product, sha or host shape is refused', () => {
    expect(run(SECRETS, ['web', 'b'.repeat(40)]).code).toBe(2);
    expect(run(SECRETS, ['api', 'abc']).code).toBe(2);
    expect(run({ ...SECRETS, VM_DEPLOY_HOST: 'vm.example -oProxyCommand=x' }).code).toBe(2);
  });
});

describe('deploy-vm.yml', () => {
  const wf = readFileSync('.github/workflows/deploy-vm.yml', 'utf8');
  it('runs after the four test workflows on main only, never on a pull request, in the oracle-vm environment, one at a time', () => {
    expect(wf).toContain('workflows: [ci, avc-tests, ghl-app-tests, letters-tests]');
    expect(wf).not.toMatch(/^\s*pull_request/m);
    expect(wf).toContain("github.event.workflow_run.conclusion == 'success'");
    expect(wf).toContain("github.event.workflow_run.event == 'push'");
    expect(wf).toContain('github.event.workflow_run.head_repository.full_name == github.repository');
    expect(wf).toContain('environment: oracle-vm');
    expect(wf).toMatch(/cancel-in-progress: false/);
    expect(wf).toMatch(/permissions:\s+contents: read/);
  });
});
