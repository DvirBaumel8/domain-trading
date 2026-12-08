// robots.txt parser and evaluator, RFC 9309.
// collect.js carries a small copy of tokenize() (it must be self-contained); tests/collect.test.js checks they agree.

export const MAX_ROBOTS_BYTES = 512000;

/** Cut text to the first MAX_ROBOTS_BYTES bytes; a cut line is dropped whole. */
export function limitBytes(text) {
  const bytes = new TextEncoder().encode(text);
  if (bytes.length <= MAX_ROBOTS_BYTES) return text;
  let cut = new TextDecoder().decode(bytes.subarray(0, MAX_ROBOTS_BYTES));
  const nl = Math.max(cut.lastIndexOf('\n'), cut.lastIndexOf('\r'));
  cut = nl >= 0 ? cut.slice(0, nl) : '';
  return cut;
}

/** @returns {[string,string][]} [lower-case key, value] for every "key: value" line */
export function tokenize(text) {
  const out = [];
  const src = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  for (const raw of src.split(/\r\n|\r|\n/)) {
    const hash = raw.indexOf('#');
    const line = hash >= 0 ? raw.slice(0, hash) : raw;
    const i = line.indexOf(':');
    if (i < 0) continue;
    out.push([line.slice(0, i).trim().toLowerCase(), line.slice(i + 1).trim()]);
  }
  return out;
}

/** @param {[string,string][]} lines */
export function parseLines(lines) {
  const groups = [];
  const sitemaps = [];
  let current = null;
  let open = false; // the current group may still take user-agent lines
  for (const [key, value] of lines) {
    if (key === 'user-agent') {
      if (!current || !open) {
        current = { agents: [], rules: [] };
        groups.push(current);
        open = true;
      }
      current.agents.push(value.toLowerCase());
    } else if (key === 'allow' || key === 'disallow') {
      open = false;
      if (current) current.rules.push({ type: key, pattern: value });
    } else if (key === 'sitemap') {
      if (value) sitemaps.push(value);
    }
  }
  return { groups, sitemaps };
}

export function parseRobots(text) {
  return parseLines(tokenize(limitBytes(text)));
}

function escapeRe(s) {
  return s.replace(/[.+?^${}()|[\]\\]/g, '\\$&');
}

function matches(pattern, path) {
  let p = pattern;
  let anchored = false;
  if (p.endsWith('$')) {
    anchored = true;
    p = p.slice(0, -1);
  }
  const re = new RegExp('^' + p.split('*').map(escapeRe).join('.*') + (anchored ? '$' : ''), 's');
  return re.test(path);
}

/**
 * @param {{groups:{agents:string[],rules:{type:string,pattern:string}[]}[]}} parsed
 * @param {string} token crawler token
 * @param {string} pathWithQuery
 * @returns {{allowed:boolean, rule:{type:string,pattern:string}|null, groupKind:'specific'|'wildcard'|'none'}}
 */
export function evaluate(parsed, token, pathWithQuery) {
  const t = token.toLowerCase();
  let groups = parsed.groups.filter((g) => g.agents.includes(t));
  let groupKind = 'specific';
  if (!groups.length) {
    groups = parsed.groups.filter((g) => g.agents.includes('*'));
    groupKind = 'wildcard';
  }
  if (!groups.length) return { allowed: true, rule: null, groupKind: 'none' };
  let best = null;
  for (const g of groups) {
    for (const r of g.rules) {
      if (!r.pattern) continue; // empty Disallow allows all, empty Allow is ignored
      if (!matches(r.pattern, pathWithQuery)) continue;
      if (!best || r.pattern.length > best.pattern.length || (r.pattern.length === best.pattern.length && r.type === 'allow' && best.type !== 'allow')) {
        best = r;
      }
    }
  }
  if (!best) return { allowed: true, rule: null, groupKind };
  return { allowed: best.type === 'allow', rule: { type: best.type, pattern: best.pattern }, groupKind };
}
