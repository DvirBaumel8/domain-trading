// analyze(facts) turns the plain facts from collectPageFacts into the 21 rows, the summary and the disclaimer.
// No DOM, no network. A check that could not run is "unknown", never "pass".

import { BOTS } from './bots.js';
import { parseLines, evaluate } from './robots.js';
import { isBusinessType } from './schema-types.js';
import * as M from './messages.js';

const R = (id, group, name, status, text, fix) => {
  const row = { id, group, name, status, text };
  if (fix && (status === 'warn' || status === 'fail')) row.fix = fix;
  return row;
};

function pageReason(page) {
  if (page.state === 'timeout') return M.REASONS.timeout;
  if (page.state === 'truncated') return M.REASONS.big;
  if (page.state === 'login') return M.REASONS.login;
  return M.REASONS.blocked;
}

// ---------------------------------------------------------------- group 1
function crawlerRows(facts) {
  const rb = facts.robots;
  const parsed = rb.state === 'ok' ? parseLines(rb.lines) : null;
  return BOTS.map((bot) => {
    const id = 'crawler-' + bot.token.toLowerCase();
    const mk = (status, text, fix) => R(id, 'crawlers', bot.token, status, text, fix);
    if (rb.state === 'error' || rb.state === 'timeout') return mk('unknown', M.CRAWLER.unknown(M.REASONS[rb.reason] || M.REASONS.blocked));
    if (rb.state === 'unreachable') return mk('warn', M.CRAWLER.unreachable(rb.status), M.CRAWLER.unreachableFix);
    let allowed = true;
    let pageRule = null;
    let siteRule = null;
    let wildcard = false;
    if (parsed) {
      const onPage = evaluate(parsed, bot.token, facts.path);
      if (!onPage.allowed) {
        allowed = false;
        const onSite = evaluate(parsed, bot.token, '/');
        if (!onSite.allowed) {
          siteRule = onSite.rule;
          wildcard = onSite.groupKind === 'wildcard';
        } else {
          pageRule = onPage.rule;
        }
      }
    }
    const missing = rb.state === 'missing';
    if (allowed) {
      if (bot.cls === 'training') return mk('pass', M.CRAWLER.passTraining(bot.token));
      return mk('pass', M.CRAWLER.passRead(bot.token, missing));
    }
    if (bot.cls === 'training') return mk('info', M.CRAWLER.infoTraining);
    if (bot.cls === 'user') return mk('warn', M.CRAWLER.warnUser(bot.token, bot.effect), M.CRAWLER.warnUserFix(bot.token));
    if (siteRule) {
      return mk(
        'fail',
        M.CRAWLER.failSite(bot.token, M.CRAWLER.ruleText(siteRule.pattern, wildcard), bot.effect),
        M.CRAWLER.failSiteFix(bot.token, wildcard),
      );
    }
    return mk('warn', M.CRAWLER.warnPage(bot.token, `${pageRule.type === 'allow' ? 'Allow' : 'Disallow'}: ${pageRule.pattern}`), M.CRAWLER.warnPageFix);
  });
}

// ---------------------------------------------------------------- group 2
const META_AGENTS = ['robots', 'googlebot', 'bingbot', 'applebot'];
const VALUE_DIRECTIVES = ['max-snippet', 'max-image-preview', 'max-video-preview', 'unavailable_after'];

function headerEntries(values) {
  const out = [];
  for (const value of values) {
    let agent = null;
    for (const part of value.split(',')) {
      let rest = part.trim();
      const m = /^([a-z0-9_-]+)\s*:\s*(.*)$/i.exec(rest);
      if (m && !VALUE_DIRECTIVES.includes(m[1].toLowerCase())) {
        agent = m[1].toLowerCase();
        rest = m[2];
      }
      if (rest) out.push({ source: M.META.sourceHeader, agent, directive: rest.toLowerCase().replace(/\s+/g, '') });
    }
  }
  return out;
}

function metaRobotsRow(facts) {
  const id = 'meta-robots';
  const name = M.CHECK_NAMES[id];
  if (facts.page.state !== 'ok' || !facts.raw) return R(id, 'page', name, 'unknown', M.META.unknownHtml(pageReason(facts.page)));
  const entries = [];
  for (const m of facts.raw.metaRobots) {
    for (const d of m.content.split(',')) {
      const directive = d.trim().toLowerCase().replace(/\s+/g, '');
      if (directive) entries.push({ source: M.META.sourceMeta, agent: m.name, directive });
    }
  }
  entries.push(...headerEntries(facts.headers.xRobots));
  let fail = null;
  let warn = null;
  for (const e of entries) {
    if (e.agent !== null && !META_AGENTS.includes(e.agent)) continue;
    const bot = e.agent && e.agent !== 'robots' ? e.agent : '';
    if (e.directive === 'noindex' || e.directive === 'none') {
      if (e.agent === 'applebot') warn = warn || { ...e, bot };
      else fail = fail || { ...e, bot };
    } else if (e.directive === 'nosnippet' || e.directive === 'max-snippet:0') {
      warn = warn || { ...e, bot };
    }
  }
  if (fail) {
    const row = R(id, 'page', name, 'fail', M.META.failText(fail.directive, fail.bot, fail.source), M.META.failFix(fail.directive, fail.source));
    row.hint = M.META.hint;
    return row;
  }
  if (warn) {
    const row = R(id, 'page', name, 'warn', M.META.warnText(warn.directive, warn.bot, warn.source), M.META.warnFix(warn.directive));
    row.hint = M.META.hint;
    return row;
  }
  if (!facts.headers.ok) return R(id, 'page', name, 'unknown', M.META.unknownHeaders(M.REASONS.blocked));
  return R(id, 'page', name, 'pass', M.META.pass);
}

