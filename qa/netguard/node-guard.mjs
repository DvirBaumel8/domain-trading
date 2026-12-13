// QA network guard for the Node domain API. Load with: NODE_OPTIONS="--import /abs/path/qa/netguard/node-guard.mjs"
// Loopback is allowed. Hosts listed in hosts.txt are rewritten to http://127.0.0.1:$QA_FAKE_PORT/__via/<host>/<path>
// (the fake server reads the vendor from that prefix). Everything else is REFUSED. Every decision goes to $QA_STATE/net.log.
// Covers global fetch (undici) and http/https request(); raw net.connect is also checked.
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import http from 'node:http';
import https from 'node:https';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const FAKE_HOST = process.env.QA_FAKE_HOST || '127.0.0.1';
const FAKE_PORT = Number(process.env.QA_FAKE_PORT || 0);
const STATE = process.env.QA_STATE || '';
const SERVICE = process.env.QA_SERVICE || 'node';
const exact = new Set(), suffix = [];
for (const line of fs.readFileSync(process.env.QA_NETGUARD_HOSTS || path.join(here, 'hosts.txt'), 'utf8').split('\n')) {
  const l = line.split('#')[0].trim().toLowerCase();
  if (!l) continue;
  if (l.startsWith('*.')) suffix.push(l.slice(1)); else exact.add(l);
}
const redirectable = (h) => exact.has(h) || suffix.some((s) => h.endsWith(s));
const loopback = (h) => h === 'localhost' || h === '::1' || h === '[::1]' || /^127\./.test(h);
const log = (host, port, action) => {
  if (!STATE) return;
  try { fs.appendFileSync(path.join(STATE, 'net.log'), JSON.stringify({ t: Date.now() / 1000, service: SERVICE, pid: process.pid, host, port, action }) + '\n'); } catch {}
};
const refuse = (host, port) => {
  log(host, port, 'refused');
  const e = new Error(`QA netguard refused ${host}:${port}: only loopback and fake-server hosts are allowed`);
  e.code = 'QA_GUARD_REFUSED';
  return e;
};

const realFetch = globalThis.fetch;
globalThis.fetch = (input, init) => {
  const req = input instanceof Request ? input : null;
  const u = new URL(req ? req.url : String(input));
  const host = u.hostname.toLowerCase();
  if (loopback(host)) return realFetch(input, init);
  if (redirectable(host)) {
    log(host, u.port || (u.protocol === 'https:' ? 443 : 80), 'redirected');
    const to = `http://${FAKE_HOST}:${FAKE_PORT}/__via/${host}${u.pathname}${u.search}`;
    return realFetch(req ? new Request(to, req) : to, init);
  }
  return Promise.reject(refuse(host, u.port || 443));
};

function wrapRequest(mod, scheme) {
  const real = mod.request;
  const wrapped = function (...args) {
    let opts = args[0];
    let host, port;
    if (typeof opts === 'string' || opts instanceof URL) { const u = new URL(String(opts)); host = u.hostname; port = u.port; }
    else { host = opts.hostname || (opts.host || '').split(':')[0] || 'localhost'; port = opts.port; }
    host = host.toLowerCase();
    if (loopback(host)) return real.apply(this, args);
    if (redirectable(host)) {
      log(host, port || 443, 'redirected');
      const o = typeof opts === 'object' && !(opts instanceof URL) ? opts : {};
      const p = (o.path || (opts instanceof URL || typeof opts === 'string' ? new URL(String(opts)).pathname + new URL(String(opts)).search : '/'));
      return http.request({ ...o, protocol: 'http:', hostname: FAKE_HOST, host: FAKE_HOST, port: FAKE_PORT, path: `/__via/${host}${p}`, agent: undefined },
                          ...(typeof args[1] === 'function' ? [args[1]] : []));
    }
    throw refuse(host, port || 443);
  };
  mod.request = wrapped;
  mod.get = function (...a) { const r = wrapped.apply(this, a); r.end(); return r; };
}
wrapRequest(https, 'https');
wrapRequest(http, 'http');

const realConnect = net.Socket.prototype.connect;
net.Socket.prototype.connect = function (...args) {
  const o = args[0];
  const host = ((o && typeof o === 'object' ? o.host : args[1]) || 'localhost').toString().toLowerCase();
  const port = o && typeof o === 'object' ? o.port : args[0];
  if (o && typeof o === 'object' && o.path) return realConnect.apply(this, args);    // unix socket
  if (!loopback(host)) {
    const err = refuse(host, port);
    process.nextTick(() => this.destroy(err));
    return this;
  }
  return realConnect.apply(this, args);
};
