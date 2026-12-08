// Every sentence the popup shows (except the bot sentences in bots.js). Tests compare these strings verbatim.

export const STATUS_WORDS = {
  pass: 'Pass',
  warn: 'Worth fixing',
  fail: 'Problem',
  unknown: "Couldn't check",
  info: 'Info',
};

export const STATUS_ICONS = { pass: '✓', warn: '!', fail: '✕', unknown: '?', info: 'i' };

export const GROUP_TITLES = {
  crawlers: 'AI crawlers (robots.txt)',
  page: 'This page',
  files: 'Files',
};

export const DISCLAIMER =
  'This is a technical check of what a crawler can read. It does not show whether ChatGPT, Gemini or Claude mention your business.';

export const DENIED =
  "This page can't be checked. Chrome does not let extensions read browser pages, the Web Store or local files. Open the website you want to check and click the icon again.";

export const CTA_TEXT = 'See if ChatGPT, Gemini and Claude actually mention your business';
export const SAMPLE_TEXT = 'See a sample report';
export const ABOUT_TEXT = 'How these checks work';

export const REASONS = {
  blocked: 'the request was blocked',
  timeout: 'it took longer than 8 seconds',
  redirect: 'it redirected to another site',
  big: 'the page is larger than 3 MiB',
  login: 'the page needs a login or redirected',
};

export const SUMMARY = {
  none: 'No problems found in these checks.',
  unknownOnly: (u) => `No problems found in the checks that could run. ${couldNot(u)}.`,
  warnOnly: (w, u) => `No blockers found. ${w} ${w === 1 ? 'thing' : 'things'} worth fixing.` + (u ? ` ${couldNot(u)}.` : ''),
  fail: (n, w, u) =>
    `${n} ${n === 1 ? 'problem' : 'problems'} to fix first` +
    (w ? `, ${w} more worth fixing` : '') +
    '.' +
    (u ? ` ${couldNot(u)}.` : ''),
};

function couldNot(u) {
  return `${u} could not be checked`;
}

const FIX = 'How to fix:';
export { FIX };

// ---- group 1: crawlers
export const CRAWLER = {
  passRead: (bot, missing) =>
    `Allowed. ${bot} can read this page` + (missing ? ' (no robots.txt found, so nothing is blocked).' : '.'),
  passTraining: (bot) => `Allowed. ${bot} may use this page for training. Block it only if you want that.`,
  failSite: (bot, rule, effect) => `Blocked. Your robots.txt tells ${bot} not to read your site${rule}. ${effect}`,
  failSiteFix: (bot, wildcard) =>
    `Remove the \`Disallow: /\` that applies to ${bot}${wildcard ? ' (it comes from the `*` group)' : ''}, or add a group \`User-agent: ${bot}\` with \`Allow: /\`.`,
  warnPage: (bot, pattern) => `This page is blocked for ${bot} by the rule \`${pattern}\`.`,
  warnPageFix: 'Remove or narrow that rule if you want this page used.',
  warnUser: (bot, effect) => `Blocked. ${bot} fetches a page when a person asks about it. ${effect}`,
  warnUserFix: (bot) => `Allow ${bot} in robots.txt if you want people to be able to ask about your site.`,
  infoTraining:
    'Blocked. Your site is excluded from training for this crawler. That is a valid choice, and it does not stop the search or answer bots, which are listed separately.',
  unreachable: (status) =>
    `robots.txt returned a server error (${status}). Crawlers that follow the standard treat that as 'everything blocked' until it recovers.`,
  unreachableFix: 'Make /robots.txt answer 200 or 404.',
  unknown: (reason) => `Couldn't read robots.txt (${reason}).`,
  ruleText: (pattern, wildcard) => ` by \`Disallow: ${pattern}\`` + (wildcard ? ' (the `*` group)' : ''),
};

// ---- group 2: this page
export const META = {
  failText: (directive, bot, source) => `This page tells search engines not to index it: ${directive}${bot ? ` for ${bot}` : ''} in the ${source}.`,
  failFix: (directive, source) => `Remove ${directive} from the ${source}. A page that is not indexed is not shown in Google or Bing results.`,
  warnText: (directive, bot, source) => `Snippets are limited: ${directive} is set${bot ? ` for ${bot}` : ''} in the ${source}.`,
  warnFix: (directive) => `Remove ${directive} if you want search and answer engines to quote this page.`,
  pass: 'No noindex or nosnippet rule found in the meta tags or the response headers.',
  unknownHtml: (reason) => `Couldn't read the page's HTML (${reason}).`,
  unknownHeaders: (reason) => `Couldn't read the response headers (${reason}). The meta tags show no noindex or nosnippet.`,
  hint: 'If robots.txt blocks the page, crawlers never see these tags.',
  sourceMeta: 'meta tag',
  sourceHeader: 'X-Robots-Tag header',
};

