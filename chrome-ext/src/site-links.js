// The only place a link to the AVC site is built.
export const SITE_ORIGIN = 'https://check.answertrackerai.com';
export const SITE_REF = 'ext-chrome';

/** @param {string} path e.g. "/" or "/sample-report.html" */
export function siteUrl(path) {
  return SITE_ORIGIN + path + '?ref=' + SITE_REF;
}
