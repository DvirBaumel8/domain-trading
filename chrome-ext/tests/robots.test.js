import { describe, it, expect } from 'vitest';
import { parseRobots, evaluate, MAX_ROBOTS_BYTES } from '../src/robots.js';
import { loadRobots } from './helpers.js';

const ev = (text, token, path = '/') => evaluate(parseRobots(text), token, path);

describe('robots parser (RFC 9309)', () => {
  it('7: empty, whitespace-only and group-less files allow everything', () => {
    for (const text of ['', '  \n\t\n', 'Sitemap: https://example.test/s.xml\n']) {
      expect(ev(text, 'GPTBot')).toEqual({ allowed: true, rule: null, groupKind: 'none' });
    }
  });

  it('8: wildcard Disallow / blocks a bot', () => {
    expect(ev('User-agent: *\nDisallow: /', 'GPTBot')).toEqual({
      allowed: false,
      rule: { type: 'disallow', pattern: '/' },
      groupKind: 'wildcard',
    });
  });

  it('9: a specific group beats the wildcard, both ways', () => {
    const a = 'User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nAllow: /';
    expect(ev(a, 'GPTBot').allowed).toBe(false);
    expect(ev(a, 'GPTBot').groupKind).toBe('specific');
    expect(ev(a, 'CCBot').allowed).toBe(true);
    const b = 'User-agent: *\nDisallow: /\n\nUser-agent: OAI-SearchBot\nAllow: /';
    expect(ev(b, 'OAI-SearchBot').allowed).toBe(true);
    expect(ev(b, 'GPTBot').allowed).toBe(false);
  });

  it('10: a specific group with an empty Disallow replaces the wildcard', () => {
    const r = ev('User-agent: *\nDisallow: /\n\nUser-agent: GPTBot\nDisallow:', 'GPTBot');
    expect(r).toEqual({ allowed: true, rule: null, groupKind: 'specific' });
  });

  it('11: several user-agent lines share the rules', () => {
    const t = 'User-agent: GPTBot\nUser-agent: CCBot\nDisallow: /';
    expect(ev(t, 'GPTBot').allowed).toBe(false);
    expect(ev(t, 'CCBot').allowed).toBe(false);
    expect(ev(t, 'ClaudeBot').allowed).toBe(true);
  });

  it('12: the same token in two groups is combined', () => {
    const t = 'User-agent: GPTBot\nDisallow: /a\n\nUser-agent: GPTBot\nDisallow: /b';
    expect(ev(t, 'GPTBot', '/a').allowed).toBe(false);
    expect(ev(t, 'GPTBot', '/b').allowed).toBe(false);
    expect(ev(t, 'GPTBot', '/c').allowed).toBe(true);
  });

  it('13: tokens and keys are case-insensitive', () => {
    expect(ev('user-agent: gptbot\nDISALLOW: /', 'GPTBot').allowed).toBe(false);
    expect(ev('USER-AGENT: GPTBOT\ndisallow: /', 'gptbot').allowed).toBe(false);
  });

  it('14: precedence by longest pattern, Allow wins a tie', () => {
    const t = 'User-agent: *\nDisallow: /\nAllow: /public/';
    expect(ev(t, 'X', '/public/x').allowed).toBe(true);
    expect(ev(t, 'X', '/private').allowed).toBe(false);
    expect(ev('User-agent: *\nAllow: /p\nDisallow: /p', 'X', '/p').allowed).toBe(true);
    expect(ev('User-agent: *\nDisallow: /p\nAllow: /p', 'X', '/p').allowed).toBe(true);
    const w = 'User-agent: *\nAllow: /a*\nDisallow: /abc';
    expect(ev(w, 'X', '/abc')).toEqual({ allowed: false, rule: { type: 'disallow', pattern: '/abc' }, groupKind: 'wildcard' });
  });

  it('15: wildcards, end anchor and prefix matching', () => {
    const pdf = 'User-agent: *\nDisallow: /*.pdf$';
    expect(ev(pdf, 'X', '/a/b.pdf').allowed).toBe(false);
    expect(ev(pdf, 'X', '/a/b.pdf?x=1').allowed).toBe(true);
    const q = 'User-agent: *\nDisallow: /*?';
    expect(ev(q, 'X', '/p?x=1').allowed).toBe(false);
    expect(ev(q, 'X', '/p').allowed).toBe(true);
    const mid = 'User-agent: *\nDisallow: /a$b';
    expect(ev(mid, 'X', '/a$b').allowed).toBe(false);
    expect(ev(mid, 'X', '/a').allowed).toBe(true);
    expect(ev('User-agent: *\nDisallow: /private', 'X', '/private-area').allowed).toBe(false);
  });

  it('16: comments, spaces, CRLF, CR-only and a BOM', () => {
    expect(ev('User-agent : GPTBot # note\n  Disallow :  /x  # more', 'GPTBot', '/x').allowed).toBe(false);
    expect(ev('User-agent: GPTBot\r\nDisallow: /\r\n', 'GPTBot').allowed).toBe(false);
    expect(ev('User-agent: GPTBot\rDisallow: /\r', 'GPTBot').allowed).toBe(false);
    expect(ev('﻿User-agent: GPTBot\nDisallow: /', 'GPTBot').allowed).toBe(false);
  });

  it('17: rules before a user-agent are ignored; unknown keys keep the group open; sitemaps are collected', () => {
    expect(ev('Disallow: /\nUser-agent: GPTBot\nAllow: /', 'GPTBot').allowed).toBe(true);
    expect(ev('Disallow: /', 'GPTBot')).toEqual({ allowed: true, rule: null, groupKind: 'none' });
    const t = 'Sitemap: https://a.test/1.xml\nUser-agent: GPTBot\nCrawl-delay: 5\nHost: x\nUser-agent: CCBot\nSitemap: https://a.test/2.xml\nDisallow: /';
    expect(ev(t, 'GPTBot').allowed).toBe(false);
    expect(ev(t, 'CCBot').allowed).toBe(false);
    expect(parseRobots(t).sitemaps).toEqual(['https://a.test/1.xml', 'https://a.test/2.xml']);
  });

  it('18: only the first 512,000 bytes are parsed', () => {
    const pad = '# ' + 'x'.repeat(98) + '\n';
    const head = 'User-agent: *\nDisallow: /early\n';
    const filler = pad.repeat(Math.ceil((MAX_ROBOTS_BYTES - head.length) / pad.length) + 5);
    const text = head + filler + 'Disallow: /late\n';
    expect(new TextEncoder().encode(text).length).toBeGreaterThan(MAX_ROBOTS_BYTES);
    expect(ev(text, 'X', '/early').allowed).toBe(false);
    expect(ev(text, 'X', '/late').allowed).toBe(true);
    const under = head + 'Disallow: /late\n';
    expect(ev(under, 'X', '/late').allowed).toBe(false);
  });

  it('fixture files behave as described', () => {
    const g = parseRobots(loadRobots('robots-gotchas.txt'));
    expect(evaluate(g, 'GPTBot', '/a').allowed).toBe(false);
    expect(evaluate(g, 'GPTBot', '/b').allowed).toBe(false);
    expect(evaluate(g, 'CCBot', '/a').allowed).toBe(false);
    expect(evaluate(g, 'CCBot', '/b').allowed).toBe(true);
    expect(evaluate(g, 'Bingbot', '/public/x').allowed).toBe(true);
    expect(evaluate(g, 'Bingbot', '/x').allowed).toBe(false);
  });
});
