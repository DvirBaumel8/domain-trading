"""check_email_auth: the bulk-dns-email-auth-checker actor's analysis for one domain, over DNS-over-HTTPS."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from .._vendored.email_core import (analyse_dmarc, analyse_spf, dkim_has_key, email_score, is_null_mx,
                                    normalize_domain, parse_mx, unquote_txt)
from ..net import Net, clean

NAME = 'check_email_auth'
TITLE = 'Check email authentication (SPF, DKIM, DMARC, MX)'
DESCRIPTION = ('Read-only check of one domain\'s email setup over public DNS-over-HTTPS: SPF, DKIM (common selectors '
               'only), DMARC, MX, a 0-100 score and plain-English issues.')
INPUT_SCHEMA = {'type': 'object', 'properties': {'domain': {'type': 'string', 'description': 'A domain, URL or email address, e.g. example.com'}},
                'required': ['domain'], 'additionalProperties': False}
T = {'CNAME': 5, 'NS': 2, 'MX': 15, 'TXT': 16}
SELECTORS = ['google', 'selector1', 'selector2', 'default']      # the actor's default selectors
PROBE = 'zz-nonexistent-probe-7x1q'                              # the actor's wildcard probe


def _dkim(net: Net, domain: str, sel: str) -> bool:
    _, recs = net.doh(f'{sel}._domainkey.{domain}', 'TXT', T['TXT'])
    if dkim_has_key([unquote_txt(x) for x in recs]):
        return True
    _, cn = net.doh(f'{sel}._domainkey.{domain}', 'CNAME', T['CNAME'])
    if cn:
        _, tgt = net.doh(cn[0].rstrip('.'), 'TXT', T['TXT'])
        return dkim_has_key([unquote_txt(x) for x in tgt])
    return False


def run(args: dict, net: Net) -> dict:
    domain = normalize_domain(args.get('domain'))
    if not domain:
        return {'error': 'not a valid domain name'}
    with ThreadPoolExecutor(8) as ex:
        ns_f, mx_f, txt_f, dm_f = (ex.submit(net.doh, n, t, T[t]) for n, t in
                                   ((domain, 'NS'), (domain, 'MX'), (domain, 'TXT'), ('_dmarc.' + domain, 'TXT')))
        (ns_rc, _), (mx_rc, mx), (txt_rc, txt), (_, dm) = ns_f.result(), mx_f.result(), txt_f.result(), dm_f.result()
        if ns_rc is None and mx_rc is None and txt_rc is None:
            return {'domain': domain, 'error': 'DNS lookup failed (resolvers unreachable)'}
        if ns_rc == 3:
            return {'domain': domain, 'resolves': False, 'emailScore': 0, 'issues': ['Domain does not exist in DNS (NXDOMAIN).']}
        dk = list(ex.map(lambda s: _dkim(net, domain, s), SELECTORS + [PROBE]))
        sts = ex.submit(net.doh, '_mta-sts.' + domain, 'TXT', T['TXT'])
        bimi = ex.submit(net.doh, 'default._bimi.' + domain, 'TXT', T['TXT'])
        mta_sts = any('v=stsv1' in unquote_txt(x).lower() for x in sts.result()[1])
        has_bimi = any('v=bimi1' in unquote_txt(x).lower() for x in bimi.result()[1])
    mx_rows = parse_mx(mx)
    spf, spf_all, lookups, spf_issues, spf_score = analyse_spf([unquote_txt(t) for t in txt])
    dmarc, pol, rua, dm_issues, dm_score = analyse_dmarc([unquote_txt(t) for t in dm])
    wildcard = dk[-1]
    found = [] if wildcard else [s for s, ok in zip(SELECTORS, dk[:-1]) if ok]
    issues = []           # the actor's order and wording (bulk-dns-email-auth-checker/src/main.py)
    if wildcard:
        issues.append('Wildcard DKIM record answers every selector - DKIM selectors could not be verified.')
    if is_null_mx(mx):
        issues.append('Null MX (RFC 7505): the domain declares it accepts no email.')
    elif not mx_rows:
        issues.append('No MX records - the domain cannot receive email.')
    if not mx_rows and (not spf or spf_all != '-all'):
        issues.append("Domain does not receive mail: publish 'v=spf1 -all' and DMARC p=reject to stop spoofing.")
    issues += spf_issues + dm_issues
    if mx_rows and not found and not wildcard:
        issues.append("No DKIM key found on common selectors (add your provider's selector to check).")
    return {'domain': domain, 'resolves': True,
            'mx': [clean(m['host'], 253) for m in mx_rows][:10],
            'spf': clean(spf) or None, 'spfAll': spf_all, 'spfLookups': lookups,
            'dmarc': clean(dmarc) or None, 'dmarcPolicy': clean(pol, 20) or None, 'dmarcRua': clean(rua) or None,
            'dkimSelectorsFound': found, 'mtaSts': mta_sts, 'bimi': has_bimi,
            'emailScore': email_score(bool(mx_rows), spf_score, dm_score, bool(found), mta_sts, has_bimi),
            'issues': issues}
