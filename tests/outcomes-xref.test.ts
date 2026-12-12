// CR-OUTCOMES-P1 D6: the ?ref=x-<id> helper.
import { describe, expect, it } from 'vitest';
import { tagLink } from '../src/outcomes/xref.js';

describe('xref', () => {
  it('tags allowed hosts', () => {
    expect(tagLink('1234567890', 'https://check.answertrackerai.com/')).toBe('https://check.answertrackerai.com/?ref=x-1234567890');
    expect(tagLink('12345', 'https://answertrackerai.com/for/dentists?a=1')).toBe('https://answertrackerai.com/for/dentists?a=1&ref=x-12345');
  });
  it('replaces an existing ref', () => {
    expect(tagLink('12345', 'https://answertrackerai.com/?ref=other')).toBe('https://answertrackerai.com/?ref=x-12345');
  });
  it('refuses other hosts, look-alikes, http, userinfo and ports', () => {
    for (const u of ['https://example.com/', 'https://answertrackerai.com.evil.com/', 'http://answertrackerai.com/', 'https://a@answertrackerai.com/', 'https://answertrackerai.com:8443/', 'nope']) expect(() => tagLink('12345', u)).toThrow();
  });
  it('refuses a bad id and never emits x-test or x-deploy', () => {
    for (const id of ['1234', 'x-12345', 'test', 'deploy', '12345a', '1'.repeat(26), '']) expect(() => tagLink(id, 'https://answertrackerai.com/')).toThrow();
  });
});