function jsTextRow(facts) {
  const id = 'js-text';
  const name = M.CHECK_NAMES[id];
  if (facts.page.state !== 'ok' || !facts.raw) return R(id, 'page', name, 'unknown', M.JS_TEXT.unknown(pageReason(facts.page)));
  const r = facts.raw.words;
  const d = facts.rendered.words;
  if (d < 20) return R(id, 'page', name, 'warn', M.JS_TEXT.little(d), M.JS_TEXT.littleFix);
  const ratio = r / d;
  if (ratio >= 0.8) return R(id, 'page', name, 'pass', M.JS_TEXT.pass(r, d));
  if (r >= 50 && ratio >= 0.4) return R(id, 'page', name, 'warn', M.JS_TEXT.partial(r, d), M.JS_TEXT.fix);
  if (d >= 100) return R(id, 'page', name, 'fail', M.JS_TEXT.fail(Math.max(d - r, 0), d), M.JS_TEXT.fix);
  return R(id, 'page', name, 'warn', M.JS_TEXT.partial(r, d), M.JS_TEXT.fix);
}

function unknownHtmlRow(id, facts) {
  return R(id, 'page', M.CHECK_NAMES[id], 'unknown', M.HTML_UNKNOWN(pageReason(facts.page)));
}

function titleRow(facts) {
  const id = 'title';
  const name = M.CHECK_NAMES[id];
  if (facts.page.state !== 'ok' || !facts.raw) return unknownHtmlRow(id, facts);
  if (facts.raw.title) return R(id, 'page', name, 'pass', M.TITLE.pass(facts.raw.title));
  if (facts.rendered.title) return R(id, 'page', name, 'warn', M.TITLE.jsOnly, M.TITLE.jsOnlyFix);
  return R(id, 'page', name, 'warn', M.TITLE.none, M.TITLE.noneFix);
}

function descriptionRow(facts) {
  const id = 'meta-description';
  const name = M.CHECK_NAMES[id];
  if (facts.page.state !== 'ok' || !facts.raw) return unknownHtmlRow(id, facts);
  if (facts.raw.descriptionLength > 0) return R(id, 'page', name, 'pass', M.DESCRIPTION.pass(facts.raw.descriptionLength));
  if (facts.rendered.descriptionLength > 0) return R(id, 'page', name, 'warn', M.DESCRIPTION.jsOnly, M.DESCRIPTION.jsOnlyFix);
  return R(id, 'page', name, 'warn', M.DESCRIPTION.none, M.DESCRIPTION.noneFix);
}

function canonicalRow(facts) {
  const id = 'canonical';
  const name = M.CHECK_NAMES[id];
  if (facts.page.state !== 'ok' || !facts.raw) return unknownHtmlRow(id, facts);
  const list = facts.raw.canonicals;
  if (!list.length) {
    if (facts.rendered.canonicals.length) return R(id, 'page', name, 'warn', M.CANONICAL.jsOnly, M.CANONICAL.jsOnlyFix);
    return R(id, 'page', name, 'warn', M.CANONICAL.none, M.CANONICAL.noneFix(facts.url));
  }
  const distinct = new Set(list.map((c) => c.key));
  if (distinct.size > 1) return R(id, 'page', name, 'warn', M.CANONICAL.several(distinct.size), M.CANONICAL.severalFix);
  if (list[0].same) return R(id, 'page', name, 'pass', M.CANONICAL.pass);
  return R(id, 'page', name, 'warn', M.CANONICAL.other(list[0].href), M.CANONICAL.otherFix);
}

function bestBusiness(jsonld) {
  let best = null;
  for (const n of jsonld.nodes) {
    const type = n.types.find(isBusinessType);
    if (!type) continue;
    const have = [n.name, n.address, n.telephone].filter(Boolean).length;
    if (!best || have > best.have) best = { type, have, n };
  }
  return best;
}