export const JS_TEXT = {
  unknown: (reason) => `Couldn't compare the page's HTML with the finished page (${reason}).`,
  little: (d) => `This page has very little text (${d} words), so there is little for any crawler to read.`,
  littleFix: 'Add the text a customer looks for: what you do, where, and how to contact you.',
  pass: (r, d) => `${r} of ${d} words are already in the page's HTML, so crawlers that don't run JavaScript can read it.`,
  partial: (r, d) => `Only ${r} of ${d} words are in the page's HTML. The rest appears after JavaScript runs.`,
  fail: (missing, d) =>
    `Most of this page's text (${missing} of ${d} words) only appears after JavaScript runs. Several AI crawlers have been observed not running JavaScript.`,
  fix: 'Put the main content in the HTML the server sends (server-side rendering or pre-rendering).',
};

export const HTML_UNKNOWN = (reason) => `Couldn't read the page's HTML (${reason}).`;

export const TITLE = {
  pass: (t) => `Title: “${t}”.`,
  jsOnly: 'The title is only added by JavaScript.',
  jsOnlyFix: 'Put the <title> in the HTML the server sends.',
  none: 'No title found.',
  noneFix: 'Add a <title> that says what the page is and who you are.',
};

export const DESCRIPTION = {
  pass: (n) => `Meta description found (${n} characters).`,
  none: 'No meta description. Search and answer engines will write their own snippet.',
  noneFix: 'Add a short description of the page; Google may use it as the snippet.',
  jsOnly: 'The meta description is only added by JavaScript.',
  jsOnlyFix: 'Put the meta description in the HTML the server sends.',
};

export const CANONICAL = {
  pass: 'The canonical address is this page.',
  none: 'No canonical tag.',
  noneFix: (page) => `Add \`<link rel="canonical" href="${page}">\`.`,
  other: (href) => `The canonical tag points to a different address: ${href}.`,
  otherFix: "If that is not intended, change it to this page's address.",
  several: (n) => `${n} different canonical tags.`,
  severalFix: 'Keep one canonical tag.',
  jsOnly: 'The canonical tag is only added by JavaScript.',
  jsOnlyFix: 'Put the canonical tag in the HTML the server sends.',
};

export const STRUCTURED = {
  pass: (type) => `Found ${type} markup with name, address and phone.`,
  partial: (type, missing) => `Found ${type} markup, but missing: ${missing}.`,
  partialFix: (missing) => `Add ${missing} to the JSON-LD.`,
  none: 'No Organization or LocalBusiness JSON-LD found.',
  noneFix: 'Add JSON-LD with your business name, address and phone.',
  invalid: 'A JSON-LD block could not be read (invalid JSON).',
  invalidFix: 'Fix the JSON, then check again.',
  other: (type) => `Found schema type ${type}, which this check does not count as Organization or LocalBusiness.`,
  otherFix: 'If this is a business, add Organization or LocalBusiness markup.',
  jsOnly: 'The business markup is only added by JavaScript.',
  jsOnlyFix: 'Put the JSON-LD in the HTML the server sends.',
};

export const HTTPS = {
  pass: 'This page uses HTTPS.',
  warn: 'This page uses plain HTTP.',
  warnFix: 'Serve the site over HTTPS and redirect HTTP to it.',
};

// ---- group 3: files
export const SITEMAP = {
  pass: (url) => `Sitemap found: ${url}.`,
  none: 'No sitemap found at /sitemap.xml or in robots.txt.',
  noneFix: 'Add a sitemap.xml and list it in robots.txt with a `Sitemap:` line.',
  invalid: (url, status) => `${url} is listed but did not return a valid sitemap (status ${status}).`,
  invalidFix: 'Make it return a sitemap in XML.',
  unknown: (reason) => `Couldn't check the sitemap (${reason}).`,
  crossOrigin: (host) => `The sitemap is listed at another site (${host}) and was not checked.`,
  robotsUnreadable: 'robots.txt could not be read, so a listed sitemap could not be found',
};

export const LLMS = {
  found:
    'llms.txt found. This file is not a known ranking factor: Google says it is not needed for its AI features, and the OpenAI, Anthropic and Perplexity pages we checked do not say they use it.',
  missing: 'No llms.txt. That is fine: it is optional and not a known ranking factor.',
  unknown: (reason) => `Couldn't check llms.txt (${reason}).`,
  server: (status) => `the server returned an error (${status})`,
};

export const CHECK_NAMES = {
  'meta-robots': 'Indexing rules (meta robots and X-Robots-Tag)',
  'js-text': 'Text without JavaScript',
  title: 'Title',
  'meta-description': 'Meta description',
  canonical: 'Canonical address',
  'structured-data': 'Business details in JSON-LD',
  https: 'HTTPS',
  sitemap: 'Sitemap',
  'llms-txt': 'llms.txt (optional)',
};
