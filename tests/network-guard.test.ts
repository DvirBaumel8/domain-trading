import { createServer } from 'node:http';
import type { AddressInfo } from 'node:net';
import { expect, it } from 'vitest';

// The setup (tests/setup/network.ts) must stop every request nobody mocked: an update of msw may rename the option without an error at run time.
it('no request leaves a test, a "common asset" one included', async () => {
  let reached = 0;
  const server = createServer((_, res) => { reached++; res.end('x'); }).listen(0, '127.0.0.1');
  await new Promise((done) => server.once('listening', done));
  const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  for (const path of ['/', '/list.csv', '/dns.json']) await expect(fetch(base + path)).rejects.toThrow();
  server.close();
  expect(reached).toBe(0);
});