function structuredRow(facts) {
  const id = 'structured-data';
  const name = M.CHECK_NAMES[id];
  if (facts.page.state !== 'ok' || !facts.raw) return unknownHtmlRow(id, facts);
  const best = bestBusiness(facts.raw.jsonld);
  if (best) {
    const missing = [];
    if (!best.n.name) missing.push('name');
    if (!best.n.address) missing.push('address');
    if (!best.n.telephone) missing.push('phone');
    if (!missing.length) return R(id, 'page', name, 'pass', M.STRUCTURED.pass(best.type));
    const list = missing.join(', ');
    return R(id, 'page', name, 'warn', M.STRUCTURED.partial(best.type, list), M.STRUCTURED.partialFix(list));
  }
  if (facts.raw.jsonld.invalid > 0) return R(id, 'page', name, 'warn', M.STRUCTURED.invalid, M.STRUCTURED.invalidFix);
  if (facts.raw.jsonld.nodes.length) {
    return R(id, 'page', name, 'warn', M.STRUCTURED.other(facts.raw.jsonld.nodes[0].types[0]), M.STRUCTURED.otherFix);
  }
  if (bestBusiness(facts.rendered.jsonld)) return R(id, 'page', name, 'warn', M.STRUCTURED.jsOnly, M.STRUCTURED.jsOnlyFix);
  return R(id, 'page', name, 'warn', M.STRUCTURED.none, M.STRUCTURED.noneFix);
}

function httpsRow(facts) {
  const id = 'https';
  const name = M.CHECK_NAMES[id];
  if (facts.protocol === 'https:') return R(id, 'page', name, 'pass', M.HTTPS.pass);
  return R(id, 'page', name, 'warn', M.HTTPS.warn, M.HTTPS.warnFix);
}

// ---------------------------------------------------------------- group 3
function sitemapRow(facts) {
  const id = 'sitemap';
  const name = M.CHECK_NAMES[id];
  const { tried, crossHosts } = facts.sitemap;
  const valid = tried.find((t) => t.state === 'valid');
  if (valid) return R(id, 'files', name, 'pass', M.SITEMAP.pass(valid.url));
  const listedBad = tried.find((t) => t.listed && t.state === 'invalid');
  if (listedBad) return R(id, 'files', name, 'warn', M.SITEMAP.invalid(listedBad.url, listedBad.status), M.SITEMAP.invalidFix);
  const failed = tried.find((t) => t.state === 'error' || t.state === 'timeout');
  if (failed) {
    return R(id, 'files', name, 'unknown', M.SITEMAP.unknown(failed.state === 'timeout' ? M.REASONS.timeout : failed.reason === 'redirect' ? M.REASONS.redirect : M.REASONS.blocked));
  }
  const rb = facts.robots.state;
  if (rb === 'error' || rb === 'timeout') return R(id, 'files', name, 'unknown', M.SITEMAP.unknown(M.SITEMAP.robotsUnreadable));
  if (crossHosts.length) return R(id, 'files', name, 'unknown', M.SITEMAP.crossOrigin(crossHosts[0]));
  return R(id, 'files', name, 'warn', M.SITEMAP.none, M.SITEMAP.noneFix);
}

function llmsRow(facts) {
  const id = 'llms-txt';
  const name = M.CHECK_NAMES[id];
  const l = facts.llms;
  if (l.state === 'found') return R(id, 'files', name, 'info', M.LLMS.found);
  if (l.state === 'missing') return R(id, 'files', name, 'info', M.LLMS.missing);
  const reason = l.reason === 'server' ? M.LLMS.server(l.status) : M.REASONS[l.reason] || M.REASONS.blocked;
  return R(id, 'files', name, 'unknown', M.LLMS.unknown(reason));
}

// ---------------------------------------------------------------- summary
export function summarize(rows) {
  const n = (s) => rows.filter((r) => r.status === s).length;
  const fail = n('fail');
  const warn = n('warn');
  const unknown = n('unknown');
  if (fail) return M.SUMMARY.fail(fail, warn, unknown);
  if (warn) return M.SUMMARY.warnOnly(warn, unknown);
  if (unknown) return M.SUMMARY.unknownOnly(unknown);
  return M.SUMMARY.none;
}

/**
 * @param {object} facts result of collectPageFacts
 * @returns {{canCheck:boolean, summary?:string, disclaimer?:string, groups?:{id:string,title:string,rows:object[]}[], rows?:object[]}}
 */
export function analyze(facts) {
  if (!facts || facts.failed || !facts.page || !facts.rendered) return { canCheck: false };
  const rows = [
    ...crawlerRows(facts),
    metaRobotsRow(facts),
    jsTextRow(facts),
    titleRow(facts),
    descriptionRow(facts),
    canonicalRow(facts),
    structuredRow(facts),
    httpsRow(facts),
    sitemapRow(facts),
    llmsRow(facts),
  ];
  const groups = ['crawlers', 'page', 'files'].map((id) => ({
    id,
    title: M.GROUP_TITLES[id],
    rows: rows.filter((r) => r.group === id),
  }));
  return { canCheck: true, summary: summarize(rows), disclaimer: M.DISCLAIMER, groups, rows };
}
